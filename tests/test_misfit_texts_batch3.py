"""Texts of another disease must not come back on the pages."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from api.species.reviewed_texts import get_text, load_species

ROOT = Path(__file__).resolve().parents[1]
BATCH3 = json.loads((ROOT / "scripts/template_elimination/misfit_texts_batch3.json").read_text(encoding="utf-8"))
FLEA_TEMPLATE = "の予防はアレルゲン管理と環境衛生が中心"
OLD_LUGOL = re.compile(r"(1 drop|1滴)[^.。;；]{0,40}30 ?m[lL](?!/)|30 ?m[lL](?!/)[^.。;；]{0,25}(1 drop|1滴)")


@pytest.mark.parametrize("species", sorted(BATCH3))
def test_reviewed_texts_reach_the_page(species):
    served = {get_text(d, "name", "en"): d for d in load_species(species)}
    for name, fields in BATCH3[species].items():
        for field, (ja, en) in fields.items():
            assert get_text(served[name], field, "ja") == ja, (name, field)
            assert get_text(served[name], field, "en") == en, (name, field)
    assert not [n for n, d in served.items() if FLEA_TEMPLATE in get_text(d, "prevention", "ja")]


@pytest.mark.parametrize(
    "species", ["bird", "parakeet", "parrot", "snake", "lizard", "tortoise", "reptile", "amphibian"]
)
def test_no_mammal_neutering_advice(species):
    """Early spaying against mammary tumours is advice for dogs and cats."""
    assert not [
        get_text(d, "name", "en") for d in load_species(species) if "早期避妊" in get_text(d, "prevention", "ja")
    ]


@pytest.mark.parametrize("species", ["bird", "parakeet", "parrot"])
def test_bird_goitre_iodine_dose_and_drugs(species):
    """Merck: one drop of Lugol's iodine per 250 mL of drinking water; no antithyroid drug."""
    for disease in load_species(species):
        name = get_text(disease, "name", "en")
        for lang in ("ja", "en"):
            text = get_text(disease, "treatment", lang)
            if re.search(r"ルゴール|Lugol", text):
                assert not OLD_LUGOL.search(text), (name, lang)
            if re.search(r"Goit|Iodine", name):
                assert not re.search(r"メチマゾール|methimazole", text, re.IGNORECASE), (name, lang)
