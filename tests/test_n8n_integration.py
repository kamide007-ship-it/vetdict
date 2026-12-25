"""第84弾: n8n×AI連携レイヤーの回帰テスト。

- /api/n8n/status は未構成で fail-closed（second_opinion: false）
- /api/n8n/second-opinion は未構成503 / 構成時は共有シークレット付きで転送し
  応答をサニタイズ（制御文字除去・8000字上限）/ 上流障害は502
- /api/n8n/case-feedback は SQLite に記録し入力を検証（PIIなしスキーマ）
- /api/n8n/feedback-export はトークン必須（fail-closed）で取りこぼし集計を返す
- フロント配線: ボタン/チップのレンダラー・委譲ハンドラ・CSS・SWバンプ
- ワークフロー雛形: 有効なJSON・モデル指定・秘密の非混入
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test-n8n")
    monkeypatch.setenv("CASE_FEEDBACK_DB", str(tmp_path / "case_feedback.db"))
    monkeypatch.delenv("N8N_SECOND_OPINION_URL", raising=False)
    monkeypatch.delenv("N8N_FEEDBACK_URL", raising=False)
    monkeypatch.delenv("N8N_SHARED_SECRET", raising=False)
    from api import n8n_api
    from api.vetdict_api import app

    # レート制限をテスト間でリセット（同一IPバケットの持ち越し防止）
    n8n_api._so_rate_limiter.reset()
    n8n_api._fb_rate_limiter.reset()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_status_fail_closed_by_default(client):
    data = client.get("/api/n8n/status").get_json()
    assert data["enabled"] is False
    assert data["features"]["second_opinion"] is False
    # フィードバック収集はローカル完結のため n8n 未構成でも常時有効
    assert data["features"]["case_feedback"] is True


def test_status_enabled_requires_both_url_and_secret(client, monkeypatch):
    monkeypatch.setenv("N8N_SECOND_OPINION_URL", "https://n8n.example/webhook/x")
    data = client.get("/api/n8n/status").get_json()
    assert data["features"]["second_opinion"] is False  # シークレット無し=無効
    monkeypatch.setenv("N8N_SHARED_SECRET", "s3cret")
    data = client.get("/api/n8n/status").get_json()
    assert data["features"]["second_opinion"] is True


def test_second_opinion_503_when_unconfigured(client):
    res = client.post(
        "/api/n8n/second-opinion",
        json={"species": "dog", "symptoms": ["vomiting"]},
    )
    assert res.status_code == 503
    assert res.get_json()["error"] == "not_configured"


def test_second_opinion_forwards_with_token_and_sanitizes(client, monkeypatch):
    monkeypatch.setenv("N8N_SECOND_OPINION_URL", "https://n8n.example/webhook/x")
    monkeypatch.setenv("N8N_SHARED_SECRET", "s3cret")
    from api import n8n_api

    captured = {}

    def fake_post(url, payload, secret, timeout):
        captured.update(url=url, payload=payload, secret=secret, timeout=timeout)
        # 制御文字と8000字超は返却前に除去・切り詰められること
        return {"opinion": "妥当な鑑別です\x00\x07。" + "あ" * 9000}

    monkeypatch.setattr(n8n_api, "_post_json", fake_post)
    res = client.post(
        "/api/n8n/second-opinion",
        json={
            "species": "dog",
            "lang": "ja",
            "source": "chat",
            "symptoms": ["vomiting", "lethargy"],
            "free_text": "昨日から吐いている",
            "candidates": [
                {"name": "Acute Gastroenteritis", "name_ja": "急性胃腸炎", "confidence": 82.5},
                {"name": "", "name_ja": "", "confidence": 1},  # 空候補は落とす
            ],
        },
    )
    assert res.status_code == 200, res.get_json()
    data = res.get_json()
    assert captured["secret"] == "s3cret"
    assert captured["url"] == "https://n8n.example/webhook/x"
    assert captured["payload"]["species"] == "dog"
    assert captured["payload"]["symptoms"] == ["vomiting", "lethargy"]
    assert len(captured["payload"]["candidates"]) == 1
    assert "\x00" not in data["opinion"]
    assert len(data["opinion"]) <= 8000
    assert "臨床判断" in data["disclaimer_ja"]


def test_second_opinion_validation_and_upstream_error(client, monkeypatch):
    monkeypatch.setenv("N8N_SECOND_OPINION_URL", "https://n8n.example/webhook/x")
    monkeypatch.setenv("N8N_SHARED_SECRET", "s3cret")
    # 不正な種
    assert client.post("/api/n8n/second-opinion", json={"species": "dragon", "symptoms": ["x"]}).status_code == 400
    # 症状もフリーテキストも無い
    assert client.post("/api/n8n/second-opinion", json={"species": "dog"}).status_code == 400
    # 上流障害は 502（ユーザー向けメッセージ付き）
    from api import n8n_api

    def boom(*args, **kwargs):
        raise OSError("connection refused")

    monkeypatch.setattr(n8n_api, "_post_json", boom)
    res = client.post("/api/n8n/second-opinion", json={"species": "dog", "symptoms": ["vomiting"]})
    assert res.status_code == 502
    assert "message_ja" in res.get_json()


def test_case_feedback_stores_row_without_n8n(client, tmp_path):
    res = client.post(
        "/api/n8n/case-feedback",
        json={
            "species": "rabbit",
            "symptoms": ["loss_of_appetite", "small_fecal_pellets"],
            "diagnosis": "Gastrointestinal Stasis",
            "diagnosis_ja": "消化管うっ滞",
            "rank": 1,
            "outcome": "confirmed",
            "source": "checker",
            "lang": "ja",
        },
    )
    assert res.status_code == 200, res.get_json()
    assert res.get_json()["ok"] is True
    import sqlite3

    conn = sqlite3.connect(os.environ["CASE_FEEDBACK_DB"])
    rows = conn.execute("SELECT species, diagnosis, rank, outcome, symptoms FROM case_feedback").fetchall()
    conn.close()
    assert len(rows) == 1
    species, diagnosis, rank, outcome, symptoms_json = rows[0]
    assert (species, diagnosis, rank, outcome) == (
        "rabbit",
        "Gastrointestinal Stasis",
        1,
        "confirmed",
    )
    assert json.loads(symptoms_json) == ["loss_of_appetite", "small_fecal_pellets"]


def test_case_feedback_validation(client):
    base = {"species": "dog", "diagnosis": "Pyometra", "outcome": "confirmed"}
    assert client.post("/api/n8n/case-feedback", json=base).status_code == 200
    assert client.post("/api/n8n/case-feedback", json={**base, "species": "dragon"}).status_code == 400
    assert client.post("/api/n8n/case-feedback", json={**base, "outcome": "maybe"}).status_code == 400
    assert client.post("/api/n8n/case-feedback", json={**base, "diagnosis": ""}).status_code == 400


def test_feedback_export_gated_and_summarises_misses(client, monkeypatch):
    # fail-closed: シークレット未構成は503、誤トークンは403
    assert client.get("/api/n8n/feedback-export").status_code == 503
    monkeypatch.setenv("N8N_SHARED_SECRET", "s3cret")
    assert client.get("/api/n8n/feedback-export").status_code == 403
    assert client.get("/api/n8n/feedback-export", headers={"X-VetDict-Token": "wrong"}).status_code == 403

    # rank1 の確定1件 + 候補外（rank None）の確定2件 → top_missed に集計
    for payload in (
        {"species": "dog", "diagnosis": "Pyometra", "rank": 1, "outcome": "confirmed"},
        {"species": "cat", "diagnosis": "Cholangitis", "rank": None, "outcome": "confirmed"},
        {"species": "cat", "diagnosis": "Cholangitis", "rank": 7, "outcome": "confirmed"},
    ):
        assert (
            client.post(
                "/api/n8n/case-feedback",
                json={**payload, "symptoms": ["jaundice"], "source": "chat"},
            ).status_code
            == 200
        )

    res = client.get("/api/n8n/feedback-export?days=7", headers={"X-VetDict-Token": "s3cret"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["total"] == 3
    assert data["summary"]["by_species"] == {"dog": 1, "cat": 2}
    # rank が付いた確定は Pyometra(1位) と Cholangitis(7位) → rank1率 = 1/2
    assert data["summary"]["rank1_rate"] == 0.5
    missed = data["summary"]["top_missed"]
    assert len(missed) == 1
    assert missed[0]["diagnosis"] == "Cholangitis"
    assert missed[0]["count"] == 2
    assert missed[0]["avg_rank"] == 7.0
    assert missed[0]["example_symptoms"] == ["jaundice"]
    # 候補に出なかった症例も数える（rank1_rate の分母からは抜けるため別に出す）
    assert missed[0]["unlisted"] == 1
    assert data["summary"]["confirmed_total"] == 3
    assert data["summary"]["unlisted_total"] == 1
    assert data["summary"]["top3_rate"] == 0.333


def test_feedback_storage_location(client, monkeypatch, tmp_path):
    from api import n8n_api

    monkeypatch.delenv("CASE_FEEDBACK_DB")
    monkeypatch.delenv("VETDICT_DATA_DIR", raising=False)
    mount = tmp_path / "disk"
    mount.mkdir()
    monkeypatch.setattr(n8n_api, "_PERSISTENT_MOUNT", str(mount))
    # マウントされていないただのフォルダは永続扱いにしない
    path, persistent = n8n_api._storage()
    assert persistent is False and "instance" in path
    assert client.get("/api/n8n/status").get_json()["features"]["case_feedback_persistent"] is False
    monkeypatch.setattr(n8n_api.os.path, "ismount", lambda p: p == str(mount))
    assert n8n_api._storage() == (str(mount / "case_feedback.db"), True)
    monkeypatch.setenv("VETDICT_DATA_DIR", str(tmp_path / "other"))
    assert n8n_api._storage() == (str(tmp_path / "other" / "case_feedback.db"), True)
    # 公開ステータスに保存先のパスを出さない
    assert str(tmp_path) not in client.get("/api/n8n/status").get_data(as_text=True)


def test_frontend_wiring_for_ai_bridge():
    app_js = (ROOT / "static" / "js" / "app.js").read_text(encoding="utf-8")
    # ステータスの遅延フェッチ + 未構成デプロイでは非表示（dead-UIゼロ）
    assert "function ensureN8nStatus" in app_js
    assert "/api/n8n/status" in app_js
    assert "ai-so-hidden" in app_js and "revealAiSecondOpinion" in app_js
    # 3面（チェッカー/自由チャット/問診最終）にセカンドオピニオン・ブロック
    assert app_js.count("_aiSecondOpinionBlock(") >= 4  # 定義1 + 呼び出し3
    # 候補カードの確定フィードバックチップ（3面）
    assert app_js.count("_caseFeedbackChip(") >= 4
    # 委譲ハンドラ（チェッカー結果 + チャット3コンテナ共通）
    assert app_js.count('closest(".ai-so-btn")') >= 2
    assert app_js.count('closest(".case-fb-btn")') >= 2
    # 候補に無い病気の記録欄（候補あり3面 + 候補ゼロ3面）
    assert app_js.count("_caseFeedbackOther(") == 7
    # API 呼び出し先
    assert "/api/n8n/second-opinion" in app_js
    assert "/api/n8n/case-feedback" in app_js
    css = (ROOT / "static" / "css" / "main.css").read_text(encoding="utf-8")
    for cls in (".ai-so-btn", ".ai-opinion-box", ".case-fb-btn", ".ai-so-hidden"):
        assert cls in css, cls
    sw = (ROOT / "static" / "sw.js").read_text(encoding="utf-8")
    import re

    ver = int(re.search(r"vetdict-v(\d+)", sw).group(1))
    assert ver >= 200


def test_workflow_templates_are_valid_and_secret_free():
    wf_dir = ROOT / "docs" / "n8n"
    files = sorted(wf_dir.glob("*.json"))
    assert len(files) >= 2
    seen_anthropic = False
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data.get("nodes") and data.get("connections"), path.name
        raw = path.read_text(encoding="utf-8")
        # 実キー・実シークレットの混入を検出（プレースホルダのみ許可）
        assert "sk-ant" not in raw, path.name
        assert "REPLACE_ME" in raw, path.name
        if "api.anthropic.com" in raw:
            seen_anthropic = True
            assert "claude-opus-5-6" in raw, path.name
            assert "x-api-key" in raw, path.name  # キーはn8nクレデンシャル経由
    assert seen_anthropic
    # セットアップ手順ドキュメントが存在し、環境変数名を網羅
    doc = (ROOT / "docs" / "N8N_INTEGRATION.md").read_text(encoding="utf-8")
    for name in ("N8N_SECOND_OPINION_URL", "N8N_SHARED_SECRET", "X-VetDict-Token"):
        assert name in doc, name
