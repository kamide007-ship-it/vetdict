"""Write api/data/reviewed_texts.json: source-checked texts that must reach the page.

The species modules win over diseases_all_species.json, so a reviewed text in the
JSON stays hidden behind an older boilerplate text in the module. This lists every
field where that happens; ``api.species.reviewed_texts`` applies the list on load.
Texts written for one disease in a module are kept.

Run: SECRET_KEY=x PYTHONPATH=. python scripts/build_reviewed_texts.py
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

os.environ["VETDICT_SKIP_REVIEWED_TEXTS"] = "1"  # look at the modules as they are
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "template_elimination"))

from fix_misapplied_nutrition import FIELDS  # noqa: E402
from nutrition_misfit_texts import FINAL, lookup  # noqa: E402

from api.species.reviewed_texts import get_text, key_of, load_species  # noqa: E402

OUT = ROOT / "api" / "data" / "reviewed_texts.json"
# species -> disease -> field -> [ja, en]: replaces the text the page shows, whatever it is.
BATCH3 = ROOT / "scripts" / "template_elimination" / "misfit_texts_batch3.json"
SHARED = 3  # the same wording on this many diseases is boilerplate
# Boilerplate or another disease's text that the count above misses.
MARKERS = re.compile(
    r"における代謝・内分泌疾患である|における栄養障害である|の臨床徴候は心機能低下|遺伝性心疾患（DCM・HCM"
    r"|予後は基礎病態・重症度|適切な診断と治療管理が重要である|ワクチネーションプログラムの実施が中核|特定の細菌病原体の感染である"
    r"|腫瘍性疾患である。癌遺伝子|における行動疾患である|正確な原因は不明または多因子性|早期治療で多くは良好|加齢・慢性的摩耗"
    r"|早期発見と適切な治療で多くの疾患は|多くの皮膚疾患は|早期治療で視機能温存|早期治療で予後良好。再発予防|基礎心疾患の種類"
    r"|原因と重症度による。急性肝疾患|細菌侵入→定着|角膜・結膜・前房・水晶体|適切な取り扱い技術、|オウムの食性は"
    r"|^.{1,20}における.{1,40}の原因[:：]"  # a causes text that only repeats the one-line description
)


def skeleton(text: str, names: list[str]) -> str:
    """The text without the disease and species names."""
    for name in sorted({n for n in names if n and len(n) > 1}, key=len, reverse=True):
        text = re.sub(re.escape(name), "#", text, flags=re.IGNORECASE)
    text = re.sub(r"^[^。:：]{0,60}?(における|の)#?の?(予防|予後|原因|伝播経路|病態生理)", "", text)
    return text[:160]


def main() -> int:
    stored = {}
    for entry in json.loads((ROOT / "diseases_all_species.json").read_text(encoding="utf-8")):
        stored[(key_of(entry.get("species", "")), entry.get("name", ""))] = entry
    species_names = [
        "馬",
        "犬",
        "猫",
        "鳥",
        "オウム",
        "インコ",
        "トカゲ",
        "ヘビ",
        "リクガメ",
        "カメ",
        "爬虫類",
        "両生類",
    ]
    species_names += [
        "ウサギ",
        "ハムスター",
        "モルモット",
        "チンチラ",
        "デグー",
        "フェレット",
        "ハリネズミ",
        "フクロモモンガ",
    ]
    species_names += [s.replace("_", " ") for s in {k[0] for k in stored}]

    served, counts = [], Counter()
    for species in sorted({k[0] for k in stored}):
        for disease in load_species(species):
            name, name_ja = get_text(disease, "name", "en"), get_text(disease, "name", "ja")
            names = [name, name_ja, name.split("(")[0].strip(), re.split("[（(]", name_ja)[0], *species_names]
            for field in FIELDS:
                pair = [get_text(disease, field, lang) for lang in ("ja", "en")]
                bones = [skeleton(text, names) for text in pair]
                counts.update((field, b) for b in bones if len(b) > 25)
                served.append((species, name, field, pair, bones))

    out: dict[str, dict[str, dict[str, list[str]]]] = {}
    kept = 0
    for species, name, field, pair, bones in served:
        texts = lookup(name, species)
        if FIELDS[field] not in texts:
            continue
        want = list(texts[FIELDS[field]])
        final = FIELDS[field] in FINAL.get((name, species), {})
        if pair == want or (field == "transmission" and not any(pair)):  # horses have no such field
            continue
        boilerplate = any(counts[(field, b)] >= SHARED for b in bones) or not all(pair)
        boilerplate = boilerplate or bool(MARKERS.search(pair[0]))
        if final or boilerplate or want[0] == pair[0] or want[1] == pair[1]:
            out.setdefault(species, {}).setdefault(name, {})[field] = want
        else:
            kept += 1
    for species, diseases in json.loads(BATCH3.read_text(encoding="utf-8")).items():
        for name, fields in diseases.items():
            out.setdefault(species, {}).setdefault(name, {}).update(fields)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    total = sum(len(f) for d in out.values() for f in d.values())
    print(f"{total} fields listed, {kept} fields keep their own module text")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
