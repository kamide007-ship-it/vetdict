"""Source-checked disease texts that take priority over older module text.

``api/data/reviewed_texts.json`` maps species -> disease -> field -> [ja, en] and is
written by ``scripts/build_reviewed_texts.py``.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

_PATH = Path(__file__).resolve().parents[1] / "data" / "reviewed_texts.json"
# The horse module stores Japanese in the bare field and English in ``*_en``.
_HORSE_FIELDS = {"causes": "etiology", "clinical_signs": "clinical_signs_detail"}


def key_of(species: str) -> str:
    return species.lower().replace(" ", "_")


@lru_cache(maxsize=1)
def _texts() -> dict[str, dict[str, dict[str, list[str]]]]:
    try:
        return json.loads(_PATH.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def _attribute(disease: Any, field: str, lang: str) -> str:
    if isinstance(disease, dict):
        return f"{field}_ja" if lang == "ja" else field
    if field == "name":
        return f"name_{lang}"
    base = _HORSE_FIELDS.get(field, field)
    return base if lang == "ja" else f"{base}_en"


def get_text(disease: Any, field: str, lang: str) -> str:
    """A text field of a disease, whichever way its module stores it."""
    name = _attribute(disease, field, lang)
    value = disease.get(name) if isinstance(disease, dict) else getattr(disease, name, "")
    return str(value or "")


def apply_reviewed_texts(diseases: list, species: str) -> None:
    """Put the reviewed texts into the disease list, in place."""
    if os.environ.get("VETDICT_SKIP_REVIEWED_TEXTS"):
        return
    texts = _texts().get(key_of(species), {})
    for disease in diseases:
        for field, pair in texts.get(get_text(disease, "name", "en"), {}).items():
            for lang, text in zip(("ja", "en"), pair, strict=True):
                name = _attribute(disease, field, lang)
                if isinstance(disease, dict):
                    disease[name] = text
                elif hasattr(disease, name):
                    setattr(disease, name, text)


def load_species(species: str) -> list:
    """The disease list as the site serves it."""
    from api.vetdict_api import _load_diseases

    return _load_diseases(species)
