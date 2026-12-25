"""Replace nutrition-template text stamped on non-nutritional diseases.

Usage: PYTHONPATH=. python scripts/template_elimination/fix_misapplied_nutrition.py [--write]

Only fields that actually carry the nutrition template (or the content-free
"proper diagnosis and management is important" filler, for causes) are replaced.
Texts live in ``nutrition_misfit_texts.py``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from nutrition_misfit_texts import TEXTS, lookup  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "diseases_all_species.json"

FIELDS = {
    "prognosis": "P",
    "prevention": "V",
    "clinical_signs": "S",
    "transmission": "T",
    "causes": "C",
    "pathophysiology": "H",
}

# Fragments that only occur in the generic nutritional-imbalance template.
SIGNATURES = (
    "原因栄養素不均衡",
    "急性ビタミンC欠乏（モルモット壊血病）",
    "once the underlying nutrient imbalance is corrected",
    "欠乏または過剰の栄養素により特異的パターン",
    "specific patterns according to the deficient or excess nutrient",
    "共通の不適切な食餌に起因",
    "common-source outbreak from an inappropriate diet",
    "種特異的な栄養要求量に基づく適切な食事",
    "必須栄養素不足・過剰による生化学的",
    "deficiency or excess of essential nutrients",
    "必須栄養素の不足・過剰・不均衡である",
    "deficiency, excess or imbalance of essential nutrients",
)
EN_PREVENTION_SIGNATURE = "species-specific nutritional requirements"
# English boilerplate that stayed behind when only the Japanese text was fixed.
EN_GENERIC_PREFIXES = (
    "Prevention of nutritional diseases requires",
    "The pathophysiology of nutritional diseases",
    "Prevention includes appropriate husbandry (proper diet",
    "Maintain appropriate husbandry, balanced nutrition",
    "Prevention of metabolic and endocrine diseases involves",
    "Prevention of feather follicle cyst (chronic) includes appropriate",
    "Clinical signs of ",
)
CAUSE_FILLER = "適切な診断と治療管理が重要である"


def has_template(field: str, value: object) -> bool:
    if not isinstance(value, str):
        return False
    if any(s in value for s in SIGNATURES):
        return True
    return field == "prevention" and EN_PREVENTION_SIGNATURE in value


def fix_entry(entry: dict) -> list[str]:
    """Fix one entry in place; returns the changed field names."""
    species = str(entry.get("species", "")).lower().replace(" ", "_")
    texts = lookup(str(entry.get("name") or ""), species)
    if not texts:
        return []
    changed = []
    for field, key in FIELDS.items():
        if key not in texts:
            continue
        ja, en = texts[key]
        ja_bad = has_template(field, entry.get(f"{field}_ja"))
        en_bad = has_template(field, entry.get(field))
        if field == "causes" and en_bad and CAUSE_FILLER in str(entry.get("causes_ja") or ""):
            ja_bad = True
        # The Japanese is ours: the English must say the same thing, not boilerplate.
        if (ja_bad or entry.get(f"{field}_ja") == ja) and str(entry.get(field) or "").startswith(EN_GENERIC_PREFIXES):
            en_bad = True
        for name, bad, text in ((f"{field}_ja", ja_bad, ja), (field, en_bad, en)):
            if bad and entry.get(name) != text:
                entry[name] = text
                changed.append(name)
    return changed


def main() -> int:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    total = 0
    for entry in data:
        changed = fix_entry(entry)
        if changed:
            total += 1
            print(f"{entry.get('species')} | {entry.get('name')} | {', '.join(changed)}")
    print(f"{total} entries, {len(TEXTS)} texts")
    if "--write" in sys.argv:
        DATA.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
