"""Navigation must preserve uploaded evidence, scope and the conversation."""
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


class NavigationTests(unittest.TestCase):
    def test_pages_and_compact_sidebar_keep_workspace_and_scope(self):
        uploads = [SimpleNamespace(name='source_en.txt', getvalue=lambda: b'Net revenue was 500 billion VND.'),
                   SimpleNamespace(name='source_vi.txt', getvalue=lambda: 'Doanh thu thuần đạt 500 tỷ đồng.'.encode())]
        with patch('streamlit.file_uploader', return_value=uploads):
            app = AppTest.from_file(str(ROOT/'app.py'), default_timeout=20).run()
            app.multiselect[0].set_value(['source_en.txt']).run()
            app.chat_input[0].set_value('What was net revenue?').run()
            self.assertFalse(app.exception)
            signature = app.session_state['index'].signature
            messages = list(app.session_state['messages'])
            app.button(key='toggle-sidebar').click().run()
            self.assertTrue(app.session_state['sidebar-compact'])
            for target in ['docs', 'guide', 'chat']:
                app.button(key='nav-'+target).click().run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state['index'].signature, signature)
                self.assertEqual(app.session_state['messages'], messages)
            self.assertEqual(app.multiselect[0].value, ['source_en.txt'])
            app.button(key='toggle-sidebar').click().run()
            self.assertFalse(app.session_state['sidebar-compact'])
            self.assertEqual(app.session_state['index'].signature, signature)
