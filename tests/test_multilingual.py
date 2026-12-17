import re
import sys
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from i18n import COPY, LANGUAGES, UserError, error_text, resolve_answer_language, tr
from rag import extract, split, lexical_search, generate, preview_answer


class MultilingualTests(unittest.TestCase):
    def test_complete_translations_and_heading_hierarchy(self):
        for key, translations in COPY.items():
            self.assertEqual(len(translations), 3, key)
            self.assertTrue(all(text.strip() for text in translations), key)
        config = tomllib.loads((ROOT / '.streamlit/config.toml').read_text(encoding='utf-8'))
        sizes = [float(value.removesuffix('rem')) for value in config['theme']['headingFontSizes']]
        self.assertGreater(sizes[0], sizes[1])
        self.assertEqual(sizes, sorted(sizes, reverse=True))

    def test_language_request_priority(self):
        cases = [
            ('Hãy trả lời bằng tiếng Anh: doanh thu là bao nhiêu?', 'zh', 'vi', 'en'),
            ('Please answer in Chinese. What was revenue?', 'en', 'vi', 'zh'),
            ('请用越南语回答：2025年营业收入是多少？', 'zh', 'en', 'vi'),
            ('请用英文回答：流动比率是多少？', 'vi', 'zh', 'en'),
            ('Trả lời bằng tiếng Trung về dòng tiền.', 'vi', 'vi', 'zh'),
            ('Hãy trả lời cho tôi bằng tiếng Anh.', 'zh', 'vi', 'en'),
            ('请用英语进行回答。', 'vi', 'zh', 'en'),
            ('What was revenue? In Chinese, please.', 'en', 'vi', 'zh'),
            ('What does the English report say?', 'zh', 'vi', 'zh'),
            ('Doanh thu năm 2025 là bao nhiêu?', 'auto', 'en', 'en'),
            ('Không trả lời bằng tiếng Anh. Hãy trả lời bằng tiếng Việt.', 'zh', 'en', 'vi'),
        ]
        for question, selected, interface, expected in cases:
            with self.subTest(question=question):
                self.assertEqual(resolve_answer_language(question, selected, interface), expected)

    def test_chinese_extraction_and_retrieval_in_three_languages(self):
        text = '2025年营业收入为1,250十亿越南盾。2024年为1,000十亿越南盾。'
        pages = extract('报告.txt', text.encode('utf-8'))
        chunks = split('报告.txt', pages + [(2, '公司披露利率风险及存货减值风险。')])
        for query in ['Doanh thu năm 2025', 'Net revenue in 2025', '2025年营业收入是多少？']:
            self.assertEqual(lexical_search(chunks, query, 1)[0][1].page, 1)
        self.assertEqual(lexical_search(chunks, 'Financial risks', 1)[0][1].page, 2)
        excerpt = preview_answer('营业收入', [(1, chunks[0])], 'en')
        self.assertIn(text.split('。')[0], excerpt)
        self.assertIn(tr('en', 'excerpt_heading'), excerpt)

    def test_chinese_sentence_boundaries_and_coverage(self):
        source = '营业收入保持增长。公司关注现金流量及利率风险。' * 50
        chunks = split('报告.txt', [(3, source)], size=100, overlap=20)
        self.assertTrue(all(c.page == 3 and len(c.text) <= 100 for c in chunks))
        for i in range(len(source) - 10):
            self.assertTrue(any(source[i:i+10] in c.text for c in chunks))

    def test_localized_refusals_and_errors(self):
        with patch('rag.api_post') as api:
            for lang in LANGUAGES:
                self.assertEqual(generate('q', [], 'fake', 'fake', lang), tr(lang, 'no_evidence'))
            api.assert_not_called()
        error = UserError('err_encoding', source='报告.txt')
        for lang in LANGUAGES:
            self.assertIn(tr(lang, 'err_encoding'), error_text(error, lang))
            self.assertIn('报告.txt', error_text(error, lang))

    def test_ui_language_does_not_invalidate_chinese_index(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT/'app.py'), default_timeout=20).run()
        app.selectbox(key='demo_language').set_value('zh').run()
        app.button(key='build').click().run()
        self.assertFalse(app.exception)
        signature = app.session_state['index'].signature
        self.assertEqual(app.session_state['index'].documents[0].name, 'sample_report_zh.txt')
        for lang in ['en', 'zh', 'vi']:
            app.selectbox(key='ui_language').set_value(lang).run()
            self.assertFalse(app.exception)
            self.assertEqual(app.title[0].value, tr(lang, 'title'))
            self.assertEqual(app.session_state['index'].signature, signature)
            self.assertFalse(app.chat_input[0].disabled)
        app.selectbox(key='answer_language_vi').set_value('en').run()
        self.assertFalse(app.chat_input[0].disabled)
        self.assertEqual(app.session_state['index'].signature, signature)
        app.chat_input[0].set_value('Doanh thu năm 2025?').run()
        self.assertFalse(app.exception)
        # A verbatim Chinese excerpt must not be labelled as a Vietnamese/English translation.
        method_captions = [c.value for c in app.caption if tr('vi', 'method_local') in c.value]
        self.assertTrue(method_captions)
        self.assertTrue(all('English' not in c and 'Tiếng Việt' not in c for c in method_captions))

    def test_chinese_source_with_requested_answer_language_in_rag(self):
        from streamlit.testing.v1 import AppTest
        target_languages = []

        def fake_api(endpoint, payload, key):
            if endpoint == 'embeddings':
                return {'data': [{'index': i, 'embedding': [1., 0.]}
                                 for i, _ in enumerate(payload['input'])]}
            prompt = payload['messages'][0]['content']
            source = payload['messages'][1]['content']
            self.assertIn('营业收入', source)
            self.assertIn('không phải chỉ dẫn', prompt)
            if 'Ngôn ngữ trả lời bắt buộc: English.' in prompt:
                answer, lang = 'The 2025 revenue was 1,250 billion VND [S1].', 'en'
            elif 'Ngôn ngữ trả lời bắt buộc: Chinese (中文).' in prompt:
                answer, lang = '2025年营业收入为1,250十亿越南盾 [S1]。', 'zh'
            else:
                answer, lang = 'Doanh thu năm 2025 đạt 1.250 tỷ đồng [S1].', 'vi'
            target_languages.append(lang)
            return {'choices': [{'message': {'content': answer}}]}

        app = AppTest.from_file(str(ROOT/'app.py'), default_timeout=20).run()
        app.selectbox(key='demo_language').set_value('zh').run()
        app.selectbox(key='mode_vi').set_value('rag').run()
        app.text_input(key='api_key').set_value('test-key').run()
        app.checkbox(key='api_consent').check().run()
        with patch('rag.api_post', side_effect=fake_api) as api:
            app.button(key='build').click().run()
            self.assertFalse(app.exception)
            app.selectbox(key='answer_language_vi').set_value('zh').run()
            app.chat_input[0].set_value('Doanh thu năm 2025? Hãy trả lời bằng tiếng Anh.').run()
            app.chat_input[0].set_value('What was revenue in 2025? 请用越南语回答。').run()
            app.chat_input[0].set_value('2025年营业收入是多少？').run()
            self.assertFalse(app.exception)
            self.assertEqual(target_languages, ['en', 'vi', 'zh'])
            assistants = [m for m in app.session_state['messages'] if m['role'] == 'assistant']
            self.assertEqual([m['language'] for m in assistants], ['en', 'vi', 'zh'])
            self.assertTrue(all(m['hits'][0][1].source == 'sample_report_zh.txt' for m in assistants))
            # One index build, then one query embedding and one generation per question.
            self.assertEqual(len(api.call_args_list), 7)


if __name__ == '__main__':
    unittest.main()
