#!/usr/bin/env python3
"""
Symptom Check Chat Interface - Symptom-driven health reference through conversation.

Enables users to:
1. Input symptoms via natural language chat
2. Get symptom-based disease reference information (not diagnosis)
3. Navigate to related features (dashboard, specific dog records)

NOTE: This module provides reference information only. It does not perform
veterinary diagnosis or treatment, which are restricted to licensed
veterinarians under Japanese Veterinary Practice Act (獣医師法).

Veterinary Supervision: Kentaro Kamide, DVM (上手健太郎)
Minamisoma Animal Clinic (南相馬アニマルクリニック)
https://www.minamisoma-vet.com/

Disease data (symptoms, risk factors, frequency, treatment, prognosis,
prevention) is presented as general reference information within the scope
permitted by the Veterinary Practice Act (獣医師法).
"""

import logging
import math
import os
import threading
from typing import Any, Dict, Optional

from flask import Blueprint, jsonify, request

logger = logging.getLogger(__name__)

diagnostic_bp = Blueprint("diagnostic_bp", __name__, url_prefix="/api/diagnostic-chat")

# Import health checker data (dog - default)
try:
    from api.health_checker import DISEASES, SYMPTOM_IDS, SYMPTOMS
except ImportError:
    from health_checker import DISEASES, SYMPTOM_IDS, SYMPTOMS

# O(1) disease lookup index (avoids N+1 linear scans)
_DISEASES_BY_ID: dict = {d["id"]: d for d in DISEASES}
_SYMPTOMS_BY_ID: dict = {s["id"]: s for s in SYMPTOMS}

# AI-powered symptom extraction (Phase 1)
_AI_EXTRACTION_ENABLED = os.getenv("VETDICT_USE_AI_SYMPTOM_EXTRACTION", "false").lower() == "true"
_AI_EXTRACTOR = None
_AI_EXTRACTOR_LOCK = threading.Lock()


def _get_ai_extractor():
    """Lazy-load AI extractor singleton (thread-safe)."""
    global _AI_EXTRACTOR
    if _AI_EXTRACTOR is not None:
        return _AI_EXTRACTOR if _AI_EXTRACTOR else None
    if not _AI_EXTRACTION_ENABLED:
        return None
    with _AI_EXTRACTOR_LOCK:
        if _AI_EXTRACTOR is not None:
            return _AI_EXTRACTOR if _AI_EXTRACTOR else None
        try:
            from api.ai import SymptomExtractor
            from api.config_constants import (
                AI_SYMPTOM_CACHE_TTL,
                AI_SYMPTOM_CONFIDENCE_THRESHOLD,
                AI_SYMPTOM_EXTRACTION_TIMEOUT,
            )
            from api.config_constants import (
                AI_SYMPTOM_MODEL as DEFAULT_MODEL,
            )

            # Environment variable overrides config constant
            ai_model = os.getenv("AI_SYMPTOM_MODEL", DEFAULT_MODEL)
            ai_timeout = float(os.getenv("AI_SYMPTOM_TIMEOUT", AI_SYMPTOM_EXTRACTION_TIMEOUT))
            ai_cache_ttl = int(os.getenv("AI_SYMPTOM_CACHE_TTL", AI_SYMPTOM_CACHE_TTL))
            ai_confidence = float(os.getenv("AI_SYMPTOM_CONFIDENCE", AI_SYMPTOM_CONFIDENCE_THRESHOLD))
            ai_fallback = os.getenv("AI_SYMPTOM_FALLBACK", "true").lower() == "true"

            extractor = SymptomExtractor(
                api_key=os.getenv("ANTHROPIC_API_KEY"),
                model=ai_model,
                timeout=ai_timeout,
                cache_enabled=True,
                cache_ttl=ai_cache_ttl,
                confidence_threshold=ai_confidence,
                fallback_enabled=ai_fallback,
                manual_aliases=SYMPTOM_ALIASES if "SYMPTOM_ALIASES" in globals() else {},
            )
            extractor.set_valid_symptom_ids(SYMPTOM_IDS)
            _AI_EXTRACTOR = extractor
            logger.info("AI symptom extractor initialized (model=%s, timeout=%ss)", ai_model, ai_timeout)
        except Exception as e:
            logger.warning("Failed to initialize AI extractor: %s", e)
            _AI_EXTRACTOR = False  # Sentinel value to avoid retrying
    return _AI_EXTRACTOR if _AI_EXTRACTOR else None


def evaluate_with_ai_confidence(
    inference: Dict[str, float],
    evidence: Dict[str, Any],
    context: Dict[str, Any],
    ai_result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Evaluate diagnostic context with optional AI confidence enhancement (Phase 2c).

    This is an optional integration with RECO2 integrity gate that applies
    AI symptom extraction confidence to enhance verdict generation.

    Args:
        inference: Disease inference vector (name -> confidence)
        evidence: Evidence data with median values for each field
        context: Patient/domain context (domain, confidence, etc.)
        ai_result: Optional Phase 2b extraction result with personalization metadata

    Returns:
        RECO2 evaluation result with integrity metrics and AI confidence metadata
    """
    try:
        from reco2 import engine

        return engine.evaluate_payload(
            {
                "inference": inference,
                "evidence": evidence,
                "context": context,
            },
            ai_result=ai_result,
        )
    except Exception as e:
        logger.debug("RECO2 evaluation failed, skipping: %s", e)
        # Return None to indicate RECO2 unavailable - caller should continue normally
        return None


# Lazy equine data import (saves ~150MB startup memory for Render 512MB tier)
EQUINE_AVAILABLE = True
_EQUINE_DISEASES = None
_EQUINE_HEALTH_CHECK_ITEMS = None


def _get_equine_diseases():
    global _EQUINE_DISEASES
    if _EQUINE_DISEASES is None:
        try:
            from api.species.equine_diseases import DISEASE_DATABASE

            _EQUINE_DISEASES = DISEASE_DATABASE
        except ImportError:
            _EQUINE_DISEASES = []
    return _EQUINE_DISEASES


def _get_equine_health_check_items():
    global _EQUINE_HEALTH_CHECK_ITEMS
    if _EQUINE_HEALTH_CHECK_ITEMS is None:
        try:
            from api.species.equine_diseases import HEALTH_CHECK_ITEMS

            _EQUINE_HEALTH_CHECK_ITEMS = HEALTH_CHECK_ITEMS
        except ImportError:
            _EQUINE_HEALTH_CHECK_ITEMS = {}
    return _EQUINE_HEALTH_CHECK_ITEMS


# ---------------------------------------------------------------------------
# Shared constants, species data & symptom aliases (extracted to api/chat/)
# ---------------------------------------------------------------------------
from api.chat.constants import _GENERIC_SPECIES, SPECIES_LABELS, detect_species_from_text  # noqa: F401
from api.chat.species_data import _SPECIES_DATA, get_species_data  # noqa: F401
from api.chat.symptom_aliases import SYMPTOM_ALIASES  # noqa: F401

# =============================================================================
# EQUINE SYMPTOM ALIASES (natural language → equine finding keys)
# =============================================================================

EQUINE_SYMPTOM_ALIASES: dict[str, str | tuple[str, ...]] = {
    # -- General --
    # 2026-10 第69弾（馬スイープの語彙ギャップ）
    "体重が減っ": "gen_weight_loss",
    "首の上が太": "body_neck_crest",
    "首の付け根が太": "body_neck_crest",
    "たてがみの付け根が太": "body_neck_crest",
    "クレスティネック": "body_neck_crest",
    "太って": "body_fat_deposits",
    "体重が増え": "body_fat_deposits",
    "肥満": "body_fat_deposits",
    "体重が落ち": "gen_weight_loss",
    "しょぼしょぼ": "eye_squinting",
    "涙を流": "eye_tearing",
    "赤茶色": "body_dark_urine",
    "茶色っぽいおしっこ": "body_dark_urine",
    "蹄の裏から悪臭": ("hoof_thrush", "hoof_foul_odor"),
    "蹄から悪臭": ("hoof_thrush", "hoof_foul_odor"),
    "蹄が臭": ("hoof_thrush", "hoof_foul_odor"),
    "黒い汁": "hoof_thrush",
    # 2026-12 第59回: 蹄叉腐爛の削蹄時所見（「蹄の底から黒い臭い液が出ました」）
    "蹄の底から黒い": ("hoof_thrush", "hoof_foul_odor", "hoof_discharge"),
    "蹄から黒い": ("hoof_thrush", "hoof_foul_odor"),
    "黒い臭い液": ("hoof_thrush", "hoof_foul_odor"),
    "背中を触ると嫌が": "body_back_pain",
    "腱が腫れて熱": ("limb_tendon_swelling", "limb_tendon_heat"),
    "腱が熱": "limb_tendon_heat",
    "下顎が腫れて膿": ("gen_swollen_lymph", "body_swelling"),
    "顎の下が腫れて膿": ("gen_swollen_lymph", "body_swelling"),
    "fever": "gen_fever",
    "発熱": "gen_fever",
    "熱がある": "gen_fever",
    "高熱": "gen_fever",
    "lethargy": "gen_lethargy",
    "元気がない": "gen_lethargy",
    "ぐったり": "gen_lethargy",
    "元気ない": "gen_lethargy",
    "沈鬱": "gen_lethargy",
    "depression": "gen_lethargy",
    "weight loss": "gen_weight_loss",
    "体重減少": "gen_weight_loss",
    "痩せた": "gen_weight_loss",
    "痩せてきた": "gen_weight_loss",
    "losing weight": "gen_weight_loss",
    "poor appetite": "gen_poor_appetite",
    "食欲不振": "gen_poor_appetite",
    "食欲がない": "gen_poor_appetite",
    "食べない": "gen_poor_appetite",
    "not eating": "gen_poor_appetite",
    "anorexia": "gen_poor_appetite",
    "dehydration": "gen_dehydration",
    "脱水": "gen_dehydration",
    "swollen lymph nodes": "gen_swollen_lymph",
    "リンパ節腫脹": "gen_swollen_lymph",
    "sweating": "gen_sweating",
    "発汗": "gen_sweating",
    # 2026-10 第74弾: 無汗症（高温多湿の日本で夏に多い — Reed & Bayly 4th ed）
    "汗をかかな": "misc_anhidrosis",
    "汗が出な": "misc_anhidrosis",
    "汗をかけな": "misc_anhidrosis",
    "汗をかく": "gen_sweating",
    "汗をかい": "gen_sweating",
    "recumbent": "gen_recumbent",
    "立てない": "gen_recumbent",
    "横臥": "gen_recumbent",
    "起き上がれない": "gen_recumbent",
    "can't stand": "gen_recumbent",
    "polydipsia": "gen_polydipsia",
    "多飲": "gen_polydipsia",
    "水をよく飲む": "gen_polydipsia",
    "polyuria": "gen_polyuria",
    "多尿": "gen_polyuria",
    "jaundice": "gen_icterus",
    "黄疸": "gen_icterus",
    "icterus": "gen_icterus",
    "pale gums": "gen_pale_mucosa",
    "歯ぐき白い": "gen_pale_mucosa",
    "pale mucous membranes": "gen_pale_mucosa",
    "蒼白": "gen_pale_mucosa",
    "tachycardia": "gen_tachycardia",
    "頻脈": "gen_tachycardia",
    "心拍が速い": "gen_tachycardia",
    "tachypnea": "gen_tachypnea",
    "頻呼吸": "gen_tachypnea",
    "呼吸が速い": "gen_tachypnea",
    # -- Body --
    "back pain": "body_back_pain",
    "背中痛い": "body_back_pain",
    "背部痛": "body_back_pain",
    # 2026-09 第21回精度スイープ（両セッションのユニオン）: 背部痛の飼い主・騎乗者
    # 表現（キッシングスパイン/背部痛/仙腸関節疾患の代表的主訴 — 「背中を痛がって
    # 鞍をつけると嫌がる」等が抽出ゼロだった — Reed & Bayly 4th ed）
    "背中を触ると痛が": "body_back_pain",
    "背中を痛が": "body_back_pain",
    "背中が硬い": "body_back_pain",
    "鞍をつけると嫌が": "body_back_pain",
    "鞍を置くと嫌が": "body_back_pain",
    "鞍を嫌が": "body_back_pain",
    "乗ると嫌が": "body_back_pain",
    "騎乗を嫌が": "body_back_pain",
    "saddle resentment": "body_back_pain",
    "muscle atrophy": "body_muscle_atrophy",
    "筋萎縮": "body_muscle_atrophy",
    "swelling": "body_swelling",
    "腫れ": "body_swelling",
    "edema": "body_edema",
    "むくみ": "body_edema",
    "浮腫": "body_edema",
    "poor coat": "body_poor_coat",
    "毛づやが悪い": "body_poor_coat",
    "dark urine": "body_dark_urine",
    "尿が濃い": "body_dark_urine",
    "茶色い尿": "body_dark_urine",
    # 2026-08 第14弾: 語順ゆれ「尿が茶色い」＋タイイングアップの
    # 定義的所見「突っ張って歩く」（運動後ミオグロビン尿とペアで
    # 労作性横紋筋融解症の教科書的主訴 — Reed & Bayly 4th ed）
    "尿が茶色": "body_dark_urine",
    "コーラ色の尿": "body_dark_urine",
    "突っ張っ": "body_stiffness",
    "abdominal distension": "body_abdominal_distension",
    "お腹が張る": "body_abdominal_distension",
    "muscle fasciculation": "body_muscle_fasciculation",
    "筋肉がピクピク": "body_muscle_fasciculation",
    "hirsutism": "body_hirsutism",
    "多毛": "body_hirsutism",
    "毛が長い": "body_hirsutism",
    # PPIDのhallmark（長毛・換毛遅延）: 「毛が長くて…」の連用形と換毛表現
    "毛が長く": "body_hirsutism",
    "換毛しない": "body_hirsutism",
    "換毛が遅い": "body_hirsutism",
    "毛が生え変わらない": "body_hirsutism",
    "巻き毛": "body_hirsutism",
    "not shedding": "body_hirsutism",
    "failure to shed": "body_hirsutism",
    "stiffness": "body_stiffness",
    "こわばり": "body_stiffness",
    "硬い": "body_stiffness",
    "ventral edema": "body_ventral_edema",
    "下腹部むくみ": "body_ventral_edema",
    "neck crest": "body_neck_crest",
    "首が太い": "body_neck_crest",
    "fat deposits": "body_fat_deposits",
    "脂肪が異常": "body_fat_deposits",
    "emaciation": "body_rib_visible",
    "痩せすぎ": "body_rib_visible",
    # -- Limb --
    "forelimb lameness": "limb_lameness_fore",
    "前肢跛行": "limb_lameness_fore",
    "前脚びっこ": "limb_lameness_fore",
    "前脚かばう": "limb_lameness_fore",
    "前脚をかばって": "limb_lameness_fore",
    # 2026-09 round-29: 「前足」表記（足/脚の表記差）が欠落し
    # 「前足をかばって蹄が熱い」の hot-hoof ペアが片翼だけになっていた
    "前足をかば": "limb_lameness_fore",
    "前あしをかば": "limb_lameness_fore",
    # 2026-09 第33弾: 解剖学用語の「前肢/後肢をかばう」表記（獣医学生・
    # 技術者の入力形）が欠落していた
    "前肢をかば": "limb_lameness_fore",
    "後肢をかば": "limb_lameness_hind",
    "hindlimb lameness": "limb_lameness_hind",
    "後肢跛行": "limb_lameness_hind",
    "後脚をかばって": "limb_lameness_hind",
    "後脚びっこ": "limb_lameness_hind",
    "後脚かばう": "limb_lameness_hind",
    # 2026-08 round-14: 飼い主口語の「後ろ足」系が皆無で「後ろ足を痛がる 蹄が
    # 熱い」の後肢跛行が抽出ゼロだった（前脚系のみ収載）
    "後ろ足を痛がる": "limb_lameness_hind",
    "後ろ足をかばう": "limb_lameness_hind",
    "後ろ足を引きずる": "limb_lameness_hind",
    "後ろ脚を痛がる": "limb_lameness_hind",
    "前足を痛がる": "limb_lameness_fore",
    "前脚を痛がる": "limb_lameness_fore",
    # 2026-10 第63弾: て形・丁寧形（「前足を痛がっています」）は終止形キーに
    # 不一致で抽出ゼロ — hot-hoof ペア（蹄熱感+前肢跛行）が発火しなかった
    "前足を痛が": "limb_lameness_fore",
    "前脚を痛が": "limb_lameness_fore",
    "後ろ足を痛が": "limb_lameness_hind",
    "後ろ足を引きずっ": "limb_lameness_hind",
    "後ろ脚を引きずっ": "limb_lameness_hind",
    "後ろ脚を痛が": "limb_lameness_hind",
    # 労作性横紋筋融解症（タイイングアップ）の飼い主表現「筋肉が硬くなって」
    # （「硬い」終止形のみ収載でく形が不一致）
    "筋肉が硬": "body_stiffness",
    "筋肉がカチカチ": "body_stiffness",
    "筋肉がガチガチ": "body_stiffness",
    "lameness": "limb_lameness_fore",
    "跛行": "limb_lameness_fore",
    "びっこ": "limb_lameness_fore",
    "limping": "limb_lameness_fore",
    "足を引きずる": "limb_lameness_fore",
    "脚を引きずる": "limb_lameness_fore",
    "足を引きずって": "limb_lameness_fore",
    # 非負重跛行（急性の完全免重 — 蹄膿瘍/骨折/蹄葉炎の救急主訴。
    # 肢は特定できないため fore に解決し hot-hoof/膿瘍ddxファミリーへ）
    "足を着けな": "limb_lameness_fore",
    "足をつけな": "limb_lameness_fore",
    "片足を着け": "limb_lameness_fore",
    "片足をつけ": "limb_lameness_fore",
    "足を全く着け": "limb_lameness_fore",
    "non-weight bearing": "limb_lameness_fore",
    "joint swelling": "limb_joint_swelling",
    "関節腫脹": "limb_joint_swelling",
    "関節が腫れ": "limb_joint_swelling",
    "tendon heat": "limb_tendon_heat",
    "腱が熱い": "limb_tendon_heat",
    "tendon swelling": "limb_tendon_swelling",
    "腱が腫れ": "limb_tendon_swelling",
    "windpuffs": "limb_windpuffs",
    "ウインドパフ": "limb_windpuffs",
    "splints": "limb_splints",
    "ソエ": "limb_splints",
    "digital pulse": "limb_digital_pulse",
    "蹄脈が強い": "limb_digital_pulse",
    "upward fixation": "limb_upward_fixation",
    "膝蓋骨固定": "limb_upward_fixation",
    # -- Hoof --
    "laminitis": "hoof_laminitis_signs",
    "蹄葉炎": "hoof_laminitis_signs",
    "hoof abscess": "hoof_abscess",
    "蹄膿瘍": "hoof_abscess",
    "hoof heat": "hoof_heat",
    "蹄が熱い": "hoof_heat",
    # 2026-09 round-29: 連用形「蹄が熱くて」と指動脈系の飼い主表現が欠落
    "蹄が熱く": "hoof_heat",
    # 歩きたがらない＝跛行の飼い主表現（蹄葉炎の「卵の殻の上を歩く」歩様 — 2026-10 第42回）
    "歩きたがら": "limb_lameness_fore",
    # 下顎リンパ節腫脹（腺疫の定義的所見 — 飼い主は「あごの下が腫れた」と表現）
    "下顎が腫れ": "gen_swollen_lymph",
    # 2026-10 第74弾: 咽喉頭部の腫脹（腺疫の咽後リンパ節膿瘍）・ひらがな跛行
    "喉が腫れ": "gen_swollen_lymph",
    "喉のあたりが腫れ": "gen_swollen_lymph",
    "首が腫れ": "gen_swollen_lymph",
    "後ろ足をひきず": "limb_lameness_hind",
    "前足をひきず": "limb_lameness_fore",
    "あごの下が腫れ": "gen_swollen_lymph",
    "顎の下が腫れ": "gen_swollen_lymph",
    "のどが腫れ": "gen_swollen_lymph",
    "歩くのを嫌が": "limb_lameness_fore",
    "蹄が熱を持": "hoof_heat",
    "指動脈の拍動": "limb_digital_pulse",
    "指動脈が強く": "limb_digital_pulse",
    "指動脈拍動": "limb_digital_pulse",
    "デジタルパルス": "limb_digital_pulse",
    # 2026-09 round-36: 指動脈拍動の飼い主表現（用語を知らない場合の
    # 「触ると脈を感じる/脈がドクドクする」— Adams & Stashak 7th ed の
    # bounding digital pulse に相当）
    "触ると脈": "limb_digital_pulse",
    "脈を感じ": "limb_digital_pulse",
    "脈が触れ": "limb_digital_pulse",
    "脈がドクドク": "limb_digital_pulse",
    "thrush": "hoof_thrush",
    "蹄叉腐爛": "hoof_thrush",
    "hoof crack": "hoof_crack",
    "蹄の亀裂": "hoof_crack",
    "裂蹄": "hoof_crack",
    "white line disease": "hoof_white_line",
    "白線病": "hoof_white_line",
    "hoof foul odor": "hoof_foul_odor",
    "蹄が臭い": "hoof_foul_odor",
    "navicular": "hoof_navicular",
    "舟状骨": "hoof_navicular",
    # -- Respiratory --
    "cough": "resp_cough",
    "咳": "resp_cough",
    "せき": "resp_cough",
    "coughing": "resp_cough",
    "nasal discharge": "resp_nasal_discharge",
    "鼻水": "resp_nasal_discharge",
    "鼻汁": "resp_nasal_discharge",
    "epistaxis": "resp_epistaxis",
    "鼻血": "resp_epistaxis",
    "鼻出血": "resp_epistaxis",
    "labored breathing": "resp_labored_breathing",
    "呼吸困難": "resp_labored_breathing",
    "息が荒い": "resp_labored_breathing",
    "呼吸が辛そう": "resp_labored_breathing",
    "stridor": "resp_stridor",
    "喘鳴": "resp_stridor",
    "異常呼吸音": "resp_stridor",
    # 馬喘息（IAD/RAO）の飼い主表現: 喘鳴音・運動時の咳（Reed & Bayly 4th ed）
    "ゼーゼー": "resp_abnormal_lung_sounds",
    "ぜーぜー": "resp_abnormal_lung_sounds",
    "ヒューヒュー": "resp_abnormal_lung_sounds",
    "運動すると咳": "resp_cough_at_exercise",
    "運動後に咳": "resp_cough_at_exercise",
    "運動中に咳": "resp_cough_at_exercise",
    "運動時の咳": "resp_cough_at_exercise",
    "exercise intolerance": "resp_exercise_intolerance",
    "運動不耐性": "resp_exercise_intolerance",
    "すぐバテる": "resp_exercise_intolerance",
    "パフォーマンス低下": "resp_exercise_intolerance",
    # -- Digestive --
    "colic": "dig_colic_signs",
    "疝痛": "dig_colic_signs",
    "お腹痛い": "dig_colic_signs",
    "腹痛": "dig_colic_signs",
    # Behavioral colic signs owners actually type (2026-08 accuracy audit)
    "前掻き": "dig_colic_signs",
    "前搔き": "dig_colic_signs",
    "転がる": "dig_colic_signs",
    "寝転がる": "dig_colic_signs",
    "お腹を蹴る": "dig_colic_signs",
    # 前方形（〜痛がっている/蹴っている/転がって等の活用でも一致する連用形）
    "お腹を痛が": "dig_colic_signs",
    "お腹を蹴っ": "dig_colic_signs",
    "転がっ": "dig_colic_signs",
    "pawing": "dig_colic_signs",
    "rolling": "dig_colic_signs",
    "立ちたがらない": "gen_recumbent",
    "diarrhea": "dig_diarrhea",
    "下痢": "dig_diarrhea",
    "constipation": "dig_constipation",
    "便秘": "dig_constipation",
    "bloat": "dig_bloat",
    "鼓脹": "dig_bloat",
    "bloody stool": "dig_bloody_stool",
    "血便": "dig_bloody_stool",
    "drooling": "dig_salivation",
    "流涎": "dig_salivation",
    "よだれ": "dig_salivation",
    # 食道閉塞（チョーク）の主訴 — 嚥下不能は流涎として発現（dysphagia proxy）
    "飲み込め": "dig_salivation",
    "飲み込まない": "dig_salivation",
    "嚥下困難": "dig_salivation",
    "can't swallow": "dig_salivation",
    "dysphagia": "dig_salivation",
    # 鼻孔からの飼料・唾液の逆流 = チョークの hallmark（Reed & Bayly 4th ed）。
    # 飼料の鼻腔逆流は嚥下不能（dysphagia）の発現そのものなので、両所見に解決
    # して {dig_salivation, resp_bilateral_discharge} のチョーク症候群ペアを
    # 発火させる（従来は片所見のみで、咳と併記されると呼吸器感染が上位だった）
    "鼻から餌": ("resp_bilateral_discharge", "dig_salivation"),
    "鼻から食べ物": ("resp_bilateral_discharge", "dig_salivation"),
    "鼻から飼料": ("resp_bilateral_discharge", "dig_salivation"),
    "鼻からエサ": ("resp_bilateral_discharge", "dig_salivation"),
    "feed from nostrils": ("resp_bilateral_discharge", "dig_salivation"),
    "food from nose": ("resp_bilateral_discharge", "dig_salivation"),
    "gastric reflux": "dig_gastric_reflux",
    "胃液逆流": "dig_gastric_reflux",
    "teeth grinding": "dig_bruxism",
    "歯ぎしり": "dig_bruxism",
    "bruxism": "dig_bruxism",
    "reduced gut sounds": "dig_reduced_gut",
    "腸音減少": "dig_reduced_gut",
    # -- Skin --
    "hair loss": "skin_hair_loss",
    "脱毛": "skin_hair_loss",
    "毛が抜ける": "skin_hair_loss",
    # たてがみ・尾根部の擦りつけは馬の掻痒の典型（夏癬=Culicoides過敏症 — 2026-10 第73弾）
    "皮膚がかゆ": "skin_itching",
    "かゆが": "skin_itching",
    "たてがみをこす": "skin_itching",
    "尾をこす": "skin_itching",
    "しっぽをこす": "skin_itching",
    "尻尾をこす": "skin_itching",
    "柱にこすりつけ": "skin_itching",
    "itching": "skin_itching",
    "痒い": "skin_itching",
    "掻いてる": "skin_itching",
    "hives": "skin_hives",
    "蕁麻疹": "skin_hives",
    "urticaria": "skin_hives",
    "skin lesions": "skin_lesions",
    "皮膚病変": "skin_lesions",
    "crusting": "skin_crusting",
    "痂皮": "skin_crusting",
    "かさぶた": "skin_crusting",
    "photosensitivity": "skin_photosensitivity",
    "光線過敏": "skin_photosensitivity",
    "sarcoid": "skin_sarcoid",
    "サルコイド": "skin_sarcoid",
    # 2026-09 Round 19: 皮膚腫瘤の飼い主表現（サルコイド=馬で最多の皮膚腫瘍、
    # 蕁麻疹=急性の膨疹）— 「皮膚にボコボコしたしこりが多数」が抽出ゼロだった
    "皮膚にしこり": "skin_sarcoid",
    "しこりが多数": "skin_sarcoid",
    "イボ状のできもの": "skin_sarcoid",
    "イボができ": "skin_sarcoid",
    "皮膚にボコボコ": "skin_hives",
    "じんましん": "skin_hives",
    "wound": "skin_wound",
    "傷": "skin_wound",
    "外傷": "skin_wound",
    # -- Eye --
    "eye discharge": "eye_discharge",
    "目やに": "eye_discharge",
    "squinting": "eye_squinting",
    "目を細める": "eye_squinting",
    # 2026-09 Round 19: 連用形と羞明の飼い主表現（ERU/角膜潰瘍の代表的主訴）
    "目を細め": "eye_squinting",
    "まぶしそう": "eye_squinting",
    "まぶしがる": "eye_squinting",
    "tearing": "eye_tearing",
    "涙目": "eye_tearing",
    "流涙": "eye_tearing",
    "涙が出": "eye_tearing",
    "涙がたくさん": "eye_tearing",
    # 2026-10 第80弾: 眼瞼・眼周囲の腫脹（従来は body_swelling に化けて肥満細胞腫・
    # 頸静脈血栓性静脈炎へ誤誘導されていた）
    "目が腫れ": "eye_swelling",
    "目の周りが腫れ": "eye_swelling",
    "まぶたが腫れ": "eye_swelling",
    "瞼が腫れ": "eye_swelling",
    "汗をかきません": "misc_anhidrosis",
    "汗をかいていな": "misc_anhidrosis",
    "目が白く濁": "eye_cloudiness",
    "目が濁": "eye_cloudiness",
    "目が白っぽ": "eye_cloudiness",
    "角膜が白": "eye_cloudiness",
    "涙が多い": "eye_tearing",
    "cloudy eye": "eye_cloudiness",
    "目が白い": "eye_cloudiness",
    "目の白濁": "eye_cloudiness",
    "eye swelling": "eye_swelling",
    "目の腫れ": "eye_swelling",
    "uveitis": "eye_uveitis_signs",
    "ぶどう膜炎": "eye_uveitis_signs",
    # -- Neuro --
    "ataxia": "neuro_ataxia",
    "運動失調": "neuro_ataxia",
    "ふらふら": "neuro_ataxia",
    # 2026-09 Round 19: 分回し歩様（EPM/頸椎症の飼い主表現）
    "振り回すように歩": "neuro_ataxia",
    "ふらついて歩": "neuro_ataxia",
    "seizure": "neuro_seizure",
    "発作": "neuro_seizure",
    "けいれん": "neuro_seizure",
    "tremor": "neuro_tremor",
    "振戦": "neuro_tremor",
    "震え": "neuro_tremor",
    "head tilt": "neuro_head_tilt",
    "首が傾く": "neuro_head_tilt",
    "circling": "neuro_circling",
    "旋回": "neuro_circling",
    "behavior change": "neuro_behavior_change",
    "行動変化": "neuro_behavior_change",
    "aggression": "neuro_aggression",
    "攻撃的": "neuro_aggression",
    "hyperesthesia": "neuro_hyperesthesia",
    "過敏": "neuro_hyperesthesia",
    "tail paralysis": "neuro_tail_paralysis",
    "尾の麻痺": "neuro_tail_paralysis",
    # -- Cardio --
    "heart murmur": "cardio_murmur",
    "心雑音": "cardio_murmur",
    "irregular rhythm": "cardio_irregular_rhythm",
    "不整脈": "cardio_irregular_rhythm",
    "syncope": "cardio_syncope",
    "失神": "cardio_syncope",
    "jugular pulse": "cardio_jugular_pulse",
    "頚静脈怒張": "cardio_jugular_pulse",
    # -- Reproductive --
    "vulvar discharge": "repro_vulvar_discharge",
    "陰部排出物": "repro_vulvar_discharge",
    "abortion": "repro_abortion",
    "流産": "repro_abortion",
    "dystocia": "repro_dystocia",
    "難産": "repro_dystocia",
    "retained placenta": "repro_placenta_retained",
    "胎盤停滞": "repro_placenta_retained",
    "testicular swelling": "repro_testicular_swelling",
    "精巣腫脹": "repro_testicular_swelling",
    "udder changes": "repro_udder_changes",
    "乳房変化": "repro_udder_changes",
    # -- Dental --
    "quidding": "dental_quidding",
    "クイディング": "dental_quidding",
    "食べこぼし": "dental_quidding",
    # 2026-09 Round 21: quidding の飼い主表現（歯の鋭利点・波状歯・EOTRH等の
    # 教科書的主訴 — 「口から餌をこぼす」が抽出ゼロだった）
    "餌をこぼ": "dental_quidding",
    "エサをこぼ": "dental_quidding",
    "口から餌": "dental_quidding",
    "口からエサ": "dental_quidding",
    "食べるのが遅く": "dental_quidding",
    "丸めて吐き出": "dental_quidding",
    "bad breath": "dental_bad_breath",
    "口臭": "dental_bad_breath",
    "facial swelling": "dental_facial_swelling",
    "顔の腫れ": "dental_facial_swelling",
    "bit resistance": "dental_bit_resistance",
    "ハミを嫌がる": "dental_bit_resistance",
    # -- Foal --
    "foal diarrhea": "foal_diarrhea",
    "子馬の下痢": "foal_diarrhea",
    "foal lethargy": "foal_lethargy",
    "子馬の元気がない": "foal_lethargy",
    "foal fever": "foal_fever",
    "子馬の発熱": "foal_fever",
    "foal joint swelling": "foal_joint_swelling",
    "子馬の関節腫脹": "foal_joint_swelling",
    "foal limb deformity": "foal_limb_deformity",
    "子馬の肢変形": "foal_limb_deformity",
    "failure to stand": "foal_failure_stand",
    "立てない子馬": "foal_failure_stand",
    "weak suckle": "foal_weak_suckle",
    "吸啜力低下": "foal_weak_suckle",
    "umbilical swelling": "foal_umbilical_swelling",
    "臍が腫れ": "foal_umbilical_swelling",
    "meconium retention": "foal_meconium_retention",
    "胎便停滞": "foal_meconium_retention",
    # -- Urinary --
    "hematuria": "uri_hematuria",
    "血尿": "uri_hematuria",
    "dysuria": "uri_dysuria",
    "排尿困難": "uri_dysuria",
    "stranguria": "uri_stranguria",
    "排尿痛": "uri_stranguria",
    "discolored urine": "uri_discolored_urine",
    "尿の色異常": "uri_discolored_urine",
    # 肢の熱感（飼い主は蹄と肢を区別しない — 前肢熱感は蹄熱感+前肢跛行の
    # 両所見として hot-hoof ペアへ。2026-10 第67弾）
    "前足が熱": ("hoof_heat", "limb_lameness_fore"),
    "前肢が熱": ("hoof_heat", "limb_lameness_fore"),
    "後ろ足が熱": ("hoof_heat", "limb_lameness_hind"),
    "後肢が熱": ("hoof_heat", "limb_lameness_hind"),
    "足が熱い": "hoof_heat",
    "足が熱く": "hoof_heat",
    # -- 2026-10 第43回監査（抽出ゼロの飼い主表現） --
    "食べず": "gen_poor_appetite",
    "食べな": "gen_poor_appetite",
    "餌を残": "gen_poor_appetite",
    "飼い葉を残": "gen_poor_appetite",
    "足がむくん": "limb_filling",
    "脚がむくん": "limb_filling",
    "肢がむくん": "limb_filling",
    "足がむくみ": "limb_filling",
    "足が腫れ": "limb_filling",
    "運動を嫌が": "resp_exercise_intolerance",
    "すぐ疲れ": "resp_exercise_intolerance",
    "熱があ": "gen_fever",
    "熱っぽ": "gen_fever",
    "皮膚にイボ": "skin_sarcoid",
    "イボがあ": "skin_sarcoid",
    "いぼがあ": "skin_sarcoid",
    "皮膚にいぼ": "skin_sarcoid",
    # -- 2026-10 第45回監査 --
    "ご飯をこぼ": "dental_quidding",
    "飼い葉をこぼ": "dental_quidding",
    "食べるのが遅": "dental_quidding",
    "皮膚にこぶ": "skin_sarcoid",
    "こぶがたくさん": "skin_sarcoid",
    "こぶができ": "skin_sarcoid",
    # 局所の腫脹+熱感（全身性発熱ではない）— 四肢の蜂窩織炎/リンパ管炎の所見
    "腫れて熱を持": ("limb_filling", "limb_tendon_heat"),
    "熱を持って腫れ": ("limb_filling", "limb_tendon_heat"),
}

# Lazily built equine finding keys and symptom list
_EQUINE_FINDING_KEYS: set[str] | None = None
_EQUINE_SYMPTOMS: list[dict[str, str]] | None = None


def _build_equine_finding_keys() -> set[str]:
    global _EQUINE_FINDING_KEYS
    if _EQUINE_FINDING_KEYS is None:
        _EQUINE_FINDING_KEYS = set()
        for _cat, _items in _get_equine_health_check_items().items():
            for _key, _ja, _en in _items:
                _EQUINE_FINDING_KEYS.add(_key)
    return _EQUINE_FINDING_KEYS


def _build_equine_symptoms() -> list[dict[str, str]]:
    global _EQUINE_SYMPTOMS
    if _EQUINE_SYMPTOMS is None:
        _EQUINE_SYMPTOMS = []
        for _cat, _items in _get_equine_health_check_items().items():
            for _key, _ja, _en in _items:
                _EQUINE_SYMPTOMS.append({"id": _key, "name_ja": _ja, "name_en": _en, "category": _cat})
    return _EQUINE_SYMPTOMS


def _extract_equine_symptoms(text: str) -> list[str]:
    """Extract equine finding keys from natural language text."""
    from api.chat.symptom_extractor import normalize_chat_text

    text_lower = normalize_chat_text(text).lower()
    matched: set[str] = set()

    # Direct name matches from health check items
    for sym in _build_equine_symptoms():
        if sym["name_ja"].lower() in text_lower or sym["name_en"].lower() in text_lower:
            matched.add(sym["id"])

    # Alias matches（値はstrまたは複数所見のtuple — 例: 鼻からの飼料逆流は
    # 両側鼻汁＋嚥下不能の両所見として解決する）
    valid_keys = _build_equine_finding_keys()
    for alias, finding_key in EQUINE_SYMPTOM_ALIASES.items():
        if alias not in text_lower:
            continue
        keys = finding_key if isinstance(finding_key, tuple) else (finding_key,)
        # 裸の「足を〜」キー（前肢既定）は「後ろ足を〜」の部分文字列として
        # 必ず発火するため、全出現が「後ろ/後」直後なら前肢所見を付与しない
        # （後肢跛行の主訴に前肢跛行が混入していた — 2026-10 第41回監査）。
        if alias[0] in "足脚" and "limb_lameness_fore" in keys and _all_occurrences_hind(text_lower, alias):
            keys = tuple(k for k in keys if k != "limb_lameness_fore")
        for key in keys:
            if key in valid_keys:
                matched.add(key)

    # 部位特異的な腫脹（リンパ節腫脹）が取れたら汎用の体表腫脹を落とす
    # （「喉が腫れて」の汎用「腫れ」照合でリンパ管炎・外傷感染が腺疫を希釈していた
    # — 2026-10 第74弾。症状抽出の _SUBSUMES と同じ包含ルール）。
    # 四肢の腫脹（limb_filling）も同様 — 「後肢が腫れて熱を持つ」で汎用の体表腫脹が
    # 肥満細胞腫・頸静脈炎を上位に引き上げていた（2026-10 第82弾）。
    if matched & {"gen_swollen_lymph", "eye_swelling", "limb_filling"}:
        matched.discard("body_swelling")

    return list(matched)


def _all_occurrences_hind(text: str, alias: str) -> bool:
    """True when every occurrence of ``alias`` is directly preceded by 後ろ/後."""
    idx = text.find(alias)
    if idx < 0:
        return False
    while idx >= 0:
        if not (text[max(0, idx - 2) : idx] == "後ろ" or text[max(0, idx - 1) : idx] == "後"):
            return False
        idx = text.find(alias, idx + 1)
    return True


def _match_equine_symptoms_to_diseases(finding_keys: list[str]) -> list[dict]:
    """Match equine finding keys to equine diseases.

    Delegates to the equine checkbox engine (generate_differential_diagnosis:
    IDF weighting + prevalence prior + syndrome-finding floors) so chat and
    checker rank identically. The previous standalone Jaccard scorer had no
    prevalence prior, so checking "colic signs" alone ranked uterine torsion
    first and the Colic entry itself 67th.
    """
    if not finding_keys:
        return []

    try:
        from api.species.equine_diseases import _equine_prevalence_tier, generate_differential_diagnosis
    except ImportError:  # pragma: no cover - equine module optional
        return []

    key_set = set(finding_keys)
    n_user = len(key_set)
    matches = []
    for item in generate_differential_diagnosis(key_set):
        disease = item.disease
        disease_findings = set(disease.associated_findings)
        confidence = min(item.confidence_pct, 95.0)
        # Cap when very few user symptoms were provided (same low-information
        # guard as the generic species chat path).
        if n_user == 1:
            confidence = min(confidence, 35.0)
        elif n_user == 2:
            confidence = min(confidence, 55.0)
        matches.append(
            {
                "disease_id": disease.id,
                "name_ja": disease.name_ja,
                "name_en": disease.name_en,
                "severity": disease.severity,
                "similarity_score": round(min(item.weighted_score, 1.0), 3),
                # Sort on the uncapped score: capping first collapsed boosted
                # entries into insertion-order ties (same bug class as the
                # generic matcher's round-9 fix). Popped before returning.
                "_rank_score": item.weighted_score,
                # Exposed so the chat card renders the frequency chip and the
                # 「一般的な疾患の鑑別も確認」note for horses too (other species
                # already carried it — 第38弾 visibility layer).
                "prevalence_tier": _equine_prevalence_tier(disease.name_en) or None,
                "confidence_percent": confidence,
                "matched_symptoms": sorted(item.matched_findings),
                "unmatched_user_symptoms": sorted(key_set - disease_findings),
                "additional_disease_symptoms": sorted(disease_findings - key_set),
                "description": disease.description_ja,
                "description_ja": disease.description_ja,
                "description_en": disease.name_en,
                "recommended_tests": [f"{ja} ({en})" for _, ja, en in disease.recommended_exams],
            }
        )

    matches.sort(key=lambda m: m["_rank_score"], reverse=True)
    for m in matches:
        m.pop("_rank_score", None)
    return matches


# Symptom extractor & disease matcher extracted to api/chat/
from api.chat.disease_matcher import _match_species_symptoms_to_diseases  # noqa: F401
from api.chat.symptom_extractor import (  # noqa: F401
    ID_SYNONYMS,
    _extract_species_symptoms,
    is_negated_mention,
)

# =============================================================================
# SYMPTOM EXTRACTION FROM TEXT
# =============================================================================


def extract_symptoms_from_text(text: str) -> list:
    """
    Extract symptom IDs from natural language text.

    Uses Claude AI extraction if enabled, falls back to manual aliases on error.

    Args:
        text: User input text describing symptoms

    Returns:
        List of matched symptom IDs
    """
    # Attempt AI extraction if enabled.
    # 2026-12: AI の結果はここでは返さず、下の手動抽出（最長一致・否定ガード・
    # 丁寧語正規化・レガシー語彙へのフォールバック）で何も取れなかった時の
    # 予備としてだけ使う。以前は AI 側が何か返すとそのまま返しており、AI が
    # 失敗した時の素朴な部分一致（_manual_extraction）が lameness_or_limping
    # など犬の旧語彙に無いIDを返して、本番の犬のチャットが候補0件になっていた
    # （例:「後ろ足を引きずっています」）。
    _ai_symptoms: list = []
    if _AI_EXTRACTION_ENABLED:
        extractor = _get_ai_extractor()
        if extractor:
            try:
                result = extractor.extract(
                    text=text,
                    patient_species="dog",
                    language="auto",
                    # 失敗時の結果をキャッシュしない従来の分岐を保つため True のまま。
                    # 素朴な部分一致の代替結果は下の method 判定で使わない。
                    allow_fallback=True,
                )
                symptoms = result.get("symptoms", [])
                method = result.get("method", "unknown")
                confidence = result.get("confidence", 0.0)
                logger.info(f"Symptom extraction: method={method} confidence={confidence} symptoms={len(symptoms)}")
                # 実際のモデル出力だけを予備に残す（素朴な部分一致の代替結果は使わない）
                if method == "claude" and symptoms:
                    _ai_symptoms = [str(s) for s in symptoms]
            except Exception as e:
                logger.warning("AI extraction failed, falling back to manual: %s", e)

    # Manual extraction (original algorithm)
    from api.chat.symptom_extractor import normalize_chat_text

    text_lower = normalize_chat_text(text).lower()
    matched_symptoms = set()

    # Cross-vocabulary fallback: legacy dog vocabulary (52 IDs) differs from the
    # species-specific vocabularies. When an alias resolves to an ID outside
    # SYMPTOM_IDS (e.g. "weakness" from 起立不能, "dropsy" from 腹水, "anorexia"),
    # try a small synonym map to fall back to a valid generic ID.
    _LEGACY_FALLBACK = {
        # 耳介下垂（チンチラ向け ear_drooping キー）は犬では顔面神経麻痺/
        # 中耳炎の徴候 — facial_droop へ（2026-10 第39回）
        "weakness": ["lethargy", "exercise_intolerance"],
        # 関節を痛がる（2026-10 第67弾）— レガシー犬は関節腫脹/こわばりで保持
        "joint_pain_or_stiffness": ["joint_swelling", "stiffness"],
        "swollen_joints": ["joint_swelling"],
        "miliary_dermatitis": ["skin_rashes", "itching"],
        # 脂漏・皮膚臭（2026-10 第42回）
        "greasy_coat": ["greasy_skin"],
        # 耳の触診痛（2026-10 第77弾）
        "ear_pain": ["ear_scratching", "head_shaking"],
        "dropsy": ["bloating", "abdominal_distension"],
        "ascites": ["bloating", "abdominal_distension"],
        "effusion": ["labored_breathing", "bloating"],
        "appetite_loss": ["loss_of_appetite"],
        "anorexia": ["loss_of_appetite"],
        "depression": ["lethargy"],
        "recumbency": ["lethargy", "exercise_intolerance"],
        "obtundation": ["lethargy"],
        "cachexia": ["weight_loss", "muscle_wasting"],
        "emaciation": ["weight_loss", "muscle_wasting"],
        "polyuria": ["frequent_urination"],
        "excessive_urination": ["frequent_urination"],
        "polydipsia": ["excessive_thirst"],
        "tachypnea": ["labored_breathing"],
        "dyspnea": ["labored_breathing"],
        "icterus": ["jaundice"],
        "syncope": ["fainting"],
        "collapse": ["fainting"],
        "prostration": ["fainting", "lethargy"],
        "abdominal_distension": ["bloating"],
        "regurgitation": ["vomiting"],
        "incoordination": ["ataxia"],
        # "足を引きずる"/"limping" aliases resolve to lameness_or_limping, which the
        # legacy dog vocabulary carries as plain "limping" — without this mapping
        # the dog chat's own quick-tap suggestion extracted nothing.
        "lameness_or_limping": ["limping"],
        "lameness": ["limping"],
        # "itchy skin" resolves to the scratching/flashing IDs (fish vocabulary);
        # the legacy dog vocabulary carries pruritus as "itching".
        "scratching": ["itching"],
        "flashing": ["itching"],
        # "口臭がひどい" resolves to foul_breath (species vocabularies); the
        # legacy dog vocabulary carries halitosis as "bad_breath".
        "foul_breath": ["bad_breath"],
        # "陰部から膿" resolves to genital_discharge (species vocabularies); the
        # legacy dog vocabulary carries it as vulvar_discharge (pyometra).
        "genital_discharge": ["vulvar_discharge"],
        "vaginal_discharge": ["vulvar_discharge"],
        # "目が白く濁っている" resolves to cloudy_eye/cloudy_eyes (species
        # vocabularies); the legacy dog vocabulary uses cloudiness_in_eyes —
        # without this bridge the cataract complaint extracted nothing.
        "cloudy_eye": ["cloudiness_in_eyes"],
        "corneal_cloudiness": ["cloudiness_in_eyes"],
        "cloudy_eyes": ["cloudiness_in_eyes"],
        # "皮膚が赤い" resolves to skin_lesions (species vocabularies); the
        # legacy dog vocabulary carries skin redness/rash as skin_rashes —
        # without this bridge the pruritic-dermatitis complaint lost a symptom.
        "skin_lesions": ["skin_rashes"],
        # 鼻鏡・皮膚の痂皮（鼻が乾いてガサガサ等 — 2026-10 第40回）
        "crusting": ["skin_lesions", "skin_rashes"],
        # "背中を丸めて" resolves to hunched_posture (pain posture); the legacy
        # dog vocabulary expresses guarded/painful posture as reluctance_to_move
        # (IVDD's classic presentation alongside tremors).
        "hunched_posture": ["reluctance_to_move"],
        # "口を痛がる" resolves to pain; the legacy dog vocabulary has no
        # generic pain ID — guarded behaviour is the closest signal.
        "pain": ["reluctance_to_move"],
        # "食べられない" resolves to difficulty_eating (species vocabularies).
        "difficulty_eating": ["loss_of_appetite"],
        # "後ろ足がふらつく" resolves to hind_leg_weakness (species
        # vocabularies); the legacy dog vocabulary carries pelvic-limb signs
        # only as limping — without this bridge the phrase fell through to the
        # shorter "ふらつく"→ataxia→tremors and orthopedic diseases never
        # ranked for the classic hindlimb-weakness complaint.
        "hind_leg_weakness": ["limping"],
        # 腰を左右に振る歩様（スウェイ歩様 — 股関節形成不全の古典像。2026-10 第83弾）
        "swaying_gait": ["limping"],
        # "ジャンプしなくなった" resolves to reluctance_to_jump (feline DJD
        # vocabulary); the legacy dog vocabulary expresses the same functional
        # decline as stiffness/reluctance_to_move (canine osteoarthritis).
        "reluctance_to_jump": ["stiffness", "reluctance_to_move"],
        # "毛づくろいしすぎ" resolves to excessive_grooming (cat/hamster/ferret
        # vocabularies); dogs overgroom as excessive licking.
        "excessive_grooming": ["excessive_licking"],
        # "お尻が汚れて" resolves to abnormal_cecotropes (rabbit/chinchilla
        # vocabularies — uneaten cecotropes are the most common cause of a
        # dirty bottom in hindgut fermenters); dogs express it as diarrhea.
        "abnormal_cecotropes": ["diarrhea"],
        # "爪が伸びすぎ/巻き爪" resolves to nail_abnormalities (cat
        # vocabulary); an ingrown claw presents in the legacy dog vocabulary
        # as a painful foot/limp.
        "nail_abnormalities": ["limping"],
        # "歯茎から血が出て" resolves to bleeding_gums (guinea-pig scurvy
        # vocabulary); the legacy dog vocabulary's closest periodontal signal
        # is halitosis — without this the gingival-bleeding complaint lost a
        # symptom entirely.
        "bleeding_gums": ["bad_breath"],
        # "顔が腫れて" resolves to facial_swelling (cat/bird vocabularies); the
        # legacy dog vocabulary's closest signals are periocular swelling and
        # a palpable mass (tooth-root abscess / sting presentations).
        "facial_swelling": ["eye_swelling", "lumps_bumps"],
        "hind_limb_weakness": ["limping"],
        # "立ち上がりにくい" (difficulty rising — the textbook osteoarthritis
        # sign) resolves to difficulty_standing; the legacy dog vocabulary
        # carries post-rest stiffness as its closest equivalent.
        "difficulty_standing": ["stiffness"],
        # "ぼーっとしている" resolves to staring (species vocabularies); in the
        # legacy dog vocabulary the closest cognitive sign is disorientation
        # (a CDS DISHA sign).
        "staring": ["disorientation"],
        # "夜鳴き" resolves to vocalization_changes (species vocabularies); in
        # geriatric dogs night vocalization is a CDS DISHA sign whose closest
        # legacy equivalent is anxiety.
        "vocalization_changes": ["anxiety"],
        # "できもの" resolves to lumps_and_bumps (species vocabularies); the
        # legacy dog vocabulary carries palpable masses as lumps_bumps —
        # without this bridge the oral-mass complaint extracted nothing.
        "lumps_and_bumps": ["lumps_bumps"],
        # "目が大きく見える" (buphthalmos — the acute-glaucoma owner sign)
        # resolves to eye_bulging; the legacy vocabulary's closest signal.
        "eye_bulging": ["eye_swelling"],
        "pop_eye": ["eye_bulging", "eye_swelling"],
        # 「目が大きく見える」は牛眼（緑内障の眼球拡大）— 外傷性脱出の
        # eye_bulging とは別に、従来どおり眼球腫大として保持（2026-10 第73弾）
        "enlarged_eye": ["eye_swelling"],
        # 顔の擦りつけ（犬では顔面掻痒）・甲状腺/頸部結節（2026-10 第73弾）
        "pawing_at_face": ["itching"],
        "ventroflexion_of_neck": ["lethargy"],
        "palpable_thyroid_nodule": ["swollen_lymph_nodes", "lumps_bumps"],
        # "舌が紫" (cyanosis) has no legacy ID — respiratory compromise is
        # the closest legacy signal for the CHF/airway complaint.
        "cyanosis": ["labored_breathing"],
        # "首を動かさない" (cervical guarding — the classic neck-IVDD sign)
        # resolves to neck_stiffness; the legacy vocabulary now carries
        # neck_pain directly (IVDD / wobbler symptom).
        "neck_stiffness": ["neck_pain", "stiffness", "reluctance_to_move"],
        # "お腹がキュルキュル" (borborygmi) has no legacy ID — gas/bloating is
        # the closest legacy signal for the gurgling-gut complaint.
        "stomach_gurgling": ["bloating"],
        # "草を食べたがる" (grass eating — the classic owner-reported nausea
        # proxy) resolves to nausea; the legacy vocabulary's closest signal.
        "nausea": ["vomiting"],
        # "砂が濡れていない" resolves to decreased_urination (feline blocked-cat
        # vocabulary); the legacy dog vocabulary carries obstruction signs as
        # straining.
        "decreased_urination": ["straining_to_urinate"],
        # "指の間が赤い" (interdigital erythema — pododermatitis/atopy) resolves
        # to skin_redness; the legacy dog vocabulary carries erythema as rashes.
        "skin_redness": ["skin_rashes"],
        # 2026-10 round-43: "耳の中が赤い" (otitis erythema) and melena
        # predicates ("便が黒い") — closest legacy signals.
        "ear_inflammation": ["ear_discharge", "ear_scratching"],
        "vaginal_bleeding": ["vulvar_discharge"],
        # "口を前足で掻く" resolves to pawing_at_mouth (ferret hypoglycemia /
        # oral-pain vocabularies); dogs pawing at the mouth present with
        # hypersalivation as the closest legacy signal.
        "pawing_at_mouth": ["excessive_drooling"],
        # "泡を吹く" resolves to drooling (species vocabularies); the legacy
        # dog vocabulary carries ptyalism as excessive_drooling.
        "drooling": ["excessive_drooling"],
        # "後ろ足が立たなくなった" (acute pelvic-limb failure — IVDD/FCE)
        # resolves to hind_limb_paralysis; the legacy dog vocabulary carries
        # paralysis directly.
        "hind_limb_paralysis": ["paralysis", "limping"],
        # "皮膚が黒ずんで/ゴワゴワ" (lichenification — the chronic-atopy owner
        # sign) resolves to skin_thickening; the legacy dog vocabulary carries
        # chronic skin change as rashes/dry skin.
        "skin_thickening": ["skin_rashes", "dry_skin"],
        # "お腹にしこり" resolves to abdominal_masses (ferret/exotic
        # vocabularies); the legacy dog vocabulary carries palpable masses as
        # lumps_bumps.
        "abdominal_masses": ["lumps_bumps", "bloating"],
        # "頭が傾いて" resolves to head_tilt; the legacy dog vocabulary carries
        # the vestibular sign as head_tilting.
        "head_tilt": ["head_tilting"],
        "nystagmus": ["head_tilting"],
        # "毛づやが悪い" resolves to poor_coat (species vocabularies); no
        # direct legacy coat-quality ID — chronic-disease coat change most
        # closely presents as hair loss in the legacy vocabulary.
        "poor_coat": ["hair_loss"],
        # --- 2026-09 Round 27 ---
        # "歯がぐらぐら" resolves to loose_teeth (guinea-pig scurvy vocabulary);
        # in the legacy dog vocabulary tooth mobility is a periodontal-disease
        # presentation — halitosis is its co-reported anchor sign.
        "loose_teeth": ["bad_breath"],
        # "肉球がえぐれて/足の裏を痛がる" resolves to foot_sores (pododermatitis
        # vocabularies); the legacy dog vocabulary expresses paw complaints
        # through the licking/lameness signals.
        "foot_sores": ["excessive_licking", "limping"],
        # "瞳が開いたまま/目の色が左右で違う" resolves to dilated_pupils (feline
        # vocabulary); the closest legacy dog signals are the visual-deficit IDs.
        "dilated_pupils": ["vision_loss", "cloudiness_in_eyes"],
        # 2026-10 第71弾: 肛門周囲腫脹（肛門嚢膿瘍）は犬では肛門嚢疾患の徴候、
        # 口腔腫脹は歯科・口腔疾患の徴候として最も近いレガシーIDへ。
        "perianal_swelling": ["scooting"],
        "stomatitis": ["bad_breath", "excessive_drooling"],
        "tooth_loss": ["difficulty_eating", "missing_teeth"],
    }

    # 単一IDでは臨床的意味が落ちる主訴の「併記抽出」: 祈りのポーズ
    # （背中を丸める）は防御姿勢であると同時に腹痛姿勢そのもの（Ettinger
    # 8th ed — pancreatitis の prayer position）。従来は hunched_posture→
    # reluctance_to_move の単一解決で腹痛シグナルが消え、嘔吐を伴わない
    # 「震えて背中を丸めて食べない」主訴で膵炎が top-6 圏外だった。
    _LEGACY_COEXTRACT = {
        "hunched_posture": ["abdominal_pain"],
        # スウェイ歩様は跛行であると同時に後躯のこわばり（股関節形成不全・DM）
        "swaying_gait": ["stiffness"],
    }

    def _resolve_legacy_id(sid: str) -> str | None:
        if sid in SYMPTOM_IDS:
            return sid
        for alt in _LEGACY_FALLBACK.get(sid, []):
            if alt in SYMPTOM_IDS:
                return alt
        return None

    # ---------------------------------------------------------------
    # Phase 1: Longest-match-first alias matching
    # Sort aliases by length descending so that longer, more specific
    # phrases match before shorter substrings (e.g. "食欲がない" before
    # "ない", "blood in stool" before "stool").
    # ---------------------------------------------------------------
    _sorted_aliases = sorted(SYMPTOM_ALIASES.keys(), key=len, reverse=True)
    consumed_ranges: list[tuple[int, int]] = []  # track matched text regions
    # 種別IDのまま記録（フォールバック後は perianal_swelling→scooting のように
    # 部位情報が失われ、_SUBSUMES の包含ルールが働かないため — 2026-10 第50回）
    _raw_alias_ids: set[str] = set()

    for alias in _sorted_aliases:
        pos = text_lower.find(alias)
        if pos == -1:
            continue
        if is_negated_mention(text_lower, pos + len(alias)):
            # 「咳はない」等 — 否定された言及は抽出しない
            continue
        # 「乳首/足首/手首が腫れて」の「首が腫れて」（頸部リンパ節）は部位の部分一致 —
        # 重なりを残す設計の本パスでも頸部の所見としては拾わない（2026-10 第78弾）
        if alias.startswith("首") and pos > 0 and text_lower[pos - 1] in "乳足手":
            continue
        raw_id = SYMPTOM_ALIASES[alias]
        _raw_alias_ids.add(raw_id)
        symptom_id = _resolve_legacy_id(raw_id)
        if symptom_id is None:
            continue
        # 併記抽出: 主ID に加え、臨床的に同時に意味されるIDも抽出する
        for co_id in _LEGACY_COEXTRACT.get(raw_id, []):
            if co_id in SYMPTOM_IDS:
                matched_symptoms.add(co_id)
        end = pos + len(alias)
        # Skip if this range overlaps with an already-consumed range
        overlap = False
        for cs, ce in consumed_ranges:
            if pos < ce and end > cs:
                overlap = True
                break
        if overlap:
            # Still add the symptom (same region might describe multiple things)
            matched_symptoms.add(symptom_id)
            continue
        matched_symptoms.add(symptom_id)
        consumed_ranges.append((pos, end))

    # Phase 2: Direct symptom name matches (catch anything aliases missed)
    for symptom in SYMPTOMS:
        name_ja = symptom["name_ja"].lower()
        name_en = symptom["name_en"].lower()
        symptom_id = symptom["id"]
        ja_pos = text_lower.find(name_ja) if name_ja else -1
        en_pos = text_lower.find(name_en) if name_en else -1
        if (ja_pos >= 0 and not is_negated_mention(text_lower, ja_pos + len(name_ja))) or (
            en_pos >= 0 and not is_negated_mention(text_lower, en_pos + len(name_en))
        ):
            matched_symptoms.add(symptom_id)

    # ---------------------------------------------------------------
    # Phase 3: Fuzzy / partial matching for Japanese input
    # If no symptoms matched yet, try splitting by common particles and
    # retrying with individual phrases.  This handles cases like
    # "咳と下痢がある" → ["咳", "下痢がある"] → coughing, diarrhea
    # ---------------------------------------------------------------
    if not matched_symptoms:
        import re as _re

        fragments = _re.split(r"[、。,.と！!？?\s]+", text_lower)
        fragments = [f.strip() for f in fragments if len(f.strip()) >= 1]
        for frag in fragments:
            for alias in _sorted_aliases:
                pos = frag.find(alias)
                if pos >= 0 and alias.startswith("首") and pos > 0 and frag[pos - 1] in "乳足手":
                    continue
                if pos >= 0:
                    # Phase 1/2 と同じ否定ガード: 除外情報のフラグメント経由の
                    # 再抽出を防ぐ（「嘔吐はしていない」等）
                    if is_negated_mention(frag, pos + len(alias)):
                        break
                    sid = _resolve_legacy_id(SYMPTOM_ALIASES[alias])
                    if sid is not None:
                        matched_symptoms.add(sid)
                        break  # one match per fragment is enough
            # Also check direct names
            for symptom in SYMPTOMS:
                _nj = symptom["name_ja"].lower()
                _ne = symptom["name_en"].lower()
                _jp = frag.find(_nj) if _nj else -1
                _ep = frag.find(_ne) if _ne else -1
                if (_jp >= 0 and not is_negated_mention(frag, _jp + len(_nj))) or (
                    _ep >= 0 and not is_negated_mention(frag, _ep + len(_ne))
                ):
                    matched_symptoms.add(symptom["id"])

    # 手動抽出で何も取れなかった時だけ、AI の結果を旧語彙に寄せて使う
    if not matched_symptoms and _ai_symptoms:
        for sid in _ai_symptoms:
            resolved = _resolve_legacy_id(sid)
            if resolved:
                matched_symptoms.add(resolved)

    # 部位特異的な所見は同部位の汎用IDを包含する（種別経路と同じ _SUBSUMES）
    from api.chat.symptom_extractor import _SUBSUMES

    for _specific, _generic in _SUBSUMES.items():
        if _specific in matched_symptoms or _specific in _raw_alias_ids:
            matched_symptoms -= _generic
    return list(matched_symptoms)


# =============================================================================
# ONSET (TIME-COURSE) EXTRACTION FROM TEXT
# =============================================================================

_ONSET_ALIASES: dict[str, str] = {
    # English
    "sudden": "acute",
    "suddenly": "acute",
    "just started": "acute",
    "today": "acute",
    "just now": "acute",
    "this morning": "acute",
    "last night": "acute",
    "few hours ago": "acute",
    "acute": "acute",
    "few days": "subacute",
    "several days": "subacute",
    "a week": "subacute",
    "this week": "subacute",
    "subacute": "subacute",
    "days ago": "subacute",
    "couple of days": "subacute",
    "chronic": "chronic",
    "long time": "chronic",
    "months": "chronic",
    "weeks": "chronic",
    "for a while": "chronic",
    "ongoing": "chronic",
    "persistent": "chronic",
    "keeps coming back": "chronic",
    "recurring": "chronic",
    "always": "chronic",
    # Japanese
    "突然": "acute",
    "急に": "acute",
    "今日から": "acute",
    "さっきから": "acute",
    "今朝から": "acute",
    "昨夜から": "acute",
    "急性": "acute",
    "数日前から": "subacute",
    "2〜3日前から": "subacute",
    "2～3日前から": "subacute",
    "2-3日前から": "subacute",
    "1週間前から": "subacute",
    "先週から": "subacute",
    "数日": "subacute",
    "亜急性": "subacute",
    "ずっと": "chronic",
    "以前から": "chronic",
    "前から": "chronic",
    "長い間": "chronic",
    "慢性": "chronic",
    "何ヶ月も": "chronic",
    "何週間も": "chronic",
    "繰り返し": "chronic",
    "ずっと前から": "chronic",
    "だいぶ前から": "chronic",
}


_ONSET_NUM_PATTERNS = [
    # Japanese numeric onset (highest specificity first)
    # Hours: acute
    (r"(\d+)\s*時間前", "hour"),
    (r"(\d+)\s*hours?\s*ago", "hour"),
    # Days
    (r"(\d+)\s*日前", "day"),
    (r"(\d+)\s*days?\s*ago", "day"),
    # Weeks
    (r"(\d+)\s*週間前", "week"),
    (r"(\d+)\s*週前", "week"),
    (r"(\d+)\s*weeks?\s*ago", "week"),
    # Months
    (r"(\d+)\s*ヶ月前", "month"),
    (r"(\d+)\s*か月前", "month"),
    (r"(\d+)\s*カ月前", "month"),
    (r"(\d+)\s*months?\s*ago", "month"),
    # Years
    (r"(\d+)\s*年前", "year"),
    (r"(\d+)\s*years?\s*ago", "year"),
]


def _classify_onset_from_duration(value: float, unit: str) -> str | None:
    """Classify a numeric duration into acute/subacute/chronic.

    Rules of thumb in clinical practice:
      acute    : <= 3 days
      subacute : 4 days – 2 weeks
      chronic  : >= 2 weeks
    """
    if unit == "hour":
        return "acute"
    if unit == "day":
        if value <= 3:
            return "acute"
        if value <= 14:
            return "subacute"
        return "chronic"
    if unit == "week":
        if value < 1:
            return "acute"
        if value <= 2:
            return "subacute"
        return "chronic"
    if unit in ("month", "year"):
        return "chronic"
    return None


def extract_onset_from_text(text: str) -> str | None:
    """Extract onset (time-course) from natural language text.

    Two-pass extraction:
      1. Numeric duration patterns (e.g. "3 days ago", "2週間前")
         classified into acute / subacute / chronic by clinical thresholds.
      2. Fallback to alias phrase matching for non-numeric expressions.

    Returns "acute", "subacute", "chronic", or None if not detected.
    """
    if not text:
        return None
    text_lower = text.lower()
    # Pass 1: numeric duration patterns (most specific)
    import re as _re

    for pattern, unit in _ONSET_NUM_PATTERNS:
        match = _re.search(pattern, text_lower)
        if match:
            try:
                value = float(match.group(1))
            except (TypeError, ValueError):
                continue
            classified = _classify_onset_from_duration(value, unit)
            if classified:
                return classified
    # Pass 2: alias phrase matching (longest phrase first to prefer specific matches)
    for phrase, onset in sorted(_ONSET_ALIASES.items(), key=lambda kv: -len(kv[0])):
        if phrase in text_lower:
            return onset
    return None


# =============================================================================
# AGE EXTRACTION FROM TEXT
# =============================================================================

_AGE_ALIASES: dict[str, float] = {
    # English
    "puppy": 0.5,
    "kitten": 0.3,
    # Japanese
    "子犬": 0.5,
    "子猫": 0.3,
    "1歳": 1.0,
    "2歳": 2.0,
    "3歳": 3.0,
    "4歳": 4.0,
    "5歳": 5.0,
    "6歳": 6.0,
    "7歳": 7.0,
    "8歳": 8.0,
    "9歳": 9.0,
    "10歳": 10.0,
    "11歳": 11.0,
    "12歳": 12.0,
    "13歳": 13.0,
    "14歳": 14.0,
    "15歳": 15.0,
    "半年": 0.5,
    "生後3ヶ月": 0.25,
    "生後6ヶ月": 0.5,
    "老犬": 10.0,
    "老猫": 12.0,
    "シニア": 9.0,
    # 「高齢です」は最も一般的な高齢表現なのに未収載で年齢抽出ゼロだった
    "高齢": 10.0,
    "年寄り": 10.0,
}


def extract_age_from_text(text: str) -> float | None:
    """Extract approximate age in years from natural language text.

    Returns a float (years) or None if not detected.
    """
    text_lower = text.lower()
    import re

    # Try patterns like "5 years old", "3 year old"
    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:years?\s*old|yo\b|yrs?\b)", text_lower)
    if match:
        return float(match.group(1))
    # Try Japanese alias matches (longest match first)
    for phrase in sorted(_AGE_ALIASES.keys(), key=len, reverse=True):
        if phrase in text_lower:
            return _AGE_ALIASES[phrase]
    return None


def generate_disease_reasoning_ja(disease: dict, symptoms: list, species: str = "dog") -> str:
    """Generate Japanese explanation for why this disease was suggested.

    Uses the species-appropriate noun ("猫" / "ウサギ" / "馬" / …) instead of
    hard-coding 犬, so the reasoning paragraph in the chat panel makes sense for
    every supported species.
    """
    matched_count = len(disease.get("matched_symptoms", []))
    total_symptoms = matched_count + len(disease.get("unmatched_user_symptoms", []))
    sp_ja = SPECIES_LABELS.get(species or "dog", {}).get("ja", "患者")
    return f"患者（{sp_ja}）の症状セット（{matched_count}/{total_symptoms}）が{disease['name_ja']}と高く一致しており、類似度は{int(disease['similarity_score'] * 100)}%です。"


def generate_disease_reasoning_en(disease: dict, symptoms: list, species: str = "dog") -> str:
    """Generate English explanation for why this disease was suggested.

    Uses the species-appropriate noun ("cat" / "rabbit" / "horse" / …) instead
    of hard-coding "dog".
    """
    matched_count = len(disease.get("matched_symptoms", []))
    total_symptoms = matched_count + len(disease.get("unmatched_user_symptoms", []))
    sp_en = SPECIES_LABELS.get(species or "dog", {}).get("en", "patient").lower()
    return f"The {sp_en}'s symptom profile ({matched_count}/{total_symptoms}) shows strong alignment with {disease['name_en']}, with a similarity score of {int(disease['similarity_score'] * 100)}%."


# DISEASE_SUPPLEMENTS extracted to api/chat/supplements.py
from api.chat.supplements import (  # noqa: F401
    _DEFAULT_SUPPLEMENTS,
    DISEASE_SUPPLEMENTS,
    get_treatment_recommendations_for_disease,
)

_ORTHOPEDIC_ONLY_IDS = frozenset(
    {
        "patellar_luxation",
        "elbow_dysplasia",
        "hip_dysplasia",
        "cruciate_ligament_rupture",
        "osteoarthritis",
        "legg_calve_perthes",
        "osteosarcoma",
    }
)


def match_symptoms_to_diseases(
    symptom_ids: list,
    *,
    pain_score: int | None = None,
    lab_values: dict | None = None,
    breed: str | None = None,
) -> list:
    """
    Match extracted symptoms to diseases using advanced weighted scoring.

    Uses the same TF-IDF + clinical-specificity engine as the health checker
    for consistent, high-accuracy differential diagnosis.

    Returns disease matches sorted by composite score (descending).
    """
    if not symptom_ids:
        return []

    # Prevalence prior — same tier multipliers as the generic species chat path
    # (api/chat/disease_matcher). Chat inputs are typically 2-4 nonspecific
    # signs, where a small-symptom-list rare disease (e.g. familial
    # nephropathy) otherwise outranks diabetes/CKD on coverage alone.
    from api.chat.disease_matcher import _PREVALENCE_MULTIPLIER

    # Import scoring components from health_checker (single source of truth)
    from api.health_checker import (
        _PATHOGNOMONIC_CLUSTERS,
        _SYMPTOM_SPECIFICITY,
        _compute_symptom_weight,
    )

    symptom_set = set(symptom_ids)
    user_weights = {s: _compute_symptom_weight(s) for s in symptom_set}
    total_user_weight = sum(user_weights.values())
    matches = []

    for disease in DISEASES:
        disease_symptoms = set(disease["symptoms"])
        if not disease_symptoms:
            continue

        matched = symptom_set & disease_symptoms
        if not matched:
            continue

        # Weighted recall
        matched_weight = sum(user_weights.get(s, 1.0) for s in matched)
        weighted_recall = matched_weight / total_user_weight if total_user_weight > 0 else 0

        # Coverage
        disease_weights = {s: _compute_symptom_weight(s) for s in disease_symptoms}
        total_disease_weight = sum(disease_weights.values())
        covered_weight = sum(disease_weights.get(s, 1.0) for s in matched)
        coverage = covered_weight / total_disease_weight if total_disease_weight > 0 else 0

        # Harmonic mean base score
        if weighted_recall + coverage > 0:
            base_score = 2.0 * weighted_recall * coverage / (weighted_recall + coverage)
        else:
            base_score = 0.0

        # Specificity bonus
        specificity_bonus = 0.0
        for s in matched:
            spec = _SYMPTOM_SPECIFICITY.get(s, 1.0)
            if spec >= 2.0:
                specificity_bonus += 0.06
            elif spec >= 1.5:
                specificity_bonus += 0.03
        base_score = min(base_score + specificity_bonus, 1.0)

        # Pathognomonic cluster boost
        cluster_boost = 1.0
        for cluster_syms, cluster_did, boost in _PATHOGNOMONIC_CLUSTERS:
            if cluster_did == disease["id"] and cluster_syms <= symptom_set:
                cluster_boost = max(cluster_boost, boost)

        # Negative evidence penalty
        missing = disease_symptoms - symptom_set
        negative_penalty = 1.0
        if len(symptom_set) >= 3:
            for s in missing:
                spec = _SYMPTOM_SPECIFICITY.get(s, 1.0)
                if spec >= 2.5:
                    negative_penalty -= 0.06
                elif spec >= 2.0:
                    negative_penalty -= 0.03
            negative_penalty = max(negative_penalty, 0.5)
        # 運動失調（ふらつき）は神経学的徴候 — 純粋な整形外科疾患は失調を
        # 起こさない（固有位置感覚は正常: Olby 2010; Ettinger 8th ed）。
        # 失調の申告がある場合、整形外科単独の疾患は減点し脊髄・神経疾患を
        # 優先する（2026-10 第72弾）。
        if "ataxia" in symptom_set and disease["id"] in _ORTHOPEDIC_ONLY_IDS:
            negative_penalty *= 0.55

        prevalence_mult = _PREVALENCE_MULTIPLIER.get(disease.get("prevalence_tier", ""), 1.0)
        # Display score is capped at 1.0, but the SORT must use the uncapped
        # value — otherwise every disease whose boosted product exceeds 1.0
        # collapses into an insertion-order tie and a pathognomonic-cluster
        # boost can never lift its target above a very_common competitor
        # (same fix as disease_matcher's _rank_score, 2026-08).
        uncapped = base_score * cluster_boost * negative_penalty * prevalence_mult
        composite = min(uncapped, 1.0)

        # Logistic confidence calibration (same curve as health_checker)
        raw_logistic = 1.0 / (1.0 + math.exp(-6.0 * (composite - 0.4)))
        confidence = min(round(raw_logistic * 100, 1), 95.0)

        matches.append(
            {
                "disease_id": disease["id"],
                "name_ja": disease["name_ja"],
                "name_en": disease["name_en"],
                "severity": disease["severity"],
                "prevalence_tier": disease.get("prevalence_tier", ""),
                "similarity_score": round(composite, 3),
                "confidence_percent": confidence,
                "matched_symptoms": sorted(matched),
                "unmatched_user_symptoms": sorted(symptom_set - disease_symptoms),
                "additional_disease_symptoms": sorted(disease_symptoms - symptom_set),
                "missing_key_symptoms": sorted(s for s in missing if _SYMPTOM_SPECIFICITY.get(s, 1.0) >= 1.5),
                "description": disease.get("description", ""),
                "description_ja": disease.get("description_ja", ""),
                "description_en": disease.get("description_en", ""),
                "recommended_tests": disease.get("recommended_tests", []),
                "scoring_detail": {
                    "weighted_recall": round(weighted_recall, 3),
                    "coverage": round(coverage, 3),
                    "cluster_boost": cluster_boost,
                    "negative_penalty": round(negative_penalty, 3),
                    "prevalence_mult": prevalence_mult,
                },
                "_rank_score": uncapped,
            }
        )

    matches.sort(key=lambda m: m["_rank_score"], reverse=True)
    for m in matches:
        m.pop("_rank_score", None)
    return matches


# =============================================================================
# FOLLOW-UP QUESTION BUILDER
# =============================================================================


def _extract_mentioned_drugs(disease: dict, species: str) -> list:
    """Extract drugs mentioned in treatment text with species-specific dosage."""
    treatment_text = ((disease.get("treatment_ja") or "") + " " + (disease.get("treatment") or "")).lower()
    if not treatment_text.strip():
        return []
    try:
        from api.drug_dictionary import DRUGS as _ALL_DRUGS
    except Exception:
        return []
    matched = []
    for dr in _ALL_DRUGS:
        dr_name = dr.get("name", "")
        dr_name_ja = dr.get("name_ja", "")
        if not ((dr_name and dr_name.lower() in treatment_text) or (dr_name_ja and dr_name_ja in treatment_text)):
            continue
        entry = {
            "id": dr.get("id", ""),
            "name": dr_name,
            "name_ja": dr_name_ja,
            "category": dr.get("category", ""),
        }
        si = (dr.get("species_info") or {}).get(species)
        if si:
            entry["dosage"] = si.get("dosage", "")
            entry["dosage_ja"] = si.get("dosage_ja", "")
            entry["safe"] = si.get("safe", True)
            entry["notes"] = si.get("notes", "")
            entry["notes_ja"] = si.get("notes_ja", "")
        matched.append(entry)
        if len(matched) >= 10:
            break
    return matched


def _build_follow_up_questions(
    onset: str | None,
    age: float | None,
    symptoms: list,
    disease_candidates: list | None = None,
    species: str = "dog",
) -> list[dict]:
    """Build context-aware follow-up questions for interactive consultation.

    Generates targeted symptom questions based on top disease candidates
    to progressively narrow differential diagnosis — mimicking a vet exam.
    """
    questions: list[dict] = []

    # Phase 1: If no symptoms yet, ask what's wrong
    if not symptoms:
        questions.append(
            {
                "question_ja": "どのような症状がありますか？",
                "question_en": "What symptoms are you seeing?",
                "type": "symptoms",
                "options": [],
            }
        )
        return questions

    # Phase 2: Basic context (onset / age) — ask once
    if not onset:
        questions.append(
            {
                "question_ja": "症状はいつ頃から始まりましたか？",
                "question_en": "When did the symptoms start?",
                "type": "onset",
                "options": [
                    {"value": "acute", "label_ja": "突然（24時間以内）", "label_en": "Suddenly (within 24h)"},
                    {"value": "subacute", "label_ja": "数日前から", "label_en": "A few days ago"},
                    {"value": "chronic", "label_ja": "2週間以上前から", "label_en": "More than 2 weeks ago"},
                ],
            }
        )

    if age is None:
        questions.append(
            {
                "question_ja": "何歳ですか？（だいたいで構いません）",
                "question_en": "How old is the animal? (approximate is fine)",
                "type": "age",
                "options": [
                    {"value": 0.5, "label_ja": "1歳未満", "label_en": "Under 1 year"},
                    {"value": 3.0, "label_ja": "1〜5歳", "label_en": "1–5 years"},
                    {"value": 8.0, "label_ja": "5歳以上", "label_en": "5+ years"},
                ],
            }
        )

    # Phase 3: Targeted symptom questions from disease candidates
    if disease_candidates and len(symptoms) >= 1:
        symptom_set = set(symptoms)
        # Collect key missing symptoms from top candidates for differentiation
        seen_symptoms: set[str] = set()
        sp_names: dict = {}
        if species == "horse":
            sp_names = _horse_symptom_name_map()
        elif bool(get_species_data(species)):
            sp_names = get_species_data(species).get("symptom_names", {})

        for candidate in disease_candidates[:5]:
            missing = candidate.get("missing_key_symptoms") or candidate.get("additional_disease_symptoms", [])
            for sid in missing[:3]:
                if sid in symptom_set or sid in seen_symptoms:
                    continue
                if len(questions) >= 5:
                    break
                seen_symptoms.add(sid)
                name_ja, name_en = _localize_symptom_id(sid, sp_names)
                questions.append(
                    {
                        "question_ja": f"{name_ja}はありますか？",
                        "question_en": f"Is there {name_en.lower()}?",
                        "type": "symptom_check",
                        "symptom_id": sid,
                        "options": [
                            {"value": f"+{sid}", "label_ja": f"はい — {name_ja}", "label_en": f"Yes — {name_en}"},
                            {"value": f"-{sid}", "label_ja": "いいえ", "label_en": "No"},
                        ],
                    }
                )
            if len(questions) >= 5:
                break

    return questions


_HORSE_NAME_MAP_CACHE: dict[str, dict[str, str]] | None = None


def _horse_symptom_name_map() -> dict[str, dict[str, str]]:
    """Return {finding_key: {"ja": ja_name, "en": en_name}} from equine HEALTH_CHECK_ITEMS."""
    global _HORSE_NAME_MAP_CACHE
    if _HORSE_NAME_MAP_CACHE is not None:
        return _HORSE_NAME_MAP_CACHE
    out: dict[str, dict[str, str]] = {}
    try:
        for _cat, items in _get_equine_health_check_items().items():
            for entry in items:
                if len(entry) >= 3:
                    sid, ja, en = entry[0], entry[1], entry[2]
                    out[sid] = {"ja": ja, "en": en}
    except (AttributeError, TypeError, ValueError) as exc:
        logger.warning("Could not build horse symptom name map: %s", exc)
    _HORSE_NAME_MAP_CACHE = out
    return out


def _localize_symptom_id(sid: str, sp_names: dict) -> tuple[str, str]:
    """Resolve a symptom ID to (name_ja, name_en) for user-facing labels.

    Tries direct lookup, then follows cross-species ID synonyms, then the
    global symptom catalog, and finally humanizes the snake_case ID. Ensures
    raw IDs like "loss_of_appetite" never leak into the UI.
    """
    # 1. Direct hit in species symptom_names
    entry = sp_names.get(sid)
    if entry:
        ja = entry.get("ja") or ""
        en = entry.get("en") or ""
        if ja or en:
            return (ja or en, en or ja)

    # 2. Follow cross-species synonym mapping
    for alt in ID_SYNONYMS.get(sid, []):
        entry = sp_names.get(alt)
        if entry:
            ja = entry.get("ja") or ""
            en = entry.get("en") or ""
            if ja or en:
                return (ja or en, en or ja)

    # 3. Try the global symptom catalog (dog-centric SYMPTOMS list)
    g = _SYMPTOMS_BY_ID.get(sid) or {}
    ja = g.get("name_ja") or ""
    en = g.get("name_en") or ""
    if ja or en:
        return (ja or en, en or ja)

    # 4. Humanize fallback: "dig_salivation" → "Dig salivation"
    humanized = sid.replace("_", " ").strip()
    humanized = humanized[:1].upper() + humanized[1:] if humanized else sid
    return (humanized, humanized)


def _species_guidance_line(species: str, symptom_count: int) -> str:
    """Build a species-specific guidance line for chat users."""
    labels = SPECIES_LABELS.get(species, {"ja": species, "en": species})
    if symptom_count == 0:
        return (
            f"{labels['ja']}の症状として認識できる情報が不足しています。"
            f"{labels['ja']}でよく使う症状名（例：食欲不振、呼吸困難、下痢）で再入力してください。"
        )
    return (
        f"{labels['ja']}として解析し、{symptom_count}件の症状から鑑別候補を抽出しました。"
        "動物種を切り替えると、候補疾患もその種のデータベースに切り替わります。"
    )


# =============================================================================
# API ENDPOINTS
# =============================================================================


@diagnostic_bp.route("/chat", methods=["POST"])
def diagnostic_chat():
    """
    Interactive symptom check chat endpoint (reference information only).

    Request JSON:
    {
        "message": "My dog has been coughing and sneezing",
        "breed_id": "122_labrador_retriever" (optional),
        "age_years": 3.5 (optional),
        "previous_symptoms": ["fever"] (optional)
    }

    Returns:
        - Extracted symptoms
        - Related disease reference information with similarity scores
        - Care guide information
        - Reference test information
        - Navigation suggestions
    """
    data = request.get_json(silent=True) or {}
    raw_message = data.get("message", "")
    if not isinstance(raw_message, str):
        return jsonify({"error": "Message must be a string"}), 400
    message = raw_message.strip()
    breed_id = data.get("breed_id")
    age_years = data.get("age_years")
    onset = data.get("onset")  # explicit onset from client
    previous_symptoms_raw = data.get("previous_symptoms", [])
    species = data.get("species", "dog")
    if not isinstance(species, str):
        species = "dog"
    pain_score = data.get("pain_score")  # int 1-10 (optional)
    lab_values = data.get("lab_values")  # dict (optional)
    breed = data.get("breed")  # str (optional)
    lang = data.get("lang", "")  # "ja" or "en" for regional prevalence
    if not isinstance(lang, str):
        lang = ""

    if not message:
        return jsonify({"error": "Message required"}), 400

    # Input validation
    if len(message) > 5000:
        return jsonify({"error": "Message too long (max 5000 chars)"}), 400

    # Infer species from the message text. Clinicians type the species inline
    # ("猫 多飲多尿 体重減少", "5yo dog PU/PD"), so an explicit mention in the
    # message takes precedence over the client default — otherwise a fresh
    # visitor's "猫 …" query would be silently analysed against the dog database.
    detected_species = detect_species_from_text(message)
    if detected_species and (detected_species == "horse" or bool(get_species_data(detected_species))):
        species = detected_species

    # Sanitise previous_symptoms: must be a list of short strings
    if not isinstance(previous_symptoms_raw, list):
        previous_symptoms_raw = []
    previous_symptoms = [str(s)[:200] for s in previous_symptoms_raw if isinstance(s, str) and s.strip()][:100]

    # Extract onset/age from message text if not explicitly provided
    detected_onset = extract_onset_from_text(message)
    effective_onset = onset or detected_onset
    detected_age = extract_age_from_text(message)
    effective_age = age_years if age_years is not None else detected_age

    # --- Species-aware symptom extraction and disease matching ---
    if species == "horse" and EQUINE_AVAILABLE:
        extracted = _extract_equine_symptoms(message)
        all_symptoms = list(set(extracted + previous_symptoms))
        disease_matches = _match_equine_symptoms_to_diseases(all_symptoms)
        symptom_details = [
            {
                "id": sid,
                "name_ja": next((s["name_ja"] for s in _build_equine_symptoms() if s["id"] == sid), sid),
                "name_en": next((s["name_en"] for s in _build_equine_symptoms() if s["id"] == sid), sid),
                "category": next((s["category"] for s in _build_equine_symptoms() if s["id"] == sid), ""),
            }
            for sid in all_symptoms
        ]
    elif species != "dog" and bool(get_species_data(species)):
        extracted = _extract_species_symptoms(message, species)
        all_symptoms = list(set(extracted + previous_symptoms))
        disease_matches = _match_species_symptoms_to_diseases(
            all_symptoms,
            species,
            pain_score=pain_score,
            lab_values=lab_values,
            breed=breed,
            lang=lang,
        )
        sp_names = get_species_data(species)["symptom_names"]

        def _sym_detail(sid: str) -> dict:
            entry = sp_names.get(sid) or {}
            ja = entry.get("ja") or _SYMPTOMS_BY_ID.get(sid, {}).get("name_ja", "")
            en = entry.get("en") or _SYMPTOMS_BY_ID.get(sid, {}).get("name_en", "")
            if not en:
                en = sid.replace("_", " ").strip().capitalize()
            if not ja:
                ja = en  # fall back to English rather than raw snake_case ID
            return {"id": sid, "name_ja": ja, "name_en": en, "category": ""}

        symptom_details = [_sym_detail(sid) for sid in all_symptoms]
    else:
        extracted = extract_symptoms_from_text(message)
        all_symptoms = list(set(extracted + previous_symptoms))
        disease_matches = match_symptoms_to_diseases(
            all_symptoms,
            pain_score=pain_score,
            lab_values=lab_values,
            breed=breed,
        )
        symptom_details = [
            {
                "id": sid,
                "name_ja": _SYMPTOMS_BY_ID.get(sid, {}).get("name_ja", ""),
                "name_en": _SYMPTOMS_BY_ID.get(sid, {}).get("name_en", ""),
                "category": _SYMPTOMS_BY_ID.get(sid, {}).get("category", ""),
            }
            for sid in all_symptoms
        ]

    # Enhance disease candidates with reasoning
    enhanced_candidates = []
    for disease in disease_matches[:10]:  # Top 10
        reasoning = {
            "why_this_condition_ja": generate_disease_reasoning_ja(disease, all_symptoms, species),
            "why_this_condition_en": generate_disease_reasoning_en(disease, all_symptoms, species),
            "confidence_factors": [
                {"factor": "symptom_match", "percentage": int(disease["similarity_score"] * 100), "weight": "High"},
                {"factor": "breed_predisposition", "percentage": 0, "weight": "Medium"},
                {"factor": "onset_match", "percentage": 0, "weight": "Medium", "onset_detected": effective_onset},
                {"factor": "age_relevance", "percentage": 0, "weight": "Medium", "age_detected": effective_age},
            ],
        }

        if species == "dog":
            treatments = get_treatment_recommendations_for_disease(disease["disease_id"], breed_id, age_years)
        else:
            treatments = {
                "supplements": [],
                "primary_care_plan_ja": "詳細な治療方針は臨床所見・検査結果と併せてご判断ください。",
                "recommended_tests": disease.get("recommended_tests", []),
            }

        # Extract mentioned drugs from treatment text
        mentioned_drugs = _extract_mentioned_drugs(disease, species)

        enhanced_candidates.append(
            {
                **disease,
                "reasoning": reasoning,
                "treatment_recommendations": treatments,
                "mentioned_drugs": mentioned_drugs,
                "confidence_level": f"{int(disease['similarity_score'] * 100)}%",
            }
        )

    # Build human-readable response text for frontend
    guidance_line = _species_guidance_line(species, len(all_symptoms))

    if enhanced_candidates:
        response_text = f"{guidance_line}\n\n症状から以下の疾患が考えられます：\n\n"
        for i, c in enumerate(enhanced_candidates[:5], 1):
            response_text += f"{i}. **{c['name_ja']}** ({c['name_en']}) — 一致度 {c['confidence_level']}\n"
            if c.get("description_ja") or c.get("description"):
                response_text += f"   {c.get('description_ja') or c.get('description', '')}\n"
        response_text += "\n※ こちらは鑑別の参考情報です。最終診断は臨床所見・検査結果と併せてご判断ください。"
    elif all_symptoms:
        response_text = (
            f"{guidance_line}\n"
            "症状を検出しましたが、該当する疾患が見つかりませんでした。"
            "もう少し詳しく症状を教えてください。"
        )
    else:
        response_text = (
            f"{guidance_line}\n"
            "症状を検出できませんでした。具体的な症状を入力してください。\n"
            "例: 「咳が出る」「跛行している」「元気がない」"
        )

    # Build response
    low_info_warning = None
    if len(all_symptoms) == 1:
        low_info_warning = "症状が1つのみのため、信頼度を制限しています。追加の症状を入力すると精度が向上します。"
    elif len(all_symptoms) == 2:
        low_info_warning = "症状が2つのため、信頼度に上限を設けています。さらに症状を追加すると精度が向上します。"
    response = {
        "response": response_text,
        "user_message": message,
        "species": species,
        "extracted_symptoms": extracted,
        "accumulated_symptoms": all_symptoms,
        "symptom_details": symptom_details,
        "disease_candidates": enhanced_candidates,
        "total_candidates": len(disease_matches),
        "species_guidance": guidance_line,
        "low_info_warning": low_info_warning,
        "breed_context": breed_id,
        "breed": breed,
        "pain_score": pain_score,
        "lab_values": lab_values,
        "age_context": effective_age,
        "onset_context": effective_onset,
        "onset_detected_from_text": detected_onset,
        "age_detected_from_text": detected_age,
        "follow_up_questions": _build_follow_up_questions(
            effective_onset,
            effective_age,
            all_symptoms,
            disease_candidates=enhanced_candidates,
            species=species,
        ),
        "recommendations": {
            "next_step": "Reference information to support clinical judgment (supervised by Kentaro Kamide, DVM / Minamisoma Animal Clinic). Integrate with clinical findings and diagnostic results for final diagnosis.",
            "next_step_ja": "こちらは臨床判断を補助する参考情報です（獣医師監修：上手 健太郎／南相馬アニマルクリニック）。最終診断は臨床所見・検査結果と併せてご判断ください。",
        },
    }

    # Phase 3: Vetlexicon-style structured clinical reasoning
    try:
        from api.clinical_reasoning import build_reasoning
        from api.clinical_reasoning import to_dict as reasoning_to_dict

        # Build a name map so JA/EN labels render correctly (id -> {ja, en})
        # Includes both input symptoms (from symptom_details) and any species-level
        # symptom names so missing/typical symptoms also translate.
        name_map: dict[str, dict[str, str]] = {}
        for s in symptom_details:
            sid = s.get("id")
            if sid:
                name_map[sid] = {
                    "ja": s.get("name_ja") or "",
                    "en": s.get("name_en") or "",
                }
        sp_data = get_species_data(species) if species else {}
        for sid, names in (sp_data.get("symptom_names") or {}).items():
            if sid not in name_map and isinstance(names, dict):
                name_map[sid] = {"ja": names.get("ja", ""), "en": names.get("en", "")}
        # Add the global dog/baseline symptom dictionary as a final fallback
        for sid, sym in _SYMPTOMS_BY_ID.items():
            if sid not in name_map:
                name_map[sid] = {
                    "ja": sym.get("name_ja", ""),
                    "en": sym.get("name_en", ""),
                }

        reasoning = build_reasoning(
            input_symptoms=all_symptoms,
            differentials=enhanced_candidates,
            species=species,
            lang=request.json.get("lang", "ja") if request.is_json else "ja",
            name_map=name_map,
        )
        response["clinical_reasoning"] = reasoning_to_dict(reasoning)
    except Exception:
        # Reasoning failure should not break the response
        pass

    return jsonify(response)


@diagnostic_bp.route("/symptom-suggestions", methods=["GET"])
def symptom_suggestions():
    """
    Return all available symptoms for autocomplete/UI display.

    Query params:
    - category: Filter by category (respiratory, digestive, etc.)
    - search: Filter by name (partial match)
    """
    category = request.args.get("category")
    search = request.args.get("search", "").lower()

    results = SYMPTOMS

    if category:
        results = [s for s in results if s["category"] == category]

    if search:
        results = [s for s in results if search in s["name_ja"].lower() or search in s["name_en"].lower()]

    return jsonify(
        {
            "total": len(results),
            "symptoms": [
                {
                    "id": s["id"],
                    "name_ja": s["name_ja"],
                    "name_en": s["name_en"],
                    "category": s["category"],
                }
                for s in results
            ],
        }
    )


@diagnostic_bp.route("/differential-analysis", methods=["POST"])
def differential_analysis():
    """
    Compare two diseases to show differential diagnosis reasoning.

    Request JSON:
    {
        "disease_id_1": "brachycephalic_airway_syndrome",
        "disease_id_2": "congestive_heart_failure",
        "symptoms": ["labored_breathing", "wheezing"],
        "breed_id": "122_labrador_retriever" (optional),
        "age_years": 3.5 (optional)
    }
    """
    data = request.get_json() or {}
    disease_id_1 = data.get("disease_id_1")
    disease_id_2 = data.get("disease_id_2")
    symptoms = data.get("symptoms", [])

    if not disease_id_1 or not disease_id_2:
        return jsonify({"error": "Both disease IDs required"}), 400

    disease_1 = _DISEASES_BY_ID.get(disease_id_1)
    disease_2 = _DISEASES_BY_ID.get(disease_id_2)

    if not disease_1 or not disease_2:
        return jsonify({"error": "One or both diseases not found"}), 404

    symptom_set = set(symptoms)
    symptoms_1 = set(disease_1.get("symptoms", []))
    symptoms_2 = set(disease_2.get("symptoms", []))

    comparison = {
        "disease_1": {
            "id": disease_1["id"],
            "name_ja": disease_1["name_ja"],
            "name_en": disease_1["name_en"],
            "severity": disease_1["severity"],
            "description": disease_1.get("description", ""),
            "description_ja": disease_1.get("description_ja", ""),
            "description_en": disease_1.get("description_en", ""),
        },
        "disease_2": {
            "id": disease_2["id"],
            "name_ja": disease_2["name_ja"],
            "name_en": disease_2["name_en"],
            "severity": disease_2["severity"],
            "description": disease_2.get("description", ""),
            "description_ja": disease_2.get("description_ja", ""),
            "description_en": disease_2.get("description_en", ""),
        },
        "symptom_analysis": {
            "shared_symptoms": list(symptoms_1 & symptoms_2),
            "unique_to_disease_1": list(symptoms_1 - symptoms_2),
            "unique_to_disease_2": list(symptoms_2 - symptoms_1),
            "user_symptom_overlap_1": len(symptom_set & symptoms_1),
            "user_symptom_overlap_2": len(symptom_set & symptoms_2),
        },
        "differential_reasoning_ja": f"{disease_1['name_ja']}と{disease_2['name_ja']}は類似した症状を呈することがありますが、固有の症状と検査結果により区別されます。",
        "differential_reasoning_en": f"Both {disease_1['name_en']} and {disease_2['name_en']} can present with similar symptoms, but differ in specific findings and test results.",
        "recommended_diagnostic_tests": list(
            set(disease_1.get("recommended_tests", []) + disease_2.get("recommended_tests", []))
        )[:5],
    }

    return jsonify(comparison)


@diagnostic_bp.route("/treatment-plan", methods=["POST"])
def get_treatment_plan():
    """
    Get care guide information for a suspected condition (reference only).

    Request JSON:
    {
        "disease_id": "brachycephalic_airway_syndrome",
        "breed_id": "122_labrador_retriever" (optional),
        "age_years": 3.5 (optional)
    }
    """
    data = request.get_json() or {}
    disease_id = data.get("disease_id")
    breed_id = data.get("breed_id")
    age_years = data.get("age_years")

    if not disease_id:
        return jsonify({"error": "Disease ID required"}), 400

    disease = _DISEASES_BY_ID.get(disease_id)

    if not disease:
        return jsonify({"error": "Disease not found"}), 404

    treatment_info = get_treatment_recommendations_for_disease(disease_id, breed_id, age_years)

    plan = {
        "disease_id": disease_id,
        "disease_name_ja": disease["name_ja"],
        "disease_name_en": disease["name_en"],
        "severity": disease["severity"],
        **treatment_info,
        "follow_up_visits": [
            {
                "visit_number": 1,
                "days_after_diagnosis": 14,
                "focus_areas_ja": ["呼吸状態評価", "投薬レビュー"],
                "focus_areas_en": ["Respiratory Assessment", "Medication Review"],
            },
            {
                "visit_number": 2,
                "days_after_diagnosis": 60,
                "focus_areas_ja": ["症状改善確認", "ケアプラン調整"],
                "focus_areas_en": ["Symptom Improvement Check", "Care Plan Adjustment"],
            },
        ],
    }

    return jsonify(plan)


@diagnostic_bp.route("/categories", methods=["GET"])
def get_categories():
    """
    Return all symptom categories for UI organization.
    """
    categories = {}
    for symptom in SYMPTOMS:
        cat = symptom["category"]
        if cat not in categories:
            categories[cat] = {"id": cat, "symptoms": []}
        categories[cat]["symptoms"].append(
            {
                "id": symptom["id"],
                "name_ja": symptom["name_ja"],
                "name_en": symptom["name_en"],
            }
        )

    return jsonify({"total_categories": len(categories), "categories": list(categories.values())})


@diagnostic_bp.route("/feedback", methods=["POST"])
def record_diagnostic_feedback():
    """
    Record user feedback on diagnostic accuracy (Phase 3).

    Captures whether the diagnostic result was helpful/accurate,
    automatically sending to learning_store for continuous improvement.

    Request JSON:
    {
        "session_id": "uuid-from-chat-session",
        "feedback": "good" | "bad" | "recalculate",
        "domain": "orthopedics" | "general" | etc,
        "ai_result": {...extraction metadata...},
        "correct_symptoms": [...actual symptoms...],
        "notes": "optional user notes"
    }

    Response:
    {
        "status": "recorded",
        "learning_signal_strength": 0.0-1.0,
        "accuracy_impact": 0.0-1.0,
        "ai_feedback": {...}
    }
    """
    try:
        data = request.get_json() or {}

        session_id = data.get("session_id", "").strip()
        feedback_type = data.get("feedback", "").strip()
        domain = data.get("domain", "general").strip()
        ai_result = data.get("ai_result", {})
        correct_symptoms = data.get("correct_symptoms", [])
        data.get("notes", "").strip()

        # Validate required fields
        if not session_id:
            return jsonify({"error": "session_id required"}), 400
        if feedback_type not in ("good", "bad", "recalculate"):
            return jsonify({"error": "feedback must be good, bad, or recalculate"}), 400

        # Phase 3: Record learning signal
        try:
            from api.ai.accuracy_tracker import AIAccuracyTracker
            from api.learning_insights import record_feedback as record_learning_feedback

            # Record to learning store
            response = record_learning_feedback()
            if isinstance(response, tuple):  # (data, status_code)
                response[0]
            else:
                pass

            # Get accuracy evaluation
            tracker = AIAccuracyTracker()
            accuracy_eval = tracker.evaluate_extraction(
                ai_result=ai_result or {},
                feedback_type=feedback_type,
                correct_symptoms=correct_symptoms,
                domain=domain,
            )

            logger.info(
                f"Diagnostic feedback recorded: "
                f"session={session_id}, feedback={feedback_type}, "
                f"accuracy={accuracy_eval.get('accuracy_score', 0):.2f}"
            )

            return jsonify(
                {
                    "status": "recorded",
                    "learning_signal_strength": min(1.0, accuracy_eval.get("accuracy_score", 0)),
                    "accuracy_impact": accuracy_eval.get("accuracy_score", 0),
                    "ai_feedback": {
                        "extraction_accuracy": accuracy_eval.get("accuracy_score", 0),
                        "confidence_calibration": "good"
                        if accuracy_eval.get("confidence_calibration", 0) > 0.7
                        else "needs_review",
                    },
                }
            ), 201

        except Exception as e:
            logger.warning("Failed to record learning feedback: %s", e)
            # Fallback: still record basic feedback
            return jsonify(
                {
                    "status": "recorded",
                    "learning_signal_strength": 0,
                    "note": "feedback recorded (learning unavailable)",
                }
            ), 201

    except Exception as e:
        logger.error("Error recording diagnostic feedback: %s", e)
        return jsonify({"error": "internal_error"}), 500


# =============================================================================
# API: Next Diagnostic Questions (Phase 3)
# =============================================================================


@diagnostic_bp.route("/next-questions", methods=["POST"])
def get_next_diagnostic_questions():
    """
    Generate next diagnostic questions based on current disease candidates.

    Request JSON:
    {
        "suspected_diseases": [...],  # Current suspected diseases
        "symptoms": [...],            # Current symptoms
        "question_limit": 3           # Max questions to return (optional)
    }

    Returns:
    {
        "next_questions": [...],
        "question_count": int,
        "current_candidates": int,
        "estimated_next_questions": int,
        "recommendation_ja": str,
        "recommendation_en": str
    }
    """
    from api.ai.diagnostic_questionnaire import build_next_question_response

    try:
        data = request.get_json() or {}
        suspected_diseases = data.get("suspected_diseases", [])
        symptoms = data.get("symptoms", [])
        question_limit = data.get("question_limit", 3)

        if not suspected_diseases:
            return jsonify({"error": "suspected_diseases list required"}), 400

        if question_limit > 5:
            question_limit = 5  # Limit to 5 max questions

        # Generate next questions
        response = build_next_question_response(
            suspected_diseases,
            symptoms,
            question_limit=question_limit,
        )

        return jsonify(response), 200

    except Exception as e:
        logger.error("Error generating next questions: %s", e, exc_info=True)
        return jsonify({"error": "failed_to_generate_questions"}), 500


# =============================================================================
# API: Multi-Disease Analysis (Phase 6)
# =============================================================================


@diagnostic_bp.route("/multi-disease/analyze", methods=["POST"])
def analyze_multidisease():
    """
    Analyze symptoms for multiple disease hypothesis scenarios.

    Orchestrates Phase 6 (Stages 3-5) multi-disease analysis:
    - Stage 3: Symptom ambiguity detection
    - Stage 4: Combined confidence scoring
    - Stage 5: Multi-disease question generation

    Request JSON:
    {
        "symptom_ids": [...],              # List of detected symptom IDs
        "symptoms_ja": "...",              # Japanese symptom description
        "symptoms_en": "...",              # English symptom description
        "suspected_diseases": [            # Current disease candidates
            {
                "name": "Disease A",
                "match_percent": 75,
                ...
            },
            ...
        ],
        "patient_context": {               # Optional patient info
            "age_years": 7,
            "species": "dog",
            "breed": "Labrador",
            "gender": "male"
        }
    }

    Returns:
    {
        "multidisease_mode_enabled": bool,
        "combinations_found": int,
        "combinations": [...],              # Top disease combinations
        "ambiguity_analysis": {...},
        "confidence_breakdown": {...},      # Bayesian breakdown
        "next_questions": [...],            # Recommended questions
        "explanation_en": str,
        "explanation_ja": str
    }
    """
    from api.ai.multidisease_api_handler import MultiDiseaseAnalyzer

    try:
        data = request.get_json() or {}

        # Validate request
        is_valid, error_msg = MultiDiseaseAnalyzer.validate_request(data)
        if not is_valid:
            return jsonify({"error": error_msg}), 400

        # Extract parameters
        symptom_ids = data.get("symptom_ids", [])
        detected_symptoms_ja = data.get("symptoms_ja")
        detected_symptoms_en = data.get("symptoms_en")
        suspected_diseases = data.get("suspected_diseases", [])
        patient_context = data.get("patient_context")

        # Get disease database (dog is default)
        disease_db = DISEASES if isinstance(DISEASES, list) else []

        # Perform analysis
        analysis_result = MultiDiseaseAnalyzer.analyze_for_multidisease(
            symptom_ids=symptom_ids,
            detected_symptoms_ja=detected_symptoms_ja,
            detected_symptoms_en=detected_symptoms_en,
            suspected_diseases=suspected_diseases,
            disease_database=disease_db,
            patient_context=patient_context,
        )

        return jsonify(analysis_result), 200

    except Exception as e:
        logger.error("Error in multi-disease analysis: %s", e, exc_info=True)
        return jsonify({"error": "multidisease_analysis_failed"}), 500


# =============================================================================
# GUIDED CONSULTATION (問診モード)
# =============================================================================

# Category labels for UI display
_CATEGORY_LABELS = {
    "respiratory": {"ja": "呼吸器系", "en": "Respiratory"},
    "digestive": {"ja": "消化器系", "en": "Digestive"},
    "skin": {"ja": "皮膚・被毛", "en": "Skin / Coat"},
    "dermatological": {"ja": "皮膚・被毛", "en": "Skin / Coat"},
    "neurological": {"ja": "神経系", "en": "Neurological"},
    "musculoskeletal": {"ja": "運動器", "en": "Musculoskeletal"},
    "urinary": {"ja": "泌尿器系", "en": "Urinary"},
    "ophthalmological": {"ja": "眼科", "en": "Ophthalmological"},
    "eyes": {"ja": "眼科", "en": "Eyes"},
    "cardiovascular": {"ja": "循環器系", "en": "Cardiovascular"},
    "behavioral": {"ja": "行動・元気", "en": "Behavioral"},
    "general": {"ja": "全身症状", "en": "General"},
    "reproductive": {"ja": "生殖器系", "en": "Reproductive"},
    "emergency": {"ja": "緊急症状", "en": "Emergency"},
    "parasites": {"ja": "寄生虫", "en": "Parasites"},
    "fins": {"ja": "鰭", "en": "Fins"},
    "gills": {"ja": "鰓", "en": "Gills"},
    "behavior": {"ja": "行動", "en": "Behavior"},
    "other": {"ja": "その他", "en": "Other"},
    # --- 2026-03 追加 ---
    "endocrine": {"ja": "内分泌", "en": "Endocrine"},
    "hematological": {"ja": "血液", "en": "Hematological"},
    "hepatic": {"ja": "肝臓", "en": "Hepatic"},
    "immune": {"ja": "免疫", "en": "Immune"},
    "infectious": {"ja": "感染症", "en": "Infectious"},
    "metabolic": {"ja": "代謝", "en": "Metabolic"},
    "neoplastic": {"ja": "腫瘍", "en": "Neoplastic"},
    "nutritional": {"ja": "栄養", "en": "Nutritional"},
    "parasitic": {"ja": "寄生虫", "en": "Parasitic"},
    "renal": {"ja": "腎臓", "en": "Renal"},
    "toxicological": {"ja": "中毒", "en": "Toxicological"},
    "traumatic": {"ja": "外傷", "en": "Traumatic"},
    # --- 犬・馬・エキゾチック種追加カテゴリ ---
    "eyes_ears": {"ja": "眼・耳", "en": "Eyes / Ears"},
    "eye": {"ja": "眼科", "en": "Eye"},
    "ears": {"ja": "耳", "en": "Ears"},
    "ocular": {"ja": "眼科", "en": "Ocular"},
    "oral": {"ja": "口腔", "en": "Oral"},
    "dental": {"ja": "歯科", "en": "Dental"},
    "hoof": {"ja": "蹄", "en": "Hoof"},
    "foal": {"ja": "子馬", "en": "Foal"},
    "toxic": {"ja": "中毒", "en": "Toxic"},
    "body": {"ja": "体幹", "en": "Body"},
    "limb": {"ja": "四肢", "en": "Limbs"},
    "repository_exam": {"ja": "検査所見", "en": "Exam Findings"},
    "misc": {"ja": "その他", "en": "Miscellaneous"},
    "developmental": {"ja": "発育", "en": "Developmental"},
    "internal": {"ja": "内臓", "en": "Internal"},
    "cardiac": {"ja": "心臓", "en": "Cardiac"},
}


def _get_species_symptoms_with_categories(species: str) -> list[dict]:
    """Get all symptoms for a species with category info."""
    # Horse uses HEALTH_CHECK_ITEMS from equine_diseases (finding keys)
    if species == "horse" and EQUINE_AVAILABLE:
        try:
            from api.species.equine_diseases import HEALTH_CHECK_ITEMS

            result = []
            for cat, items in HEALTH_CHECK_ITEMS.items():
                for finding_key, name_ja, name_en in items:
                    result.append(
                        {
                            "id": finding_key,
                            "name_ja": name_ja,
                            "name_en": name_en,
                            "category": cat,
                        }
                    )
            if result:
                return result
        except (ImportError, Exception):
            pass

    from api.disease_store import get_symptoms_for_species

    symptoms = get_symptoms_for_species(species)
    if symptoms:
        return symptoms

    # Fallback: build from _SPECIES_DATA
    sp_data = get_species_data(species)
    if not sp_data:
        # Dog fallback
        return [
            {"id": s["id"], "name_ja": s["name_ja"], "name_en": s["name_en"], "category": s.get("category", "other")}
            for s in SYMPTOMS
        ]
    sym_names = sp_data["symptom_names"]
    sym_cats = sp_data.get("symptom_categories", {})
    return [
        {"id": sid, "name_ja": v.get("ja", sid), "name_en": v.get("en", sid), "category": sym_cats.get(sid, "other")}
        for sid, v in sym_names.items()
    ]


def _group_symptoms_by_category(symptoms: list[dict]) -> dict[str, list[dict]]:
    """Group symptoms by category, returning {category: [symptom, ...]}."""
    groups: dict[str, list[dict]] = {}
    for s in symptoms:
        cat = s.get("category", "other")
        groups.setdefault(cat, []).append(s)
    return groups


def _suggest_next_categories(
    species: str,
    selected_symptoms: list[str],
    answered_categories: list[str],
    disease_matches: list[dict],
    all_symptoms: list[dict],
) -> list[dict]:
    """Suggest the most informative symptom categories to ask about next.

    Uses differential information scoring: symptoms that best partition the
    candidate disease set are weighted highest (presence in ~50% of candidates
    = maximum discriminating power).
    """
    selected_set = set(selected_symptoms)
    answered_set = set(answered_categories)

    n_candidates = min(len(disease_matches), 10)
    if n_candidates == 0:
        return []

    # Count how many of the top candidates contain each additional symptom
    diff_symptoms: dict[str, int] = {}  # symptom_id -> count of diseases containing it
    for dm in disease_matches[:n_candidates]:
        for s in dm.get("additional_disease_symptoms", []):
            if s not in selected_set:
                diff_symptoms[s] = diff_symptoms.get(s, 0) + 1

    # Map symptom IDs to categories
    sym_cat_map = {s["id"]: s.get("category", "other") for s in all_symptoms}

    # Score each symptom by how well it partitions the candidate set.
    # A symptom present in k out of n candidates has discriminating power:
    #   score = 4 * p * (1 - p)   where p = k / n
    # This peaks at 1.0 when p=0.5 (best partition), and is 0 at p=0 or p=1.
    cat_scores: dict[str, float] = {}
    cat_symptom_counts: dict[str, int] = {}
    for sid, count in diff_symptoms.items():
        cat = sym_cat_map.get(sid, "other")
        if cat not in answered_set:
            p = count / n_candidates
            info_score = 4.0 * p * (1.0 - p)
            cat_scores[cat] = cat_scores.get(cat, 0.0) + info_score
            cat_symptom_counts[cat] = cat_symptom_counts.get(cat, 0) + 1

    # Sort by score descending, return top 3
    sorted_cats = sorted(cat_scores.items(), key=lambda x: x[1], reverse=True)
    result = []
    for cat, _score in sorted_cats[:3]:
        labels = _CATEGORY_LABELS.get(cat, {"ja": cat, "en": cat})
        result.append(
            {
                "id": cat,
                "name_ja": labels["ja"],
                "name_en": labels["en"],
                "differentiating_count": cat_symptom_counts.get(cat, 0),
            }
        )
    return result


@diagnostic_bp.route("/consultation", methods=["POST"])
def consultation():
    """Guided consultation endpoint (問診モード).

    Manages an interactive interview flow where the system asks symptom
    questions step by step, similar to a veterinary examination.

    Request JSON:
    {
        "species": "cat",
        "phase": "start" | "select_symptoms" | "next_category" | "ask_context" | "finalize",
        "selected_symptoms": ["fever", "coughing"],
        "selected_category": "respiratory",
        "answered_categories": ["respiratory"],
        "onset": null,
        "age_years": null
    }
    """
    data = request.get_json(silent=True) or {}
    species = data.get("species", "dog")
    phase = data.get("phase", "start")
    selected_symptoms = data.get("selected_symptoms", [])
    selected_category = data.get("selected_category")
    answered_categories = data.get("answered_categories", [])
    onset = data.get("onset")
    age_years = data.get("age_years")
    age_category_client = data.get("age_category")  # explicit category from UI (preferred)
    pain_score = data.get("pain_score")
    lab_values = data.get("lab_values")
    breed = data.get("breed")
    lang = data.get("lang", "")  # "ja" or "en" for regional prevalence

    sp_label = SPECIES_LABELS.get(species, {"ja": species, "en": species})
    all_symptoms = _get_species_symptoms_with_categories(species)
    grouped = _group_symptoms_by_category(all_symptoms)

    # ------------------------------------------------------------------
    # Phase: START — return available symptom categories
    # ------------------------------------------------------------------
    if phase == "start":
        categories = []
        for cat_id, syms in sorted(grouped.items(), key=lambda x: -len(x[1])):
            labels = _CATEGORY_LABELS.get(cat_id, {"ja": cat_id, "en": cat_id})
            categories.append(
                {
                    "id": cat_id,
                    "name_ja": labels["ja"],
                    "name_en": labels["en"],
                    "symptom_count": len(syms),
                }
            )
        return jsonify(
            {
                "phase": "select_category",
                "message_ja": f"{sp_label['ja']}の問診を始めます。一番気になる症状のカテゴリを選んでください。",
                "message_en": f"Starting consultation for {sp_label['en']}. Please select the symptom category that concerns you most.",
                "categories": categories,
                "species": species,
            }
        )

    # ------------------------------------------------------------------
    # Phase: SELECT_SYMPTOMS — return symptoms for a chosen category
    # ------------------------------------------------------------------
    if phase == "select_symptoms":
        if not selected_category:
            return jsonify({"error": "selected_category required"}), 400

        cat_symptoms = grouped.get(selected_category, [])
        labels = _CATEGORY_LABELS.get(selected_category, {"ja": selected_category, "en": selected_category})

        return jsonify(
            {
                "phase": "show_symptoms",
                "category": selected_category,
                "category_label_ja": labels["ja"],
                "category_label_en": labels["en"],
                "message_ja": f"{labels['ja']}の症状について教えてください。当てはまるものを全て選んでください。",
                "message_en": f"Tell us about {labels['en']} symptoms. Select all that apply.",
                "symptoms": [
                    {
                        "id": s["id"],
                        "name_ja": s["name_ja"],
                        "name_en": s["name_en"],
                        "selected": s["id"] in selected_symptoms,
                    }
                    for s in cat_symptoms
                ],
                "selected_symptoms": selected_symptoms,
                "species": species,
            }
        )

    # ------------------------------------------------------------------
    # Phase: NEXT_CATEGORY — run diagnosis + suggest next category
    # ------------------------------------------------------------------
    if phase == "next_category":
        if not selected_symptoms:
            return jsonify(
                {
                    "phase": "select_category",
                    "message_ja": "症状が選択されていません。カテゴリを選んでください。",
                    "message_en": "No symptoms selected. Please select a category.",
                    "categories": [
                        {
                            "id": cat_id,
                            "name_ja": _CATEGORY_LABELS.get(cat_id, {"ja": cat_id, "en": cat_id})["ja"],
                            "name_en": _CATEGORY_LABELS.get(cat_id, {"ja": cat_id, "en": cat_id})["en"],
                            "symptom_count": len(syms),
                        }
                        for cat_id, syms in sorted(grouped.items(), key=lambda x: -len(x[1]))
                    ],
                    "species": species,
                }
            ), 200

        # Determine age_category for interim matcher refinement.
        # Prefer explicit client-provided category; otherwise derive from age_years.
        _interim_age_category: str | None = None
        if isinstance(age_category_client, str) and age_category_client.strip():
            _interim_age_category = age_category_client.strip().lower()
        elif age_years is not None:
            try:
                _iay = float(age_years)
                if _iay < 1.0:
                    _interim_age_category = "young"
                elif _iay < 4.0:
                    _interim_age_category = "young_adult"
                elif _iay < 8.0:
                    _interim_age_category = "adult"
                else:
                    _interim_age_category = "senior"
            except (TypeError, ValueError):
                _interim_age_category = None
        # Run diagnosis with current symptoms
        if species == "horse" and EQUINE_AVAILABLE:
            disease_matches = _match_equine_symptoms_to_diseases(selected_symptoms)
        elif bool(get_species_data(species)):
            disease_matches = _match_species_symptoms_to_diseases(
                selected_symptoms,
                species,
                pain_score=pain_score,
                lab_values=lab_values,
                breed=breed,
                age_category=_interim_age_category,
                onset_pattern=onset,
                lang=lang,
            )
        else:
            disease_matches = match_symptoms_to_diseases(
                selected_symptoms,
                pain_score=pain_score,
                lab_values=lab_values,
                breed=breed,
            )

        # Build symptom details for display
        sym_name_map = {s["id"]: s for s in all_symptoms}
        symptom_details = [
            {
                "id": sid,
                "name_ja": sym_name_map.get(sid, {}).get("name_ja", sid),
                "name_en": sym_name_map.get(sid, {}).get("name_en", sid),
            }
            for sid in selected_symptoms
        ]

        # Suggest next categories
        next_cats = _suggest_next_categories(
            species,
            selected_symptoms,
            answered_categories,
            disease_matches,
            all_symptoms,
        )

        # Build top candidates
        top_candidates = []
        for d in disease_matches[:5]:
            top_candidates.append(
                {
                    "name_ja": d.get("name_ja", ""),
                    "name_en": d.get("name_en", d.get("disease_id", "")),
                    "similarity_score": d.get("similarity_score", 0),
                    "confidence_percent": d.get("confidence_percent", 0),
                    "severity": d.get("severity", "low"),
                    "matched_symptoms": d.get("matched_symptoms", []),
                    "description_ja": d.get("description_ja", ""),
                    "description_en": d.get("description", d.get("description_en", "")),
                    "additional_disease_symptoms": d.get("additional_disease_symptoms", []),
                }
            )

        has_more = len(next_cats) > 0
        return jsonify(
            {
                "phase": "interim_results",
                "message_ja": f"{len(selected_symptoms)}個の症状から{len(disease_matches)}件の候補が見つかりました。"
                + ("さらに絞り込むために、他のカテゴリの症状も確認しましょう。" if has_more else ""),
                "message_en": f"Found {len(disease_matches)} candidates from {len(selected_symptoms)} symptoms."
                + (" Let's check other categories to narrow down." if has_more else ""),
                "disease_candidates": top_candidates,
                "total_candidates": len(disease_matches),
                "selected_symptoms": selected_symptoms,
                "symptom_details": symptom_details,
                "next_categories": next_cats,
                "answered_categories": answered_categories,
                "species": species,
            }
        )

    # ------------------------------------------------------------------
    # Phase: ASK_CONTEXT — ask about onset and age
    # ------------------------------------------------------------------
    if phase == "ask_context":
        # Species where CSU pain scale is not applicable
        _NO_PAIN_SPECIES = {
            "fish",
            "reptile",
            "tortoise",
            "snake",
            "lizard",
            "amphibian",
        }
        questions = []
        if not onset:
            questions.append(
                {
                    "type": "onset",
                    "question_ja": "症状はいつ頃から始まりましたか？",
                    "question_en": "When did the symptoms start?",
                    "options": [
                        {"value": "acute", "label_ja": "突然（24時間以内）", "label_en": "Suddenly (within 24h)"},
                        {"value": "subacute", "label_ja": "数日前から", "label_en": "A few days ago"},
                        {"value": "chronic", "label_ja": "2週間以上前から", "label_en": "More than 2 weeks ago"},
                    ],
                }
            )
        if age_years is None:
            questions.append(
                {
                    "type": "age",
                    "question_ja": "何歳ですか？（だいたいで構いません）",
                    "question_en": "How old is the animal? (approximate is fine)",
                    "options": [
                        {"value": 0.5, "label_ja": "1歳未満", "label_en": "Under 1 year"},
                        {"value": 2.0, "label_ja": "1〜3歳", "label_en": "1–3 years"},
                        {"value": 5.0, "label_ja": "3〜7歳", "label_en": "3–7 years"},
                        {"value": 10.0, "label_ja": "7歳以上", "label_en": "7+ years"},
                    ],
                }
            )
        if pain_score is None and species not in _NO_PAIN_SPECIES:
            questions.append(
                {
                    "type": "pain_score",
                    "question_ja": "痛みの程度はどのくらいですか？（CSU疼痛スケール 0-4）",
                    "question_en": "How severe is the pain? (CSU Pain Scale 0–4)",
                    "options": [
                        {"value": 0, "label_ja": "0: 痛みなし（快適）", "label_en": "0: No pain (comfortable)"},
                        {
                            "value": 1,
                            "label_ja": "1: 軽度（やや落ち着かない）",
                            "label_en": "1: Mild (slightly unsettled)",
                        },
                        {
                            "value": 2,
                            "label_ja": "2: 中等度（触診で反応）",
                            "label_en": "2: Moderate (reacts to palpation)",
                        },
                        {
                            "value": 3,
                            "label_ja": "3: 重度（持続的な不快感）",
                            "label_en": "3: Severe (persistent discomfort)",
                        },
                        {"value": 4, "label_ja": "4: 激痛（触れられない）", "label_en": "4: Extreme (untouchable)"},
                    ],
                }
            )
        # Breed prompt (text input) for species where breed influences diagnosis significantly
        _BREED_RELEVANT_SPECIES = {"dog", "cat", "horse", "rabbit"}
        if not breed and species in _BREED_RELEVANT_SPECIES:
            questions.append(
                {
                    "type": "breed",
                    "input_type": "text",
                    "question_ja": "品種が分かれば教えてください（任意）",
                    "question_en": "Breed if known (optional)",
                    "placeholder_ja": "例: ラブラドール、ペルシャ、サラブレッド",
                    "placeholder_en": "e.g. Labrador, Persian, Thoroughbred",
                }
            )
        return jsonify(
            {
                "phase": "context_questions",
                "message_ja": "あと少しだけ教えてください。",
                "message_en": "Just a few more details.",
                "questions": questions,
                "selected_symptoms": selected_symptoms,
                "species": species,
            }
        )

    # ------------------------------------------------------------------
    # Phase: FINALIZE — run final diagnosis with full context
    # ------------------------------------------------------------------
    if phase == "finalize":
        # Use the same diagnosis engine as the checkbox system for accuracy parity
        try:
            from api.species_analyzer import analyze_species_symptoms

            result = analyze_species_symptoms(
                species=species,
                symptoms=selected_symptoms,
                onset=onset,
                age_years=age_years,
                lab_values=lab_values,
                breed=breed,
                pain_score=pain_score,
            )
        except (ImportError, Exception) as exc:
            # Fallback to chat engine
            logger.warning(
                "Finalize: analyze_species_symptoms failed for %s, falling back to chat engine: %s", species, exc
            )
            # Determine age_category for matcher refinement.
            # Prefer explicit client-provided category; otherwise derive from age_years.
            _age_category: str | None = None
            if isinstance(age_category_client, str) and age_category_client.strip():
                _age_category = age_category_client.strip().lower()
            elif age_years is not None:
                try:
                    _ay = float(age_years)
                    if _ay < 1.0:
                        _age_category = "young"
                    elif _ay < 4.0:
                        _age_category = "young_adult"
                    elif _ay < 8.0:
                        _age_category = "adult"
                    else:
                        _age_category = "senior"
                except (TypeError, ValueError):
                    _age_category = None
            if species == "horse" and EQUINE_AVAILABLE:
                disease_matches = _match_equine_symptoms_to_diseases(selected_symptoms)
            elif bool(get_species_data(species)):
                disease_matches = _match_species_symptoms_to_diseases(
                    selected_symptoms,
                    species,
                    pain_score=pain_score,
                    lab_values=lab_values,
                    breed=breed,
                    age_category=_age_category,
                    onset_pattern=onset,
                    lang=lang,
                )
            else:
                disease_matches = match_symptoms_to_diseases(
                    selected_symptoms,
                    pain_score=pain_score,
                    lab_values=lab_values,
                    breed=breed,
                )
            result = {
                "suspected_diseases": [
                    {
                        "name": d.get("name_en", d.get("disease_id", "")),
                        "name_ja": d.get("name_ja", ""),
                        "match_percent": round(d.get("similarity_score", 0) * 100),
                        "matching_symptoms": d.get("matched_symptoms", []),
                        "total_symptoms": len(d.get("matched_symptoms", []))
                        + len(d.get("additional_disease_symptoms", [])),
                        "severity": d.get("severity", "low"),
                        "description_ja": d.get("description_ja", ""),
                        "description": d.get("description", d.get("description_en", "")),
                        "recommended_tests": d.get("recommended_tests", []),
                    }
                    for d in disease_matches[:10]
                ],
            }

        # Build symptom details
        sym_name_map = {s["id"]: s for s in all_symptoms}
        symptom_details = [
            {
                "id": sid,
                "name_ja": sym_name_map.get(sid, {}).get("name_ja", sid),
                "name_en": sym_name_map.get(sid, {}).get("name_en", sid),
            }
            for sid in selected_symptoms
        ]

        return jsonify(
            {
                "phase": "final_results",
                "message_ja": f"問診結果です。{len(selected_symptoms)}個の症状をもとに診断候補を算出しました。",
                "message_en": f"Consultation results. Calculated candidates based on {len(selected_symptoms)} symptoms.",
                "result": result,
                "selected_symptoms": selected_symptoms,
                "symptom_details": symptom_details,
                "onset": onset,
                "age_years": age_years,
                "pain_score": pain_score,
                "species": species,
                "recommendations": {
                    "next_step_ja": "こちらは臨床判断を補助する参考情報です（獣医師監修：上手 健太郎／南相馬アニマルクリニック）。最終診断は臨床所見・検査結果と併せてご判断ください。",
                    "next_step_en": "Reference information to support clinical judgment (supervised by Kentaro Kamide, DVM / Minamisoma Animal Clinic). Integrate with clinical findings and diagnostic results for final diagnosis.",
                },
            }
        )

    return jsonify({"error": f"Unknown phase: {phase}"}), 400
