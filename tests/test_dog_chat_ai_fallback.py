"""犬のチャット（旧語彙の経路）で、AI 抽出が手動抽出を邪魔しないことの回帰テスト。

本番では VETDICT_USE_AI_SYMPTOM_EXTRACTION=true で、AI が失敗した時の素朴な
部分一致（SymptomExtractor._manual_extraction）が lameness_or_limping など
犬の旧語彙に無いIDを返し、そのまま返されて候補が0件になっていた
（「後ろ足を引きずっています」）。
"""

import api.diagnostic_chat as dc


class _FakeExtractor:
    def __init__(self, symptoms, method):
        self._result = {"symptoms": list(symptoms), "method": method, "confidence": 0.9}
        self.calls = []

    def extract(self, **kwargs):
        self.calls.append(kwargs)
        return dict(self._result)


def _with_ai(monkeypatch, symptoms, method):
    fake = _FakeExtractor(symptoms, method)
    monkeypatch.setattr(dc, "_AI_EXTRACTION_ENABLED", True)
    monkeypatch.setattr(dc, "_get_ai_extractor", lambda: fake)
    return fake


def test_naive_ai_fallback_ids_do_not_bypass_legacy_mapping(monkeypatch):
    # AI 失敗時の素朴な部分一致が返していた、旧語彙に無いID
    _with_ai(monkeypatch, ["lameness_or_limping", "hind_limb_weakness", "hind_leg_weakness"], "manual_alias")
    got = set(dc.extract_symptoms_from_text("後ろ足を引きずっています"))
    assert got, "犬の跛行の主訴で症状が抽出されること"
    assert got <= dc.SYMPTOM_IDS, f"旧語彙に無いIDが混ざらないこと: {got - dc.SYMPTOM_IDS}"
    assert "limping" in got


def test_dog_lameness_returns_candidates_with_ai_enabled(monkeypatch):
    _with_ai(monkeypatch, ["lameness_or_limping", "hind_limb_weakness"], "manual_alias")
    syms = dc.extract_symptoms_from_text("後ろ足を引きずっています")
    matches = dc.match_symptoms_to_diseases(syms)
    assert matches, "候補が0件にならないこと"


def test_naive_fallback_result_is_ignored_even_when_manual_finds_nothing(monkeypatch):
    # 抽出器の素朴な部分一致（AI失敗時の代替）は、予備としても使わない。
    # 抽出器へは allow_fallback=True のまま渡す（失敗結果をキャッシュしない分岐を保つ）。
    fake = _with_ai(monkeypatch, ["lameness_or_limping"], "manual_alias")
    got = dc.extract_symptoms_from_text("ふむふむ、なんとなく様子が違う気がする")
    assert got == []
    assert fake.calls and fake.calls[0].get("allow_fallback") is True


def test_real_model_output_only_used_when_manual_finds_nothing(monkeypatch):
    # 手動で取れる主訴では、AI の結果に置き換えない
    _with_ai(monkeypatch, ["coughing"], "claude")
    got = set(dc.extract_symptoms_from_text("吐いています"))
    assert "vomiting" in got and "coughing" not in got


def test_real_model_output_rescues_unmatched_text(monkeypatch):
    # 手動で何も取れない文では、AI の結果を旧語彙へ寄せて使う
    _with_ai(monkeypatch, ["lameness_or_limping"], "claude")
    got = set(dc.extract_symptoms_from_text("ふむふむ、なんとなく様子が違う気がする"))
    assert got == {"limping"}
