"""Cattle: patient detection from free text, and calf-only age stages."""

import pytest

from api.chat.constants import detect_species_from_text
from api.species.cattle_diseases import DISEASES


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
