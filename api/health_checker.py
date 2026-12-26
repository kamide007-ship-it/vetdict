"""
Comprehensive Health Symptom Checker for Dogs - Flask Blueprint

Provides veterinary health analysis with breed-specific risk assessment,
symptom-to-disease matching using Jaccard similarity, and diagnostic
test recommendations based on real veterinary medical knowledge.
"""

import importlib
import json
import logging
import os
import re
from functools import lru_cache

from flask import Blueprint, jsonify, request

from api.content_quality import enrich_disease_content
from api.test_labels import TEST_LABELS_JA

logger = logging.getLogger(__name__)

# Regex to detect CJK characters (Japanese, Chinese, Korean) in IDs.
_CJK_PATTERN = re.compile(r"[\u3000-\u9fff]")

# Medical abbreviations that should remain uppercase when humanizing snake_case IDs.
_KEEP_UPPER_ABBREVIATIONS = frozenset(
    {
        "cbc",
        "pcr",
        "mri",
        "ct",
        "ecg",
        "ekg",
        "hiv",
        "fiv",
        "felv",
        "fip",
        "igg",
        "igm",
        "ige",
        "aids",
        "hplc",
        "usg",
        "pbfd",
        "bmbv",
        "bsa",
        "acth",
        "ast",
        "alt",
        "alp",
        "crp",
        "ldh",
        "cpk",
        "tsh",
        "t3",
        "t4",
        "lh",
        "fsh",
        "adh",
    }
)

# ---------------------------------------------------------------------------
# Japanese translations for common diagnostic test IDs
# Used to provide proper JA labels when species disease modules emit
# snake_case test identifiers (e.g. "complete_blood_count" → "血液一般検査").
# ---------------------------------------------------------------------------
_TEST_ID_JA: dict[str, str] = {
    # Hematology / chemistry
    "cbc": "血液一般検査 (CBC)",
    "complete_blood_count": "血液一般検査 (CBC)",
    "blood_work": "血液検査",
    "blood_panel": "血液検査",
    "blood_chemistry": "血液生化学検査",
    "biochemistry_panel": "血液生化学検査",
    "chemistry_panel": "血液生化学検査",
    "serum_chemistry": "血清生化学検査",
    "blood_smear": "血液塗抹検査",
    "buffy_coat_smear": "バフィーコート塗抹",
    "blood_glucose": "血糖測定",
    "blood_gas": "血液ガス分析",
    "blood_gas_analysis": "血液ガス分析",
    "arterial_blood_gas": "動脈血液ガス分析",
    "blood_culture": "血液培養",
    "blood_typing": "血液型判定",
    "blood_pressure": "血圧測定",
    "blood_pressure_measurement": "血圧測定",
    "coagulation_panel": "凝固機能検査",
    "coagulation_profile": "凝固機能検査",
    "pt_aptt": "PT/APTT",
    "ammonia_level": "アンモニア測定",
    "bile_acids": "胆汁酸検査",
    "bile_acids_test": "胆汁酸検査",
    "bile_acid_stimulation": "胆汁酸刺激試験",
    "lactate": "乳酸測定",
    "crp": "CRP測定",
    "spec_cpl": "膵特異的リパーゼ (Spec cPL)",
    "spec_fpl": "膵特異的リパーゼ (Spec fPL)",
    # Urinalysis
    "urinalysis": "尿検査",
    "urine_culture": "尿培養",
    "urine_protein_creatinine_ratio": "尿蛋白/クレアチニン比 (UPC)",
    "upc_ratio": "尿蛋白/クレアチニン比 (UPC)",
    "urine_specific_gravity": "尿比重測定",
    # Fecal
    "fecal_exam": "糞便検査",
    "fecal_examination": "糞便検査",
    "fecal_float": "糞便浮遊法",
    "fecal_flotation": "糞便浮遊法",
    "fecal_smear": "糞便塗抹",
    "fecal_culture": "糞便培養",
    "fecal_pcr": "糞便PCR",
    "fecal_giardia_antigen": "ジアルジア抗原検査",
    "baermann_technique": "ベルマン法",
    # Imaging
    "radiography": "レントゲン検査",
    "radiographs": "レントゲン検査",
    "xray": "レントゲン検査",
    "x_ray": "レントゲン検査",
    "chest_xray": "胸部レントゲン",
    "chest_radiograph": "胸部レントゲン",
    "thoracic_radiographs": "胸部レントゲン",
    "abdominal_xray": "腹部レントゲン",
    "abdominal_radiograph": "腹部レントゲン",
    "abdominal_radiographs": "腹部レントゲン",
    "skull_radiographs": "頭部レントゲン",
    "spinal_radiographs": "脊椎レントゲン",
    "dental_radiographs": "歯科レントゲン",
    "ultrasound": "超音波検査",
    "abdominal_ultrasound": "腹部超音波検査",
    "thoracic_ultrasound": "胸部超音波検査",
    "echocardiography": "心エコー検査",
    "echocardiogram": "心エコー検査",
    "ct_scan": "CT検査",
    "ct": "CT検査",
    "mri": "MRI検査",
    "fluoroscopy": "X線透視検査",
    "barium_study": "バリウム造影検査",
    "barium_swallow": "バリウム嚥下造影",
    "contrast_radiography": "造影レントゲン検査",
    # Cardiology / neurology / scopy
    "ecg": "心電図 (ECG)",
    "ekg": "心電図 (EKG)",
    "holter_monitor": "ホルター心電図",
    "eeg": "脳波検査 (EEG)",
    "endoscopy": "内視鏡検査",
    "gastroscopy": "胃内視鏡",
    "colonoscopy": "大腸内視鏡",
    "bronchoscopy": "気管支鏡",
    "rhinoscopy": "鼻鏡検査",
    "cystoscopy": "膀胱鏡",
    "laparoscopy": "腹腔鏡",
    "laparotomy": "開腹術 (試験開腹)",
    # Microbiology / culture
    "bacterial_culture": "細菌培養",
    "fungal_culture": "真菌培養",
    "culture": "培養検査",
    "culture_sensitivity": "培養・感受性試験",
    "sensitivity_testing": "感受性試験",
    "acid_fast_stain": "抗酸菌染色",
    "gram_stain": "グラム染色",
    # Cytology / pathology / biopsy
    "cytology": "細胞診",
    "fine_needle_aspirate": "細針吸引細胞診 (FNA)",
    "fna": "細針吸引細胞診 (FNA)",
    "biopsy": "生検",
    "skin_biopsy": "皮膚生検",
    "liver_biopsy": "肝生検",
    "kidney_biopsy": "腎生検",
    "bone_biopsy": "骨生検",
    "bone_marrow_aspirate": "骨髄穿刺",
    "bone_marrow_biopsy": "骨髄生検",
    "lymph_node_aspirate": "リンパ節穿刺",
    "histopathology": "病理組織検査",
    "necropsy": "剖検",
    # Skin / external
    "skin_scraping": "皮膚掻爬検査",
    "wood_lamp_examination": "ウッド灯検査",
    "trichogram": "毛検査 (Trichogram)",
    "tape_preparation": "テープ捺印標本",
    # Serology / molecular
    "serology": "血清抗体検査",
    "elisa": "ELISA法",
    "pcr": "PCR検査",
    "pcr_testing": "PCR検査",
    "rt_pcr": "RT-PCR検査",
    "snap_test": "SNAPテスト",
    "fiv_felv_test": "FIV/FeLV検査",
    # Endocrine
    "t4": "T4測定",
    "free_t4": "遊離T4 (Free T4)",
    "tsh": "TSH測定",
    "acth_stimulation_test": "ACTH刺激試験",
    "ldds": "低用量デキサメサゾン抑制試験 (LDDS)",
    "low_dose_dex_suppression": "低用量デキサメサゾン抑制試験 (LDDS)",
    "cortisol_level": "コルチゾール測定",
    "insulin_level": "インスリン測定",
    "fructosamine": "フルクトサミン",
    # Examination
    "physical_exam": "身体検査",
    "neurological_exam": "神経学的検査",
    "ophthalmic_exam": "眼科検査",
    "oral_exam": "口腔検査",
    "dental_exam": "歯科検査",
    "otoscopic_exam": "耳鏡検査",
    "clinical_examination": "臨床検査",
    "fundic_examination": "眼底検査",
    "schirmer_tear_test": "シルマー涙液試験",
    "fluorescein_stain": "フルオレセイン染色",
    "tonometry": "眼圧測定",
    # Other procedures
    "abdominocentesis": "腹腔穿刺",
    "thoracocentesis": "胸腔穿刺",
    "csf_analysis": "脳脊髄液検査",
    "csf_tap": "脳脊髄液採取",
    "tracheal_wash": "気管洗浄",
    "bronchoalveolar_lavage": "気管支肺胞洗浄 (BAL)",
    "joint_tap": "関節液採取",
    "arthrocentesis": "関節穿刺",
    "synovial_fluid_analysis": "関節液検査",
    "husbandry_review": "飼育環境評価",
    "dietary_review": "食事内容評価",
    "behavioral_assessment": "行動評価",
    "hormone_panel": "ホルモン検査",
    "allergy_testing": "アレルギー検査",
}

# Cache common humanized English labels too so we don't repeatedly call humanize().
_TEST_ID_EN: dict[str, str] = {
    "cbc": "CBC",
    "complete_blood_count": "Complete Blood Count (CBC)",
    "biochemistry_panel": "Biochemistry Panel",
    "blood_chemistry": "Blood Chemistry",
    "urinalysis": "Urinalysis",
    "fecal_exam": "Fecal Examination",
    "fecal_examination": "Fecal Examination",
    "abdominal_ultrasound": "Abdominal Ultrasound",
    "abdominal_xray": "Abdominal Radiograph",
    "chest_xray": "Thoracic Radiograph",
    "ecg": "ECG",
    "ekg": "EKG",
    "mri": "MRI",
    "ct_scan": "CT Scan",
    "fine_needle_aspirate": "Fine Needle Aspirate (FNA)",
    "fna": "Fine Needle Aspirate (FNA)",
    "spec_cpl": "Spec cPL",
    "spec_fpl": "Spec fPL",
    "upc_ratio": "Urine Protein/Creatinine Ratio",
}


def _translate_test_id_ja(tid: str) -> str:
    """Return a Japanese label for a test ID, falling back to humanized English."""
    if not tid or not isinstance(tid, str):
        return tid
    if _CJK_PATTERN.search(tid):
        return tid
    key = tid.lower()
    return _TEST_ID_JA.get(key) or TEST_LABELS_JA.get(key) or _humanize_test_id(tid)


def _translate_test_id_en(tid: str) -> str:
    """Return an English label for a test ID."""
    if not tid or not isinstance(tid, str):
        return tid
    if _CJK_PATTERN.search(tid):
        return tid
    return _TEST_ID_EN.get(tid.lower(), _humanize_test_id(tid))


# ---------------------------------------------------------------------------
# Japanese name reading lookup for あいうえお sorting
# ---------------------------------------------------------------------------
_NAME_JA_READINGS: dict[str, str] = {}
_readings_path = os.path.join(os.path.dirname(__file__), "name_ja_readings.json")
if os.path.exists(_readings_path):
    try:
        with open(_readings_path, encoding="utf-8") as _f:
            _NAME_JA_READINGS = json.load(_f)
    except (OSError, ValueError) as _e:  # noqa: BLE001
        # Reading lookup is optional — sorting will fall back to default ordering
        import logging as _logging

        _logging.getLogger(__name__).warning(
            "Failed to load name_ja_readings.json (%s); JA sort will use default order",
            _e,
        )

health_bp = Blueprint("health_bp", __name__, url_prefix="/api/health-check")

# ---------------------------------------------------------------------------
# SYMPTOMS DATABASE (52 symptoms across 10 categories)
# ---------------------------------------------------------------------------

SYMPTOMS = [
    # Respiratory (6)
    {
        "id": "coughing",
        "name_ja": "咳",
        "name_en": "Coughing",
        "category": "respiratory",
    },
    {
        "id": "sneezing",
        "name_ja": "くしゃみ",
        "name_en": "Sneezing",
        "category": "respiratory",
    },
    {
        "id": "nasal_discharge",
        "name_ja": "鼻水",
        "name_en": "Nasal Discharge",
        "category": "respiratory",
    },
    {
        "id": "labored_breathing",
        "name_ja": "呼吸困難",
        "name_en": "Labored Breathing",
        "category": "respiratory",
    },
    {
        "id": "reverse_sneezing",
        "name_ja": "逆くしゃみ",
        "name_en": "Reverse Sneezing",
        "category": "respiratory",
    },
    {
        "id": "wheezing",
        "name_ja": "喘鳴",
        "name_en": "Wheezing",
        "category": "respiratory",
    },
    {
        "id": "snoring",
        "name_ja": "いびき（睡眠時の呼吸音）",
        "name_en": "Snoring (Stertor)",
        "category": "respiratory",
    },
    {
        "id": "voice_change",
        "name_ja": "声の変化（かすれ声）",
        "name_en": "Voice Change (Hoarse Bark)",
        "category": "respiratory",
    },
    # Digestive (7)
    {
        "id": "vomiting",
        "name_ja": "嘔吐",
        "name_en": "Vomiting",
        "category": "digestive",
    },
    {
        # 吐出（受動的な未消化物の吐き戻し）は嘔吐と臨床的に別徴候 —
        # 巨大食道症の定義的サイン（Ettinger 8th ed）
        "id": "regurgitation",
        "name_ja": "吐出（未消化物の吐き戻し）",
        "name_en": "Regurgitation (Undigested Food)",
        "category": "digestive",
    },
    {
        "id": "diarrhea",
        "name_ja": "下痢",
        "name_en": "Diarrhea",
        "category": "digestive",
    },
    {
        "id": "loss_of_appetite",
        "name_ja": "食欲不振",
        "name_en": "Loss of Appetite",
        "category": "digestive",
    },
    {
        "id": "excessive_drooling",
        "name_ja": "過度のよだれ",
        "name_en": "Excessive Drooling",
        "category": "digestive",
    },
    {
        "id": "bloating",
        "name_ja": "腹部膨満",
        "name_en": "Bloating / Abdominal Distension",
        "category": "digestive",
    },
    {
        "id": "abdominal_pain",
        "name_ja": "腹痛・お腹を触ると痛がる",
        "name_en": "Abdominal Pain / Pain on Palpation",
        "category": "digestive",
    },
    {
        "id": "constipation",
        "name_ja": "便秘",
        "name_en": "Constipation",
        "category": "digestive",
    },
    {
        "id": "blood_in_stool",
        "name_ja": "血便",
        "name_en": "Blood in Stool",
        "category": "digestive",
    },
    # Neurological (6)
    {
        "id": "seizures",
        "name_ja": "痙攣",
        "name_en": "Seizures",
        "category": "neurological",
    },
    {
        "id": "disorientation",
        "name_ja": "方向感覚喪失",
        "name_en": "Disorientation",
        "category": "neurological",
    },
    {
        "id": "head_tilting",
        "name_ja": "首の傾き",
        "name_en": "Head Tilting",
        "category": "neurological",
    },
    {
        "id": "tremors",
        "name_ja": "震え",
        "name_en": "Tremors",
        "category": "neurological",
    },
    {
        "id": "paralysis",
        "name_ja": "麻痺",
        "name_en": "Paralysis / Paresis",
        "category": "neurological",
    },
    {
        "id": "circling",
        "name_ja": "旋回行動",
        "name_en": "Circling",
        "category": "neurological",
    },
    # Musculoskeletal (5)
    {
        "id": "limping",
        "name_ja": "跛行",
        "name_en": "Limping / Lameness",
        "category": "musculoskeletal",
    },
    {
        "id": "stiffness",
        "name_ja": "こわばり",
        "name_en": "Stiffness",
        "category": "musculoskeletal",
    },
    {
        "id": "neck_pain",
        "name_ja": "首の痛み・首を動かさない",
        "name_en": "Neck Pain / Cervical Guarding",
        "category": "musculoskeletal",
    },
    {
        "id": "back_pain",
        "name_ja": "背中の痛み・抱き上げると鳴く",
        "name_en": "Back Pain / Cries When Picked Up",
        "category": "musculoskeletal",
    },
    {
        "id": "pain",
        "name_ja": "痛がる（部位不特定）",
        "name_en": "Pain (Unlocalized)",
        "category": "general",
    },
    {
        "id": "joint_swelling",
        "name_ja": "関節の腫れ",
        "name_en": "Joint Swelling",
        "category": "musculoskeletal",
    },
    {
        "id": "reluctance_to_move",
        "name_ja": "動きたがらない",
        "name_en": "Reluctance to Move",
        "category": "musculoskeletal",
    },
    {
        "id": "muscle_wasting",
        "name_ja": "筋萎縮",
        "name_en": "Muscle Wasting / Atrophy",
        "category": "musculoskeletal",
    },
    # Dermatological (6)
    {
        "id": "itching",
        "name_ja": "かゆみ",
        "name_en": "Itching / Pruritus",
        "category": "dermatological",
    },
    {
        "id": "hair_loss",
        "name_ja": "脱毛",
        "name_en": "Hair Loss / Alopecia",
        "category": "dermatological",
    },
    {
        "id": "skin_rashes",
        "name_ja": "皮膚発疹",
        "name_en": "Skin Rashes / Lesions",
        "category": "dermatological",
    },
    {
        "id": "hot_spots",
        "name_ja": "ホットスポット",
        "name_en": "Hot Spots / Acute Moist Dermatitis",
        "category": "dermatological",
    },
    {
        "id": "dry_skin",
        "name_ja": "乾燥肌",
        "name_en": "Dry / Flaky Skin",
        "category": "dermatological",
    },
    {
        "id": "hives",
        "name_ja": "蕁麻疹（じんましん）",
        "name_en": "Hives / Urticaria",
        "category": "dermatological",
    },
    {
        "id": "facial_swelling",
        "name_ja": "顔面の腫れ（血管性浮腫）",
        "name_en": "Facial Swelling / Angioedema",
        "category": "dermatological",
    },
    {
        "id": "lumps_bumps",
        "name_ja": "しこり・腫瘤",
        "name_en": "Lumps and Bumps",
        "category": "dermatological",
    },
    # Urinary (5)
    {
        "id": "frequent_urination",
        "name_ja": "頻尿",
        "name_en": "Frequent Urination / Pollakiuria",
        "category": "urinary",
    },
    {
        "id": "blood_in_urine",
        "name_ja": "血尿",
        "name_en": "Blood in Urine / Hematuria",
        "category": "urinary",
    },
    {
        # 褐色尿（ヘモグロビン尿/ビリルビン尿）— 血管内溶血（IMHA・バベシア）の
        # hallmark で、血尿（膀胱由来）とは鑑別の方向が異なる
        "id": "dark_urine",
        "name_ja": "褐色尿（コーラ色の尿）",
        "name_en": "Dark / Cola-Colored Urine",
        "category": "urinary",
    },
    {
        # 混濁尿・尿臭の増強（膿尿/細菌尿の飼い主表現 — 2026-10 第67弾）
        "id": "cloudy_urine",
        "name_ja": "尿の濁り・強い尿臭",
        "name_en": "Cloudy / Malodorous Urine",
        "category": "urinary",
    },
    {
        "id": "straining_to_urinate",
        "name_ja": "排尿困難",
        "name_en": "Straining to Urinate / Stranguria",
        "category": "urinary",
    },
    {
        "id": "incontinence",
        "name_ja": "尿失禁",
        "name_en": "Urinary Incontinence",
        "category": "urinary",
    },
    {
        "id": "excessive_thirst",
        "name_ja": "多飲",
        "name_en": "Excessive Thirst / Polydipsia",
        "category": "urinary",
    },
    # Ocular (5)
    {
        "id": "eye_discharge",
        "name_ja": "目やに",
        "name_en": "Eye Discharge",
        "category": "ocular",
    },
    {
        "id": "redness_in_eyes",
        "name_ja": "目の充血",
        "name_en": "Redness in Eyes / Conjunctival Hyperemia",
        "category": "ocular",
    },
    {
        "id": "cloudiness_in_eyes",
        "name_ja": "目の白濁",
        "name_en": "Cloudiness in Eyes / Corneal Opacity",
        "category": "ocular",
    },
    {
        "id": "squinting",
        "name_ja": "目を細める",
        "name_en": "Squinting / Blepharospasm",
        "category": "ocular",
    },
    {
        "id": "eye_swelling",
        "name_ja": "目の腫れ",
        "name_en": "Eye Swelling / Periorbital Edema",
        "category": "ocular",
    },
    {
        "id": "dry_eye",
        "name_ja": "目が乾く・目やにがベタつく",
        "name_en": "Dry Eye / Tacky Mucoid Discharge",
        "category": "ocular",
    },
    # Cardiac (3)
    {
        "id": "exercise_intolerance",
        "name_ja": "運動不耐性",
        "name_en": "Exercise Intolerance",
        "category": "cardiac",
    },
    {
        "id": "fainting",
        "name_ja": "失神",
        "name_en": "Fainting / Syncope",
        "category": "cardiac",
    },
    {
        "id": "rapid_breathing",
        "name_ja": "頻呼吸",
        "name_en": "Rapid Breathing / Tachypnea",
        "category": "cardiac",
    },
    {
        "id": "cyanosis",
        "name_ja": "チアノーゼ（舌・歯茎が紫色）",
        "name_en": "Cyanosis (Purple Tongue/Gums)",
        "category": "cardiac",
    },
    # Behavioral (4)
    {
        "id": "lethargy",
        "name_ja": "無気力",
        "name_en": "Lethargy / Depression",
        "category": "behavioral",
    },
    {
        "id": "aggression",
        "name_ja": "攻撃性",
        "name_en": "Aggression / Irritability",
        "category": "behavioral",
    },
    {
        "id": "anxiety",
        "name_ja": "不安行動",
        "name_en": "Anxiety / Restlessness",
        "category": "behavioral",
    },
    {
        "id": "excessive_licking",
        "name_ja": "過度の舐め行動",
        "name_en": "Excessive Licking",
        "category": "behavioral",
    },
    # General (5)
    {
        "id": "fever",
        "name_ja": "発熱",
        "name_en": "Fever / Pyrexia",
        "category": "general",
    },
    {
        "id": "weight_loss",
        "name_ja": "体重減少",
        "name_en": "Weight Loss",
        "category": "general",
    },
    {
        "id": "swollen_lymph_nodes",
        "name_ja": "リンパ節腫脹",
        "name_en": "Swollen Lymph Nodes / Lymphadenopathy",
        "category": "general",
    },
    {
        "id": "pale_gums",
        "name_ja": "歯茎の蒼白",
        "name_en": "Pale Gums / Pallor",
        "category": "general",
    },
    {
        "id": "jaundice",
        "name_ja": "黄疸",
        "name_en": "Jaundice / Icterus",
        "category": "general",
    },
    # --- 2026-08 audit: ear complaints (the most common canine presentation
    # after skin) had NO vocabulary here, so otitis externa could not exist ---
    {
        "id": "ear_scratching",
        "name_ja": "耳を掻く",
        "name_en": "Ear Scratching",
        "category": "dermatological",
    },
    {
        "id": "head_shaking",
        "name_ja": "頭を振る",
        "name_en": "Head Shaking",
        "category": "dermatological",
    },
    {
        "id": "ear_discharge",
        "name_ja": "耳垢が多い・耳だれ",
        "name_en": "Ear Discharge / Excess Wax",
        "category": "dermatological",
    },
    {
        "id": "ear_odor",
        "name_ja": "耳が臭い",
        "name_en": "Ear Odor",
        "category": "dermatological",
    },
    {
        "id": "ear_swelling",
        "name_ja": "耳が腫れている（耳介の腫れ）",
        "name_en": "Ear (Pinna) Swelling",
        "category": "dermatological",
    },
    {
        "id": "unproductive_retching",
        "name_ja": "吐きたそうで吐けない（空嘔吐）",
        "name_en": "Unproductive Retching",
        "category": "digestive",
    },
    {
        "id": "bad_breath",
        "name_ja": "口臭",
        "name_en": "Bad Breath (Halitosis)",
        "category": "digestive",
    },
    {
        # 2026-09 第33弾: 口腔疼痛の観察可能な発現（片側咀嚼・食べこぼし・
        # 口を触られるのを嫌がる）。従来は種別語彙のみで legacy 犬パスでは
        # loss_of_appetite に落ち、歯科主訴が bare pain 経由で緑内障に誤誘導
        # されていた（AAHA Dental Care Guidelines 2019）
        "id": "difficulty_eating",
        "name_ja": "食べにくそう（片側で噛む・食べこぼす）",
        "name_en": "Difficulty Eating (Chewing on One Side / Dropping Food)",
        "category": "digestive",
    },
    {
        "id": "increased_appetite",
        "name_ja": "食欲増加（多食なのに痩せる等）",
        "name_en": "Increased Appetite (Polyphagia)",
        "category": "digestive",
    },
    {
        "id": "scooting",
        "name_ja": "おしりを地面にこすりつける（おしり歩き）",
        "name_en": "Scooting (Dragging Rear on Ground)",
        "category": "digestive",
    },
    {
        "id": "flea_signs",
        "name_ja": "ノミ・ノミの糞／しっぽの付け根の脱毛・かさぶた",
        "name_en": "Fleas / Flea Dirt / Tail-Base Alopecia & Crusts",
        "category": "dermatological",
    },
    {
        "id": "paw_redness",
        "name_ja": "肉球・指の間の発赤や腫れ",
        "name_en": "Interdigital/Paw Redness or Swelling",
        "category": "dermatological",
    },
    {
        "id": "malocclusion",
        "name_ja": "噛み合わせの異常（受け口・出っ歯）",
        "name_en": "Malocclusion (Underbite/Overbite)",
        "category": "general",
    },
    {
        "id": "missing_teeth",
        "name_ja": "歯が足りない・生えてこない",
        "name_en": "Missing Teeth / Tooth Not Erupting",
        "category": "general",
    },
    # 2026-10 第69弾: 運動失調（ふらつき）に legacy ID が無く ataxia→tremors
    # フォールバックでてんかん/低Ca血症へ誤誘導されていた（老犬の後肢ふらつき）。
    {
        "id": "ataxia",
        "name_ja": "運動失調・ふらつき",
        "name_en": "Ataxia / Wobbly Gait",
        "category": "neurological",
    },
    # 2026-10 第69弾: 点状出血・紫斑（「お腹に赤い点々」）に legacy ID が無く、
    # 犬の代表的な出血救急である免疫介在性血小板減少症に着地しなかった。
    {
        "id": "petechiae",
        "name_ja": "点状出血・紫斑（皮膚や歯茎の赤い点々・あざ）",
        "name_en": "Petechiae / Ecchymoses (Pinpoint Red Spots, Bruising)",
        "category": "general",
    },
    # 2026-10 audit round 39: facial-droop and weight-gain vocabulary.
    # 「片方の耳だけ下がって顔が歪んでいます」 extracted ZERO ids — the single
    # defining sign of facial nerve paralysis (and a common otitis
    # media-interna accompaniment) had no legacy ID at all.
    # 2026-10 第73弾: 眼球突出・眼球脱出（目が飛び出している）。従来は
    # eye_bulging→eye_swelling フォールバックで結膜炎・チェリーアイへ誤誘導
    # されていた（短頭種の外傷性眼球脱出は分単位の眼科救急）。
    {
        "id": "eye_bulging",
        "name_ja": "眼球突出（目が飛び出している）",
        "name_en": "Bulging / Protruding Eye",
        "category": "ocular",
    },
    # 2026-10 第74弾: 雄の包皮・陰茎からの分泌物（膿・血）。従来は「陰茎から膿が
    # 出ています」が抽出ゼロ — 雄犬の最頻生殖器主訴（亀頭包皮炎・前立腺肥大症）に
    # 症状IDも疾患も無かった。雌の陰部分泌物（vulvar_discharge）とは別IDに分離。
    {
        "id": "preputial_discharge",
        "name_ja": "包皮・陰茎からの分泌物（膿・血）",
        "name_en": "Preputial / Penile Discharge (Pus or Blood)",
        "category": "urinary",
    },
    {
        "id": "facial_droop",
        "name_ja": "顔面の歪み・片側の垂れ（耳・唇・まぶた）",
        "name_en": "Facial Droop / Asymmetry (Ear, Lip, Eyelid)",
        "category": "neurological",
    },
    # 「太ってきて毛が薄い」 — Cushing's / hypothyroidism's classic weight-gain
    # presentation extracted only hair_loss because weight_gain had no legacy ID.
    {
        "id": "weight_gain",
        "name_ja": "体重増加・太ってきた",
        "name_en": "Weight Gain",
        "category": "general",
    },
    {
        "id": "mammary_swelling",
        "name_ja": "乳腺・乳首の腫大（しこり）",
        "name_en": "Mammary/Nipple Enlargement (Mass)",
        "category": "general",
    },
    # 2026-10 第78弾: 乳汁分泌（偽妊娠の定義的徴候）。「お乳が出る」が抽出ゼロだった
    {
        "id": "lactation",
        "name_ja": "乳汁が出る（乳汁分泌）",
        "name_en": "Milk Production (Lactation)",
        "category": "general",
    },
    # 2026-10 第83弾: 陰部を舐める（尿路感染・膣炎の飼い主所見 — ISCAID 2019）
    {
        "id": "genital_licking",
        "name_ja": "陰部をしきりに舐める",
        "name_en": "Licking of the Genital Area",
        "category": "urinary",
    },
    # 2026-10 第83弾: 腰を左右に振る歩様（股関節形成不全のスウェイ歩様・変性性脊髄症）
    {
        "id": "swaying_gait",
        "name_ja": "腰を左右に振って歩く（スウェイ歩様）",
        "name_en": "Swaying Hindquarter Gait",
        "category": "musculoskeletal",
    },
    # 2026-10 第82弾: 扁平便・リボン状便（前立腺腫大／会陰ヘルニアの直腸圧迫所見）
    {
        "id": "flat_stool",
        "name_ja": "便が平べったい・細い（扁平便）",
        "name_en": "Flat / Ribbon-like Stool",
        "category": "digestive",
    },
    {
        "id": "tail_chasing",
        "name_ja": "しっぽを追いかける・かじる（常同行動）",
        "name_en": "Tail Chasing / Chewing (Repetitive Behavior)",
        "category": "behavioral",
    },
    {
        "id": "ascites",
        "name_ja": "腹水（お腹に水がたまる）",
        "name_en": "Ascites (Fluid in the Abdomen)",
        "category": "digestive",
    },
    {
        "id": "greasy_skin",
        "name_ja": "皮膚のベタつき・体臭（脂漏）",
        "name_en": "Greasy Skin / Body Odor (Seborrhea)",
        "category": "dermatological",
    },
    {
        "id": "wart_like_growths",
        "name_ja": "いぼ状のできもの（複数）",
        "name_en": "Wart-like Growths (Multiple)",
        "category": "dermatological",
    },
    {
        "id": "epistaxis",
        "name_ja": "鼻血（鼻出血）",
        "name_en": "Nosebleed (Epistaxis)",
        "category": "respiratory",
    },
    {
        "id": "vision_loss",
        "name_ja": "目が見えていない・物にぶつかる",
        "name_en": "Vision Loss (Bumping into Objects)",
        "category": "ocular",
    },
    {
        "id": "voluminous_stool",
        "name_ja": "便の量が多い（大量の軟便）",
        "name_en": "Voluminous Stool",
        "category": "digestive",
    },
    {
        "id": "worms_in_stool",
        "name_ja": "便に虫・白い米粒状のもの（片節）",
        "name_en": "Worms / Rice-Grain Segments in Stool",
        "category": "digestive",
    },
    {
        "id": "postpartum_lactating",
        "name_ja": "出産後・授乳中である",
        "name_en": "Postpartum / Lactating",
        "category": "general",
    },
    {
        "id": "oral_mass",
        "name_ja": "口の中のできもの・腫瘤",
        "name_en": "Oral Mass / Growth",
        "category": "digestive",
    },
    {
        "id": "vulvar_discharge",
        "name_ja": "陰部からの膿・おりもの（分泌物）",
        "name_en": "Vulvar Discharge (Pus / Abnormal Secretion)",
        "category": "general",
    },
    # 2026-12 audit round 59: epidemiologic-context flag (same gated design as
    # postpartum_lactating). CLOSED-cervix pyometra has NO discharge and is the
    # form that deteriorates fastest, yet the only trigger the entry had was
    # vulvar_discharge — an intact bitch with post-estrus PU/PD never surfaced it.
    {
        "id": "intact_female_estrus",
        "name_ja": "未避妊で発情のあとである",
        "name_en": "Intact Female, Post-Estrus",
        "category": "general",
    },
    # 2026-09 audit round 26: exposure-context flags (postpartum_lactating
    # precedent). The two most common food-toxicosis owner reports in Japan
    # had no legacy chat entry at all — the ingestion statement itself is the
    # decisive diagnostic datum, so it gets a symptom ID.
    {
        "id": "onion_ingestion",
        "name_ja": "玉ねぎ・ネギ類・ニンニクを食べた",
        "name_en": "Onion / Allium / Garlic Ingestion",
        "category": "general",
    },
    {
        "id": "chocolate_ingestion",
        "name_ja": "チョコレートを食べた",
        "name_en": "Chocolate Ingestion",
        "category": "general",
    },
    # 2026-10 audit round 49: xylitol (sugar-free gum/candy) is the third
    # most frequent dog food-toxicosis report — same ingestion-gated design.
    {
        "id": "xylitol_ingestion",
        "name_ja": "キシリトール（ガム・菓子）を食べた",
        "name_en": "Xylitol Ingestion",
        "category": "general",
    },
    {
        "id": "grape_ingestion",
        "name_ja": "ぶどう・レーズンを食べた",
        "name_en": "Grape / Raisin Ingestion",
        "category": "general",
    },
    # 2026-12 audit round 59: the single most common accidental-ingestion
    # complaint (toys, socks, stones) had no flag, so 「おもちゃの破片を飲み込んで
    # しまい何度も吐く」 ranked acute gastroenteritis/MCT first.
    {
        "id": "foreign_body_ingestion",
        "name_ja": "異物（おもちゃ・靴下・石など）を飲み込んだ",
        "name_en": "Foreign Body Ingestion (Toy / Sock / Stone)",
        "category": "digestive",
    },
    # 2026-09 audit round 29: leptospirosis exposure-context flag. Contact
    # with stagnant/river water or rodents is the decisive epidemiologic
    # datum for canine leptospirosis (Sykes 2011 ACVIM consensus) — the
    # fever+jaundice+PU/PD triad alone is shared with hepatopathy/IMHA.
    {
        "id": "stagnant_water_exposure",
        "name_ja": "川・水たまり・田んぼの水に接触/飲んだ",
        "name_en": "River / Stagnant Water Exposure",
        "category": "general",
    },
    # 2026-10 第79弾: 暑熱曝露の文脈フラグ。熱中症の決定的な病歴（暑い日の運動・
    # 車内放置・高温多湿の室内）— パンティング/虚脱だけでは心肺疾患と区別できない
    # （Bruchim 2006 JVIM; Hall 2020 Sci Rep）。
    {
        "id": "heat_exposure",
        "name_ja": "暑い環境にいた（炎天下の散歩・車内・高温の室内）",
        "name_en": "Heat Exposure (hot weather exercise / car / hot room)",
        "category": "general",
    },
    # 2026-10 第80弾: 黒色便（タール便・メレナ）は上部消化管出血の部位診断的所見。
    # 従来は blood_in_stool（鮮血便）にフォールバックし、「便が真っ黒でタール状」が
    # 急性胃腸炎・パルボへ誘導されていた（胃十二指腸潰瘍に着地しなかった）。
    {
        "id": "black_tarry_stool",
        "name_ja": "黒色便（タール状の真っ黒な便）",
        "name_en": "Black Tarry Stool (Melena)",
        "category": "digestive",
    },
]

SYMPTOM_IDS = {s["id"] for s in SYMPTOMS}

# ---------------------------------------------------------------------------
# DIAGNOSTIC TESTS DATABASE (34 tests)
# ---------------------------------------------------------------------------

DIAGNOSTIC_TESTS = [
    {
        "id": "cbc",
        "name_ja": "全血球計算",
        "name_en": "Complete Blood Count (CBC)",
        "priority": 1,
        "description": "Evaluates red cells, white cells, and platelets",
    },
    {
        "id": "blood_chemistry",
        "name_ja": "血液生化学検査",
        "name_en": "Blood Chemistry Panel",
        "priority": 1,
        "description": "Assesses organ function including liver and kidneys",
    },
    {
        "id": "urinalysis",
        "name_ja": "尿検査",
        "name_en": "Urinalysis",
        "priority": 2,
        "description": "Evaluates urine concentration, pH, protein, glucose, and sediment",
    },
    {
        "id": "xray",
        "name_ja": "レントゲン検査",
        "name_en": "X-ray / Radiograph",
        "priority": 2,
        "description": "Imaging of bones, chest, and abdomen",
    },
    {
        "id": "ultrasound",
        "name_ja": "超音波検査",
        "name_en": "Ultrasound / Ultrasonography",
        "priority": 2,
        "description": "Soft tissue imaging of organs and fluid",
    },
    {
        "id": "echocardiogram",
        "name_ja": "心エコー検査",
        "name_en": "Echocardiogram",
        "priority": 2,
        "description": "Ultrasound imaging of the heart structure and function",
    },
    {
        "id": "ecg",
        "name_ja": "心電図検査",
        "name_en": "Electrocardiogram (ECG/EKG)",
        "priority": 2,
        "description": "Records electrical activity of the heart",
    },
    {
        "id": "mri",
        "name_ja": "MRI検査",
        "name_en": "Magnetic Resonance Imaging (MRI)",
        "priority": 3,
        "description": "Detailed soft tissue imaging, especially brain and spinal cord",
    },
    {
        "id": "ct_scan",
        "name_ja": "CT検査",
        "name_en": "Computed Tomography (CT Scan)",
        "priority": 3,
        "description": "Cross-sectional imaging for complex anatomical evaluation",
    },
    {
        "id": "endoscopy",
        "name_ja": "内視鏡検査",
        "name_en": "Endoscopy",
        "priority": 3,
        "description": "Internal visualization of GI tract or airways",
    },
    {
        "id": "skin_scraping",
        "name_ja": "皮膚掻爬検査",
        "name_en": "Skin Scraping",
        "priority": 1,
        "description": "Microscopic evaluation of skin for parasites and fungi",
    },
    {
        "id": "skin_biopsy",
        "name_ja": "皮膚生検",
        "name_en": "Skin Biopsy",
        "priority": 3,
        "description": "Histopathological examination of skin tissue",
    },
    {
        "id": "allergy_testing",
        "name_ja": "アレルギー検査",
        "name_en": "Allergy Testing (Intradermal / Serum IgE)",
        "priority": 2,
        "description": "Identifies environmental and food allergens",
    },
    {
        "id": "thyroid_panel",
        "name_ja": "甲状腺パネル検査",
        "name_en": "Thyroid Panel (T4 / Free T4 / TSH)",
        "priority": 2,
        "description": "Evaluates thyroid gland function",
    },
    {
        "id": "acth_stimulation",
        "name_ja": "ACTH刺激試験",
        "name_en": "ACTH Stimulation Test",
        "priority": 3,
        "description": "Evaluates adrenal gland function for Cushing's or Addison's",
    },
    {
        "id": "ldds_test",
        "name_ja": "低用量デキサメタゾン抑制試験",
        "name_en": "Low-Dose Dexamethasone Suppression Test (LDDST)",
        "priority": 3,
        "description": "Confirms hyperadrenocorticism (Cushing's disease)",
    },
    {
        "id": "bile_acids",
        "name_ja": "胆汁酸検査",
        "name_en": "Bile Acids Test",
        "priority": 2,
        "description": "Assesses liver function and portal blood flow",
    },
    {
        "id": "fecal_exam",
        "name_ja": "糞便検査",
        "name_en": "Fecal Examination (Flotation / Smear)",
        "priority": 1,
        "description": "Detects intestinal parasites and abnormal bacteria",
    },
    {
        "id": "parvovirus_test",
        "name_ja": "パルボウイルス検査",
        "name_en": "Canine Parvovirus SNAP Test",
        "priority": 1,
        "description": "Rapid antigen test for parvovirus infection",
    },
    {
        "id": "heartworm_test",
        "name_ja": "フィラリア検査",
        "name_en": "Heartworm Antigen Test",
        "priority": 1,
        "description": "Detects Dirofilaria immitis antigen in blood",
    },
    {
        "id": "tick_panel",
        "name_ja": "ダニ媒介疾患パネル",
        "name_en": "Tick-Borne Disease Panel (4Dx)",
        "priority": 2,
        "description": "Tests for Lyme, Ehrlichia, Anaplasma, and heartworm",
    },
    {
        "id": "coagulation_panel",
        "name_ja": "凝固パネル検査",
        "name_en": "Coagulation Panel (PT / aPTT / Fibrinogen)",
        "priority": 2,
        "description": "Evaluates blood clotting function",
    },
    {
        "id": "joint_fluid_analysis",
        "name_ja": "関節液分析",
        "name_en": "Joint Fluid Analysis / Arthrocentesis",
        "priority": 3,
        "description": "Evaluates synovial fluid for inflammation or infection",
    },
    {
        "id": "ofa_radiograph",
        "name_ja": "OFAレントゲン検査",
        "name_en": "OFA Hip/Elbow Radiograph Evaluation",
        "priority": 2,
        "description": "Standardized radiographic evaluation of hip and elbow joints",
    },
    {
        "id": "cerf_exam",
        "name_ja": "CERF眼科検査",
        "name_en": "Ophthalmologic Exam (CERF/OFA Eye)",
        "priority": 2,
        "description": "Board-certified ophthalmologist examination",
    },
    {
        "id": "genetic_testing",
        "name_ja": "遺伝子検査",
        "name_en": "DNA / Genetic Testing",
        "priority": 2,
        "description": "Breed-specific DNA panel for hereditary conditions",
    },
    {
        "id": "tissue_biopsy",
        "name_ja": "組織生検",
        "name_en": "Tissue Biopsy / Histopathology",
        "priority": 3,
        "description": "Microscopic evaluation of tissue samples",
    },
    {
        "id": "fine_needle_aspirate",
        "name_ja": "細針吸引細胞診",
        "name_en": "Fine Needle Aspirate (FNA) Cytology",
        "priority": 2,
        "description": "Cytologic evaluation of lumps, lymph nodes, or organs",
    },
    {
        "id": "coombs_test",
        "name_ja": "クームス試験",
        "name_en": "Coombs Test (Direct Antiglobulin)",
        "priority": 3,
        "description": "Detects antibodies bound to red blood cells",
    },
    {
        "id": "csf_analysis",
        "name_ja": "脳脊髄液分析",
        "name_en": "Cerebrospinal Fluid (CSF) Analysis",
        "priority": 3,
        "description": "Evaluates CNS inflammation, infection, or neoplasia",
    },
    {
        "id": "emg",
        "name_ja": "筋電図検査",
        "name_en": "Electromyography (EMG)",
        "priority": 3,
        "description": "Evaluates electrical activity in muscles and nerves",
    },
    {
        "id": "blood_pressure",
        "name_ja": "血圧測定",
        "name_en": "Blood Pressure Measurement (Doppler / HDO)",
        "priority": 1,
        "description": "Non-invasive arterial blood pressure evaluation",
    },
    {
        "id": "fluorescein_stain",
        "name_ja": "フルオレセイン染色検査",
        "name_en": "Fluorescein Eye Stain Test",
        "priority": 1,
        "description": "Detects corneal ulcers and epithelial defects",
    },
    {
        "id": "tonometry",
        "name_ja": "眼圧検査",
        "name_en": "Tonometry (Intraocular Pressure)",
        "priority": 2,
        "description": "Measures intraocular pressure for glaucoma screening",
    },
]

DIAGNOSTIC_TEST_MAP = {t["id"]: t for t in DIAGNOSTIC_TESTS}

# ---------------------------------------------------------------------------
# SEVERITY CONFIGURATION
# ---------------------------------------------------------------------------

SEVERITY_WEIGHTS = {
    "emergency": 4.0,
    "high": 3.0,
    "moderate": 2.0,
    "low": 1.0,
}

# ---------------------------------------------------------------------------
# ONSET (TIME-COURSE) BY DISEASE ID
# ---------------------------------------------------------------------------
# Maps disease IDs to their typical onset patterns.
# "acute" = sudden (within 24h), "subacute" = days to ~1 week,
# "chronic" = weeks/months or persistent.

_DISEASE_ONSET_BY_ID: dict[str, set[str]] = {
    "brachycephalic_airway_syndrome": {"chronic"},
    "canine_parvovirus": {"acute"},
    "canine_distemper": {"acute", "subacute"},
    "kennel_cough": {"acute", "subacute"},
    "canine_influenza": {"acute"},
    "gdv_bloat": {"acute"},
    "hip_dysplasia": {"chronic"},
    "elbow_dysplasia": {"chronic"},
    "ivdd": {"acute", "chronic"},
    "degenerative_myelopathy": {"chronic"},
    "epilepsy": {"acute"},
    "atopic_dermatitis": {"subacute", "chronic"},
    "pyoderma": {"acute", "subacute"},
    "demodex_mange": {"subacute", "chronic"},
    "allergic_dermatitis": {"subacute", "chronic"},
    "hypothyroidism": {"chronic"},
    "cushings_disease": {"chronic"},
    "addisons_disease": {"acute", "chronic"},
    "diabetes_mellitus": {"chronic"},
    "chronic_kidney_disease": {"chronic"},
    "urinary_stones": {"subacute", "chronic"},
    "dcm": {"chronic"},
    "mitral_valve_disease": {"chronic"},
    "pda": {"chronic"},
    "cataracts": {"chronic"},
    "glaucoma": {"acute", "chronic"},
    "pra": {"chronic"},
    "cherry_eye": {"acute"},
    "pancreatitis": {"acute", "chronic"},
    "ibd": {"chronic"},
    "liver_disease": {"subacute", "chronic"},
    "hemangiosarcoma": {"acute", "chronic"},
    "lymphoma": {"subacute", "chronic"},
    "osteosarcoma": {"subacute", "chronic"},
    "mast_cell_tumor": {"subacute", "chronic"},
    "patellar_luxation": {"acute", "chronic"},
    "cruciate_ligament_rupture": {"acute"},
    "laryngeal_paralysis": {"chronic"},
    "megaesophagus": {"chronic"},
    "von_willebrand_disease": {"acute"},
    "imha": {"acute", "subacute"},
    "portosystemic_shunt": {"chronic"},
    "wobbler_syndrome": {"subacute", "chronic"},
    "legg_calve_perthes": {"subacute", "chronic"},
    "syringomyelia": {"chronic"},
    "tracheal_collapse": {"chronic"},
    "subaortic_stenosis": {"chronic"},
    "arvc": {"chronic"},
    "entropion": {"chronic"},
    "ectropion": {"chronic"},
    "lens_luxation": {"acute"},
    "corneal_dystrophy": {"chronic"},
    "retinal_dysplasia": {"chronic"},
    "collie_eye_anomaly": {"chronic"},
    "pug_encephalitis": {"acute", "subacute"},
    "cerebellar_ataxia": {"chronic"},
    "epi": {"chronic"},
    "familial_nephropathy": {"chronic"},
    "hemolytic_anemia": {"acute", "subacute"},
    "sebaceous_adenitis": {"chronic"},
    "dermatomyositis": {"subacute", "chronic"},
    "alopecia_x": {"chronic"},
}

# ---------------------------------------------------------------------------
# DISEASES DATABASE (43 diseases)
# ---------------------------------------------------------------------------

DISEASES = [
    # ---- 1. Brachycephalic Airway Syndrome ----
    {
        "id": "brachycephalic_airway_syndrome",
        "prevalence_tier": "common",
        "name_ja": "短頭種気道症候群",
        "name_en": "Brachycephalic Obstructive Airway Syndrome (BOAS)",
        "description_ja": "短頭種に見られる上気道の構造的異常の総称です。狭窄性外鼻孔、軟口蓋過長などにより呼吸困難を引き起こします。",
        "description_en": "A group of upper airway abnormalities common in flat-faced breeds. Includes stenotic nares and elongated soft palate, causing breathing difficulties.",
        "symptoms": [
            "labored_breathing",
            "wheezing",
            "snoring",
            "reverse_sneezing",
            "exercise_intolerance",
            "coughing",
            "fainting",
            "cyanosis",
        ],
        "severity": "moderate",
        "recommended_tests": ["xray", "ct_scan", "endoscopy", "blood_pressure"],
        "breed_risks": {
            "french_bulldog": 2.5,
            "english_bulldog": 2.5,
            "pug": 2.3,
            "boston_terrier": 2.0,
            "shih_tzu": 1.8,
            "cavalier_king_charles": 1.5,
            "boxer": 1.5,
            "chow_chow": 1.3,
            "shar_pei": 1.3,
        },
    },
    # ---- 2. Canine Parvovirus ----
    {
        "id": "canine_parvovirus",
        "prevalence_tier": "common",
        "name_ja": "犬パルボウイルス感染症",
        "name_en": "Canine Parvovirus (CPV-2)",
        "description_ja": "特に子犬に致命的な高伝染性ウイルス疾患です。消化管を攻撃し、重度の脱水と免疫抑制を引き起こします。",
        "description_en": "A highly contagious and potentially fatal viral disease, especially in puppies. Attacks the gastrointestinal tract, causing severe dehydration and immunosuppression.",
        "symptoms": [
            "vomiting",
            "diarrhea",
            "blood_in_stool",
            "lethargy",
            "loss_of_appetite",
            "fever",
            "weight_loss",
        ],
        "severity": "emergency",
        "recommended_tests": [
            "parvovirus_test",
            "cbc",
            "blood_chemistry",
            "fecal_exam",
        ],
        "breed_risks": {
            "rottweiler": 2.0,
            "doberman": 1.8,
            "german_shepherd": 1.5,
            "labrador_retriever": 1.3,
            "pit_bull": 1.5,
            "staffordshire_terrier": 1.3,
        },
    },
    # ---- 3. Canine Distemper ----
    {
        "id": "canine_distemper",
        "prevalence_tier": "uncommon",
        "name_ja": "犬ジステンパー",
        "name_en": "Canine Distemper Virus (CDV)",
        "description_ja": "呼吸器・消化器・神経系を侵す重篤なウイルス疾患です。致死率が高く、回復しても神経後遺症が残ることがあります。",
        "description_en": "A severe viral disease affecting the respiratory, gastrointestinal, and nervous systems. Has a high fatality rate and may leave neurological sequelae even after recovery.",
        "symptoms": [
            "coughing",
            "sneezing",
            "nasal_discharge",
            "fever",
            "lethargy",
            "loss_of_appetite",
            "vomiting",
            "diarrhea",
            "seizures",
            "eye_discharge",
            "tremors",
        ],
        "severity": "high",
        "recommended_tests": ["cbc", "blood_chemistry", "xray", "csf_analysis"],
        "breed_risks": {
            "german_shepherd": 1.2,
            "siberian_husky": 1.2,
            "weimaraner": 1.2,
        },
    },
    # ---- 4. Kennel Cough ----
    {
        "id": "kennel_cough",
        "prevalence_tier": "common",
        "name_ja": "ケンネルコフ",
        "name_en": "Infectious Tracheobronchitis (Kennel Cough)",
        "description_ja": "高伝染性の呼吸器感染症で、特徴的な乾いた咳が持続します。多くは自然回復しますが、子犬や高齢犬では重症化することがあります。",
        "description_en": "A highly contagious respiratory infection characterized by a persistent dry cough. Most dogs recover naturally, but puppies and senior dogs may develop severe symptoms.",
        "symptoms": [
            "coughing",
            "sneezing",
            "nasal_discharge",
            "lethargy",
            "loss_of_appetite",
        ],
        "severity": "low",
        "recommended_tests": ["xray", "cbc"],
        "breed_risks": {
            "french_bulldog": 1.3,
            "english_bulldog": 1.3,
            "pug": 1.2,
            "cavalier_king_charles": 1.1,
        },
    },
    # ---- 5. Canine Influenza ----
    {
        "id": "canine_influenza",
        "prevalence_tier": "rare",
        "name_ja": "犬インフルエンザ",
        "name_en": "Canine Influenza Virus (CIV H3N2/H3N8)",
        "description_ja": "犬インフルエンザウイルスによる呼吸器感染症です。咳、鼻汁、発熱を伴い、多頭環境で急速に広がります。",
        "description_en": "A respiratory infection caused by canine influenza virus. Presents with coughing, nasal discharge, and fever, spreading rapidly in multi-dog environments.",
        "symptoms": [
            "coughing",
            "sneezing",
            "nasal_discharge",
            "fever",
            "lethargy",
            "loss_of_appetite",
            "labored_breathing",
        ],
        "severity": "low",
        "recommended_tests": ["xray", "cbc", "blood_chemistry"],
        "breed_risks": {
            "french_bulldog": 1.3,
            "english_bulldog": 1.3,
            "pug": 1.2,
        },
    },
    # ---- 6. Gastric Dilatation-Volvulus (GDV / Bloat) ----
    {
        "id": "gdv_bloat",
        "prevalence_tier": "common",
        "name_ja": "胃拡張捻転症候群",
        "name_en": "Gastric Dilatation-Volvulus (GDV / Bloat)",
        "description_ja": "胃がガスで膨張し捻転する生命を脅かす緊急疾患です。治療しなければ数時間で死亡する可能性があります。",
        "description_en": "A life-threatening emergency where the stomach fills with gas and twists. Without treatment, it can be fatal within hours.",
        "symptoms": [
            "bloating",
            # Unproductive retching is the defining owner-reported GDV sign
            # (Ettinger 8th ed) — added with the 2026-08 vocabulary fix.
            "unproductive_retching",
            "vomiting",
            "excessive_drooling",
            "lethargy",
            "rapid_breathing",
            # Respiratory distress from diaphragmatic compression by the
            # distended stomach (Ettinger 8th ed; Monnet, Vet Clin NA 2003) —
            # "膨れて呼吸が苦しそう" extracted labored_breathing but GDV only
            # carried rapid_breathing, so the acute-bloat complaint ranked
            # intestinal parasites (pot-belly) above GDV.
            "labored_breathing",
            "pale_gums",
            "anxiety",
        ],
        "severity": "emergency",
        "recommended_tests": [
            "xray",
            "blood_chemistry",
            "cbc",
            "ecg",
            "blood_pressure",
        ],
        "breed_risks": {
            "great_dane": 2.5,
            "weimaraner": 2.0,
            "saint_bernard": 2.0,
            "irish_wolfhound": 2.0,
            "german_shepherd": 1.8,
            "irish_setter": 1.8,
            "bloodhound": 1.8,
            "scottish_deerhound": 1.8,
            "doberman": 1.5,
            "basset_hound": 1.5,
            "old_english_sheepdog": 1.5,
            "boxer": 1.3,
            "rottweiler": 1.3,
            "newfoundland": 1.3,
            "akita": 1.3,
        },
    },
    # ---- 7. Hip Dysplasia ----
    {
        "id": "hip_dysplasia",
        "prevalence_tier": "common",
        "name_ja": "股関節形成不全",
        "name_en": "Hip Dysplasia",
        "description_ja": "股関節の発育異常で、関節の不適合により早期の変形性関節症を引き起こす遺伝性疾患です。",
        "description_en": "A hereditary condition where the hip joint develops abnormally, leading to joint instability and early-onset osteoarthritis.",
        "symptoms": [
            "limping",
            "stiffness",
            "reluctance_to_move",
            "muscle_wasting",
            "swaying_gait",
            "joint_swelling",
        ],
        "severity": "moderate",
        "recommended_tests": ["ofa_radiograph", "xray"],
        "breed_risks": {
            "german_shepherd": 2.0,
            "bernese_mountain_dog": 2.0,
            "saint_bernard": 2.0,
            "golden_retriever": 1.8,
            "labrador_retriever": 1.8,
            "rottweiler": 1.8,
            "newfoundland": 1.8,
            "english_bulldog": 1.5,
            "great_dane": 1.5,
            "chow_chow": 1.5,
            "old_english_sheepdog": 1.4,
            "giant_schnauzer": 1.3,
            "samoyed": 1.3,
        },
    },
    # ---- 8. Elbow Dysplasia ----
    {
        "id": "elbow_dysplasia",
        "prevalence_tier": "common",
        "name_ja": "肘関節形成不全",
        "name_en": "Elbow Dysplasia",
        "description_ja": "成長期の肘関節の発育異常の総称で、内側鉤状突起分離、離断性骨軟骨炎などの病態を含みます。",
        "description_en": "A group of developmental abnormalities of the elbow joint, including fragmented coronoid process and osteochondritis dissecans.",
        "symptoms": ["limping", "stiffness", "joint_swelling", "reluctance_to_move"],
        "severity": "moderate",
        "recommended_tests": ["ofa_radiograph", "xray", "ct_scan"],
        "breed_risks": {
            "labrador_retriever": 2.0,
            "bernese_mountain_dog": 2.0,
            "golden_retriever": 1.8,
            "german_shepherd": 1.8,
            "rottweiler": 1.8,
            "newfoundland": 1.8,
            "chow_chow": 1.5,
            "basset_hound": 1.5,
            "saint_bernard": 1.5,
            "shar_pei": 1.3,
        },
    },
    # ---- 9. Intervertebral Disc Disease (IVDD) ----
    {
        "id": "ivdd",
        "prevalence_tier": "common",
        "name_ja": "椎間板ヘルニア",
        "name_en": "Intervertebral Disc Disease (IVDD)",
        "description_ja": "椎間板が脊髄を圧迫する疾患で、突然の痛みや麻痺を引き起こします。ダックスフンドなどの軟骨異栄養犬種に多発します。",
        "description_en": "A condition where intervertebral discs compress the spinal cord, causing sudden pain or paralysis. Common in chondrodystrophic breeds like Dachshunds.",
        "symptoms": [
            "limping",
            "paralysis",
            "reluctance_to_move",
            "stiffness",
            "tremors",
            "incontinence",
            "neck_pain",
            "back_pain",
            # 固有位置感覚障害による後肢のふらつき・ナックリングは胸腰部IVDD
            # （Hansen I/II）の初期徴候（Ettinger 8th; Olby 2010 — 第45回）
            "ataxia",
        ],
        "severity": "moderate",
        "recommended_tests": ["mri", "xray", "ct_scan", "emg"],
        "breed_risks": {
            "dachshund": 2.5,
            "french_bulldog": 2.0,
            "corgi": 2.0,
            "basset_hound": 1.8,
            "beagle": 1.5,
            "cocker_spaniel": 1.5,
            "shih_tzu": 1.5,
            "lhasa_apso": 1.5,
        },
    },
    # ---- 10. Degenerative Myelopathy ----
    {
        "id": "degenerative_myelopathy",
        "prevalence_tier": "uncommon",
        "name_ja": "変性性脊髄症",
        "name_en": "Degenerative Myelopathy (DM)",
        "description_ja": "脊髄の白質が進行性に変性する神経疾患です。後肢の麻痺が徐々に進行し、最終的には四肢麻痺に至ります。",
        "description_en": "A progressive neurological disease causing degeneration of the spinal cord white matter. Leads to gradual hind limb paralysis progressing to quadriplegia.",
        "symptoms": [
            "ataxia",
            "paralysis",
            "stiffness",
            "reluctance_to_move",
            "muscle_wasting",
            "swaying_gait",
            "incontinence",
        ],
        "severity": "high",
        "recommended_tests": ["mri", "genetic_testing", "emg", "csf_analysis"],
        "breed_risks": {
            "german_shepherd": 2.5,
            "corgi": 2.0,
            "boxer": 1.8,
            "rhodesian_ridgeback": 1.5,
            "bernese_mountain_dog": 1.5,
            "pug": 1.5,
            "irish_setter": 1.3,
        },
    },
    # ---- 11. Epilepsy ----
    {
        "id": "epilepsy",
        "prevalence_tier": "common",
        "name_ja": "てんかん",
        "name_en": "Idiopathic Epilepsy",
        "description_ja": "反復性の痙攣発作を特徴とする神経疾患です。特発性てんかんが最も多く、生涯にわたる投薬管理が必要です。",
        "description_en": "A neurological disorder characterized by recurrent seizures. Idiopathic epilepsy is the most common form and requires lifelong medication management.",
        "symptoms": [
            "seizures",
            "disorientation",
            "tremors",
            "excessive_drooling",
            # Ictal loss of consciousness/collapse is part of the generalized
            # seizure itself (Ettinger 8th ed) — without it, "痙攣して意識を
            # 失った" (the textbook grand-mal description) extracted
            # seizures + fainting and cardiac syncope outranked epilepsy.
            "fainting",
            "loss_of_appetite",
            "lethargy",
        ],
        "severity": "moderate",
        "recommended_tests": ["mri", "cbc", "blood_chemistry", "csf_analysis", "ecg"],
        "breed_risks": {
            "beagle": 2.0,
            "border_collie": 1.8,
            "german_shepherd": 1.8,
            "vizsla": 1.8,
            "golden_retriever": 1.5,
            "labrador_retriever": 1.5,
            "australian_shepherd": 1.5,
            "shetland_sheepdog": 1.5,
            "bernese_mountain_dog": 1.5,
            "irish_wolfhound": 1.5,
            "irish_setter": 1.3,
        },
    },
    # ---- 12. Atopic Dermatitis ----
    {
        "id": "atopic_dermatitis",
        "prevalence_tier": "very_common",
        "name_ja": "アトピー性皮膚炎",
        "name_en": "Canine Atopic Dermatitis (CAD)",
        "description_ja": "環境アレルゲン（ダニ、花粉、カビなど）に対する遺伝的素因を持つ犬に発症するアレルギー性皮膚疾患です。",
        "description_en": "An allergic skin condition in genetically predisposed dogs triggered by environmental allergens such as dust mites, pollen, and mold.",
        "symptoms": [
            "itching",
            "hair_loss",
            "skin_rashes",
            "hot_spots",
            "excessive_licking",
            "redness_in_eyes",
        ],
        "severity": "low",
        "recommended_tests": ["allergy_testing", "skin_scraping", "skin_biopsy"],
        "breed_risks": {
            "west_highland_terrier": 2.5,
            "french_bulldog": 2.0,
            "english_bulldog": 2.0,
            "shar_pei": 2.0,
            "golden_retriever": 1.8,
            "labrador_retriever": 1.8,
            "boxer": 1.5,
            "dalmatian": 1.5,
            "shih_tzu": 1.5,
            "cocker_spaniel": 1.5,
            "german_shepherd": 1.5,
            "lhasa_apso": 1.3,
        },
    },
    # ---- 13. Pyoderma ----
    {
        "id": "pyoderma",
        "prevalence_tier": "very_common",
        "name_ja": "膿皮症",
        "name_en": "Bacterial Pyoderma",
        "description_ja": "細菌感染による皮膚疾患で、膿疱や痂皮を形成します。アレルギーや免疫低下が基礎疾患となることが多いです。",
        "description_en": "A bacterial skin infection forming pustules and crusts. Often secondary to underlying allergies or immunosuppression.",
        "symptoms": ["itching", "hair_loss", "skin_rashes", "hot_spots", "fever"],
        "severity": "low",
        "recommended_tests": ["skin_scraping", "skin_biopsy", "cbc"],
        "breed_risks": {
            "german_shepherd": 2.0,
            "english_bulldog": 1.8,
            "shar_pei": 1.8,
            "cocker_spaniel": 1.5,
            "dalmatian": 1.3,
            "french_bulldog": 1.3,
            "boxer": 1.3,
        },
    },
    # ---- 14. Demodex Mange ----
    {
        "id": "demodex_mange",
        "prevalence_tier": "common",
        "name_ja": "毛包虫症（ニキビダニ症）",
        "name_en": "Demodectic Mange (Demodicosis)",
        "description_ja": "常在性のニキビダニが免疫低下時に異常増殖し、脱毛や皮膚炎を引き起こす寄生虫性皮膚疾患です。",
        "description_en": "A parasitic skin disease caused by overgrowth of Demodex mites during immune suppression, resulting in hair loss and dermatitis.",
        "symptoms": ["hair_loss", "skin_rashes", "itching", "dry_skin"],
        "severity": "moderate",
        "recommended_tests": ["skin_scraping", "skin_biopsy"],
        "breed_risks": {
            "shar_pei": 2.0,
            "english_bulldog": 1.8,
            "pit_bull": 1.5,
            "staffordshire_terrier": 1.5,
            "boxer": 1.3,
            "french_bulldog": 1.3,
            "boston_terrier": 1.2,
            "german_shepherd": 1.2,
        },
    },
    # ---- 15. Allergic Dermatitis ----
    {
        "id": "allergic_dermatitis",
        "prevalence_tier": "very_common",
        "name_ja": "アレルギー性皮膚炎",
        "name_en": "Allergic Dermatitis (Food / Contact)",
        "description_ja": "食物や接触アレルゲンに対する過敏反応による皮膚炎です。痒み、皮疹、消化器症状を伴うことがあります。",
        "description_en": "Dermatitis caused by hypersensitivity to food or contact allergens. May present with itching, skin rashes, and gastrointestinal symptoms.",
        "symptoms": [
            "itching",
            "skin_rashes",
            "hair_loss",
            "excessive_licking",
            "hot_spots",
            "vomiting",
            "diarrhea",
        ],
        "severity": "low",
        "recommended_tests": [
            "allergy_testing",
            "skin_scraping",
            "blood_chemistry",
            "fecal_exam",
        ],
        "breed_risks": {
            "west_highland_terrier": 2.0,
            "labrador_retriever": 1.8,
            "cocker_spaniel": 1.8,
            "french_bulldog": 1.8,
            "golden_retriever": 1.5,
            "german_shepherd": 1.5,
            "boxer": 1.5,
            "dalmatian": 1.3,
            "shar_pei": 1.5,
        },
    },
    # ---- 16. Hypothyroidism ----
    {
        "id": "hypothyroidism",
        "prevalence_tier": "common",
        "name_ja": "甲状腺機能低下症",
        "name_en": "Hypothyroidism",
        "description_ja": "犬で最も一般的な内分泌疾患の一つです。甲状腺ホルモンの不足により代謝が低下し、全身に様々な症状が現れます。",
        "description_en": "One of the most common endocrine disorders in dogs. Insufficient thyroid hormone production leads to decreased metabolism with widespread systemic effects.",
        "symptoms": [
            "lethargy",
            "weight_gain",
            "hair_loss",
            "dry_skin",
            "stiffness",
            "exercise_intolerance",
        ],
        "severity": "moderate",
        "recommended_tests": ["thyroid_panel", "cbc", "blood_chemistry"],
        "breed_risks": {
            "golden_retriever": 2.0,
            "doberman": 2.0,
            "irish_setter": 1.8,
            "old_english_sheepdog": 1.5,
            "shetland_sheepdog": 1.5,
            "greyhound": 1.5,
            "cocker_spaniel": 1.5,
            "dachshund": 1.5,
            "great_dane": 1.3,
            "boxer": 1.3,
            "samoyed": 1.3,
        },
    },
    # ---- 17. Cushing's Disease ----
    {
        "id": "cushings_disease",
        "prevalence_tier": "common",
        "name_ja": "クッシング症候群（副腎皮質機能亢進症）",
        "name_en": "Hyperadrenocorticism (Cushing's Disease)",
        "description_ja": "コルチゾールが過剰に産生される疾患です。多飲多尿、腹部膨満、脱毛などの症状がゆっくり進行します。",
        "description_en": "A condition of excess cortisol production. Symptoms such as increased thirst/urination, abdominal distension, and hair loss progress gradually.",
        "symptoms": [
            "excessive_thirst",
            "frequent_urination",
            "increased_appetite",
            "weight_gain",
            "hair_loss",
            "bloating",
            "lethargy",
            "muscle_wasting",
            "skin_rashes",
        ],
        "severity": "moderate",
        "recommended_tests": [
            "acth_stimulation",
            "ldds_test",
            "blood_chemistry",
            "urinalysis",
            "ultrasound",
        ],
        "breed_risks": {
            "poodle": 2.0,
            "dachshund": 2.0,
            "beagle": 1.8,
            "boxer": 1.8,
            "boston_terrier": 1.5,
            "yorkshire_terrier": 1.5,
            "german_shepherd": 1.3,
            "labrador_retriever": 1.2,
        },
    },
    # ---- 18. Addison's Disease ----
    {
        "id": "addisons_disease",
        "prevalence_tier": "uncommon",
        "name_ja": "アジソン病（副腎皮質機能低下症）",
        "name_en": "Hypoadrenocorticism (Addison's Disease)",
        "description_ja": "副腎ホルモンの不足で起こる疾患です。症状が非特異的で診断が難しく「偉大な模倣者」と呼ばれます。",
        "description_en": "A condition caused by insufficient adrenal hormones. Known as 'the great imitator' due to its nonspecific symptoms that make diagnosis challenging.",
        "symptoms": [
            "lethargy",
            "vomiting",
            "diarrhea",
            "loss_of_appetite",
            "weight_loss",
            "tremors",
            "fainting",
        ],
        "severity": "high",
        "recommended_tests": ["acth_stimulation", "cbc", "blood_chemistry", "ecg"],
        "breed_risks": {
            "poodle": 2.0,
            "west_highland_terrier": 1.8,
            "great_dane": 1.5,
            "rottweiler": 1.3,
            "labrador_retriever": 1.3,
            "springer_spaniel": 1.3,
            "whippet": 1.3,
        },
    },
    # ---- 19. Diabetes Mellitus ----
    {
        "id": "diabetes_mellitus",
        "prevalence_tier": "common",
        "name_ja": "糖尿病",
        "name_en": "Diabetes Mellitus",
        "description_ja": "インスリンの不足または作用不全により血糖値が慢性的に高くなる代謝疾患です。生涯にわたるインスリン注射が必要です。",
        "description_en": "A metabolic disorder with chronically elevated blood sugar due to insulin deficiency or resistance. Requires lifelong insulin injections.",
        "symptoms": [
            "excessive_thirst",
            "frequent_urination",
            "weight_loss",
            "increased_appetite",
            "lethargy",
            "cloudiness_in_eyes",
        ],
        "severity": "moderate",
        "recommended_tests": ["blood_chemistry", "urinalysis", "cbc"],
        "breed_risks": {
            "samoyed": 2.5,
            "miniature_schnauzer": 1.8,
            "poodle": 1.5,
            "pug": 1.5,
            "bichon_frise": 1.5,
            "beagle": 1.3,
            "yorkshire_terrier": 1.2,
        },
    },
    # ---- 20. Chronic Kidney Disease ----
    {
        "id": "chronic_kidney_disease",
        "prevalence_tier": "common",
        "name_ja": "慢性腎臓病",
        "name_en": "Chronic Kidney Disease (CKD)",
        "description_ja": "腎機能が不可逆的に低下する進行性疾患です。早期発見が重要で、IRIS分類に基づくステージ管理が行われます。",
        "description_en": "A progressive condition with irreversible decline in kidney function. Early detection is crucial, managed according to IRIS staging guidelines.",
        "symptoms": [
            "excessive_thirst",
            "frequent_urination",
            "vomiting",
            "weight_loss",
            "loss_of_appetite",
            "lethargy",
            "pale_gums",
        ],
        "severity": "high",
        "recommended_tests": [
            "blood_chemistry",
            "urinalysis",
            "ultrasound",
            "blood_pressure",
            "cbc",
        ],
        "breed_risks": {
            "bull_terrier": 1.8,
            "cavalier_king_charles": 1.5,
            "shar_pei": 1.5,
            "cocker_spaniel": 1.5,
            "german_shepherd": 1.3,
            "bernese_mountain_dog": 1.3,
            "boxer": 1.2,
        },
    },
    # ---- 21. Urinary Stones ----
    {
        "id": "urinary_stones",
        "prevalence_tier": "common",
        "name_ja": "尿路結石症",
        "name_en": "Urolithiasis (Urinary Stones)",
        "description_ja": "膀胱内にミネラルの結晶が集まって結石を形成する疾患です。ストルバイトとシュウ酸カルシウムが最も多いタイプです。",
        "description_en": "A condition where mineral crystals accumulate in the bladder to form stones. Struvite and calcium oxalate are the most common types.",
        "symptoms": [
            "blood_in_urine",
            "straining_to_urinate",
            "frequent_urination",
            "vomiting",
            "lethargy",
            "loss_of_appetite",
        ],
        "severity": "moderate",
        "recommended_tests": ["urinalysis", "xray", "ultrasound", "blood_chemistry"],
        "breed_risks": {
            "dalmatian": 2.5,
            "miniature_schnauzer": 2.0,
            "english_bulldog": 1.8,
            "shih_tzu": 1.8,
            "yorkshire_terrier": 1.5,
            "lhasa_apso": 1.5,
            "bichon_frise": 1.5,
            "pug": 1.3,
        },
    },
    # ---- 21b. Bacterial Cystitis / UTI (2026-08 round-10 sweep: the most
    # common canine urinary presentation had no legacy entry — pollakiuria
    # complaints ranked only PU/PD diseases and urolithiasis. ISCAID 2019;
    # Ling 1984: ~14% lifetime incidence, females >> males) ----
    {
        "id": "urinary_tract_infection",
        "prevalence_tier": "very_common",
        "name_ja": "細菌性膀胱炎（尿路感染症）",
        "name_en": "Bacterial Cystitis (UTI)",
        "description_ja": "細菌が膀胱に感染して起こる炎症です。頻尿・排尿時のいきみ・血尿が典型的で、雌犬に多発します。抗菌薬治療の前に尿培養・感受性試験が推奨されます（ISCAID 2019）。",
        "description_en": "Bacterial infection of the bladder causing inflammation. Pollakiuria, stranguria and hematuria are typical; far more common in females. Urine culture and susceptibility testing are recommended before antimicrobials (ISCAID 2019).",
        "symptoms": [
            "frequent_urination",
            "straining_to_urinate",
            "blood_in_urine",
            "incontinence",
            "excessive_licking",
            "genital_licking",
            "cloudy_urine",
        ],
        "severity": "low",
        "recommended_tests": ["urinalysis", "urine_culture", "ultrasound"],
        "breed_risks": {},
    },
    # ---- 22. Dilated Cardiomyopathy (DCM) ----
    {
        "id": "dcm",
        "prevalence_tier": "common",
        "name_ja": "拡張型心筋症",
        "name_en": "Dilated Cardiomyopathy (DCM)",
        "description_ja": "心筋が薄くなり心室が拡張する心疾患です。心臓のポンプ機能が低下し、鬱血性心不全に至ることがあります。",
        "description_en": "A heart disease where the heart muscle thins and ventricles enlarge. Leads to decreased pumping ability and may progress to congestive heart failure.",
        "symptoms": [
            "exercise_intolerance",
            "coughing",
            "lethargy",
            "fainting",
            "rapid_breathing",
            "loss_of_appetite",
            "bloating",
            "cyanosis",
            "ascites",
        ],
        "severity": "high",
        "recommended_tests": [
            "echocardiogram",
            "ecg",
            "xray",
            "cbc",
            "blood_chemistry",
        ],
        "breed_risks": {
            "doberman": 2.5,
            "great_dane": 2.0,
            "irish_wolfhound": 2.0,
            "boxer": 2.0,
            "scottish_deerhound": 1.8,
            "newfoundland": 1.8,
            "cocker_spaniel": 1.5,
            "dalmatian": 1.5,
            "saint_bernard": 1.5,
        },
    },
    # ---- 23. Mitral Valve Disease ----
    {
        "id": "mitral_valve_disease",
        # very_common: MMVD is the most common acquired canine cardiac disease
        # (~75% of cardiac cases; Keene 2019 ACVIM consensus), and Japan's
        # small-breed-dominant population (Chihuahua/CKCS/toy breeds) puts it
        # among the most frequent presentations in practice. It was tiered
        # "common" — the same as tracheal collapse — so cough + exercise
        # intolerance complaints ranked airway disease above it.
        "prevalence_tier": "very_common",
        "name_ja": "僧帽弁閉鎖不全症",
        "name_en": "Myxomatous Mitral Valve Disease (MMVD)",
        "description_ja": "犬で最も多い後天性心疾患です。僧帽弁の変性により弁が閉鎖不全となり、血液の逆流が生じます。",
        "description_en": "The most common acquired heart disease in dogs. Degeneration of the mitral valve causes incomplete closure and blood regurgitation.",
        "symptoms": [
            "coughing",
            "exercise_intolerance",
            "rapid_breathing",
            "labored_breathing",
            "fainting",
            "lethargy",
            "cyanosis",
        ],
        "severity": "moderate",
        "recommended_tests": ["echocardiogram", "ecg", "xray"],
        "breed_risks": {
            "cavalier_king_charles": 2.5,
            "dachshund": 1.5,
            "chihuahua": 1.5,
            "poodle": 1.5,
            "maltese": 1.3,
            "yorkshire_terrier": 1.3,
            "cocker_spaniel": 1.3,
            "pomeranian": 1.3,
            "shih_tzu": 1.3,
            "whippet": 1.2,
        },
    },
    # ---- 24. Patent Ductus Arteriosus (PDA) ----
    {
        "id": "pda",
        "prevalence_tier": "uncommon",
        "name_ja": "動脈管開存症",
        "name_en": "Patent Ductus Arteriosus (PDA)",
        "description_ja": "出生後に閉鎖すべき動脈管が開存し続ける先天性心疾患です。早期の外科的閉鎖により予後は良好です。",
        "description_en": "A congenital heart defect where the ductus arteriosus fails to close after birth. Early surgical closure provides an excellent prognosis.",
        "symptoms": [
            "exercise_intolerance",
            "coughing",
            "rapid_breathing",
            "fainting",
            "lethargy",
            "labored_breathing",
        ],
        "severity": "moderate",
        "recommended_tests": ["echocardiogram", "ecg", "xray"],
        "breed_risks": {
            "maltese": 2.0,
            "poodle": 2.0,
            "pomeranian": 1.8,
            "shetland_sheepdog": 1.8,
            "german_shepherd": 1.5,
            "cocker_spaniel": 1.5,
            "chihuahua": 1.5,
        },
    },
    # ---- 25. Cataracts ----
    {
        "id": "cataracts",
        "prevalence_tier": "common",
        "name_ja": "白内障",
        "name_en": "Cataracts",
        "description_ja": "水晶体が白濁し視力が低下する疾患です。遺伝性、老齢性、糖尿病性など原因は様々です。",
        "description_en": "A condition where the lens of the eye becomes cloudy, leading to decreased vision. Causes include hereditary, age-related, and diabetic factors.",
        "symptoms": ["cloudiness_in_eyes", "squinting", "eye_discharge", "vision_loss"],
        "severity": "moderate",
        "recommended_tests": ["cerf_exam"],
        "breed_risks": {
            "boston_terrier": 2.0,
            "cocker_spaniel": 2.0,
            "poodle": 1.8,
            "siberian_husky": 1.8,
            "golden_retriever": 1.5,
            "labrador_retriever": 1.5,
            "bichon_frise": 1.5,
            "miniature_schnauzer": 1.5,
            "yorkshire_terrier": 1.3,
            "italian_greyhound": 1.3,
        },
    },
    # ---- 26. Glaucoma ----
    {
        "id": "glaucoma",
        "prevalence_tier": "common",
        "name_ja": "緑内障",
        "name_en": "Glaucoma",
        "description_ja": "眼圧の上昇により視神経が障害される疾患です。急性発作は非常に痛く、数時間で不可逆的な視力喪失を起こす緊急疾患です。",
        "description_en": "A condition where elevated intraocular pressure damages the optic nerve. Acute episodes are extremely painful and can cause irreversible vision loss within hours.",
        "symptoms": [
            "redness_in_eyes",
            "cloudiness_in_eyes",
            "squinting",
            "eye_swelling",
            "lethargy",
            "vision_loss",
            "pain",
            # 牛眼（buphthalmos — 慢性緑内障の眼球拡大）は飼い主には
            # 「目が大きく/飛び出して見える」（2026-10 第73弾）
            "eye_bulging",
        ],
        "severity": "moderate",
        "recommended_tests": ["tonometry", "cerf_exam"],
        "breed_risks": {
            "cocker_spaniel": 2.5,
            "beagle": 2.0,
            "basset_hound": 2.0,
            "shar_pei": 1.8,
            "shiba_inu": 1.5,
            "siberian_husky": 1.5,
            "chow_chow": 1.5,
            "great_dane": 1.3,
            "dalmatian": 1.3,
        },
    },
    # ---- 27. Progressive Retinal Atrophy (PRA) ----
    {
        "id": "pra",
        "prevalence_tier": "uncommon",
        "name_ja": "進行性網膜萎縮症",
        "name_en": "Progressive Retinal Atrophy (PRA)",
        "description_ja": "網膜の光受容細胞が進行性に変性・消失する遺伝性の眼疾患です。夜盲症から始まり、最終的に失明に至ります。",
        "description_en": "A hereditary eye disease where retinal photoreceptor cells progressively degenerate. Begins with night blindness and eventually leads to total blindness.",
        "symptoms": [
            "cloudiness_in_eyes",
            "squinting",
            "disorientation",
            "anxiety",
            "vision_loss",
        ],
        "severity": "moderate",
        "recommended_tests": ["cerf_exam", "genetic_testing"],
        "breed_risks": {
            "cocker_spaniel": 2.0,
            "labrador_retriever": 2.0,
            "irish_setter": 2.0,
            "golden_retriever": 1.8,
            "miniature_schnauzer": 1.5,
            "dachshund": 1.5,
            "poodle": 1.5,
            "italian_greyhound": 1.3,
        },
    },
    # ---- 28. Cherry Eye ----
    {
        "id": "cherry_eye",
        "prevalence_tier": "common",
        "name_ja": "チェリーアイ（第三眼瞼腺逸脱）",
        "name_en": "Cherry Eye (Prolapsed Third Eyelid Gland)",
        "description_ja": "第三眼瞼の涙腺が突出する疾患です。赤いさくらんぼ状の腫れが目の内側に現れます。外科的整復が推奨されます。",
        "description_en": "A condition where the tear gland of the third eyelid prolapses, appearing as a red cherry-like swelling at the inner eye. Surgical repositioning is recommended.",
        "symptoms": [
            "eye_swelling",
            "redness_in_eyes",
            "eye_discharge",
            "squinting",
        ],
        "severity": "low",
        "recommended_tests": ["cerf_exam"],
        "breed_risks": {
            "english_bulldog": 2.5,
            "french_bulldog": 2.0,
            "cocker_spaniel": 2.0,
            "beagle": 1.8,
            "bloodhound": 1.8,
            "shar_pei": 1.5,
            "lhasa_apso": 1.5,
            "shih_tzu": 1.5,
            "boston_terrier": 1.5,
        },
    },
    # ---- 12b. Otitis Externa ----
    # The most common canine ear disease and one of the most common reasons
    # for a vet visit overall (very_common in every practice survey), yet the
    # legacy database had neither the disease nor any ear vocabulary.
    {
        "id": "otitis_externa",
        "prevalence_tier": "very_common",
        "name_ja": "外耳炎",
        "name_en": "Otitis Externa",
        "description_ja": "外耳道の炎症。アレルギー（アトピー・食物）を基礎に、マラセチアや細菌の二次増殖で悪化します。頭を振る・耳を掻く・耳垢増加・悪臭が典型的な症状です。",
        "description_en": "Inflammation of the external ear canal, usually secondary to allergic skin disease with Malassezia or bacterial overgrowth. Head shaking, ear scratching, discharge and odor are the classic presenting signs.",
        "symptoms": [
            "ear_scratching",
            "head_shaking",
            "ear_discharge",
            "ear_odor",
            "itching",
        ],
        "severity": "low",
        "recommended_tests": ["ear_cytology", "otoscopy"],
        "breed_risks": {
            "cocker_spaniel": 2.5,
            "labrador_retriever": 1.5,
            "golden_retriever": 1.5,
            "french_bulldog": 1.4,
            "shih_tzu": 1.4,
        },
    },
    # ---- 12b1b. Otitis Media/Interna ----
    # 2026-09 round 32: the legacy DB had no middle/inner-ear entry, so the
    # classic "ear signs + head tilt" complaint routed exclusively to rare
    # intracranial diseases (syringomyelia/pug encephalitis/cerebellar
    # ataxia). Otitis media/interna — usually an extension of chronic otitis
    # externa through the tympanum — is the everyday cause of that
    # combination (Gotthelf, Small Animal Ear Diseases 2nd ed; Ettinger 8th
    # ed). Peripheral vestibular signs (head tilt toward the lesion,
    # horizontal nystagmus) with concurrent ear discharge/odor are the
    # textbook presentation.
    {
        "id": "otitis_media_interna",
        "prevalence_tier": "common",
        "name_ja": "中耳炎・内耳炎",
        # EN名は dog モジュールの "Inner Ear Infection (Otitis Interna)" と完全一致 —
        # チャット候補カード「疾患DBで詳細を開く」ピボットが検索フィルタ＋
        # base-name 完全一致で正しい行に着地する（第28弾の設計原則）
        "name_en": "Inner Ear Infection (Otitis Interna)",
        "description_ja": "中耳・内耳の感染・炎症。多くは慢性外耳炎が鼓膜を越えて波及したもの。頭部傾斜（病変側へ）・眼振・平衡障害などの末梢前庭症状に、耳を振る・耳垢・悪臭などの外耳症状を伴うのが典型です。治療は全身抗菌薬（培養感受性に基づく4-6週）＋基礎の外耳炎・アレルギー管理。重度・再発例は鼓室胞切開の適応（Gotthelf; Ettinger 8th ed）。",
        "description_en": "Infection/inflammation of the middle and inner ear, usually an extension of chronic otitis externa through the tympanic membrane. Peripheral vestibular signs (head tilt toward the lesion, nystagmus, imbalance) combined with external-ear signs (head shaking, discharge, odor) are the classic presentation. Treatment is 4-6 weeks of culture-based systemic antimicrobials plus management of the underlying otitis externa/allergy; bulla osteotomy for severe or refractory cases (Gotthelf; Ettinger 8th ed).",
        "symptoms": [
            "head_tilting",
            "head_shaking",
            "ear_scratching",
            "ear_discharge",
            "ear_odor",
            "disorientation",
            "facial_droop",
        ],
        "severity": "moderate",
        "recommended_tests": ["otoscopy", "ear_cytology", "skull_radiography_ct"],
        "breed_risks": {
            "cocker_spaniel": 2.5,
            "french_bulldog": 1.5,
            "shih_tzu": 1.4,
        },
    },
    # ---- 12b1c. Idiopathic (Geriatric) Vestibular Disease ----
    # 2026-09 round 32: idiopathic "old dog" vestibular disease is the most
    # common peripheral vestibular disorder of dogs (Rossmeisl, Vet Clin
    # North Am 2010; Ettinger 8th ed) — the acute head tilt/rolling senior
    # dog that recovers in days — yet the legacy DB routed every head-tilt
    # complaint to rare intracranial disease. Owners typically fear a
    # "stroke"; the benign course and supportive-care message is exactly
    # what the ddx should surface first for a senior acute presentation.
    {
        "id": "vestibular_disease",
        "prevalence_tier": "common",
        # 名称は dog モジュールのエントリと完全一致（疾患DBピボットの着地保証）
        "name_ja": "特発性前庭疾患（老犬前庭症候群）",
        "name_en": "Idiopathic Vestibular Disease (Old Dog Vestibular)",
        "description_ja": "高齢犬に突然発症する末梢前庭障害。犬の末梢前庭疾患で最も多く、急な頭部傾斜・眼振・旋回・転倒・めまいによる嘔吐が典型（「脳卒中では」と心配されがちな症候群）。原因不明で、意識・四肢の固有位置感覚は正常。多くは72時間以内に改善が始まり数日〜数週で自然回復します。治療は支持療法（制吐薬・転倒防止・介助給餌）のみ。改善しない場合や他の神経症状を伴う場合は中枢性疾患・中耳炎の精査を（Rossmeisl 2010; Ettinger 8th ed）。",
        "description_en": "Acute-onset peripheral vestibular dysfunction of older dogs — the most common peripheral vestibular disorder in dogs. Sudden head tilt, nystagmus, circling/falling and vertigo-induced vomiting are classic; owners often fear a stroke. Mentation and proprioception are normal, improvement typically begins within 72 hours, and most dogs recover over days to weeks with supportive care only (antiemetics, fall protection, assisted feeding). Failure to improve or additional neurologic deficits warrants workup for central disease or otitis media/interna (Rossmeisl 2010; Ettinger 8th ed).",
        "symptoms": [
            "ataxia",
            "head_tilting",
            "circling",
            "disorientation",
            "vomiting",
        ],
        "severity": "moderate",
        "recommended_tests": ["neurological_exam", "otoscopy"],
        "breed_risks": {},
    },
    # ---- 12b2. Aural Hematoma ----
    # A very frequent sequela of otitis externa / head shaking, yet the legacy
    # database had no pinna-swelling vocabulary — the classic "耳が腫れて
    # ぷよぷよしている" complaint extracted only head_shaking and ranked plain
    # otitis alone. The fluctuant pinna swelling IS the presenting sign
    # (Ettinger 8th ed; MacPhail, Vet Clin North Am 2016).
    {
        "id": "aural_hematoma",
        "prevalence_tier": "common",
        "name_ja": "耳血腫（耳介血腫）",
        "name_en": "Aural Hematoma",
        "description_ja": "耳介の軟骨と皮膚の間に血液が貯留し、耳がぷよぷよと腫れる疾患。多くは外耳炎やアレルギーによる激しい頭振り・耳掻きが誘因です。穿刺排液だけでは再発が多く、外科的処置と基礎にある外耳炎の治療が重要です。",
        "description_en": "Blood accumulation between the auricular cartilage and skin producing a fluctuant pinna swelling, usually triggered by violent head shaking or scratching from otitis externa or allergic ear disease. Drainage alone often recurs; definitive surgery plus treatment of the underlying otitis is key.",
        "symptoms": [
            "ear_swelling",
            "head_shaking",
            "ear_scratching",
        ],
        "severity": "low",
        "recommended_tests": ["otoscopy", "ear_cytology", "fine_needle_aspirate"],
        "breed_risks": {
            "labrador_retriever": 1.6,
            "golden_retriever": 1.6,
            "cocker_spaniel": 1.5,
            "french_bulldog": 1.3,
        },
    },
    # ---- 12b3. Keratoconjunctivitis Sicca (KCS / Dry Eye) ----
    # Common canine ophthalmic disease (~1% prevalence, much higher in
    # predisposed breeds — Ollivier 2004; Gelatt Veterinary Ophthalmology 6th
    # ed), yet the legacy database had no dry-eye vocabulary and no KCS entry,
    # so "目やにがベタベタ多い 目が乾いている" ranked eyelid conformation
    # diseases instead.
    {
        "id": "kcs",
        "prevalence_tier": "common",
        "name_ja": "乾性角結膜炎（KCS・ドライアイ）",
        "name_en": "Keratoconjunctivitis Sicca (KCS / Dry Eye)",
        "description_ja": "涙液の水性成分が減少し角膜・結膜が乾燥する疾患。大部分は免疫介在性の涙腺炎が原因です。ベタベタした粘液性の目やに、結膜充血、光をまぶしがる、進行すると角膜の色素沈着・潰瘍を起こします。シルマー涙液試験で診断し、シクロスポリン点眼が第一選択です。",
        "description_en": "Deficiency of the aqueous tear film drying the cornea and conjunctiva, most often from immune-mediated lacrimal adenitis. Tacky mucoid discharge, conjunctival hyperemia and blepharospasm progress to corneal pigmentation and ulceration. Diagnosed by Schirmer tear test; topical cyclosporine is first-line.",
        "symptoms": [
            "eye_discharge",
            "dry_eye",
            "redness_in_eyes",
            "squinting",
        ],
        "severity": "moderate",
        "recommended_tests": ["schirmer_tear_test", "fluorescein_stain", "ophthalmic_exam"],
        "breed_risks": {
            "shih_tzu": 2.5,
            "pug": 2.3,
            "english_bulldog": 2.2,
            "cocker_spaniel": 2.0,
            "west_highland_white_terrier": 2.0,
            "cavalier_king_charles": 1.8,
        },
    },
    # ---- 12b4. Conjunctivitis ----
    # The most common canine ocular complaint in primary practice (allergic,
    # bacterial, irritant, or secondary to KCS/eyelid disease — Maggs,
    # Slatter's Fundamentals of Veterinary Ophthalmology 6th ed), yet the
    # legacy database had no conjunctivitis entry, so the classic
    # "目やにがひどくて目が開かない" complaint ranked eyelid-conformation
    # diseases and lens luxation instead of the bread-and-butter diagnosis.
    {
        "id": "conjunctivitis",
        "prevalence_tier": "very_common",
        "name_ja": "結膜炎",
        "name_en": "Conjunctivitis",
        "description_ja": "結膜の炎症で、犬の眼科主訴として最も頻度の高い疾患。アレルギー性・細菌性・刺激性のほか、ドライアイ（KCS）や眼瞼疾患に続発します。目やに・結膜充血・まぶたの腫れ・目をショボショボさせる（羞明）が典型徴候。フルオレセイン染色で角膜潰瘍を除外し、シルマー涙液試験でKCSを除外することが重要です。原因に応じて抗菌点眼・抗炎症点眼で治療します。",
        "description_en": "Inflammation of the conjunctiva — the most common canine ocular presenting complaint. Allergic, bacterial or irritant, or secondary to KCS and eyelid disease. Discharge, conjunctival hyperemia, lid swelling and blepharospasm are typical. Always exclude corneal ulceration (fluorescein) and KCS (Schirmer test); treat with topical antimicrobials/anti-inflammatories per cause.",
        "symptoms": [
            "eye_discharge",
            "redness_in_eyes",
            "eye_swelling",
            "squinting",
            "itching",
        ],
        "severity": "low",
        "recommended_tests": ["ophthalmic_exam", "fluorescein_stain", "schirmer_tear_test"],
        "breed_risks": {},
    },
    # ---- 12c. Periodontal Disease ----
    # The most prevalent disease in dogs overall (80-90% of dogs over 3 years
    # have some degree of periodontal disease — AAHA Dental Care Guidelines
    # 2019; WSAVA Global Dental Guidelines, Niemiec 2020), yet the legacy
    # database had no dental entry and no halitosis vocabulary, so the classic
    # "口臭がひどい よだれ 食べにくそう" complaint ranked GDV/epilepsy first.
    {
        "id": "periodontal_disease",
        "prevalence_tier": "very_common",
        "name_ja": "歯周病",
        "name_en": "Periodontal Disease",
        "description_ja": "歯垢中の細菌により歯肉炎から歯周炎へ進行する、犬で最も有病率の高い疾患。口臭・よだれ・食べにくさ・歯のぐらつきが典型徴候で、進行すると歯槽骨吸収や内臓（心・腎・肝）への影響も報告されています。小型犬・短頭種で特にリスクが高くなります。",
        "description_en": "Progression from plaque-induced gingivitis to periodontitis — the most prevalent disease in dogs. Halitosis, drooling, difficulty eating and loose teeth are the classic signs; advanced disease causes alveolar bone loss and has documented systemic (cardiac, renal, hepatic) associations. Small and brachycephalic breeds are at highest risk.",
        "symptoms": [
            "bad_breath",
            "excessive_drooling",
            "difficulty_eating",
            "loss_of_appetite",
        ],
        "severity": "low",
        "recommended_tests": ["oral_exam", "dental_radiography"],
        "breed_risks": {
            "toy_poodle": 2.0,
            "chihuahua": 2.0,
            "yorkshire_terrier": 2.0,
            "dachshund": 1.8,
            "miniature_schnauzer": 1.5,
        },
    },
    # ---- 12c2. Tooth Root (Carnassial) Abscess ----
    # The classic cause of an acute suborbital swelling with a draining
    # purulent tract below the eye in dogs (maxillary 4th premolar root
    # abscess — Niemiec, BSAVA Dental Manual). The legacy DB had no entry, so
    # the「顔の片側が腫れて目の下から膿」complaint ranked eyelid diseases and
    # urticaria instead of the dental emergency it almost always is.
    {
        "id": "tooth_root_abscess",
        "prevalence_tier": "common",
        "name_ja": "歯根膿瘍（眼下膿瘍）",
        "name_en": "Tooth Abscess",
        "description_ja": "上顎第4前臼歯（裂肉歯）などの歯根の感染により、目の下（眼窩下）が急に腫れ、進行すると皮膚が破れて膿が出る疾患。硬いものを噛む習慣や歯の破折・重度歯周病が背景にあることが多く、確定には歯科X線が必要です。治療は原因歯の抜歯（または歯内治療）と抗菌薬で、切開排膿だけでは必ず再発します。",
        "description_en": "Infection of a tooth root — classically the maxillary 4th premolar (carnassial) — producing an acute suborbital swelling that may rupture and drain pus below the eye. Tooth fracture from chewing hard objects and advanced periodontal disease are the usual causes; dental radiography confirms. Treatment is extraction (or root canal) of the affected tooth plus antibiotics — lancing alone always recurs.",
        "symptoms": [
            "facial_swelling",
            "eye_discharge",
            "bad_breath",
            "difficulty_eating",
            "loss_of_appetite",
        ],
        "severity": "moderate",
        "recommended_tests": ["oral_exam", "dental_radiography"],
        "breed_risks": {},
    },
    # ---- 12d. Anal Sac Disease ----
    # One of the most common canine presentations in general practice (annual
    # prevalence ~4.4%, O'Neill 2021 VetCompass), yet the legacy database had
    # no entry and no scooting vocabulary, so the pathognomonic "おしりを地面に
    # こすりつける" complaint extracted nothing at all.
    {
        "id": "anal_sac_disease",
        "prevalence_tier": "very_common",
        "name_ja": "肛門嚢疾患（肛門腺の詰まり・炎症）",
        "name_en": "Anal Sac Disease (Impaction / Sacculitis)",
        "description_ja": "肛門嚢の分泌物うっ滞・炎症・膿瘍。おしりを地面にこすりつける（スクーティング）、肛門周囲を執拗に舐める、急に座り込むなどが典型徴候です。小型犬で特に多く、膿瘍化すると肛門横が腫れて破裂することもあります。",
        "description_en": "Impaction, inflammation or abscessation of the anal sacs. Scooting (dragging the rear on the ground), persistent licking of the perianal area and sudden sitting are the classic signs. Small breeds are predisposed; abscessed sacs may swell and rupture beside the anus.",
        "symptoms": [
            "scooting",
            "excessive_licking",
        ],
        "severity": "low",
        "recommended_tests": ["rectal_exam"],
        "breed_risks": {
            "chihuahua": 1.6,
            "shih_tzu": 1.5,
            "toy_poodle": 1.5,
            "cavalier_king_charles_spaniel": 1.5,
        },
    },
    # ---- 12d1b. Interdigital Furunculosis (Pododermatitis) ----
    # One of the most common canine dermatology presentations (deep pyoderma
    # of the interdigital webs — Muller & Kirk 7th ed), yet the legacy
    # database had no paw-localised entry, so「肉球の間が赤く腫れて」resolved
    # only to generic itching and ranked demodicosis/otitis instead.
    {
        "id": "interdigital_furunculosis",
        "prevalence_tier": "common",
        # name matches the dog module entry (Interdigital Cyst (Furuncle) /
        # 趾間嚢胞) so the chat card's「疾患DBで詳細を開く」pivot lands exactly
        "name_ja": "趾間嚢胞・趾間皮膚炎（指間炎）",
        "name_en": "Interdigital Cyst (Interdigital Furunculosis)",
        "description_ja": "指の間・肉球の間の発赤・腫脹・結節（いわゆる指間炎）。短い剛毛の外傷性埋入による毛包破裂と角化物への異物反応が本態で、アトピー・ニキビダニ症・体型（短頭種の趾間荷重）などの基礎要因が関与します。診断は細胞診と深部掻爬（ニキビダニ除外）、再発例は培養感受性試験。治療はクロルヘキシジン等の局所消毒・浸漬に加え、深在性膿皮症として培養に基づく全身抗菌薬を4-6週以上、基礎疾患（アレルギー）の管理を並行します（Muller & Kirk 7th ed）。",
        "description_en": "Erythema, swelling and nodules of the interdigital webs (so-called interdigital cysts). The lesion is a traumatic follicular rupture with a foreign-body reaction to embedded keratin; atopy, demodicosis and conformation (weight-bearing on the webs in bulldog-type breeds) are common underlying drivers. Work-up: cytology and deep skin scrapes (rule out Demodex), culture for recurrent lesions. Treat as a deep pyoderma — topical chlorhexidine soaks plus culture-guided systemic antimicrobials for 4-6+ weeks — while managing the underlying allergy (Muller & Kirk 7th ed).",
        "symptoms": [
            "paw_redness",
            "excessive_licking",
            "itching",
            "limping",
        ],
        "severity": "low",
        "recommended_tests": ["skin_scraping", "cytology", "culture"],
        "breed_risks": {
            "english_bulldog": 2.0,
            "french_bulldog": 1.8,
            "labrador_retriever": 1.6,
            "german_shepherd": 1.5,
            "shar_pei": 1.5,
        },
    },
    # ---- 12d1b2. Flea Allergy Dermatitis ----
    # 2026-10 第70弾: 犬で最多の皮膚疾患の一つ（Muller & Kirk 7th ed; Hensel 2015
    # ICADA）なのにレガシーチャットDBにエントリもノミ語彙も無く、「しっぽの付け根の
    # 毛が抜けてかさぶた」が毛包虫症・膿皮症に誘導されていた。ノミ/尾根部病変の
    # 主訴でゲート（素の掻痒・脱毛はアトピー/膿皮症の順序を維持）。
    {
        "id": "flea_allergy_dermatitis",
        "prevalence_tier": "very_common",
        # name matches the dog module entry (Flea Allergy Dermatitis /
        # ノミアレルギー性皮膚炎) so the chat card's DB pivot lands exactly
        "name_ja": "ノミアレルギー性皮膚炎",
        "name_en": "Flea Allergy Dermatitis",
        "description_ja": "ノミ唾液抗原に対する過敏反応による掻痒性皮膚炎。腰背部〜尾根部・大腿尾側に好発する丘疹・痂皮・脱毛が特徴的な分布で、少数のノミ刺咬でも発症するため成虫が見つからないことも多い（ノミ糞を湿った白紙で確認）。治療は同居動物全頭への速効性イソキサゾリン系等による継続的なノミ駆除と環境対策（成虫は全体の約5%）を中心に、短期のステロイドまたはオクラシチニブで掻痒を制御し、二次性膿皮症を併発していれば抗菌療法を行う（Muller & Kirk 7th ed; Bruet 2012; ESCCAP）。",
        "description_en": "Pruritic dermatitis from hypersensitivity to flea salivary antigens. Papules, crusts and alopecia concentrate over the dorsal lumbosacral area, tail base and caudal thighs; a few bites suffice, so adult fleas are often not found (check flea dirt on damp white paper). Treatment centres on continuous, fast-kill flea control (e.g. isoxazolines) for every in-contact animal plus environmental control (adults are ~5% of the population), short-course glucocorticoids or oclacitinib for itch, and antimicrobials for secondary pyoderma (Muller & Kirk 7th ed; Bruet 2012; ESCCAP).",
        "symptoms": [
            "flea_signs",
        ],
        "severity": "low",
        "recommended_tests": ["cytology", "skin_scraping"],
        "breed_risks": {},
    },
    # ---- 12d1c. Malassezia Dermatitis ----
    # 2026-10 round-42 audit:「皮膚がベタベタして臭いです」extracted nothing and
    # the legacy DB had no yeast-dermatitis entry, although Malassezia
    # dermatitis is one of the most common canine dermatoses (greasy,
    # malodorous, pruritic skin in skin folds/ventrum/paws — Bond et al.,
    # Vet Dermatol 2020 consensus; Muller & Kirk 7th ed). Gated on the
    # greasy/odor sign so bare itching keeps the atopy/pyoderma ordering.
    {
        "id": "malassezia_dermatitis",
        "prevalence_tier": "very_common",
        # name matches the dog module entry (Malassezia Dermatitis /
        # マラセチア皮膚炎) so the chat card's DB pivot lands exactly
        "name_ja": "マラセチア皮膚炎",
        "name_en": "Malassezia Dermatitis",
        "description_ja": "常在酵母 Malassezia pachydermatis の過剰増殖による皮膚炎。脂っぽくベタつく皮膚・独特の酸っぱい体臭・掻痒・色素沈着/苔癬化が特徴で、皺部・腹部・指間・外耳道に好発します。多くはアトピー・食物アレルギー・内分泌疾患（甲状腺機能低下症・クッシング）に続発するため基礎疾患の評価が必須。診断はテープ/押捺細胞診（酵母の確認）、治療はクロルヘキシジン2-4%＋ミコナゾール2%シャンプー週2-3回、広範・重度例はイトラコナゾール5 mg/kg PO q24h（またはパルス投与）を併用します（Bond 2020 Vet Dermatol 国際コンセンサス）。",
        "description_en": "Dermatitis from overgrowth of the commensal yeast Malassezia pachydermatis: greasy skin, a characteristic rancid odor, pruritus and hyperpigmentation/lichenification in skin folds, ventrum, interdigital skin and ear canals. Usually secondary to atopy, food allergy or endocrinopathy (hypothyroidism, Cushing's), which must be worked up. Diagnose by tape-strip/impression cytology; treat with chlorhexidine 2-4% + miconazole 2% shampoo 2-3x weekly, adding itraconazole 5 mg/kg PO q24h (or pulse) for extensive disease (Bond et al. 2020 Vet Dermatol consensus).",
        "symptoms": [
            "greasy_skin",
        ],
        "severity": "low",
        "recommended_tests": ["cytology", "skin_scraping"],
        "breed_risks": {
            "west_highland_white_terrier": 2.5,
            "basset_hound": 2.0,
            "shih_tzu": 1.8,
            "cocker_spaniel": 1.8,
            "english_bulldog": 1.5,
        },
    },
    # ---- 12d1b. Immune-Mediated Polyarthritis (2026-10 第67弾) ----
    # 「発熱+関節を痛がって歩かない」は犬の多発性関節炎の古典像で、IMPA は
    # 犬の発熱を伴う跛行の主要な原因（Stull 2008 JVIM; Ettinger 8th ed）だが
    # レガシーDBにエントリが無く整形外科疾患のみが並んでいた。発熱との
    # ペアでゲート（素の跛行主訴は整形外科ddx firstを維持）。
    {
        "id": "immune_mediated_polyarthritis",
        "prevalence_tier": "uncommon",
        "name_ja": "免疫介在性多発性関節炎（IMPA）",
        "name_en": "Immune-Mediated Polyarthritis (IMPA)",
        "description_ja": "免疫複合体の関節沈着による非びらん性（多くは特発性I型）の多発性関節炎。周期的な発熱・元気消失・複数関節の疼痛と腫脹・こわばった歩様・歩行拒否が典型で、関節腫脹が目立たない例も多く「不明熱」の重要な鑑別です。診断は複数関節の関節液細胞診（非変性好中球の増加）が確定的で、感染性関節炎・ダニ媒介性疾患（アナプラズマ/エーリキア/ライム）・薬物反応（サルファ剤）・SLE を除外します。治療は免疫抑制量プレドニゾロン 2 mg/kg/日から漸減、難治例はシクロスポリン/レフルノミド/アザチオプリンを併用し、再発監視に関節液再検査を用います（Stull 2008 JVIM; Johnson & Mackin 2012）。",
        "description_en": "Non-erosive (mostly idiopathic type I) polyarthritis from immune-complex deposition. Cyclic fever, lethargy, pain and effusion in several joints, a stilted gait and reluctance to walk are typical — joint swelling is often subtle, so IMPA is a key cause of fever of unknown origin. Multi-joint synovial fluid cytology (increased non-degenerate neutrophils) is diagnostic after excluding septic arthritis, tick-borne disease (Anaplasma/Ehrlichia/Lyme), drug reactions (sulfonamides) and SLE. Treat with immunosuppressive prednisolone 2 mg/kg/day tapered over months, adding ciclosporin/leflunomide/azathioprine for refractory cases, and monitor relapse by repeat arthrocentesis (Stull 2008 JVIM; Johnson & Mackin 2012).",
        "symptoms": [
            "joint_swelling",
            "fever",
            "stiffness",
        ],
        "severity": "moderate",
        "recommended_tests": ["arthrocentesis", "cbc", "biochemistry", "tick_borne_serology"],
        "breed_risks": {
            "akita": 2.0,
            "german_shorthaired_pointer": 1.8,
            "boxer": 1.5,
        },
    },
    # ---- 12d2. Mammary Tumor ----
    # The most common tumor of intact bitches (Sorenmo, Withrow & MacEwen 6th
    # ed), yet the legacy database had no entry and no mammary vocabulary, so
    # the "乳腺にしこり" complaint resolved only to generic lumps_bumps.
    {
        "id": "mammary_tumor",
        "prevalence_tier": "very_common",
        "name_ja": "乳腺腫瘍",
        "name_en": "Mammary Tumor",
        "description_ja": "未避妊（または成熟後に避妊した）雌犬で最も多い腫瘍で、約50%が悪性。乳腺のしこり・腫大が典型で、後方（第4-5）乳腺に好発します。治療の原則は早期の外科的切除＋病理検査で、腫瘍径が予後と強く相関します（3cm未満で予後良好）。初回発情前の避妊で生涯リスクは約0.5%まで低下します（Schneider 1969）。",
        "description_en": "The most common tumor of intact bitches; roughly half are malignant. Presents as palpable mammary masses, most often in the caudal (4th-5th) glands. Early surgical excision with histopathology is the standard of care — tumor size strongly predicts prognosis (<3 cm favorable). Spaying before the first estrus reduces lifetime risk to about 0.5% (Schneider 1969).",
        "symptoms": [
            "mammary_swelling",
            "lumps_bumps",
        ],
        "severity": "high",
        "recommended_tests": ["tissue_biopsy", "xray", "ultrasound"],
        "breed_risks": {
            "toy_poodle": 1.6,
            "dachshund": 1.5,
            "yorkshire_terrier": 1.5,
            "maltese": 1.5,
        },
    },
    # ---- 12d3. Testicular Tumor (Sertoli Cell Tumor / Feminization) ----
    # Testicular tumors are the most common genital tumor of intact older
    # male dogs (cryptorchid testes at ~10x risk — Liao 2009). Sertoli cell
    # tumors secrete estrogen: bilaterally symmetric alopecia, gynecomastia
    # and a pendulous prepuce, with pancytopenia (pale gums, lethargy) from
    # estrogen myelotoxicity in advanced cases (Withrow & MacEwen 6th ed).
    # The feminization complaint previously ranked only alopecia-X/demodex.
    {
        "id": "testicular_tumor",
        "prevalence_tier": "common",
        "name_ja": "精巣腫瘍（セルトリ細胞腫・女性化症候群）",
        "name_en": "Testicular Tumor (Sertoli Cell Tumor / Feminization)",
        "description_ja": "未去勢の高齢雄犬で最も多い生殖器腫瘍。特にセルトリ細胞腫はエストロジェンを分泌し、左右対称性の脱毛、乳首・乳腺の腫大（女性化乳房）、包皮の下垂が典型徴候です。陰睾（停留精巣）ではリスクが約10倍。進行例ではエストロジェン骨髄毒性による汎血球減少（歯茎蒼白・元気消失・出血傾向）が致命的となるため、去勢手術による早期摘出が原則です。",
        "description_en": "The most common genital tumor of intact older male dogs. Sertoli cell tumors secrete estrogen, producing bilaterally symmetric alopecia, nipple/mammary enlargement (gynecomastia) and a pendulous prepuce. Cryptorchid testes carry ~10x risk. Advanced estrogen myelotoxicity causes pancytopenia (pale gums, lethargy, bleeding) and can be fatal — castration for early removal is the treatment of choice.",
        # Restricted to the defining feminization pair: pale gums/lethargy
        # (late estrogen myelotoxicity) would otherwise let this entry hijack
        # the pallor+lethargy anemia complaint from IMHA/hemangiosarcoma.
        "symptoms": [
            "mammary_swelling",
            "hair_loss",
        ],
        "severity": "high",
        "recommended_tests": ["ultrasound", "cbc", "tissue_biopsy"],
        "breed_risks": {
            "boxer": 1.5,
            "shetland_sheepdog": 1.4,
        },
    },
    # ---- 12e. Corneal Ulcer ----
    # The most common canine corneal disease (brachycephalics at up to 11x
    # risk — O'Neill 2017 VetCompass), yet the legacy database carried only
    # corneal dystrophy, so "目が赤い 目を細めている" ranked eyelid
    # conformation diseases first.
    {
        "id": "corneal_ulcer",
        "prevalence_tier": "very_common",
        "name_ja": "角膜潰瘍",
        "name_en": "Corneal Ulcer",
        "description_ja": "角膜上皮の欠損。外傷・逆さまつげ・乾性角結膜炎・短頭種の眼球突出などが原因となります。羞明（目を細める）、流涙、結膜充血が典型徴候で、フルオレセイン染色で診断します。深層潰瘍は穿孔リスクがあり緊急対応が必要です。",
        "description_en": "Loss of corneal epithelium from trauma, distichiasis, KCS or brachycephalic exposure. Blepharospasm (squinting), epiphora and conjunctival hyperemia are the classic signs; diagnosed with fluorescein staining. Deep ulcers risk perforation and are an emergency.",
        "symptoms": [
            "squinting",
            "redness_in_eyes",
            "eye_discharge",
            "cloudiness_in_eyes",
        ],
        "severity": "moderate",
        "recommended_tests": ["fluorescein_stain", "schirmer_tear_test"],
        "breed_risks": {
            "pug": 2.5,
            "french_bulldog": 2.5,
            "shih_tzu": 2.0,
            "boston_terrier": 1.8,
        },
    },
    # ---- 12f. Osteoarthritis ----
    # The most common canine orthopedic disease (~20% of dogs over 1 year,
    # Johnston 1997; 2.5% annual VetCompass prevalence, Anderson 2018), yet the
    # legacy database carried only specific primary causes (hip dysplasia,
    # CCL), so "difficulty rising + reluctance to walk" complaints in older
    # dogs had no direct match.
    {
        "id": "osteoarthritis",
        "prevalence_tier": "very_common",
        "name_ja": "変形性関節症（OA）",
        "name_en": "Osteoarthritis (Degenerative Joint Disease)",
        "description_ja": "関節軟骨の進行性変性。股関節形成不全・前十字靭帯断裂・肘関節形成不全などの続発が多く、加齢と肥満が増悪因子です。立ち上がりにくい、散歩を嫌がる、段差を避ける、休息後のこわばりが典型徴候です。",
        "description_en": "Progressive degeneration of articular cartilage, most often secondary to hip/elbow dysplasia or cruciate disease; age and obesity are aggravating factors. Difficulty rising, exercise reluctance, avoiding stairs and post-rest stiffness are the classic signs.",
        "symptoms": [
            "limping",
            "stiffness",
            "reluctance_to_move",
            "exercise_intolerance",
            "joint_swelling",
            "muscle_wasting",
        ],
        "severity": "moderate",
        "recommended_tests": ["orthopedic_exam", "xray"],
        "breed_risks": {
            "labrador_retriever": 1.8,
            "golden_retriever": 1.8,
            "german_shepherd": 1.5,
            "rottweiler": 1.5,
        },
    },
    # ---- 12g. Cognitive Dysfunction Syndrome ----
    # Present in 14.2% of dogs ≥8y (Salvin 2010) and 28% of 11-12y dogs
    # (Neilson 2001), yet the legacy database had no geriatric behavioral
    # entry, so night vocalization + circling + staring complaints ranked
    # cerebellar/hepatic diseases first.
    {
        "id": "cognitive_dysfunction",
        "prevalence_tier": "common",
        "name_ja": "認知機能不全症候群（CDS）",
        "name_en": "Cognitive Dysfunction Syndrome",
        "description_ja": "高齢犬の進行性の脳の変性疾患（ヒトのアルツハイマー病に類似）。見当識障害（ぼーっとする・壁に向かって立つ）、夜鳴き・昼夜逆転、同じ場所をぐるぐる回る、トイレの失敗（DISHA徴候）が典型です。除外診断であり、脳腫瘍・代謝疾患の鑑別が必要です。",
        "description_en": "Progressive neurodegenerative disease of aged dogs (analogous to Alzheimer's disease). Disorientation (staring, standing at walls), night vocalization with sleep-wake reversal, circling and house soiling (the DISHA signs) are typical. A diagnosis of exclusion — brain tumors and metabolic disease must be ruled out.",
        "symptoms": [
            "disorientation",
            "anxiety",
            "circling",
            "incontinence",
        ],
        "severity": "low",
        "recommended_tests": ["neurological_exam", "blood_chemistry"],
        "breed_risks": {},
    },
    # ---- Compulsive Disorder (Canine) ----
    # Tail chasing / spinning / acral licking are frequent behavioral chief
    # complaints, but the legacy chat database had no compulsive-disorder
    # entry (only CDS), so "しっぽを追いかけてかじる" extracted nothing and
    # ranked nothing behavioral. Symptom set is gated to the repetitive-
    # behavior signals themselves (like the pyometra/toxicosis gate designs)
    # so generic pruritus complaints are not hijacked (Overall, Manual of
    # Clinical Behavioral Medicine 2013; Moon-Fanelli 2011 JAVMA).
    {
        "id": "compulsive_disorder",
        "prevalence_tier": "common",
        "name_ja": "常同障害・強迫性障害（尾追い・肢端舐性）",
        "name_en": "Compulsive Disorder (Tail Chasing / Acral Licking)",
        "description_ja": "尾追い・回転・肢端の過剰な舐め・脇腹吸引など、目的なく反復される常同行動。ブルテリア（回転）、ジャーマンシェパード（尾追い）、ドーベルマン（脇腹吸引）に好発します。疼痛・皮膚炎・てんかん（精神運動発作）の除外が先で、治療は環境エンリッチメント＋行動修正＋SSRI/クロミプラミンです（Overall 2013; Moon-Fanelli 2011 JAVMA）。",
        "description_en": "Purposeless repetitive behaviors — tail chasing, spinning, acral licking, flank sucking. Breed predispositions: Bull Terrier (spinning), German Shepherd (tail chasing), Doberman (flank sucking). Rule out pain, dermatitis and psychomotor seizures first; treatment combines environmental enrichment, behavior modification and SSRIs/clomipramine (Overall 2013; Moon-Fanelli 2011 JAVMA).",
        "symptoms": [
            "tail_chasing",
            "excessive_licking",
        ],
        "severity": "low",
        "recommended_tests": ["neurological_exam", "skin_scraping"],
        "breed_risks": {
            "ブルテリア": 3.0,
            "ジャーマンシェパード": 2.5,
            "ドーベルマン": 2.5,
        },
    },
    # ---- Canine Papillomatosis / multiple wart complaints ----
    # "Many wart-like growths" is a very common owner complaint (young dogs:
    # canine papillomavirus; older dogs: sebaceous adenomas), but the legacy
    # database had no wart vocabulary or entry, so the complaint extracted
    # nothing (Muller & Kirk's Small Animal Dermatology 7th ed).
    {
        "id": "papillomatosis",
        "prevalence_tier": "common",
        "name_ja": "犬乳頭腫症（イボ・脂腺腫）",
        "name_en": "Canine Papillomatosis (Warts / Sebaceous Adenomas)",
        "description_ja": "若齢犬ではパピローマウイルスによる乳頭腫（口唇・口腔周囲に好発、多くは数ヶ月で自然消退）、高齢犬では脂腺腫（良性、体幹・眼瞼に多発）が「イボが多発する」主訴の二大原因です。急速増大・出血・潰瘍化する腫瘤は細胞診で悪性腫瘍を除外します（Muller & Kirk 7th ed）。",
        "description_en": "In young dogs, viral papillomas (lips/oral mucosa; most regress spontaneously within months). In older dogs, benign sebaceous adenomas (trunk, eyelids) are the classic cause of multiple wart-like growths. Any rapidly growing, bleeding or ulcerated mass warrants cytology to exclude malignancy (Muller & Kirk 7th ed).",
        "symptoms": [
            "wart_like_growths",
        ],
        "severity": "low",
        "recommended_tests": ["cytology", "skin_scraping"],
        "breed_risks": {},
    },
    # ---- 28b. Acute Gastroenteritis ----
    # The single most common GI presentation in general practice was absent
    # from this legacy database, so "vomiting + anorexia" chat queries ranked
    # mast cell tumor first. Dietary indiscretion / acute gastroenteritis is
    # the textbook first differential for that complaint (Ettinger 8th ed).
    {
        "id": "acute_gastroenteritis",
        "prevalence_tier": "very_common",
        "name_ja": "急性胃腸炎（食餌性・非特異性）",
        "name_en": "Acute Gastroenteritis (Dietary Indiscretion)",
        "description_ja": "食餌の急変・拾い食い・腐敗物摂取などによる胃腸粘膜の急性炎症。犬の嘔吐・下痢の最多原因で、多くは支持療法で2-3日以内に自然軽快します。",
        "description_en": "Acute inflammation of the gastric and intestinal mucosa, most often from dietary indiscretion (scavenging, abrupt diet change, spoiled food). The most common cause of canine vomiting/diarrhea; most cases resolve within 2-3 days with supportive care.",
        "symptoms": [
            "vomiting",
            "diarrhea",
            "loss_of_appetite",
            "lethargy",
            "blood_in_stool",
        ],
        "severity": "low",
        "recommended_tests": ["fecal_exam", "cbc", "blood_chemistry"],
        "breed_risks": {},
    },
    # ---- 29. Pancreatitis ----
    {
        "id": "pancreatitis",
        "prevalence_tier": "common",
        "name_ja": "膵炎",
        "name_en": "Pancreatitis (Acute / Chronic)",
        "description_ja": "膵臓の炎症で、消化酵素が膵臓自体を消化してしまう自己消化が本態です。高脂肪食や肥満が誘因となります。",
        "description_en": "Inflammation of the pancreas where digestive enzymes begin to digest the pancreas itself. High-fat diets and obesity are common triggers.",
        "symptoms": [
            "vomiting",
            "diarrhea",
            "loss_of_appetite",
            "lethargy",
            "bloating",
            "fever",
            "abdominal_pain",
        ],
        "severity": "moderate",
        "recommended_tests": ["blood_chemistry", "ultrasound", "cbc"],
        "breed_risks": {
            "miniature_schnauzer": 2.5,
            "cocker_spaniel": 1.8,
            "yorkshire_terrier": 1.5,
            "poodle": 1.3,
            "cavalier_king_charles": 1.3,
            "shetland_sheepdog": 1.3,
        },
    },
    # ---- 30. Inflammatory Bowel Disease (IBD) ----
    {
        "id": "ibd",
        "prevalence_tier": "common",
        "name_ja": "炎症性腸疾患",
        "name_en": "Inflammatory Bowel Disease (IBD)",
        "description_ja": "消化管壁に慢性的な炎症細胞浸潤を生じる疾患群です。慢性の嘔吐、下痢、体重減少を引き起こします。",
        "description_en": "A group of conditions with chronic inflammatory cell infiltration of the GI tract wall. Causes chronic vomiting, diarrhea, and weight loss.",
        "symptoms": [
            "vomiting",
            "diarrhea",
            "weight_loss",
            "loss_of_appetite",
            "blood_in_stool",
            "lethargy",
        ],
        "severity": "moderate",
        "recommended_tests": [
            "endoscopy",
            "tissue_biopsy",
            "blood_chemistry",
            "fecal_exam",
            "ultrasound",
        ],
        "breed_risks": {
            "german_shepherd": 2.0,
            "boxer": 1.8,
            "french_bulldog": 1.5,
            "irish_setter": 1.5,
            "basset_hound": 1.5,
            "rottweiler": 1.3,
            "yorkshire_terrier": 1.3,
        },
    },
    # ---- 31. Liver Disease ----
    {
        "id": "liver_disease",
        "prevalence_tier": "common",
        "name_ja": "肝臓病",
        "name_en": "Hepatopathy (Liver Disease)",
        "description_ja": "肝臓に影響する様々な疾患の総称です。肝臓は再生能力が高いため、症状が現れた時にはかなり進行していることが多いです。",
        "description_en": "A general term for various liver conditions. Due to the liver's strong regenerative capacity, symptoms often appear only at advanced stages.",
        "symptoms": [
            "jaundice",
            "vomiting",
            "loss_of_appetite",
            "weight_loss",
            "lethargy",
            "excessive_thirst",
            "bloating",
            "seizures",
            "ascites",
        ],
        "severity": "high",
        "recommended_tests": [
            "blood_chemistry",
            "bile_acids",
            "ultrasound",
            "tissue_biopsy",
            "cbc",
        ],
        "breed_risks": {
            "yorkshire_terrier": 2.0,
            "maltese": 1.8,
            "doberman": 1.5,
            "irish_wolfhound": 1.5,
            "labrador_retriever": 1.3,
            "cocker_spaniel": 1.3,
        },
    },
    # ---- 32. Hemangiosarcoma ----
    {
        "id": "hemangiosarcoma",
        "prevalence_tier": "common",
        "name_ja": "血管肉腫",
        "name_en": "Hemangiosarcoma (HSA)",
        "description_ja": "血管内皮細胞由来の悪性腫瘍です。脾臓、心臓、肝臓に好発し、突然の内出血で発見されることが多いです。",
        "description_en": "A malignant tumor originating from blood vessel endothelial cells. Commonly affects the spleen, heart, and liver, often discovered after sudden internal bleeding.",
        "symptoms": [
            "lethargy",
            "loss_of_appetite",
            "pale_gums",
            "bloating",
            "weight_loss",
            "fainting",
            "rapid_breathing",
            "ascites",
        ],
        "severity": "high",
        "recommended_tests": [
            "ultrasound",
            "cbc",
            "blood_chemistry",
            "xray",
            "fine_needle_aspirate",
        ],
        "breed_risks": {
            "german_shepherd": 2.5,
            "golden_retriever": 2.0,
            "labrador_retriever": 1.8,
            "boxer": 1.5,
            "bernese_mountain_dog": 1.5,
            "vizsla": 1.5,
            "greyhound": 1.5,
        },
    },
    # ---- 33. Lymphoma ----
    {
        "id": "lymphoma",
        "prevalence_tier": "common",
        "name_ja": "リンパ腫",
        "name_en": "Lymphoma (Lymphosarcoma)",
        "description_ja": "リンパ球の悪性腫瘍で、犬で最も多い血液系腫瘍です。リンパ節の腫大が特徴的で、化学療法に比較的良好に反応します。",
        "description_en": "A malignant tumor of lymphocytes and the most common hematopoietic cancer in dogs. Characterized by enlarged lymph nodes and relatively responsive to chemotherapy.",
        "symptoms": [
            "swollen_lymph_nodes",
            "lethargy",
            "loss_of_appetite",
            "weight_loss",
            "vomiting",
            "diarrhea",
        ],
        "severity": "high",
        "recommended_tests": [
            "fine_needle_aspirate",
            "tissue_biopsy",
            "cbc",
            "blood_chemistry",
            "ultrasound",
            "xray",
        ],
        "breed_risks": {
            "golden_retriever": 2.0,
            "boxer": 2.0,
            "bernese_mountain_dog": 1.8,
            "rottweiler": 1.5,
            "scottish_terrier": 1.5,
            "basset_hound": 1.3,
            "saint_bernard": 1.3,
            "english_bulldog": 1.2,
        },
    },
    # ---- 34. Osteosarcoma ----
    {
        "id": "osteosarcoma",
        "prevalence_tier": "uncommon",
        "name_ja": "骨肉腫",
        "name_en": "Osteosarcoma (Bone Cancer)",
        "description_ja": "骨の悪性腫瘍で、犬の原発性骨腫瘍の約85%を占めます。大型犬の四肢に好発し、早期の転移が特徴です。",
        "description_en": "A malignant bone tumor accounting for approximately 85% of primary bone tumors in dogs. Common in large breed limbs with a tendency for early metastasis.",
        "symptoms": [
            "limping",
            "joint_swelling",
            "lethargy",
            "loss_of_appetite",
            "weight_loss",
        ],
        "severity": "high",
        "recommended_tests": ["xray", "tissue_biopsy", "cbc", "blood_chemistry"],
        "breed_risks": {
            "great_dane": 2.5,
            "irish_wolfhound": 2.5,
            "rottweiler": 2.0,
            "greyhound": 2.0,
            "saint_bernard": 1.8,
            "german_shepherd": 1.5,
            "doberman": 1.5,
            "golden_retriever": 1.3,
            "labrador_retriever": 1.3,
            "giant_schnauzer": 1.3,
        },
    },
    # ---- 35. Mast Cell Tumor ----
    {
        "id": "mast_cell_tumor",
        "prevalence_tier": "common",
        "name_ja": "肥満細胞腫",
        "name_en": "Mast Cell Tumor (MCT)",
        "description_ja": "犬の皮膚腫瘍で最も多い悪性腫瘍です。グレードにより予後が大きく異なり、早期の外科的切除が重要です。",
        "description_en": "The most common malignant skin tumor in dogs. Prognosis varies significantly by grade, and early surgical excision is crucial.",
        "symptoms": [
            "lumps_bumps",
            "itching",
            "vomiting",
            "loss_of_appetite",
            "lethargy",
        ],
        "severity": "moderate",
        "recommended_tests": [
            "fine_needle_aspirate",
            "tissue_biopsy",
            "cbc",
            "blood_chemistry",
            "ultrasound",
        ],
        "breed_risks": {
            "boxer": 2.5,
            "boston_terrier": 2.0,
            "pug": 1.8,
            "shar_pei": 1.8,
            "labrador_retriever": 1.5,
            "golden_retriever": 1.5,
            "rhodesian_ridgeback": 1.5,
            "staffordshire_terrier": 1.5,
            "beagle": 1.3,
        },
    },
    # ---- 36. Patellar Luxation ----
    {
        "id": "patellar_luxation",
        "prevalence_tier": "very_common",
        "name_ja": "膝蓋骨脱臼",
        "name_en": "Patellar Luxation",
        "description_ja": "膝蓋骨が正常な位置から内側または外側にずれる疾患です。小型犬に多く、グレード1〜4で重症度が分類されます。",
        "description_en": "A condition where the kneecap dislocates medially or laterally from its normal position. Common in small breeds, graded from 1 (mild) to 4 (severe).",
        "symptoms": ["limping", "stiffness", "reluctance_to_move"],
        "severity": "low",
        "recommended_tests": ["xray", "ofa_radiograph"],
        "breed_risks": {
            "yorkshire_terrier": 2.5,
            "chihuahua": 2.5,
            "pomeranian": 2.0,
            "maltese": 2.0,
            "italian_greyhound": 2.0,
            "french_bulldog": 1.8,
            "boston_terrier": 1.8,
            "poodle": 1.5,
            "bichon_frise": 1.5,
            "lhasa_apso": 1.5,
            "cavalier_king_charles": 1.3,
            "shih_tzu": 1.3,
            "havanese": 1.3,
        },
    },
    # ---- 37. Cruciate Ligament Rupture ----
    {
        "id": "cruciate_ligament_rupture",
        "prevalence_tier": "common",
        "name_ja": "前十字靭帯断裂",
        "name_en": "Cranial Cruciate Ligament (CCL) Rupture",
        "description_ja": "犬で最も多い整形外科疾患の一つです。膝関節の不安定性と疼痛を引き起こし、外科的治療が標準です。",
        "description_en": "One of the most common orthopedic conditions in dogs. Causes knee joint instability and pain, with surgical treatment as the standard of care.",
        "symptoms": [
            "limping",
            "joint_swelling",
            "stiffness",
            "reluctance_to_move",
        ],
        "severity": "moderate",
        "recommended_tests": ["xray", "mri", "joint_fluid_analysis"],
        "breed_risks": {
            "labrador_retriever": 2.0,
            "golden_retriever": 1.8,
            "rottweiler": 1.8,
            "newfoundland": 1.5,
            "staffordshire_terrier": 1.5,
            "boxer": 1.3,
            "akita": 1.3,
            "saint_bernard": 1.3,
        },
    },
    # ---- 38. Laryngeal Paralysis ----
    {
        "id": "laryngeal_paralysis",
        "prevalence_tier": "uncommon",
        "name_ja": "喉頭麻痺",
        "name_en": "Laryngeal Paralysis (GOLPP)",
        "description_ja": "喉頭の軟骨が適切に開閉しなくなる神経筋疾患です。吸気時の呼吸困難や喘鳴が特徴で、高齢の大型犬に多発します。",
        "description_en": "A neuromuscular disorder where the laryngeal cartilages fail to open and close properly. Characterized by inspiratory dyspnea and stridor, common in older large breeds.",
        "symptoms": [
            "labored_breathing",
            "coughing",
            "exercise_intolerance",
            "wheezing",
            "fainting",
            "voice_change",
        ],
        "severity": "high",
        "recommended_tests": ["xray", "endoscopy", "thyroid_panel"],
        "breed_risks": {
            "labrador_retriever": 2.0,
            "golden_retriever": 1.8,
            "saint_bernard": 1.5,
            "irish_setter": 1.5,
            "newfoundland": 1.5,
            "great_dane": 1.3,
            "siberian_husky": 1.3,
        },
    },
    # ---- 39. Megaesophagus ----
    {
        "id": "megaesophagus",
        "prevalence_tier": "uncommon",
        "name_ja": "巨大食道症",
        "name_en": "Megaesophagus",
        "description_ja": "食道の運動機能が低下し食道が拡張する疾患です。食物の逆流（吐出）が特徴で、誤嚥性肺炎のリスクがあります。",
        "description_en": "A condition where the esophagus loses motility and becomes dilated. Characterized by regurgitation and carries risk of aspiration pneumonia.",
        "symptoms": [
            "regurgitation",
            "vomiting",
            "loss_of_appetite",
            "weight_loss",
            "coughing",
            "nasal_discharge",
            "labored_breathing",
        ],
        "severity": "moderate",
        "recommended_tests": [
            "xray",
            "blood_chemistry",
            "acth_stimulation",
            "thyroid_panel",
        ],
        "breed_risks": {
            "german_shepherd": 2.0,
            "irish_setter": 1.8,
            "great_dane": 1.5,
            "greyhound": 1.5,
            "shar_pei": 1.5,
            "miniature_schnauzer": 1.3,
            "newfoundland": 1.3,
        },
    },
    # ---- 40. Von Willebrand Disease ----
    {
        "id": "von_willebrand_disease",
        "prevalence_tier": "uncommon",
        "name_ja": "フォンヴィレブランド病",
        "name_en": "Von Willebrand Disease (vWD)",
        "description_ja": "犬で最も多い遺伝性出血性疾患です。フォンヴィレブランド因子の異常により出血傾向を示します。",
        "description_en": "The most common hereditary bleeding disorder in dogs. Caused by deficiency or dysfunction of von Willebrand factor, leading to prolonged bleeding.",
        "symptoms": ["pale_gums", "lethargy", "blood_in_stool", "blood_in_urine", "epistaxis"],
        "severity": "high",
        "recommended_tests": ["coagulation_panel", "genetic_testing", "cbc"],
        "breed_risks": {
            "doberman": 2.5,
            "scottish_terrier": 2.0,
            "german_shepherd": 1.8,
            "shetland_sheepdog": 1.8,
            "golden_retriever": 1.5,
            "poodle": 1.3,
            "bernese_mountain_dog": 1.3,
        },
    },
    # ---- 41. Immune-Mediated Hemolytic Anemia (IMHA) ----
    {
        "id": "imha",
        "prevalence_tier": "uncommon",
        "name_ja": "免疫介在性溶血性貧血",
        "name_en": "Immune-Mediated Hemolytic Anemia (IMHA)",
        "description_ja": "自己免疫系が赤血球を破壊する自己免疫疾患です。急速に進行し致死率が高い緊急疾患です。",
        "description_en": "An autoimmune disease where the immune system destroys red blood cells. Progresses rapidly and has a high fatality rate, requiring emergency treatment.",
        "symptoms": [
            "pale_gums",
            "jaundice",
            "dark_urine",
            "lethargy",
            "loss_of_appetite",
            "rapid_breathing",
            "fever",
            "vomiting",
        ],
        "severity": "emergency",
        "recommended_tests": [
            "coombs_test",
            "cbc",
            "blood_chemistry",
            "urinalysis",
            "xray",
        ],
        "breed_risks": {
            "cocker_spaniel": 2.5,
            "springer_spaniel": 1.8,
            "irish_setter": 1.8,
            "poodle": 1.5,
            "old_english_sheepdog": 1.5,
            "miniature_schnauzer": 1.3,
            "bichon_frise": 1.3,
            "maltese": 1.3,
        },
    },
    # ---- 42. Portosystemic Shunt ----
    {
        "id": "portosystemic_shunt",
        "prevalence_tier": "rare",
        "name_ja": "門脈体循環シャント",
        "name_en": "Portosystemic Shunt (PSS / Liver Shunt)",
        "description_ja": "門脈血が肝臓を迂回する異常血管による疾患です。肝臓での解毒が行われず、神経症状や発育不良を引き起こします。",
        "description_en": "A condition caused by abnormal blood vessels that bypass the liver. Prevents hepatic detoxification, leading to neurological symptoms and poor growth.",
        "symptoms": [
            "seizures",
            "disorientation",
            "vomiting",
            "lethargy",
            "loss_of_appetite",
            "weight_loss",
            "excessive_thirst",
            "frequent_urination",
            "circling",
        ],
        "severity": "high",
        "recommended_tests": [
            "bile_acids",
            "blood_chemistry",
            "ultrasound",
            "ct_scan",
            "urinalysis",
        ],
        "breed_risks": {
            "yorkshire_terrier": 2.5,
            "maltese": 2.0,
            "irish_wolfhound": 2.0,
            "havanese": 1.8,
            "miniature_schnauzer": 1.5,
            "pug": 1.3,
            "lhasa_apso": 1.3,
            "shih_tzu": 1.3,
        },
    },
    # ---- 43. Wobbler Syndrome ----
    {
        "id": "wobbler_syndrome",
        "prevalence_tier": "uncommon",
        "name_ja": "ウォブラー症候群（頸部脊椎不安定症）",
        "name_en": "Wobbler Syndrome (Cervical Spondylomyelopathy)",
        "description_ja": "頸部脊椎の不安定性や変形により脊髄が圧迫される疾患です。ふらつく歩様（ウォブリング）が特徴で、大型犬に多発します。",
        "description_en": "A condition where cervical spinal instability or malformation compresses the spinal cord. Characterized by a wobbly gait, predominantly affecting large breeds.",
        "symptoms": [
            "ataxia",
            "stiffness",
            "paralysis",
            "reluctance_to_move",
            "muscle_wasting",
            "neck_pain",
            "tremors",
        ],
        "severity": "high",
        "recommended_tests": ["mri", "xray", "ct_scan", "csf_analysis", "emg"],
        "breed_risks": {
            "doberman": 2.5,
            "great_dane": 2.5,
            "rottweiler": 1.5,
            "irish_wolfhound": 1.5,
            "bernese_mountain_dog": 1.3,
            "basset_hound": 1.3,
            "weimaraner": 1.3,
        },
    },
    # ==================================================================
    # Extended hereditary disease entries (matching breeds.py coverage)
    # ==================================================================
    # ---- Orthopedic ----
    {
        "id": "legg_calve_perthes",
        "prevalence_tier": "uncommon",
        "name_ja": "レッグ・カルベ・ペルテス病",
        "name_en": "Legg-Calvé-Perthes Disease",
        "description_ja": "大腿骨頭への血流障害により壊死が起こる疾患です。小型犬の若齢期に多く見られます。",
        "description_en": "Avascular necrosis of the femoral head due to disrupted blood supply. Most common in young small-breed dogs.",
        "symptoms": ["limping", "reluctance_to_move", "muscle_wasting", "stiffness"],
        "severity": "moderate",
        "recommended_tests": ["xray", "ofa_radiograph"],
        "breed_risks": {
            "yorkshire_terrier": 2.5,
            "poodle_miniature": 2.0,
            "chihuahua": 1.8,
            "west_highland_white_terrier": 2.0,
            "manchester_terrier": 1.8,
        },
    },
    {
        "id": "syringomyelia",
        "prevalence_tier": "uncommon",
        "name_ja": "脊髄空洞症",
        "name_en": "Syringomyelia (SM)",
        "description_ja": "脊髄内に液体で満たされた空洞が形成される疾患です。キアリ様奇形に関連し、痛みやかゆみを引き起こします。",
        "description_en": "Fluid-filled cavities form within the spinal cord, often associated with Chiari-like malformation, causing pain and phantom scratching.",
        "symptoms": ["itching", "head_tilting", "stiffness", "reluctance_to_move", "seizures"],
        "severity": "high",
        "recommended_tests": ["mri", "emg", "csf_analysis"],
        "breed_risks": {
            "cavalier_king_charles": 3.0,
            "brussels_griffon": 2.0,
            "chihuahua": 1.5,
            "maltese": 1.3,
        },
    },
    {
        "id": "tracheal_collapse",
        "prevalence_tier": "common",
        "name_ja": "気管虚脱",
        "name_en": "Tracheal Collapse",
        "description_ja": "気管の軟骨環が弱くなり、気管が扁平化する疾患です。呼吸困難やガチョウ様の咳を引き起こします。",
        "description_en": "Weakening of tracheal cartilage rings causes the trachea to flatten, resulting in breathing difficulties and a honking cough.",
        "symptoms": ["coughing", "wheezing", "labored_breathing", "exercise_intolerance", "cyanosis"],
        "severity": "moderate",
        "recommended_tests": ["xray", "endoscopy", "ct_scan"],
        "breed_risks": {
            "yorkshire_terrier": 2.5,
            "pomeranian": 2.5,
            "chihuahua": 2.0,
            "toy_poodle": 2.0,
            "shih_tzu": 1.8,
            "maltese": 1.8,
            "pug": 1.5,
            "lhasa_apso": 1.5,
        },
    },
    # ---- Cardiac ----
    {
        "id": "subaortic_stenosis",
        "prevalence_tier": "uncommon",
        "name_ja": "大動脈弁下狭窄症",
        "name_en": "Subaortic Stenosis (SAS)",
        "description_ja": "大動脈弁の下に線維組織が形成され、左心室からの血流が狭窄する先天性心疾患です。",
        "description_en": "A congenital heart defect where fibrous tissue narrows the outflow from the left ventricle below the aortic valve.",
        "symptoms": ["exercise_intolerance", "fainting", "lethargy", "labored_breathing"],
        "severity": "high",
        "recommended_tests": ["echocardiogram", "ecg", "xray"],
        "breed_risks": {
            "golden_retriever": 2.5,
            "newfoundland": 2.5,
            "rottweiler": 2.0,
            "boxer": 1.8,
            "german_shepherd": 1.5,
            "bull_terrier": 1.5,
        },
    },
    {
        "id": "arvc",
        "prevalence_tier": "rare",
        "name_ja": "ボクサー心筋症",
        "name_en": "Arrhythmogenic Right Ventricular Cardiomyopathy (ARVC)",
        "description_ja": "右心室の心筋が脂肪や線維組織に置換される遺伝性疾患です。不整脈や突然死のリスクがあります。",
        "description_en": "An inherited disease where right ventricular muscle is replaced by fat and fibrous tissue, causing arrhythmias and sudden death risk.",
        "symptoms": ["fainting", "exercise_intolerance", "labored_breathing", "lethargy"],
        "severity": "high",
        "recommended_tests": ["ecg", "echocardiogram", "genetic_testing"],
        "breed_risks": {
            "boxer": 3.0,
            "english_bulldog": 1.5,
        },
    },
    # ---- Eye ----
    {
        "id": "entropion",
        "prevalence_tier": "common",
        "name_ja": "眼瞼内反症",
        "name_en": "Entropion",
        "description_ja": "まぶたが内側に巻き込む疾患で、まつ毛が角膜を刺激し、痛みや角膜損傷を引き起こします。",
        "description_en": "The eyelid rolls inward, causing eyelashes to irritate the cornea, leading to pain, tearing, and potential corneal damage.",
        "symptoms": ["eye_discharge", "squinting", "redness_in_eyes"],
        "severity": "moderate",
        "recommended_tests": ["cerf_exam", "fluorescein_stain"],
        "breed_risks": {
            "shar_pei": 3.0,
            "chow_chow": 2.5,
            "english_bulldog": 2.0,
            "rottweiler": 1.8,
            "great_dane": 1.5,
            "labrador_retriever": 1.3,
            "saint_bernard": 2.0,
            "bloodhound": 2.0,
        },
    },
    {
        "id": "ectropion",
        "prevalence_tier": "common",
        "name_ja": "眼瞼外反症",
        "name_en": "Ectropion",
        "description_ja": "まぶたが外側に垂れ下がる疾患で、結膜が露出し、乾燥や感染のリスクが高まります。",
        "description_en": "The eyelid droops outward, exposing the conjunctiva, increasing risk of dryness and infection.",
        "symptoms": ["eye_discharge", "redness_in_eyes", "dry_skin"],
        "severity": "low",
        "recommended_tests": ["cerf_exam"],
        "breed_risks": {
            "bloodhound": 2.5,
            "basset_hound": 2.5,
            "saint_bernard": 2.0,
            "great_dane": 1.8,
            "english_bulldog": 1.5,
            "cocker_spaniel": 1.5,
        },
    },
    {
        "id": "lens_luxation",
        "prevalence_tier": "common",
        "name_ja": "水晶体脱臼",
        "name_en": "Lens Luxation",
        "description_ja": "水晶体を固定する靭帯が弱くなり、水晶体が正常な位置から脱臼する疾患です。緑内障の原因となります。",
        "description_en": "The zonular fibers holding the lens weaken, allowing the lens to dislocate. Can lead to secondary glaucoma.",
        "symptoms": ["cloudiness_in_eyes", "redness_in_eyes", "squinting", "eye_swelling"],
        "severity": "high",
        "recommended_tests": ["cerf_exam", "tonometry", "genetic_testing"],
        "breed_risks": {
            "jack_russell_terrier": 3.0,
            "miniature_bull_terrier": 2.5,
            "sealyham_terrier": 2.5,
            "wire_fox_terrier": 2.0,
            "tibetan_terrier": 2.0,
            "border_collie": 1.5,
        },
    },
    {
        "id": "corneal_dystrophy",
        "prevalence_tier": "common",
        "name_ja": "角膜ジストロフィー",
        "name_en": "Corneal Dystrophy",
        "description_ja": "角膜に脂質やカルシウムが沈着する遺伝性疾患です。通常は無痛ですが、重度の場合は視力に影響します。",
        "description_en": "An inherited condition where lipid or calcium deposits form in the cornea. Usually painless but may affect vision in severe cases.",
        "symptoms": ["cloudiness_in_eyes"],
        "severity": "low",
        "recommended_tests": ["cerf_exam", "fluorescein_stain"],
        "breed_risks": {
            "siberian_husky": 2.5,
            "samoyed": 2.0,
            "shetland_sheepdog": 1.8,
            "beagle": 1.5,
            "cavalier_king_charles": 1.5,
            "airedale_terrier": 1.5,
        },
    },
    {
        "id": "retinal_dysplasia",
        "prevalence_tier": "rare",
        "name_ja": "網膜異形成",
        "name_en": "Retinal Dysplasia",
        "description_ja": "網膜の発育異常により、網膜のひだや剥離が生じる疾患です。軽度のものから失明に至る重度のものまであります。",
        "description_en": "Abnormal development of the retina causing folds or detachment. Ranges from mild (retinal folds) to severe (complete detachment and blindness).",
        "symptoms": ["cloudiness_in_eyes", "disorientation"],
        "severity": "moderate",
        "recommended_tests": ["cerf_exam", "genetic_testing"],
        "breed_risks": {
            "labrador_retriever": 2.0,
            "english_springer_spaniel": 2.0,
            "american_cocker_spaniel": 1.8,
            "cavalier_king_charles": 1.5,
            "golden_retriever": 1.3,
        },
    },
    {
        "id": "collie_eye_anomaly",
        "prevalence_tier": "rare",
        "name_ja": "コリーアイ異常",
        "name_en": "Collie Eye Anomaly (CEA)",
        "description_ja": "コリー系犬種に見られる先天性の眼疾患で、脈絡膜の発達不全により視力障害が生じます。",
        "description_en": "A congenital, inherited eye condition in Collie-type breeds. Causes choroidal hypoplasia and can lead to retinal detachment.",
        "symptoms": ["cloudiness_in_eyes", "disorientation"],
        "severity": "moderate",
        "recommended_tests": ["cerf_exam", "genetic_testing"],
        "breed_risks": {
            "collie": 3.0,
            "shetland_sheepdog": 2.5,
            "border_collie": 2.0,
            "australian_shepherd": 1.8,
            "nova_scotia_duck_tolling_retriever": 1.5,
        },
    },
    # ---- Neurological ----
    {
        "id": "pug_encephalitis",
        "prevalence_tier": "rare",
        "name_ja": "パグ脳炎",
        "name_en": "Pug Dog Encephalitis (Necrotizing Meningoencephalitis)",
        "description_ja": "脳の壊死性炎症を引き起こす遺伝性疾患で、パグに特異的です。発作や行動変化が特徴的です。",
        "description_en": "A breed-specific hereditary inflammatory brain disease causing necrotizing meningoencephalitis, seizures, and behavioral changes.",
        "symptoms": ["seizures", "disorientation", "circling", "head_tilting", "lethargy", "tremors"],
        "severity": "emergency",
        "recommended_tests": ["mri", "csf_analysis", "cbc", "blood_chemistry"],
        "breed_risks": {
            "pug": 3.0,
            "maltese": 1.3,
            "chihuahua": 1.3,
        },
    },
    {
        "id": "cerebellar_ataxia",
        "prevalence_tier": "rare",
        "name_ja": "小脳失調症",
        "name_en": "Cerebellar Ataxia",
        "description_ja": "小脳の変性により、運動協調の障害、震え、異常歩行を引き起こします。",
        "description_en": "Degeneration of the cerebellum causing loss of coordination, tremors, and abnormal gait.",
        "symptoms": ["ataxia", "tremors", "disorientation", "head_tilting", "circling", "stiffness"],
        "severity": "high",
        "recommended_tests": ["mri", "genetic_testing", "csf_analysis"],
        "breed_risks": {
            "american_staffordshire_terrier": 2.0,
            "scottish_terrier": 2.0,
            "old_english_sheepdog": 1.8,
            "gordon_setter": 1.8,
        },
    },
    # ---- Gastrointestinal ----
    {
        "id": "epi",
        "prevalence_tier": "uncommon",
        "name_ja": "外分泌膵機能不全",
        "name_en": "Exocrine Pancreatic Insufficiency (EPI)",
        "description_ja": "膵臓が消化酵素を十分に産生できなくなる疾患です。体重減少と栄養不良が起こります。",
        "description_en": "The pancreas fails to produce sufficient digestive enzymes, causing weight loss, poor nutrient absorption, and voluminous stools.",
        "symptoms": ["weight_loss", "diarrhea", "increased_appetite", "bloating", "voluminous_stool"],
        "severity": "moderate",
        "recommended_tests": ["blood_chemistry", "fecal_exam", "ultrasound"],
        "breed_risks": {
            "german_shepherd": 3.0,
            "rough_collie": 2.0,
            "chow_chow": 1.5,
            "cavalier_king_charles": 1.3,
        },
    },
    # ---- Urinary ----
    {
        "id": "familial_nephropathy",
        "prevalence_tier": "rare",
        "name_ja": "家族性腎症",
        "name_en": "Familial Nephropathy",
        "description_ja": "遺伝性の腎疾患で、若齢期に腎機能が進行性に低下します。",
        "description_en": "An inherited kidney disease with progressive loss of renal function, often presenting in young dogs.",
        "symptoms": ["excessive_thirst", "frequent_urination", "weight_loss", "vomiting", "lethargy"],
        "severity": "high",
        "recommended_tests": ["blood_chemistry", "urinalysis", "ultrasound", "genetic_testing"],
        "breed_risks": {
            "english_cocker_spaniel": 3.0,
            "bull_terrier": 2.5,
            "basenji": 2.0,
            "soft_coated_wheaten_terrier": 2.0,
        },
    },
    # ---- Hematologic ----
    {
        "id": "hemolytic_anemia",
        "prevalence_tier": "uncommon",
        "name_ja": "溶血性貧血",
        "name_en": "Hemolytic Anemia",
        "description_ja": "赤血球が正常より速く破壊される疾患で、貧血、黄疸、虚脱を引き起こします。",
        "description_en": "Red blood cells are destroyed faster than they can be produced, causing anemia, jaundice, and collapse.",
        "symptoms": [
            "pale_gums",
            "lethargy",
            "jaundice",
            "dark_urine",
            "loss_of_appetite",
            "rapid_breathing",
        ],
        "severity": "high",
        "recommended_tests": ["cbc", "coombs_test", "blood_chemistry", "urinalysis"],
        "breed_risks": {
            "cocker_spaniel": 2.5,
            "english_springer_spaniel": 2.0,
            "old_english_sheepdog": 1.8,
            "irish_setter": 1.5,
            "miniature_schnauzer": 1.5,
            "poodle": 1.3,
        },
    },
    # ---- Dermatologic ----
    {
        "id": "sebaceous_adenitis",
        "prevalence_tier": "rare",
        "name_ja": "皮脂腺炎",
        "name_en": "Sebaceous Adenitis (SA)",
        "description_ja": "皮脂腺が免疫系により破壊される疾患で、脱毛、乾燥肌、鱗屑を引き起こします。",
        "description_en": "The immune system destroys sebaceous glands, causing hair loss, dry skin, and scaling.",
        "symptoms": ["hair_loss", "dry_skin", "itching", "skin_rashes"],
        "severity": "moderate",
        "recommended_tests": ["skin_biopsy", "skin_scraping"],
        "breed_risks": {
            "standard_poodle": 3.0,
            "akita": 2.5,
            "samoyed": 2.0,
            "vizsla": 1.8,
            "german_shepherd": 1.3,
        },
    },
    {
        "id": "dermatomyositis",
        "prevalence_tier": "rare",
        "name_ja": "皮膚筋炎",
        "name_en": "Dermatomyositis",
        "description_ja": "皮膚と筋肉の炎症を引き起こす遺伝性疾患で、顔面や四肢に脱毛や潰瘍が生じます。",
        "description_en": "An inherited inflammatory disease of skin and muscle, causing hair loss, ulceration, and muscle atrophy on face and extremities.",
        "symptoms": ["hair_loss", "skin_rashes", "muscle_wasting", "stiffness"],
        "severity": "moderate",
        "recommended_tests": ["skin_biopsy", "emg", "genetic_testing"],
        "breed_risks": {
            "shetland_sheepdog": 3.0,
            "collie": 3.0,
            "beauceron": 1.5,
        },
    },
    {
        "id": "alopecia_x",
        "prevalence_tier": "uncommon",
        "name_ja": "脱毛症X",
        "name_en": "Alopecia X (Black Skin Disease)",
        "description_ja": "原因不明の脱毛症で、主に北方犬種に見られます。体幹部の対称性脱毛と皮膚の色素沈着が特徴です。",
        "description_en": "A pattern hair loss of unknown cause, mainly in Nordic breeds. Characterized by symmetrical trunk alopecia and skin hyperpigmentation.",
        "symptoms": ["hair_loss", "dry_skin"],
        "severity": "low",
        "recommended_tests": ["skin_biopsy", "thyroid_panel", "blood_chemistry"],
        "breed_risks": {
            "pomeranian": 3.0,
            "alaskan_malamute": 2.0,
            "siberian_husky": 1.5,
            "samoyed": 1.5,
            "chow_chow": 1.5,
            "miniature_poodle": 1.3,
        },
    },
    # ---- Acute Moist Dermatitis (Hot Spot) ----
    # 2026-08: the legacy vocabulary carried a hot_spots symptom ID but no hot
    # spot disease, so the classic summer complaint (a hot, humid dog that
    # scratches itself into a moist erosion within hours) ranked only the
    # underlying allergies. Muller & Kirk 7th ed; Holm BR, Vet Dermatol 2004.
    {
        "id": "acute_moist_dermatitis",
        "prevalence_tier": "common",
        "name_ja": "急性湿性皮膚炎（ホットスポット）",
        "name_en": "Acute Moist Dermatitis (Hot Spot)",
        "description_ja": "自己外傷により数時間で急速に拡大する湿潤・びらん性の皮膚炎（化膿性外傷性皮膚炎）です。高温多湿の季節、密な被毛、被毛の生乾き、基礎の痒みトリガー（ノミ・外耳炎・アトピー）が誘因で、暑がって掻く・舐めるうちに悪化します。",
        "description_en": "Pyotraumatic dermatitis: a rapidly enlarging moist erosive plaque produced by self-trauma, classically erupting within hours in hot humid weather in dense-coated dogs. Triggered by fleas, otitis, atopy, or a damp coat — an overheated dog scratches itself into a hot spot.",
        "symptoms": [
            "hot_spots",
            "itching",
            "skin_rashes",
            "hair_loss",
            "excessive_licking",
        ],
        "severity": "low",
        "recommended_tests": ["skin_scraping", "otoscopy"],
        "breed_risks": {
            "golden_retriever": 2.5,
            "labrador_retriever": 1.8,
            "saint_bernard": 1.8,
            "german_shepherd": 1.5,
            "rottweiler": 1.5,
        },
    },
    # ---- Acute Allergic Reaction (Urticaria / Angioedema) ----
    # 2026-08 sweep round 14: 「顔が腫れてじんましんが出た ワクチンの後」 had no
    # rankable entry — the classic post-vaccine/insect-sting ER presentation
    # (acute urticaria, angioedema, anaphylaxis spectrum) was absent from the
    # legacy chat database and the vocabulary had no hives/facial-swelling IDs.
    # Shmuel & Cortes, JVECC 2013 (anaphylaxis review); Ettinger 8th ed.
    {
        "id": "acute_allergic_reaction",
        "prevalence_tier": "common",
        # Names mirror the dog module's "Acute Urticaria and Angioedema" entry
        # so the chat card's 疾患DBで詳細を開く pivot lands by exact base-name
        # match instead of falling back to a fuzzy filter search.
        "name_ja": "急性蕁麻疹・血管性浮腫（急性アレルギー反応）",
        "name_en": "Acute Urticaria and Angioedema",
        "description_ja": "ワクチン接種・虫刺され（ハチ等）・薬物・食物が誘因のI型過敏反応です。膨疹（蕁麻疹）、眼瞼・口唇・顔面の腫脹（血管性浮腫）、掻痒が典型で、進行すると嘔吐・下痢・虚脱・低血圧（アナフィラキシー）に至ります。軽症: ジフェンヒドラミン 2-4 mg/kg IM/PO ± デキサメタゾン 0.1-0.2 mg/kg IV。アナフィラキシー: エピネフリン 0.01 mg/kg IM＋輸液蘇生。再燃監視のため12-24時間の経過観察を推奨します。",
        "description_en": "Type-I hypersensitivity triggered by vaccines, insect stings, drugs or food. Wheals (urticaria), eyelid/muzzle/facial swelling (angioedema) and pruritus are typical; progression brings vomiting, diarrhoea, collapse and hypotension (anaphylaxis). Mild: diphenhydramine 2-4 mg/kg IM/PO ± dexamethasone 0.1-0.2 mg/kg IV. Anaphylaxis: epinephrine 0.01 mg/kg IM plus fluid resuscitation. Observe 12-24 h for recrudescence (Shmuel & Cortes, JVECC 2013).",
        "symptoms": [
            "hives",
            "facial_swelling",
            "itching",
            "eye_swelling",
            "vomiting",
        ],
        "severity": "high",
        "recommended_tests": ["physical_exam", "blood_pressure"],
        "breed_risks": {},
    },
    # ---- Zinc-Responsive Dermatosis ----
    # Companion differential the clinician asked for: mucocutaneous crusting/
    # scaling in northern breeds is zinc-responsive dermatosis, NOT a hot spot —
    # both must be rankable so heat-related moist dermatitis and true zinc
    # deficiency separate on signalment and lesion character. White SD, JAVMA
    # 2001; Colombini S, Vet Clin North Am 1999.
    {
        "id": "zinc_responsive_dermatosis",
        "prevalence_tier": "uncommon",
        "name_ja": "亜鉛反応性皮膚症",
        "name_en": "Zinc-Responsive Dermatosis",
        "description_ja": "亜鉛欠乏または遺伝的吸収障害による角化異常症。口唇・鼻・眼周囲など皮膚粘膜移行部の固着性の痂皮・鱗屑・脱毛と肉球の過角化が特徴で、ハスキー等の北方犬種（I型）と急成長期の大型犬の子犬（II型）に発症します。亜鉛補充（硫酸亜鉛 10 mg/kg/日）に反応します。",
        "description_en": "A keratinization disorder from zinc deficiency or a genetic absorption defect. Adherent crusts, scaling and alopecia at mucocutaneous junctions (lips, nose, periocular) with footpad hyperkeratosis; northern breeds (Syndrome I) and rapidly growing large-breed puppies on deficient/high-phytate diets (Syndrome II). Responds to zinc supplementation.",
        "symptoms": [
            "skin_rashes",
            "dry_skin",
            "hair_loss",
        ],
        "severity": "low",
        "recommended_tests": ["skin_biopsy", "skin_scraping"],
        "breed_risks": {
            "siberian_husky": 5.0,
            "alaskan_malamute": 5.0,
            "samoyed": 2.0,
        },
    },
    # ---- Nasal Tumor ----
    # 2026-08 sweep round 8: 「鼻血が出た 鼻がつまる くしゃみ」 extracted only
    # sneezing and ranked infectious URIs. Epistaxis with progressive unilateral
    # nasal discharge/obstruction in an older dog is nasal neoplasia
    # (adenocarcinoma most common) until imaging says otherwise — the classic
    # epistaxis differential alongside coagulopathy and fungal rhinitis
    # (Turek & Lana in Withrow & MacEwen's Small Animal Clinical Oncology 6th
    # ed). The legacy DB had no nasal-cavity entry and no epistaxis vocabulary.
    {
        "id": "nasal_tumor",
        "prevalence_tier": "uncommon",
        "name_ja": "鼻腔内腫瘍（鼻腺癌等）",
        "name_en": "Nasal Tumor (Nasal Adenocarcinoma)",
        "description_ja": "鼻腔内に発生する腫瘍で、腺癌が最多です。中高齢の中〜長頭種に多く、進行性の片側性鼻汁・鼻出血（エピスタキシス）・くしゃみ・鼻閉が典型徴候です。進行すると顔面変形や眼球突出、神経症状を伴います。診断はCT＋鼻腔内生検。治療は放射線療法が第一選択です。鼻血の鑑別として凝固障害（vWD等）・真菌性鼻炎・異物も除外します。",
        "description_en": "Neoplasia of the nasal cavity — adenocarcinoma is most common. Typically middle-aged to older meso/dolichocephalic dogs with progressive unilateral nasal discharge, epistaxis, sneezing and obstruction; facial deformity, exophthalmos or neurological signs with progression. Diagnosis: CT plus intranasal biopsy; radiation therapy is the treatment of choice. Rule out coagulopathy (e.g. vWD), fungal rhinitis and foreign body as epistaxis differentials.",
        "symptoms": [
            "epistaxis",
            "nasal_discharge",
            "sneezing",
            "labored_breathing",
        ],
        "severity": "high",
        "recommended_tests": ["ct_scan", "rhinoscopy", "biopsy", "coagulation_panel"],
        "breed_risks": {
            "collie": 1.8,
            "shetland_sheepdog": 1.6,
            "german_shepherd": 1.4,
            "labrador_retriever": 1.3,
        },
    },
    # ---- 12k. Intestinal Parasites ----
    # 2026-08 round-11 sweep: among the most common puppy/GP presentations
    # (ESCCAP GL1; CAPC — Toxocara prevalence up to 30%+ in puppies), yet the
    # legacy database had no endoparasite entry and no worms-in-stool
    # vocabulary, so the pathognomonic "便に白い米粒のようなもの" (Dipylidium
    # proglottids) extracted nothing at all.
    {
        "id": "intestinal_parasites",
        "prevalence_tier": "very_common",
        "name_ja": "腸管内部寄生虫症（回虫・条虫・鉤虫・鞭虫）",
        "name_en": "Intestinal Parasites (Roundworm / Tapeworm / Hookworm / Whipworm)",
        "description_ja": "回虫（Toxocara canis）・瓜実条虫（Dipylidium caninum）・鉤虫・鞭虫などの消化管寄生虫。子犬で特に多く、便中の白い米粒状の片節（条虫）やひも状の虫体（回虫）、下痢・軟便、腹部膨満（ポットベリー）、削痩が典型徴候です。糞便検査（浮遊法）で診断し、駆虫薬（フェンベンダゾール・ピランテル・プラジクアンテル等）で治療します。条虫はノミが中間宿主のためノミ駆除の併用が必須です。回虫は人獣共通感染症（幼虫移行症）のため衛生管理も重要です。",
        "description_en": "Gastrointestinal helminths — Toxocara canis, Dipylidium caninum, hookworms and whipworms. Most common in puppies: rice-grain proglottids (tapeworm) or spaghetti-like worms (roundworm) in the stool, diarrhea, pot-bellied distension and poor growth are the classic signs. Diagnosed by fecal flotation; treated with anthelmintics (fenbendazole, pyrantel, praziquantel). Dipylidium requires concurrent flea control (flea = intermediate host); Toxocara is zoonotic (larva migrans), so hygiene counselling matters.",
        "symptoms": [
            "worms_in_stool",
            "diarrhea",
            "bloating",
            "weight_loss",
            "vomiting",
        ],
        "severity": "moderate",
        "recommended_tests": ["fecal_exam"],
        "breed_risks": {},
    },
    # ---- 12l. Eclampsia (Puerperal Tetany) ----
    # Postpartum hypocalcemia of small-breed bitches nursing large litters
    # (1-4 weeks post-whelping) — a calcium-gluconate emergency that the
    # legacy database referenced in treatment texts but had no entry for, so
    # "産後に震えて痙攣しそう" ranked idiopathic epilepsy first.
    {
        "id": "eclampsia",
        "prevalence_tier": "uncommon",
        "name_ja": "子癇（産褥テタニー・低カルシウム血症）",
        "name_en": "Eclampsia (Puerperal Tetany / Hypocalcemia)",
        "description_ja": "分娩後1〜4週の授乳期に多い急性低カルシウム血症（血清Ca <7 mg/dL）。小型犬・多頭産で特にリスクが高く、落ち着きのなさ・パンティングから始まり、筋硬直・振戦・痙攣・高体温へ急速に進行する救急疾患です。治療は10%グルコン酸カルシウム 0.5-1.5 mL/kg を心電図モニタ下で緩徐静注。授乳中の主訴（震え・けいれん）では常に最優先で鑑別します。妊娠中のカルシウム過剰補給はかえって発症リスクを高めます。",
        "description_en": "Acute hypocalcemia (serum Ca <7 mg/dL) of lactating bitches, typically 1-4 weeks post-whelping. Small breeds nursing large litters are at highest risk. Restlessness and panting progress rapidly to muscle rigidity, tremors, seizures and hyperthermia — an emergency treated with 10% calcium gluconate 0.5-1.5 mL/kg slow IV under ECG monitoring. Always the first differential for tremors/seizures in a nursing bitch; prepartum calcium supplementation paradoxically increases risk.",
        "symptoms": [
            "postpartum_lactating",
            "tremors",
            "stiffness",
            "seizures",
            "rapid_breathing",
        ],
        "severity": "emergency",
        "recommended_tests": ["blood_test", "serum_calcium"],
        "breed_risks": {
            "chihuahua": 2.0,
            "toy_poodle": 2.0,
            "shih_tzu": 1.6,
            "pomeranian": 1.6,
        },
    },
    # 2026-08 audit round 14: the oral-mass chief complaint (「口の中にできもの
    # がある 口臭」) ranked mammary tumor first because the legacy DB had neither
    # an oral-tumor entry nor any oral-mass vocabulary. Oral tumors are the 4th
    # most common canine cancer site; melanoma is the most common malignant oral
    # tumor and epulides/peripheral odontogenic fibromas the most common benign
    # masses (Withrow & MacEwen's Small Animal Clinical Oncology 6th ed).
    {
        "id": "oral_tumor",
        "prevalence_tier": "common",
        "name_ja": "口腔内腫瘍（メラノーマ・エプリス・扁平上皮癌等）",
        "name_en": "Oral Tumor (Melanoma / Epulis / SCC)",
        "description_ja": "口腔は犬の腫瘍好発部位（全腫瘍の約6%）。良性ではエプリス（歯肉腫）・末梢性歯原性線維腫が多く、悪性では悪性黒色腫（最多）・扁平上皮癌・線維肉腫が代表的です。口臭・流涎（血混じり）・食べにくさ・口腔内のできものが典型徴候。悪性黒色腫は所属リンパ節・肺転移が早く、早期の生検・病期評価（リンパ節細胞診・胸部X線/CT）が予後を左右します。治療は外科切除（悪性では顎骨部分切除を含む広範囲切除）±放射線。黒色腫にはメラノーマワクチン（Oncept）併用の報告もあります（Withrow & MacEwen 6th ed）。",
        "description_en": "The oral cavity is a common canine tumor site (~6% of all tumors). Epulides / peripheral odontogenic fibromas are the common benign masses; malignant melanoma (most common), squamous cell carcinoma and fibrosarcoma the principal malignancies. Halitosis, (bloody) drooling, difficulty eating and a visible oral growth are the classic signs. Oral melanoma metastasizes early to regional nodes and lungs — early biopsy and staging (node cytology, thoracic imaging) drive prognosis. Treatment is wide surgical excision (including partial maxillectomy/mandibulectomy for malignancies) ± radiation; the melanoma vaccine (Oncept) is an adjunct option (Withrow & MacEwen 6th ed).",
        "symptoms": [
            "oral_mass",
            "bad_breath",
            "excessive_drooling",
            "loss_of_appetite",
        ],
        "severity": "high",
        "recommended_tests": ["oral_exam", "biopsy", "xray", "lymph_node_cytology"],
        "breed_risks": {
            "chow_chow": 2.0,
            "golden_retriever": 1.5,
            "miniature_poodle": 1.5,
            "cocker_spaniel": 1.4,
        },
    },
    # 2026-10: deciduous (puppy) malocclusion — the「受け口になってきた」
    # complaint had no occlusion vocabulary or landing disease at all.
    # Common in toy breeds (Hale, Vet Clin North Am 2005; Fulton 2014).
    # Name matches the dog module entry so the chat card's
    # 「疾患DBで詳細を開く」pivot lands exactly.
    {
        "id": "deciduous_malocclusion",
        "prevalence_tier": "common",
        "name_ja": "乳歯列期不正咬合（咬合誘導抜歯）",
        "name_en": "Deciduous Malocclusion (Interceptive Orthodontics)",
        "description_ja": "乳歯列期（生後2〜4ヶ月頃）に認める咬合異常で、発育性の下顎近心咬合（アンダーショット・クラスIII）や下顎遠心咬合（オーバーショット・クラスII）が代表です。乳歯同士が異常な位置で咬み合う dental interlock が顎の独立成長を妨げ、クラスIIでは下顎乳犬歯が硬口蓋を傷つけます。治療はインターセプティブ・オーソドンティクス（咬合誘導）＝ロック形成歯・外傷原因歯の選択的乳歯抜歯で、可及的早期・永久歯萌出（3.5〜5ヶ月）前の実施が原則。骨格性（遺伝性）の顎長差自体は矯正できないため、永久歯萌出時に咬合を再評価し、機能的で痛みのない咬合を目標とします（Hale 2005; Fulton 2014; Wiggs's Veterinary Dentistry 2nd ed）。",
        "description_en": "Abnormal occlusion recognized in the deciduous dentition (around 2-4 months) — typically a developing mandibular mesioclusion (Class III underbite) or distoclusion (Class II overbite). Abnormal dental interlock restrains independent jaw growth, and in Class II the mandibular deciduous canines traumatize the hard palate. Treatment is interceptive orthodontics: selective extraction of the interlocking/traumatizing deciduous teeth, as early as possible and always before permanent eruption (3.5-5 months). The skeletal (genetic) jaw-length discrepancy itself cannot be corrected — re-evaluate at permanent eruption, aiming for a functional, pain-free bite (Hale 2005; Fulton 2014; Wiggs's Veterinary Dentistry 2nd ed).",
        # Complaint-gated on purpose: drooling / oral pain / inappetence are
        # all nonspecific, so the entry matches ONLY on its defining sign
        # (the owner-visible bite abnormality), same guard pattern as
        # pyometra's discharge gate.
        "symptoms": [
            "malocclusion",
        ],
        "severity": "low",
        "recommended_tests": ["occlusal_exam", "oral_exam", "dental_xray"],
        "breed_risks": {
            "toy_poodle": 1.5,
            "chihuahua": 1.5,
            "yorkshire_terrier": 1.5,
            "pomeranian": 1.4,
            "miniature_dachshund": 1.3,
        },
    },
    # 2026-10: clinically missing / unerupted teeth — the「歯が生えてこない」
    # complaint had no landing disease. The clinical rule (missing tooth =
    # dental radiograph; ~29% of unerupted teeth carry dentigerous cysts —
    # Babbitt, J Vet Dent 2016) is exactly what a chat consult should surface.
    # Name matches the dog module entry so the chat card's
    # 「疾患DBで詳細を開く」pivot lands exactly.
    {
        "id": "missing_teeth",
        "prevalence_tier": "common",
        "name_ja": "欠歯（欠如歯・埋伏歯）",
        "name_en": "Missing Teeth (Hypodontia / Unerupted Teeth)",
        "description_ja": "歯列上に歯が無い状態で、①真の先天性欠如（第1前臼歯・切歯に好発、トイ種・短頭種に多い — 治療不要）、②埋伏歯（歯肉・骨の下に埋まった未萌出歯）、③既往の脱落・破折による喪失、の3つを鑑別します。臨床原則は「欠けている歯は必ず歯科X線」— 埋伏歯の約29%に含歯性嚢胞（骨を破壊する膨張性病変、短頭種の下顎第1前臼歯に好発）が伴います（Babbitt 2016）。萌出余地のある若齢ではオペルキュレクトミー、見込みが無ければ予防的抜歯、嚢胞形成済みなら抜歯＋嚢胞壁の完全摘出・掻爬＋病理検査（Hale 2005; Fulton 2014）。",
        "description_en": "A tooth absent from the dental arch. Differentiate: (1) true congenital absence (first premolars and incisors; toy and brachycephalic breeds — no treatment), (2) an unerupted tooth embedded under gingiva/bone, (3) prior loss. The clinical rule: every missing tooth gets a dental radiograph — roughly 29% of unerupted teeth carry dentigerous cysts (expansile bone-destroying lesions, classically the mandibular first premolar of brachycephalics; Babbitt 2016). Operculectomy for young dogs with eruption potential, prophylactic extraction otherwise, and extraction plus complete cyst enucleation with histopathology once a cyst has formed (Hale 2005; Fulton 2014).",
        # Complaint-gated on purpose: jaw swelling / oral pain are nonspecific
        # (owned by tooth-root abscess / oral tumor ddx), so the entry matches
        # ONLY on its defining sign — the owner noticing an absent tooth —
        # same guard pattern as deciduous_malocclusion.
        "symptoms": [
            "missing_teeth",
        ],
        "severity": "low",
        "recommended_tests": ["dental_xray", "oral_exam", "histopathology"],
        "breed_risks": {
            "boxer": 2.0,
            "french_bulldog": 1.6,
            "english_bulldog": 1.6,
            "toy_poodle": 1.3,
            "chihuahua": 1.3,
        },
    },
    # 2026-10 第82弾: 会陰ヘルニア。チャットDBに便秘を主訴とする疾患が1件も無く、
    # 「便秘しています」が候補ゼロだった。中高齢の未去勢雄犬で骨盤隔膜（肛門挙筋・
    # 尾骨筋）の萎縮により直腸が偏位し、しぶり・便秘・扁平便を呈する（Ettinger 8th;
    # Grand 2013 Vet Surg）。膀胱の後方反転は尿閉の外科救急。名前は犬モジュールと一致。
    {
        "id": "perineal_hernia",
        "prevalence_tier": "uncommon",
        "name_ja": "会陰ヘルニア",
        "name_en": "Perineal Hernia",
        "description_ja": "骨盤隔膜（肛門挙筋・尾骨筋）の萎縮・脆弱化により直腸や骨盤内臓器が会陰部へ脱出する疾患で、7〜9歳の未去勢雄犬に好発します（コーギー・ボストンテリア・ボクサー・ペキニーズ等）。肛門の横の膨らみ、排便時のしぶり、便秘・扁平便が典型で、直腸検査で偏位・憩室を確認します。膀胱が反転して脱出すると尿閉を起こす外科救急です（排尿できない場合は直ちに受診）。治療は内側閉鎖筋転位術などの外科的整復と同時去勢（前立腺肥大の縮小・再発予防）で、術前後は便軟化剤（ラクツロース）と高繊維食で管理します。片側整復後も対側発症のリスクがあります（Grand 2013; Ettinger 8th ed）。",
        "description_en": "Weakening of the pelvic diaphragm (levator ani and coccygeus) lets the rectum and pelvic contents herniate into the perineum, mainly in intact male dogs aged 7-9 years (Corgi, Boston Terrier, Boxer, Pekingese). Typical signs are a swelling beside the anus, tenesmus, constipation and flattened stools; rectal palpation confirms deviation or a diverticulum. Bladder retroflexion causes urinary obstruction and is a surgical emergency. Treatment is surgical repair (e.g. internal obturator muscle transposition) with concurrent castration, plus stool softeners (lactulose) and a high-fibre diet peri-operatively. The contralateral side may herniate later (Grand 2013; Ettinger 8th ed).",
        "symptoms": [
            "constipation",
            "flat_stool",
        ],
        "severity": "moderate",
        "recommended_tests": ["rectal_exam", "ultrasound", "radiograph"],
        "breed_risks": {
            "corgi": 1.8,
            "boston_terrier": 1.8,
            "boxer": 1.5,
        },
    },
    # 2026-10 第77弾: 尿道括約筋機能不全（避妊後尿失禁）。成犬の尿失禁で最多の原因
    # （避妊済み雌の約5-20%、20 kg超で約20% — Arnold 1989; Thrusfield 1998）なのに
    # エントリが無く、「寝ている時におしっこが漏れる」が認知機能不全症候群へ誘導されていた。
    # 名前は犬モジュールと完全一致（疾患DBピボット着地）。主訴ゲート設計。
    {
        "id": "usmi",
        "prevalence_tier": "common",
        "name_ja": "尿道括約筋機能不全（避妊後尿失禁）",
        "name_en": "Urethral Sphincter Mechanism Incompetence (USMI)",
        "description_ja": "主に睡眠中・伏臥時に尿が受動的に漏れる状態で、避妊済み雌犬（特に大型犬・肥満）に多く、成犬の尿失禁で最も多い原因です。まず尿検査・尿培養で尿路感染症や多飲多尿疾患（糖尿病・クッシング・CKD）を除外し、膀胱が大きく圧迫排尿できる場合は神経因性膀胱を疑います。治療はフェニルプロパノールアミン 1-1.5 mg/kg PO q8-12h（プロイン ER 2 mg/kg q24h、血圧監視）またはエストリオール 2 mg/頭 q24h から最小有効量へ漸減、部分反応例は併用。難治例は尿道粘膜下注入・人工尿道括約筋（Reeves 2013）。約75-90%が内科療法に反応しますが通常は生涯投薬です。",
        "description_en": "Passive urine leakage, mostly while asleep or lying down, in spayed bitches (especially large breeds and obese dogs) — the commonest cause of incontinence in adult dogs. Rule out UTI and PU/PD (diabetes, Cushing's, CKD) with urinalysis and culture; a large, easily expressed bladder suggests a neurogenic bladder instead. Treat with phenylpropanolamine 1-1.5 mg/kg PO q8-12h (Proin ER 2 mg/kg q24h; monitor blood pressure) or estriol 2 mg/dog q24h tapered to the lowest effective dose, combining both for partial responders. Refractory dogs: urethral submucosal bulking or an artificial urethral sphincter (Reeves 2013). About 75-90% respond to medication, usually lifelong.",
        # Complaint-gated: the leakage itself is the defining sign; neuro
        # (IVDD/DM) and behavioural (CDS) entries own incontinence-plus-other-signs.
        "symptoms": [
            "incontinence",
        ],
        "severity": "low",
        "recommended_tests": ["urinalysis", "urine_culture", "abdominal_ultrasound", "blood_pressure"],
        "breed_risks": {
            "dobermann": 2.0,
            "boxer": 1.8,
            "old_english_sheepdog": 1.8,
            "rottweiler": 1.6,
            "weimaraner": 1.6,
        },
    },
    # 2026-10 第78弾: 偽妊娠。未避妊雌犬の発情後6-12週に多発する生理的現象
    # （Gobello 2001 Theriogenology; Root Kustritz, Johnston Canine and Feline
    # Theriogenology）なのにチャットDBに無く、「お乳が出る」主訴が抽出ゼロだった。
    # 主訴ゲート設計（乳汁分泌が定義的徴候 — 乳腺の腫瘤のみは乳腺腫瘍ddx）。
    {
        "id": "pseudopregnancy",
        "prevalence_tier": "common",
        "name_ja": "偽妊娠（想像妊娠）",
        "name_en": "Pseudopregnancy (False Pregnancy / Galactorrhea)",
        "description_ja": "未避妊雌犬の発情後6-12週（黄体期の終わりにプロゲステロンが低下しプロラクチンが上昇する時期）に、妊娠していないのに乳腺の腫大・乳汁分泌・巣作り・おもちゃを子のように守る・食欲低下などがみられる生理的な状態です。多くは2-3週で自然に治まります。乳腺を舐めさせない（エリザベスカラー・冷罨法、温めたり搾ったりしない）のが基本で、症状が強い場合はカベルゴリン 5 µg/kg PO q24h×5-10日でプロラクチンを抑制します。妊娠の除外（超音波）と、乳腺のしこりが残る場合は乳腺腫瘍の鑑別、乳腺の発赤・熱感・疼痛は乳腺炎を疑います。繰り返す場合は発情休止期（乳汁分泌が治まってから）の避妊手術を検討します（Gobello 2001; Root Kustritz; Ettinger 8th ed）。",
        "description_en": "A physiological state in intact bitches 6-12 weeks after oestrus (as progesterone falls and prolactin rises at the end of dioestrus): mammary enlargement, milk production, nesting, mothering of toys and inappetence without pregnancy. Most cases resolve within 2-3 weeks. Prevent licking (collar, cool compresses — do not warm or express the glands); for marked signs give cabergoline 5 µg/kg PO q24h for 5-10 days to suppress prolactin. Rule out pregnancy (ultrasonography), investigate persistent nodules as mammary tumours, and suspect mastitis if the glands are red, hot or painful. For recurrent cases, spay in anoestrus once lactation has stopped (Gobello 2001; Root Kustritz; Ettinger 8th ed).",
        "symptoms": [
            "lactation",
            "mammary_swelling",
        ],
        "severity": "low",
        "recommended_tests": ["abdominal_ultrasound", "physical_exam"],
        "breed_risks": {},
    },
    # 2026-10 第73弾: 外傷性眼球脱出（眼球突出）。短頭種で軽微な外力・保定でも
    # 起こる眼科救急（Gilger, Slatter's 6th; Maggs; Pe'er 2021 Vet Ophthalmol —
    # 短頭種は視覚温存率が高い）。名前は犬モジュールと完全一致（疾患DBピボット着地）。
    {
        "id": "traumatic_proptosis",
        "prevalence_tier": "uncommon",
        "name_ja": "外傷性眼球脱出（眼球突出）",
        "name_en": "Traumatic Proptosis (Globe Prolapse)",
        "description_ja": "眼球が眼瞼の後方へ前方脱出し、まぶたが眼球の後ろで閉じて戻らなくなる眼科救急です。短頭種（パグ・シーズー・ペキニーズ・チワワ等）は眼窩が浅く、咬傷・交通事故だけでなく首輪の締め付けや保定でも起こります。来院までは濡らしたガーゼで角膜の乾燥を防ぎ、眼球を押し戻そうとしないよう指導。治療は全身麻酔下の外側眼角切開を併用した整復＋一時的瞼板縫合（10-14日）と抗菌・抗炎症療法。眼球破裂・外眼筋3本以上の断裂・視神経断裂例は眼球摘出。予後因子は対光反射（直接/間接）の有無と外眼筋断裂の数で、短頭種は非短頭種より視覚温存率が高い（Gilger, Slatter's 6th ed; Pe'er 2021）。",
        "description_en": "An ophthalmic emergency in which the globe displaces forward past the eyelids, which then close behind it. Brachycephalic breeds (pug, shih tzu, pekingese, chihuahua) have shallow orbits — proptosis follows not only bites and road trauma but collar pressure or restraint. Until arrival keep the cornea moist with wet gauze and never try to push the eye back. Treatment: reduction under general anesthesia (lateral canthotomy as needed) plus temporary tarsorrhaphy for 10-14 days with antimicrobial/anti-inflammatory therapy; enucleation for a ruptured globe, avulsion of three or more extraocular muscles or optic nerve transection. Prognostic factors are the pupillary light reflexes and the number of avulsed muscles; brachycephalics retain vision more often than other breeds (Gilger, Slatter's 6th ed; Pe'er 2021).",
        # Complaint-gated: eye redness/discharge belong to conjunctivitis ddx;
        # the entry matches on the defining sign only.
        "symptoms": [
            "eye_bulging",
        ],
        "severity": "high",
        "recommended_tests": ["ophthalmic_exam", "pupillary_light_reflex", "fluorescein_stain"],
        "breed_risks": {
            "pug": 3.0,
            "shih_tzu": 2.5,
            "pekingese": 2.5,
            "chihuahua": 1.8,
            "french_bulldog": 1.5,
        },
    },
    # 2026-10 第74弾: 亀頭包皮炎。未去勢雄犬の少量の黄緑色包皮分泌物（smegma）は
    # 生理的範囲だが、量の増加・悪臭・頻回の舐め・出血は細菌性亀頭包皮炎
    # （Johnston, Root Kustritz & Olson, Canine and Feline Theriogenology;
    # Ettinger 8th ed）。主訴ゲート設計（分泌物のみ）— 名前は犬モジュールと完全一致。
    {
        "id": "balanoposthitis",
        "prevalence_tier": "common",
        "name_ja": "亀頭包皮炎",
        "name_en": "Balanoposthitis",
        "description_ja": "包皮腔と亀頭粘膜の炎症で、未去勢・去勢済みを問わず雄犬に多い疾患です。少量の黄緑色の包皮分泌物（スメグマ）は成犬雄では生理的範囲ですが、量の増加・悪臭・頻繁な舐め・出血・包皮の腫脹は亀頭包皮炎を示します。原因は常在菌（大腸菌・ブドウ球菌・レンサ球菌等）の過剰増殖が主で、包皮内異物（草の芒）・腫瘍（可移植性性器肉腫・扁平上皮癌）・犬ヘルペスウイルス・アトピーが関与します。治療は包皮腔の洗浄（希釈クロルヘキシジン/ポビドンヨード）と原因除去で、全身抗菌薬は重度例・培養に基づいて使用。出血性分泌物では前立腺疾患・尿路出血・凝固障害を鑑別します（Johnston, Root Kustritz & Olson; Ettinger 8th ed）。",
        "description_en": "Inflammation of the preputial cavity and glans penis, common in both intact and neutered male dogs. A small amount of yellow-green preputial discharge (smegma) is physiological in adult males; increased volume, foul odor, frequent licking, bleeding or preputial swelling indicate balanoposthitis. Overgrowth of resident bacteria (E. coli, Staphylococcus, Streptococcus) is the usual cause, with preputial foreign bodies (grass awns), tumors (transmissible venereal tumor, SCC), canine herpesvirus and atopy contributing. Treatment is preputial lavage (dilute chlorhexidine/povidone-iodine) and removal of the cause; systemic antimicrobials for severe or culture-guided cases. Bloody discharge prompts work-up for prostatic disease, urinary tract hemorrhage and coagulopathy (Johnston, Root Kustritz & Olson; Ettinger 8th ed).",
        "symptoms": [
            "preputial_discharge",
        ],
        "severity": "low",
        "recommended_tests": ["fine_needle_aspirate", "urinalysis", "cbc"],
        "breed_risks": {},
    },
    # 2026-10 第74弾: 良性前立腺肥大症。6歳以上の未去勢雄の80%超に組織学的に存在
    # （Johnston 2000; Smith 2008 Theriogenology）。血様包皮分泌物（尿とは無関係の
    # 滴下）・血尿・排便時のしぶり（扁平便）が典型。名前は犬モジュールと完全一致。
    {
        "id": "benign_prostatic_hyperplasia",
        "prevalence_tier": "common",
        "name_ja": "良性前立腺肥大症",
        "name_en": "Benign Prostatic Hyperplasia (BPH)",
        "description_ja": "アンドロゲン（ジヒドロテストステロン）依存性の前立腺の加齢性肥大で、6歳以上の未去勢雄犬の80%超に組織学的に認められます。多くは無症状ですが、排尿と無関係な血様の包皮分泌物（滴下）・血尿・血精液症、排便時のしぶり・扁平便が典型的な主訴です。診断は直腸検査（左右対称・非疼痛性の腫大）と超音波検査、前立腺特異アルギニンエステラーゼ（CPSE）測定。去勢が根治的（数週間で50-70%縮小）、繁殖犬ではフィナステリドまたは酢酸オサテロンを使用します。発熱・疼痛を伴う場合は細菌性前立腺炎・膿瘍、非対称・去勢犬の腫大は前立腺癌を鑑別します（Johnston 2000; Smith 2008; Albouy 2008）。",
        "description_en": "Age-related androgen (dihydrotestosterone)-dependent prostatic enlargement, present histologically in over 80% of intact male dogs older than 6 years. Most cases are subclinical; typical complaints are bloody preputial dripping unrelated to urination, hematuria, hemospermia, and tenesmus or ribbon-like stools. Diagnosis: rectal palpation (symmetric, non-painful enlargement), ultrasonography and canine prostate-specific arginine esterase (CPSE). Castration is curative (50-70% size reduction within weeks); finasteride or osaterone acetate for breeding dogs. Fever or pain suggests bacterial prostatitis/abscess; asymmetric enlargement or enlargement in a neutered dog suggests prostatic carcinoma (Johnston 2000; Smith 2008; Albouy 2008).",
        "symptoms": [
            "preputial_discharge",
            "flat_stool",
        ],
        "severity": "low",
        "recommended_tests": ["ultrasound", "urinalysis", "fine_needle_aspirate"],
        "breed_risks": {},
    },
    # 2026-10 audit round 39: facial nerve paralysis. 「片方の耳だけ下がって
    # 顔が歪んでいます」 extracted zero symptoms — the characteristic unilateral
    # facial droop had neither a legacy symptom nor a disease. Idiopathic facial
    # nerve paralysis is the most common cause in dogs (~75%; cocker spaniels
    # predisposed), with otitis media-interna and hypothyroidism the main
    # identifiable causes (Ettinger 8th ed; Rossmeisl 2010). Name mirrors the
    # dog module entry ("Facial Nerve Paralysis") so the chat candidate card's
    # 「疾患DBで詳細を開く」 pivot lands exactly.
    {
        "id": "facial_nerve_paralysis",
        "prevalence_tier": "uncommon",
        "name_ja": "顔面神経麻痺",
        "name_en": "Facial Nerve Paralysis",
        "description_ja": "片側の耳・唇・まぶたが垂れ、顔が歪んで見える末梢神経障害です。まばたきができない（瞬目反射消失）・患側からのよだれ・食べこぼしが典型。犬では特発性が最多（約75%、コッカー・スパニエル好発）で、同定可能な原因としては中耳炎・内耳炎と甲状腺機能低下症が重要です。治療は基礎疾患の検索（耳鏡検査・甲状腺検査）と、瞬目不能による曝露性角膜炎を防ぐ人工涙液・眼軟膏が中心。特発例の多くは完全回復しませんが、筋拘縮により外観は時間とともに目立たなくなります（Ettinger 8th ed）。",
        "description_en": "A peripheral neuropathy producing a drooped ear, lip and eyelid on one side — the face looks asymmetric. Inability to blink (absent palpebral reflex), drooling and dropping food from the affected side are typical. Idiopathic disease is the most common cause in dogs (~75%; cocker spaniels predisposed); otitis media-interna and hypothyroidism are the key identifiable causes. Work-up targets the underlying cause (otoscopy, thyroid testing); treatment centers on tear replacement/lubricants to prevent exposure keratitis from the lost blink. Many idiopathic cases never fully recover, though contracture makes the asymmetry less obvious over time (Ettinger 8th ed).",
        # Complaint-gated: drooling / head signs are nonspecific (owned by
        # dental and vestibular ddx), so the entry matches only on its
        # defining sign — the facial droop itself (missing_teeth pattern).
        "symptoms": [
            "facial_droop",
        ],
        "severity": "moderate",
        "recommended_tests": [
            "neurological_exam",
            "otoscopy",
            "thyroid_panel",
            "schirmer_tear_test",
        ],
        "breed_risks": {
            "cocker_spaniel": 2.5,
            "beagle": 1.5,
            "pembroke_welsh_corgi": 1.4,
        },
    },
    # 2026-10 第69弾: 犬の出血性救急で最多の原発性血小板減少症が legacy DB に
    # 無く、「お腹に赤い点々がたくさん」が抽出ゼロ/無関係疾患に着地していた。
    # 主訴ゲート設計（点状出血のみ — 元気消失・鼻血は他疾患の所有物）。
    {
        "id": "immune_mediated_thrombocytopenia",
        "prevalence_tier": "uncommon",
        "name_ja": "免疫介在性血小板減少症（ITP）",
        "name_en": "Autoimmune Thrombocytopenia (ITP)",
        "description_ja": "抗血小板抗体により血小板が破壊され、皮膚・粘膜の点状出血/斑状出血、鼻出血、血便・メレナ、血尿を起こす救急疾患です。中年の雌犬に多く、コッカー・スパニエル、プードル、オールド・イングリッシュ・シープドッグが好発。血小板数は通常30,000/µL未満（自然出血は多くが20,000/µL未満）で、PT/aPTTは正常（DICとの鑑別点）。マダニ媒介感染症（エーリキア・アナプラズマ・バベシア）、薬剤、腫瘍による二次性を除外してから一次性と診断します。治療は免疫抑制量のグルココルチコイド（プレドニゾロン 2 mg/kg/日、大型犬は 50-60 mg/m²/日）が軸で、重症例はビンクリスチン 0.02 mg/kg IV 単回併用で血小板回復が早まり（Rozanski 2002）、ヒト免疫グロブリン（hIVIG）も選択肢。出血中は筋注・頸静脈穿刺を避け、重度貧血には輸血（Ettinger 8th ed; ACVIM consensus 2019）。",
        "description_en": "Antiplatelet antibodies destroy platelets, causing skin/mucosal petechiae and ecchymoses, epistaxis, melena/hematochezia and hematuria — a bleeding emergency. Middle-aged females are overrepresented (cocker spaniels, poodles, Old English sheepdogs). Platelet count is usually <30,000/µL (spontaneous bleeding mostly <20,000/µL) with normal PT/aPTT (distinguishing it from DIC). Secondary causes (tick-borne Ehrlichia/Anaplasma/Babesia, drugs, neoplasia) must be excluded before calling it primary. Treatment centers on immunosuppressive glucocorticoids (prednisolone 2 mg/kg/day; 50-60 mg/m²/day in large dogs); a single vincristine dose 0.02 mg/kg IV shortens time to platelet recovery in severe cases (Rozanski 2002), and human IVIG is an option. Avoid IM injections and jugular venipuncture while bleeding; transfuse for severe anemia (Ettinger 8th ed; ACVIM consensus 2019).",
        "symptoms": [
            "petechiae",
        ],
        "severity": "high",
        "recommended_tests": [
            "cbc",
            "blood_smear",
            "coagulation_panel",
            "tick_borne_serology",
        ],
        "breed_risks": {
            "cocker_spaniel": 2.0,
            "poodle": 1.6,
            "old_english_sheepdog": 1.8,
        },
    },
    # 2026-09 audit round 21: the post-estrus purulent-discharge + PU/PD
    # complaint (「陰部から膿が出る 水をよく飲む」) had no pyometra entry and no
    # vulvar-discharge vocabulary at all, so intestinal parasites / Cushing's
    # ranked first for the single most important intact-bitch emergency
    # (~19-25% of intact bitches by age 10 — Egenvall 2001; Hagman 2018).
    {
        "id": "pyometra",
        "prevalence_tier": "common",
        "name_ja": "子宮蓄膿症",
        "name_en": "Pyometra",
        "description_ja": "未避妊の中高齢雌犬で発情後1〜3ヶ月（黄体期）に好発する子宮内の細菌感染（大腸菌が最多）。多飲多尿・元気食欲低下・腹囲膨満が典型で、開放性では陰部から膿性分泌物、閉鎖性では分泌物がなく重症化しやすい。エンドトキシン血症から敗血症・腎障害へ進行しうる救急疾患です。診断は超音波検査（子宮内液体貯留）・血液検査（好中球増多・高グロブリン血症）。治療の第一選択は卵巣子宮全摘出術（OHE）＋輸液・広域抗菌薬（アンピシリン・スルバクタム等）。繁殖価値の高い個体に限りアグレプリストン等の内科的管理の報告がありますが再発率が高い（Ettinger 8th ed; Hagman 2018）。",
        "description_en": "Bacterial infection of the uterus (E. coli most common) of intact middle-aged bitches, typically 1-3 months post-estrus during diestrus. PU/PD, lethargy, inappetence and abdominal enlargement are classic; open-cervix cases show purulent vulvar discharge while closed-cervix cases lack discharge and deteriorate faster. Endotoxemia can progress to sepsis and renal injury — a surgical emergency. Diagnosis: ultrasound (intrauterine fluid), CBC (neutrophilia, hyperglobulinemia). Treatment of choice is ovariohysterectomy with fluids and broad-spectrum antibiotics (e.g. ampicillin-sulbactam); medical management (aglepristone) is reserved for valuable breeding bitches and carries high recurrence (Ettinger 8th ed; Hagman 2018).",
        # Discharge-gated on purpose: every systemic sign of pyometra (PU/PD,
        # vomiting, inappetence, distension) is nonspecific, and carrying any
        # of them let this small entry hijack endocrine/GI complaints on
        # precision (verified: PU/PD+weight-loss and vomiting+anorexia both
        # ranked pyometra first). The entry therefore matches ONLY on its
        # defining signs; the clusters below amplify it whenever discharge or
        # the intact/post-estrus context is stated with systemic signs (same
        # guard pattern as the testicular-tumor entry's feminization pair).
        # Round 59: intact_female_estrus added — the flag itself is gated
        # (extracted only on explicit 未避妊/発情後 statements), so closed-cervix
        # pyometra (no discharge, fastest deterioration) finally surfaces.
        "symptoms": [
            "vulvar_discharge",
            "intact_female_estrus",
        ],
        "severity": "emergency",
        "recommended_tests": ["ultrasound", "blood_test", "xray"],
        "breed_risks": {
            "golden_retriever": 1.5,
            "rough_collie": 1.5,
            "rottweiler": 1.5,
            "bernese_mountain_dog": 1.6,
            "cavalier_king_charles_spaniel": 1.4,
        },
    },
    # 2026-09 audit round 26: the legacy chat DB had ZERO food-toxicosis
    # entries, so 「玉ねぎ入りハンバーグを食べてしまった 元気がない 尿が赤い」
    # ranked urolithiasis/cystitis first for the single most common canine
    # food-toxicosis inquiry in Japan. The dog module (checkbox path) already
    # carries Onion/Garlic Toxicosis and Chocolate Toxicosis — names are kept
    # identical so the chat card's 疾患DBで詳細を開く pivot lands exactly.
    {
        "id": "allium_toxicosis",
        "prevalence_tier": "common",
        "name_ja": "タマネギ・ニンニク中毒",
        "name_en": "Onion/Garlic Toxicosis",
        "description_ja": "ネギ属（玉ねぎ・長ねぎ・ニラ・ニンニク）の有機硫黄化合物（N-プロピルジスルフィド等）が赤血球を酸化障害し、ハインツ小体形成→溶血性貧血を起こす食餌性中毒。加熱調理（ハンバーグ・すき焼き・味噌汁の具）でも毒性は失われません。摂取後1〜5日で元気消失・蒼白粘膜・赤〜茶色い尿（ヘモグロビン尿）・頻呼吸・嘔吐が出現。玉ねぎ約15〜30 g/kg（体重の0.5%）が中毒量の目安。特異的解毒薬はなく、摂取直後なら催吐・活性炭、以後は輸液と重症例で輸血（Cope 2005; Plumb's 10th ed）。数日遅れて発症するため「食べたが元気」でも経過観察が必要です。",
        "description_en": "Organosulfur compounds (N-propyl disulfide etc.) in Allium species (onion, leek, chive, garlic) oxidise red-cell membranes and hemoglobin — Heinz body formation and hemolytic anemia. Cooking does NOT inactivate the toxin (hamburger steak, sukiyaki, miso soup are classic Japanese sources). Lethargy, pale mucous membranes, red-brown urine (hemoglobinuria), tachypnea and vomiting appear 1-5 days after ingestion; ~15-30 g/kg of onion (0.5% of body weight) is the guideline toxic dose. No antidote: emesis/activated charcoal if recent, then fluids and transfusion for severe anemia (Cope 2005; Plumb's 10th ed). Because signs are delayed, monitor even an initially well dog.",
        # Ingestion-gated on purpose (pyometra guard pattern): every clinical
        # sign of allium toxicosis (lethargy, pale gums, pigmenturia, tachypnea)
        # is shared with IMHA/hemolytic anemia, and carrying them let this
        # entry hijack hemolysis complaints without any exposure history. The
        # entry matches ONLY on the stated ingestion; the clusters amplify it
        # whenever the exposure is reported alongside signs.
        "symptoms": [
            "onion_ingestion",
        ],
        "severity": "high",
        "recommended_tests": ["blood_test", "cbc", "urinalysis"],
        "breed_risks": {
            "shiba_inu": 1.4,
            "akita": 1.4,
        },
    },
    # 2026-12 audit round 59: the classic accidental-ingestion complaint
    # (「おもちゃの破片を飲み込んでしまい何度も吐く」) had no legacy entry, so it
    # ranked acute gastroenteritis/MCT first with no mention of obstruction.
    # Name mirrors the dog module's "Foreign Body Obstruction" so the chat
    # card's 疾患DBで詳細を開く pivot lands exactly.
    {
        "id": "gi_foreign_body",
        "prevalence_tier": "common",
        "name_ja": "消化管異物閉塞",
        "name_en": "Foreign Body Obstruction",
        "description_ja": "おもちゃ・靴下・石・果物の種・とうもろこしの芯などの誤飲による胃・腸管の閉塞。若齢犬と拾い食い癖のある犬に多く、頻回嘔吐（完全閉塞では飲水直後の嘔吐）・食欲廃絶・元気消失・腹部疼痛が典型です。ひも状異物（ひも・ストッキング）は腸管が手繰り寄せられ穿孔しやすく特に危険。診断はX線（不透過性異物・ガス貯留パターン）＋超音波、不明瞭ならバリウム造影または内視鏡。胃内で内視鏡摘出できない場合や腸閉塞は外科（胃切開・腸切開、壊死があれば腸切除吻合）。摂取直後の胃内滞留なら催吐で回収できることもありますが、尖った異物・腐食性物質では催吐禁忌です（Ettinger 8th ed; Hayes 2009 JSAP）。放置すると脱水・電解質異常から穿孔性腹膜炎に至る救急疾患です。",
        "description_en": "Gastric or intestinal obstruction from swallowed toys, socks, stones, fruit pits or corn cobs. Young dogs and indiscriminate eaters are over-represented. Repeated vomiting (immediately after drinking when obstruction is complete), anorexia, lethargy and abdominal pain are classic. Linear foreign bodies (string, stockings) plicate the bowel and perforate — especially dangerous. Diagnosis: radiographs (radiopaque object, gas patterns) plus ultrasound; contrast study or endoscopy when equivocal. Endoscopic retrieval for gastric objects when feasible, otherwise surgery (gastrotomy/enterotomy; resection-anastomosis for devitalised bowel). Emesis can retrieve a recently swallowed gastric object but is contraindicated for sharp or corrosive items (Ettinger 8th ed; Hayes 2009 JSAP). Untreated cases progress through dehydration and electrolyte derangement to septic peritonitis — an emergency.",
        # Ingestion-gated on purpose (allium/chocolate guard pattern): the
        # clinical signs (vomiting, anorexia, lethargy, abdominal pain) are
        # all nonspecific GI signs, and carrying them would let this entry
        # hijack every gastroenteritis complaint without any ingestion
        # history. The entry matches ONLY on the stated ingestion; the
        # clusters amplify it when vomiting accompanies the report.
        "symptoms": [
            "foreign_body_ingestion",
        ],
        "severity": "emergency",
        "recommended_tests": ["xray", "ultrasound", "blood_test"],
        "breed_risks": {
            "labrador_retriever": 1.5,
            "golden_retriever": 1.3,
            "french_bulldog": 1.3,
        },
    },
    {
        "id": "chocolate_toxicosis",
        "prevalence_tier": "common",
        "name_ja": "チョコレート中毒",
        "name_en": "Chocolate Toxicosis",
        "description_ja": "チョコレートのメチルキサンチン（テオブロミン・カフェイン）による中毒。犬はテオブロミン半減期が約17.5時間と長く蓄積しやすい。毒性はチョコの種類に依存（製菓用・ダーク >> ミルク >> ホワイト）。テオブロミン20 mg/kg超で嘔吐・下痢・多飲・落ち着きのなさ、40〜60 mg/kgで頻脈・不整脈・振戦、100 mg/kg超で痙攣・致死的。特異的解毒薬はなく、摂取2〜4時間以内の催吐＋活性炭（腸肝循環のため反復投与）、輸液、頻脈にβ遮断薬、振戦・痙攣に対症療法（Plumb's 10th ed; ASPCA APCC）。摂取量が分かる場合は本サイトの臨床計算機（チョコレート中毒）でリスク評価できます。",
        "description_en": "Methylxanthine (theobromine/caffeine) poisoning from chocolate. The canine theobromine half-life is ~17.5 h, so signs are prolonged. Toxicity depends on chocolate type (baking/dark >> milk >> white). >20 mg/kg theobromine causes vomiting, diarrhea, polydipsia and restlessness; 40-60 mg/kg tachycardia, arrhythmias and tremors; >100 mg/kg seizures and death. No antidote: emesis within 2-4 h plus repeated activated charcoal (enterohepatic recirculation), IV fluids, beta-blockers for tachyarrhythmias, symptomatic control of tremors/seizures (Plumb's 10th ed; ASPCA APCC). This site's clinical calculator (chocolate toxicity) estimates the risk band when the amount is known.",
        # Ingestion-gated on purpose (pyometra guard pattern): the systemic
        # signs (vomiting, tremors, seizures, tachypnea) are all nonspecific
        # and carrying them let this entry outrank idiopathic epilepsy for a
        # plain seizure complaint. The entry matches ONLY on the stated
        # ingestion; the clusters amplify it when signs accompany the report.
        "symptoms": [
            "chocolate_ingestion",
        ],
        "severity": "high",
        "recommended_tests": ["blood_test", "ecg"],
        "breed_risks": {},
    },
    # 2026-10 audit round 49: xylitol ingestion had no legacy chat entry, so
    # 「キシリトールガムを食べてしまいました」 extracted nothing. Name matches
    # the dog module's "Xylitol Poisoning" (疾患DBピボット着地).
    {
        "id": "xylitol_poisoning",
        "prevalence_tier": "common",
        "name_ja": "キシリトール中毒",
        "name_en": "Xylitol Poisoning",
        "description_ja": "シュガーレスガム・菓子・歯磨き剤・一部のピーナッツバター等に含まれるキシリトールによる中毒。犬では膵β細胞からの急速なインスリン分泌を起こし、0.1 g/kg超で摂取後10〜60分（ガム製剤では最長12時間遅延）に重度低血糖（嘔吐・脱力・運動失調・振戦・痙攣）、0.5 g/kg超で12〜72時間後に急性肝壊死・凝固障害をきたしうる。猫での毒性は確立されていない。無症状なら催吐を検討（低血糖・意識障害時は禁忌）、血糖を1〜2時間毎に12時間以上監視し、低血糖にはブドウ糖ボーラス後に2.5〜5%ブドウ糖CRI、肝毒性量では肝酵素・凝固系を72時間追跡しN-アセチルシステイン・SAMe等の肝保護を行う。活性炭はキシリトールをほとんど吸着しない（Dunayer 2006 JAVMA; Plumb's 10th ed; ASPCA APCC）。「食べたが今は元気」でも直ちに受診が必要です。",
        "description_en": "Poisoning by xylitol in sugar-free gum, candy, toothpaste and some peanut butters. In dogs it triggers rapid insulin release from pancreatic beta cells: >0.1 g/kg causes severe hypoglycemia (vomiting, weakness, ataxia, tremors, seizures) within 10-60 min (up to 12 h with gum), and >0.5 g/kg can cause acute hepatic necrosis and coagulopathy at 12-72 h. Toxicity in cats is not established. Consider emesis only in an asymptomatic dog (contraindicated with hypoglycemia or altered mentation); monitor blood glucose every 1-2 h for at least 12 h, treat hypoglycemia with a dextrose bolus followed by a 2.5-5% dextrose CRI, and at hepatotoxic doses follow liver enzymes and coagulation for 72 h with hepatoprotectants (N-acetylcysteine, SAMe). Activated charcoal binds xylitol poorly (Dunayer 2006 JAVMA; Plumb's 10th ed; ASPCA APCC). Even an initially well dog needs immediate veterinary assessment.",
        # Ingestion-gated (chocolate/grape pattern): hypoglycemic signs are
        # nonspecific and must not hijack plain seizure complaints.
        "symptoms": [
            "xylitol_ingestion",
        ],
        "severity": "high",
        "recommended_tests": ["blood_test"],
        "breed_risks": {},
    },
    {
        "id": "grape_raisin_toxicosis",
        "prevalence_tier": "common",
        "name_ja": "ブドウ・レーズン中毒",
        "name_en": "Grape/Raisin Toxicosis",
        "description_ja": "ブドウ・レーズン（干しぶどう・カラント含む）の摂取による特発性急性腎障害（AKI）。毒性成分は酒石酸と特定されつつあり（2021年ASPCA APCC）、感受性は個体差が大きく安全量は確立されていない — 少量でも致死的になりうる。摂取後6〜12時間で嘔吐・食欲不振・元気消失、24〜72時間で乏尿性腎不全へ進行しうる。特異的解毒薬はなく、摂取2時間以内の催吐＋活性炭、その後48〜72時間の積極的輸液（維持量の2〜3倍）と尿量モニタリングが予後を決める（Plumb's 10th ed; ASPCA APCC）。パン・ケーキ・レーズンパン等の加工品も同様に危険。「食べたが今は元気」でも受診が必要です。",
        "description_en": "Idiosyncratic acute kidney injury (AKI) after ingestion of grapes or raisins (including sultanas and currants). Tartaric acid has been implicated as the toxic principle (ASPCA APCC 2021); individual sensitivity varies widely and NO safe dose is established — small amounts can be fatal. Vomiting, anorexia and lethargy appear within 6-12 h; oliguric renal failure may follow at 24-72 h. There is no antidote: emesis + activated charcoal within 2 h, then aggressive IV fluids (2-3× maintenance) for 48-72 h with urine-output monitoring determine the outcome (Plumb's 10th ed; ASPCA APCC). Baked goods (raisin bread, cakes) are equally dangerous. Even an initially well dog needs veterinary assessment.",
        # Ingestion-gated on purpose (allium/chocolate guard pattern): the
        # systemic signs (vomiting, anorexia, lethargy, oliguria) are all
        # nonspecific — carrying them would let this entry hijack plain GI
        # complaints. The entry matches ONLY on the stated ingestion.
        "symptoms": [
            "grape_ingestion",
        ],
        "severity": "high",
        "recommended_tests": ["blood_test", "urinalysis", "ultrasound"],
        "breed_risks": {},
    },
    # 2026-09 audit round 29: the legacy chat DB had NO leptospirosis entry,
    # so the classic zoonotic presentation (fever + jaundice + PU/PD after
    # river/stagnant-water exposure) ranked hepatopathy/IMHA only and the
    # water-contact history was never used. Name matches the dog module's
    # "Leptospirosis" so the chat card's 疾患DBで詳細を開く pivot lands.
    # 2026-10 第79弾: 熱中症。夏季の犬の救急で最頻クラスなのにチャットDBに無く、
    # 「暑い日に散歩したらぐったりして呼吸が荒い」が僧帽弁閉鎖不全症1位だった。
    # 暑熱曝露フラグ・ゲート設計（パンティング・虚脱・嘔吐は心肺/消化器ddxの所有物）。
    # 名前は犬モジュール「Heat Stroke」と完全一致（疾患DBピボット着地）。
    {
        "id": "heat_stroke",
        "prevalence_tier": "common",
        "name_ja": "熱中症",
        "name_en": "Heat Stroke",
        "description_ja": "暑熱環境（炎天下の散歩・駐車中の車内・高温多湿の室内）で体温調節が破綻し、直腸温が41℃を超えて多臓器不全に至りうる救急疾患です。短頭種・肥満犬・高齢犬・厚い被毛の犬で起こりやすく、激しいパンティング・流涎・虚脱・嘔吐/下痢（血便）・痙攣・意識障害がみられます。来院前の冷却（常温の水で全身を濡らし送風 — 氷水は末梢血管収縮で逆効果）が死亡率を大きく下げ（Hall 2020 Sci Rep）、39.5℃前後で冷却を止めます（過冷却の防止）。院内では輸液・酸素・血糖/凝固（DIC）・腎機能・神経症状の監視を行い、症状が軽く見えても24時間以内の悪化（DIC・急性腎障害）があるため必ず受診を指示します（Bruchim 2006 JVIM; Ettinger 8th ed）。",
        "description_en": "An emergency in which thermoregulation fails in a hot environment (exercise in hot weather, a parked car, a hot humid room); rectal temperature above 41°C can lead to multi-organ failure. Brachycephalic, obese, senior and heavy-coated dogs are at higher risk. Signs: intense panting, drooling, collapse, vomiting/diarrhoea (haemorrhagic), seizures and altered mentation. Pre-hospital cooling (wet the whole body with tap-temperature water and fan — ice water causes peripheral vasoconstriction and is counter-productive) markedly lowers mortality (Hall 2020 Sci Rep); stop active cooling at about 39.5°C to avoid overshoot. In hospital: fluids, oxygen and monitoring of glucose, coagulation (DIC), renal function and neurological status. Advise examination even when the dog seems to recover — DIC and AKI can develop within 24 h (Bruchim 2006 JVIM; Ettinger 8th ed).",
        # Exposure-gated: panting/collapse/vomiting alone belong to the
        # cardiopulmonary and GI differentials.
        "symptoms": [
            "heat_exposure",
        ],
        "severity": "high",
        "recommended_tests": ["physical_exam", "blood_test", "cbc", "coagulation_profile"],
        "breed_risks": {
            "french_bulldog": 3.0,
            "english_bulldog": 3.0,
            "pug": 2.5,
            "golden_retriever": 1.5,
            "labrador_retriever": 1.5,
        },
    },
    # 2026-10 第80弾: 胃十二指腸潰瘍（黒色便・吐血）。犬の上部消化管出血の主因
    # （NSAIDs・ステロイド併用、肝/腎疾患、肥満細胞腫、副腎皮質機能低下症、
    # 低灌流 — Marks 2018 ACVIM consensus）。黒色便ゲート設計（嘔吐単独は急性胃腸炎
    # のまま）。名前は犬モジュール「Gastric Ulcer」と完全一致（疾患DBピボット着地）。
    {
        "id": "gastroduodenal_ulcer",
        "prevalence_tier": "common",
        "name_ja": "胃潰瘍",
        "name_en": "Gastric Ulcer",
        "description_ja": "胃・十二指腸粘膜の潰瘍で、黒色便（タール便・メレナ）・吐血（コーヒー残渣様の嘔吐物）・貧血・腹痛が典型徴候です。原因はNSAIDs（特にステロイドとの併用・過量・休薬期間なしの切替）、肝疾患・腎疾患、肥満細胞腫（ヒスタミン）、ガストリノーマ、副腎皮質機能低下症、ショック・低灌流。治療は原因薬の中止、オメプラゾール1 mg/kg PO q12h（H2遮断薬より優れる — Marks 2018 ACVIM consensus statement）、スクラルファート0.5-1 g/頭 PO q8h（他剤と2時間ずらす）、輸液と貧血の評価。吐血・虚脱・急な腹痛（穿孔の疑い）は救急です。",
        "description_en": "Gastric/duodenal mucosal ulceration presenting with melena (black tarry stool), haematemesis (coffee-ground vomitus), anaemia and abdominal pain. Causes: NSAIDs (especially combined with corticosteroids, overdose, or switching without a washout), hepatic and renal disease, mast cell tumour (histamine), gastrinoma, hypoadrenocorticism, shock/hypoperfusion. Treatment: stop the offending drug; omeprazole 1 mg/kg PO q12h (superior to H2 blockers — Marks 2018 ACVIM consensus statement); sucralfate 0.5-1 g/dog PO q8h (separate from other drugs by 2 h); fluids and anaemia assessment. Haematemesis, collapse or sudden abdominal pain (suspected perforation) is an emergency.",
        # Melena-gated: vomiting / anorexia alone belong to the acute
        # gastroenteritis differential.
        "symptoms": [
            "black_tarry_stool",
        ],
        "severity": "high",
        "recommended_tests": ["cbc", "blood_test", "fecal_exam", "abdominal_ultrasound"],
        "breed_risks": {},
    },
    {
        "id": "leptospirosis",
        "prevalence_tier": "uncommon",
        "name_ja": "レプトスピラ症",
        "name_en": "Leptospirosis",
        "description_ja": "病原性レプトスピラ（Leptospira interrogans 各血清型）によるスピロヘータ感染症で、人獣共通感染症（届出対象）。感染動物（特にネズミ等の齧歯類）の尿で汚染された川・水たまり・田んぼの水との接触や飲水で経皮・経粘膜感染する。腎臓と肝臓が主要標的で、発熱・元気消失・嘔吐に続き、黄疸・多飲多尿〜乏尿（急性腎障害）・褐色尿が出現する。診断はMAT抗体価ペア血清とPCR。治療は早期のドキシサイクリン5 mg/kg PO/IV q12h（急性期はアンピシリン静注→回復後ドキシサイクリン2週間で腎保菌を除去）と積極的輸液。人にも感染するため、尿の取り扱いは手袋着用（Sykes 2011 ACVIM consensus; Greene 4th ed）。ワクチンで主要血清型は予防可能。",
        "description_en": "Zoonotic spirochete infection (Leptospira interrogans serovars, notifiable). Dogs are infected through skin/mucosa contact with — or drinking of — river, puddle or paddy water contaminated by the urine of reservoir hosts (especially rodents). Kidney and liver are the main targets: fever, lethargy and vomiting are followed by jaundice, PU/PD progressing to oliguric acute kidney injury, and dark urine. Diagnosis: paired MAT titers and PCR. Treatment: early doxycycline 5 mg/kg PO/IV q12h (IV ampicillin in the acute phase, then a 2-week doxycycline course to clear renal carriage) with aggressive IV fluids. Handle urine with gloves — humans are susceptible (Sykes 2011 ACVIM consensus; Greene 4th ed). Vaccination covers the major serovars.",
        # Carries the systemic triad on purpose (unlike the ingestion-gated
        # toxicoses): fever + jaundice + PU/PD IS the textbook leptospirosis
        # presentation and belongs in that differential even without a stated
        # exposure. The exposure flag and clusters push it to the top when
        # the water-contact history is reported.
        "symptoms": [
            "stagnant_water_exposure",
            "fever",
            "jaundice",
            "excessive_thirst",
            "vomiting",
            "dark_urine",
        ],
        "severity": "high",
        "recommended_tests": ["blood_test", "cbc", "urinalysis"],
        "breed_risks": {},
    },
]

DISEASE_MAP = {d["id"]: d for d in DISEASES}

# ---------------------------------------------------------------------------
# BREED-SPECIFIC GENETIC TESTS AND SCREENING RECOMMENDATIONS (58 breeds)
# ---------------------------------------------------------------------------

BREED_GENETIC_TESTS = {
    "french_bulldog": {
        "name_ja": "フレンチ・ブルドッグ",
        "name_en": "French Bulldog",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "JHC (Juvenile Hereditary Cataracts - HSF4)",
            "CMR1 (Canine Multifocal Retinopathy 1)",
            "HUU (Hyperuricosuria - SLC2A9)",
            "CDDY/CDPA (Chondrodystrophy & Chondrodysplasia - FGF4 retrogene)",
        ],
        "screening_recommendations": [
            "OFA Cardiac Evaluation",
            "OFA Patellar Evaluation",
            "OFA Eye Certification (CERF/CAER)",
            "BOAS Assessment",
            "Spinal Radiographs",
        ],
    },
    "english_bulldog": {
        "name_ja": "イングリッシュ・ブルドッグ",
        "name_en": "English Bulldog",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "HUU (Hyperuricosuria - SLC2A9)",
            "CMR1 (Canine Multifocal Retinopathy 1)",
            "Cystinuria (SLC3A1)",
            "HNPK (Hereditary Nasal Parakeratosis - SUV39H2)",
        ],
        "screening_recommendations": [
            "OFA Cardiac Evaluation",
            "OFA Patellar Evaluation",
            "OFA Tracheal Hypoplasia Radiograph",
            "BOAS Assessment",
            "OFA Eye Certification",
        ],
    },
    "pug": {
        "name_ja": "パグ",
        "name_en": "Pug",
        "dna_tests": [
            "PDE (Pug Dog Encephalitis - NME marker panel)",
            "DM (Degenerative Myelopathy - SOD1)",
            "PKD (Pyruvate Kinase Deficiency - PKLR)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "BOAS Assessment",
        ],
    },
    "boston_terrier": {
        "name_ja": "ボストン・テリア",
        "name_en": "Boston Terrier",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "JHC (Juvenile Hereditary Cataracts - HSF4)",
            "HNPK (Hereditary Nasal Parakeratosis)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Eye Certification",
            "BAER Hearing Test",
            "OFA Cardiac Evaluation",
        ],
    },
    "cavalier_king_charles": {
        "name_ja": "キャバリア・キング・チャールズ・スパニエル",
        "name_en": "Cavalier King Charles Spaniel",
        "dna_tests": [
            "EFS (Episodic Falling Syndrome - BCAN)",
            "CC/DE (Curly Coat / Dry Eye Syndrome - FAM83H)",
            "DM (Degenerative Myelopathy - SOD1)",
            "CKCSID (Macrothrombocytopenia - TUBB1)",
        ],
        "screening_recommendations": [
            "Annual Cardiac Auscultation & Echocardiogram (MVD Protocol)",
            "MRI for Syringomyelia/Chiari Malformation",
            "OFA Patellar Evaluation",
            "OFA Eye Certification",
        ],
    },
    "golden_retriever": {
        "name_ja": "ゴールデン・レトリーバー",
        "name_en": "Golden Retriever",
        "dna_tests": [
            "PRA1 (GR_PRA1 - SLC4A3)",
            "PRA2 (GR_PRA2 - TTC8)",
            "ICT (Ichthyosis - PNPLA1)",
            "DM (Degenerative Myelopathy - SOD1)",
            "NCL (Neuronal Ceroid Lipofuscinosis - CLN5)",
            "MD (Muscular Dystrophy - DMD, for males)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Cardiac Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
        ],
    },
    "labrador_retriever": {
        "name_ja": "ラブラドール・レトリーバー",
        "name_en": "Labrador Retriever",
        "dna_tests": [
            "PRA-prcd (Progressive Rod-Cone Degeneration - PRCD)",
            "EIC (Exercise-Induced Collapse - DNM1)",
            "CNM (Centronuclear Myopathy - PTPLA)",
            "HNPK (Hereditary Nasal Parakeratosis - SUV39H2)",
            "DM (Degenerative Myelopathy - SOD1)",
            "SD2 (Skeletal Dysplasia 2 - COL11A2)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Eye Certification",
            "OFA Cardiac Evaluation",
        ],
    },
    "german_shepherd": {
        "name_ja": "ジャーマン・シェパード",
        "name_en": "German Shepherd Dog",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "MDR1 (Multi-Drug Resistance - ABCB1)",
            "Hemophilia A (Factor VIII)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Cardiac Evaluation",
            "DM DNA Test",
            "OFA Temperament Test",
        ],
    },
    "dachshund": {
        "name_ja": "ダックスフンド",
        "name_en": "Dachshund",
        "dna_tests": [
            "PRA-cord1 (Cone-Rod Dystrophy 1 - RPGRIP1)",
            "DM (Degenerative Myelopathy - SOD1)",
            "CDDY/IVDD (Chondrodystrophy - FGF4 retrogene on CFA12)",
            "Lafora Disease (NHLRC1)",
            "NCL (Neuronal Ceroid Lipofuscinosis - TPP1/CLN2)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Eye Certification",
            "OFA Cardiac Evaluation",
            "Spinal Radiographs",
        ],
    },
    "beagle": {
        "name_ja": "ビーグル",
        "name_en": "Beagle",
        "dna_tests": [
            "MLS (Musladin-Lueke Syndrome - ADAMTSL2)",
            "FVII Deficiency (Factor VII - F7)",
            "IGS (Imerslund-Grasbeck Syndrome - CUBN)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Cardiac Evaluation",
            "OFA Thyroid Evaluation",
        ],
    },
    "boxer": {
        "name_ja": "ボクサー",
        "name_en": "Boxer",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "ARVC (Arrhythmogenic Right Ventricular Cardiomyopathy - Striatin gene)",
        ],
        "screening_recommendations": [
            "OFA Cardiac Evaluation (Holter Monitor recommended)",
            "OFA Hip Evaluation",
            "OFA Thyroid Evaluation",
            "OFA Eye Certification",
            "AS (Aortic Stenosis) Echocardiogram Screening",
        ],
    },
    "rottweiler": {
        "name_ja": "ロットワイラー",
        "name_en": "Rottweiler",
        "dna_tests": [
            "JLPP (Juvenile Laryngeal Paralysis and Polyneuropathy - RAB3GAP1)",
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Cardiac Evaluation",
            "OFA Eye Certification",
        ],
    },
    "doberman": {
        "name_ja": "ドーベルマン",
        "name_en": "Doberman Pinscher",
        "dna_tests": [
            "vWD Type 1 (Von Willebrand Disease - VWF)",
            "DM (Degenerative Myelopathy - SOD1)",
            "PHPV (Persistent Hyperplastic Primary Vitreous)",
            "Narcolepsy (HCRTR2)",
        ],
        "screening_recommendations": [
            "Annual DCM Screening (Echocardiogram + Holter Monitor)",
            "OFA Cardiac Evaluation",
            "OFA Hip Evaluation",
            "OFA Thyroid Evaluation",
            "OFA Eye Certification",
        ],
    },
    "great_dane": {
        "name_ja": "グレート・デーン",
        "name_en": "Great Dane",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Cardiac Evaluation (DCM Screening)",
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
            "Gastropexy Discussion (GDV Prevention)",
        ],
    },
    "bernese_mountain_dog": {
        "name_ja": "バーニーズ・マウンテン・ドッグ",
        "name_en": "Bernese Mountain Dog",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1A and SOD1B)",
            "vWD Type 1 (Von Willebrand Disease - VWF)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Cardiac Evaluation",
            "OFA Eye Certification",
            "Histiocytic Sarcoma Awareness Screening",
        ],
    },
    "siberian_husky": {
        "name_ja": "シベリアン・ハスキー",
        "name_en": "Siberian Husky",
        "dna_tests": [
            "PRA-XL (X-Linked PRA - RPGR)",
            "DINGS (Canine Deafness marker)",
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification (Annual)",
            "OFA Cardiac Evaluation",
        ],
    },
    "poodle": {
        "name_ja": "プードル",
        "name_en": "Poodle (Standard / Miniature / Toy)",
        "dna_tests": [
            "PRA-prcd (Progressive Rod-Cone Degeneration - PRCD)",
            "vWD Type 1 (Von Willebrand Disease - VWF)",
            "DM (Degenerative Myelopathy - SOD1)",
            "NE (Neonatal Encephalopathy - ATF2)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Patellar Evaluation (Miniature/Toy)",
            "SA (Sebaceous Adenitis) Skin Biopsy Screening",
            "OFA Cardiac Evaluation",
        ],
    },
    "yorkshire_terrier": {
        "name_ja": "ヨークシャー・テリア",
        "name_en": "Yorkshire Terrier",
        "dna_tests": [
            "PLL (Primary Lens Luxation - ADAMTS17)",
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Eye Certification",
            "Legg-Calve-Perthes Radiograph Screening",
            "Bile Acids Test (Liver Shunt Screening)",
        ],
    },
    "chihuahua": {
        "name_ja": "チワワ",
        "name_en": "Chihuahua",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Cardiac Evaluation",
            "OFA Eye Certification",
            "Molera Assessment",
        ],
    },
    "shih_tzu": {
        "name_ja": "シー・ズー",
        "name_en": "Shih Tzu",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "PRA-prcd (Progressive Rod-Cone Degeneration - PRCD)",
            "HNPK (Hereditary Nasal Parakeratosis)",
        ],
        "screening_recommendations": [
            "OFA Eye Certification",
            "OFA Patellar Evaluation",
            "OFA Hip Evaluation",
        ],
    },
    "maltese": {
        "name_ja": "マルチーズ",
        "name_en": "Maltese",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "PRA-prcd (Progressive Rod-Cone Degeneration - PRCD)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Cardiac Evaluation",
            "Bile Acids Test (Liver Shunt Screening)",
            "OFA Eye Certification",
        ],
    },
    "pomeranian": {
        "name_ja": "ポメラニアン",
        "name_en": "Pomeranian",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "PRA-prcd (Progressive Rod-Cone Degeneration - PRCD)",
            "GR-PRA1 linkage (check breeder testing)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Cardiac Evaluation",
            "OFA Eye Certification",
            "Alopecia X Awareness Evaluation",
        ],
    },
    "cocker_spaniel": {
        "name_ja": "コッカー・スパニエル",
        "name_en": "Cocker Spaniel (American / English)",
        "dna_tests": [
            "PRA-prcd (Progressive Rod-Cone Degeneration - PRCD)",
            "FN (Familial Nephropathy - COL4A4)",
            "PFK Deficiency (Phosphofructokinase - PFKM)",
            "EIC (Exercise-Induced Collapse - DNM1)",
        ],
        "screening_recommendations": [
            "OFA Eye Certification (Annual)",
            "OFA Hip Evaluation",
            "OFA Patellar Evaluation",
            "OFA Cardiac Evaluation",
            "OFA Thyroid Evaluation",
        ],
    },
    "springer_spaniel": {
        "name_ja": "スプリンガー・スパニエル",
        "name_en": "English Springer Spaniel",
        "dna_tests": [
            "PFK Deficiency (Phosphofructokinase - PFKM)",
            "PRA-cord1 (Cone-Rod Dystrophy - RPGRIP1)",
            "FN (Familial Nephropathy - COL4A4)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Cardiac Evaluation",
            "PFK DNA Testing",
        ],
    },
    "border_collie": {
        "name_ja": "ボーダー・コリー",
        "name_en": "Border Collie",
        "dna_tests": [
            "CEA (Collie Eye Anomaly - NHEJ1)",
            "TNS (Trapped Neutrophil Syndrome - VPS13B)",
            "NCL (Neuronal Ceroid Lipofuscinosis - CLN5)",
            "IGS (Imerslund-Grasbeck Syndrome - CUBN)",
            "MDR1 (Multi-Drug Resistance - ABCB1)",
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Cardiac Evaluation",
        ],
    },
    "australian_shepherd": {
        "name_ja": "オーストラリアン・シェパード",
        "name_en": "Australian Shepherd",
        "dna_tests": [
            "CEA (Collie Eye Anomaly - NHEJ1)",
            "MDR1 (Multi-Drug Resistance - ABCB1)",
            "HSF4 (Hereditary Cataracts - HSF4)",
            "PRA-prcd (Progressive Rod-Cone Degeneration - PRCD)",
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Eye Certification",
        ],
    },
    "shetland_sheepdog": {
        "name_ja": "シェットランド・シープドッグ",
        "name_en": "Shetland Sheepdog",
        "dna_tests": [
            "CEA (Collie Eye Anomaly - NHEJ1)",
            "MDR1 (Multi-Drug Resistance - ABCB1)",
            "vWD Type 3 (Von Willebrand Disease - VWF)",
            "DM (Degenerative Myelopathy - SOD1)",
            "DMS (Dermatomyositis - PAN2/MAP3K7CL)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
        ],
    },
    "corgi": {
        "name_ja": "ウェルシュ・コーギー",
        "name_en": "Pembroke Welsh Corgi",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "vWD Type 1 (Von Willebrand Disease - VWF)",
            "EIC (Exercise-Induced Collapse - DNM1)",
            "PRA-rcd3 (Rod-Cone Dysplasia 3 - PDE6A)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Cardiac Evaluation",
        ],
    },
    "basset_hound": {
        "name_ja": "バセット・ハウンド",
        "name_en": "Basset Hound",
        "dna_tests": [
            "POAG (Primary Open Angle Glaucoma - ADAMTS10)",
            "Thrombopathia (RASGRP1)",
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Eye Certification",
            "OFA Hip Evaluation",
            "OFA Cardiac Evaluation",
            "Platelet Function Screening",
        ],
    },
    "bloodhound": {
        "name_ja": "ブラッドハウンド",
        "name_en": "Bloodhound",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Cardiac Evaluation",
            "OFA Eye Certification",
        ],
    },
    "weimaraner": {
        "name_ja": "ワイマラナー",
        "name_en": "Weimaraner",
        "dna_tests": [
            "HUU (Hyperuricosuria - SLC2A9)",
            "DM (Degenerative Myelopathy - SOD1)",
            "SD (Spinal Dysraphism - NKX2-8)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
            "Hypertrophic Osteodystrophy Awareness",
        ],
    },
    "irish_setter": {
        "name_ja": "アイリッシュ・セッター",
        "name_en": "Irish Setter",
        "dna_tests": [
            "PRA-rcd1 (Rod-Cone Dysplasia 1 - PDE6B)",
            "CLAD (Canine Leukocyte Adhesion Deficiency - ITGB2)",
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
            "OFA Cardiac Evaluation",
        ],
    },
    "dalmatian": {
        "name_ja": "ダルメシアン",
        "name_en": "Dalmatian",
        "dna_tests": [
            "HUU (Hyperuricosuria - SLC2A9)",
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "BAER Hearing Test (Bilateral)",
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Cardiac Evaluation",
            "Urinalysis Monitoring for Urate Crystals",
        ],
    },
    "akita": {
        "name_ja": "秋田犬",
        "name_en": "Akita",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
            "VKH-like Syndrome Awareness (Uveodermatologic)",
        ],
    },
    "shiba_inu": {
        "name_ja": "柴犬",
        "name_en": "Shiba Inu",
        "dna_tests": [
            "GM1 Gangliosidosis (GLB1)",
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Eye Certification",
            "OFA Hip Evaluation",
        ],
    },
    "chow_chow": {
        "name_ja": "チャウチャウ",
        "name_en": "Chow Chow",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
        ],
    },
    "shar_pei": {
        "name_ja": "シャー・ペイ",
        "name_en": "Chinese Shar-Pei",
        "dna_tests": [
            "SPAID (Shar-Pei Autoinflammatory Disease - HAS2/MTBP region)",
            "DM (Degenerative Myelopathy - SOD1)",
            "PLL (Primary Lens Luxation - ADAMTS17)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Eye Certification",
            "OFA Patellar Evaluation",
            "Shar-Pei Fever Monitoring",
        ],
    },
    "west_highland_terrier": {
        "name_ja": "ウエスト・ハイランド・ホワイト・テリア",
        "name_en": "West Highland White Terrier",
        "dna_tests": [
            "CMO (Craniomandibular Osteopathy marker)",
            "GCT (Globoid Cell Leukodystrophy - GALC)",
            "DM (Degenerative Myelopathy - SOD1)",
            "PKD (Pyruvate Kinase Deficiency - PKLR)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Eye Certification",
            "OFA Hip Evaluation",
            "Westie Lung Disease (IPF) Awareness",
        ],
    },
    "scottish_terrier": {
        "name_ja": "スコティッシュ・テリア",
        "name_en": "Scottish Terrier",
        "dna_tests": [
            "vWD Type 3 (Von Willebrand Disease - VWF)",
            "CMO (Craniomandibular Osteopathy marker)",
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Eye Certification",
            "vWD DNA Testing (Pre-Surgical Coagulation Screening)",
        ],
    },
    "bull_terrier": {
        "name_ja": "ブル・テリア",
        "name_en": "Bull Terrier",
        "dna_tests": [
            "PKD (Polycystic Kidney Disease - PKD1)",
            "LAD (Lethal Acrodermatitis - MKLN1)",
            "PLL (Primary Lens Luxation - ADAMTS17)",
        ],
        "screening_recommendations": [
            "OFA Cardiac Evaluation",
            "OFA Patellar Evaluation",
            "UPC Ratio Screening (Kidney Disease)",
            "OFA Eye Certification",
            "BAER Hearing Test",
        ],
    },
    "staffordshire_terrier": {
        "name_ja": "アメリカン・スタッフォードシャー・テリア",
        "name_en": "American Staffordshire Terrier",
        "dna_tests": [
            "NCL (Neuronal Ceroid Lipofuscinosis - CLN6/ARSG)",
            "HC (Hereditary Cataracts - HSF4)",
            "DM (Degenerative Myelopathy - SOD1)",
            "L-2-HGA (L-2-Hydroxyglutaric Aciduria - L2HGDH)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Cardiac Evaluation",
            "OFA Elbow Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
        ],
    },
    "pit_bull": {
        "name_ja": "アメリカン・ピット・ブル・テリア",
        "name_en": "American Pit Bull Terrier",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "NCL (Neuronal Ceroid Lipofuscinosis)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Cardiac Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
        ],
    },
    "miniature_schnauzer": {
        "name_ja": "ミニチュア・シュナウザー",
        "name_en": "Miniature Schnauzer",
        "dna_tests": [
            "MAC (Mycobacterium Avium Complex susceptibility - CARD15/SLC11A1)",
            "PRA Type A (Miniature Schnauzer - PPT1)",
            "DM (Degenerative Myelopathy - SOD1)",
            "Factor VII Deficiency (F7)",
        ],
        "screening_recommendations": [
            "OFA Eye Certification",
            "OFA Cardiac Evaluation",
            "Fasting Lipid Panel (Hyperlipidemia Screening)",
            "Urinalysis (Urolithiasis Screening)",
        ],
    },
    "giant_schnauzer": {
        "name_ja": "ジャイアント・シュナウザー",
        "name_en": "Giant Schnauzer",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "Factor VII Deficiency (F7)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
            "OFA Cardiac Evaluation",
        ],
    },
    "newfoundland": {
        "name_ja": "ニューファンドランド",
        "name_en": "Newfoundland",
        "dna_tests": [
            "Cystinuria Type I (SLC3A1)",
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "OFA Cardiac Evaluation (Subvalvular Aortic Stenosis Screening)",
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Eye Certification",
            "Cystinuria DNA Testing",
        ],
    },
    "saint_bernard": {
        "name_ja": "セント・バーナード",
        "name_en": "Saint Bernard",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "Factor XI Deficiency (F11)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Cardiac Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
        ],
    },
    "irish_wolfhound": {
        "name_ja": "アイリッシュ・ウルフハウンド",
        "name_en": "Irish Wolfhound",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "Annual DCM Screening (Echocardiogram)",
            "OFA Cardiac Evaluation",
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Eye Certification",
            "Portosystemic Shunt Bile Acids Screening",
            "Osteosarcoma Awareness Monitoring",
        ],
    },
    "scottish_deerhound": {
        "name_ja": "スコティッシュ・ディアハウンド",
        "name_en": "Scottish Deerhound",
        "dna_tests": [
            "Factor VII Deficiency (F7)",
            "DM (Degenerative Myelopathy - SOD1)",
        ],
        "screening_recommendations": [
            "DCM Screening (Echocardiogram)",
            "OFA Cardiac Evaluation",
            "OFA Eye Certification",
            "Osteosarcoma Awareness Monitoring",
        ],
    },
    "bichon_frise": {
        "name_ja": "ビション・フリーゼ",
        "name_en": "Bichon Frise",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "PRA-prcd (Progressive Rod-Cone Degeneration - PRCD)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Eye Certification",
            "OFA Hip Evaluation",
            "OFA Cardiac Evaluation",
        ],
    },
    "havanese": {
        "name_ja": "ハバニーズ",
        "name_en": "Havanese",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "PRA-prcd (Progressive Rod-Cone Degeneration - PRCD)",
            "CDDY (Chondrodysplasia/Chondrodystrophy - FGF4 retrogene)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Eye Certification",
            "OFA Hip Evaluation",
            "BAER Hearing Test",
            "Bile Acids Test (Liver Shunt Screening)",
        ],
    },
    "lhasa_apso": {
        "name_ja": "ラサ・アプソ",
        "name_en": "Lhasa Apso",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "PRA-prcd (Progressive Rod-Cone Degeneration - PRCD)",
        ],
        "screening_recommendations": [
            "OFA Eye Certification",
            "OFA Patellar Evaluation",
            "OFA Hip Evaluation",
            "Kidney Function Screening",
        ],
    },
    "rhodesian_ridgeback": {
        "name_ja": "ローデシアン・リッジバック",
        "name_en": "Rhodesian Ridgeback",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "ENAM (Amelogenesis Imperfecta - ENAM)",
            "JME (Juvenile Myoclonic Epilepsy - DIRAS1)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Elbow Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
            "Dermoid Sinus Palpation at Birth",
        ],
    },
    "vizsla": {
        "name_ja": "ビズラ",
        "name_en": "Vizsla",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "Cerebellar Ataxia (SNX14 / KCNIP4)",
            "HUU (Hyperuricosuria - SLC2A9)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
            "OFA Cardiac Evaluation",
        ],
    },
    "whippet": {
        "name_ja": "ウィペット",
        "name_en": "Whippet",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "BWMS (Bully Whippet Syndrome - Myostatin / MSTN)",
        ],
        "screening_recommendations": [
            "OFA Eye Certification",
            "OFA Cardiac Evaluation",
            "BAER Hearing Test",
        ],
    },
    "greyhound": {
        "name_ja": "グレーハウンド",
        "name_en": "Greyhound",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "PRA (Greyhound-specific variant)",
            "Greyhound Polyneuropathy (NDRG1)",
        ],
        "screening_recommendations": [
            "OFA Eye Certification",
            "OFA Cardiac Evaluation",
            "Greyhound-specific CBC Reference Ranges",
            "OFA Thyroid Evaluation",
        ],
    },
    "italian_greyhound": {
        "name_ja": "イタリアン・グレーハウンド",
        "name_en": "Italian Greyhound",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "PRA-prcd (Progressive Rod-Cone Degeneration - PRCD)",
            "PLL (Primary Lens Luxation - ADAMTS17)",
        ],
        "screening_recommendations": [
            "OFA Patellar Evaluation",
            "OFA Eye Certification",
            "OFA Hip Evaluation",
            "OFA Thyroid Evaluation",
            "Dental Assessment (Periodontal Awareness)",
        ],
    },
    "samoyed": {
        "name_ja": "サモエド",
        "name_en": "Samoyed",
        "dna_tests": [
            "PRA-XL (X-Linked PRA - RPGR)",
            "DM (Degenerative Myelopathy - SOD1)",
            "XL-HN (X-Linked Hereditary Nephritis - COL4A5)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Cardiac Evaluation",
            "OFA Thyroid Evaluation",
            "UPC Ratio Screening (Hereditary Nephritis)",
        ],
    },
    "old_english_sheepdog": {
        "name_ja": "オールド・イングリッシュ・シープドッグ",
        "name_en": "Old English Sheepdog",
        "dna_tests": [
            "DM (Degenerative Myelopathy - SOD1)",
            "PCD (Primary Ciliary Dyskinesia - CCDC39)",
            "EIC (Exercise-Induced Collapse - DNM1)",
            "MDR1 (Multi-Drug Resistance - ABCB1)",
        ],
        "screening_recommendations": [
            "OFA Hip Evaluation",
            "OFA Eye Certification",
            "OFA Thyroid Evaluation",
            "OFA Cardiac Evaluation",
            "BAER Hearing Test",
        ],
    },
}


# ---------------------------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------------------------


def _jaccard_similarity(set_a, set_b):
    """Calculate Jaccard similarity coefficient between two sets."""
    if not set_a or not set_b:
        return 0.0
    intersection = set_a & set_b
    union = set_a | set_b
    return len(intersection) / len(union)


# ---------------------------------------------------------------------------
# ADVANCED DIAGNOSTIC SCORING ENGINE
# ---------------------------------------------------------------------------
# Uses TF-IDF-inspired symptom weighting, negative evidence, prevalence
# priors, pathognomonic clusters, and Bayesian-calibrated confidence.
# ---------------------------------------------------------------------------

import math as _math

# --- Precompute symptom IDF (inverse document frequency) ---
# Symptoms appearing in few diseases are more diagnostically specific.
# IDF = log(N / df) where N = total diseases, df = # diseases containing symptom


def _build_symptom_idf():
    """Compute IDF weights for all symptoms across the disease database."""
    n_diseases = len(DISEASES)
    doc_freq = {}
    for disease in DISEASES:
        for symptom in disease["symptoms"]:
            doc_freq[symptom] = doc_freq.get(symptom, 0) + 1
    idf = {}
    for symptom, df in doc_freq.items():
        idf[symptom] = _math.log((n_diseases + 1) / (df + 1)) + 1.0
    return idf


_SYMPTOM_IDF = _build_symptom_idf()

# --- Symptom specificity tiers (veterinary clinical knowledge) ---
# Pathognomonic: nearly unique to one disease family
# High: strong diagnostic value
# Moderate: useful but shared across conditions
# Low: non-specific, seen in many diseases

_SYMPTOM_SPECIFICITY = {
    # Pathognomonic / very high specificity
    "bloating": 3.0,
    "blood_in_stool": 2.5,
    "blood_in_urine": 2.5,
    "seizures": 2.5,
    "paralysis": 2.8,
    "jaundice": 2.8,
    "head_tilting": 2.5,
    "circling": 2.5,
    "fainting": 2.5,
    "reverse_sneezing": 2.2,
    "incontinence": 2.2,
    "cloudiness_in_eyes": 2.5,
    "pale_gums": 2.5,
    # High specificity
    "tremors": 2.0,
    "muscle_wasting": 2.0,
    "joint_swelling": 2.0,
    "hot_spots": 2.0,
    "lumps_bumps": 2.0,
    "excessive_drooling": 1.8,
    "straining_to_urinate": 2.0,
    "eye_swelling": 1.8,
    "swollen_lymph_nodes": 2.2,
    "squinting": 1.8,
    # Moderate specificity
    "coughing": 1.2,
    "sneezing": 1.2,
    "nasal_discharge": 1.3,
    "labored_breathing": 1.5,
    "wheezing": 1.5,
    "diarrhea": 1.1,
    "vomiting": 1.0,
    "constipation": 1.5,
    "limping": 1.3,
    "stiffness": 1.3,
    "skin_rashes": 1.3,
    "itching": 1.1,
    "hair_loss": 1.2,
    "dry_skin": 1.3,
    "redness_in_eyes": 1.3,
    "eye_discharge": 1.2,
    "frequent_urination": 1.5,
    "excessive_thirst": 1.5,
    "rapid_breathing": 1.4,
    "exercise_intolerance": 1.5,
    "aggression": 1.5,
    "excessive_licking": 1.3,
    # Low specificity (non-specific signs)
    "lethargy": 0.6,
    "loss_of_appetite": 0.6,
    "fever": 0.8,
    "weight_loss": 0.7,
    "anxiety": 0.8,
    "reluctance_to_move": 0.9,
}

# --- Pathognomonic symptom clusters ---
# Signature combinations that strongly indicate specific diseases.
# Each cluster: (required_symptoms_frozenset, disease_id, boost_factor)
_PATHOGNOMONIC_CLUSTERS = [
    # Otitis externa: ear scratching + head shaking is the otitis complaint;
    # aural hematoma is its complication and requires pinnal swelling
    # (ear_swelling) to lead (Gotthelf, Small Animal Ear Diseases 2nd ed).
    # 2026-10 第71弾: 包含エイリアスの雑音抽出（痒い→itching）を止めた結果、
    # 3所見の耳血腫が5所見の外耳炎をカバレッジで上回るのを防ぐ。
    (frozenset({"ear_scratching", "head_shaking"}), "otitis_externa", 1.3),
    # Acute allergic reaction: hives + facial swelling is the definitional
    # post-vaccine/insect-sting pair (Shmuel & Cortes, JVECC 2013).
    (frozenset({"hives", "facial_swelling"}), "acute_allergic_reaction", 1.8),
    # Owners describe wheals as ブツブツ (extracted as skin_rashes): acute
    # facial swelling + sudden rash eruption is still the allergic pair —
    # demodicosis/pyoderma do not present with acute facial swelling
    # (Shmuel & Cortes, JVECC 2013). 2026-09 第35回監査で追加。
    (frozenset({"facial_swelling", "skin_rashes"}), "acute_allergic_reaction", 1.5),
    # Carnassial abscess: unilateral facial/suborbital swelling with a
    # purulent discharge below the eye is a tooth-root abscess until proven
    # otherwise in dogs (Niemiec, BSAVA Dental Manual).
    (frozenset({"facial_swelling", "eye_discharge"}), "tooth_root_abscess", 1.5),
    # Conjunctivitis: red eye + ocular discharge without facial swelling is
    # the bread-and-butter conjunctivitis complaint (Maggs, Slatter's 6th ed);
    # the 5-sign entry was otherwise out-scored on coverage by 2-sign eyelid
    # conformation entries (entropion/ectropion). 2026-10 第41回監査で追加。
    (frozenset({"redness_in_eyes", "eye_discharge"}), "conjunctivitis", 1.4),
    # 「目やにがひどくて目が開かない」— 眼脂主体の開瞼困難は結膜炎が最頻
    # （眼脂の目立たない眼痛性の羞明は角膜潰瘍/眼瞼内反を維持 — 2026-10 第67弾）
    (frozenset({"squinting", "eye_discharge"}), "conjunctivitis", 1.25),
    # GDV: bloating + excessive drooling + rapid breathing
    (frozenset({"bloating", "excessive_drooling", "rapid_breathing"}), "gdv_bloat", 2.0),
    (frozenset({"bloating", "excessive_drooling", "pale_gums"}), "gdv_bloat", 2.0),
    # GDV: distension + unproductive retching is THE owner-reported pair
    # (Ettinger 8th ed) — added with the 2026-08 ear/retching vocabulary fix.
    (frozenset({"bloating", "unproductive_retching"}), "gdv_bloat", 1.8),
    # Hot spot: when the owner directly describes the moist erosive lesion
    # (ジュクジュク) plus pruritus, the presenting-lesion diagnosis is
    # pyotraumatic dermatitis itself — the allergies that share the hot_spots
    # sign are underlying causes, not the lesion diagnosis (Muller & Kirk 7th).
    (frozenset({"hot_spots", "itching"}), "acute_moist_dermatitis", 1.4),
    # Parvovirus: bloody diarrhea + vomiting + lethargy in young dog
    (frozenset({"blood_in_stool", "vomiting", "diarrhea"}), "canine_parvovirus", 1.8),
    # Distemper: respiratory + neurological combination
    (frozenset({"coughing", "nasal_discharge", "seizures"}), "canine_distemper", 1.8),
    (frozenset({"coughing", "nasal_discharge", "tremors"}), "canine_distemper", 1.7),
    # BOAS: wheezing + reverse sneezing + labored breathing
    (frozenset({"wheezing", "reverse_sneezing", "labored_breathing"}), "brachycephalic_airway_syndrome", 1.8),
    # Epilepsy: seizures + disorientation
    (frozenset({"seizures", "disorientation"}), "epilepsy", 1.7),
    # Vestibular: head tilting + circling + disorientation
    (frozenset({"head_tilting", "circling", "disorientation"}), "vestibular_disease", 2.0),
    (frozenset({"head_tilting", "circling"}), "vestibular_disease", 1.8),
    # Cushing's: excessive thirst + frequent urination + hair loss
    (frozenset({"excessive_thirst", "frequent_urination", "hair_loss"}), "cushings_disease", 1.8),
    # 多食＋腹部膨満（pot belly）＋脱毛は多飲多尿を伴わない主訴でもクッシングの古典像
    # （Behrend 2013 ACVIM consensus; Ettinger 8th）。寄生虫エントリが膨満でカバレッジ勝ち
    # していた（2026-10 第76弾）
    (frozenset({"increased_appetite", "bloating", "hair_loss"}), "cushings_disease", 1.6),
    # CKD: excessive thirst + frequent urination + weight loss
    (frozenset({"excessive_thirst", "frequent_urination", "weight_loss"}), "chronic_kidney_disease", 1.7),
    # UTI: blood in urine + frequent urination + straining
    (frozenset({"blood_in_urine", "frequent_urination", "straining_to_urinate"}), "urinary_tract_infection", 2.0),
    # Pancreatitis: vomiting + loss of appetite + bloating
    (frozenset({"vomiting", "loss_of_appetite", "bloating"}), "pancreatitis", 1.6),
    # Pancreatitis: vomiting + cranial abdominal pain (prayer position /
    # pain on palpation) is the textbook acute-pancreatitis presentation
    # (Ettinger 8th ed; Xenoulis 2015) — added with the abdominal_pain
    # vocabulary so the hunched-trembling-vomiting complaint no longer ranks
    # Addison's/IVDD above it.
    (frozenset({"vomiting", "abdominal_pain"}), "pancreatitis", 1.5),
    # 腹部触診痛＋震え（疼痛性振戦）は急性腹症 — 痙攣性疾患（てんかん）へ誘導しない（第78弾）
    (frozenset({"abdominal_pain", "tremors"}), "pancreatitis", 1.4),
    # Glaucoma: cloudiness + eye swelling + squinting
    (frozenset({"cloudiness_in_eyes", "eye_swelling", "squinting"}), "glaucoma", 2.0),
    # Acute glaucoma: a suddenly cloudy AND painful eye is an emergency where
    # glaucoma/ulcer must outrank incidental 1-sign entries (corneal dystrophy
    # is non-painful — Maggs, Slatter's 6th ed).
    (frozenset({"cloudiness_in_eyes", "pain"}), "glaucoma", 1.5),
    (frozenset({"cloudiness_in_eyes", "pain"}), "corneal_ulcer", 1.4),
    # Lymphoma: swollen lymph nodes + weight loss + lethargy
    (frozenset({"swollen_lymph_nodes", "weight_loss", "lethargy"}), "lymphoma", 1.7),
    # Allergic dermatitis (food/contact): pruritus WITH concurrent GI signs is
    # the distinctive cutaneous-adverse-food-reaction picture. The old cluster
    # ({itching, skin_rashes, hot_spots} ×1.8) predates the hot-spot entry and
    # described the hot-spot lesion itself, not food allergy — it made the
    # underlying-cause diagnosis outrank the presenting-lesion diagnosis.
    (frozenset({"itching", "skin_rashes", "vomiting"}), "allergic_dermatitis", 1.6),
    # Visible worms/proglottids in the stool are diagnostic of intestinal
    # parasitism itself (ESCCAP GL1) — no other differential produces them.
    (frozenset({"worms_in_stool"}), "intestinal_parasites", 1.8),
    # Tail chasing / repetitive tail chewing is the defining compulsive-
    # disorder presentation (Overall 2013; Moon-Fanelli 2011 JAVMA) — no
    # other differential is described as purposeless tail pursuit.
    (frozenset({"tail_chasing"}), "compulsive_disorder", 1.6),
    # Multiple wart-like growths are lesion-diagnostic for the papilloma /
    # sebaceous adenoma group (Muller & Kirk 7th ed).
    (frozenset({"wart_like_growths"}), "papillomatosis", 1.6),
    # A visible mass inside the mouth is location-diagnostic: the differential
    # is the oral-tumor group (melanoma/epulis/SCC — Withrow & MacEwen 6th ed),
    # never mammary/skin masses. Without this boost the very_common mammary
    # entry outranked the oral tumor via the generic lumps_bumps signal
    # (round-14 audit).
    (frozenset({"oral_mass"}), "oral_tumor", 1.6),
    # Facial droop is the defining sign of facial nerve paralysis (single-sign
    # cluster, oral_mass pattern) — otitis media-interna shares the sign in its
    # own set and stays in the list as the key identifiable cause (2026-10).
    (frozenset({"facial_droop"}), "facial_nerve_paralysis", 1.6),
    # 眼球突出は部位診断的 — 短頭種の外傷性眼球脱出（2026-10 第73弾）
    (frozenset({"eye_bulging"}), "traumatic_proptosis", 1.5),
    # 包皮・陰茎からの分泌物は部位診断的（2026-10 第74弾）。膿/単独→亀頭包皮炎、
    # 血尿・排尿困難・しぶりを伴えば前立腺肥大症（Johnston 2000; Smith 2008）
    (frozenset({"preputial_discharge"}), "balanoposthitis", 1.6),
    (frozenset({"lactation"}), "pseudopregnancy", 1.6),
    (frozenset({"preputial_discharge"}), "benign_prostatic_hyperplasia", 1.45),
    (frozenset({"preputial_discharge", "blood_in_urine"}), "benign_prostatic_hyperplasia", 2.1),
    (frozenset({"preputial_discharge", "straining_to_urinate"}), "benign_prostatic_hyperplasia", 1.8),
    (frozenset({"preputial_discharge", "constipation"}), "benign_prostatic_hyperplasia", 1.8),
    # 扁平便は直腸の外部圧迫を示す部位診断的所見（2026-10 第82弾）。排尿困難を
    # 伴えば前立腺腫大による尿道・直腸の同時圧迫（Johnston 2000; Smith 2008）
    (frozenset({"flat_stool"}), "benign_prostatic_hyperplasia", 1.5),
    (frozenset({"flat_stool", "preputial_discharge"}), "benign_prostatic_hyperplasia", 2.0),
    (frozenset({"flat_stool", "straining_to_urinate"}), "benign_prostatic_hyperplasia", 1.8),
    # 点状出血は血小板/血管障害の部位診断的所見（2026-10 第69弾）
    (frozenset({"petechiae"}), "immune_mediated_thrombocytopenia", 1.6),
    # Owner-visible bite abnormality (受け口/出っ歯) is site-diagnostic for an
    # occlusion problem — no other entry carries this sign (2026-10).
    (frozenset({"malocclusion"}), "deciduous_malocclusion", 1.6),
    # An owner reporting an absent / never-erupted tooth is site-diagnostic
    # for the missing-tooth work-up — no other entry carries this sign (2026-10).
    (frozenset({"missing_teeth"}), "missing_teeth", 1.6),
    # Interdigital redness/swelling is site-diagnostic for pododermatitis
    # (Muller & Kirk 7th ed): the paw-localised complaint should rank the
    # interdigital entry above generic pruritic dermatoses.
    (frozenset({"paw_redness"}), "interdigital_furunculosis", 1.5),
    # 後肢のふらつき（運動失調）+ 跛行様歩様は脊髄性（固有位置感覚障害）の
    # 歩様 — 整形外科疾患は失調を起こさない。胸腰部IVDD・変性性脊髄症を
    # 優先（Olby 2010; Coates 2010 — 2026-10 第45回）
    # 頸部痛（触ると鳴く）は頸部椎間板ヘルニア until proven otherwise（Ettinger 8th ed）—
    # IVDD 症状セットに ataxia を加えたことによるカバレッジ希釈を補う
    (frozenset({"neck_pain"}), "ivdd", 1.8),
    (frozenset({"ataxia", "limping"}), "ivdd", 1.5),
    (frozenset({"ataxia", "limping"}), "degenerative_myelopathy", 1.5),
    # Greasy, malodorous skin is the lesion-pattern sign of Malassezia
    # dermatitis (Bond 2020 Vet Dermatol consensus) — gated on greasy_skin.
    (frozenset({"greasy_skin"}), "malassezia_dermatitis", 1.6),
    # ノミの目撃・尾根部の脱毛/痂皮はノミアレルギーの部位診断的所見（2026-10 第70弾）
    (frozenset({"flea_signs"}), "flea_allergy_dermatitis", 1.6),
    # 発熱+関節痛/腫脹は多発性関節炎（IMPA）の定義的ペア（2026-10 第67弾）
    (frozenset({"fever", "joint_swelling"}), "immune_mediated_polyarthritis", 1.8),
    # 混濁尿・強い尿臭（膿尿）は細菌性膀胱炎の飼い主所見（ISCAID 2019）
    (frozenset({"cloudy_urine"}), "urinary_tract_infection", 1.4),
    # 粘膜蒼白＋色素尿（赤茶色・コーラ色の尿）は溶血の定義的ペア — 犬の溶血の最多原因は
    # IMHA（Garden 2019 ACVIM consensus）。尿路結石・vWDへの誤誘導を防ぐ（2026-10 第46回）
    # 眼球の腫大（牛眼）＋疼痛は緑内障の古典像（Maggs, Slatter's 6th ed）— 第46回
    (frozenset({"eye_swelling", "pain"}), "glaucoma", 1.5),
    # 多発性の体表リンパ節腫大は犬ではリンパ腫 until proven otherwise（Vail, Withrow &
    # MacEwen 6th ed）— 汎用「しこり」の共抽出で乳腺腫瘍が上回っていた（第46回）
    (frozenset({"swollen_lymph_nodes"}), "lymphoma", 1.5),
    (frozenset({"pale_gums", "dark_urine"}), "imha", 1.6),
    (frozenset({"pale_gums", "dark_urine"}), "hemolytic_anemia", 1.5),
    # Gynecomastia + symmetric alopecia is the estrogen-feminization pair of
    # a Sertoli cell tumor (Withrow & MacEwen 6th ed). Female mammary-mass
    # complaints don't co-report hair loss, so collision risk is minimal.
    (frozenset({"mammary_swelling", "hair_loss"}), "testicular_tumor", 1.5),
    # Tremors or seizures in a postpartum/lactating bitch = eclampsia until
    # proven otherwise (Plumb's; Ettinger 8th ed) — a calcium emergency that
    # must outrank idiopathic epilepsy when the nursing context is stated.
    (frozenset({"postpartum_lactating", "tremors"}), "eclampsia", 1.8),
    (frozenset({"postpartum_lactating", "seizures"}), "eclampsia", 1.8),
    # A stated ingestion is the decisive datum for a food toxicosis — the
    # exposure flag alone must put the toxicosis on top of whatever nonspecific
    # signs accompany it (round-26 audit; worms_in_stool precedent).
    (frozenset({"onion_ingestion"}), "allium_toxicosis", 1.8),
    # Round 59: accidental foreign-body ingestion (toys/socks/stones)
    (frozenset({"foreign_body_ingestion"}), "gi_foreign_body", 1.8),
    (frozenset({"foreign_body_ingestion", "vomiting"}), "gi_foreign_body", 2.0),
    (frozenset({"onion_ingestion", "dark_urine"}), "allium_toxicosis", 2.0),
    (frozenset({"chocolate_ingestion"}), "chocolate_toxicosis", 1.8),
    (frozenset({"chocolate_ingestion", "tremors"}), "chocolate_toxicosis", 2.0),
    (frozenset({"grape_ingestion"}), "grape_raisin_toxicosis", 1.8),
    (frozenset({"xylitol_ingestion"}), "xylitol_poisoning", 1.8),
    # 労作時呼吸困難＋運動不耐性は小型犬のうっ血性心不全（MMVD）の古典的二徴
    # （Keene 2019 ACVIM）— 咳を伴わない主訴で気管虚脱が上回っていた（第74弾）
    (frozenset({"exercise_intolerance", "labored_breathing"}), "mitral_valve_disease", 1.4),
    (frozenset({"xylitol_ingestion", "seizures"}), "xylitol_poisoning", 2.0),
    (frozenset({"xylitol_ingestion", "tremors"}), "xylitol_poisoning", 2.0),
    (frozenset({"grape_ingestion", "vomiting"}), "grape_raisin_toxicosis", 2.0),
    # Stated river/stagnant-water contact is the decisive epidemiologic datum
    # for leptospirosis (Sykes 2011 ACVIM consensus); with fever or jaundice
    # alongside it the zoonosis must top the list. The un-gated triad cluster
    # covers the textbook icteric presentation without exposure history.
    # 暑熱曝露の病歴は熱中症の決定的情報（2026-10 第79弾）
    # 黒色便は上部消化管出血の部位診断的所見（2026-10 第80弾）
    (frozenset({"black_tarry_stool"}), "gastroduodenal_ulcer", 1.6),
    (frozenset({"black_tarry_stool", "vomiting"}), "gastroduodenal_ulcer", 1.8),
    (frozenset({"heat_exposure"}), "heat_stroke", 1.8),
    (frozenset({"heat_exposure", "labored_breathing"}), "heat_stroke", 2.0),
    (frozenset({"heat_exposure", "lethargy"}), "heat_stroke", 2.0),
    (frozenset({"stagnant_water_exposure"}), "leptospirosis", 1.5),
    (frozenset({"stagnant_water_exposure", "fever"}), "leptospirosis", 1.8),
    (frozenset({"stagnant_water_exposure", "jaundice"}), "leptospirosis", 2.0),
    (frozenset({"fever", "jaundice", "excessive_thirst"}), "leptospirosis", 1.5),
    # Purulent vulvar discharge in a bitch = pyometra until proven otherwise
    # (Ettinger 8th ed; Hagman 2018) — a life-threatening emergency that must
    # be excluded before vaginitis. Single-sign cluster follows the oral_mass /
    # worms_in_stool precedent; the PU/PD and distension pairs strengthen it.
    (frozenset({"vulvar_discharge"}), "pyometra", 1.6),
    # Round 59: closed-cervix presentation — intact post-estrus bitch with
    # PU/PD or lethargy and no discharge (Hagman 2018; Ettinger 8th ed)
    (frozenset({"intact_female_estrus", "excessive_thirst"}), "pyometra", 1.8),
    (frozenset({"intact_female_estrus", "lethargy"}), "pyometra", 1.5),
    (frozenset({"intact_female_estrus", "vulvar_discharge"}), "pyometra", 2.0),
    (frozenset({"vulvar_discharge", "excessive_thirst"}), "pyometra", 2.0),
    (frozenset({"vulvar_discharge", "bloating"}), "pyometra", 1.8),
    (frozenset({"itching", "skin_rashes", "diarrhea"}), "allergic_dermatitis", 1.6),
    # IMHA: pale gums + jaundice + lethargy
    (frozenset({"pale_gums", "jaundice", "lethargy"}), "hemolytic_anemia", 2.0),
    # Liver disease: jaundice + vomiting + loss of appetite
    (frozenset({"jaundice", "vomiting", "loss_of_appetite"}), "liver_disease", 1.8),
    # Degenerative myelopathy: paralysis + muscle wasting + stiffness
    (frozenset({"paralysis", "muscle_wasting", "stiffness"}), "degenerative_myelopathy", 1.9),
    # Heart disease: fainting + exercise intolerance + coughing
    (frozenset({"fainting", "exercise_intolerance", "coughing"}), "dcm", 1.7),
    (frozenset({"fainting", "exercise_intolerance", "rapid_breathing"}), "mitral_valve_disease", 1.7),
    # Diabetes: excessive thirst + frequent urination + weight loss + loss_of_appetite
    (
        frozenset({"excessive_thirst", "frequent_urination", "weight_loss", "loss_of_appetite"}),
        "diabetes_mellitus",
        1.9,
    ),
]

# --- Prevalence tiers (prior probability weights) ---
# Common diseases should rank higher when evidence is ambiguous.
_PREVALENCE_PRIOR = {
    "very_common": 1.15,  # seen daily in practice
    "common": 1.08,  # seen weekly
    "uncommon": 0.95,  # seen monthly
    "rare": 0.85,  # seen < 1x/year
}

# --- Age-based disease category multipliers ---
# Generalizable by disease category tags rather than hardcoded IDs.
_AGE_CATEGORY_TAGS = {}
for _d in DISEASES:
    _did = _d["id"]
    _sev = _d["severity"]
    _syms = set(_d["symptoms"])
    tags = set()
    # Infectious diseases (typically affect young)
    if _did in ("canine_parvovirus", "canine_distemper", "kennel_cough", "canine_influenza", "leptospirosis"):
        tags.add("infectious")
    # Congenital / developmental
    if _did in (
        "hip_dysplasia",
        "elbow_dysplasia",
        "patellar_luxation",
        "portosystemic_shunt",
        "pda",
        "cherry_eye",
        "deciduous_malocclusion",
        "missing_teeth",
    ):
        tags.add("congenital")
    # Degenerative / age-related
    if _did in (
        "degenerative_myelopathy",
        "wobbler_syndrome",
        "cataracts",
        "laryngeal_paralysis",
        "vestibular_disease",
        "chronic_kidney_disease",
        "liver_disease",
    ):
        tags.add("degenerative")
    # Neoplastic (cancer)
    if _did in ("hemangiosarcoma", "lymphoma", "osteosarcoma", "mast_cell_tumor", "melanoma"):
        tags.add("neoplastic")
    # Endocrine / metabolic
    if _did in ("hypothyroidism", "cushings_disease", "diabetes_mellitus", "addisons_disease", "pancreatitis", "ibd"):
        tags.add("metabolic")
    # Cardiac
    if _did in ("dcm", "mitral_valve_disease", "pda"):
        tags.add("cardiac")
    # Autoimmune
    if _did in ("hemolytic_anemia", "immune_mediated_thrombocytopenia", "pemphigus", "lupus", "dermatomyositis"):
        tags.add("autoimmune")
    # Neurological
    if "seizures" in _syms or "paralysis" in _syms or "head_tilting" in _syms:
        tags.add("neurological")
    _AGE_CATEGORY_TAGS[_did] = tags

# Age multiplier matrix: {age_bracket: {category_tag: multiplier}}
_AGE_MULTIPLIERS = {
    "puppy": {  # < 1 year
        "infectious": 1.5,
        "congenital": 1.4,
        "autoimmune": 0.8,
        "neoplastic": 0.5,
        "degenerative": 0.4,
        "metabolic": 0.7,
    },
    "young": {  # 1-3 years
        "infectious": 1.2,
        "congenital": 1.3,
        "autoimmune": 1.1,
        "neoplastic": 0.6,
        "degenerative": 0.5,
        "metabolic": 0.8,
    },
    "adult": {  # 4-7 years
        "infectious": 1.0,
        "congenital": 0.8,
        "autoimmune": 1.1,
        "neoplastic": 1.1,
        "degenerative": 0.9,
        "metabolic": 1.3,
        "cardiac": 1.2,
    },
    "senior": {  # 8+ years
        "infectious": 0.9,
        "congenital": 0.6,
        "autoimmune": 1.0,
        "neoplastic": 1.6,
        "degenerative": 1.5,
        "metabolic": 1.3,
        "cardiac": 1.4,
    },
}


def _get_age_bracket(age_years):
    """Map age in years to bracket."""
    if age_years is None:
        return None
    if age_years < 1:
        return "puppy"
    if age_years <= 3:
        return "young"
    if age_years <= 7:
        return "adult"
    return "senior"


def _compute_symptom_weight(symptom_id):
    """Combine IDF and clinical specificity for a symptom."""
    idf = _SYMPTOM_IDF.get(symptom_id, 1.0)
    specificity = _SYMPTOM_SPECIFICITY.get(symptom_id, 1.0)
    return idf * specificity


def _analyze_symptoms(breed_id, symptom_ids, age_years=None, onset=None):
    """
    Advanced diagnostic scoring engine.

    Scoring Components
    ------------------
    1. Weighted Recall: What fraction of user symptoms match the disease,
       weighted by symptom specificity (IDF * clinical weight)?
    2. Coverage: What fraction of the disease's symptoms are present?
       Missing key symptoms penalize.
    3. Pathognomonic Cluster Boost: Signature symptom combinations
       that strongly indicate specific diseases.
    4. Breed Risk Multiplier: Breed-specific predisposition.
    5. Age Factor: Category-based (not hardcoded) age adjustment.
    6. Onset Factor: Time-course match bonus/penalty.
    7. Prevalence Prior: Common diseases get small boost when
       evidence is ambiguous.
    8. Negative Evidence Penalty: Missing high-specificity symptoms
       that are expected for the disease reduce confidence.

    Confidence is calibrated via logistic function to avoid
    artificial capping and provide clinically meaningful percentages.
    """
    input_symptoms = set(symptom_ids)
    if not input_symptoms:
        return []

    # Precompute total weight of user symptoms
    user_symptom_weights = {s: _compute_symptom_weight(s) for s in input_symptoms}
    total_user_weight = sum(user_symptom_weights.values())

    results = []
    age_bracket = _get_age_bracket(age_years)

    for disease in DISEASES:
        disease_symptoms = set(disease["symptoms"])
        matched = input_symptoms & disease_symptoms

        if not matched:
            continue

        # --- 1. Weighted Recall ---
        # How well do the user's symptoms cover this disease, weighted by
        # diagnostic value? High-specificity matches count more.
        matched_weight = sum(user_symptom_weights.get(s, 1.0) for s in matched)
        weighted_recall = matched_weight / total_user_weight if total_user_weight > 0 else 0

        # --- 2. Coverage (sensitivity) ---
        # What fraction of the disease's expected symptoms are present?
        # Weight disease symptoms by their specificity too.
        disease_symptom_weights = {s: _compute_symptom_weight(s) for s in disease_symptoms}
        total_disease_weight = sum(disease_symptom_weights.values())
        covered_weight = sum(disease_symptom_weights.get(s, 1.0) for s in matched)
        coverage = covered_weight / total_disease_weight if total_disease_weight > 0 else 0

        # --- 3. Base score: harmonic mean of weighted recall and coverage ---
        # This balances "does the evidence support this disease?" with
        # "does this disease explain the symptoms?"
        if weighted_recall + coverage > 0:
            base_score = 2.0 * weighted_recall * coverage / (weighted_recall + coverage)
        else:
            base_score = 0.0

        # --- 4. Specificity bonus ---
        # Reward matches on highly specific symptoms (the diagnostic gems)
        specificity_bonus = 0.0
        for s in matched:
            spec = _SYMPTOM_SPECIFICITY.get(s, 1.0)
            if spec >= 2.0:
                specificity_bonus += 0.06  # pathognomonic
            elif spec >= 1.5:
                specificity_bonus += 0.03  # high specificity
        base_score = min(base_score + specificity_bonus, 1.0)

        # --- 5. Pathognomonic cluster boost ---
        cluster_boost = 1.0
        for cluster_symptoms, cluster_disease_id, boost in _PATHOGNOMONIC_CLUSTERS:
            if cluster_disease_id == disease["id"] and cluster_symptoms <= input_symptoms:
                cluster_boost = max(cluster_boost, boost)

        # --- 6. Negative evidence penalty ---
        # If a disease has highly specific symptoms that the user does NOT
        # report, that's evidence against the disease.
        missing = disease_symptoms - input_symptoms
        negative_penalty = 1.0
        n_user = len(input_symptoms)
        if n_user >= 3:
            # Only apply when user has reported enough symptoms to be meaningful
            for s in missing:
                spec = _SYMPTOM_SPECIFICITY.get(s, 1.0)
                if spec >= 2.5:
                    negative_penalty -= 0.06  # missing pathognomonic symptom
                elif spec >= 2.0:
                    negative_penalty -= 0.03  # missing highly specific symptom
            negative_penalty = max(negative_penalty, 0.5)  # floor

        # --- 7. Breed risk multiplier ---
        breed_multiplier = 1.0
        if breed_id:
            breed_multiplier = disease["breed_risks"].get(breed_id, 1.0)

        # --- 8. Severity context weight ---
        # Less aggressive than before: high-severity diseases get a small
        # boost to ensure they appear prominently, but don't overwhelm.
        severity_weight = {
            "emergency": 1.15,
            "high": 1.08,
            "moderate": 1.0,
            "low": 0.95,
        }.get(disease["severity"], 1.0)

        # --- 9. Onset factor ---
        onset_factor = 1.0
        if onset:
            disease_onsets = _DISEASE_ONSET_BY_ID.get(disease["id"])
            if disease_onsets:
                if onset in disease_onsets:
                    onset_factor = 1.2
                else:
                    onset_factor = 0.75

        # --- 10. Age factor (category-based) ---
        age_factor = 1.0
        if age_bracket:
            disease_tags = _AGE_CATEGORY_TAGS.get(disease["id"], set())
            bracket_multipliers = _AGE_MULTIPLIERS.get(age_bracket, {})
            # Use the highest matching multiplier across tags
            tag_factors = [bracket_multipliers.get(tag, 1.0) for tag in disease_tags]
            if tag_factors:
                age_factor = max(tag_factors)

        # --- 11. Prevalence prior ---
        prevalence_tier = disease.get("prevalence_tier", "common")
        prevalence_prior = _PREVALENCE_PRIOR.get(prevalence_tier, 1.0)

        # --- Composite score ---
        composite_score = (
            base_score
            * cluster_boost
            * negative_penalty
            * breed_multiplier
            * severity_weight
            * onset_factor
            * age_factor
            * prevalence_prior
        )

        # --- Confidence calibration ---
        # Use logistic function to map composite_score to clinically
        # meaningful percentage. Steepness and midpoint tuned so:
        #   - composite ~0.1 → ~15% confidence
        #   - composite ~0.3 → ~40% confidence
        #   - composite ~0.5 → ~60% confidence
        #   - composite ~0.8 → ~85% confidence
        #   - composite ~1.0+ → ~92% confidence
        # Never exceeds 95% (veterinary epistemic humility)
        raw_logistic = 1.0 / (1.0 + _math.exp(-6.0 * (composite_score - 0.4)))
        confidence = min(round(raw_logistic * 100, 1), 95.0)

        # Build recommended tests with priority
        rec_tests = []
        for test_id in disease["recommended_tests"]:
            test_info = DIAGNOSTIC_TEST_MAP.get(test_id)
            if test_info:
                rec_tests.append(
                    {
                        "test_id": test_info["id"],
                        "name_ja": test_info["name_ja"],
                        "name_en": test_info["name_en"],
                        "priority": test_info["priority"],
                    }
                )
        rec_tests.sort(key=lambda t: t["priority"])

        results.append(
            {
                "disease_id": disease["id"],
                "name_ja": disease["name_ja"],
                "name_en": disease["name_en"],
                "description_ja": disease.get("description_ja", ""),
                "description_en": disease.get("description_en", ""),
                "severity": disease["severity"],
                "prevalence_tier": prevalence_tier,
                "confidence_percent": confidence,
                "composite_score": round(composite_score, 4),
                "breed_risk_multiplier": breed_multiplier,
                "onset_factor": onset_factor,
                "age_factor": age_factor,
                "matched_symptoms": sorted(matched),
                "matched_count": len(matched),
                "total_disease_symptoms": len(disease_symptoms),
                "missing_key_symptoms": sorted(s for s in missing if _SYMPTOM_SPECIFICITY.get(s, 1.0) >= 1.5),
                "recommended_tests": rec_tests,
                # Diagnostic transparency
                "scoring_detail": {
                    "weighted_recall": round(weighted_recall, 3),
                    "coverage": round(coverage, 3),
                    "base_score": round(base_score, 3),
                    "cluster_boost": cluster_boost,
                    "negative_penalty": round(negative_penalty, 3),
                    "specificity_bonus": round(specificity_bonus, 3),
                    "prevalence_prior": prevalence_prior,
                },
            }
        )

    # Sort by composite score descending
    results.sort(key=lambda r: r["composite_score"], reverse=True)
    return results


# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------


_SYMPTOM_NAME_CACHE: dict[str, dict[str, dict[str, str]]] = {}


def _get_species_symptom_names(species: str) -> dict[str, dict[str, str]]:
    """Return {symptom_id: {'ja': ..., 'en': ...}} for the given species.

    Horse uses HEALTH_CHECK_ITEMS (id, ja, en) tuples; all other species use
    SYMPTOM_NAMES dicts. Results are cached after first load.
    """
    if species in _SYMPTOM_NAME_CACHE:
        return _SYMPTOM_NAME_CACHE[species]

    names: dict[str, dict[str, str]] = {}
    try:
        if species == "horse":
            try:
                from api.species.equine_diseases import HEALTH_CHECK_ITEMS
            except ImportError:
                from species.equine_diseases import HEALTH_CHECK_ITEMS  # type: ignore
            for _cat, items in HEALTH_CHECK_ITEMS.items():
                for sid, ja_name, en_name in items:
                    names[sid] = {"ja": ja_name, "en": en_name}
        else:
            mod_name = "dog_diseases" if species == "dog" else f"{species}_diseases"
            try:
                mod = importlib.import_module(f"api.species.{mod_name}")
            except ImportError:
                mod = importlib.import_module(f"species.{mod_name}")
            sn = getattr(mod, "SYMPTOM_NAMES", {}) or {}
            for sid, entry in sn.items():
                if isinstance(entry, dict):
                    names[sid] = {"ja": entry.get("ja", sid), "en": entry.get("en", sid)}
    except (ImportError, AttributeError, ValueError, TypeError) as exc:
        logger.warning("Could not load symptom names for species=%s: %s", species, exc)

    _SYMPTOM_NAME_CACHE[species] = names
    return names


@lru_cache(maxsize=2048)
def _humanize_test_id(tid: str) -> str:
    """Convert a snake_case test id to a readable label.

    Preserves entries that already contain Japanese characters or parenthetical
    English glosses (e.g. 'KOH直接鏡検 (KOH Direct Exam)'). For snake_case IDs,
    replaces underscores with spaces and title-cases Latin segments while
    keeping common abbreviations (CBC, PCR, MRI, CT, ECG) uppercase.
    """
    if not tid or not isinstance(tid, str):
        return tid
    # If contains CJK or spaces, leave as-is
    if _CJK_PATTERN.search(tid) or " " in tid:
        return tid
    if "_" not in tid:
        # Single-token ID: title-case for display, but keep known abbreviations
        # uppercase (e.g. "cbc" → "CBC", "endoscopy" → "Endoscopy").
        return tid.upper() if tid.lower() in _KEEP_UPPER_ABBREVIATIONS else tid.capitalize()
    parts = tid.split("_")
    out_parts = []
    for p in parts:
        if p.lower() in _KEEP_UPPER_ABBREVIATIONS:
            out_parts.append(p.upper())
        else:
            out_parts.append(p.capitalize())
    return " ".join(out_parts)


def _build_recommended_tests_display(tests, species: str) -> list[dict[str, str]]:
    """Build display list for recommended_tests with JA/EN translations.

    Uses a curated lookup table (`_TEST_ID_JA` / `_TEST_ID_EN`) for the common
    diagnostic test IDs emitted by species disease modules; falls back to a
    humanized English label for unknown IDs. Pre-translated Japanese strings
    (containing CJK characters) are passed through unchanged.
    """
    if not tests:
        return []
    if isinstance(tests, (list, tuple, set)):
        ids = list(tests)
    else:
        return []
    out: list[dict[str, str]] = []
    for tid in ids:
        if not isinstance(tid, str) or not tid:
            continue
        # Pre-translated entries already mix JA/EN — pass through unchanged.
        if _CJK_PATTERN.search(tid) or " " in tid:
            out.append({"id": tid, "name_ja": tid, "name_en": tid})
            continue
        out.append(
            {
                "id": tid,
                "name_ja": _translate_test_id_ja(tid),
                "name_en": _translate_test_id_en(tid),
            }
        )
    return out


def _build_symptoms_display(symptoms, species: str) -> list[dict[str, str]]:
    """Translate a list of symptom IDs into display entries with ja/en names."""
    if not symptoms:
        return []
    if isinstance(symptoms, dict):
        ids = list(symptoms.keys())
    elif isinstance(symptoms, (list, tuple, set)):
        ids = list(symptoms)
    else:
        return []
    name_map = _get_species_symptom_names(species)
    out: list[dict[str, str]] = []
    for sid in ids:
        if not isinstance(sid, str):
            continue
        entry = name_map.get(sid)
        if entry:
            out.append({"id": sid, "name_ja": entry["ja"], "name_en": entry["en"]})
        else:
            # Fallback: humanize the id (e.g. "resp_cough" -> "Resp Cough")
            pretty = sid.replace("_", " ").title()
            out.append({"id": sid, "name_ja": pretty, "name_en": pretty})
    return out


# ---------------------------------------------------------------------------
# Read-time grounding of empty clinical_signs / diagnosis (fallback serving path)
# ---------------------------------------------------------------------------
# A batch of records ships with both language variants of ``clinical_signs`` and
# ``diagnosis`` empty, so those labelled sections silently vanish from the
# disease detail while every sibling shows them. The SQLite build fills them
# (``ground_missing_clinical_signs_and_diagnosis`` in migrate_to_sqlite.py), but
# low-memory production serves straight from the Python modules and never runs
# that pass. These helpers apply the same grounding at read time: they restate
# only data the record already stores (its own presenting signs and recommended
# tests), so the text is disease-specific and introduces no new clinical claim.
# Records without usable signs/tests are left empty rather than filled with
# boilerplate. The sentence templates mirror the composers in
# scripts/template_elimination/clinical_fields_generator.py (kept local because
# ``scripts`` is not importable from every production layout).


def _is_latin(text: str) -> bool:
    return bool(text) and all(ord(c) < 0x3000 for c in text)


def _short_test_label(label: str) -> str:
    # Free-text test entries can be full sentences ("Urine culture: mandatory
    # before …"); keep only the test-name clause so the narrative stays a list.
    for sep in (":", "：", ";", " — ", " - "):
        if sep in label:
            label = label.split(sep, 1)[0]
    return label.strip()


def _en_test_label(label: str) -> str | None:
    # Tests stored as "日本語 (English gloss)" carry the English name in the
    # parenthetical; lift it so the English narrative has no CJK leakage.
    s = _short_test_label(label or "")
    if not s:
        return None
    if _is_latin(s):
        return s
    for grp in reversed(re.findall(r"[(（]([^)）]+)[)）]", s)):
        grp = grp.strip()
        if _is_latin(grp):
            return grp
    return None


def _join_names_ja(names: list, limit: int) -> str:
    seen: list[str] = []
    for n in names:
        n = (n or "").strip()
        if n and n not in seen:
            seen.append(n)
        if len(seen) >= limit:
            break
    return "・".join(seen)


def _join_names_en(names: list, limit: int) -> str:
    seen: list[str] = []
    for n in names:
        n = (n or "").strip()
        if n and n.lower() not in [s.lower() for s in seen]:
            seen.append(n)
        if len(seen) >= limit:
            break
    if not seen:
        return ""
    if len(seen) == 1:
        return seen[0]
    return ", ".join(seen[:-1]) + " and " + seen[-1]


# 2026-10 第69弾: 臨床徴候セクションのカテゴリ・テンプレートのうち「他の疾患の
# 徴候を列挙する」型（内分泌=糖尿病/甲状腺/クッシング/アジソン、皮膚=アトピー/
# 蚤アレルギー/皮膚糸状菌の分布パターン）は、鳥の糖尿病や馬EMSの臨床徴候として
# 犬猫の別疾患の所見を並べる誤記になっていた（配信DB 430件）。当該テンプレートは
# 空欄と同等に扱い、レコード自身の症状から再構成する。
CLINICAL_SIGNS_CATEGORY_TEMPLATE_MARKS = (
    "ホルモン異常または代謝障害の種類により特異的パターン",
    "分布パターンが診断に有用",
    "follow the specific hormonal or metabolic disturbance",
    "Distribution aids diagnosis:",
)


def _is_cs_category_template(text: str | None) -> bool:
    return bool(text) and any(m in text for m in CLINICAL_SIGNS_CATEGORY_TEMPLATE_MARKS)


def _ground_missing_supplementary_fields(item: dict, species: str) -> None:
    """Fill empty clinical_signs / diagnosis sections from the item's own data."""
    if not isinstance(item, dict):
        return
    # English treatment empty / Japanese-only: use the verified English mirror
    # of the curated Japanese protocol when one exists (2026-10 第71弾).
    try:
        from api.species.en_treatment_translations import en_treatment_for, ja_treatment_upgrade, needs_en_treatment

        _ja_tx = ja_treatment_upgrade(species, item.get("name") or "", item.get("treatment_ja"))
        if _ja_tx:
            item["treatment_ja"] = _ja_tx
        if needs_en_treatment(item.get("treatment")):
            _en_tx = en_treatment_for(species, item.get("name") or "")
            if _en_tx:
                item["treatment"] = _en_tx
    except ImportError:  # pragma: no cover
        pass
    # Templated "lists other diseases' signs" sections are replaced per language
    # from the record's own presenting signs (kept as-is when none resolve).
    if _is_cs_category_template(item.get("clinical_signs_ja")) or _is_cs_category_template(item.get("clinical_signs")):
        display = item.get("symptoms_display") or []
        signs_ja = _join_names_ja([d.get("name_ja") for d in display if isinstance(d, dict)], 8)
        signs_en = _join_names_en(
            [d.get("name_en") for d in display if isinstance(d, dict) and _is_latin(d.get("name_en") or "")], 8
        )
        if signs_ja and _is_cs_category_template(item.get("clinical_signs_ja")):
            item["clinical_signs_ja"] = (
                f"本症で報告される主な臨床徴候には{signs_ja}などがある。所見の種類と程度は症例や病期により異なる。"
            )
        if signs_en and _is_cs_category_template(item.get("clinical_signs")):
            item["clinical_signs"] = (
                f"Clinical signs reported in this condition include {signs_en}. "
                "Their range and severity vary between cases."
            )
    # Clinical signs: only when BOTH languages are empty (curated prose in
    # either language is never overwritten).
    cs_empty = not (item.get("clinical_signs") or "").strip() and not (item.get("clinical_signs_ja") or "").strip()
    if cs_empty:
        display = item.get("symptoms_display") or []
        signs_ja = _join_names_ja([d.get("name_ja") for d in display if isinstance(d, dict)], 8)
        signs_en = _join_names_en(
            [d.get("name_en") for d in display if isinstance(d, dict) and _is_latin(d.get("name_en") or "")], 8
        )
        if signs_ja:
            item["clinical_signs_ja"] = (
                f"本症で報告される主な臨床徴候には{signs_ja}などがある。所見の種類と程度は症例や病期により異なる。"
            )
        if signs_en:
            item["clinical_signs"] = (
                f"Clinical signs reported in this condition include {signs_en}. "
                "Their range and severity vary between cases."
            )
    # Diagnosis: fill each language independently (a Japanese-first record often
    # has diagnosis_ja but a blank English side).
    dx_en_empty = not (item.get("diagnosis") or "").strip()
    dx_ja_empty = not (item.get("diagnosis_ja") or "").strip()
    if dx_en_empty or dx_ja_empty:
        display = item.get("recommended_tests_display") or []
        if dx_ja_empty:
            tests_ja = _join_names_ja(
                [_short_test_label(d.get("name_ja") or "") for d in display if isinstance(d, dict)], 6
            )
            if tests_ja:
                item["diagnosis_ja"] = (
                    f"診断は{tests_ja}などの検査所見を、臨床徴候および病歴と併せて総合的に評価して行う。"
                )
        if dx_en_empty:
            tests_en = _join_names_en(
                [_en_test_label(d.get("name_en") or "") for d in display if isinstance(d, dict)], 6
            )
            if tests_en:
                item["diagnosis"] = (
                    f"Diagnosis is based on {tests_en}, interpreted together with the clinical signs and history."
                )


@health_bp.route("/symptoms", methods=["GET"])
def get_symptoms():
    """Return all symptoms, optionally filtered by category."""
    category = request.args.get("category")
    filtered = [s for s in SYMPTOMS if s["category"] == category] if category else SYMPTOMS

    categories = sorted({s["category"] for s in SYMPTOMS})
    return jsonify(
        {
            "total": len(filtered),
            "categories": categories,
            "symptoms": filtered,
        }
    )


@health_bp.route("/onset-options", methods=["GET"])
def get_onset_options():
    """Return available onset (time-course) and age-range options for the UI."""
    return jsonify(
        {
            "onset": {
                "label_ja": "発症時期",
                "label_en": "Onset / Time Course",
                "description_ja": "症状がいつ頃から始まったかを選択してください",
                "description_en": "Select when the symptoms started",
                "options": [
                    {
                        "id": "acute",
                        "label_ja": "急性（24時間以内）",
                        "label_en": "Acute (within 24 hours)",
                        "description_ja": "突然発症した症状",
                        "description_en": "Sudden onset symptoms",
                    },
                    {
                        "id": "subacute",
                        "label_ja": "亜急性（数日〜1週間）",
                        "label_en": "Subacute (days to ~1 week)",
                        "description_ja": "数日かけて徐々に現れた症状",
                        "description_en": "Symptoms developed over several days",
                    },
                    {
                        "id": "chronic",
                        "label_ja": "慢性（2週間以上）",
                        "label_en": "Chronic (2 weeks or more)",
                        "description_ja": "長期間にわたり持続している症状",
                        "description_en": "Persistent symptoms over weeks/months",
                    },
                ],
            },
            "age_range": {
                "label_ja": "年齢",
                "label_en": "Age",
                "description_ja": "動物の年齢を選択してください",
                "description_en": "Select the animal's age range",
                "options": [
                    {
                        "id": "puppy",
                        "label_ja": "子犬（1歳未満）",
                        "label_en": "Puppy (under 1 year)",
                        "age_range": [0, 1],
                    },
                    {
                        "id": "young",
                        "label_ja": "若齢（1〜3歳）",
                        "label_en": "Young (1–3 years)",
                        "age_range": [1, 3],
                    },
                    {
                        "id": "adult",
                        "label_ja": "成犬（3〜7歳）",
                        "label_en": "Adult (3–7 years)",
                        "age_range": [3, 7],
                    },
                    {
                        "id": "senior",
                        "label_ja": "高齢（7歳以上）",
                        "label_en": "Senior (7+ years)",
                        "age_range": [7, 20],
                    },
                ],
            },
        }
    )


@health_bp.route("/diseases", methods=["GET"])
def get_diseases():
    """Return diseases from the full database, optionally filtered by species."""
    species = request.args.get("species", "dog")

    output = []
    if species == "dog" or species is None:
        try:
            from api.species.dog_diseases import DISEASES as _DISEASE_DB
        except ImportError:
            from species.dog_diseases import DISEASES as _DISEASE_DB
        for d in _DISEASE_DB:
            symptoms = d.get("symptoms", set())
            if isinstance(symptoms, set):
                symptoms = sorted(symptoms)
            output.append(
                enrich_disease_content(
                    {
                        "name": d.get("name", ""),
                        "name_ja": d.get("name_ja", ""),
                        "description": d.get("description", ""),
                        "description_ja": d.get("description_ja", ""),
                        "pathophysiology": d.get("pathophysiology", ""),
                        "pathophysiology_ja": d.get("pathophysiology_ja", ""),
                        "causes": d.get("causes", ""),
                        "causes_ja": d.get("causes_ja", ""),
                        "prevention": d.get("prevention", ""),
                        "prevention_ja": d.get("prevention_ja", ""),
                        "treatment": d.get("treatment", ""),
                        "treatment_ja": d.get("treatment_ja", ""),
                        "prognosis": d.get("prognosis", ""),
                        "prognosis_ja": d.get("prognosis_ja", ""),
                        "clinical_signs": d.get("clinical_signs", ""),
                        "clinical_signs_ja": d.get("clinical_signs_ja", ""),
                        "diagnosis": d.get("diagnosis", ""),
                        "diagnosis_ja": d.get("diagnosis_ja", ""),
                        "severity": d.get("urgency", d.get("severity", "")),
                        "symptoms": symptoms,
                        "symptoms_display": _build_symptoms_display(symptoms, "dog"),
                        "recommended_tests_display": _build_recommended_tests_display(
                            d.get("recommended_tests") or [], "dog"
                        ),
                    },
                    "dog",
                )
            )
    elif species == "horse":
        try:
            from api.species.equine_diseases import DISEASE_DATABASE
        except ImportError:
            from species.equine_diseases import DISEASE_DATABASE

        def _ga(obj, attr, default=""):
            return getattr(obj, attr, default) if not isinstance(obj, dict) else obj.get(attr, default)

        for d in DISEASE_DATABASE:
            findings = _ga(d, "associated_findings", [])
            exams = _ga(d, "recommended_exams", []) or []
            # Horse uses (priority, ja, en) tuples; convert to display list
            exams_display = []
            exams_flat = []
            for item in exams:
                if isinstance(item, tuple) and len(item) >= 3:
                    _prio, ja_name, en_name = item[0], item[1], item[2]
                    exams_display.append({"id": en_name, "name_ja": ja_name, "name_en": en_name})
                    exams_flat.append(en_name)
                elif isinstance(item, str):
                    exams_display.append({"id": item, "name_ja": item, "name_en": item})
                    exams_flat.append(item)
            output.append(
                enrich_disease_content(
                    {
                        "name": _ga(d, "name_en"),
                        "name_ja": _ga(d, "name_ja"),
                        "description": _ga(d, "clinical_signs_detail_en") or _ga(d, "clinical_signs_detail"),
                        "description_ja": _ga(d, "description_ja"),
                        "pathophysiology": _ga(d, "pathophysiology_en"),
                        "pathophysiology_ja": _ga(d, "pathophysiology"),
                        "causes": _ga(d, "etiology_en"),
                        "causes_ja": _ga(d, "etiology") or _ga(d, "risk_factors"),
                        "prevention": _ga(d, "prevention_en"),
                        "prevention_ja": _ga(d, "prevention"),
                        "treatment": _ga(d, "treatment_protocol_en"),
                        "treatment_ja": _ga(d, "treatment_protocol") or _ga(d, "general_management"),
                        "prognosis": _ga(d, "prognosis_en"),
                        "prognosis_ja": _ga(d, "prognosis"),
                        "severity": _ga(d, "severity"),
                        "symptoms": findings,
                        "symptoms_display": _build_symptoms_display(findings, "horse"),
                        "recommended_tests": exams_flat,
                        "recommended_tests_display": exams_display,
                    },
                    "horse",
                )
            )
    else:
        import importlib

        try:
            mod = importlib.import_module(f"api.species.{species}_diseases")
        except ImportError:
            mod = importlib.import_module(f"species.{species}_diseases")
        diseases = getattr(mod, "DISEASES", [])
        for d in diseases:
            symptoms = d.get("symptoms", [])
            if isinstance(symptoms, set):
                symptoms = sorted(symptoms)
            rec_tests = d.get("recommended_tests", [])
            if isinstance(rec_tests, set):
                rec_tests = sorted(rec_tests)
            output.append(
                enrich_disease_content(
                    {
                        "name": d.get("name", d.get("name_en", "")),
                        "name_ja": d.get("name_ja", ""),
                        "description": d.get("description", d.get("description_en", "")),
                        "description_ja": d.get("description_ja", ""),
                        "pathophysiology": d.get("pathophysiology", d.get("pathophysiology_en", "")),
                        "pathophysiology_ja": d.get("pathophysiology_ja", ""),
                        "causes": d.get("causes", d.get("causes_en", "")),
                        "causes_ja": d.get("causes_ja", ""),
                        "prevention": d.get("prevention", d.get("prevention_en", "")),
                        "prevention_ja": d.get("prevention_ja", ""),
                        "treatment": d.get("treatment", d.get("treatment_en", "")),
                        "treatment_ja": d.get("treatment_ja", ""),
                        "prognosis": d.get("prognosis", d.get("prognosis_en", "")),
                        "prognosis_ja": d.get("prognosis_ja", ""),
                        "clinical_signs": d.get("clinical_signs", d.get("clinical_signs_en", "")),
                        "clinical_signs_ja": d.get("clinical_signs_ja", ""),
                        "diagnosis": d.get("diagnosis", d.get("diagnosis_en", "")),
                        "diagnosis_ja": d.get("diagnosis_ja", ""),
                        "severity": d.get("urgency", d.get("severity", "")),
                        "symptoms": symptoms,
                        "symptoms_display": _build_symptoms_display(symptoms, species),
                        "recommended_tests": rec_tests,
                        "recommended_tests_display": _build_recommended_tests_display(rec_tests, species),
                    },
                    species,
                )
            )

    # Fill empty clinical_signs / diagnosis sections from each record's own
    # stored signs and recommended tests (same grounding the SQLite build
    # applies; required here because low-memory production serves this path).
    for item in output:
        _ground_missing_supplementary_fields(item, species)

    # Collapse duplicate disease entries (same English name or same name_ja)
    # so the browser never renders two identical cards for one disease, and
    # strip stale cross-species boilerplate from the visible JA fields.
    try:
        from api.species.helpers import dedupe_disease_list, strip_cross_species_clauses

        for item in output:
            strip_cross_species_clauses(item, species)
        output = dedupe_disease_list(output)
    except ImportError:
        pass

    # Apply the non-destructive canonical consolidation map (T103), if any.
    try:
        from api.species.canonical import apply_canonical_map

        output = apply_canonical_map(output, species)
    except ImportError:
        pass

    # Overlay ONLY veterinarian-published dosage protocols (T106 publish gate).
    try:
        from api.species.treatment_overrides import apply_treatment_overrides

        output = apply_treatment_overrides(output, species)
    except ImportError:
        pass

    # Inject hiragana reading for あいうえお sorting
    for item in output:
        name_ja = item.get("name_ja", "")
        if name_ja and name_ja in _NAME_JA_READINGS:
            item["name_ja_sort"] = _NAME_JA_READINGS[name_ja]

    return jsonify(
        {
            "total": len(output),
            "diseases": output,
        }
    )


@health_bp.route("/disease-quality-report", methods=["GET"])
def disease_quality_report():
    """Return per-species disease content completeness summary."""
    species = request.args.get("species", "dog")
    base = get_diseases().get_json()
    diseases = base.get("diseases", [])
    total = len(diseases)
    avg = round(sum(float(d.get("completeness_score", 0)) for d in diseases) / total, 1) if total else 0.0
    with_missing = [d for d in diseases if d.get("missing_fields")]
    top_missing = {}
    for d in with_missing:
        for f in d.get("missing_fields", []):
            top_missing[f] = top_missing.get(f, 0) + 1
    return jsonify(
        {
            "species": species,
            "total_diseases": total,
            "average_completeness": avg,
            "diseases_with_missing_fields": len(with_missing),
            "missing_field_counts": dict(sorted(top_missing.items(), key=lambda x: x[1], reverse=True)),
        }
    )


@health_bp.route("/analyze", methods=["POST"])
def analyze():
    """
    Accept symptoms and return matched diseases.

    Request JSON:
    {
        "breed_id": "french_bulldog",    (optional)
        "symptoms": ["coughing", "labored_breathing", ...],
        "age_years": 3                    (optional)
    }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400

    symptom_ids = data.get("symptoms", [])
    if not symptom_ids or not isinstance(symptom_ids, list):
        return jsonify({"error": "symptoms must be a non-empty list"}), 400

    # Validate symptom IDs
    invalid = [s for s in symptom_ids if s not in SYMPTOM_IDS]
    if invalid:
        return (
            jsonify(
                {
                    "error": "Unknown symptom IDs",
                    "invalid_symptoms": invalid,
                    "valid_symptoms": sorted(SYMPTOM_IDS),
                }
            ),
            400,
        )

    raw_breed_id = data.get("breed_id", "")
    # Normalize breed_id: strip leading FCI number prefix (e.g. "101_french_bulldog" → "french_bulldog")
    breed_id = raw_breed_id
    if breed_id and "_" in breed_id:
        parts = breed_id.split("_", 1)
        # If first part looks like a number (FCI prefix), strip it
        if parts[0].rstrip("d").isdigit():
            breed_id = parts[1]
    age_years = data.get("age_years")

    if age_years is not None:
        try:
            age_years = float(age_years)
        except (ValueError, TypeError):
            return jsonify({"error": "age_years must be a number"}), 400

    # Onset (time-course) parameter
    onset = data.get("onset")
    if onset and onset not in ("acute", "subacute", "chronic"):
        return jsonify({"error": "onset must be 'acute', 'subacute', or 'chronic'"}), 400

    # Run analysis
    matches = _analyze_symptoms(breed_id, symptom_ids, age_years, onset=onset)

    # Build genetic test info if breed is known
    genetic_info = None
    if breed_id and breed_id in BREED_GENETIC_TESTS:
        breed_genetics = BREED_GENETIC_TESTS[breed_id]
        genetic_info = {
            "breed_name_ja": breed_genetics["name_ja"],
            "breed_name_en": breed_genetics["name_en"],
            "recommended_dna_tests": breed_genetics["dna_tests"],
            "screening_recommendations": breed_genetics["screening_recommendations"],
        }

    # Emergency flag
    has_emergency = any(m["severity"] == "emergency" for m in matches[:5])

    # Collect all unique recommended tests across top matches (up to 10)
    all_test_ids_seen = set()
    priority_tests = []
    for match in matches[:10]:
        for test in match["recommended_tests"]:
            if test["test_id"] not in all_test_ids_seen:
                all_test_ids_seen.add(test["test_id"])
                priority_tests.append(test)
    priority_tests.sort(key=lambda t: t["priority"])

    return jsonify(
        {
            "input": {
                "breed_id": breed_id,
                "symptoms": symptom_ids,
                "age_years": age_years,
                "onset": onset,
            },
            "emergency_flag": has_emergency,
            "emergency_message": (
                "緊急度の高い所見です。安定化と緊急の検査を優先してください。"
                " / EMERGENCY: prioritize stabilization and urgent workup."
                if has_emergency
                else None
            ),
            "total_matches": len(matches),
            "top_matches": matches[:10],
            "consolidated_priority_tests": priority_tests,
            "breed_genetic_info": genetic_info,
            "disclaimer": (
                "この結果は参考情報であり、獣医師による診察の代替ではありません。"
                "疾患データ（症状・リスク因子・頻度・治療法・予後・予防策）は"
                "獣医師法に触れない範囲で一般的な参考情報として記載しています。"
                " / This is for reference only and does not replace professional "
                "veterinary consultation. Disease data (symptoms, risk factors, "
                "frequency, treatment, prognosis, prevention) is presented as "
                "general reference information within the scope permitted by the "
                "Veterinary Practice Act."
            ),
            "supervised_by": {
                "name_ja": "上手 健太郎",
                "name_en": "Kentaro Kamide, DVM",
                "clinic_ja": "南相馬アニマルクリニック",
                "clinic_en": "Minamisoma Animal Clinic",
                "url": "https://www.minamisoma-vet.com/",
            },
        }
    )


@health_bp.route("/breed-risks/<breed_id>", methods=["GET"])
def get_breed_risks(breed_id):
    """Return breed-specific disease risks and genetic tests for a given breed."""
    # Find all diseases where this breed has elevated risk
    breed_diseases = []
    for disease in DISEASES:
        multiplier = disease["breed_risks"].get(breed_id)
        if multiplier is not None:
            breed_diseases.append(
                {
                    "disease_id": disease["id"],
                    "name_ja": disease["name_ja"],
                    "name_en": disease["name_en"],
                    "severity": disease["severity"],
                    "risk_multiplier": multiplier,
                    "symptoms": disease["symptoms"],
                    "recommended_tests": disease["recommended_tests"],
                }
            )

    # Sort by risk multiplier descending
    breed_diseases.sort(key=lambda d: d["risk_multiplier"], reverse=True)

    # Get genetic tests
    genetic_data = BREED_GENETIC_TESTS.get(breed_id)
    if not genetic_data and not breed_diseases:
        return (
            jsonify(
                {
                    "error": f"No data found for breed_id: {breed_id}",
                    "available_breeds": sorted(BREED_GENETIC_TESTS.keys()),
                }
            ),
            404,
        )

    response = {
        "breed_id": breed_id,
        "total_elevated_risks": len(breed_diseases),
        "disease_risks": breed_diseases,
    }

    if genetic_data:
        response["breed_name_ja"] = genetic_data["name_ja"]
        response["breed_name_en"] = genetic_data["name_en"]
        response["dna_tests"] = genetic_data["dna_tests"]
        response["screening_recommendations"] = genetic_data["screening_recommendations"]
    else:
        response["breed_name_ja"] = None
        response["breed_name_en"] = None
        response["dna_tests"] = []
        response["screening_recommendations"] = []

    return jsonify(response)
