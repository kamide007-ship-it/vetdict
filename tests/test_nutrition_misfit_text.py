"""Nutrition-template text must not come back on non-nutritional diseases."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "template_elimination"))

from clinical_fields_generator import resolve_true_category  # noqa: E402
from fix_misapplied_nutrition import FIELDS, has_template  # noqa: E402
from nutrition_misfit_prognosis import PROGNOSIS  # noqa: E402
from nutrition_misfit_texts import ADDED, SUPERSEDED, TARGETS, TEXTS, lookup  # noqa: E402

DATA = json.loads((ROOT / "diseases_all_species.json").read_text(encoding="utf-8"))


def _hits(get, species, texts, only_reviewed_fields):
    for field, key in FIELDS.items():
        if only_reviewed_fields and key not in texts:
            continue
        for name in (field, f"{field}_ja"):
            if has_template(field, get(name)):
                yield species, get("name"), name


def test_stored_reviewed_fields_carry_no_nutrition_template():
    """Fields with a reviewed text. The other stored fields are checked as served, below."""
    seen, bad = 0, []
    for entry in DATA:
        species = str(entry.get("species", "")).lower().replace(" ", "_")
        texts = lookup(str(entry.get("name") or ""), species)
        if texts:
            seen += 1
            bad += _hits(entry.get, species, texts, True)
    assert seen >= 510
    assert not bad


def test_english_follows_the_reviewed_japanese():
    """No English boilerplate may stay next to a Japanese text that was rewritten."""
    bad = []
    for entry in DATA:
        texts = lookup(str(entry.get("name") or ""), str(entry.get("species", "")).lower().replace(" ", "_"))
        for field, key in FIELDS.items():
            follows = key in texts and entry.get(f"{field}_ja") == texts[key][0]
            if follows and entry.get(field) != texts[key][1]:
                bad.append((entry["species"], entry["name"], field))
    assert not bad


def test_served_pages_carry_no_nutrition_template():
    """Every field a reader sees: the module text overrides stale stored fields."""
    from api import vetdict_api

    stored = {(str(e.get("species", "")).lower().replace(" ", "_"), e.get("name")) for e in DATA}
    seen, bad = 0, []
    for species in sorted({s for group in TARGETS.values() for s in group} | {s for _, s in ADDED}):
        for disease in vetdict_api._load_diseases(species):
            get = disease.get if isinstance(disease, dict) else lambda k, d=disease: getattr(d, k, None)
            name = str(get("name") or get("name_en") or "")
            texts = lookup(name, species)
            if texts and (species, name) in stored:
                seen += 1
                bad += _hits(get, species, texts, False)
    assert seen >= 400
    assert not bad


def test_species_prognosis_texts_are_distinct_and_used():
    assert all(species in TARGETS.get(name, ()) for name, species in PROGNOSIS)
    for lang in (0, 1):
        texts = [pair[lang] for pair in PROGNOSIS.values()]
        assert len(set(texts)) == len(texts)


def test_praa_page_explains_surgery():
    entry = next(d for d in DATA if d["species"] == "Dog" and "Aortic Arch" in d["name"])
    assert "手術" in entry["prognosis_ja"]
    assert "surgery" in entry["prognosis"]


@pytest.mark.parametrize(
    ("ja", "en"),
    [
        ("右大動脈弓遺残", "Persistent Right Aortic Arch (PRAA)"),
        ("ピルビン酸キナーゼ欠損症", "Pyruvate Kinase Deficiency"),
        ("肥大性骨異栄養症（HOD）", "Hypertrophic Osteodystrophy (HOD)"),
        ("膀胱スラッジ（高カルシウム尿症）", "Bladder Sludge (Hypercalciuria)"),
        ("熱射病", "Heatstroke"),
        ("温度勾配欠乏症", "Thermal Gradient Deficiency Disease"),
    ],
)
def test_wrong_nutritional_tag_is_not_trusted(ja, en):
    assert resolve_true_category(ja, en, "nutritional") != "nutritional"


@pytest.mark.parametrize(
    ("ja", "en"),
    [
        ("肥満", "Obesity"),
        ("ビタミンA欠乏症", "Hypovitaminosis A"),
        ("くる病", "Rickets"),
        ("種子のみ食症候群", "Seed-Only Diet Syndrome"),
    ],
)
def test_real_nutritional_diseases_stay_nutritional(ja, en):
    assert resolve_true_category(ja, en, "nutritional") == "nutritional"


def test_no_stored_field_carries_the_template_or_an_outdated_text():
    for entry in DATA:
        for field in FIELDS:
            for name in (field, f"{field}_ja"):
                value = entry.get(name)
                assert not has_template(field, value), (entry["species"], entry["name"], name)
                assert value not in SUPERSEDED, (entry["species"], entry["name"], name)


def test_texts_are_bilingual_and_dose_free():
    for name, fields in [*TEXTS.items(), *ADDED.items()]:
        for key, (ja, en) in fields.items():
            assert any("぀" <= c <= "ヿ" for c in ja), (name, key)
            assert not any("぀" <= c <= "ヿ" for c in en), (name, key)
            assert "mg" not in ja + en, (name, key)
    for key, (ja, en) in PROGNOSIS.items():
        assert any("ぁ" <= c <= "ヿ" for c in ja), key
        assert not any("ぁ" <= c <= "ヿ" for c in en), key
        assert "mg" not in ja + en, key
