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


NOT_REPRODUCTIVE = re.compile(r"Osteosarcoma|Lymphoma|Melanoma|Hemangiosarcoma|Fibrosarcoma|Acromegaly|Thymoma")


@pytest.mark.parametrize("species", ["cat", "rabbit", "ferret", "hedgehog", "hamster", "horse", "guinea_pig", "dog"])
def test_neutering_is_not_advised_against_unrelated_tumours(species):
    assert not [
        get_text(d, "name", "en")
        for d in load_species(species)
        if NOT_REPRODUCTIVE.search(get_text(d, "name", "en")) and "早期避妊" in get_text(d, "prevention", "ja")
    ]


@pytest.mark.parametrize("species", ["bird", "parakeet", "parrot"])
def test_birds_do_not_get_dog_and_cat_endocrine_drugs(species):
    """Trilostane may be named only to say that no dose is established in birds."""
    dose = re.compile(
        r"(トリロスタン|trilostane|メチマゾール|methimazole|DOCP)[^。.]{0,40}\d+(\.\d+)? ?-?\d* ?mg", re.I
    )
    for disease in load_species(species):
        for lang in ("ja", "en"):
            assert not dose.search(get_text(disease, "treatment", lang)), (get_text(disease, "name", "en"), lang)


@pytest.mark.parametrize("species", ["horse", "hamster"])
def test_heart_defects_are_not_explained_as_cardiomyopathy(species):
    assert not [
        get_text(d, "name", "en")
        for d in load_species(species)
        if "HCMでは心筋肥厚" in get_text(d, "pathophysiology", "ja")
        and not re.search(r"cardiomyopathy", get_text(d, "name", "en"), re.I)
    ]


def test_adrenal_disease_is_not_called_a_renal_condition():
    for species in ("rabbit", "ferret", "hedgehog", "guinea_pig", "chinchilla", "bird", "parakeet", "parrot"):
        for disease in load_species(species):
            if "Adrenal" in get_text(disease, "name", "en"):
                assert "renal condition affecting kidney" not in get_text(disease, "description", "en")


def test_dog_atrial_fibrillation_diltiazem_dose_agrees_in_both_languages():
    (entry,) = [d for d in load_species("dog") if get_text(d, "name", "en") == "Atrial Fibrillation"]
    assert "0.5-1.5 mg/kg PO q8h" in get_text(entry, "treatment", "ja")
    assert "0.5-1.5 mg/kg PO q8h" in get_text(entry, "treatment", "en")
