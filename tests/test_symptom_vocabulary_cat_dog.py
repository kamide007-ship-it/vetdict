"""犬と猫の疾患が、画面で選べる症状だけを使っているかを確かめる。

選べない症状が混ざると、一致率の分母だけが増えて順位が下がる。
"""

import importlib

import pytest


@pytest.mark.parametrize("species", ["cat", "dog"])
def test_disease_symptoms_are_selectable(species):
    module = importlib.import_module(f"api.species.{species}_diseases")
    known = set(module.SYMPTOM_NAMES)
    unknown = {d["name"]: sorted(set(d["symptoms"]) - known) for d in module.DISEASES if set(d["symptoms"]) - known}
    assert unknown == {}
