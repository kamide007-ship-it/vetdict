"""Symptom extraction from natural language text.

Extracts symptom IDs from JP/EN text using longest-match-first strategy.
"""

from api.chat.species_data import get_species_data
from api.chat.symptom_aliases import SYMPTOM_ALIASES

# Cross-species ID mapping: dog aliases use "loss_of_appetite" but many
# species modules use "appetite_loss", "anorexia", etc. for the same concept.
# Hoisted to module scope so it can be reused by name-resolution helpers
# (e.g. follow-up question label localization).
ID_SYNONYMS: dict[str, list[str]] = {
    # Wing droop / inability to fly (2026-09 round 22): the acute
    # wing-fracture chief complaint (急に飛べない＋片翼下垂) extracted nothing.
    # bird/parrot carry wing_droop, parakeet carries drooping_wing.
    "wing_droop": ["drooping_wing", "wing_swelling", "wing_damage", "lameness"],
    "inability_to_fly": ["difficulty_flying", "reluctance_to_fly", "wing_droop", "drooping_wing"],
    # Reverse sneezing (2026-09 round 22): legacy dog carries the ID natively
    # (BOAS); other species fall back to audible upper-airway signs.
    "reverse_sneezing": ["sneezing", "wheezing", "noisy_breathing"],
    # Urticaria/angioedema (2026-08 round 14): legacy dog vocabulary carries
    # hives directly; species vocabularies express wheals as rashes/lesions.
    "hives": ["urticaria", "wheals", "skin_rashes", "skin_lesions", "swelling"],
    # Vulvar/vaginal discharge (2026-09 round 21): the alias target
    # genital_discharge had no synonym chain, so the pyometra chief complaint
    # (陰部から膿) dropped in every species vocabulary. Species modules carry
    # vaginal_discharge (cat/gp/hamster), vulvar_discharge (ferret) or
    # bloody_vaginal_discharge (rabbit); legacy dog carries vulvar_discharge.
    "genital_discharge": [
        "vaginal_discharge",
        "vulvar_discharge",
        "bloody_vaginal_discharge",
        "vaginal_bleeding",
    ],
    "vaginal_discharge": ["genital_discharge", "vulvar_discharge", "bloody_vaginal_discharge"],
    # 陰部出血（2026-10 第43回）: rabbit はネイティブ保有（子宮腺癌の古典的主訴）。
    # 非保有種は血様/陰部分泌物へフォールバック（legacy 犬は vulvar_discharge）。
    "vaginal_bleeding": ["bloody_vaginal_discharge", "vaginal_discharge", "vulvar_discharge", "genital_discharge"],
    # Stick-tail wasting (2026-09 round 21): lizard vocabulary carries
    # tail_thinning (Cryptosporidiosis hallmark); other species fall back to
    # generic wasting.
    "tail_thinning": ["weight_loss", "muscle_wasting"],
    # Appetite
    "loss_of_appetite": ["appetite_loss", "anorexia", "poor_appetite", "decreased_appetite"],
    "appetite_loss": ["loss_of_appetite", "anorexia", "poor_appetite", "decreased_appetite"],
    "anorexia": ["loss_of_appetite", "appetite_loss", "poor_appetite"],
    "increased_appetite": ["appetite_increase", "polyphagia", "increased_hunger", "gen_increased_appetite"],
    "appetite_increase": ["increased_appetite", "polyphagia", "increased_hunger"],
    # General
    "lethargy": ["depression", "inactivity", "weakness", "listlessness", "muscle_wasting"],
    "weakness": ["lethargy", "depression", "inactivity", "muscle_weakness", "generalized_weakness"],
    # ヘビの「とぐろを巻けない」等の弛緩性脱力 — snakeはネイティブ保有、
    # 他種は弛緩・立ち直り喪失系へ安全にフォールバック（2026-09 round-29）
    "muscle_weakness": ["weakness", "loss_of_righting_reflex", "generalized_weakness", "lethargy"],
    "loss_of_righting_reflex": ["muscle_weakness", "weakness", "ataxia", "paralysis", "lethargy"],
    "depression": ["lethargy", "inactivity", "weakness"],
    "fever": ["hyperthermia", "elevated_temperature"],
    "swollen_lymph_nodes": [
        "lymph_node_enlargement",
        "enlarged_lymph_nodes",
        "lymphadenopathy",
        "lymphadenomegaly",
        "lymph_node_swelling",
    ],
    # GI
    "regurgitation": ["vomiting", "emesis"],
    "diarrhea": ["loose_stool", "watery_stool", "soft_stool"],
    "vomiting": ["regurgitation", "emesis"],
    "constipation": [
        "reduced_fecal_output",
        "straining_to_defecate",
        "small_fecal_pellets",
        "decreased_fecal_output",
        # Birds/reptiles carry the tenesmus complaint as bare "straining"
        # ("いきんでいる" — egg binding, cloacal impaction); mammal species
        # resolve constipation directly so this fallback never fires there.
        "straining",
    ],
    "reduced_fecal_output": ["constipation", "small_fecal_pellets", "decreased_fecal_output"],
    "decreased_fecal_output": ["reduced_fecal_output", "constipation", "small_fecal_pellets"],
    "small_fecal_pellets": ["reduced_fecal_output", "constipation"],
    "teeth_grinding": ["bruxism", "dental_pain"],
    "abdominal_pain": ["abdominal_distension", "hunched_posture", "bloating", "bloated_abdomen"],
    "bloating": [
        "abdominal_distension",
        "abdominal_distention",
        "distended_abdomen",
        "bloated_abdomen",
        "abdominal_pain",
        # トカゲ等の体腔膨満（abdominal_swelling 表記 — 2026-10 第67弾）
        "abdominal_swelling",
        "coelomic_distension",
    ],
    "abdominal_distension": [
        "bloating",
        "abdominal_distention",
        "distended_abdomen",
        "bloated_abdomen",
        "abdominal_pain",
    ],
    # Neuro
    "seizures": ["convulsions", "fits", "epileptic_episodes"],
    "fainting": ["collapse", "syncope", "prostration", "recumbency"],
    "collapse": ["fainting", "syncope", "prostration", "recumbency"],
    "paralysis_or_paresis": [
        "paralysis",
        "paresis",
        "hind_limb_weakness",
        "hind_limb_paralysis",
        "posterior_paresis",
        "progressive_paralysis",
        "hindlimb_weakness",
        "hind_leg_weakness",
    ],
    "paralysis": ["paralysis_or_paresis", "paresis", "hind_limb_weakness", "hind_limb_paralysis"],
    # 末尾 muscle_weakness/ataxia: 後肢専用IDを持たない猫等で「後ろ足がふらつき」が
    # 脱落し「ふらつき」→tremors（中毒ddx）に落ちていた（2026-10 第67弾）
    "hind_leg_weakness": ["hind_limb_weakness", "hindlimb_weakness", "posterior_paresis", "muscle_weakness", "ataxia"],
    "hind_limb_weakness": ["hind_leg_weakness", "hindlimb_weakness", "posterior_paresis", "progressive_paralysis"],
    "jaundice": ["icterus", "yellow_skin", "yellow_mucous_membranes"],
    # Weight / body
    "weight_loss": ["emaciation", "wasting", "cachexia", "rough_coat", "poor_growth"],
    "weight_gain": ["obesity", "overweight"],
    "emaciation": ["weight_loss", "wasting", "cachexia"],
    # Skin / coat
    "excessive_drooling": ["drooling", "hypersalivation", "ptyalism"],
    # 末尾の mucus_in_mouth は爬虫類フォールバック（口の泡沫=呼吸器/口腔徴候）
    "drooling": ["excessive_drooling", "hypersalivation", "mucus_in_mouth"],
    "bad_breath": ["halitosis", "oral_odor"],
    "oral_ulcers": ["mouth_lesions", "stomatitis", "gingivitis"],
    "excessive_licking": ["itching", "pruritus", "scratching", "overgrooming", "ear_scratching", "scratching_ears"],
    "pop_eye": [
        "exophthalmia",
        "exophthalmos",
        "eye_protrusion",
        "bulging_eye",
        "eye_swelling",
        "eye_bulging",
        "enlarged_eye",
    ],
    "eye_protrusion": [
        "pop_eye",
        "exophthalmia",
        "exophthalmos",
        "eye_bulging",
        "bulging_eye",
        "eye_swelling",
        "enlarged_eye",
        "proptosis",
    ],
    "eye_swelling": [
        "pop_eye",
        "exophthalmia",
        "exophthalmos",
        "periorbital_swelling",
        "swollen_eyes",
        "bulging_eye",
        "eye_swollen",
        "eye_bulging",
        "enlarged_eye",
        "eye_protrusion",
    ],
    "eye_bulging": [
        "pop_eye",
        "exophthalmia",
        "exophthalmos",
        "eye_protrusion",
        "eye_swelling",
        "bulging_eye",
        "enlarged_eye",
        "proptosis",
        # guinea pig vocabulary expresses exophthalmos as swollen_eyes
        "swollen_eyes",
    ],
    "exophthalmos": [
        "pop_eye",
        "eye_protrusion",
        "eye_bulging",
        "eye_swelling",
        "bulging_eye",
        "enlarged_eye",
        "proptosis",
    ],
    "enlarged_eye": ["eye_bulging", "eye_swelling", "exophthalmos", "pop_eye", "eye_protrusion"],
    "ear_discharge": ["ear_infection", "ear_inflammation", "otitis", "ear_mites"],
    "blood_in_urine": ["hematuria", "bloody_urine", "uterine_bleeding", "blood_urine"],
    "blood_urine": ["blood_in_urine", "hematuria", "bloody_urine"],
    # 鳥類は bloody_droppings 表記（2026-10 第43回 — 鳥「便に血」が抽出ゼロだった）
    "blood_in_stool": ["bloody_droppings", "melena", "hematochezia", "bloody_stool", "bleeding_gums"],
    "itching": [
        "pruritus",
        "scratching",
        "scratching_ears",
        "ear_scratching",
        "excessive_grooming",
        "excessive_licking",
        "overgrooming",
    ],
    "pruritus": ["itching", "scratching", "excessive_licking"],
    # 耳の痒み: 「耳が痒い/耳をかく」→ ear_scratching。猫等の語彙は
    # scratching_ears 表記のため双方向にブリッジ（外耳炎・耳ダニが正しくランク）
    "ear_scratching": ["scratching_ears", "itching"],
    "scratching_ears": ["ear_scratching", "itching"],
    # 耳血腫（耳介の波動性腫脹）— 犬レガシー/ウサギは ear_swelling を直接保有。
    # 猫語彙は ear_inflammation 表記のためブリッジで解決する。
    "ear_swelling": ["ear_inflammation", "ear_thickening", "facial_swelling", "swelling"],
    # ドライアイ — 犬レガシーは dry_eye を直接保有。他種は眼分泌物が最近接シグナル。
    "dry_eye": ["eye_discharge"],
    "lameness_or_limping": [
        "lameness",
        "limping",
        "joint_swelling",
        "joint_pain",
        "leg_swelling",
        "foot_swelling",
        "reluctance_to_move",
        # Dog checkbox vocabulary only carries per-leg limping IDs — resolve an
        # unspecified-leg complaint ("足を引きずる"/"limping") to the most common
        # canine presentation (hindlimb: CCL rupture, hip dysplasia); the
        # matcher's _SYN cross-leg expansion then credits any-leg diseases.
        "limping_rl",
        "limping_fl",
        "limping_rr",
        "limping_fr",
    ],
    "lumps_and_bumps": ["lumps_nodules", "skin_masses", "tumors", "skin_lumps", "lumps"],
    # Hair
    "hair_loss": [
        "alopecia",
        "fur_loss",
        "feather_loss",
        "bald_patches",
        "quill_loss",
        "severe_quill_loss",
        "scaling",
        "circular_hair_loss",
    ],
    "circular_hair_loss": ["hair_loss", "alopecia", "fur_loss", "bald_patches"],
    "alopecia": ["hair_loss", "fur_loss", "bald_patches", "circular_hair_loss"],
    "feather_loss": ["hair_loss", "feather_plucking", "alopecia"],
    "skin_lesions": [
        "scaling",
        "dermatitis",
        "skin_rash",
        "crusting",
        "thick_crusting",
        "flaky_skin",
        "dry_skin",
        "shell_discoloration",
        "shell_pitting",
        "skin_crusting",
    ],
    "scaly_skin": ["scaling", "dandruff", "skin_crusting", "dry_skin", "flaky_skin"],
    "skin_crusting": ["scaling", "scaly_skin", "dandruff", "crusting"],
    "scaling": ["skin_lesions", "dandruff", "scaly_skin", "skin_crusting"],
    "dandruff": ["scaling", "scaly_skin", "skin_crusting"],
    # Eyes
    "cloudiness_in_eyes": [
        "cloudy_eyes",
        "eye_cloudiness",
        "corneal_opacity",
        "cloudy_eye",
        "corneal_cloudiness",
        "cataracts",
    ],
    "cloudy_eyes": [
        "cloudiness_in_eyes",
        "eye_cloudiness",
        "corneal_opacity",
        "cloudy_eye",
        "corneal_cloudiness",
        "cataracts",
    ],
    "cloudy_eye": ["cloudy_eyes", "cloudiness_in_eyes", "eye_cloudiness", "corneal_cloudiness", "cataracts"],
    "corneal_opacity": ["corneal_cloudiness", "cloudy_eyes", "cloudy_eye", "cloudiness_in_eyes"],
    "corneal_cloudiness": ["corneal_opacity", "cloudy_eyes", "cloudy_eye", "cloudiness_in_eyes"],
    "redness_in_eyes": ["red_eyes", "conjunctivitis", "eye_redness"],
    "eye_discharge": ["ocular_discharge", "eye_secretion", "epiphora"],
    "squinting": ["blepharospasm", "eye_squinting", "eye_pain", "eye_swelling"],
    # 「顔をこする」: チンチラ/ハリネズミ等は native 保有。他種は掻痒へフォールバック
    "pawing_at_face": ["face_rubbing", "pawing_at_eye", "pawing_at_mouth", "itching"],
    # 「イボのようなもの」: ハムスターは wart_like_growths 保有。他種は腫瘤系へ
    "wart_like_growths": ["skin_lump", "lumps", "lumps_and_bumps", "skin_masses", "skin_lesions"],
    # 慢性産卵（鳥）: parakeet は excessive_egg_laying 保有、bird は chronic_egg_laying_signs
    "excessive_egg_laying": ["chronic_egg_laying_signs"],
    # 「発情が続く」: フェレット高エストロジェン血症は persistent_estrus、鳥は慢性産卵へ
    "prolonged_estrus": [
        "persistent_estrus",
        "vulvar_swelling",
        "excessive_egg_laying",
        "chronic_egg_laying_signs",
    ],
    "tearing": ["excessive_tearing", "epiphora", "eye_discharge"],
    "excessive_tearing": ["tearing", "epiphora", "eye_discharge"],
    "vision_loss": ["blindness", "cloudy_eye", "cloudy_eyes", "cataracts"],
    # 鼻出血: ウサギ語彙は epistaxis を正規IDに持つ。他種は鼻分泌物へフォールバック
    "epistaxis": ["nose_bleeding", "bloody_nasal_discharge", "nasal_discharge"],
    # EPI hallmark の大量便: フェレット語彙は voluminous_stool を保有。他種は下痢へ
    "voluminous_stool": ["bulky_stool", "diarrhea"],
    # 猫DJDのジャンプ回避: 他種では動きたがらない・こわばりへフォールバック
    "reluctance_to_jump": ["reluctance_to_move", "stiffness"],
    # 過剰グルーミング: 語彙に無い種では舐め行動へフォールバック
    "excessive_grooming": ["overgrooming", "excessive_licking"],
    # Respiratory
    "labored_breathing": ["respiratory_distress", "dyspnea", "open_mouth_breathing", "difficulty_breathing"],
    "respiratory_distress": ["labored_breathing", "dyspnea", "open_mouth_breathing"],
    # gasping_surface is the fish-native id for surface gaping — keeps the
    # "口をパクパクさせて呼吸" gaping alias resolving for fish too.
    "open_mouth_breathing": ["labored_breathing", "respiratory_distress", "mouth_breathing", "gasping_surface"],
    "rapid_breathing": ["tachypnea", "panting", "labored_breathing"],
    "coughing": ["cough", "kennel_cough"],
    "wheezing": [
        "coughing",
        "labored_breathing",
        "respiratory_distress",
        "clicking_breathing_sounds",
        "breathing_difficulty",
        "difficulty_breathing",
    ],
    # 2026-08 第14弾: クリック音は bird のみが専用IDを持つ — 他種は喘鳴系へ
    "clicking_breathing_sounds": ["wheezing", "labored_breathing", "open_mouth_breathing"],
    # サワークロップ臭は bird のみが専用IDを持つ — parrot/parakeet はそのう系へ
    "sour_crop_odor": ["crop_stasis", "crop_distension", "regurgitation"],
    # 2026-09 第23弾: 卵塞は種によりID表記が異なる（鳥=egg_binding native、
    # トカゲ/爬虫類は総排泄腔・腹部所見で表現）— 「卵が詰まっている」を全種で解決
    "egg_binding": [
        "egg_retention",
        "dystocia",
        "cloacal_swelling",
        "abdominal_swelling",
        "straining",
    ],
    # チンチラ毛噛み: fur_chewing はチンチラのみ native — 他種は脱毛/過剰グルーミング系へ
    "fur_chewing": ["chewed_fur_tips", "barbering", "excessive_grooming", "hair_loss"],
    "patchy_short_fur": ["fur_loss_patches", "patchy_hair_loss", "hair_loss"],
    "sneezing": ["reverse_sneezing", "nasal_irritation", "nasal_discharge"],
    "nasal_discharge": ["runny_nose", "rhinorrhea", "nasal_secretion", "sneezing"],
    # Urinary
    "straining_to_urinate": [
        "dysuria",
        "urinary_straining",
        "difficulty_urinating",
        "stranguria",
        "straining_urinate",
    ],
    "straining_urinate": ["straining_to_urinate", "dysuria", "urinary_straining", "difficulty_urinating"],
    # pollakiuria (frequent small urinations) is an LUTD sign — resolve toward
    # straining before the polyuria-flavoured IDs so「おしっこの回数が多い」
    # ranks cystitis/urolithiasis rather than polyuric endocrinopathies.
    "frequent_urination": [
        "pollakiuria",
        "straining_to_urinate",
        "straining_urinate",
        "polyuria",
        "excessive_urination",
        "increased_urination",
    ],
    # 尿の「量」は多尿 — polyuria系を頻尿（LUTD優先チェーン）より先に解決する
    "excessive_urination": [
        "polyuria",
        "increased_urination",
        "polyuria_polydipsia",
        "frequent_urination",
        "pollakiuria",
    ],
    "increased_urination": ["excessive_urination", "frequent_urination", "polyuria", "pollakiuria"],
    "cloudy_urine": ["turbid_urine", "murky_urine"],
    "foul_smelling_urine": ["malodorous_urine", "urine_odor"],
    "incontinence": ["urine_leakage", "urinary_incontinence"],
    "increased_thirst": ["excessive_thirst", "polydipsia"],
    "excessive_thirst": ["increased_thirst", "polydipsia"],
    "polydipsia": ["excessive_thirst", "increased_thirst"],
    "polyuria": ["excessive_urination", "frequent_urination", "increased_urination"],
    # Musculoskeletal
    "joint_pain_or_stiffness": ["joint_pain", "arthritis", "stiffness"],
    # Behavior
    "anxiety": ["restlessness", "pacing", "nervousness", "hyperactivity"],
    "self_mutilation": ["self_chewing", "self_harm", "overgrooming", "feather_plucking"],
    "self_chewing": ["self_mutilation", "self_harm"],
    "behavioral_change": ["behavioral_changes", "aggression", "depression", "restlessness"],
    "behavioral_changes": ["behavioral_change", "aggression", "depression"],
    # Head
    "head_tilt": ["vestibular_signs", "torticollis", "wry_neck", "nystagmus"],
    "nystagmus": ["head_tilt", "vestibular_signs", "rolling"],
    "ataxia": ["tremors", "incoordination", "wobbling", "unsteady_gait"],
    "tremors": ["shaking", "trembling", "muscle_tremors", "ataxia"],
    "wobbling": ["ataxia", "incoordination", "unsteady_gait", "stumbling"],
    # Reptile-specific
    "dysecdysis": ["abnormal_shedding", "retained_shed", "shedding_problems", "retained_skin"],
    "retained_shed": ["dysecdysis", "retained_skin", "shedding_problems"],
    "retained_skin": ["dysecdysis", "retained_shed", "shedding_problems"],
    "soft_bones": [
        "bone_weakness",
        "jaw_softening",
        "shell_soft_spots",
        "fractures",
        "bone_deformity",
        "shell_softening",
        "soft_shell",
    ],
    "bone_deformity": ["bone_swelling", "limb_deformity", "soft_bones", "shell_deformity", "fractures"],
    # 四肢の弯曲（爬虫類MBD/くる病の飼い主表現「脚が曲がってきた」）—
    # limb_deformity を持たない種（lizard等）では soft_bones/swollen_limbs に解決
    "limb_deformity": ["bone_deformity", "soft_bones", "swollen_limbs", "fractures"],
    "shell_softening": ["soft_shell", "soft_bones", "shell_soft_spots", "shell_deformity"],
    "soft_shell": ["shell_softening", "soft_bones", "shell_soft_spots", "shell_deformity"],
    "shell_deformity": ["bone_deformity", "soft_shell", "shell_softening"],
    "mouth_lesions": ["oral_lesions", "stomatitis", "mouth_rot"],
    "mucus_in_mouth": ["oral_mucus", "mouth_discharge"],
    # 2026-09 第21回精度スイープ: 口周囲の排膿主訴（マウスロット/顎膿瘍）。
    # oral_discharge を持たない種では mouth_lesions → drooling の順にフォールバック
    "oral_discharge": ["mouth_lesions", "mouth_discharge", "mouth_rot", "drooling"],
    # 直腸脱/クロアカ脱（「お尻から赤いものが出ている」）— 種ごとのID表記ゆれを吸収
    # 爬虫類（lizard等）は tissue_protruding_from_cloaca / tissue_prolapse /
    # cloacal_swelling 表記のため、そのIDにもフォールバック（2026-08 第11回スイープ:
    # トカゲ「お尻から何か出ている」が抽出後に解決不能だった）
    "rectal_prolapse": [
        "rectal_protrusion",
        "cloacal_prolapse",
        "prolapse",
        "tissue_protruding_from_cloaca",
        "tissue_prolapse",
        "cloacal_swelling",
    ],
    "rectal_protrusion": ["rectal_prolapse", "cloacal_prolapse"],
    "cloacal_prolapse": [
        "rectal_prolapse",
        "rectal_protrusion",
        "prolapse",
        "tissue_protruding_from_cloaca",
        "tissue_prolapse",
    ],
    # 2026-08 第11回スイープ: 条虫片節・回虫の飼い主主訴（「便に白い米粒」）と
    # 嘴過長・スペクタクル残留の種別ID表記ゆれ
    "worms_in_stool": ["visible_worms", "visible_parasites", "diarrhea"],
    "overgrown_beak": ["beak_deformity", "beak_overgrowth"],
    "beak_deformity": ["beak_overgrowth", "overgrown_beak", "crusty_beak"],
    "miliary_dermatitis": ["crusting", "skin_lesions", "itching"],
    # 2026-10 第77弾: 耳の触診痛・脂漏（非保有種の安全フォールバック）
    "ear_pain": ["ear_inflammation", "scratching_ears", "ear_scratching", "head_shaking"],
    "greasy_skin": ["greasy_coat", "seborrhea", "oily_skin", "skin_scaling", "scaling", "skin_lesions"],
    # 2026-09 第18回スイープ: 「毛が抜けた」→fur_loss_patches が斑状脱毛IDを
    # 持たない種（ハムスター等）で脱落していた / うずくまり主訴の鳥への橋渡し
    # （卵詰まりのケージ底着座・膨羽へフォールバック）/ フクロモモンガ尾自咬
    "fur_loss_patches": ["hair_loss", "circular_hair_loss", "patchy_hair_loss", "alopecia"],
    "hunched_posture": [
        "abdominal_pain",
        "reluctance_to_move",
        "sitting_on_cage_floor",
        "fluffed_feathers",
        "lethargy",
    ],
    "tail_chewing": ["self_mutilation", "tail_injury"],
    # 犬の尾追い（レガシー犬DBは tail_chasing をネイティブ保有 — 他種は
    # 自咬/常同のフォールバックへ）
    "tail_chasing": ["tail_chewing", "self_mutilation", "circling"],
    # ウサギ/モルモットの白色泥状尿（尿路スラッジ）— 他種は色調系へ
    "thick_white_urine": ["urine_staining", "dark_urine", "cloudy_urine"],
    # 鳥の脚力低下 — 他種は後肢虚弱/筋力低下系へ
    "leg_weakness": ["hind_leg_weakness", "leg_paralysis", "muscle_weakness", "weakness", "lameness"],
    # ヘビダニ等の「動く点」— 種語彙により寄生虫系へフォールバック
    "visible_mites": ["visible_parasites", "external_parasites", "mites", "fleas"],
    # ノミ目撃・尾根部病変（2026-10 第70弾）— 非保有種はノミ/外部寄生虫→掻痒へ
    "flea_signs": ["fleas", "flea_infestation", "visible_parasites", "external_parasites", "itching", "hair_loss"],
    "sitting_on_cage_floor": ["fluffed_feathers", "lethargy"],
    "retained_spectacle": ["dysecdysis", "cloudy_eyes", "eye_opacity"],
    # 2026-09 Round 34: ウサギ盲腸便付着（非保有種は軟便/下痢へ安全フォールバック）
    "abnormal_cecotropes": ["cecotrope_impaction", "soft_stool", "diarrhea"],
    # 2026-08 Round 13: フェレット低血糖の口掻き・チンチラ熱中症の耳充血・
    # 乳腺腫大の種別ID表記ゆれ（cat=mammary_masses）
    "pawing_at_mouth": ["pawing_at_face", "drooling", "difficulty_eating"],
    "red_ears": ["ear_redness"],
    "ear_redness": ["red_ears"],
    "mammary_swelling": ["mammary_masses", "mammary_enlargement", "lumps"],
    # Limbs / extremities
    "cold_limbs": ["cold_extremities", "poor_circulation"],
    "cold_extremities": ["cold_limbs", "poor_circulation"],
    # 2026-08 第9回精度スイープ: 心不全・頸部痛・鳥緑色便の主訴が解決不能だった
    "exercise_intolerance": ["resp_exercise_intolerance", "lethargy"],
    "cyanosis": [
        "blue_gums",
        "labored_breathing",
        "difficulty_breathing",
        "breathing_difficulty",
        "respiratory_distress",
    ],
    "neck_stiffness": ["neck_pain", "stiffness", "reluctance_to_move", "reluctance_move", "pain"],
    # 犬IVDD（胸腰部）主訴「背中を痛がる・抱き上げると鳴く」— back_pain を持たない
    # 種語彙では脊椎痛/疼痛/動きたがらない/円背姿勢へ安全にフォールバック
    "back_pain": ["spinal_pain", "pain", "reluctance_to_move", "reluctance_move", "hunched_posture"],
    # モルモット尿石症の排尿時発声 — 当該IDを持たない種では排尿困難/発声変化へ
    "squealing_when_urinating": ["straining_to_urinate", "vocalization_changes", "pain"],
    # 鳥の緑色便（ビリベルジン尿）— 種ごとの便ID表記ゆれを吸収し、
    # 該当IDを持たない哺乳類等では diarrhea にフォールバック
    "diarrhea_green": [
        "yellow_green_droppings",
        "diarrhea_yellow_green",
        "green_droppings",
        "green_diarrhea",
        "green_mucoid_stool",
        "diarrhea",
    ],
    # 「皮膚に白いもの」— 両生類は白斑/綿状増殖、魚は白点に解決
    "white_patches_skin": ["white_patches", "cotton_like_growth", "white_spots"],
    # Bird-specific
    "fluffed_feathers": ["feather_fluffing", "puffed_up", "ruffled_feathers"],
    "feather_plucking": ["feather_loss", "self_mutilation", "feather_destructive_behavior"],
    "crop_swelling": ["crop_stasis", "ingluvitis", "crop_distension"],
    "crop_stasis": ["crop_swelling", "ingluvitis"],
    # Fish fin
    "frayed_fins": ["fin_rot", "fin_erosion", "ragged_fins"],
    "fin_rot": ["frayed_fins", "fin_erosion"],
    # 発赤→出血のチェーンは魚・両生類の出血性発赤のためのもの。哺乳類・鳥で
    # 「皮膚が赤くなっている」が bleeding/hemorrhage に化けないよう、皮膚病変を
    # 出血より先に置く（2026-10 第43回監査 — 猫/鳥/オウムで bleeding 誤抽出）。
    "redness_skin": ["skin_redness", "skin_rashes", "skin_lesions", "hemorrhage", "fin_hemorrhage", "bleeding"],
    "skin_redness": ["redness_skin", "red_legs", "red_ventrum", "skin_rashes", "skin_lesions", "hemorrhage"],
    "fin_hemorrhage": ["redness_skin", "hemorrhage"],
    # Hamster
    "wet_tail": ["diarrhea", "watery_diarrhea"],
    # Skin / coat additional
    "thinning_skin": ["skin_fragility", "thin_skin", "fragile_skin"],
    "poor_coat": ["dry_skin", "rough_coat", "dull_coat", "greasy_coat", "unkempt_coat"],
    "rough_coat": ["poor_coat", "dry_skin", "dull_coat"],
    # 慢性アトピーの苔癬化（2026-09 Round 19 — 種により thickened_skin 表記）
    "skin_thickening": ["thickened_skin", "skin_rashes", "skin_lesions", "dry_skin"],
    # 腹腔内腫瘤の触知（フェレット abdominal_masses / 他種は単数形・汎用IDへ）
    "abdominal_masses": [
        "abdominal_mass",
        "subcutaneous_mass",
        "lumps",
        "abdominal_distension",
    ],
    # Ferret reproductive
    "vulvar_swelling": ["vulvar_discharge", "genital_swelling"],
    "prostatic_enlargement": ["prostate_enlargement", "enlarged_prostate"],
    # Cardiac
    "bradycardia": ["slow_heart_rate"],
    # Cheek / oral
    "cheek_swelling": ["bloating", "cheek_pouch_prolapse", "facial_swelling"],
    "cheek_pouch_prolapse": ["cheek_swelling"],
    "jaw_swelling": ["facial_swelling", "swelling"],
    "abscess": ["draining_wound", "discharge", "swelling"],
    # 2026-10 第41回監査: 新規抽出IDの種フォールバック
    "chin_swelling": ["crusting", "skin_lesions", "skin_rashes"],
    "black_tarry_stool": ["tarry_stool", "melena", "blood_in_stool", "bloody_stool"],
    "white_deposits_on_joints": ["gout_deposits", "joint_swelling", "swollen_joints", "lameness"],
    "overgrown_teeth": [
        "dental_overgrowth",
        "incisor_overgrowth",
        "molar_overgrowth",
        "tooth_overgrowth",
        "malocclusion",
        "visible_tooth_overgrowth",
    ],
    "dental_overgrowth": [
        "overgrown_teeth",
        "incisor_overgrowth",
        "molar_overgrowth",
        "malocclusion",
        "visible_tooth_overgrowth",
    ],
    "visible_tooth_overgrowth": ["overgrown_teeth", "dental_overgrowth", "malocclusion"],
    # 2026-10: 受け口/出っ歯/噛み合わせ主訴。犬レガシーDBは malocclusion を
    # ネイティブ保有。ウサギ・齧歯類は過長歯系ID、他種は食べにくさへ解決。
    "malocclusion": [
        "overgrown_teeth",
        "dental_overgrowth",
        "incisor_overgrowth",
        "visible_tooth_overgrowth",
        "difficulty_eating",
    ],
    # 2026-10: 欠歯主訴。犬レガシーDBは missing_teeth をネイティブ保有。
    # 非保有種は歯の喪失・摂食困難系へ安全にフォールバック
    "missing_teeth": [
        "tooth_loss",
        "loose_teeth",
        "difficulty_eating",
    ],
    "scaly_legs": ["leg_scales", "scaly_face"],
    "leg_scales": ["scaly_legs", "scaly_face"],
    # Pain
    "pain": ["lethargy", "vocalization"],
    # Oral — mouth_lesions/mucus_in_mouth appended so the caseous-exudate
    # aliases (チーズ状→stomatitis) still resolve in species whose vocabulary
    # spells the oral finding differently (2026-09 第25弾).
    "stomatitis": ["oral_ulcers", "bad_breath", "excessive_drooling", "mouth_lesions", "mucus_in_mouth"],
    # チンチラ等の耳介下垂 — 中耳炎/外耳炎の随伴所見（2026-09 第25弾）
    "ear_drooping": ["head_tilt", "head_shaking", "ear_discharge"],
    # 顔面神経麻痺の飼い主表現「顔が歪んで耳が下がっている」（2026-10 第39回）。
    # 猫 facial_nerve_paralysis/ear_droop・ウサギ facial_drooping・フェレット
    # facial_asymmetry へ解決する。非保有種では未マッチのまま（顔面の歪みを
    # 頭位傾斜など別の身体所見に置き換えない）
    "facial_droop": [
        "facial_drooping",
        "facial_nerve_paralysis",
        "facial_asymmetry",
        "ear_droop",
        "ear_drooping",
    ],
    # 猫の蹠行姿勢（かかと歩行 = 糖尿病性神経障害）。他種は後肢虚弱へ
    # 安全にフォールバック（2026-09 第26弾）
    "plantigrade_stance": ["hind_leg_weakness", "hind_limb_weakness", "weakness", "ataxia"],
    # 出血斑 — 両生類はネイティブ petechiae（レッドレッグの定義的所見）、
    # 他種は皮膚出血/病変へフォールバック（2026-09 第26弾）
    "petechiae": ["skin_hemorrhage", "hemorrhage", "bruising", "skin_lesions"],
    # Location-free bleeding mention ("血が出ている") — generic haemorrhage
    # signal; species without a bare "bleeding" ID degrade to their
    # haemorrhage/petechiae vocabulary instead of the old (wrong)
    # genital_discharge hijack.
    "bleeding": ["hemorrhage", "skin_hemorrhage", "petechiae", "bruising"],
    # Perianal
    "perineal_swelling": ["perianal_irritation", "swelling"],
    # Guinea pig scurvy
    "bleeding_gums": ["swollen_gums", "oral_bleeding"],
    "swollen_joints": ["joint_swelling", "lameness_or_limping", "lameness"],
    # Fish
    "darkened_coloration": ["dark_coloration", "discoloration"],
    "dark_coloration": ["darkened_coloration", "discoloration"],
    # Amphibian
    "red_legs": ["red_ventrum", "skin_redness", "hemorrhage"],
    "red_ventrum": ["red_legs", "skin_redness", "hemorrhage"],
    "edema": ["swelling", "bloating", "ascites"],
    # Effusion / ascites (dogs/cats use "bloated_abdomen" / "abdominal_pain")
    "effusion": ["pleural_effusion", "abdominal_distension", "ascites", "bloated_abdomen"],
    "pleural_effusion": ["effusion", "labored_breathing"],
    "ascites": ["effusion", "abdominal_distension", "bloating", "dropsy", "bloated_abdomen", "abdominal_pain"],
    "dropsy": ["bloating", "edema", "ascites", "abdominal_distension", "bloated_abdomen", "abdominal_pain"],
    # NOTE: bloating / abdominal_distension keys defined earlier; bloated_abdomen added there
    # Swelling (generic)
    "swelling": ["facial_swelling", "eye_swelling", "edema"],
    # --- 2026-08 accuracy sweep round 6 ---
    # Plantar lesions: species-specific pododermatitis IDs, falling back to
    # lameness only where no foot vocabulary exists.
    "foot_sores": [
        "pododermatitis_signs",
        "foot_lesions",
        "foot_redness",
        "foot_swelling",
        "swollen_foot",
        "bumblefoot",
        "lameness_or_limping",
        "limping",
    ],
    # Non-productive retching gestures (ferret Helicobacter/gastric ulcer sign);
    # species without a retching ID fall back to vomiting for matching.
    "unproductive_retching": ["retching", "nausea", "vomiting"],
    # 猫以外は非生産的えずき→嘔吐系へ（2026-10 第81弾）
    "hairball_retching": ["unproductive_retching", "retching", "coughing", "vomiting"],
    # Interdigital/pad-web redness (2026-09 round 36): site-specific canine
    # pododermatitis signal; species without a paw ID fall back to the
    # generic dermatitis chain (previous behaviour for these aliases).
    "paw_redness": [
        "pododermatitis_signs",
        "foot_lesions",
        "foot_sores",
        "skin_redness",
        "itching",
    ],
    # Overgrown/ingrown claws: cat carries nail_abnormalities natively,
    # guinea pig uses curled_nails; other species degrade to foot/lameness
    # signals (an ingrown claw presents as a painful foot).
    "nail_abnormalities": [
        "curled_nails",
        "overgrown_nails",
        "foot_sores",
        "lameness",
    ],
    # Falling off the perch: parakeet/parrot vocabularies carry perch deficits
    # under different IDs; neuro fallback for other avians.
    "falling_off_perch": ["inability_to_perch", "difficulty_perching", "ataxia", "incoordination"],
    # Reluctance to move (pain sign in small herbivores); fall back to
    # lameness/lethargy where the species lacks the dedicated ID.
    "reluctance_to_move": ["lameness_or_limping", "limping", "lethargy"],
    # Oral pain presenting as difficulty eating (dental/stomatitis complaints).
    "difficulty_eating": ["dropping_food", "dysphagia", "appetite_loss", "loss_of_appetite"],
    # Moist erosive skin lesions ("ジュクジュク"): hot_spots is the legacy dog
    # ID; other species fall back to their generic lesion vocabulary.
    "hot_spots": ["skin_lesions", "skin_rashes", "skin_ulcers", "moist_dermatitis"],
    # かさぶた ("かさぶたがある" alias resolves to crusting, which the dog
    # vocabulary lacks — bridge to the lesion IDs so crusting complaints reach
    # zinc-responsive dermatosis and pyoderma).
    # 耳道内痂皮（ウサギ耳疥癬のネイティブID）— 非保有種は耳分泌物・耳掻痒へ（2026-10 第40回）
    "ear_crusting": ["ear_discharge", "ear_scratching", "scratching_ears", "crusting", "skin_lesions"],
    "crusting": ["crusty_skin", "skin_crusting", "skin_lesions", "skin_rashes"],
    # Scaly-face mite (Knemidokoptes) complaints — parakeet carries the
    # specific IDs; bird/parrot fall back to their facial-lesion IDs.
    "crusty_beak": ["beak_deformity", "crusty_lesions_on_face", "crusting", "skin_lesions"],
    "scaly_face": ["crusty_lesions_on_face", "crusty_beak", "thickened_skin", "skin_lesions"],
    # 発疹/湿疹 resolve to the legacy skin_rashes ID; species vocabularies
    # carry rashes under their generic lesion IDs.
    "skin_rashes": ["skin_lesions", "skin_redness", "rash", "rashes"],
    # --- 2026-08 round-10 sweep bridges ---
    # ボルボリグミ（お腹がキュルキュル）: no species carries a dedicated
    # borborygmi ID — bridge to the nausea/gas vocabulary.
    "stomach_gurgling": ["nausea", "bloating", "abdominal_distension"],
    # 草を食べたがる (grass eating — owner-reported nausea proxy): species
    # vocabularies carry nausea only sporadically — fall back to vomiting.
    "nausea": ["vomiting", "retching", "drooling"],
    # 声がかすれる (bark/voice change — the GOLPP hallmark): cat and the legacy
    # dog vocabulary carry voice_change directly; others fall back to the
    # airway-noise IDs.
    "voice_change": ["vocalization_changes", "wheezing", "stridor"],
    # カサカサ (dry flaky skin): the cat vocabulary expresses it as scaling —
    # without this bridge the ear-tip mange complaint lost the sign entirely.
    "dry_skin": ["scaling", "flaky_skin", "skin_scaling", "skin_lesions"],
    # --- 2026-08 round-13 sweep bridges ---
    # あごが濡れている (slobbers/wet chin — the rabbit/rodent dental hallmark):
    # guinea pig and chinchilla carry wet_chin natively; the rabbit vocabulary
    # expresses ptyalism as drooling/salivation/dewlap_wetness.
    # 腰を左右に振る歩様（股関節形成不全・変性性脊髄症 — 2026-10 第83弾）
    # 陰部を舐める（犬: 尿路感染・膣炎の所見、猫: FIC の会陰部グルーミング — 2026-10 第83弾）
    "genital_licking": ["excessive_grooming", "excessive_licking", "frequent_urination"],
    "swaying_gait": ["hind_leg_weakness", "hind_limb_weakness", "ataxia", "lameness"],
    "wet_chin": ["drooling", "salivation", "dewlap_wetness", "facial_wetness"],
    # キーキー鳴く (screaming/vocal change): the cat vocabulary carries
    # vocalization_changes natively; ferret and most small mammals use bare
    # vocalization, birds use screaming/pain_vocalization.
    "vocalization_changes": [
        "vocalization",
        "screaming",
        "pain_vocalization",
        "distress_vocalizations",
    ],
    # 尿が茶色い (pigmenturia — haemoglobin/bilirubin): cat/rabbit/hedgehog
    # carry dark_urine natively; others express discoloured urine as
    # red_urine / blood_in_urine.
    "dark_urine": ["red_urine", "blood_in_urine"],
    # おしっこがオレンジ (orange urine): rabbit carries red_urine natively
    # (benign porphyrin pigmenturia is orange-red); elsewhere discoloured
    # urine maps to dark_urine/blood_in_urine.
    "red_urine": ["dark_urine", "blood_in_urine"],
    # 骨が折れたかも (suspected fracture — observable is lameness): most
    # vocabularies carry limping; bridge the rest to their lameness ids.
    "limping": ["lameness", "lameness_or_limping", "limb_swelling"],
    # 止まり木を握れない (grip loss): bird carries inability_to_perch natively;
    # psittacine vocabularies vary — bridge to the perching/limb-weakness IDs.
    "inability_to_perch": ["difficulty_perching", "falling_off_perch", "leg_weakness"],
    # 口をくちゃくちゃ (jaw chattering — feline oral pain/FORL sign): only the
    # cat vocabulary carries it natively; bridge to eating-difficulty IDs.
    # pawing_at_mouth leads: in ferrets jaw-smacking/mouth-pawing is the
    # insulinoma hypoglycemia presentation (Quesenberry & Carpenter 4th ed);
    # cats carry jaw_chattering natively so this chain never fires for them.
    "jaw_chattering": ["pawing_at_mouth", "difficulty_eating", "drooling", "mouth_pain"],
    # 2026-10 第50回: 歯の吸収・欠損（猫ネイティブ）。他種は歯科/摂食困難へ
    "tooth_loss": ["missing_teeth", "loose_teeth", "dental_disease", "difficulty_eating", "drooling"],
    # --- 2026-08 round-14 sweep bridges ---
    # 口の中にできもの (oral mass): the legacy dog vocabulary now carries
    # oral_mass natively (oral-tumor entry); other species express visible
    # oral pathology as mouth_lesions / oral swellings / generic masses.
    "oral_mass": ["mouth_lesions", "oral_lesions", "mouth_sores", "lumps_and_bumps"],
    # 脚に白いかさぶた (scaly leg — Knemidocoptes): bird carries
    # crusty_lesions_on_legs natively; the parakeet vocabulary expresses the
    # same mite crusting as leg_scales/scaly_face, others as generic crusting.
    "crusty_lesions_on_legs": ["leg_scales", "scaly_face", "crusting", "skin_lesions"],
    # --- 2026-08 Round 15 sweep ---
    # いびき (stertor/snoring — BOAS complaint): cat/ferret/dog carry it
    # natively; bridge to the noisy/labored-breathing IDs elsewhere.
    "snoring": ["noisy_breathing", "wheezing", "labored_breathing"],
    # 急性後肢麻痺: rabbit carries hind_limb_paralysis natively; bridge to
    # the weakness/paralysis IDs used by the other vocabularies.
    "hind_limb_paralysis": [
        "hind_leg_paralysis",
        "hind_limb_weakness",
        "paralysis",
        "dragging_hind_legs",
        "inability_to_stand",
    ],
    # 白猫の耳介先端SCC: only the cat vocabulary carries ear_tip_lesions —
    # bridge to crusting/skin lesions for other species.
    "ear_tip_lesions": ["crusting", "skin_lesions"],
    "non_healing_wound": ["skin_ulcers", "skin_lesions", "wounds"],
    # 爬虫類MBDのラバージョー: lizard carries jaw_softening natively.
    "jaw_softening": ["rubber_jaw", "soft_bones", "swollen_jaw"],
    # --- 2026-09 Round 27 sweep ---
    # 歯がぐらぐら (loose/mobile teeth — periodontal disease and guinea-pig
    # scurvy hallmark): guinea_pig carries loose_teeth natively; cat expresses
    # tooth mobility as tooth_loss; other vocabularies fall back to the oral
    # signs that co-report with dental disease.
    "loose_teeth": ["tooth_loss", "teeth_problems", "difficulty_eating", "bad_breath"],
    # ハエウジ症（フライストライク）: rabbit は maggots_visible をネイティブ保有。
    # 他種は湿潤性皮膚病変系へ安全にフォールバック（2026-09 round-30）
    "maggots_visible": ["skin_lesions", "wounds", "skin_ulcers", "moist_dermatitis"],
    # --- 2026-09 Round 32 sweep ---
    # 嘴・粘膜蒼白（鳥の「くちばしの色が薄い」）: parakeet/bird は
    # pale_mucous_membranes をネイティブ保有。他種は貧血系へフォールバック。
    "pale_mucous_membranes": ["pale_gums", "pale_comb", "anemia", "weakness"],
    # --- 2026-10 Round 38 sweep ---
    # 歯茎蒼白（「歯茎が白っぽい」）: cat/ferret 等は pale_gums をネイティブ
    # 保有。非保有種は粘膜蒼白→貧血系へフォールバック（逆方向チェーン）。
    "pale_gums": ["pale_mucous_membranes", "pale_comb", "anemia", "weakness"],
    # 暑熱曝露フラグ（犬レガシーのみネイティブ）— 他種は高体温系の所見へ
    "heat_exposure": ["hyperthermia", "heat_stress"],
    # 浮力異常（「浮いたまま沈めない」）: amphibian は buoyancy_problems を
    # ネイティブ保有。fish は遊泳異常系の語彙のため安全にフォールバック。
    "buoyancy_problems": [
        "inability_to_sink",
        "swimming_upside_down",
        "abnormal_swimming",
        "erratic_swimming",
        "bloating",
    ],
    # --- 2026-10 Round 43 sweep ---
    # 耳道発赤（「耳の中が赤い」）: 猫等は ear_inflammation をネイティブ保有。
    # 非保有種は外耳炎の他徴候へフォールバック。
    "ear_inflammation": ["ear_redness", "ear_discharge", "ear_scratching", "scratching_ears", "head_shaking"],
    # 虹彩変色: cat はネイティブ保有。非保有種は眼の混濁・ぶどう膜炎徴候へ。
    "iris_color_change": ["uveitis_signs", "eye_redness", "cloudy_eye", "cloudy_eyes", "eye_discharge"],
    # 羽毛異常: parrot は feather_abnormalities も保有。
    "abnormal_feathers": ["feather_abnormalities", "feather_discoloration", "feather_loss", "poor_feather_quality"],
    # 口腔内の白い膜（カンジダ/トリコモナス/ビタミンA欠乏 — 2026-10 第45回）
    "white_patches_in_mouth": ["oral_plaques", "oral_lesions", "mouth_lesions", "stomatitis", "oral_irritation"],
    # 2026-10 第71弾: 口腔腫脹・肛門周囲腫脹のフォールバック
    "swollen_gums": ["gum_swelling", "gingivitis", "stomatitis", "mouth_lesions", "facial_swelling"],
    "perianal_swelling": ["anal_sac_swelling", "perineal_swelling", "scooting", "swelling"],
    # 皮膚のさざ波様痙攣（猫知覚過敏症候群の定義的所見 — 2026-10 第46回）。非保有種は掻痒/振戦へ
    "skin_twitching": ["skin_rippling", "itching", "tremors"],
    # 片肢の麻痺（セキセイの腎腫瘍・精巣腫瘍による坐骨神経圧迫の古典像）。非保有種は虚弱/跛行へ
    "leg_paralysis": ["unilateral_leg_paralysis", "leg_weakness", "hind_limb_paralysis", "paralysis", "lameness"],
    # 2026-10 第73弾: 頸部腹側のしこり（猫の甲状腺結節）。非保有種はリンパ節腫大/腫瘤へ
    "palpable_thyroid_nodule": ["swollen_lymph_nodes", "lymph_node_enlargement", "lumps", "lumps_and_bumps"],
    # 頸部腹側屈曲（猫の低K血症性ポリミオパチー・チアミン欠乏）。非保有種は虚弱へ
    "ventroflexion_of_neck": ["neck_ventroflexion", "muscle_weakness", "weakness", "lethargy"],
    # 2026-10 第74弾: 包皮・陰茎からの分泌物（雄の亀頭包皮炎・前立腺疾患）。
    # フェレットは discharge_from_prepuce（副腎疾患の前立腺嚢胞）を保有。
    # 雌用の vulvar_discharge へは決してフォールバックしない（子宮蓄膿症の誤誘導防止）。
    "lactation": ["mammary_swelling", "mammary_gland_swelling", "mammary_masses", "mammary_mass"],
    "preputial_discharge": ["discharge_from_prepuce", "genital_discharge", "preputial_swelling", "genital_lesions"],
    # 扁平便 — 非保有種は便秘系へ（2026-10 第82弾）
    "flat_stool": ["constipation", "straining_to_defecate", "straining"],
}

# 部位特異的ID → それに包含される汎用ID（両方抽出された場合は汎用側を落とす）
_SUBSUMES: dict[str, set[str]] = {
    "palpable_thyroid_nodule": {"lumps", "lumps_and_bumps", "lumps_bumps"},
    # 部位を特定した疼痛（脊椎・尾根部/腹部）は「痛がる」の汎用 pain を包含する
    # （「尻尾を触ると痛がります」で汎用 pain が緑内障へ誘導していた — 2026-10 第74弾）
    "back_pain": {"pain"},
    "abdominal_pain": {"pain"},
    # 肛門周囲の腫瘤（2026-10 第50回）は部位特異 — 汎用「しこり」で乳腺/皮膚腫瘍へ散らさない
    "perianal_swelling": {"lumps", "lumps_and_bumps", "lumps_bumps"},
    # 歯の吸収・欠損は口腔の局所痛を包含
    "tooth_loss": {"pain"},
    # 耳の触診痛（2026-10 第77弾）— 「耳を触ると痛がる」で汎用 pain が緑内障へ散らない
    "ear_pain": {"pain"},
    # 頸部痛（2026-10 第78弾）— 「首を痛がってキャンと鳴く」で汎用 pain が眼科へ散らない
    "neck_pain": {"pain"},
    # リンパ節腫大（首のしこり）は部位特異 — 汎用「しこり」で脂肪腫・肉腫へ散らさない（2026-10 第83弾）
    "swollen_lymph_nodes": {"lumps", "lumps_and_bumps", "lumps_bumps"},
    "lymph_node_enlargement": {"lumps", "lumps_and_bumps", "lumps_bumps"},
    "enlarged_lymph_nodes": {"lumps", "lumps_and_bumps", "lumps_bumps"},
}

# 眼の所見と同時に抽出された汎用「痛がる/痛そう」は眼痛として読む
# （猫「目が白く濁って痛そう」で汎用 pain が臍ヘルニア・腫瘍へ散っていた — 2026-10 第77弾）
_EYE_ID_TOKENS = ("eye", "corne", "squint", "tear", "cloud", "pupil", "iris", "blind")

# Backwards-compat alias (some older imports use the private name).
_ID_SYNONYMS = ID_SYNONYMS


# 否定表現ガード: 「咳はない」「嘔吐はしていない」「下痢なし」のように、症状語の直後に
# 否定が続く場合はその症状を抽出しない（従来は「咳はない」でも coughing が抽出され、
# 除外情報のつもりの入力が逆に鑑別を汚染していた）。
# 保守的設計: 症状語の直後（は/も + まだ/特に を許容）に否定語が続く場合のみ発火。
# 「食欲がない」「飲み込めない」のような否定形を内包するエイリアス自体は、マッチ範囲の
# 後ろを検査するため影響を受けない。
import re as _neg_re

_NEGATION_AFTER_RE = _neg_re.compile(
    r"^(?:は|も)?(?:まだ|特に|とくに)?"
    r"(?:ない|無い|なし|ありません|出ていない|出てない|でていない"
    r"|していない|してない|しません|見られない|みられない)"
)
# 語幹キー（太ってき・お腹が垂れ・毛が薄くな 等）の直後に続く活用否定
# （〜ていない・〜っていない・〜てきていない・〜ておらず）。語幹エイリアスは
# 連用形の陽性主訴を拾うためのものなので、否定活用が続く場合は否定とみなす。
_STEM_NEGATION_AFTER_RE = _neg_re.compile(
    r"^(?:(?:なっ|っ)?[てで])?(?:き[てで])?(?:は|も)?[いお]?(?:ない|なかった|ません|らず)"
    r"|^な?[らく](?:ない|なかった|ありません|ず)|^な?りません"
    r"|^く[はも](?:ない|なかった|ありません)"
    r"|^[ぁ-ゖ]{0,5}?わけ(?:では|じゃ)(?:ない|なかった|ありません)"
    r"|^[ぁ-ゖ]{0,5}?[のん](?:では|じゃ)(?:なく|ない|なかった|ありません)"
)


def is_negated_mention(text: str, end: int) -> bool:
    """Return True if the symptom mention ending at ``end`` is directly negated."""
    tail = text[end : end + 12]
    # 「〜くな」で終わる語幹キー（毛が薄くな 等 = 〜くなる の語幹）に「かった」が
    # 続く場合は形容詞の過去否定（毛が薄くなかった）。「食欲がなかった」のような
    # 陽性の欠如表現と区別するため「くな」終端に限定する。
    stem_past_neg = text[:end].endswith("くな") and tail.startswith("かった")
    if not (_NEGATION_AFTER_RE.match(tail) or _STEM_NEGATION_AFTER_RE.match(tail) or stem_past_neg):
        return False
    # 「しか〜ない」構文は限定の肯定表現（「ポタポタとしか出ない」= 滴下排尿
    # という陽性症状）であり否定ではない。しか は必ず否定述語を要求するため、
    # マッチ直前に しか がある場合は否定ガードを発火させない。
    if "しか" in text[max(0, end - 8) : end]:
        return False
    return True


# --- 丁寧語（ます体）→ 平叙形の入力正規化 -------------------------------------
# 飼い主の主訴は丁寧語で入力されることが非常に多いが、エイリアス辞書は平叙形
# （〜ている/〜ない/〜た）で整備されているため、「食べません」「吐いています」
# 「痩せてきました」のような最も自然な入力が抽出ゼロになっていた（2026-09監査で
# 丁寧語プローブ17件中12件が全滅）。ここでは**形態論的に常に正しい置換のみ**を
# テーブル化する: 〜ています→〜ている は全動詞で正しいが、〜ません→〜ない の
# 一括置換は五段動詞で誤活用（飲みません→飲みない）になるため、動詞ごとの
# 正しい活用のみを列挙する（誤生成は照合に一致しないだけで無害だが、正しい形の
# 生成のみに限定して保守する）。適用は3経路（汎用種・レガシー犬・馬）共通。
_POLITE_NORMALIZATIONS: list[tuple[str, str]] = [
    # 進行形・状態動詞（全動詞で常に正しい）
    ("ていませんでした", "ていない"),
    ("でいませんでした", "でいない"),
    ("ていました", "ている"),
    ("でいました", "でいる"),
    ("ていません", "ていない"),
    ("でいません", "でいない"),
    ("ています", "ている"),
    ("でいます", "でいる"),
    ("てきました", "てきた"),
    ("できません", "できない"),
    ("ありません", "ない"),
    ("ありました", "あった"),
    # ある（存在動詞・非活用ゆれなし: 熱があります→熱がある、しこりがあります→しこりがある）
    ("あります", "ある"),
    # い形容詞＋です（便がゆるいです→ゆるい、痛いです→痛い。「〜ないです」も「〜ない」で正しい）
    ("かったです", "かった"),
    ("いです", "い"),
    # 〜まる五段動詞（止まりません→止まらない 等、〜まる動詞で常に正しい）
    ("まりません", "まらない"),
    # 治る（五段）: かさぶたが治りません → 治らない（non_healing_wound キー群）
    ("治りません", "治らない"),
    ("治りませんでした", "治らない"),
    # する動詞（します は常に する の丁寧形）
    ("しました", "した"),
    ("しません", "しない"),
    ("します", "する"),
    # 高頻度の症状動詞（動詞ごとに正しい活用へ。ここに無い動詞は変換しない）
    ("食べません", "食べない"),
    ("食べました", "食べた"),
    ("食べます", "食べる"),
    ("飲みません", "飲まない"),
    ("飲みました", "飲んだ"),
    ("飲みます", "飲む"),
    ("吐きました", "吐いた"),
    ("吐きます", "吐く"),
    ("出ません", "出ない"),
    ("出ました", "出た"),
    ("出ます", "出る"),
    ("歩きません", "歩かない"),
    ("歩けません", "歩けない"),
    ("立ちません", "立たない"),
    ("立てません", "立てない"),
    ("動きません", "動かない"),
    ("動けません", "動けない"),
    ("飛べません", "飛べない"),
    ("見えません", "見えない"),
    ("聞こえません", "聞こえない"),
    ("なりました", "なった"),
    ("なります", "なる"),
    ("痩せました", "痩せた"),
    ("増えました", "増えた"),
    ("減りました", "減った"),
    ("腫れました", "腫れた"),
    ("倒れました", "倒れた"),
    ("抜けました", "抜けた"),
    ("落ちます", "落ちる"),
    ("落ちました", "落ちた"),
    ("鳴きます", "鳴く"),
    ("治りません", "治らない"),
    ("閉じません", "閉じない"),
    ("開きません", "開かない"),
    ("吐けません", "吐けない"),
    ("座れません", "座れない"),
    ("眠れません", "眠れない"),
    # 入る（五段: 力が入りません→入らない — はいる/いる どちらの読みでも同活用）
    ("入りません", "入らない"),
    ("入りました", "入った"),
    ("入ります", "入る"),
    # 可能形・受身形（ます語幹が「れ」で終わる全動詞で常に正しい:
    # 食べられません→食べられない、走れません→走れない、かもしれません→かもしれない）
    ("れません", "れない"),
    ("れました", "れた"),
    # ます語幹が「め」で終わる動詞は一段（または可能形）のみ — 五段〜むの
    # ます形は〜みます。沈めません→沈めない、止めません→止めない（2026-10 第43回）
    ("めません", "めない"),
    ("めました", "めた"),
    # 〜ておらず/〜でおらず（おらず＝おる の文語否定連用形。て形に続く場合は
    # 全動詞で〜ていない/〜でいない と同値: うんちが出ておらず→出ていない）
    ("ておらず", "ていない"),
    ("でおらず", "でいない"),
    # 〜がる五段動詞（痛がる・嫌がる・怖がる・欲しがる・転がる・上がる等 —
    # 「がります」で終わる動詞は全て五段〜がる活用なので常に正しい）
    ("がりません", "がらない"),
    ("がりました", "がった"),
    ("がります", "がる"),
    # 歩く（ペタペタ歩きます→歩く 等の歩様主訴）
    ("歩きました", "歩いた"),
    ("歩きます", "歩く"),
    # 行く（いく — 否定形は不規則でも いかない が正しい: 脱皮がうまくいきません）
    ("いきません", "いかない"),
    ("いきませんでした", "いかなかった"),
    # 振る（五段: 頭をよく振ります→振る — 2026-10 第73弾）
    ("振ります", "振る"),
    ("振りました", "振った"),
    # 抜ける（一段: 毛が抜けます→抜ける — 2026-10 第76弾。毛が抜けるキー群が丁寧形で不発だった）
    ("抜けます", "抜ける"),
    ("抜けました", "抜けた"),
    ("抜けません", "抜けない"),
]
# 長い置換を先に適用（「ていませんでした」が「ていません」より先）
_POLITE_NORMALIZATIONS.sort(key=lambda p: len(p[0]), reverse=True)

# 助詞直後の純粋な強調・時間副詞の除去（2026-09 第35回監査）。
# 「後ろ足を急に痛がって」「お腹が突然パンパンに膨れて」のような副詞挿入形が
# キュレート済みキー（後ろ足を痛が / お腹が膨れて）に不一致で抽出ゼロになる
# 系統的故障クラスへの根本対応。日本語で助詞（が/を/も/は）直後の
# 「急に」「突然」「パンパンに」は常に述語修飾の副詞であり、除去しても
# 症状の意味は変わらない（パンパンに は直後の 腫れ/膨れ が症状本体）。
# 副詞を含む既存キュレートキー（目が急に赤 等）は全てベース形キーが併存する
# ことを検証済み（回帰テストで固定）。
# 2026-09 第36回監査で程度・時間副詞（すごく/とても/かなり/いつも/ずっと）を追加。
# キュレート済みキー自体が副詞を含む3系統は lookaround で温存する:
#   食欲がすごく/食欲はすごくある → increased_appetite（(?<!食欲) で保護）
#   いつもと違う → lethargy（(?!と違) で保護）
#   口をずっと開け → open_mouth_breathing（(?<!口) で保護）
_ADVERB_STRIP = _neg_re.compile(
    r"(が|を|も|は)"
    r"(?:急に|突然|パンパンに|ぱんぱんに|うっすら|自分で|とても|かなり|頻繁に|たびたび|しょっちゅう|何日も|何日間も|数日間?|だんだん|徐々に|少しずつ"
    # 2026-10 第50回: 全否定の強調（全然/まったく）と反復（しきりに）。
    # 「陰部をしきりに舐め」はキュレートキーのため温存。
    r"|全然|まったく|全く|(?<!陰部を)しきりに"
    r"|(?<!食欲が)(?<!食欲を)(?<!食欲も)(?<!食欲は)すごく"
    r"|いつも(?!と違)"
    r"|(?<!口が)(?<!口を)(?<!口も)(?<!口は)ずっと)"
)


def normalize_chat_text(text: str) -> str:
    """丁寧語（ます体）の主訴を平叙形に正規化する。

    エイリアス照合の前段として全チャット経路（汎用種・レガシー犬・馬）で
    使用する。置換テーブルは形態論的に常に正しいペアのみで構成され、
    否定ガード（is_negated_mention）が参照する否定形（〜ていない等）は
    正規化後も保存される。助詞直後の強調・時間副詞（急に/突然/パンパンに）も
    除去し、副詞挿入によるエイリアス不一致を防ぐ。
    """
    for polite, plain in _POLITE_NORMALIZATIONS:
        if polite in text:
            text = text.replace(polite, plain)
    text = _ADVERB_STRIP.sub(r"\1", text)
    # 部位を明示しない「血が混じ」は尿語が無ければ文脈の部位に読み替える
    # （「下痢が続いて血が混じっています」「鼻水に血が混じります」が血尿→
    # 膀胱炎に誤誘導されていた — 2026-10 第42回監査）。尿語が1つでもあれば
    # 従来どおり血尿側に残す。
    # 排尿文脈での「足をあげる」は雄犬の排尿姿勢（頻回の排尿姿勢=頻尿）で跛行ではない
    # （「おしっこが出にくそうで何度も足をあげています」が跛行に化けていた — 第69弾）
    if _BLOOD_URINE_CTX.search(text):
        for _leg in ("何度も足をあげ", "何度も足を上げ", "何度も足を挙げ"):
            text = text.replace(_leg, "何度もおしっこ・姿勢")
    if "血が混じ" in text and not _BLOOD_URINE_CTX.search(text) and "毛玉に血" not in text:
        if "鼻" in text:
            text = text.replace("血が混じ", "鼻血・混じ")
        elif "吐" in text:
            text = text.replace("血が混じ", "吐血・混じ")
        elif _BLOOD_STOOL_CTX.search(text) and "便に血が混じ" not in text:
            text = text.replace("血が混じ", "血便・混じ")
    return text


_BLOOD_STOOL_CTX = _neg_re.compile(r"下痢|便|うんち|ウンチ|軟便")
_BLOOD_URINE_CTX = _neg_re.compile(r"尿|おしっこ|オシッコ|排尿|トイレ")


def resolve_symptom_id(sid: str, symptom_names: dict) -> str | None:
    """Return the canonical symptom ID for a species, following synonyms.

    If ``sid`` is directly present in ``symptom_names``, returns it. Otherwise
    walks ``ID_SYNONYMS`` and returns the first alternate that exists.
    """
    if sid in symptom_names:
        return sid
    for alt in ID_SYNONYMS.get(sid, []):
        if alt in symptom_names:
            return alt
    return None


# 種ごとの補い。共通の別名（SYMPTOM_ALIASES）が指す ID を、その種の ID につなぐ。
# 共通の ID_SYNONYMS に足すと他の種の照合も変わるため、種を限って持つ。
_SPECIES_ID_SYNONYMS: dict[str, dict[str, str]] = {
    "cattle": {
        "seizures": "seizure",
        "tremors": "tremor",
        "pale_gums": "pallor",
        "pale_mucous_membranes": "pallor",
        "excessive_drooling": "salivation",
        "difficulty_breathing": "dyspnea",
        "open_mouth_breathing": "dyspnea",
        "rapid_heart_rate": "tachycardia",
        "difficulty_standing": "recumbency",
        "hind_limb_paralysis": "recumbency",
        "hind_limb_weakness": "weakness",
        "exercise_intolerance": "weakness",
        "loss_of_balance": "ataxia",
        "mammary_swelling": "udder_swelling",
        "eye_discharge": "tearing",
        "squinting": "tearing",
        "cloudy_eye": "corneal_opacity",
        "blood_in_urine": "red_urine",
        "decreased_urination": "stranguria",
        "blood_in_stool": "bloody_diarrhea",
        "constipation": "scant_feces",
        "reduced_fecal_output": "scant_feces",
        "crusting": "crusts",
        "lumps_and_bumps": "skin_nodules",
        "hunched_posture": "arched_back",
        "abdominal_pain": "colic",
        "mouth_lesions": "oral_ulcers",
        "stunted_growth": "poor_growth",
        "low_body_temperature": "hypothermia",
        "aggression": "behavior_change",
        "excessive_vocalization": "behavior_change",
        "anxiety": "excitement",
        "pruritus": "itching",
        "excessive_scratching": "itching",
        "scratching": "itching",
        "facial_swelling": "face_swelling",
        "hemorrhage": "bleeding",
    },
    "sheep": {
        "seizures": "seizure",
        "tremors": "tremor",
        "pale_gums": "pallor",
        "pale_mucous_membranes": "pallor",
        "excessive_drooling": "salivation",
        "difficulty_breathing": "dyspnea",
        "open_mouth_breathing": "dyspnea",
        "difficulty_standing": "recumbency",
        "hind_limb_paralysis": "recumbency",
        "hind_limb_weakness": "weakness",
        "exercise_intolerance": "weakness",
        "loss_of_balance": "ataxia",
        "mammary_swelling": "udder_swelling",
        "eye_discharge": "tearing",
        "squinting": "tearing",
        "cloudy_eye": "corneal_opacity",
        "blood_in_urine": "red_urine",
        "decreased_urination": "stranguria",
        "blood_in_stool": "bloody_diarrhea",
        "constipation": "scant_feces",
        "reduced_fecal_output": "scant_feces",
        "crusting": "crusts",
        "lumps_and_bumps": "skin_nodules",
        "hunched_posture": "arched_back",
        "abdominal_pain": "colic",
        "mouth_lesions": "oral_ulcers",
        "stunted_growth": "poor_growth",
        "low_body_temperature": "hypothermia",
        "aggression": "behavior_change",
        "excessive_vocalization": "behavior_change",
        "pruritus": "itching",
        "excessive_scratching": "itching",
        "scratching": "itching",
        "facial_swelling": "face_swelling",
        "alopecia": "hair_loss",
        "anxiety": "behavior_change",
        "swollen_lymph_nodes": "lymph_node_enlargement",
        "enlarged_lymph_nodes": "lymph_node_enlargement",
    },
}

# 種ごとの言い方。共通の別名より先に、長い語から当てる。
_SPECIES_SYMPTOM_ALIASES: dict[str, dict[str, str]] = {
    "cattle": {
        "起立不能": "recumbency",
        "立てない": "recumbency",
        "立てません": "recumbency",
        "起立できない": "recumbency",
        "is down": "recumbency",
        "downer": "recumbency",
        "cannot stand": "recumbency",
        "can't stand": "recumbency",
        "unable to rise": "recumbency",
        "乳量が減": "milk_drop",
        "乳量低下": "milk_drop",
        "乳量が落": "milk_drop",
        "乳が出ない": "milk_drop",
        "milk yield": "milk_drop",
        "milk production": "milk_drop",
        "乳房が腫": "udder_swelling",
        "乳房の腫": "udder_swelling",
        "乳房が硬": "udder_swelling",
        "swollen udder": "udder_swelling",
        "乳にブツ": "abnormal_milk",
        "水っぽい乳": "abnormal_milk",
        "clots in milk": "abnormal_milk",
        "体細胞": "high_scc",
        "somatic cell": "high_scc",
        "反芻しない": "rumen_stasis",
        "反芻が止ま": "rumen_stasis",
        "ルーメンが動かない": "rumen_stasis",
        "not ruminating": "rumen_stasis",
        "腹が張": "abdominal_distension",
        "お腹が張": "abdominal_distension",
        "鼓脹": "abdominal_distension",
        "bloated": "abdominal_distension",
        "流産": "abortion",
        "aborted": "abortion",
        "死産": "stillbirth",
        "stillborn": "stillbirth",
        "後産が出ない": "retained_placenta",
        "後産停滞": "retained_placenta",
        "胎盤停滞": "retained_placenta",
        "種が止まらない": "infertility",
        "受胎しない": "infertility",
        "不受胎": "infertility",
        "発情が来ない": "irregular_estrus",
        "発情が不規則": "irregular_estrus",
        "奇形": "congenital_deformity",
        "脱水": "dehydration",
        "発育不良": "poor_growth",
        "発育が悪い": "poor_growth",
        "血便": "bloody_diarrhea",
        "血液の混じった下痢": "bloody_diarrhea",
        "bloody diarrhea": "bloody_diarrhea",
        "痙攣": "seizure",
        "けいれん": "seizure",
        "seizure": "seizure",
        "convuls": "seizure",
        "震え": "tremor",
        "ふるえ": "tremor",
        "結膜が白": "pallor",
        "粘膜が白": "pallor",
        "貧血": "pallor",
        "低体温": "hypothermia",
        "体が冷たい": "hypothermia",
        "胸垂": "brisket_edema",
        "顎の下がむく": "submandibular_edema",
        "bottle jaw": "submandibular_edema",
        "背中を丸め": "arched_back",
        "背を丸め": "arched_back",
        "陰嚢が腫": "testicular_swelling",
        "精巣が腫": "testicular_swelling",
        "喀血": "hemoptysis",
        "coughing blood": "hemoptysis",
        "疝痛": "colic",
        "腹を蹴": "colic",
        "ケトン臭": "ketone_breath",
        "かさぶた": "crusts",
        "涙が": "tearing",
        "流涙": "tearing",
        "かゆが": "itching",
        "痒が": "itching",
        "体をこす": "itching",
        "体を擦": "itching",
        "rubbing": "itching",
        "趾間が腫": "foot_lesions",
        "趾間がただれ": "foot_lesions",
        "趾間に": "foot_lesions",
        "趾間腐": "foot_lesions",
        "蹄が腐": "foot_lesions",
        "蹄が臭": "foot_lesions",
        "蹄が割": "foot_lesions",
        "蹄底に": "foot_lesions",
        "蹄底潰瘍": "foot_lesions",
        "蹄底が": "foot_lesions",
        "hoof lesion": "foot_lesions",
        "hoof ulcer": "foot_lesions",
        "hoof crack": "foot_lesions",
        "cracked hoof": "foot_lesions",
        "hoof abscess": "foot_lesions",
        "hoof rot": "foot_lesions",
        "foot rot": "foot_lesions",
        "swollen hoof": "foot_lesions",
        "infected hoof": "foot_lesions",
        "乳頭に水": "teat_lesions",
        "乳頭に傷": "teat_lesions",
        "乳頭に潰瘍": "teat_lesions",
        "乳頭にかさぶた": "teat_lesions",
        "乳頭にいぼ": "teat_lesions",
        "乳頭にイボ": "teat_lesions",
        "乳頭にただれ": "teat_lesions",
        "乳頭が腫": "teat_lesions",
        "乳頭がただれ": "teat_lesions",
        "乳頭が切": "teat_lesions",
        "乳頭が裂": "teat_lesions",
        "乳頭の傷": "teat_lesions",
        "乳頭の病変": "teat_lesions",
        "teat lesion": "teat_lesions",
        "teat sore": "teat_lesions",
        "sores on the teat": "teat_lesions",
        "blisters on the teat": "teat_lesions",
        "teat injur": "teat_lesions",
        "teat lacerat": "teat_lesions",
        "cracked teat": "teat_lesions",
        "swollen teat": "teat_lesions",
        "teat wart": "teat_lesions",
        "warts on the teat": "teat_lesions",
        "顔が腫": "face_swelling",
        "顔がむく": "face_swelling",
        "swollen face": "face_swelling",
        "くしゃみ": "sneezing",
        "sneez": "sneezing",
        "子宮が出": "prolapse",
        "子宮脱": "prolapse",
        "腟脱": "prolapse",
        "膣脱": "prolapse",
        "prolaps": "prolapse",
        "日光で皮膚": "photosensitivity",
        "日焼け": "photosensitivity",
        "sunburn": "photosensitivity",
        "出血": "bleeding",
        "血が止まら": "bleeding",
        "bleeding": "bleeding",
    },
    "sheep": {
        "起立不能": "recumbency",
        "立てない": "recumbency",
        "立てません": "recumbency",
        "起立できない": "recumbency",
        "is down": "recumbency",
        "downer": "recumbency",
        "cannot stand": "recumbency",
        "can't stand": "recumbency",
        "unable to rise": "recumbency",
        "乳量が減": "milk_drop",
        "乳量低下": "milk_drop",
        "乳量が落": "milk_drop",
        "乳が出ない": "milk_drop",
        "milk yield": "milk_drop",
        "milk production": "milk_drop",
        "乳房が腫": "udder_swelling",
        "乳房の腫": "udder_swelling",
        "乳房が硬": "udder_swelling",
        "swollen udder": "udder_swelling",
        "乳にブツ": "abnormal_milk",
        "水っぽい乳": "abnormal_milk",
        "clots in milk": "abnormal_milk",
        "反芻しない": "rumen_stasis",
        "反芻が止ま": "rumen_stasis",
        "ルーメンが動かない": "rumen_stasis",
        "not ruminating": "rumen_stasis",
        "腹が張": "abdominal_distension",
        "お腹が張": "abdominal_distension",
        "鼓脹": "abdominal_distension",
        "bloated": "abdominal_distension",
        "流産": "abortion",
        "aborted": "abortion",
        "死産": "stillbirth",
        "stillborn": "stillbirth",
        "後産が出ない": "retained_placenta",
        "後産停滞": "retained_placenta",
        "胎盤停滞": "retained_placenta",
        "種が止まらない": "infertility",
        "受胎しない": "infertility",
        "不受胎": "infertility",
        "奇形": "congenital_deformity",
        "脱水": "dehydration",
        "発育不良": "poor_growth",
        "発育が悪い": "poor_growth",
        "血便": "bloody_diarrhea",
        "血液の混じった下痢": "bloody_diarrhea",
        "bloody diarrhea": "bloody_diarrhea",
        "痙攣": "seizure",
        "けいれん": "seizure",
        "seizure": "seizure",
        "convuls": "seizure",
        "震え": "tremor",
        "ふるえ": "tremor",
        "結膜が白": "pallor",
        "粘膜が白": "pallor",
        "貧血": "pallor",
        "低体温": "hypothermia",
        "体が冷たい": "hypothermia",
        "顎の下がむく": "submandibular_edema",
        "bottle jaw": "submandibular_edema",
        "背中を丸め": "arched_back",
        "背を丸め": "arched_back",
        "陰嚢が腫": "testicular_swelling",
        "精巣が腫": "testicular_swelling",
        "疝痛": "colic",
        "腹を蹴": "colic",
        "ケトン臭": "ketone_breath",
        "かさぶた": "crusts",
        "涙が": "tearing",
        "流涙": "tearing",
        "かゆが": "itching",
        "痒が": "itching",
        "体をこす": "itching",
        "体を擦": "itching",
        "rubbing": "itching",
        "毛が抜け": "hair_loss",
        "羊毛が抜け": "hair_loss",
        "wool loss": "hair_loss",
        "losing wool": "hair_loss",
        "趾間が腫": "foot_lesions",
        "趾間がただれ": "foot_lesions",
        "趾間に": "foot_lesions",
        "趾間腐": "foot_lesions",
        "蹄が腐": "foot_lesions",
        "蹄が臭": "foot_lesions",
        "hoof lesion": "foot_lesions",
        "hoof ulcer": "foot_lesions",
        "hoof crack": "foot_lesions",
        "cracked hoof": "foot_lesions",
        "hoof abscess": "foot_lesions",
        "hoof rot": "foot_lesions",
        "foot rot": "foot_lesions",
        "swollen hoof": "foot_lesions",
        "infected hoof": "foot_lesions",
        "顔が腫": "face_swelling",
        "顔がむく": "face_swelling",
        "swollen face": "face_swelling",
        "くしゃみ": "sneezing",
        "sneez": "sneezing",
        "突然死": "sudden_death",
        "が死した": "sudden_death",
        "が死んだ": "sudden_death",
        "死んでいた": "sudden_death",
        "急死": "sudden_death",
        "sudden death": "sudden_death",
        "found dead": "sudden_death",
        "見えていない": "blindness",
        "失明": "blindness",
        "blind": "blindness",
        "ふらつ": "ataxia",
        "膝をつ": "lameness",
        "kneeling": "lameness",
    },
}


def _extract_species_symptoms(text: str, species: str) -> list[str]:
    """Extract symptom IDs from text using species-specific SYMPTOM_NAMES.

    Uses longest-match-first strategy and Japanese particle splitting
    for maximum extraction accuracy across all species.
    """
    sp_data = get_species_data(species)
    if not sp_data:
        return []

    text_lower = normalize_chat_text(text).lower()
    matched: set[str] = set()
    symptom_names = sp_data["symptom_names"]
    species_synonyms = _SPECIES_ID_SYNONYMS.get(species, {})
    aliases = {**SYMPTOM_ALIASES, **_SPECIES_SYMPTOM_ALIASES.get(species, {})}

    def _resolve_id(sid: str) -> str | None:
        return species_synonyms.get(sid) or resolve_symptom_id(sid, symptom_names)

    # Phase 1: Longest-match-first alias matching (aliases → species symptom IDs)
    # Track consumed character positions to avoid substring double-matching
    # (e.g. "外陰部が腫れてる" should not also match "腫れてる")
    _sorted_aliases = sorted(aliases.keys(), key=len, reverse=True)
    _consumed: set[int] = set()
    for alias in _sorted_aliases:
        pos = text_lower.find(alias)
        if pos >= 0:
            alias_range = set(range(pos, pos + len(alias)))
            if alias_range & _consumed:
                continue
            # 「乳首/足首/手首が腫れて」は頸部（リンパ節）の所見ではない（2026-10 第78弾）
            if alias.startswith("首") and pos > 0 and text_lower[pos - 1] in "乳足手":
                continue
            if is_negated_mention(text_lower, pos + len(alias)):
                # 「嘔吐はしていない」等 — 否定された言及は抽出せず、範囲だけ消費して
                # 短いサブストリングの再マッチも防ぐ
                _consumed |= alias_range
                continue
            symptom_id = aliases[alias]
            resolved = _resolve_id(symptom_id)
            if resolved:
                matched.add(resolved)
                _consumed |= alias_range

    # Phase 2: Direct symptom name matches (ja/en)
    for sym_id, names in symptom_names.items():
        ja = names.get("ja", "").lower()
        en = names.get("en", "").lower()
        ja_pos = text_lower.find(ja) if ja else -1
        en_pos = text_lower.find(en) if en else -1
        if (ja_pos >= 0 and not is_negated_mention(text_lower, ja_pos + len(ja))) or (
            en_pos >= 0 and not is_negated_mention(text_lower, en_pos + len(en))
        ):
            matched.add(sym_id)

    # Phase 3: Fragment splitting for compound Japanese phrases
    if not matched:
        import re as _re

        fragments = _re.split(r"[、。,.と！!？?\s]+", text_lower)
        fragments = [f.strip() for f in fragments if len(f.strip()) >= 1]
        for frag in fragments:
            for alias in _sorted_aliases:
                pos = frag.find(alias)
                if pos >= 0:
                    # Phase 1/2 と同じ否定ガード: 「嘔吐はしていない」等の除外情報が
                    # フラグメント経由で症状として再抽出されるのを防ぐ
                    if is_negated_mention(frag, pos + len(alias)):
                        break
                    sid = SYMPTOM_ALIASES[alias]
                    if sid in symptom_names:
                        matched.add(sid)
                        break
            for sym_id, names in symptom_names.items():
                ja = names.get("ja", "").lower()
                en = names.get("en", "").lower()
                ja_pos = frag.find(ja) if ja else -1
                en_pos = frag.find(en) if en else -1
                if (ja_pos >= 0 and not is_negated_mention(frag, ja_pos + len(ja))) or (
                    en_pos >= 0 and not is_negated_mention(frag, en_pos + len(en))
                ):
                    matched.add(sym_id)

    # 部位特異的な所見は同じ部位を指す汎用IDを包含する（「喉の下にしこり」→
    # 甲状腺結節が、症状名の直接一致で拾われる汎用「しこり」に希釈されない —
    # 2026-10 第73弾）
    for _specific, _generic in _SUBSUMES.items():
        if _specific in matched:
            matched -= _generic
    if (
        "pain" in matched
        and "eye_pain" in symptom_names
        and any(t in m for m in matched if m != "pain" for t in _EYE_ID_TOKENS)
    ):
        matched.discard("pain")
        matched.add("eye_pain")
    return list(matched)
