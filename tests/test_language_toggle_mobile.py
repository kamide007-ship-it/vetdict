"""第86弾: 言語切替・スマホヘッダー・英語表示の回帰テスト。"""

import re
from pathlib import Path

from api.emergency_protocols import EMERGENCY_PROTOCOLS

ROOT = Path(__file__).resolve().parents[1]
APP_JS = (ROOT / "static" / "js" / "app.js").read_text(encoding="utf-8")
CSS = (ROOT / "static" / "css" / "main.css").read_text(encoding="utf-8")
HEADER = (ROOT / "templates" / "partials" / "_header.html").read_text(encoding="utf-8")
JAPANESE = re.compile(r"[ぁ-んァ-ヶ一-龠]")


def test_language_buttons_are_labelled_in_their_own_language():
    assert re.search(r'data-lang="ja"[^>]*>日本語<', HEADER)
    assert re.search(r'data-lang="en"[^>]*>English<', HEADER)


def test_lang_query_param_is_honoured():
    setup = APP_JS[APP_JS.index("function setupLanguageToggle") :][:2500]
    assert 'URLSearchParams(location.search).get("lang")' in setup
    assert "renderResults(_lastAnalysis)" in setup


def test_mobile_header_wraps_and_filters_do_not_overlap():
    assert ".header-inner{flex-wrap:wrap" in CSS
    assert "#searchFilterBtn{right:38px}" in CSS


def test_every_emergency_time_target_has_english():
    for protocol in EMERGENCY_PROTOCOLS:
        for step in protocol.get("steps", []):
            if step.get("time_target"):
                assert not JAPANESE.search(step["time_target_en"]), step["time_target"]
