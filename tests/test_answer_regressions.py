"""Regressions reproduced during the Chrome acceptance pass."""
import unittest
from pathlib import Path

from i18n import resolve_answer_language, tr
from preview import evidence_spans
from rag import prepare_index, retrieve, preview_answer, export_chat

ROOT = Path(__file__).resolve().parents[1]


class AnswerRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = prepare_index([(p.name, p.read_bytes()) for p in (ROOT/'data').glob('*.txt')])

    def answer(self, question, interface='vi', **kwargs):
        language = resolve_answer_language(question, interface=interface)
        hits = retrieve(self.index, question, language=language, **kwargs)
        return language, hits, preview_answer(question, hits, language)

    def test_unrelated_entity_period_and_questions_abstain(self):
        for q in ['Doanh thu của Công ty XYZ năm 2025 là bao nhiêu?',
                  'What was An Phu’s revenue in 2030?', 'Net revenue in 2026?',
                  'Thủ đô của Pháp là gì?', 'What is the capital of France?']:
            with self.subTest(question=q):
                language, hits, answer = self.answer(q)
                self.assertEqual(hits, [])
                self.assertEqual(answer, tr(language,'no_matches'))

    def test_requested_measure_not_another_ratio(self):
        for q, expected in [('What was An Phu’s quick ratio at the end of 2025?', '1.0 times'),
                            ('Hệ số thanh toán nhanh của An Phú năm 2025 là bao nhiêu?', '1,0 lần'),
                            ('Biên lợi nhuận ròng năm 2025 của An Phú là bao nhiêu?', '12%')]:
            with self.subTest(question=q):
                _, hits, answer = self.answer(q, k=1)
                self.assertTrue(hits)
                self.assertIn(expected, answer)
                self.assertNotIn('ROE', answer)
                self.assertNotIn('cổ tức', answer)

    def test_english_questions_do_not_follow_vietnamese_interface(self):
        for q in ['Drawdown?', 'Summarize profitability.', 'Explain diversification.']:
            language, hits, answer = self.answer(q)
            self.assertEqual(language, 'en')
            self.assertTrue(hits)
            self.assertIn(tr('en','excerpt_heading'), answer)
        self.assertIn('Gross profit margin', self.answer('Summarize profitability.')[2])
        self.assertEqual(resolve_answer_language('Lai suat la gi?',interface='en'),'vi')

    def test_quote_highlights_exact_words_and_not_other_matching_figures(self):
        _, hits, answer = self.answer('What was net revenue in 2025?')
        chunk = hits[0][1]
        document = next(d for d in self.index.documents if d.name == chunk.source)
        page = document.page_texts[chunk.page-1]
        spans = evidence_spans(page,chunk,answer,'What was net revenue in 2025?')
        self.assertTrue(spans)
        marked = ' '.join(page[s.start:s.end] for s in spans)
        self.assertIn('1,250',marked)
        self.assertNotIn('25%',marked)
        self.assertNotIn('875',marked)
        self.assertIn(marked, answer)

    def test_complete_context_and_citations_keep_offsets(self):
        for question in ['What was the quick ratio in 2025?', 'Drawdown?']:
            _, hits, answer = self.answer(question)
            for _, c in hits:
                d = next(d for d in self.index.documents if d.name == c.source)
                self.assertEqual(d.page_texts[c.page-1][c.start:c.end], c.text)
            self.assertIn('[S1]',answer)

    def test_source_filter_still_limits_retrieval(self):
        _, hits, answer = self.answer('Doanh thu năm 2025?', sources=['sample_report_en.txt'])
        self.assertEqual(hits, [])
        self.assertEqual(answer, tr('vi','no_matches'))

    def test_export_is_utf8_and_contains_every_cited_source(self):
        _, hits, answer = self.answer('Doanh thu năm 2025?')
        text=export_chat([{'role':'assistant','content':answer,'hits':hits}])
        data=text.encode('utf-8-sig')
        self.assertTrue(data.startswith(b'\xef\xbb\xbf'))
        self.assertEqual(data.decode('utf-8-sig'),text)
        self.assertIn(hits[0][1].text,text)
        self.assertIn(hits[0][1].source,text)
