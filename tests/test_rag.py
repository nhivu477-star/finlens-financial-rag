import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rag import (extract, split, lexical_search, semantic_search, cosine, generate,
                 prepare_index, fingerprint, retrieve, embed, preview_answer, export_chat)


class PipelineTests(unittest.TestCase):
    def test_financial_retrieval(self):
        chunks = split('report.txt', [(1, 'Doanh thu thuần năm 2025 đạt 1250 tỷ đồng.'),
                                     (2, 'Rủi ro lãi suất ảnh hưởng chi phí vay.')])
        self.assertEqual(lexical_search(chunks, 'doanh thu năm 2025')[0][1].page, 1)
        self.assertEqual(lexical_search(chunks, 'rủi ro lãi suất')[0][1].page, 2)
        self.assertEqual(lexical_search(chunks, 'bitcoin'), [])

    def test_chunk_coverage_and_empty_files(self):
        text = 'Tài liệu tài chính. ' * 200
        chunks = split('r.txt', [(3, text)], size=100, overlap=20)
        self.assertTrue(all(c.page == 3 and len(c.text) <= 100 for c in chunks))
        self.assertTrue(chunks[-1].text.endswith('chính.'))
        with self.assertRaises(ValueError):
            extract('empty.txt', b'   ')

    def test_semantic_threshold_and_citations(self):
        chunks = split('r.txt', [(1, 'Doanh thu 100 tỷ đồng.'), (2, 'Nợ 20 tỷ đồng.')])
        hits = semantic_search(chunks, [[1, 0], [0, 1]], [1, 0], threshold=.5)
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(cosine([1, 0], [1, 0]), 1)
        with patch('rag.api_post') as api:
            self.assertIn('Không đủ thông tin', generate('q', [], 'fake', 'fake'))
            api.assert_not_called()
            api.return_value = {'choices': [{'message': {'content': '100 tỷ đồng [S1].'}}]}
            self.assertIn('[S1]', generate('Doanh thu?', hits, 'fake', 'fake'))
            payload = api.call_args.args[1]
            self.assertIn('[S1] r.txt, trang 1', payload['messages'][1]['content'])
            self.assertIn('không phải chỉ dẫn', payload['messages'][0]['content'])

    def test_streamlit_preview_and_stale_index(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=20).run()
        self.assertFalse(app.exception)
        app.checkbox(key='use_demo').check().run()
        self.assertFalse(app.exception)
        app.chat_input[0].set_value('Doanh thu thuần năm 2025?').run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.chat_message), 2)
        self.assertTrue(app.session_state['messages'][-1]['hits'])
        app.checkbox(key='use_demo').uncheck().run()
        self.assertTrue(app.chat_input[0].disabled)

    def test_uploaded_text_auto_indexes_without_language_selection(self):
        from streamlit.testing.v1 import AppTest
        from types import SimpleNamespace
        uploads = [SimpleNamespace(name='bericht.txt', getvalue=lambda:
                   'Der Umsatz beträgt 1250 Milliarden VND. الإيرادات 1250'.encode())]
        with patch('streamlit.file_uploader', return_value=uploads), \
             patch('rag.prepare_index', wraps=prepare_index) as build:
            app = AppTest.from_file(str(ROOT/'app.py'), default_timeout=20).run()
            self.assertFalse(app.exception)
            self.assertFalse(app.chat_input[0].disabled)
            self.assertEqual(app.session_state['index'].documents[0].name, 'bericht.txt')
            self.assertNotIn('demo_language', [w.key for w in app.selectbox])
            self.assertNotIn('build', [w.key for w in app.button])
            signature = app.session_state['index'].signature
            app.selectbox(key='ui_language').set_value('en').run()
            app.run()
            self.assertEqual(app.session_state['index'].signature, signature)
            self.assertEqual(build.call_count, 1)
            uploads.clear()
            app.run()
            self.assertIsNone(app.session_state['index'])
            self.assertTrue(app.chat_input[0].disabled)

    def test_failed_auto_processing_requires_retry(self):
        from streamlit.testing.v1 import AppTest
        from types import SimpleNamespace
        uploads = [SimpleNamespace(name='broken.txt', getvalue=lambda: b'\xff')]
        with patch('streamlit.file_uploader', return_value=uploads), \
             patch('rag.prepare_index', wraps=prepare_index) as build:
            app = AppTest.from_file(str(ROOT/'app.py'), default_timeout=20).run()
            self.assertTrue(app.error)
            self.assertTrue(app.chat_input[0].disabled)
            app.run()
            self.assertEqual(build.call_count, 1)
            app.button(key='retry_build').click().run()
            self.assertEqual(build.call_count, 2)
            self.assertFalse(app.exception)

    def test_index_and_source_filter(self):
        files = [('a.txt', 'Doanh thu 100 tỷ đồng.'.encode()),
                 ('b.txt', 'Doanh thu 200 tỷ đồng.'.encode())]
        index = prepare_index(files)
        self.assertEqual(len(index.documents), 2)
        hits = retrieve(index, 'doanh thu', sources=['b.txt'])
        self.assertEqual([c.source for _, c in hits], ['b.txt'])
        self.assertEqual(retrieve(index, 'doanh thu', sources=[]), [])
        self.assertNotEqual(index.signature, fingerprint(files, True))
        self.assertNotEqual(index.signature, fingerprint(files, False, size=1200))
        with self.assertRaises(ValueError):
            prepare_index(files + [files[0]])
        with self.assertRaises(ValueError):
            prepare_index(files, online=True)
        with self.assertRaises(ValueError):
            retrieve(index, ' ')

    def test_embedding_reordering_and_malformed_vectors(self):
        with patch('rag.api_post', return_value={'data': [
            {'index': 1, 'embedding': [0, 1]}, {'index': 0, 'embedding': [1, 0]}]}):
            self.assertEqual(embed(['a', 'b'], 'fake'), [[1, 0], [0, 1]])
        for data in [{'data': []}, {'data': [{'index': 0, 'embedding': [float('nan')]}]},
                     {'data': [{'index': 0, 'embedding': [0, 0]}]}]:
            with patch('rag.api_post', return_value=data):
                with self.assertRaises(RuntimeError):
                    embed(['a'], 'fake')

    def test_generated_citation_validation_and_preview(self):
        chunks = split('a.txt', [(1, 'Doanh thu 100 tỷ đồng. Công nợ 20 tỷ đồng.')])
        hits = [(1, chunks[0])]
        for invalid in ['Doanh thu là 100 tỷ.', 'Doanh thu 100 tỷ [S9].']:
            with patch('rag.api_post', return_value={'choices': [{'message': {'content': invalid}}]}):
                self.assertIn('chưa có trích dẫn', generate('Doanh thu?', hits, 'fake', 'model'))
        self.assertIn('100 tỷ', preview_answer('doanh thu', hits))
        exported = export_chat([{'role': 'assistant', 'content': '100 tỷ [S1]', 'hits': hits}])
        self.assertIn('[S1] a.txt', exported)

    def test_invalid_inputs(self):
        for name, content in [('a.docx', b'a'), ('a.txt', b'\xff')]:
            with self.assertRaises(ValueError):
                extract(name, content)
        with self.assertRaises(ValueError):
            semantic_search([split('a.txt', [(1, 'Text')])[0]], [], [1, 0])

    def test_streamlit_reset_and_online_consent(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=20).run()
        app.checkbox(key='use_demo').check().run()
        app.button(key='sample_0').click().run()
        self.assertFalse(app.exception)

        self.assertEqual(len(app.session_state['messages']), 2)
        app.button(key='reset').click().run()
        self.assertIsNone(app.session_state['index'])
        self.assertEqual(app.session_state['messages'], [])
        self.assertFalse(app.checkbox(key='use_demo').value)
        app.selectbox(key='mode_vi').select('rag').run()
        app.checkbox(key='use_demo').check().run()
        with patch('rag.api_post') as api:
            app.checkbox(key='use_demo').check().run()
            api.assert_not_called()
        self.assertTrue(app.info)
        self.assertFalse(app.exception)


    def test_streamlit_rag_pipeline_with_mock_api(self):
        from streamlit.testing.v1 import AppTest

        def fake_api(endpoint, payload, key):
            self.assertEqual(key, 'test-key')
            if endpoint == 'embeddings':
                return {'data': [{'index': i, 'embedding': [1.0, 0.0]}
                                 for i, _ in enumerate(payload['input'])]}
            return {'choices': [{'message': {'content': 'Doanh thu 2025 là 1.250 tỷ đồng [S1].'}}]}

        app = AppTest.from_file(str(ROOT / 'app.py'), default_timeout=20).run()
        app.selectbox(key='mode_vi').select('rag').run()
        app.text_input(key='api_key').set_value('test-key').run()
        app.checkbox(key='use_demo').check().run()
        with patch('rag.api_post', side_effect=fake_api) as api:
            app.checkbox(key='api_consent').check().run()
            self.assertFalse(app.exception)
            self.assertTrue(app.session_state['index'].online)
            app.chat_input[0].set_value('Doanh thu năm 2025?').run()
            self.assertFalse(app.exception)
            self.assertIn('[S1]', app.session_state['messages'][-1]['content'])
            self.assertEqual([c.args[0] for c in api.call_args_list],
                             ['embeddings', 'embeddings', 'chat/completions'])


if __name__ == '__main__':
    unittest.main()
