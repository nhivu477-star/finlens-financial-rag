import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rag import extract, split, lexical_search, prepare_index, fingerprint, retrieve, preview_answer


class PipelineTests(unittest.TestCase):
    def test_financial_retrieval(self):
        chunks=split('report.txt',[(1,'Doanh thu thuần năm 2025 đạt 1250 tỷ đồng.'),
                                   (2,'Rủi ro lãi suất ảnh hưởng chi phí vay.')])
        self.assertEqual(lexical_search(chunks,'doanh thu năm 2025')[0][1].page,1)
        self.assertEqual(lexical_search(chunks,'rủi ro lãi suất')[0][1].page,2)
        self.assertEqual(lexical_search(chunks,'bitcoin'),[])

    def test_chunk_coverage(self):
        text='Tài liệu tài chính. '*200
        chunks=split('r.txt',[(3,text)],size=100,overlap=20)
        self.assertTrue(all(c.page==3 and len(c.text)<=100 for c in chunks))
        self.assertTrue(chunks[-1].text.endswith('chính.'))

    def test_index_filters_and_signatures(self):
        files=[('a.txt','Doanh thu 100 tỷ đồng.'.encode()),('b.txt','Doanh thu 200 tỷ đồng.'.encode())]
        index=prepare_index(files)
        self.assertEqual([c.source for _,c in retrieve(index,'doanh thu',sources=['b.txt'])],['b.txt'])
        self.assertNotEqual(index.signature,fingerprint(files,size=1200))
        with self.assertRaises(ValueError):
            prepare_index(files+[files[0]])
        with self.assertRaises(ValueError):
            retrieve(index,' ')

    def test_invalid_inputs(self):
        for name,content in [('a.docx',b'a'),('a.txt',b'\xff'),('empty.txt',b' '),('a.pdf',b'not a pdf')]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                extract(name,content)
        with self.assertRaises(ValueError):
            prepare_index([])

    def test_uploads_replace_samples_and_language_change_does_not_reindex(self):
        from streamlit.testing.v1 import AppTest
        uploads=[SimpleNamespace(name='private.txt',getvalue=lambda:b'Net revenue in 2025 was 500 billion VND.')]
        with patch('streamlit.file_uploader',return_value=uploads),patch('rag.prepare_index',wraps=prepare_index) as build:
            app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=20).run()
            self.assertFalse(app.exception)
            self.assertEqual([d.name for d in app.session_state['index'].documents],['private.txt'])
            app.selectbox(key='ui_language').set_value('en').run()
            self.assertEqual(build.call_count,1)
            app.chat_input[0].set_value('What was revenue in 2025?').run()
            self.assertIn('500',app.session_state['messages'][-1]['content'])
            self.assertFalse(app.exception)

    def test_failed_auto_processing_requires_retry(self):
        from streamlit.testing.v1 import AppTest
        with patch('streamlit.file_uploader',return_value=[SimpleNamespace(name='broken.txt',getvalue=lambda:b'\xff')]),patch('rag.prepare_index',wraps=prepare_index) as build:
            app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=20).run()
            self.assertTrue(app.error)
            self.assertTrue(app.chat_input[0].disabled)
            app.run()
            self.assertEqual(build.call_count,1)
            app.button(key='retry_build').click().run()
            self.assertEqual(build.call_count,2)
            self.assertFalse(app.exception)

    def test_reset_clears_sources_and_messages(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=20).run()
        app.button(key='sample_0').click().run()
        self.assertEqual(len(app.session_state['messages']),2)
        app.button(key='reset').click().run()
        self.assertFalse(app.exception)
        self.assertIsNone(app.session_state['index'])
        self.assertEqual(app.session_state['messages'],[])
        self.assertTrue(app.chat_input[0].disabled)
