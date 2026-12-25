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

from nutrition_misfit_texts import SPECIES_PROGNOSIS, SUPERSEDED, TEXTS, lookup  # noqa: E402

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
JA_OTHER_TEMPLATES = (
    "腫瘍性疾患は基本的に感染性ではなく",
    "罹患臓器と腫瘍の種類により多様",
    "外部寄生虫）の感染が直接的な原因である",
)
# Dehydration also carried the kidney, skin and endocrine prevention templates.
DEHYDRATION_PREVENTION = (
    "予防は腎機能の早期スクリーニング",
    "予防はアレルゲン管理と環境衛生",
    "予防は適正体重維持と適切な栄養管理",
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
    for name in [n for f in FIELDS for n in (f, f"{f}_ja")]:
        if entry.get(name) in SUPERSEDED:
            entry[name] = SUPERSEDED[entry[name]]
            changed.append(name)
    for field, key in FIELDS.items():
        if key not in texts:
            continue
        ja, en = texts[key]
        ja_bad = has_template(field, entry.get(f"{field}_ja"))
        en_bad = has_template(field, entry.get(field))
        if field == "prevention" and str(entry.get("name")).startswith("Dehydration"):
            stamped = any(s in str(entry.get("prevention_ja")) for s in DEHYDRATION_PREVENTION)
            ja_bad, en_bad = ja_bad or stamped, en_bad or stamped
        if field == "causes" and en_bad and CAUSE_FILLER in str(entry.get("causes_ja") or ""):
            ja_bad = True
        # The Japanese is ours: the English must say the same thing, not boilerplate.
        if ja_bad or entry.get(f"{field}_ja") == ja:
            en_bad = True
        # Tumour and parasite boilerplate on diseases that are neither.
        if en_bad or entry.get(field) == en:
            ja_bad = ja_bad or any(s in str(entry.get(f"{field}_ja")) for s in JA_OTHER_TEMPLATES)
        if field == "prognosis" and (entry.get("name"), species) in SPECIES_PROGNOSIS:
            ja_bad = en_bad = True  # written for this entry alone, both languages together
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
