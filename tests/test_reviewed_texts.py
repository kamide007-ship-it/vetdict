"""Source-checked texts must be the ones the disease pages show."""

import json
import re
from pathlib import Path

import pytest

from api.species.reviewed_texts import get_text, key_of, load_species

ROOT = Path(__file__).resolve().parents[1]
REVIEWED = json.loads((ROOT / "api" / "data" / "reviewed_texts.json").read_text(encoding="utf-8"))
JAPANESE = re.compile("[ぁ-ヿ]")


@pytest.mark.parametrize("species", sorted(REVIEWED))
def test_the_site_serves_the_reviewed_text(species):
    served = {get_text(d, "name", "en"): d for d in load_species(species)}
    for name, fields in REVIEWED[species].items():
        for field, pair in fields.items():
            shown = [get_text(served[name], field, lang) for lang in ("ja", "en")]
            assert shown == pair, (species, name, field)


def test_reviewed_texts_are_bilingual_and_dose_free():
    for species, diseases in REVIEWED.items():
        assert species == key_of(species)
        for name, fields in diseases.items():
            for field, (ja, en) in fields.items():
                assert JAPANESE.search(ja), (species, name, field)
                assert en and not JAPANESE.search(en), (species, name, field)
                assert "mg" not in ja + en, (species, name, field)


def test_chinchilla_aortic_calcification_is_not_described_as_heart_muscle_disease():
    entry = next(d for d in load_species("chinchilla") if d["name"] == "Aortic Calcification")
    for field in ("causes", "pathophysiology"):
        assert "心筋症" not in entry[f"{field}_ja"]
        assert "cardiomyopathy" not in entry[field].lower()
