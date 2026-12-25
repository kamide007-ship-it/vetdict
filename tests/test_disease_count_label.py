"""The figure on the top page must follow the real number of diseases."""

from __future__ import annotations

import json
import re
from pathlib import Path

from api.disease_count import COUNT_PATH, disease_count_label, label_for
from scripts.update_disease_count import STATIC_FILES, count_by_species

ROOT = Path(__file__).resolve().parent.parent


def test_label_rounds_down():
    assert label_for(6525) == "6,500+"
    assert label_for(6599) == "6,500+"
    assert label_for(7000, plus=False) == "7,000"


def test_count_file_matches_the_species_modules():
    saved = json.loads(COUNT_PATH.read_text(encoding="utf-8"))
    live = count_by_species()
    assert saved["species"] == live, "Run: python scripts/update_disease_count.py"
    assert saved["total"] == sum(live.values())


def test_static_files_show_the_current_figure():
    for rel, pattern in STATIC_FILES.items():
        shown = set(re.findall(pattern, (ROOT / rel).read_text(encoding="utf-8")))
        assert shown == {disease_count_label()}, f"{rel}: run scripts/update_disease_count.py"


def test_top_page_shows_the_current_figure():
    from api.vetdict_api import app

    html = app.test_client().get("/").get_data(as_text=True)
    label = disease_count_label()
    assert f'data-diseases="{label}"' in html
    assert f"{label}疾患" in html
    assert set(re.findall(r"([\d,]+\+)疾患", html)) == {label}
    js = (ROOT / "static/js/app.js").read_text(encoding="utf-8")
    assert not re.search(r"\d,\d00\+ ?(疾患|diseases)", js), "app.js must not hard-code the count"


def test_fallback_app_renders_the_top_page():
    """app.py falls back to showdog_api, which renders the same index.html."""
    from api.showdog_api import app

    page = app.test_client().get("/")
    assert page.status_code == 200
    assert disease_count_label() in page.get_data(as_text=True)
