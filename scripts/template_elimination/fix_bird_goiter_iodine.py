#!/usr/bin/env python3
"""Bring every bird iodine-goitre dose into line with the Merck Veterinary Manual.

Merck (Nutritional Diseases of Pet Birds): one drop of Lugol's iodine per 250 mL of
drinking water until the bird eats pellets or a fortified seed mix and the clinical
signs have resolved. The stored texts said one drop per 30 mL, eight times stronger.

Works on the raw text so the one-line JSON files keep their formatting.
Usage: python scripts/template_elimination/fix_bird_goiter_iodine.py [--write]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = (
    "api/data/treatment_overrides/bird.json",
    "api/data/treatment_overrides/parakeet.json",
    "api/species/parrot_diseases.py",
    "api/species/parakeet_diseases.py",
    "diseases_comprehensive_enriched.json",
    "diseases_all_species.json",
)
SOURCE = "https://www.merckvetmanual.com/exotic-and-laboratory-animals/pet-birds/nutritional-diseases-of-pet-birds"

JA = "ルゴール液を飲水250 mLに1滴、ペレット食などへ切り替えて症状が消えるまで"
EN = (
    "Lugol's iodine 1 drop per 250 mL drinking water until the bird eats pellets "
    "or fortified seed and signs have resolved"
)

RULES: tuple[tuple[str, str], ...] = (
    # Japanese
    (r"ルゴール液1滴/30 ?mL(?:飲水|水)×2週、(?:維持1滴/250 ?mL|その後1滴/250 ?mLで維持)", JA),
    (
        r"ルゴール液（ヨウ素溶液）を飲水に1滴/30 ?mL（約0\.5 ?mL/250 ?mL）で2週間添加後、週1回の維持量に減量",
        "ルゴール液（ヨウ素溶液）を飲水250 mLに1滴、ペレット食などへ切り替えて症状が消えるまで続ける",
    ),
    (
        r"（Lugol液 1滴/30 ?mL水、2週間）",
        "（Lugol液を飲水250 mLに1滴、食事を切り替えて症状が消えるまで）",
    ),
    (
        r"ルゴール液（飲水に1滴/30 ?mL×2(?:-4)?週）",
        "ルゴール液（飲水250 mLに1滴、食事を切り替えて症状が消えるまで）",
    ),
    (r"ルゴール液1滴/30 ?mL飲水に添加", "飲水250 mLにルゴール液1滴"),
    (r"ルゴール液1滴/30 ?mL飲水", "ルゴール液を飲水250 mLに1滴"),
    (
        r"ルゴール液（5%ヨウ素＋10%ヨウ化カリウム）— 0\.3%希釈.*?1滴を水60 ?mLに毎日 × 1週。",
        "ルゴール液（5%ヨウ素＋10%ヨウ化カリウム）を飲水250 mLに1滴。"
        "(2)期間：ペレット食またはヨウ素強化シードへ切り替わり、症状が消えるまで続ける"
        "（日数は決めない。Merck獣医マニュアル）。",
    ),
    (
        r"種子食鳥用：飲水週次ヨウ素滴下（希釈ルゴール1滴/水30 ?mL）",
        "種子食の鳥：ヨウ素を強化したシードを選び、ペレットへ少しずつ切り替える",
    ),
    # English
    (
        r"Lugol's iodine:? 1 drop(?: in|/)\s?30 ?mL (?:drinking )?water ×2 ?(?:wk|weeks),"
        r" then (?:maintenance )?1 drop(?:/| per )250 ?mL(?: maintenance)?",
        EN,
    ),
    (
        r"\(Lugol's, 1 drop/30 ?mL water × 2 wk\)",
        "(Lugol's, 1 drop per 250 mL water until the diet is converted and signs resolve)",
    ),
    (
        r"Lugol's solution \(1 drop/30 ?mL drinking water×2(?:-4)? weeks\)",
        "Lugol's solution (1 drop per 250 mL drinking water until the diet is converted and signs resolve)",
    ),
    (r"Lugol's iodine 1 drop in 30 ?mL water", "Lugol's iodine 1 drop per 250 mL drinking water"),
    (
        r"Lugol's solution \(5% iodine \+ 10% potassium iodide\) - dilute to 0\.3%.*?1 drop in 60 ?mL water daily x 1 week\.",
        "Lugol's solution (5% iodine + 10% potassium iodide), 1 drop per 250 mL drinking water. "
        "(2) Duration: continue until the bird eats pellets or a fortified seed mix and signs have "
        "resolved; there is no fixed number of days (Merck Veterinary Manual).",
    ),
    (
        r"For seed-fed birds: weekly iodine drops in water \(1 drop dilute Lugol's per 30 ?mL water\)",
        "For seed-fed birds: choose an iodine-fortified seed mix and move to pellets step by step",
    ),
)
OLD_DOSE = re.compile(r"(1 drop|1滴)[^.。;；]{0,40}30 ?mL|30 ?mL[^.。;；]{0,25}(1 drop|1滴)", re.I)


def fix(text: str) -> tuple[str, int]:
    total = 0
    for pattern, new in RULES:
        text, n = re.subn(pattern, lambda _m, new=new: new, text)
        total += n
    return text, total


def main() -> int:
    write = "--write" in sys.argv
    left = 0
    for name in FILES:
        path = ROOT / name
        before = path.read_text(encoding="utf-8")
        after, n = fix(before)
        remaining = len(OLD_DOSE.findall(after))
        left += remaining
        print(f"{name}: {n} replaced, {remaining} old doses left")
        if write and after != before:
            path.write_text(after, encoding="utf-8")
    return 1 if left else 0


if __name__ == "__main__":
    raise SystemExit(main())
