"""Sheep: patient detection from free text, lamb age stages, and chat sign words."""

import pytest

from api.chat.constants import detect_species_from_text
from api.chat.symptom_extractor import (
    _SPECIES_ID_SYNONYMS,
    _SPECIES_SYMPTOM_ALIASES,
    _extract_species_symptoms,
)
from api.species.sheep_diseases import DISEASES, SYMPTOM_NAMES, analyze_symptoms


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("羊が下痢をしている", "sheep"),
        ("子羊の下痢", "sheep"),
        ("ヒツジの跛行", "sheep"),
        ("Sheep with diarrhea", "sheep"),
        ("My ewe is down before lambing", "sheep"),
        ("Lamb with bloody diarrhea", "sheep"),
        ("My ram is lame", "sheep"),
        ("羊肉を食べた犬が嘔吐", "dog"),
        ("子羊肉のフードで猫がかゆがる", "cat"),
        ("Lamb and rice diet, my dog is itching", "dog"),
        ("Lamb-based food, my cat vomits", "cat"),
        ("羊水が破れた犬", "dog"),
        ("山羊の下痢", None),
        ("Shetland Sheepdog dog with seizures", "dog"),
        ("犬の跛行", "dog"),
        ("子牛の下痢", "cattle"),
    ],
)
def test_patient_species(text, expected):
    assert detect_species_from_text(text) == expected


def test_lamb_diseases_use_the_under_one_year_stage():
    ages = {d["name"]: set(d["age_predisposition"]) for d in DISEASES}
    lamb = [n for n in ages if ("lamb" in n.lower() and "Pregnancy" not in n) or "Neonatal" in n or "Watery Mouth" in n]
    assert lamb
    for name in lamb:
        assert "puppy" in ages[name], name


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("羊が痙攣している", "seizure"),
        ("羊が起立不能", "recumbency"),
        ("My ewe is down and cannot stand", "recumbency"),
        ("羊が体をこすりつける", "itching"),
        ("羊の羊毛が抜ける", "hair_loss"),
        ("羊の蹄が臭い", "foot_lesions"),
        ("羊の顔が腫れている", "face_swelling"),
        ("羊が流産した", "abortion"),
        ("羊の粘膜が白い", "pallor"),
        ("Ewe with bottle jaw", "submandibular_edema"),
        ("羊が突然死した", "sudden_death"),
        ("羊が呼吸困難", "dyspnea"),
        ("羊がよだれを垂らしている", "salivation"),
        ("子羊の血便", "bloody_diarrhea"),
    ],
)
def test_chat_words_reach_sheep_signs(text, expected):
    assert expected in _extract_species_symptoms(text, "sheep")


def test_negated_sheep_sign_is_not_extracted():
    assert "seizure" not in _extract_species_symptoms("羊が下痢、痙攣はしていない", "sheep")


def test_sheep_chat_tables_use_existing_signs():
    targets = set(_SPECIES_ID_SYNONYMS["sheep"].values()) | set(_SPECIES_SYMPTOM_ALIASES["sheep"].values())
    assert targets <= set(SYMPTOM_NAMES)


def test_every_sheep_sign_is_used_and_known():
    used = set().union(*(set(d["symptoms"]) for d in DISEASES))
    assert used == set(SYMPTOM_NAMES)


def test_sheep_treatment_carries_no_dose():
    import re

    for d in DISEASES:
        for key in ("treatment", "treatment_ja"):
            assert not re.search(r"\d\s*(?:mg|µg|mcg|mL|ml|IU|g)\b(?:/kg)?", d[key]), d["name"]


def test_sheep_ranking_finds_barbers_pole_worm():
    result = analyze_symptoms(["pallor", "submandibular_edema", "weakness"], 3)
    names = str(result)[:4000]
    assert "Haemonch" in names
