import hashlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from preview import (EvidenceSpan, evidence_spans, highlighted_html, locate_chunk,
                     render_pdf_page, text_sections)
from rag import prepare_index, split


def pdf_fixture():
    import pymupdf
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text((72, 72), 'An Phu financial report - 2025')
        page = doc.new_page()
        page.insert_text((72, 72), 'Net revenue in 2025 was 1,250 billion VND.')
        page.insert_text((72, 100), 'Net profit after tax was 150 billion VND.')
        page.insert_text((72, 128), 'Interest-rate risk is disclosed separately.')
        return doc.tobytes()


class PreviewTests(unittest.TestCase):
    def test_passage_offsets_align_to_original_text(self):
        raw = ('BÁO CÁO\n\nDoanh thu thuần năm 2025 đạt 1.250 tỷ đồng.\n\n' * 30).encode()
        index = prepare_index([('bao_cao.txt', raw)], size=150, overlap=30)
        doc = index.documents[0]
        self.assertEqual(doc.raw, raw)
        for chunk in index.chunks:
            self.assertEqual(doc.page_texts[chunk.page-1][chunk.start:chunk.end], chunk.text)
        later = index.chunks[-1]
        self.assertEqual(locate_chunk(doc.page_texts[0], later), (later.start, later.end))

    def test_highlights_evidence_not_unrelated_figures(self):
        text = 'Net revenue in 2025 was 1,250 billion VND. Inventory was 400 billion VND. Cash was 200 billion VND.'
        chunk = split('report.txt', [(1, text)])[0]
        spans = evidence_spans(text, chunk, 'Revenue was 1,250 billion VND [S1].', 'What was net revenue?')
        self.assertTrue(spans)
        marked = ' '.join(text[s.start:s.end] for s in spans)
        self.assertIn('1,250', marked)
        self.assertNotIn('400', marked)
        self.assertNotIn('200', marked)
        html = highlighted_html(text, spans, 'report.txt')
        self.assertIn('<mark>', html)
        self.assertIn('<strong>1,250</strong>', html)

    def test_chinese_and_safe_html(self):
        text = '2025年营业收入为1,250十亿越南盾。存货为400十亿越南盾。<script>alert(1)</script>'
        chunk = split('报告.txt', [(1, text)])[0]
        spans = evidence_spans(text, chunk, 'Doanh thu là 1,250 tỷ đồng [S1].', 'Doanh thu năm 2025?')
        html = highlighted_html(text, spans, '<img src=x onerror=alert(1)>')
        self.assertIn('1,250', html)
        self.assertIn('<mark>', html)
        self.assertNotIn('<script>', html)
        self.assertNotIn('<img ', html)
        self.assertIn('&lt;script&gt;', html)

    def test_long_text_navigation_is_lossless(self):
        text = ('An annual financial report.\n\n' * 1000) + 'END'
        sections = text_sections(text)
        self.assertGreater(len(sections), 1)
        self.assertEqual(''.join(text[a:b] for a, b in sections), text)
        self.assertTrue(all(b-a <= 6000 for a, b in sections))

    def test_pdf_preview_uses_correct_page_and_keeps_original_untouched(self):
        import pymupdf
        raw = pdf_fixture()
        digest = hashlib.sha256(raw).hexdigest()
        index = prepare_index([('financial_report.pdf', raw)])
        doc = index.documents[0]
        chunk = next(c for c in index.chunks if c.page == 2)
        spans = evidence_spans(doc.page_texts[1], chunk, 'Net revenue was 1,250 billion VND [S1].', 'Net revenue?')
        png, marked, count = render_pdf_page(doc, 2, spans)
        self.assertTrue(png.startswith(b'\x89PNG'))
        self.assertGreater(count, 0)
        self.assertEqual(hashlib.sha256(doc.raw).hexdigest(), digest)
        with pymupdf.open(stream=raw, filetype='pdf') as original:
            self.assertIsNone(original[1].first_annot)
        with pymupdf.open(stream=marked, filetype='pdf') as preview:
            self.assertEqual(len(preview), 1)
            page = preview[0]
            self.assertIn('1,250', page.get_text())
            annotation = page.first_annot
            self.assertIsNotNone(annotation)
            revenue_rect = page.search_for('Net revenue')[0]
            self.assertTrue(annotation.rect.intersects(revenue_rect))
        with self.assertRaises(ValueError):
            render_pdf_page(doc, 3, spans)

    def test_evidence_panel_is_lazy_and_opens_on_source_page(self):
        from streamlit.testing.v1 import AppTest
        raw = pdf_fixture()
        from types import SimpleNamespace
        uploader = patch('streamlit.file_uploader', return_value=[
            SimpleNamespace(name='financial_report.pdf', getvalue=lambda: raw)])
        uploader.start()
        self.addCleanup(uploader.stop)
        index = prepare_index([('financial_report.pdf', raw)])
        chunk = next(c for c in index.chunks if c.page == 2)
        question = 'What was net revenue in 2025?'
        identity = hashlib.sha256((question+'1').encode()).hexdigest()[:12]
        app = AppTest.from_file(str(ROOT/'app.py'), default_timeout=20).run()
        app.session_state['index'] = index
        app.session_state['messages'] = [
            {'role': 'user', 'content': question},
            {'role': 'assistant', 'content': 'Revenue was 1,250 billion VND [S1].',
             'hits': [(1., chunk)], 'online': True, 'language': 'en'},
        ]
        with patch('ui.render_pdf_page', wraps=render_pdf_page) as renderer:
            app.run()
            renderer.assert_not_called()
            app.session_state['evidence_'+identity] = True
            app.run()
            self.assertFalse(app.exception)
            self.assertEqual(app.number_input(key=identity+'_0_page').value, 2)
            self.assertEqual(renderer.call_count, 1)
            self.assertTrue(app.session_state['preview_cache'])
            app.session_state['evidence_'+identity] = True
            app.run()
            self.assertEqual(renderer.call_count, 1)
            app.session_state['evidence_'+identity] = True
            app.number_input(key=identity+'_0_page').set_value(1).run()
            self.assertFalse(app.exception)
            self.assertEqual(renderer.call_count, 2)
            # Language selection is in the global toolbar, not the settings sidebar.
            self.assertNotIn('ui_language', [w.key for w in app.sidebar.selectbox])
            app.session_state['evidence_'+identity] = True
            app.button(key=identity+'_expand').click().run()
            self.assertFalse(app.exception)
            self.assertTrue(app.get('dialog'))


if __name__ == '__main__':
    unittest.main()
