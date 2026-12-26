"""Cattle: patient detection from free text, and calf-only age stages."""

import importlib
import re

import pytest

from api.chat.constants import detect_species_from_text
from api.chat.symptom_extractor import (
    _SPECIES_ID_SYNONYMS,
    _SPECIES_SYMPTOM_ALIASES,
    _extract_species_symptoms,
)
from api.health_checker import _translate_test_id_ja
from api.species.cattle_diseases import DISEASES, SYMPTOM_NAMES


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("牛乳を飲んだ猫が下痢", "cat"),
        ("牛肉を食べた犬が嘔吐", "dog"),
        ("牛乳房炎", "cattle"),
        ("子牛の下痢", "cattle"),
        ("乳牛が起立不能", "cattle"),
        ("Cattle diarrhea", "cattle"),
        ("Calves with diarrhea", "cattle"),
        ("My cow is down", "cattle"),
        ("Cow milk fever after calving", "cattle"),
        ("My cat drank cow's milk", "cat"),
        ("Cow milk given to my puppy, vomiting", "dog"),
        ("牛乳を飲んで下痢", None),
    ],
)
def test_patient_species(text, expected):
    assert detect_species_from_text(text) == expected


def test_calf_diseases_use_the_under_one_year_stage():
    diseases = DISEASES.values() if isinstance(DISEASES, dict) else DISEASES
    ages = {d["name"]: set(d["age_predisposition"]) for d in diseases}
    calf = [n for n in ages if "calf" in n.lower() or "calves" in n.lower() or "Passive Transfer" in n]
    assert calf
    for name in calf:
        assert "puppy" in ages[name], name


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("牛が痙攣している", "seizure"),
        ("My cow is having seizures", "seizure"),
        ("乳牛が起立不能", "recumbency"),
        ("My cow is down and cannot stand", "recumbency"),
        ("乳量が減ってきた牛", "milk_drop"),
        ("牛の乳房が腫れている", "udder_swelling"),
        ("牛が流産した", "abortion"),
        ("牛が反芻しない", "rumen_stasis"),
        ("牛が呼吸困難", "dyspnea"),
        ("牛がよだれを垂らしている", "salivation"),
        ("子牛の血便", "bloody_diarrhea"),
        ("My cow is shaking", "tremor"),
        ("My cow has pale gums", "pallor"),
        ("My cow has blood in stool", "bloody_diarrhea"),
        ("牛の蹄底に傷がある", "foot_lesions"),
        ("牛の乳頭に水ぶくれがある", "teat_lesions"),
        ("牛が体をこすりつける", "itching"),
        ("牛の子宮脱", "prolapse"),
        ("My cow is bleeding from the nose", "bleeding"),
    ],
)
def test_chat_words_reach_cattle_signs(text, expected):
    assert expected in _extract_species_symptoms(text, "cattle")


def test_negated_cattle_sign_is_not_extracted():
    assert "seizure" not in _extract_species_symptoms("牛が下痢、痙攣はしていない", "cattle")


def test_cattle_chat_tables_use_existing_signs():
    targets = set(_SPECIES_ID_SYNONYMS["cattle"].values()) | set(_SPECIES_SYMPTOM_ALIASES["cattle"].values())
    assert targets <= set(SYMPTOM_NAMES)


@pytest.mark.parametrize("species", ["cattle", "sheep", "fish"])
def test_every_recommended_test_has_a_japanese_name(species):
    module = importlib.import_module(f"api.species.{species}_diseases")
    ids = {test for disease in module.DISEASES for test in disease.get("recommended_tests") or []}
    missing = sorted(i for i in ids if not re.search(r"[ぁ-んァ-ヶ一-龥]", _translate_test_id_ja(i)) and i != "ggt")
    assert not missing


@pytest.mark.parametrize(
    ("text", "species"),
    [
        ("My cow has a fever after routine hoof trimming", "cattle"),
        ("牛の乳頭を消毒した後から発熱", "cattle"),
        ("Milk stayed normal after teat dipping my cow", "cattle"),
        ("牛の蹄底を削蹄した後から発熱", "cattle"),
        ("My ewe has a fever after hoof trimming", "sheep"),
    ],
)
def test_routine_care_is_not_read_as_a_lesion(text, species):
    assert not {"foot_lesions", "teat_lesions"} & set(_extract_species_symptoms(text, species))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("My cow has a cracked hoof", "foot_lesions"),
        ("牛の趾間が腫れている", "foot_lesions"),
        ("My cow has a swollen teat", "teat_lesions"),
    ],
)
def test_lesion_wording_still_reaches_the_sign(text, expected):
    assert expected in _extract_species_symptoms(text, "cattle")
