"""FinLens: an editorial workspace for multilingual financial-document analysis."""
import time
from pathlib import Path
from html import escape

import streamlit as st

from i18n import LANGUAGES, tr, error_text, resolve_answer_language
from theme import apply_theme, brand, masthead
from rag import fingerprint, prepare_index, retrieve, preview_answer, export_chat
from ui import SAMPLE_KEYS, sample_file, show_message, document_library, how_it_works, sample_download

ROOT = Path(__file__).parent
for name, default in {'index': None, 'messages': [], 'uploader_version': 0, 'source_version': 0,
                      'use_demo': True, 'ui_language': 'vi'}.items():
    if name not in st.session_state:
        st.session_state[name] = default
if st.session_state.ui_language not in LANGUAGES:
    st.session_state.ui_language = 'vi'

lang = st.session_state.ui_language
st.set_page_config(page_title=tr(lang, 'page_title'), page_icon=':material/article:', layout='wide',
                   initial_sidebar_state='auto')
apply_theme()

with st.container(key='topbar'):
    identity_column, language_column = st.columns([4, 1.4], vertical_alignment='center')
    with identity_column:
        masthead(lang)
    with language_column:
        st.selectbox(tr(lang, 'interface_language'), list(LANGUAGES), format_func=LANGUAGES.get,
                     key='ui_language', label_visibility='collapsed', width='stretch')


def t(key, **values):
    return tr(lang, key, **values)


def reset_session():
    st.session_state.index = None
    st.session_state.messages = []
    st.session_state.preview_cache = {}
    st.session_state.uploader_version += 1
    st.session_state.use_demo = False
    st.session_state.pop('build_failure', None)
    st.session_state.pop('build_attempt', None)


def use_uploaded_documents():
    if st.session_state.get(f'uploads_{st.session_state.uploader_version}'):
        st.session_state.use_demo = False


def navigate(page):
    st.session_state['fin-page'] = page


def toggle_sidebar():
    st.session_state['sidebar-compact'] = not st.session_state.get('sidebar-compact', False)


page = st.session_state.setdefault('fin-page', 'chat')
compact = st.session_state.get('sidebar-compact', False)
with st.sidebar:
    with st.container(key='sidebar-toggle'):
        st.button(('Mở rộng thanh bên' if compact else 'Thu gọn thanh bên')
                  if lang == 'vi' else ('Expand sidebar' if compact else 'Collapse sidebar'),
                  icon=':material/keyboard_double_arrow_right:' if compact else ':material/keyboard_double_arrow_left:',
                  key='toggle-sidebar', on_click=toggle_sidebar, width='stretch')
    st.html(brand(compact))
    st.html('<div class="fin-sidebar-label">'+('KHÔNG GIAN TÀI LIỆU' if lang == 'vi' else 'DOCUMENT WORKSPACE')+'</div>')
    with st.container(key='sidebar-navigation'):
        for target, title, icon in [('chat', 'tab_chat', 'forum'), ('docs', 'tab_docs', 'folder_open'), ('guide', 'tab_guide', 'help_outline')]:
            st.button(t(title), icon=f':material/{icon}:', key='nav-'+target,
                      type='primary' if page == target else 'secondary',
                      on_click=navigate, args=(target,), help=t(title), width='stretch')
    with st.container(key='sidebar-settings'):
        st.divider()
        st.subheader(t('workspace'))
        st.caption(t('local_notice'))
        with st.expander(t('retrieval_settings'), icon=':material/tune:'):
            k = st.slider(t('top_k'), 1, 8, 4, key='top_k')
            size = st.select_slider(t('chunk_size'), options=[600, 900, 1200, 1500], value=900, key='chunk_size')
            st.caption(t('chunk_help'))
        st.button(t('reset'), icon=':material/delete_outline:', width='stretch', on_click=reset_session, key='reset')
        st.html('<div class="fin-credit">Hà Nhi · Nhóm 2</div>')

with st.container(key='editorial_header'):
    st.title(t('title') if page == 'chat' else t('tab_'+page))
    st.caption(t('deck') if page == 'chat' else t('library_empty') if page == 'docs' and not st.session_state.index else t('footer'))

# Always mount uploader/sample widgets so navigation does not discard uploaded files.
with st.container(key='upload_panel'):
    with st.expander(t('documents_heading'), expanded=page == 'docs', icon=':material/upload_file:'):
        uploads = st.file_uploader(t('upload'), type=['txt', 'pdf'], accept_multiple_files=True,
                                   key=f'uploads_{st.session_state.uploader_version}',
                                   on_change=use_uploaded_documents, help=t('upload_help'))
        st.caption(t('upload_auto'))
        demo = st.checkbox(t('demo'), key='use_demo', disabled=bool(uploads)) and not uploads
        if demo:
            st.caption(t('sample_loaded'))


files = [(file.name, file.getvalue()) for file in (uploads or [])]
if demo:
    for sample_language in LANGUAGES:
        path = sample_file(sample_language)
        files.append((path.name, path.read_bytes()))
signature = fingerprint(files, size, 120)
# Rebuild only when document content or index settings change. Never retry a
# failed document processing on unrelated reruns; expose an explicit retry.
current_index = st.session_state.index
if not files:
    st.session_state.index = None
    st.session_state.messages = []
    st.session_state.preview_cache = {}
    st.session_state.pop('build_attempt', None)
    st.session_state.pop('build_failure', None)
elif not current_index or current_index.signature != signature:
    st.session_state.messages = []
    st.session_state.preview_cache = {}
    if st.session_state.get('build_attempt') != signature:
        st.session_state.build_attempt = signature
        st.session_state.pop('build_failure', None)
        try:
            with st.spinner(t('building')):
                st.session_state.index = prepare_index(files, size=size, overlap=120)
                st.session_state.source_version += 1
        except Exception as exc:
            st.session_state.build_failure = error_text(exc, lang)
    if st.session_state.get('build_failure'):
        st.error(st.session_state.build_failure)
        if st.button(t('retry'), key='retry_build', icon=':material/refresh:'):
            st.session_state.pop('build_attempt', None)
            st.rerun()

index = st.session_state.index
ready = bool(index and index.signature == signature)
can_ask = ready

with st.container(key='workspace'):
    totals = [(t('metric_documents'), len(index.documents) if ready else 0),
              (t('metric_chunks'), len(index.chunks) if ready else 0),
              (t('metric_questions'), sum(m['role'] == 'user' for m in st.session_state.messages))]
    st.html('<section class="workspace-metrics">'+''.join(
        f'<div class="workspace-metric"><span>{escape(label)}</span><strong>{value}</strong></div>'
        for label, value in totals)+'</section>')
    if ready:
        st.caption(t('ready', time=index.created_at))

    with st.container(key='content_panel'):
        if page == 'chat':
            st.header(t('chat_heading'))
            st.markdown(t('chat_deck'))
            with st.expander(t('answer_options'), expanded=False, icon=':material/tune:'):
                with st.popover(t('scope'), icon=':material/filter_alt:'):
                    names = [d.name for d in index.documents] if ready else []
                    scope_key = f'sources_{st.session_state.source_version}_{signature[:12]}_{ready}'
                    saved_key = 'saved-'+scope_key
                    if scope_key not in st.session_state:
                        st.session_state[scope_key] = st.session_state.get(saved_key, names)
                    def save_scope():
                        st.session_state[saved_key] = st.session_state[scope_key]
                    sources = st.multiselect(t('sources'), names, disabled=not ready,
                                             key=scope_key, on_change=save_scope)
                    st.caption(t('scope_help'))
            pending_question = None
            if not st.session_state.messages:
                if not ready:
                    st.info(t('start'))
                elif demo:
                    st.caption(t('sample_intro'))
                    with st.container(horizontal=True):
                        for i, sample_key in enumerate(SAMPLE_KEYS[:2]):
                            if st.button(t(sample_key), key=f'sample_{i}',
                                         disabled=not can_ask or not sources):
                                pending_question = t(sample_key)

            # Natural article flow avoids nested scrolling while reading evidence.
            conversation = st.container(border=False)
            with conversation:
                number = 0
                last_question = ''
                for message in st.session_state.messages:
                    if message['role'] == 'user':
                        number += 1
                        last_question = message['content']
                    show_message(message, lang, number, index=index, question=last_question)
            typed_question = st.chat_input(t('input'), max_chars=2000, key='question',
                                           disabled=not can_ask or not sources, submit_mode='disable')
            if ready and not sources:
                st.caption(t('no_sources'))
            question = typed_question or pending_question
            if question and can_ask and sources:
                question = question.strip()
                target_language = resolve_answer_language(question, interface=lang)
                try:
                    start = time.perf_counter()
                    with conversation:
                        with st.spinner(t('answering')):
                            hits = retrieve(index, question, k=k, sources=sources, language=target_language)
                            answer = preview_answer(question, hits, language=target_language)
                    st.session_state.messages.extend([
                        {'role': 'user', 'content': question},
                        {'role': 'assistant', 'content': answer, 'hits': hits,
                         'language': target_language, 'seconds': time.perf_counter() - start},
                    ])
                    st.rerun()
                except Exception as exc:
                    st.error(error_text(exc, lang))
                    st.caption(t('question_not_saved'))
            if st.session_state.messages:
                with st.container(horizontal=True):
                    st.download_button(t('download_chat'), export_chat(st.session_state.messages, lang).encode('utf-8-sig'),
                                       'finlens_hoi_dap.txt', mime='text/plain; charset=utf-8', icon=':material/download:',
                                       on_click='ignore')
                    if st.button(t('new_chat'), icon=':material/add_comment:', key='clear_chat'):
                        st.session_state.messages = []
                        st.session_state.preview_cache = {}
                        st.rerun()

            if st.session_state.messages:
                with st.expander(t('export_preview'), icon=':material/description:'):
                    st.caption(t('export_preview_help'))
                    st.code(export_chat(st.session_state.messages, lang), language='text', wrap_lines=True)

        elif page == 'docs':
            st.header(t('docs_heading'))
            if index and not ready:
                st.caption(t('old_library'))
            document_library(index if ready else None, lang)
            with st.expander(t('sample_report'), icon=':material/science:'):
                st.markdown(t('sample_description'))
                sample_download(lang)
        elif page == 'guide':
            how_it_works(lang)

    st.caption(t('footer'))
