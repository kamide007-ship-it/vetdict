"""Copy the texts of misfit_texts_batch3.json into diseases_all_species.json.

The page takes them from api/data/reviewed_texts.json; the stored list is kept the
same so that searches and exports do not show the old text of another disease.

Run: PYTHONPATH=. python scripts/template_elimination/apply_misfit_texts_batch3.py [--write]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).with_name("misfit_texts_batch3.json")
STORED = ROOT / "diseases_all_species.json"
# The stored parakeet entry "Goiter" carried dog and cat thyroid drugs and cancer care.
GOITER = "Goiter"


def goiter_texts(texts: dict) -> dict[str, list[str]]:
    iodine = texts["parrot"]["Iodine Deficiency (Thyroid Hyperplasia)"]["treatment"]
    return {
        "treatment": iodine,
        "differential_diagnosis_ja": [
            "甲状腺の腫瘍、気道の真菌症や細菌感染、気管のダニ、異物、心臓や肝臓の腫れによる圧迫を区別する。"
            "種子だけの食事が続いていて、ヨウ素の補給で良くなれば甲状腺腫を支持する。"
        ],
        "nutrition_management_ja": [
            "種子だけの食事から、ペレットを中心とする食事へ少しずつ替える。切り替えの間は体重を毎日量る。"
            "ペレットを十分食べるようになったら、ヨウ素の補給は終える。"
        ],
        "prognosis_detailed_ja": [
            "食事を直してヨウ素を補うと、多くは数週で呼吸が楽になる。"
            "気管を強く押す大きな腫れでは窒息の危険がある。腫瘍による腫れはヨウ素に反応しない。"
        ],
        "rehabilitation_protocol_ja": [
            "静かで暖かい場所で休ませ、呼吸が落ち着くまで長く飛ばせない。"
            "胸を押さえる保定を避け、呼吸の音と体重を記録して回復を確かめる。"
        ],
    }


def main() -> int:
    texts = json.loads(SOURCE.read_text(encoding="utf-8"))
    stored = json.loads(STORED.read_text(encoding="utf-8"))
    changed = 0
    for entry in stored:
        species = entry.get("species", "").lower().replace(" ", "_")
        fields = dict(texts.get(species, {}).get(entry.get("name", ""), {}))
        if species == "parakeet" and entry.get("name") == GOITER:
            fields.update(goiter_texts(texts))
        for field, pair in fields.items():
            names = [field] if len(pair) == 1 else [f"{field}_ja", field]
            for name, text in zip(names, pair, strict=True):
                changed += entry.get(name) != text
                entry[name] = text
    print(f"{changed} stored texts differ from the reviewed ones")
    if "--write" in sys.argv:
        STORED.write_text(json.dumps(stored, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
