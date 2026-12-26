"""n8n_api.py — n8n連携API Blueprint（第84弾）

VetDict と外部の n8n ワークフロー（n8n → Claude API）を接続するレイヤー。

目的:
 1) AIセカンドオピニオン — 鑑別結果（種・症状・上位候補）を n8n Webhook に
    転送し、n8n ワークフローが Claude API を呼んで生成した「参考意見」を返す。
    プロンプト・モデル・後続ノード（Sheets記録・通知等）は n8n 上で獣医師が
    デプロイなしに編集できるのが、アプリ内直叩き（SymptomExtractor）との違い。
 2) 症例フィードバックループ — 「この疾患で確定した」を SQLite に記録し、
    n8n の定期ワークフローが /api/n8n/feedback-export から集計を取得して
    Claude に週次の精度改善提案（取りこぼし疾患・エイリアス/tier候補）を
    生成させる。確定診断がランク外だった症例 = 診断エンジンの改善対象。

セキュリティ設計:
 - 秘密は全て環境変数経由（N8N_SHARED_SECRET / N8N_SECOND_OPINION_URL /
   N8N_FEEDBACK_URL）。ソースコードに既定値を書かない（PayPalと同方針）。
 - VetDict → n8n の転送には X-VetDict-Token ヘッダを付与し、n8n 側 Webhook が
   検証する。n8n → VetDict の export 取得は同ヘッダの一致必須（fail-closed、
   hmac.compare_digest でタイミングセーフ比較）。
 - Anthropic API キーは n8n のクレデンシャルストアにのみ保存され、
   本リポジトリ・Render の環境変数には存在しない。
 - フィードバックは症状ID・疾患名・種のみで PII を一切持たない。

セットアップ手順は docs/N8N_INTEGRATION.md、ワークフロー雛形は docs/n8n/。
"""

from __future__ import annotations

import hmac
import json
import logging
import os
import re
import sqlite3
import threading
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request

from api.auth import ClientIP, RateLimiter

logger = logging.getLogger(__name__)

n8n_bp = Blueprint("n8n", __name__)

# ---------------------------------------------------------------------------
# 設定（毎回環境変数を読む — テスト・Render での動的変更に追従）
# ---------------------------------------------------------------------------


def _cfg() -> dict:
    return {
        "second_opinion_url": (os.getenv("N8N_SECOND_OPINION_URL") or "").strip(),
        "feedback_url": (os.getenv("N8N_FEEDBACK_URL") or "").strip(),
        "shared_secret": (os.getenv("N8N_SHARED_SECRET") or "").strip(),
        "so_timeout": float(os.getenv("N8N_SECOND_OPINION_TIMEOUT", "90")),
    }


def _second_opinion_enabled(cfg: dict) -> bool:
    # fail-closed: URL と共有シークレットの両方が揃って初めて有効
    return bool(cfg["second_opinion_url"] and cfg["shared_secret"])


# ---------------------------------------------------------------------------
# 入力検証
# ---------------------------------------------------------------------------

_FALLBACK_SPECIES = frozenset(
    {
        "dog",
        "cat",
        "horse",
        "rabbit",
        "hamster",
        "guinea_pig",
        "chinchilla",
        "ferret",
        "hedgehog",
        "sugar_glider",
        "degu",
        "bird",
        "parakeet",
        "parrot",
        "reptile",
        "tortoise",
        "snake",
        "lizard",
        "amphibian",
        "fish",
        "cattle",
        "sheep",
        "exotic_other",
    }
)


def _known_species() -> frozenset:
    try:
        from api.chat.constants import SPECIES_LABELS

        return frozenset(SPECIES_LABELS.keys()) | _FALLBACK_SPECIES
    except Exception:  # pragma: no cover - import guard
        return _FALLBACK_SPECIES


_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _clean_text(value, max_len: int) -> str:
    if not isinstance(value, str):
        return ""
    return _CTRL_RE.sub("", value).strip()[:max_len]


def _clean_symptoms(raw) -> list:
    if not isinstance(raw, list):
        return []
    out = []
    for item in raw[:40]:
        s = _clean_text(item, 80)
        if s:
            out.append(s)
    return out


def _clean_candidates(raw) -> list:
    if not isinstance(raw, list):
        return []
    out = []
    for item in raw[:10]:
        if not isinstance(item, dict):
            continue
        name = _clean_text(item.get("name"), 200)
        name_ja = _clean_text(item.get("name_ja"), 200)
        if not (name or name_ja):
            continue
        conf = item.get("confidence")
        try:
            conf = round(float(conf), 1) if conf is not None else None
        except (TypeError, ValueError):
            conf = None
        out.append({"name": name, "name_ja": name_ja, "confidence": conf})
    return out


# ---------------------------------------------------------------------------
# レート制限（AI呼び出しは高価 — /api/analyze-symptoms より厳しく）
# ---------------------------------------------------------------------------

_so_rate_limiter = RateLimiter(max_requests=int(os.getenv("N8N_SO_RATE_LIMIT", "10")), window_seconds=60)
_fb_rate_limiter = RateLimiter(max_requests=int(os.getenv("N8N_FEEDBACK_RATE_LIMIT", "30")), window_seconds=60)
_client_ip = ClientIP()


def _rate_limited(limiter: RateLimiter):
    try:
        ip = _client_ip.get_client_ip()
    except Exception:
        ip = "unknown"
    if limiter.is_limited(ip):
        return (
            jsonify(
                {
                    "error": "rate_limited",
                    "message_ja": "リクエストが多すぎます。しばらく待ってから再度お試しください。",
                    "message_en": "Too many requests. Please wait and try again.",
                }
            ),
            429,
        )
    return None


# ---------------------------------------------------------------------------
# フィードバック用 SQLite ストア（WAL、PIIなし）
# ---------------------------------------------------------------------------


# Render の永続ディスクの標準的なマウント先。マウントされている時だけ使う。
_PERSISTENT_MOUNT = "/var/data"


def _storage() -> tuple[str, bool]:
    """(保存先パス, デプロイ後も残る場所か) を返す。

    優先順: CASE_FEEDBACK_DB → VETDICT_DATA_DIR → マウント済みの永続ディスク →
    アプリ内の instance/（Render ではデプロイのたびに消える）。
    """
    override = os.getenv("CASE_FEEDBACK_DB")
    if override:
        return override, True
    data_dir = (os.getenv("VETDICT_DATA_DIR") or "").strip()
    if not data_dir and os.path.ismount(_PERSISTENT_MOUNT) and os.access(_PERSISTENT_MOUNT, os.W_OK):
        data_dir = _PERSISTENT_MOUNT
    if data_dir:
        os.makedirs(data_dir, exist_ok=True)
        return os.path.join(data_dir, "case_feedback.db"), True
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "instance")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "case_feedback.db"), False


def _db_path() -> str:
    return _storage()[0]


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path(), timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        """CREATE TABLE IF NOT EXISTS case_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            species TEXT NOT NULL,
            symptoms TEXT NOT NULL,
            diagnosis TEXT NOT NULL,
            diagnosis_ja TEXT,
            rank INTEGER,
            outcome TEXT NOT NULL,
            source TEXT NOT NULL,
            lang TEXT
        )"""
    )
    return conn


# ---------------------------------------------------------------------------
# n8n への HTTP 転送（stdlib urllib — paypal_api.py と同方針で依存追加なし）
# ---------------------------------------------------------------------------


def _post_json(url: str, payload: dict, secret: str, timeout: float) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "X-VetDict-Token": secret,
            "User-Agent": "vetdict-n8n-bridge/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - URL is operator-configured env var
        body = resp.read(1024 * 256)
    try:
        parsed = json.loads(body.decode("utf-8", errors="replace"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError("n8n returned non-JSON response") from exc
    if not isinstance(parsed, dict):
        raise ValueError("n8n returned non-object JSON")
    return parsed


def _forward_feedback_async(url: str, payload: dict, secret: str) -> None:
    """フィードバックの n8n 転送は fire-and-forget（失敗してもローカル記録は残る）。"""

    def _run():
        try:
            _post_json(url, payload, secret, timeout=10)
        except Exception as exc:  # pragma: no cover - network best-effort
            logger.warning("n8n feedback forward failed: %s", exc)

    threading.Thread(target=_run, daemon=True).start()


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@n8n_bp.route("/api/n8n/status", methods=["GET"])
def n8n_status():
    """フロントが機能の出し分けに使う公開ステータス（秘密は一切返さない）。"""
    cfg = _cfg()
    second_opinion = _second_opinion_enabled(cfg)
    try:
        persistent = _storage()[1]
    except OSError:
        persistent = False
    return jsonify(
        {
            "enabled": second_opinion,
            "features": {
                # フィードバック収集はローカルSQLiteで完結するため常時有効
                "second_opinion": second_opinion,
                "case_feedback": True,
                # False = 記録がデプロイのたびに消える場所にある（パスは返さない）
                "case_feedback_persistent": persistent,
            },
        }
    )


@n8n_bp.route("/api/n8n/second-opinion", methods=["POST"])
def n8n_second_opinion():
    cfg = _cfg()
    if not _second_opinion_enabled(cfg):
        return (
            jsonify(
                {
                    "error": "not_configured",
                    "message_ja": "AIセカンドオピニオンは現在利用できません（サーバー側で未設定です）。",
                    "message_en": "AI second opinion is not configured on this server.",
                }
            ),
            503,
        )
    limited = _rate_limited(_so_rate_limiter)
    if limited:
        return limited

    body = request.get_json(force=True, silent=True) or {}
    species = _clean_text(body.get("species"), 40)
    if species not in _known_species():
        return jsonify({"error": "invalid_species"}), 400
    symptoms = _clean_symptoms(body.get("symptoms"))
    candidates = _clean_candidates(body.get("candidates"))
    free_text = _clean_text(body.get("free_text"), 2000)
    if not symptoms and not free_text:
        return jsonify({"error": "no_symptoms"}), 400
    lang = body.get("lang") if body.get("lang") in ("ja", "en") else "ja"
    source = body.get("source") if body.get("source") in ("checker", "chat", "guided") else "checker"

    forward = {
        "app": "vetdict",
        "schema_version": 1,
        "species": species,
        "lang": lang,
        "source": source,
        "symptoms": symptoms,
        "free_text": free_text,
        "candidates": candidates,
    }
    try:
        resp = _post_json(cfg["second_opinion_url"], forward, cfg["shared_secret"], cfg["so_timeout"])
    except (urllib.error.URLError, urllib.error.HTTPError, ValueError, OSError) as exc:
        logger.warning("n8n second-opinion upstream error: %s", exc)
        return (
            jsonify(
                {
                    "error": "upstream_error",
                    "message_ja": "AIワークフローへの接続に失敗しました。時間をおいて再度お試しください。",
                    "message_en": "Could not reach the AI workflow. Please try again later.",
                }
            ),
            502,
        )

    opinion = _clean_text(resp.get("opinion"), 8000)  # 制御文字除去 + 長さ上限（表示側は textContent/escapeHtml）
    if not opinion:
        return (
            jsonify(
                {
                    "error": "empty_opinion",
                    "message_ja": "AIワークフローから有効な回答が得られませんでした。",
                    "message_en": "The AI workflow returned no usable answer.",
                }
            ),
            502,
        )
    return jsonify(
        {
            "opinion": opinion,
            "disclaimer_ja": "n8n経由でAIが生成した参考意見です。診断ではなく、臨床判断を代替しません。",
            "disclaimer_en": "AI-generated reference opinion via n8n. Not a diagnosis; does not replace clinical judgment.",
        }
    )


@n8n_bp.route("/api/n8n/case-feedback", methods=["POST"])
def n8n_case_feedback():
    limited = _rate_limited(_fb_rate_limiter)
    if limited:
        return limited
    body = request.get_json(force=True, silent=True) or {}

    species = _clean_text(body.get("species"), 40)
    if species not in _known_species():
        return jsonify({"error": "invalid_species"}), 400
    diagnosis = _clean_text(body.get("diagnosis"), 200)
    if not diagnosis:
        return jsonify({"error": "missing_diagnosis"}), 400
    outcome = body.get("outcome")
    if outcome not in ("confirmed", "ruled_out"):
        return jsonify({"error": "invalid_outcome"}), 400
    source = body.get("source") if body.get("source") in ("checker", "chat", "guided") else "checker"
    diagnosis_ja = _clean_text(body.get("diagnosis_ja"), 200)
    lang = body.get("lang") if body.get("lang") in ("ja", "en") else "ja"
    symptoms = _clean_symptoms(body.get("symptoms"))
    rank = body.get("rank")
    try:
        rank = int(rank) if rank is not None else None
        if rank is not None and not (1 <= rank <= 99):
            rank = None
    except (TypeError, ValueError):
        rank = None

    ts = datetime.now(timezone.utc).isoformat()
    row = {
        "ts": ts,
        "species": species,
        "symptoms": symptoms,
        "diagnosis": diagnosis,
        "diagnosis_ja": diagnosis_ja,
        "rank": rank,
        "outcome": outcome,
        "source": source,
        "lang": lang,
    }
    try:
        conn = _db()
        with conn:
            conn.execute(
                "INSERT INTO case_feedback (ts, species, symptoms, diagnosis, diagnosis_ja,"
                " rank, outcome, source, lang) VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    ts,
                    species,
                    json.dumps(symptoms, ensure_ascii=False),
                    diagnosis,
                    diagnosis_ja,
                    rank,
                    outcome,
                    source,
                    lang,
                ),
            )
        conn.close()
    except sqlite3.Error as exc:
        logger.error("case feedback store failed: %s", exc)
        return jsonify({"error": "store_failed"}), 500

    cfg = _cfg()
    if cfg["feedback_url"] and cfg["shared_secret"]:
        _forward_feedback_async(cfg["feedback_url"], row, cfg["shared_secret"])

    return jsonify(
        {
            "ok": True,
            "message_ja": "フィードバックを記録しました。診断精度の改善に活用されます。",
            "message_en": "Feedback recorded. It will be used to improve diagnostic accuracy.",
        }
    )


@n8n_bp.route("/api/n8n/feedback-export", methods=["GET"])
def n8n_feedback_export():
    """n8n の定期ワークフロー用エクスポート（X-VetDict-Token 必須、fail-closed）。"""
    cfg = _cfg()
    if not cfg["shared_secret"]:
        return jsonify({"error": "not_configured"}), 503
    token = request.headers.get("X-VetDict-Token", "")
    if not hmac.compare_digest(token, cfg["shared_secret"]):
        return jsonify({"error": "forbidden"}), 403

    try:
        days = max(1, min(int(request.args.get("days", 30)), 365))
    except (TypeError, ValueError):
        days = 30
    try:
        limit = max(1, min(int(request.args.get("limit", 500)), 2000))
    except (TypeError, ValueError):
        limit = 500
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()

    conn = _db()
    try:
        rows = conn.execute(
            "SELECT ts, species, symptoms, diagnosis, diagnosis_ja, rank, outcome,"
            " source, lang FROM case_feedback WHERE ts >= ? ORDER BY ts DESC LIMIT ?",
            (cutoff, limit),
        ).fetchall()
    finally:
        conn.close()

    out_rows = []
    by_species: dict = {}
    confirmed_total = 0
    confirmed_ranked = 0
    confirmed_rank1 = 0
    confirmed_top3 = 0
    missed: dict = {}
    for ts, species, symptoms_json, diagnosis, diagnosis_ja, rank, outcome, source, lang in rows:
        try:
            symptoms = json.loads(symptoms_json)
        except (TypeError, ValueError):
            symptoms = []
        out_rows.append(
            {
                "ts": ts,
                "species": species,
                "symptoms": symptoms,
                "diagnosis": diagnosis,
                "diagnosis_ja": diagnosis_ja,
                "rank": rank,
                "outcome": outcome,
                "source": source,
                "lang": lang,
            }
        )
        by_species[species] = by_species.get(species, 0) + 1
        if outcome == "confirmed":
            confirmed_total += 1
            if rank is not None:
                confirmed_ranked += 1
                if rank <= 3:
                    confirmed_top3 += 1
                if rank == 1:
                    confirmed_rank1 += 1
            # 確定診断が上位3位外（または候補に出なかった）＝エンジンの取りこぼし
            if rank is None or rank > 3:
                key = (species, diagnosis)
                entry = missed.setdefault(
                    key,
                    {
                        "species": species,
                        "diagnosis": diagnosis,
                        "diagnosis_ja": diagnosis_ja,
                        "count": 0,
                        "unlisted": 0,
                        "ranks": [],
                        "example_symptoms": symptoms[:10],
                    },
                )
                entry["count"] += 1
                if rank is not None:
                    entry["ranks"].append(rank)
                else:
                    entry["unlisted"] += 1

    top_missed = sorted(missed.values(), key=lambda e: -e["count"])[:20]
    for entry in top_missed:
        ranks = entry.pop("ranks")
        entry["avg_rank"] = round(sum(ranks) / len(ranks), 1) if ranks else None

    return jsonify(
        {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "window_days": days,
            "total": len(out_rows),
            "summary": {
                "by_species": by_species,
                "rank1_rate": round(confirmed_rank1 / confirmed_ranked, 3) if confirmed_ranked else None,
                # 候補に出なかった症例も分母に入れた率（rank1_rate は候補に出た症例だけ）
                "top3_rate": round(confirmed_top3 / confirmed_total, 3) if confirmed_total else None,
                "confirmed_total": confirmed_total,
                "unlisted_total": confirmed_total - confirmed_ranked,
                "top_missed": top_missed,
            },
            "rows": out_rows,
        }
    )
