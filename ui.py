"""Editorial presentation shared by all three interface languages."""
import re
import hashlib
from pathlib import Path

import streamlit as st

from i18n import LANGUAGES, tr
from preview import EvidenceSpan, evidence_spans, highlighted_html, render_pdf_page, text_sections

SAMPLE_KEYS = ['sample_revenue', 'sample_liquidity', 'sample_cashflow', 'sample_risks']
SAMPLE_FILES = {'vi': 'bao_cao_minh_hoa.txt', 'en': 'sample_report_en.txt', 'zh': 'sample_report_zh.txt'}


def sample_file(language):
    return Path(__file__).parent / 'data' / SAMPLE_FILES[language]


def source_label(chunk, language):
    return tr(language, 'txt_source') if chunk.source.lower().endswith('.txt') else tr(language, 'page', number=chunk.page)


def show_message(message, language='vi', number=1, index=None, question=''):
    assistant = message['role'] == 'assistant'
    with st.chat_message(message['role'], avatar=':material/article:' if assistant else ':material/person:'):
        if not assistant:
            st.caption(tr(language, 'question_label', number=number))
            st.text(message['content'])
            return
        st.markdown(f"**{tr(language, 'analysis_label')}**")
        # Answers cannot compete with the page's H1/H2 hierarchy.
        st.markdown(re.sub(r'(?m)^#{1,2}\s+', '### ', message['content']))
        method = tr(language, 'method_rag' if message.get('online') else 'method_local')
        answer_locale = f" | {LANGUAGES.get(message.get('language'), '')}" if message.get('online') else ''
        st.caption(f"{method}{answer_locale} | {message.get('seconds', 0):.1f}s")
        if not message.get('online'):
            st.caption(tr(language, 'excerpt_language'))
        hits = message.get('hits', [])
        if hits:
            identity = hashlib.sha256((question+str(number)).encode()).hexdigest()[:12]
            panel = st.expander(tr(language, 'evidence', count=len(hits)), icon=':material/fact_check:',
                                key=f'evidence_{identity}', on_change='rerun')
            if panel.open:
                with panel:
                    if st.button(tr(language, 'preview_expand'), icon=':material/open_in_full:',
                                 key=identity+'_expand', width='stretch'):
                        @st.dialog(tr(language, 'preview_dialog'), width='large')
                        def full_preview():
                            selected = st.session_state.get(identity+'_source', 0)
                            show_evidence(message, index, question, language, identity+'_dialog', selected)
                        full_preview()
                    show_evidence(message, index, question, language, identity)


def pdf_preview_cached(document, page, spans):
    cache = st.session_state.setdefault('preview_cache', {})
    key = (hashlib.sha256(document.raw).hexdigest(), page, tuple((s.start, s.end) for s in spans))
    if key not in cache:
        result = render_pdf_page(document, page, spans)
        if len(cache) >= 6:
            del cache[next(iter(cache))]
        cache[key] = result
    return cache[key]


def show_text_preview(text, spans, source, focus, language, identity):
    sections = text_sections(text)
    section = next((i for i, (left, right) in enumerate(sections) if left <= focus < right), 0)
    if len(sections) > 1:
        section = st.selectbox(tr(language, 'preview_section'), range(len(sections)), index=section,
                               format_func=lambda value: f'{value+1} / {len(sections)}', key=identity+'_section')
    left, right = sections[section]
    clipped = [EvidenceSpan(max(s.start, left)-left, min(s.end, right)-left)
               for s in spans if s.start < right and s.end > left]
    st.html(highlighted_html(text[left:right], clipped, source))


def show_evidence(message, index, question, language, identity, source_default=0):
    hits = message['hits']
    selected = st.selectbox(tr(language, 'preview_source'), range(len(hits)),
                            index=source_default, format_func=lambda i: f'[S{i+1}] {hits[i][1].source}',
                            key=identity+'_source')
    score, chunk = hits[selected]
    document = next((d for d in index.documents if d.name == chunk.source), None) if index else None
    st.caption(' | '.join([source_label(chunk, language), tr(language, 'chunk', number=chunk.number),
                          tr(language, 'score', score=score)]))
    if f'[S{selected+1}]' not in message['content']:
        st.caption(tr(language, 'preview_unused'))
    if not document or not document.page_texts:
        st.text(chunk.text)
        return
    base = f'{identity}_{selected}'
    pdf = document.name.lower().endswith('.pdf')
    page = chunk.page
    view = 'text'
    if pdf:
        with st.container(horizontal=True, vertical_alignment='bottom'):
            page = st.number_input(tr(language, 'preview_page'), min_value=1, max_value=document.pages,
                                   value=chunk.page, step=1, key=base+'_page', width=160)
            view = st.segmented_control(tr(language, 'preview_mode'), ['original', 'text'], default='original',
                                        format_func=lambda v: tr(language, 'preview_'+v),
                                        key=base+'_view_'+language)
    text = document.page_texts[page-1]
    spans = evidence_spans(text, chunk, message['content'], question) if page == chunk.page else []
    st.caption(tr(language, 'preview_legend'))
    if page != chunk.page:
        st.caption(tr(language, 'preview_no_marks'))
    elif not spans:
        st.caption(tr(language, 'preview_no_alignment'))
    if pdf and view == 'original':
        try:
            image, marked, matched = pdf_preview_cached(document, page, spans)
            if spans and not matched:
                st.warning(tr(language, 'preview_unmatched'))
            st.caption(tr(language, 'preview_pdf_single', page=page))
            native_viewer = True
            try:
                st.pdf(marked, height=560, key=base+f'_pdf_{page}')
            except Exception:
                native_viewer = False
                st.image(image, width='stretch')
            st.caption(tr(language, 'preview_zoom' if native_viewer else 'preview_image_zoom'))
            if matched:
                st.download_button(tr(language, 'preview_download_marked'), marked,
                                   f'{Path(document.name).stem}_page_{page}.pdf', mime='application/pdf',
                                   key=base+f'_marked_{page}', icon=':material/download:')
        except Exception:
            st.warning(tr(language, 'preview_failed'))
            show_text_preview(text, spans, document.name, max(chunk.start, 0), language, base+f'_{page}')
    else:
        show_text_preview(text, spans, document.name, max(chunk.start, 0), language, base+f'_{page}')
    with st.expander(tr(language, 'preview_excerpt')):
        st.text(chunk.text)
    st.download_button(tr(language, 'preview_download'), document.raw, document.name,
                       mime='application/pdf' if pdf else 'text/plain', key=base+'_original',
                       icon=':material/download:')
    st.caption(tr(language, 'score_help'))


def document_library(index, language):
    if not index:
        st.caption(tr(language, 'library_empty'))
        return
    st.caption(tr(language, 'library_time', time=index.created_at))
    for document in index.documents:
        with st.container(border=True):
            st.markdown(f':material/description: **{document.name}**')
            st.caption(tr(language, 'doc_stats', size=document.size/1024, pages=document.pages,
                          chunks=document.chunks, characters=document.characters))
            identity = hashlib.sha256(document.name.encode()).hexdigest()[:12]
            panel = st.expander(tr(language, 'view_text'), key='library_'+identity, on_change='rerun')
            if panel.open:
                with panel:
                    page = 1
                    if document.pages > 1:
                        page = st.number_input(tr(language, 'preview_page'), min_value=1, max_value=document.pages,
                                               value=1, step=1, key='library_page_'+identity)
                    show_text_preview(document.page_texts[page-1], [], document.name, 0, language,
                                      f'library_{identity}_{page}')


def how_it_works(language):
    st.header(tr(language, 'guide_heading'))
    for step in range(1, 4):
        with st.container(border=True):
            st.subheader(f"{step:02d}. {tr(language, f'guide_{step}_title')}")
            st.markdown(tr(language, f'guide_{step}'))
    with st.expander(tr(language, 'limitations')):
        st.markdown(tr(language, 'limitations_body'))


def sample_download(language, document_language):
    path = sample_file(document_language)
    st.download_button(tr(language, 'download_sample'), path.read_bytes(), path.name,
                       mime='text/plain', icon=':material/download:', width='stretch')
