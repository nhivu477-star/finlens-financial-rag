"""Local document processing and conservative evidence retrieval; no generative model."""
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
    payload = ('local-evidence-v2', manifest, size, overlap)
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
FINANCIAL_TERMS.update({
    'quick_ratio': ['quick ratio', 'thanh toan nhanh'],
    'net_margin': ['net profit margin', 'net margin', 'bien loi nhuan rong'],
    'gross_margin': ['gross profit margin', 'gross margin', 'bien loi nhuan gop'],
    'working_capital': ['working capital', 'von luu dong'],
    'roe': ['roe', 'return on equity'], 'roa': ['roa', 'return on assets'],
    'profitability': ['profitability', 'kha nang sinh loi'],
    'drawdown': ['drawdown', 'sut giam tu dinh'],
    'bond': ['bond', 'bonds', 'trai phieu'],
    'stock': ['stock', 'stocks', 'co phieu'],
    'eps': ['eps', 'earnings per share', 'loi nhuan tren moi co phieu'],
    'interest': ['interest rate', 'interest rates', 'lai suat'],
    'diversification': ['diversification', 'da dang hoa'],
})


def concepts(text):
    text = normalize(text)
    matches = []
    for concept, aliases in FINANCIAL_TERMS.items():
        for alias in aliases:
            for match in re.finditer(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', text):
                matches.append((match.start(), match.end(), concept))
    # A specific measure such as net margin outranks its embedded "net profit".
    return {c for a, b, c in matches if not any(x <= a and b <= y and (x, y) != (a, b)
                                                for x, y, _ in matches)}


STOP_WORDS = {'la','va','cua','cho','co','bao','nhieu','nao','trong','voi','hay','ve','gi','nam',
              'he','so','cong','ty','cuoi','dau','tai','duoc','thi','nhung','cac','mot','do',
              'the','of','in','a','an','is','was','what','how','please','answer','at','end','year',
              'for','company','were','are','does','do','did','its','s','and','or','to','as',
              'summarize','explain','define','tell','me','about','much'}


def tokens(text):
    result = [t for t in re.findall(r'\w+', normalize(text)) if t not in STOP_WORDS]
    for concept in concepts(text):
        result.extend([f'concept_{concept}'] * 2)
    return result


def requested_entities(question):
    """Conservative explicit names only; never guess a company from ordinary prose."""
    entities = []
    q = normalize(question)
    for match in re.finditer(r'\b(?:cong ty|company|corporation)\s+(.+?)(?=\s+(?:nam|year|in|la|co|dat|revenue|profit)\b|[?.,;:]|$)', q):
        name = match.group(1).strip()
        if name and name not in {'the', 'a', 'an'}:
            entities.append(name)
    for match in re.finditer(r"([A-ZÀ-Ỹ][\w]*(?:\s+[A-ZÀ-Ỹ][\w]*){0,4})[’']s\b", question):
        entities.append(normalize(match.group(1)))
    for match in re.finditer(r'(?:của|of|for)\s+([A-ZÀ-Ỹ][\w]*(?:\s+[A-ZÀ-Ỹ][\w]*){0,4})', question):
        entities.append(normalize(match.group(1)))
    return entities


def lexical_search(chunks, question, k=4):
    """BM25 with measure/coverage checks, rather than any matching word."""
    docs = [Counter(tokens(c.text)) for c in chunks]
    if not docs:
        return []
    query = set(tokens(question))
    wanted = concepts(question)
    useful = {t for t in query if not t.isdigit() and not t.startswith('concept_')}
    frequencies = Counter(t for doc in docs for t in doc)
    lengths = [sum(doc.values()) for doc in docs]
    avg = sum(lengths) / len(docs) or 1
    scored = []
    for c, d, length in zip(chunks, docs, lengths):
        if wanted and not wanted.issubset(concepts(c.text)):
            continue
        if not wanted and (not useful or len(useful & d.keys()) / len(useful) < .6):
            continue
        score = 0.0
        for term in query:
            df = frequencies[term]
            idf = math.log(1 + (len(docs) - df + .5) / (df + .5))
            f = d[term]
            score += idf * f * 2.5 / (f + 1.5 * (.25 + .75 * length / avg))
        if score > 0:
            scored.append((score, c))
    return sorted(scored, key=lambda x: x[0], reverse=True)[:k]


def answer_sentences(question, text):
    """Select evidence-bearing complete sentences; retain numeric continuations."""
    sentences = [v.strip() for v in re.split(r'(?<=[.!?])\s+|\n+', text) if v.strip()]
    wanted, query = concepts(question), set(tokens(question))
    ranked = []
    for i, sentence in enumerate(sentences):
        found = concepts(sentence)
        if wanted and not wanted.issubset(found):
            continue
        overlap = len(query & set(tokens(sentence)))
        if overlap:
            ranked.append((overlap + (2 if re.search(r'\d', sentence) else 0), i))
    if not ranked:
        return []
    _, best = max(ranked, key=lambda v: (v[0], -v[1]))
    picked = {best}
    if sentences[best].isupper():
        # A section heading is a locator, not an answer. Include its prose.
        for i in range(best+1, min(best+3, len(sentences))):
            if not sentences[i].isupper():
                picked.add(i)
    # "For An Phu, it is ..." immediately after a definition carries the value.
    if best + 1 < len(sentences) and re.match(r'(?i)(?:for |voi |với |using |theo |it (?:is|was))', sentences[best+1]) and re.search(r'\d', sentences[best+1]):
        picked.add(best+1)
    return [sentences[i] for i in sorted(picked)]


def preview_answer(question, hits, language='vi'):
    if not hits:
        return tr(language, 'no_matches')
    chunk = hits[0][1]
    selected = answer_sentences(question, chunk.text)
    if not selected:
        return tr(language, 'no_matches')
    location = tr(language, 'page', number=chunk.page) + ', ' + tr(language, 'chunk', number=chunk.number)
    # Escape source filenames before interpolating them into Markdown.
    name = re.sub(r'([\\`*{}\[\]()<>])', r'\\\1', chunk.source)
    return tr(language, 'excerpt_heading') + '\n\n**[S1]** ' + ' '.join(selected) + '\n\n' + name + ' · ' + location


def retrieve(index, question, k=4, sources=None, language=None):
    question = question.strip()
    if not question or len(question) > 2000:
        raise UserError('err_query')
    language = language or detect_language(question, 'vi')
    years = set(re.findall(r'\b(?:19|20)\d{2}\b', question))
    entities = requested_entities(question)
    chunks, seen = [], set()
    documents = {d.name: d for d in index.documents}
    for c in index.chunks:
        if sources is not None and c.source not in sources:
            continue
        document = documents[c.source]
        whole = ' '.join(document.page_texts)
        if not years.issubset(set(re.findall(r'\b(?:19|20)\d{2}\b', whole))):
            continue
        if any(not re.search(r'(?<!\w)' + re.escape(entity) + r'(?!\w)', normalize(whole)) for entity in entities):
            continue
        page = document.page_texts[c.page-1]
        # Expand an overlapping chunk to its containing paragraph boundaries,
        # so the definition and following value cannot be separated mid-sentence.
        left = page.rfind('\n\n', 0, c.start) + 2 if c.start > 0 else 0
        if left == 1:
            left = 0
        right = page.find('\n\n', c.end)
        right = len(page) if right < 0 else right
        text = page[left:right]
        if detect_language(text, detect_language(whole)) != language:
            continue
        if years:
            # A year mentioned in an unrelated disclosure does not support the
            # requested measure. Require both in the same source paragraph.
            wanted = concepts(question)
            if not any(years.issubset(set(re.findall(r'\b(?:19|20)\d{2}\b', paragraph)))
                       and (not wanted or wanted.issubset(concepts(paragraph)))
                       for paragraph in text.split('\n\n')):
                continue
        identity = (c.source, c.page, left, right)
        if identity in seen:
            continue
        seen.add(identity)
        context = Chunk(c.source, c.page, c.number, text, left, right)
        if answer_sentences(question, text):
            chunks.append(context)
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
