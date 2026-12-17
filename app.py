"""FinLens: an editorial workspace for multilingual financial-document analysis."""
import os
import time
from pathlib import Path
from html import escape
import base64

import streamlit as st

from i18n import LANGUAGES, UserError, tr, error_text, resolve_answer_language
from rag import fingerprint, prepare_index, retrieve, generate, preview_answer, export_chat
from ui import SAMPLE_KEYS, sample_file, show_message, document_library, how_it_works, sample_download

ROOT = Path(__file__).parent
for name, default in {'index': None, 'messages': [], 'uploader_version': 0, 'source_version': 0,
                      'use_demo': False, 'ui_language': 'vi', 'answer_language': 'auto',
                      'demo_language': 'vi', 'mode': 'local'}.items():
    if name not in st.session_state:
        st.session_state[name] = default
if st.session_state.mode not in ('local', 'rag'):
    st.session_state.mode = 'local'

lang = st.session_state.ui_language
st.set_page_config(page_title=tr(lang, 'page_title'), page_icon=':material/article:', layout='wide',
                   initial_sidebar_state='auto')
st.html('<style>'+(ROOT/'assets/styles.css').read_text(encoding='utf-8')+'</style>')
brand_data = base64.b64encode((ROOT/'assets/brand.svg').read_bytes()).decode('ascii')
st.html('<div class="site-brand"><img alt="FinLens" src="data:image/svg+xml;base64,'
        +brand_data+'"></div>')

# Keep the language selector and project credit together in the top bar.
with st.container(key='language_toolbar', horizontal=True, vertical_alignment='center', gap='small'):
    st.selectbox(tr(lang, 'interface_language'), list(LANGUAGES), format_func=LANGUAGES.get,
                  key='ui_language', label_visibility='collapsed', width=160)
    st.html('<span class="project-credit">Hà Nhi-Nhóm 2</span>')


def t(key, **values):
    return tr(lang, key, **values)


def sync_setting(setting, widget_key):
    st.session_state[setting] = st.session_state[widget_key]


def localized_selection(label, setting, options, formatter, help_text, width='stretch'):
    # Remount formatted selections on locale changes. Some frontend versions
    # retain the old selected label even when format_func returns new labels.
    widget_key = f'{setting}_{lang}'
    st.session_state[widget_key] = st.session_state[setting]
    return st.selectbox(label, options, format_func=formatter, key=widget_key,
                        help=help_text, on_change=sync_setting, args=(setting, widget_key), width=width)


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


with st.container(key='editorial_header'):
    st.badge(t('masthead'), color='red')
    st.title(t('title'))
    st.markdown(t('deck'))

with st.container(key='upload_panel'):
    st.subheader(t('documents_heading'))
    uploads = st.file_uploader(t('upload'), type=['txt', 'pdf'], accept_multiple_files=True,
                               key=f'uploads_{st.session_state.uploader_version}',
                               on_change=use_uploaded_documents, help=t('upload_help'))
    st.caption(t('upload_auto'))
    with st.expander(t('sample_report'), icon=':material/science:'):
        demo = st.checkbox(t('demo'), key='use_demo')

with st.sidebar:
    st.subheader(t('workspace'))
    mode = localized_selection(t('mode'), 'mode', ['local', 'rag'],
                               lambda value: t('local_mode' if value == 'local' else 'rag_mode'), t('mode_help'))
    online = mode == 'rag'
    api_key, model, consent = os.getenv('OPENAI_API_KEY', ''), 'gpt-4o-mini', False
    if online:
        with st.expander(t('ai_settings'), expanded=True, icon=':material/settings:'):
            api_key = st.text_input(t('api_key'), type='password', value=api_key, key='api_key')
            model = st.text_input(t('model'), value=model, key='model')
            st.caption(t('api_notice'))
            consent = st.checkbox(t('consent'), key='api_consent')
    else:
        st.caption(t('local_notice'))
    with st.expander(t('retrieval_settings'), icon=':material/tune:'):
        k = st.slider(t('top_k'), 1, 8, 4, key='top_k')
        threshold = st.slider(t('threshold'), 0.0, 1.0, .2, .05, disabled=not online, key='threshold')
        size = st.select_slider(t('chunk_size'), options=[600, 900, 1200, 1500], value=900, key='chunk_size')
        st.caption(t('chunk_help'))
    st.button(t('reset'), icon=':material/delete_outline:', width='stretch', on_click=reset_session, key='reset')


files = [(file.name, file.getvalue()) for file in (uploads or [])]
if demo:
    path = sample_file(st.session_state.demo_language)
    files.append((path.name, path.read_bytes()))
signature = fingerprint(files, online, size, 120)
# Rebuild only when document content or index settings change. Never retry a
# failed API request on unrelated UI reruns; expose an explicit retry instead.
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
    configured = not online or bool(api_key.strip() and model.strip() and consent)
    if not configured:
        st.info(t('need_ai'))
    else:
        # A changed credential/configuration unlocks one new attempt without
        # retaining the API key itself as part of the attempt identifier.
        import hashlib
        credentials = hashlib.sha256(api_key.encode()).hexdigest() if online else ''
        attempt = (signature, credentials, model if online else '')
        if st.session_state.get('build_attempt') != attempt:
            st.session_state.build_attempt = attempt
            st.session_state.pop('build_failure', None)
            try:
                with st.spinner(t('building')):
                    index = prepare_index(files, online, api_key, size, 120)
                    st.session_state.index = index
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
can_ask = ready and (not online or bool(api_key.strip() and model.strip() and consent))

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
        chat_tab, docs_tab, guide_tab = st.tabs([t('tab_chat'), t('tab_docs'), t('tab_guide')])
        with chat_tab:
            st.header(t('chat_heading'))
            st.markdown(t('chat_deck'))
            with st.expander(t('answer_options'), expanded=False, icon=':material/tune:'):
                with st.popover(t('scope'), icon=':material/filter_alt:'):
                    names = [d.name for d in index.documents] if ready else []
                    sources = st.multiselect(t('sources'), names, default=names, disabled=not ready,
                                             key=f'sources_{st.session_state.source_version}_{signature[:12]}_{ready}')
                    st.caption(t('scope_help'))
                localized_selection(t('answer_language'), 'answer_language', ['auto', 'vi', 'en', 'zh'],
                                    lambda value: t('follow_interface') if value == 'auto' else LANGUAGES[value],
                                    t('language_help'), width=240)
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
            if ready and online and not can_ask:
                st.caption(t('need_ai'))
            question = typed_question or pending_question
            if question and can_ask and sources:
                question = question.strip()
                target_language = resolve_answer_language(question, st.session_state.answer_language, lang)
                try:
                    start = time.perf_counter()
                    with conversation:
                        with st.spinner(t('answering')):
                            hits = retrieve(index, question, api_key, k, threshold, sources)
                            answer = (generate(question, hits, api_key, model, language=target_language) if online
                                      else preview_answer(question, hits, language=target_language))
                    st.session_state.messages.extend([
                        {'role': 'user', 'content': question},
                        {'role': 'assistant', 'content': answer, 'hits': hits, 'online': online,
                         'language': target_language, 'seconds': time.perf_counter() - start},
                    ])
                    st.rerun()
                except Exception as exc:
                    st.error(error_text(exc, lang))
                    st.caption(t('question_not_saved'))
            if st.session_state.messages:
                with st.container(horizontal=True):
                    st.download_button(t('download_chat'), export_chat(st.session_state.messages, lang),
                                       'finlens_hoi_dap.txt', mime='text/plain', icon=':material/download:')
                    if st.button(t('new_chat'), icon=':material/add_comment:', key='clear_chat'):
                        st.session_state.messages = []
                        st.session_state.preview_cache = {}
                        st.rerun()

        with docs_tab:
            st.header(t('docs_heading'))
            if index and not ready:
                st.caption(t('old_library'))
            document_library(index if ready else None, lang)
            with st.expander(t('sample_report'), icon=':material/science:'):
                st.markdown(t('sample_description'))
                sample_download(lang, st.session_state.demo_language)
        with guide_tab:
            how_it_works(lang)

    st.caption(t('footer'))
