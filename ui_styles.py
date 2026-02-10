"""CSS styles for the DuckDoc Streamlit app."""

from __future__ import annotations

import base64
from pathlib import Path


def _load_bg_image_css() -> str:
    assets_dir = Path(__file__).resolve().parent / "assets"
    image_path = assets_dir / "duck_bg.jpg"
    if not image_path.exists():
        return ""
    data = image_path.read_bytes()
    b64 = base64.b64encode(data).decode("utf-8")
    return f"""
<style>
.stApp {{
    background: url("data:image/jpg;base64,{b64}") no-repeat center center fixed;
    background-size: cover;
    color: #3b3b3b;
}}
</style>
"""


_BG_IMAGE_CSS = _load_bg_image_css()

APP_CSS = """
<style>
.stApp {
    background: linear-gradient(180deg, #FFF8C9 0%, #FFF2A8 100%);
    color: #3b3b3b;
}

h1, h2, h3, h4 {
    color: #2d2a26;
}

.duck-bubble {
    background: #FFF3B0;
    border: 2px solid #F2D86E;
    border-radius: 18px 18px 18px 6px;
    padding: 12px 16px;
    margin: 8px 0 12px 0;
    box-shadow: 0 2px 0 rgba(0,0,0,0.05);
}

.user-bubble {
    background: #FFFFFF;
    border: 2px solid #F2D86E;
    border-radius: 18px 18px 6px 18px;
    padding: 12px 16px;
    margin: 8px 0 12px 0;
    box-shadow: 0 2px 0 rgba(0,0,0,0.05);
}

.stButton > button {
    background: #FFD36A;
    color: #2d2a26;
    border: 2px solid #F2B83B;
    border-radius: 999px;
    padding: 0.45rem 1.2rem;
    font-weight: 600;
}

.stDownloadButton > button {
    background: #FFE08D;
    color: #2d2a26;
    border: 2px solid #F2B83B;
    border-radius: 999px;
    padding: 0.45rem 1.2rem;
    font-weight: 600;
}

.stTextArea textarea {
    border-radius: 12px;
    border: 2px solid #F2D86E;
    background: #FFFDF2;
}

.stChatMessage div[data-testid="stChatMessageContent"] {
    background: rgba(255, 255, 255, 0.78);
    border: 1px solid rgba(0, 0, 0, 0.08);
    border-radius: 16px;
    padding: 10px 12px;
    backdrop-filter: blur(3px);
}

small, .caption {
    color: #6b5f3a;
}
</style>
"""

if _BG_IMAGE_CSS:
    APP_CSS = APP_CSS + _BG_IMAGE_CSS
