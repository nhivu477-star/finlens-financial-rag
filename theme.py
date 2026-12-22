"""Local typography and application shell, shared with the doFiin design style."""
from base64 import b64encode
from functools import lru_cache
from pathlib import Path
from html import escape

import streamlit as st

ASSETS = Path(__file__).parent / 'assets'


@lru_cache(maxsize=1)
def font_faces():
    ranges = {
        'latin': 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD',
        'vietnamese': 'U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+0300-0301,U+0303-0304,U+0308-0309,U+0323,U+0329,U+1EA0-1EF9,U+20AB',
    }
    faces = []
    for family, weights in [('geist', [400, 500, 600]), ('space-grotesk', [600])]:
        for weight in weights:
            for subset, unicode_range in ranges.items():
                data = b64encode((ASSETS/'fonts'/f'{family}-{subset}-{weight}-normal.woff2').read_bytes()).decode()
                faces.append(f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:normal;font-display:swap;src:url(data:font/woff2;base64,{data}) format('woff2');unicode-range:{unicode_range};}}")
    return ''.join(faces)


def apply_theme():
    st.html('<style>'+font_faces()+(ASSETS/'styles.css').read_text()+'</style>')


def brand(compact=False):
    return f'<div class="fin-brand{" fin-compact" if compact else ""}"><span class="fin-mark" aria-hidden="true"><i></i><i></i><i></i></span><span class="fin-brand-name">FinLens</span></div>'


def masthead(language):
    workspace = 'Không gian tài liệu' if language == 'vi' else 'Document workspace'
    local = 'Tra cứu cục bộ' if language == 'vi' else 'Local search'
    st.html(f'<div class="fin-masthead"><div class="fin-masthead-left">{brand()}<span class="fin-divider"></span><span class="fin-workspace">{escape(workspace)}</span></div><span class="fin-status"><i></i>{local}</span></div>')
