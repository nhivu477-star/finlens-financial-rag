"""Source alignment and safe, highlighted previews. Never modify uploaded files."""
from dataclasses import dataclass
from html import escape
import re

from rag import Chunk, Document, tokens

NUMBER = re.compile(r'(?<!\d)[+−-]?\d+(?:[.,]\d+)*(?:\s*[%％])?')


@dataclass(frozen=True)
class EvidenceSpan:
    start: int
    end: int


def sentence_spans(text):
    start = 0
    for separator in re.finditer(r'(?<=[.!?])(?:\s+|$)|(?<=[。！？])|\n+', text):
        end = separator.start()
        left = start + len(text[start:end]) - len(text[start:end].lstrip())
        right = end - (len(text[start:end]) - len(text[start:end].rstrip()))
        if right > left:
            yield EvidenceSpan(left, right)
        start = separator.end()
    if text[start:].strip():
        left = start + len(text[start:]) - len(text[start:].lstrip())
        yield EvidenceSpan(left, len(text.rstrip()))


def locate_chunk(page_text, chunk):
    if chunk.start >= 0 and page_text[chunk.start:chunk.end] == chunk.text:
        return chunk.start, chunk.end
    # Compatibility for passages without stored offsets; never guess a location.
    start = page_text.find(chunk.text)
    return (start, start + len(chunk.text)) if start >= 0 else None


def significant_numbers(text):
    values = set()
    for match in NUMBER.finditer(text):
        value = match.group().strip()
        if value.isdigit() and 1900 <= int(value) <= 2100:
            continue
        values.add(value)
    return values


def evidence_spans(page_text, chunk, answer, question):
    location = locate_chunk(page_text, chunk)
    if location is None:
        return []
    start, end = location
    # Local answers quote source text. Align the quoted text itself before
    # considering any heuristic for older/paraphrased conversation records.
    quotes = re.findall(r'\*\*\[S\d+\]\*\*\s*(.*?)(?=\n\n|$)', answer, re.S)
    if quotes:
        exact = []
        for quote in quotes:
            pattern = r'\s+'.join(re.escape(word) for word in quote.split())
            if pattern:
                for match in re.finditer(pattern, page_text[start:end]):
                    exact.append(EvidenceSpan(start+match.start(), start+match.end()))
        return exact
    answer_tokens, question_tokens = set(tokens(answer)), set(tokens(question))
    concepts = {term for term in answer_tokens | question_tokens if term.startswith('concept_')}
    answer_numbers = significant_numbers(re.sub(r'\[S\d+\]', '', answer))
    ranked = []
    for span in sentence_spans(page_text[start:end]):
        text = page_text[start+span.start:start+span.end]
        source_tokens = set(tokens(text))
        matching_numbers = significant_numbers(text) & answer_numbers
        score = len(matching_numbers) * 6 + len(source_tokens & concepts) * 3
        score += min(len(source_tokens & (answer_tokens | question_tokens)), 12) * .2
        # A year alone is not sufficient evidence for a financial assertion.
        meaningful_words = {term for term in source_tokens & question_tokens if not term.isdigit()}
        if score > 0 and (matching_numbers or source_tokens & concepts or len(meaningful_words) >= 2):
            ranked.append((score, EvidenceSpan(start+span.start, start+span.end)))
    if not ranked:
        return []
    best = max(score for score, _ in ranked)
    selected = sorted(ranked, key=lambda item: item[0], reverse=True)[:3]
    return sorted([span for score, span in selected if score >= best*.45], key=lambda s: s.start)


def text_sections(text, length=6000):
    sections = []
    start = 0
    while start < len(text):
        end = min(start+length, len(text))
        if end < len(text):
            boundary = text.rfind('\n\n', start+length//2, end)
            if boundary > start:
                end = boundary+2
        sections.append((start, end))
        start = end
    return sections or [(0, 0)]


def highlighted_html(text, spans, title=''):
    """Escape every source character before adding our own mark/strong tags."""
    ranges = []
    for span in sorted(spans, key=lambda s: s.start):
        left, right = max(0, span.start), min(len(text), span.end)
        if right <= left:
            continue
        if ranges and left <= ranges[-1][1]:
            ranges[-1] = (ranges[-1][0], max(right, ranges[-1][1]))
        else:
            ranges.append((left, right))

    def numbers(value):
        parts, position = [], 0
        for match in NUMBER.finditer(value):
            parts.extend([escape(value[position:match.start()]), '<strong>'+escape(match.group())+'</strong>'])
            position = match.end()
        parts.append(escape(value[position:]))
        return ''.join(parts)

    parts, position = [], 0
    for left, right in ranges:
        parts.extend([escape(text[position:left]), '<mark>'+numbers(text[left:right])+'</mark>'])
        position = right
    parts.append(escape(text[position:]))
    return ('<article class="source-paper" aria-label="'+escape(title, quote=True)+'">'
            '<div class="source-paper-body">'+''.join(parts)+'</div></article>')


def render_pdf_page(document: Document, page_number: int, spans):
    """Render the original layout with real PDF annotation coordinates."""
    import pymupdf
    if not 1 <= page_number <= document.pages:
        raise ValueError('Invalid preview page')
    text = document.page_texts[page_number-1]
    with pymupdf.open(stream=document.raw, filetype='pdf') as pdf:
        page = pdf[page_number-1]
        matched = 0
        for span in spans:
            phrase = re.sub(r'\s+', ' ', text[span.start:span.end]).strip()
            quads = page.search_for(phrase, quads=True) if phrase else []
            if not quads:
                # Search only meaningful literal fragments. Never highlight a
                # stand-alone number elsewhere on the page as a substitute.
                for fragment in re.split(r'[\n;；。]', text[span.start:span.end]):
                    fragment = re.sub(r'\s+', ' ', fragment).strip()
                    if len(fragment) >= 16:
                        quads.extend(page.search_for(fragment, quads=True))
            for quad in quads:
                annotation = page.add_highlight_annot(quad)
                annotation.set_colors(stroke=(1, .82, .05))
                annotation.set_opacity(.45)
                annotation.update()
                matched += 1
        # Cap raster dimensions so very large PDF pages cannot exhaust memory.
        longest = max(page.rect.width, page.rect.height)
        scale = min(1.8, 2000/max(longest, 1))
        image = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False).tobytes('png')
        with pymupdf.open() as single_page:
            single_page.insert_pdf(pdf, from_page=page_number-1, to_page=page_number-1)
            annotated_pdf = single_page.tobytes(garbage=3, deflate=True)
    return image, annotated_pdf, matched
