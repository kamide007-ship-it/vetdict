#!/usr/bin/env python3
"""Recount the diseases and refresh every place that shows the number.

Run after any change to the species modules. The count applies the same dedupe
and canonical map as the browse pages, so it equals what a user can open.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("SECRET_KEY", "count-only")

# Static files cannot read the JSON at request time, so the figure is written in.
STATIC_FILES = {
    "static/manifest.json": r"[\d,]+\+(?=疾患| diseases)",
    "static/robots.txt": r"[\d,]+\+(?= diseases)",
}


def count_by_species() -> dict[str, int]:
    from api.vetdict_api import _DISEASE_MODULES, _load_diseases

    return {sp: len(_load_diseases(sp)) for sp in _DISEASE_MODULES}


def main() -> None:
    from api.disease_count import COUNT_PATH, label_for

    counts = count_by_species()
    total = sum(counts.values())
    COUNT_PATH.write_text(
        json.dumps({"total": total, "species": counts}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    label = label_for(total)
    for rel, pattern in STATIC_FILES.items():
        path = ROOT / rel
        text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(pattern, label, text), encoding="utf-8")
    print(f"{total} diseases -> {label}")


if __name__ == "__main__":
    main()
