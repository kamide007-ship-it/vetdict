"""Japanese names for test ids that the hand-written tables do not cover.

Kept as data (api/data/test_labels_ja.json) so that new species modules can add
their test ids without touching code. Existing tables always win.
"""

import json
from pathlib import Path

TEST_LABELS_JA: dict[str, str] = json.loads(
    (Path(__file__).resolve().parent / "data" / "test_labels_ja.json").read_text(encoding="utf-8")
)
