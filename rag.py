"""Document processing, retrieval and grounded generation, independent of the UI."""
from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from i18n import UserError, tr, normalize, detect_language

NO_EVIDENCE = 'Không đủ thông tin trong tài liệu để trả lời câu hỏi này.'


@dataclass(frozen=True)
class Chunk:
    source: str
    page: int
    number: int
    text: str
    start: int = -1
    end: int = -1


@dataclass(frozen=True)
class Document:
    name: str
    size: int
    pages: int
    chunks: int
    characters: int
    raw: bytes = b''
    page_texts: tuple[str, ...] = ()


@dataclass
class SearchIndex:
    signature: str
    chunks: list[Chunk]
    documents: list[Document]
    created_at: str


def fingerprint(files, size=900, overlap=120):
    manifest = [(n, hashlib.sha256(raw).hexdigest()) for n, raw in files]
    payload = (manifest, size, overlap)
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode()).hexdigest()


def extract(name, raw):
    if len(raw) > 10 * 1024 * 1024:
        raise UserError('err_file_size')
    suffix = Path(name).suffix.lower()
    if suffix == '.pdf':
        import pymupdf
        try:
            with pymupdf.open(stream=raw, filetype='pdf') as reader:
                if reader.needs_pass:
                    raise UserError('err_password')
                if len(reader) > 200:
                    raise UserError('err_pages')
                pages = []
                characters = 0
                for i, page in enumerate(reader):
                    text = page.get_text('text', sort=True) or ''
                    characters += len(text)
                    if characters > 1_000_000:
                        raise UserError('err_length')
                    pages.append((i + 1, text))
        except (pymupdf.FileDataError, RuntimeError):
            raise UserError('err_pdf') from None
    elif suffix == '.txt':
        try:
            pages = [(1, raw.decode('utf-8-sig'))]
        except UnicodeDecodeError:
            raise UserError('err_encoding') from None
    else:
        raise UserError('err_type')
    if not any(t.strip() for _, t in pages):
        raise UserError('err_empty')
    return pages


def clean_page(text):
    text = unicodedata.normalize('NFC', text)
    text = re.sub(r'[^\S\n]+', ' ', text)
    return re.sub(r'\n{3,}', '\n\n', text).strip()


def split(name, pages, size=900, overlap=120):
    """Prefer paragraph/sentence boundaries; retain page provenance and overlap."""
    if size < 50 or not 0 <= overlap < size // 2:
        raise UserError('err_chunk')
    result = []
    for page, text in pages:
        text = clean_page(text)
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            if end < len(text):
                minimum = start + size // 2
                paragraph = text.rfind('\n\n', minimum, end)
                sentence = max(text.rfind(p, minimum, end) for p in ['. ', '; ', '。', '！', '？', '；'])
                word = text.rfind(' ', minimum, end)
                if paragraph >= minimum:
                    end = paragraph
                elif sentence >= minimum:
                    end = sentence + 1
                elif word >= minimum:
                    end = word
            content = text[start:end].strip()
            if content:
                left = start + len(text[start:end]) - len(text[start:end].lstrip())
                right = end - (len(text[start:end]) - len(text[start:end].rstrip()))
                result.append(Chunk(name, page, len(result) + 1, content, left, right))
            if end == len(text):
                break
            next_start = max(start + 1, end - overlap)
            boundary = text.find(' ', next_start, end)
            start = boundary + 1 if boundary >= 0 else next_start
    return result


def prepare_index(files, size=900, overlap=120):
    if not files:
        raise UserError('err_no_files')
    if len(files) > 10 or sum(len(raw) for _, raw in files) > 30 * 1024 * 1024:
        raise UserError('err_total_size')
    names = [name.casefold() for name, _ in files]
    if len(set(names)) != len(names):
        raise UserError('err_duplicate')
    chunks, documents = [], []
    for name, raw in files:
        try:
            pages = extract(name, raw)
            parts = split(name, pages, size, overlap)
        except UserError as exc:
            raise UserError(exc.code, source=name) from None
        chunks.extend(parts)
        if len(chunks) > 500:
            raise UserError('err_chunks')
        documents.append(Document(name, len(raw), len(pages), len(parts), sum(len(t) for _, t in pages),
                                  raw=raw, page_texts=tuple(clean_page(t) for _, t in pages)))
    return SearchIndex(fingerprint(files, size, overlap), chunks, documents,
                       datetime.now().strftime('%H:%M · %d/%m/%Y'))


FINANCIAL_TERMS = {'revenue': ['doanh thu', 'net revenue', 'revenue', 'sales revenue'], 'net_profit': ['loi nhuan sau thue', 'loi nhuan rong', 'net profit', 'net income'], 'gross_profit': ['loi nhuan gop', 'gross profit'], 'assets': ['tong tai san', 'total assets'], 'current_assets': ['tai san ngan han', 'current assets'], 'liabilities': ['no phai tra', 'total liabilities'], 'current_liabilities': ['no ngan han', 'current liabilities'], 'equity': ['von chu so huu', 'equity'], 'liquidity': ['thanh toan hien hanh', 'current ratio'], 'cashflow': ['dong tien', 'cash flow', 'cashflow'], 'operating_cash': ['dong tien kinh doanh', 'hoat dong kinh doanh', 'operating cash'], 'investing_cash': ['dong tien dau tu', 'cash from investing', 'investing cash'], 'inventory': ['hang ton kho', 'inventory', 'inventories'], 'receivables': ['khoan phai thu', 'cong no', 'receivables'], 'risk': ['rui ro', 'risk'], 'dividend': ['co tuc', 'dividend'], 'growth': ['tang truong', 'growth']}

def tokens(text):
    text = normalize(text)
    stop = {'la', 'va', 'cua', 'cho', 'co', 'bao', 'nhieu', 'nao', 'trong', 'voi', 'hay', 've',
            'the', 'of', 'in', 'a', 'an', 'is', 'was', 'what', 'how', 'please', 'answer'}
    result = [t for t in re.findall(r'\w+', text) if t not in stop]
    for concept, aliases in FINANCIAL_TERMS.items():
        if any(alias in text for alias in aliases):
            result.extend([f'concept_{concept}'] * 2)
    return result


def lexical_search(chunks, question, k=4):
    """BM25 for local source inspection, without claiming LLM generation."""
    docs = [Counter(tokens(c.text)) for c in chunks]
    if not docs:
        return []
    query = set(tokens(question))
    frequencies = Counter(t for doc in docs for t in doc)
    lengths = [sum(doc.values()) for doc in docs]
    avg = sum(lengths) / len(docs) or 1
    scored = []
    for c, d, length in zip(chunks, docs, lengths):
        score = 0.0
        for term in query:
            df = frequencies[term]
            idf = math.log(1 + (len(docs) - df + .5) / (df + .5))
            f = d[term]
            score += idf * f * 2.5 / (f + 1.5 * (.25 + .75 * length / avg))
        if score > 0:
            scored.append((score, c))
    return sorted(scored, key=lambda x: x[0], reverse=True)[:k]


def preview_answer(question, hits, language='vi'):
    if not hits:
        return tr(language, 'no_matches')
    query = set(tokens(question))
    excerpts = []
    # Summarize only the strongest match in local mode; weaker matches remain
    # available in the evidence panel rather than diluting the visible excerpt.
    for i, (_, chunk) in enumerate(hits[:1], 1):
        sentences = re.split(r'(?<=[.!?])\s+|(?<=[。！？])|\n+', chunk.text)
        ranked = sorted(enumerate(sentences), key=lambda item: len(query & set(tokens(item[1]))), reverse=True)
        picked = sorted(ranked[:2], key=lambda item: item[0])
        text = ' '.join(sentence.strip() for _, sentence in picked if sentence.strip())
        location = tr(language, 'page', number=chunk.page) + ', ' + tr(language, 'chunk', number=chunk.number)
        excerpts.append(f'**[S{i}]** {text}\n\n' + f"{chunk.source} · {location}")
    return tr(language, 'excerpt_heading') + '\n\n' + '\n\n'.join(excerpts)


def retrieve(index, question, k=4, sources=None, language=None):
    question = question.strip()
    if not question or len(question) > 2000:
        raise UserError('err_query')
    language = language or detect_language(question, 'vi')
    document_languages = {d.name: detect_language(' '.join(d.page_texts)) for d in index.documents}
    chunks = [c for c in index.chunks
              if detect_language(c.text, document_languages.get(c.source)) == language
              and (sources is None or c.source in sources)]
    return lexical_search(chunks, question, k)


def export_chat(messages, language='vi'):
    blocks = [tr(language, 'export_title')]
    for message in messages:
        role = tr(language, 'export_user' if message['role'] == 'user' else 'export_assistant')
        blocks.append(f"{role}: {message['content']}")
        for i, (score, c) in enumerate(message.get('hits', []), 1):
            location = tr(language, 'page', number=c.page) + ', ' + tr(language, 'chunk', number=c.number)
            blocks.append(f'[S{i}] {c.source}, {location}; {score:.3f}\n{c.text}')
    return '\n\n'.join(blocks)
