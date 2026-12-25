"""The one place the advertised disease count comes from.

``api/data/disease_count.json`` holds the number of diseases a user can open,
summed over all species. Templates, app.js, manifest.json and robots.txt all
derive their "6,500+" style figure from it.

After adding, merging or removing diseases run::

    python scripts/update_disease_count.py

``tests/test_disease_count_label.py`` fails when the file is out of step with
the species modules, so the figures on the site cannot go stale.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

COUNT_PATH = Path(__file__).parent / "data" / "disease_count.json"


@lru_cache(maxsize=1)
def disease_total() -> int:
    return int(json.loads(COUNT_PATH.read_text(encoding="utf-8"))["total"])


def label_for(total: int, plus: bool = True) -> str:
    """Round DOWN to the nearest hundred: 6525 -> "6,500+"."""
    return f"{total // 100 * 100:,}" + ("+" if plus else "")


def disease_count_label(plus: bool = True) -> str:
    return label_for(disease_total(), plus)
