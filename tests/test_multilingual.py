import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from i18n import COPY, LANGUAGES, UserError, error_text, resolve_answer_language, tr
from rag import prepare_index, retrieve, preview_answer, export_chat
from ui import SAMPLE_FILES, sample_file


class BilingualTests(unittest.TestCase):
    def index(self):
        return prepare_index([(sample_file(lang).name, sample_file(lang).read_bytes()) for lang in LANGUAGES])

    def test_only_two_languages_and_complete_translations(self):
        self.assertEqual(set(LANGUAGES), {'vi', 'en'})
        self.assertEqual(set(SAMPLE_FILES), {'vi', 'en'})
        self.assertEqual(len(list((ROOT/'data').glob('*.txt'))), 2)
        for key, translations in COPY.items():
            self.assertEqual(len(translations), 2, key)
            self.assertTrue(all(t.strip() for t in translations))

    def test_question_language_overrides_interface(self):
        cases = [('Doanh thu năm 2025 là bao nhiêu?', 'en', 'vi'),
                 ('What was revenue in 2025?', 'vi', 'en'),
                 ('He so thanh toan nhanh la gi?', 'en', 'vi'),
                 ('What is ROE?', 'vi', 'en'), ('Rủi ro là gì?', 'en', 'vi'),
                 ('Explain credit risk.', 'vi', 'en'), ('Dividend?', 'vi', 'en')]
        for question, interface, expected in cases:
            self.assertEqual(resolve_answer_language(question, interface=interface), expected)

    def test_same_language_evidence_and_complete_citations(self):
        index = self.index()
        for lang, question, value in [('vi','Doanh thu năm 2025 là bao nhiêu?','1.250'),
                                      ('en','What was net revenue in 2025?','1,250')]:
            hits = retrieve(index, question, language=lang)
            self.assertTrue(hits)
            self.assertTrue(all(c.source == SAMPLE_FILES[lang] for _, c in hits))
            answer = preview_answer(question, hits, lang)
            self.assertIn(value, answer)
            self.assertIn('[S1]', answer)
            self.assertIn(SAMPLE_FILES[lang], answer)
            self.assertIn(tr(lang, 'page', number=1), answer)
            self.assertIn(tr(lang, 'chunk', number=hits[0][1].number), answer)
            exported = export_chat([{'role':'assistant','content':answer,'hits':hits}],lang)
            self.assertIn(hits[0][1].text, exported)

    def test_other_language_sources_are_not_mislabeled_as_translations(self):
        index = self.index()
        hits = retrieve(index, 'Doanh thu năm 2025?', sources=[SAMPLE_FILES['en']])
        self.assertEqual(hits, [])
        self.assertEqual(preview_answer('Doanh thu?', hits, 'vi'), tr('vi','no_matches'))
        self.assertEqual(retrieve(index,'Revenue?',sources=[]), [])

    def test_both_languages_work_without_network(self):
        from streamlit.testing.v1 import AppTest
        with patch('urllib.request.urlopen', side_effect=AssertionError('Network forbidden')):
            app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=20).run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.session_state['index'].documents),2)
            self.assertFalse(app.text_input)
            self.assertFalse(any('mode' in (s.key or '') or 'answer_language' in (s.key or '') for s in app.selectbox))
            signature=app.session_state['index'].signature
            for interface, question, answer_language in [('en','Doanh thu năm 2025 là bao nhiêu?','vi'),
                                                         ('vi','What was revenue in 2025?','en')]:
                app.selectbox(key='ui_language').set_value(interface).run()
                app.chat_input[0].set_value(question).run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state['index'].signature,signature)
                message=app.session_state['messages'][-1]
                self.assertEqual(message['language'],answer_language)
                self.assertTrue(message['hits'])
                self.assertIn(SAMPLE_FILES[answer_language],message['content'])

    def test_localized_input_errors(self):
        for lang in LANGUAGES:
            self.assertIn('bad.txt',error_text(UserError('err_encoding','bad.txt'),lang))
