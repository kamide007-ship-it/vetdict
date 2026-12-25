"""Symptom alias dictionary for natural language matching.

Maps JP/EN colloquial expressions to canonical symptom IDs.
530+ aliases covering veterinary clinical terminology.
"""

import re

SYMPTOM_ALIASES = {
    # English variants
    "cough": "coughing",
    "coughs": "coughing",
    "coughing": "coughing",
    "sneeze": "sneezing",
    "sneezes": "sneezing",
    "sneezing": "sneezing",
    "runny nose": "nasal_discharge",
    "nasal discharge": "nasal_discharge",
    "discharge": "nasal_discharge",
    "breathing difficulty": "labored_breathing",
    "breathing problems": "labored_breathing",
    "labored breathing": "labored_breathing",
    "gasping": "labored_breathing",
    "not breathing": "labored_breathing",
    "cyanosis": "labored_breathing",
    "cyanotic": "labored_breathing",
    "reverse sneeze": "reverse_sneezing",
    "reverse sneezing": "reverse_sneezing",
    "wheeze": "wheezing",
    "wheezing": "wheezing",
    "vomit": "vomiting",
    "vomiting": "vomiting",
    "throw up": "vomiting",
    "throws up": "vomiting",
    "diarrhea": "diarrhea",
    "diarrhoea": "diarrhea",
    "loose stool": "diarrhea",
    "loose stools": "diarrhea",
    "no appetite": "loss_of_appetite",
    "loss of appetite": "loss_of_appetite",
    "not eating": "loss_of_appetite",
    "anorexia": "loss_of_appetite",
    "drool": "excessive_drooling",
    "drooling": "excessive_drooling",
    "excessive drool": "excessive_drooling",
    "bloat": "bloating",
    "bloating": "bloating",
    "abdominal distension": "bloating",
    "constipation": "constipation",
    "not pooping": "constipation",
    "blood in stool": "blood_in_stool",
    "bloody stool": "blood_in_stool",
    "bloody diarrhea": "blood_in_stool",
    "seizure": "seizures",
    "seizures": "seizures",
    "fits": "seizures",
    "convulsion": "seizures",
    "limping": "lameness_or_limping",
    "lameness": "lameness_or_limping",
    "lame": "lameness_or_limping",
    "leg pain": "lameness_or_limping",
    "swelling": "lameness_or_limping",
    "joint pain": "joint_pain_or_stiffness",
    "joint stiffness": "joint_pain_or_stiffness",
    "stiff": "joint_pain_or_stiffness",
    "arthritis": "joint_pain_or_stiffness",
    "tremor": "tremors",
    "tremors": "tremors",
    "shaking": "tremors",
    "shakes": "tremors",
    "paralysis": "paralysis_or_paresis",
    "paresis": "paralysis_or_paresis",
    "paralyzed": "paralysis_or_paresis",
    "can't move": "paralysis_or_paresis",
    "lump": "lumps_and_bumps",
    "lumps": "lumps_and_bumps",
    "bump": "lumps_and_bumps",
    "lumpy": "lumps_and_bumps",
    "pee frequently": "frequent_urination",
    "frequent urination": "frequent_urination",
    "peeing a lot": "frequent_urination",
    "polyuria": "frequent_urination",
    "pollakiuria": "frequent_urination",
    "urinating often": "frequent_urination",
    "small frequent urination": "frequent_urination",
    "blood in urine": "blood_in_urine",
    "bloody urine": "blood_in_urine",
    "red urine": "blood_in_urine",
    "pink urine": "blood_in_urine",
    "hematuria": "blood_in_urine",
    "straining to pee": "straining_to_urinate",
    "straining to urinate": "straining_to_urinate",
    "difficult urination": "straining_to_urinate",
    "dysuria": "straining_to_urinate",
    "stranguria": "straining_to_urinate",
    "painful urination": "straining_to_urinate",
    "crying when urinating": "straining_to_urinate",
    "vocalizing in litter box": "straining_to_urinate",
    "posturing to urinate": "straining_to_urinate",
    "unable to urinate": "straining_to_urinate",
    "can't urinate": "straining_to_urinate",
    "cant urinate": "straining_to_urinate",
    "only drops of urine": "straining_to_urinate",
    "cloudy urine": "cloudy_urine",
    "turbid urine": "cloudy_urine",
    "smelly urine": "foul_smelling_urine",
    "strong urine odor": "foul_smelling_urine",
    "foul-smelling urine": "foul_smelling_urine",
    "incontinence": "incontinence",
    "incontinent": "incontinence",
    "peeing in house": "incontinence",
    "leaking urine": "incontinence",
    "drinking a lot": "excessive_thirst",
    "excessive thirst": "excessive_thirst",
    "polydipsia": "excessive_thirst",
    "eye discharge": "eye_discharge",
    "eye gunk": "eye_discharge",
    "discharge from eyes": "eye_discharge",
    "red eyes": "redness_in_eyes",
    "eye redness": "redness_in_eyes",
    "redness in eyes": "redness_in_eyes",
    "conjunctivitis": "redness_in_eyes",
    "cloudy eyes": "cloudiness_in_eyes",
    "cloudiness in eyes": "cloudiness_in_eyes",
    "eye cloudiness": "cloudiness_in_eyes",
    "cataracts": "cloudiness_in_eyes",
    "squinting": "squinting",
    "squint": "squinting",
    "eye swelling": "eye_swelling",
    "swollen eyes": "eye_swelling",
    "eyes puffed up": "eye_swelling",
    "exercise intolerance": "exercise_intolerance",
    "can't exercise": "exercise_intolerance",
    "tires easily": "exercise_intolerance",
    "tired": "exercise_intolerance",
    "fainting": "fainting",
    "faints": "fainting",
    "syncope": "fainting",
    "collapses": "fainting",
    "fast breathing": "rapid_breathing",
    "rapid breathing": "rapid_breathing",
    "tachypnea": "rapid_breathing",
    "panting": "rapid_breathing",
    "lethargy": "lethargy",
    "lethargic": "lethargy",
    "depression": "lethargy",
    "sluggish": "lethargy",
    "no energy": "lethargy",
    "aggression": "aggression",
    "aggressive": "aggression",
    "irritability": "aggression",
    "irritable": "aggression",
    "anxiety": "anxiety",
    "anxious": "anxiety",
    "restlessness": "anxiety",
    "restless": "anxiety",
    "nervous": "anxiety",
    "excessive licking": "excessive_licking",
    "licking": "excessive_licking",
    "licks": "excessive_licking",
    "lick dermatitis": "excessive_licking",
    "fever": "fever",
    "high temperature": "fever",
    "pyrexia": "fever",
    "hot": "fever",
    "weight loss": "weight_loss",
    "losing weight": "weight_loss",
    "thin": "weight_loss",
    "swollen lymph nodes": "swollen_lymph_nodes",
    "lymphadenopathy": "swollen_lymph_nodes",
    "lymph node swelling": "swollen_lymph_nodes",
    "bumps under skin": "swollen_lymph_nodes",
    "pale gums": "pale_gums",
    "gum color pale": "pale_gums",
    "pallor": "pale_gums",
    "pale": "pale_gums",
    "jaundice": "jaundice",
    "yellowing": "jaundice",
    "yellow gums": "jaundice",
    "yellow skin": "jaundice",
    "icterus": "jaundice",
    # Japanese entries - formal/medical
    "咳": "coughing",
    "くしゃみ": "sneezing",
    "鼻水": "nasal_discharge",
    "呼吸困難": "labored_breathing",
    "チアノーゼ": "labored_breathing",
    "息をしてない": "labored_breathing",
    "息をしていない": "labored_breathing",
    "逆くしゃみ": "reverse_sneezing",
    "喘鳴": "wheezing",
    "嘔吐": "vomiting",
    "下痢": "diarrhea",
    "食欲不振": "loss_of_appetite",
    "よだれ": "excessive_drooling",
    "腹部膨満": "bloating",
    "便秘": "constipation",
    "血便": "blood_in_stool",
    "けいれん": "seizures",
    "発作": "seizures",
    "跛行": "lameness_or_limping",
    "関節痛": "joint_pain_or_stiffness",
    "振戦": "tremors",
    "麻痺": "paralysis_or_paresis",
    "しこり": "lumps_and_bumps",
    "頻尿": "frequent_urination",
    "少量ずつ頻回排尿": "frequent_urination",
    "ポラキウリア": "frequent_urination",
    "血尿": "blood_in_urine",
    "尿が赤い": "blood_in_urine",
    "尿がピンク": "blood_in_urine",
    "排尿困難": "straining_to_urinate",
    "排尿時痛": "straining_to_urinate",
    "有痛性排尿": "straining_to_urinate",
    "排尿時に鳴く": "straining_to_urinate",
    "トイレで力む": "straining_to_urinate",
    "尿が出ない": "decreased_urination",
    "尿が少ししか出ない": "straining_to_urinate",
    "ストランギュリア": "straining_to_urinate",
    "ディスユリア": "straining_to_urinate",
    "尿が濁る": "cloudy_urine",
    "混濁尿": "cloudy_urine",
    "尿臭が強い": "foul_smelling_urine",
    "尿のにおいが強い": "foul_smelling_urine",
    "悪臭尿": "foul_smelling_urine",
    "尿失禁": "incontinence",
    "多飲": "excessive_thirst",
    "目やに": "eye_discharge",
    "目の充血": "redness_in_eyes",
    "目の白濁": "cloudiness_in_eyes",
    "目を細める": "squinting",
    "目を細めて": "squinting",
    "まぶしそう": "squinting",
    "目の腫れ": "eye_swelling",
    "運動不耐性": "exercise_intolerance",
    "失神": "fainting",
    "頻呼吸": "rapid_breathing",
    "無気力": "lethargy",
    "攻撃性": "aggression",
    "不安行動": "anxiety",
    "舐め行動": "excessive_licking",
    "発熱": "fever",
    "発熱している": "fever",
    "発熱しています": "fever",
    "発熱中": "fever",
    "体重減少": "weight_loss",
    "リンパ節腫脹": "swollen_lymph_nodes",
    "歯茎の蒼白": "pale_gums",
    "黄疸": "jaundice",
    # ---------------------------------------------------------------
    # 曖昧・口語表現 (colloquial/ambiguous Japanese expressions)
    # ---------------------------------------------------------------
    # 全身状態
    "元気がない": "lethargy",
    "元気がなく": "lethargy",
    "元気ない": "lethargy",
    "元気なくなった": "lethargy",
    "元気なく": "lethargy",
    "ぐったり": "lethargy",
    "ぐったりしてる": "lethargy",
    "ぐたっとしてる": "lethargy",
    "だるそう": "lethargy",
    "しんどそう": "lethargy",
    "動かない": "lethargy",
    "動きたがらない": "lethargy",
    "寝てばかり": "lethargy",
    "寝てばっかり": "lethargy",
    "起きない": "lethargy",
    "起きてこない": "lethargy",
    "おとなしい": "lethargy",
    "なんか変": "lethargy",
    "具合悪そう": "lethargy",
    "具合が悪い": "lethargy",
    "調子悪い": "lethargy",
    "調子が悪い": "lethargy",
    "様子がおかしい": "lethargy",
    "おかしい": "lethargy",
    "いつもと違う": "lethargy",
    "活気がない": "lethargy",
    "沈鬱": "lethargy",
    "嗜眠": "lethargy",
    "傾眠": "lethargy",
    "obtunded": "lethargy",
    "obtundation": "lethargy",
    "depressed": "lethargy",
    # NOTE: "depression" / "立てない" defined earlier — kept here as commented context only
    "起立不能": "weakness",
    "起き上がれない": "weakness",
    "横臥": "weakness",
    "横臥位": "weakness",
    "recumbency": "weakness",
    "recumbent": "weakness",
    "lateral recumbency": "weakness",
    # 食欲
    "食べない": "loss_of_appetite",
    "食べなくなった": "loss_of_appetite",
    "ご飯食べない": "loss_of_appetite",
    "ごはん食べない": "loss_of_appetite",
    "ご飯を食べない": "loss_of_appetite",
    "エサ食べない": "loss_of_appetite",
    "えさ食べない": "loss_of_appetite",
    "食が細い": "loss_of_appetite",
    "食欲がない": "loss_of_appetite",
    "食欲もない": "loss_of_appetite",
    "食欲なく": "loss_of_appetite",
    "食欲ない": "loss_of_appetite",
    "食欲減退": "loss_of_appetite",
    "食欲なくなった": "loss_of_appetite",
    "食べる量が減った": "loss_of_appetite",
    "フードを残す": "loss_of_appetite",
    "おやつしか食べない": "loss_of_appetite",
    # 獣医臨床用語（追加: 食欲廃絶=absolute anorexia, 食欲低下=hyporexia, 拒食=food refusal）
    "食欲廃絶": "loss_of_appetite",
    "食欲低下": "loss_of_appetite",
    "拒食": "loss_of_appetite",
    "摂食障害": "loss_of_appetite",
    # NOTE: "anorexia" mapped at top of dict — kept commented for context
    "hyporexia": "loss_of_appetite",
    "inappetence": "loss_of_appetite",
    "decreased appetite": "loss_of_appetite",
    "anorexic": "loss_of_appetite",
    # 食欲増進（多食）— 甲状腺機能亢進症・糖尿病・クッシングの主徴
    "食欲増加": "increased_appetite",
    "食欲増進": "increased_appetite",
    "食欲亢進": "increased_appetite",
    "多食": "increased_appetite",
    "過食": "increased_appetite",
    "よく食べるのに痩せる": "increased_appetite",
    # 飼い主の口語表現（「水をよく飲む 痩せてきた 食欲はすごくある」で
    # 多食が抽出されず、猫の甲状腺機能亢進症/糖尿病の古典的三徴が欠けていた）
    "食欲はすごくある": "increased_appetite",
    "食欲がすごい": "increased_appetite",
    "食欲旺盛": "increased_appetite",
    "食欲が増えた": "increased_appetite",
    "食べる量が増えた": "increased_appetite",
    "たくさん食べる": "increased_appetite",
    "よく食べる": "increased_appetite",
    "polyphagia": "increased_appetite",
    "increased appetite": "increased_appetite",
    "polyphagic": "increased_appetite",
    # 嘔吐
    "吐いた": "vomiting",
    "吐く": "vomiting",
    "吐いてる": "vomiting",
    "吐き気": "vomiting",
    "戻した": "vomiting",
    "もどした": "vomiting",
    "ゲロ": "vomiting",
    "げろ": "vomiting",
    "吐き戻し": "regurgitation",
    "何回も吐く": "vomiting",
    "何度も吐く": "vomiting",
    "食べた後吐く": "vomiting",
    "草食べて吐く": "vomiting",
    "黄色い液を吐く": "vomiting",
    "白い泡を吐く": "vomiting",
    # 下痢
    "うんちがゆるい": "diarrhea",
    "軟便": "diarrhea",
    "水っぽいうんち": "diarrhea",
    "水様便": "diarrhea",
    "おなか壊した": "diarrhea",
    "お腹壊した": "diarrhea",
    "お腹こわした": "diarrhea",
    "お腹をこわした": "diarrhea",
    "ベタベタのうんち": "diarrhea",
    "ゆるいうんち": "diarrhea",
    "下痢してる": "diarrhea",
    "下痢気味": "diarrhea",
    "うんちの回数が多い": "diarrhea",
    # 便秘
    "うんちが出ない": "constipation",
    "うんちしない": "constipation",
    "排便しない": "constipation",
    "うんち出ない": "constipation",
    "いきんでる": "constipation",
    "いきんでいる": "constipation",
    "踏ん張ってる": "constipation",
    # 血便
    "うんちに血": "blood_in_stool",
    "血が混じったうんち": "blood_in_stool",
    "赤いうんち": "blood_in_stool",
    "黒いうんち": "black_tarry_stool",
    "タール便": "black_tarry_stool",
    # 咳
    "咳が出る": "coughing",
    "咳してる": "coughing",
    "咳する": "coughing",
    "せきする": "coughing",
    "せき": "coughing",
    "ケッケッ": "coughing",
    "ゲホゲホ": "coughing",
    "ガーガー": "coughing",
    "変な咳": "coughing",
    "乾いた咳": "coughing",
    "湿った咳": "coughing",
    # 呼吸
    "息が荒い": "rapid_breathing",
    "ハアハア": "rapid_breathing",
    "はあはあ": "rapid_breathing",
    "ゼーゼー": "wheezing",
    "ぜーぜー": "wheezing",
    "息苦しそう": "labored_breathing",
    "呼吸が辛そう": "labored_breathing",
    "呼吸がつらそう": "labored_breathing",
    "呼吸が早い": "rapid_breathing",
    "呼吸が荒い": "labored_breathing",
    "呼吸が苦しそう": "labored_breathing",
    "口で息してる": "labored_breathing",
    "口呼吸": "labored_breathing",
    "開口呼吸": "labored_breathing",
    # 鼻
    "鼻が出てる": "nasal_discharge",
    "鼻が詰まってる": "nasal_discharge",
    "鼻づまり": "nasal_discharge",
    "鼻汁": "nasal_discharge",
    "青っ鼻": "nasal_discharge",
    # くしゃみ
    "くしゃみする": "sneezing",
    "くしゃみが止まらない": "sneezing",
    "くしゃみが多い": "sneezing",
    # 水を飲む
    "水をたくさん飲む": "excessive_thirst",
    "水をたくさん飲んで": "excessive_thirst",
    "がぶがぶ飲": "excessive_thirst",
    "ガブガブ飲": "excessive_thirst",
    # 高齢猫の夜間活動亢進（甲状腺機能亢進症の古典的飼い主主訴 — Carney 2016 AAFP）
    "夜中に走り回": "hyperactivity",
    "夜に走り回": "hyperactivity",
    "水ばっかり飲む": "excessive_thirst",
    "水飲みすぎ": "excessive_thirst",
    "よく水を飲む": "excessive_thirst",
    "水をよく飲む": "excessive_thirst",
    "水がぶ飲み": "excessive_thirst",
    "多飲多尿": "excessive_thirst",
    "pu/pd": "excessive_thirst",
    "pu pd": "excessive_thirst",
    "pupd": "excessive_thirst",
    # 排尿
    "おしっこの回数が多い": "frequent_urination",
    "おしっこが多い": "frequent_urination",
    "おしっこも多い": "frequent_urination",
    "何度もトイレに行く": "frequent_urination",
    "トイレが近い": "frequent_urination",
    "おしっこが出にくい": "straining_to_urinate",
    "おしっこが出ない": "decreased_urination",
    "おしっこ出ない": "straining_to_urinate",
    "おしっこに血": "blood_in_urine",
    "ピンクのおしっこ": "blood_in_urine",
    "赤いおしっこ": "blood_in_urine",
    "おしっこ漏れ": "incontinence",
    "おもらし": "incontinence",
    # 体重
    "痩せた": "weight_loss",
    "痩せてきた": "weight_loss",
    "やせた": "weight_loss",
    "やせてきた": "weight_loss",
    "ガリガリ": "weight_loss",
    "肋骨が見える": "weight_loss",
    "あばらが見える": "weight_loss",
    "削痩": "weight_loss",
    "るいそう": "weight_loss",
    "cachexia": "weight_loss",
    "cachectic": "weight_loss",
    "emaciation": "weight_loss",
    "emaciated": "weight_loss",
    "muscle wasting": "weight_loss",
    "筋萎縮": "weight_loss",
    # 足・歩行
    "足を引きずる": "lameness_or_limping",
    "足をひきずる": "lameness_or_limping",
    "びっこ": "lameness_or_limping",
    "足をかばう": "lameness_or_limping",
    "足を上げてる": "lameness_or_limping",
    "歩き方がおかしい": "lameness_or_limping",
    "歩けない": "lameness_or_limping",
    "立てない": "lameness_or_limping",
    "足が痛そう": "lameness_or_limping",
    "ふらふら": "ataxia",
    "フラフラ": "tremors",
    "ふらつき": "tremors",
    "よろよろ": "ataxia",
    "ヨロヨロ": "tremors",
    "ふるえてる": "tremors",
    "震えてる": "tremors",
    "ブルブル": "tremors",
    "ぶるぶる": "tremors",
    "ガクガク": "tremors",
    # 発作・痙攣
    "ひきつけ": "seizures",
    "痙攣": "seizures",
    "ピクピク": "seizures",
    "バタバタ": "seizures",
    "白目向いてる": "seizures",
    "泡吹いてる": "seizures",
    "意識がない": "seizures",
    "意識ない": "seizures",
    "倒れた": "collapse",
    "倒れる": "collapse",
    "気絶": "collapse",
    "虚脱": "collapse",
    "コラプス": "collapse",
    "卒倒": "collapse",
    "ぐったりして倒れた": "collapse",
    "collapse": "collapse",
    "collapsed": "collapse",
    "collapsing": "collapse",
    # 皮膚 — 痒み表現は itching に直接解決（旧: excessive_licking 経由）。
    # itching↔excessive_licking は _ID_SYNONYMS で双方向ブリッジ済みなので、
    # どちらの語彙しか持たない種でも解決される。舐め行動そのものの表現のみ
    # excessive_licking を保持。
    "かゆい": "itching",
    "痒い": "itching",
    "かゆがる": "itching",
    "痒がる": "itching",
    "かゆがって": "itching",
    "痒がって": "itching",
    "掻いてる": "itching",
    "かいてる": "itching",
    "しきりに舐める": "excessive_licking",
    "体を掻く": "itching",
    "できもの": "lumps_and_bumps",
    "しこりがある": "lumps_and_bumps",
    "できものがある": "lumps_and_bumps",
    "腫瘍": "lumps_and_bumps",
    "ふくらみ": "lumps_and_bumps",
    "膨らんでる": "bloating",
    # 「腫れてる」は部位を特定しない腫脹 — 「腫れている」(swelling) と統一
    # （旧: bloating。「リンパ節が腫れてる」で腹部膨満を雑音抽出していた — 2026-10 第71弾）
    "腫れてる": "swelling",
    "お腹が張ってる": "bloating",
    "お腹が膨れて": "bloating",
    "お腹だけ膨れて": "bloating",
    "お腹だけが膨れて": "bloating",
    "お腹が張っている": "bloating",
    "腹が張っている": "bloating",
    "おなかが張っている": "bloating",
    "おなかが張ってる": "bloating",
    "おなかが膨れてる": "bloating",
    "お腹パンパン": "bloating",
    "腹部膨隆": "bloating",
    "distended abdomen": "bloating",
    "distended belly": "bloating",
    "distended stomach": "bloating",
    "abdominal distention": "bloating",
    "swollen abdomen": "bloating",
    "pot belly": "bloating",
    "pot-bellied": "bloating",
    "potbelly": "bloating",
    "pot-bellied appearance": "bloating",
    # 目
    "目が赤い": "redness_in_eyes",
    "目が白い": "cloudiness_in_eyes",
    "目が白くなった": "cloudiness_in_eyes",
    "目が曇ってる": "cloudiness_in_eyes",
    "目がしょぼしょぼ": "squinting",
    "涙が出る": "eye_discharge",
    "涙が多い": "eye_discharge",
    "涙目": "eye_discharge",
    "目が腫れてる": "eye_swelling",
    "まぶたが腫れてる": "eye_swelling",
    # よだれ
    "よだれが多い": "excessive_drooling",
    "よだれダラダラ": "excessive_drooling",
    "口からよだれ": "excessive_drooling",
    "涎": "excessive_drooling",
    # 発熱
    "熱がある": "fever",
    "熱っぽい": "fever",
    "体が熱い": "fever",
    "触ると熱い": "fever",
    # 「鼻が乾く＝発熱」は俗説（鼻の湿度は体温の指標にならない — 体温計測が必要）。
    # 鼻鏡の乾燥・ガサガサは鼻平面の角化/痂皮所見として扱う（2026-10 第40回監査で是正）
    "鼻が乾いてる": "crusting",
    "耳が熱い": "fever",
    # 行動
    "噛みつく": "aggression",
    "唸る": "aggression",
    "怒りっぽい": "aggression",
    "攻撃的": "aggression",
    "落ち着かない": "anxiety",
    "落ち着きがない": "anxiety",
    "ウロウロ": "anxiety",
    "うろうろ": "anxiety",
    "そわそわ": "anxiety",
    "ソワソワ": "anxiety",
    # 夜鳴き: nocturnal vocalization is the classic sign of feline
    # hyperthyroidism/hypertension and canine CDS — map to
    # vocalization_changes (the legacy dog path bridges it to anxiety, a CDS
    # DISHA sign, via _LEGACY_FALLBACK).
    "夜鳴き": "vocalization_changes",
    "夜泣き": "vocalization_changes",
    "怖がる": "anxiety",
    # おしりこすり（スクーティング）— 肛門嚢疾患のパトグノモニックな主訴
    "おしりを地面にこすりつける": "scooting",
    "お尻を地面にこすりつける": "scooting",
    "おしりをこすりつける": "scooting",
    "お尻をこすりつける": "scooting",
    "おしりを引きずって歩く": "scooting",
    "お尻を引きずって歩く": "scooting",
    "おしり歩き": "scooting",
    "お尻歩き": "scooting",
    # 2026-09 第25弾: 肛門部を舐め続ける主訴（肛門嚢疾患/条虫の代表的表現）
    "お尻を舐め": "scooting",
    "おしりを舐め": "scooting",
    "肛門を舐め": "scooting",
    "スクーティング": "scooting",
    # 起立困難 — 変形性関節症・神経疾患の古典的主訴
    "立ち上がりにくい": "difficulty_standing",
    "立ち上がれない": "difficulty_standing",
    "立ち上がりが遅い": "difficulty_standing",
    "立ち上がるのがつらそう": "difficulty_standing",
    "立ち上がるのが大変そう": "difficulty_standing",
    # そのう膨満（鳥）— そ嚢うっ滞・サワークロップの主訴
    "そのうが膨らんでる": "crop_distension",
    "そのうがふくらんでる": "crop_distension",
    "そ嚢が膨らんでる": "crop_distension",
    "そのうが大きい": "crop_distension",
    "そのうがパンパン": "crop_distension",
    # その他
    "脱水": "excessive_thirst",
    "肌が黄色い": "jaundice",
    "白目が黄色い": "jaundice",
    "歯茎が白い": "pale_gums",
    "歯茎が蒼白": "pale_gums",
    "リンパが腫れてる": "swollen_lymph_nodes",
    "しこりが首にある": "swollen_lymph_nodes",
    "首が腫れてる": "swollen_lymph_nodes",
    "すぐ疲れる": "exercise_intolerance",
    "散歩行きたがらない": "exercise_intolerance",
    "散歩嫌がる": "exercise_intolerance",
    "運動嫌がる": "exercise_intolerance",
    "すぐバテる": "exercise_intolerance",
    "息切れ": "labored_breathing",  # 労作時呼吸困難（第74弾: 運動不耐性は「行きたがらない」等が担う）
    # ---------------------------------------------------------------
    # 魚病用エイリアス (Fish disease aliases)
    # ---------------------------------------------------------------
    # 白点病
    "白い点": "white_spots",
    "白点": "white_spots",
    "白い斑点": "white_spots",
    "白い点々": "white_spots",
    "白いぶつぶつ": "white_spots",
    "ich": "white_spots",
    "white spot": "white_spots",
    "white dots": "white_spots",
    # 綿状付着物・水カビ
    "綿みたい": "cotton_like_growth",
    "綿状": "cotton_like_growth",
    "白いもやもや": "cotton_like_growth",
    "白いふわふわ": "cotton_like_growth",
    "カビ": "cotton_like_growth",
    "水カビ": "cotton_like_growth",
    "cotton": "cotton_like_growth",
    "fungus": "cotton_like_growth",
    # 鰭
    "ヒレがボロボロ": "fin_rot",
    "ひれがぼろぼろ": "fin_rot",
    "尾ぐされ": "fin_rot",
    "鰭が溶ける": "fin_rot",
    "ヒレが溶ける": "fin_rot",
    "fin rot": "fin_rot",
    "tail rot": "fin_rot",
    "ヒレをたたむ": "clamped_fins",
    "ひれをたたむ": "clamped_fins",
    "ヒレが閉じてる": "clamped_fins",
    "鰭をたたむ": "clamped_fins",
    "clamped fins": "clamped_fins",
    "ヒレが赤い": "fin_hemorrhage",
    "ヒレの充血": "fin_hemorrhage",
    # 体表
    "鱗が逆立つ": "raised_scales",
    "松かさ": "raised_scales",
    "鱗が逆立ってる": "raised_scales",
    "うろこが逆立ってる": "raised_scales",
    "お腹が膨れてきた": "bloating",
    "お腹膨れてる": "bloating",
    "目が飛び出してる": "pop_eye",
    "まつかさ": "raised_scales",
    "マツカサ": "raised_scales",
    "鱗が立ってる": "raised_scales",
    "うろこが逆立つ": "raised_scales",
    "pinecone": "raised_scales",
    "dropsy": "dropsy",
    "腹水": "dropsy",
    "ascites": "dropsy",
    "ascitic": "dropsy",
    "浮腫んでる": "dropsy",
    "むくんでる": "dropsy",
    "お腹が膨れてる": "bloating",
    "腹が膨れてる": "bloating",
    "体が膨らんでる": "bloating",
    "膨満": "bloating",
    "ただれ": "ulcers",
    "潰瘍": "ulcers",
    "穴が開いてる": "ulcers",
    "穴あき": "ulcers",
    "赤くなってる": "redness_skin",
    "充血": "redness_skin",
    "出血してる": "redness_skin",
    "赤い斑点": "redness_skin",
    "体表が赤い": "redness_skin",
    "粘液": "mucus_overproduction",
    "ぬめり": "mucus_overproduction",
    "ヌルヌル": "mucus_overproduction",
    "色が薄くなった": "discoloration",
    "退色": "discoloration",
    "色が変わった": "discoloration",
    "体が黒くなった": "dark_coloration",
    "黒ずんでる": "dark_coloration",
    "コショウ病": "gold_dust",
    "金粉": "gold_dust",
    "金色の粉": "gold_dust",
    "velvet": "gold_dust",
    # 眼（魚用 — dog用と重複しない表現のみ）
    "目が飛び出てる": "pop_eye",
    "目が出てる": "pop_eye",
    "ポップアイ": "pop_eye",
    "pop eye": "pop_eye",
    "目が白く濁ってる": "cloudy_eye",
    # 鰓
    "エラが赤い": "gill_redness",
    "鰓が赤い": "gill_redness",
    "エラが白い": "gill_paleness",
    "鰓が白い": "gill_paleness",
    "エラが腫れてる": "gill_swelling",
    "エラの動きが速い": "rapid_gill_movement",
    "鰓蓋パタパタ": "rapid_gill_movement",
    "エラをパタパタ": "rapid_gill_movement",
    # 行動（魚用 — dog用と重複しない表現のみ）
    "体を擦りつける": "flashing",
    "擦りつけ": "flashing",
    "底石にこすりつける": "flashing",
    "フラッシング": "flashing",
    "flashing": "flashing",
    "scratching": "flashing",
    "底にじっとしてる": "lethargy",
    "じっとしてる": "lethargy",
    "じっとしてて": "lethargy",
    "沈んでる": "lethargy",
    "パクパク": "gasping_surface",
    "鼻上げ": "gasping_surface",
    "水面でパクパク": "gasping_surface",
    "水面に上がってくる": "gasping_surface",
    "暴れる": "erratic_swimming",
    "急に暴れる": "erratic_swimming",
    "ビュンビュン泳ぐ": "erratic_swimming",
    "ひっくり返る": "swimming_upside_down",
    "転覆": "swimming_upside_down",
    "逆さま": "swimming_upside_down",
    "ひっくり返って泳ぐ": "swimming_upside_down",
    "upside down": "swimming_upside_down",
    "バランスが取れない": "loss_of_balance",
    "傾いてる": "loss_of_balance",
    "横になってる": "loss_of_balance",
    "listing": "loss_of_balance",
    "隠れてる": "hiding",
    "出てこない": "hiding",
    "群れから離れてる": "isolation",
    "旋回": "erratic_swimming",
    "くるくる回る": "erratic_swimming",
    # 排泄
    "白い糞": "white_stringy_feces",
    "白い糸みたいな糞": "white_stringy_feces",
    "透明な糞": "white_stringy_feces",
    "糞がぶら下がってる": "white_stringy_feces",
    # 寄生虫
    "イカリムシ": "anchor_worm",
    "糸みたいなのがついてる": "anchor_worm",
    "虫がついてる": "worm_like_parasites",
    "ウオジラミ": "worm_like_parasites",
    # 痩せ（魚用 — dog用 weight_loss と異なるID emaciation を使用）
    "魚が痩せた": "emaciation",
    "魚がやせた": "emaciation",
    "痩せ細った": "emaciation",
    # 背骨
    "背骨が曲がってる": "bent_spine",
    "体が曲がってる": "bent_spine",
    # 餌を食べない（魚用 — dog用と重複しない表現のみ）
    "餌を食べない": "loss_of_appetite",
    "エサを食べない": "loss_of_appetite",
    # 大量死
    "大量に死んでる": "mass_mortality",
    "何匹も死んだ": "mass_mortality",
    "次々死ぬ": "mass_mortality",
    "全滅": "mass_mortality",
    "突然死んだ": "sudden_death",
    # 過抱卵
    "卵が出ない": "egg_binding",
    "卵詰まり": "egg_binding",
    # ---------------------------------------------------------------
    # 全種共通の追加エイリアス（多種のSYMPTOM_NAMES IDにマッチ）
    # ---------------------------------------------------------------
    # 皮膚・被毛
    "毛が抜ける": "hair_loss",
    "毛が抜けてきた": "hair_loss",
    "脱毛": "hair_loss",
    "ハゲ": "hair_loss",
    "はげ": "hair_loss",
    "毛が薄い": "hair_loss",
    "毛並みが悪い": "hair_loss",
    "羽が抜ける": "hair_loss",
    "羽毛が抜ける": "hair_loss",
    "itching": "itching",
    "かゆそう": "itching",
    "掻く": "itching",
    "皮膚が赤い": "skin_lesions",
    "皮膚炎": "skin_lesions",
    "かさぶた": "skin_lesions",
    "フケ": "skin_lesions",
    "ふけ": "skin_lesions",
    "皮膚が荒れてる": "skin_lesions",
    # 頭部
    "首が傾いてる": "head_tilt",
    "首が曲がってる": "head_tilt",
    "首傾げてる": "head_tilt",
    "斜頸": "head_tilt",
    "head tilt": "head_tilt",
    # 眼
    "目が濁ってる": "cloudy_eyes",
    "目が白っぽい": "cloudy_eyes",
    # 呼吸
    "口を開けて呼吸": "open_mouth_breathing",
    "口で呼吸": "open_mouth_breathing",
    "口開けてる": "open_mouth_breathing",
    "開口呼吸してる": "open_mouth_breathing",
    # 鳥
    "羽を膨らませてる": "fluffed_feathers",
    "羽を膨らませている": "fluffed_feathers",
    "もこもこしてる": "fluffed_feathers",
    # 爬虫類
    "脱皮不全": "dysecdysis",
    "脱皮がうまくいかない": "dysecdysis",
    "脱皮できない": "dysecdysis",
    "皮が残ってる": "dysecdysis",
    # 2026-09 第21回精度スイープ: 「脱皮した皮が体に残ってしまっている」が
    # 抽出ゼロだった — 語幹キーで「残ってる/残ってしまって」の両形をカバー
    # （目に残る主訴はより長い retained_spectacle キーが最長一致で優先）
    "皮が残って": "dysecdysis",
    "脱皮した皮が体に残": "dysecdysis",
    "古い皮が残って": "dysecdysis",
    "retained shed": "dysecdysis",
    # 関節
    "足が腫れてる": "lameness_or_limping",
    # ---------------------------------------------------------------
    # 口腔・歯科
    # ---------------------------------------------------------------
    "口が臭い": "bad_breath",
    "口臭": "bad_breath",
    "息が臭い": "bad_breath",
    "よだれが出る": "excessive_drooling",
    "食べにくそう": "loss_of_appetite",
    "食べるのを嫌がる": "loss_of_appetite",
    # 口の痛みは疼痛IDに直接解決する（pain は ID_SYNONYMS で lethargy/vocalization に
    # フォールバックするため、pain を持たない種でも安全）。従来の excessive_drooling への
    # マッピングは「よだれ」と二重計上になるだけで、口内炎/FCGS の痛み情報が失われていた。
    "口を痛がる": "pain",
    "口を痛がって": "pain",
    "口が痛そう": "pain",
    "口を触ると嫌がる": "pain",
    # 「食べられない」= 摂食困難（口の問題で食べたいのに食べられない）
    "食べられない": "difficulty_eating",
    "食べたそうなのに食べない": "difficulty_eating",
    "歯が折れた": "excessive_drooling",
    "歯肉が赤い": "excessive_drooling",
    "口内炎": "oral_ulcers",
    "歯周病": "bad_breath",
    # ---------------------------------------------------------------
    # ウサギ追加
    # ---------------------------------------------------------------
    "うんちが小さい": "small_fecal_pellets",
    "糞が小さい": "small_fecal_pellets",
    # 2026-09 第21回精度スイープ: 連用形「糞が小さくなって」が終止形キーに不一致で
    # GIうっ滞の最古典的主訴が抽出ゼロだった — 語幹キーで両形をカバー
    "糞が小さく": "small_fecal_pellets",
    "うんちが小さく": "small_fecal_pellets",
    "フンが小さく": "small_fecal_pellets",
    "small feces": "small_fecal_pellets",
    "small droppings": "small_fecal_pellets",
    "small poops": "small_fecal_pellets",
    "うんちが少ない": "reduced_fecal_output",
    "糞が少ない": "reduced_fecal_output",
    "歯ぎしり": "teeth_grinding",
    "歯ぎしりしてる": "teeth_grinding",
    "お腹を痛がる": "abdominal_pain",
    "丸まってる": "abdominal_pain",
    "お腹を触ると嫌がる": "abdominal_pain",
    # ---------------------------------------------------------------
    # ハムスター追加
    # ---------------------------------------------------------------
    "お尻が濡れてる": "wet_tail",
    "おしりが汚れてる": "wet_tail",
    "ウェットテイル": "wet_tail",
    "wet tail": "wet_tail",
    "頬袋が腫れてる": "cheek_swelling",
    "頬が膨らんでる": "cheek_swelling",
    # ---------------------------------------------------------------
    # 爬虫類追加
    # ---------------------------------------------------------------
    "口を開けたまま": "open_mouth_breathing",
    "粘液が出る": "nasal_discharge",
    "口から粘液": "nasal_discharge",
    "骨が柔らかい": "soft_bones",
    "骨軟化": "soft_bones",
    "甲羅が柔らかい": "soft_bones",
    "甲羅がぶよぶよ": "soft_bones",
    "手足が変形してる": "bone_deformity",
    "顎が柔らかい": "jaw_softening",
    "代謝性骨疾患": "soft_bones",
    "mbd": "soft_bones",
    "後ろ足が弱い": "hind_limb_weakness",
    "後肢麻痺": "hind_limb_weakness",
    "後ろ足ふらふら": "hind_limb_weakness",
    "後ろ足に力が入らない": "hind_limb_weakness",
    "後肢が弱い": "hind_limb_weakness",
    "口の中に病変": "mouth_lesions",
    "口の中が腫れてる": "mouth_lesions",
    "口に粘液": "mucus_in_mouth",
    # ---------------------------------------------------------------
    # ハリネズミ追加
    # ---------------------------------------------------------------
    "針が抜ける": "quill_loss",
    "クイルロス": "quill_loss",
    "quilling": "hair_loss",
    "ふらふら歩く": "ataxia",
    "wobbly hedgehog": "ataxia",
    "後ろ足が動かなくなってきた": "paralysis_or_paresis",
    "ふらつく": "ataxia",
    "ふらついてる": "ataxia",
    "耳にかさぶた": "skin_lesions",
    # ---------------------------------------------------------------
    # 猫追加（臨床的に重要な症状）
    # ---------------------------------------------------------------
    "お腹が大きくなった": "bloating",
    "お腹が大きくなってきた": "bloating",
    "お腹が膨らんできた": "bloating",
    "急に後ろ足が動かなくなった": "paralysis_or_paresis",
    "後ろ足が冷たい": "cold_extremities",
    "痛がる": "pain",
    "鳴いて痛がる": "pain",
    "口の中が赤い": "stomatitis",
    "トイレで鳴く": "straining_to_urinate",
    "黄疸が出てる": "jaundice",
    # ---------------------------------------------------------------
    # ウサギ追加
    # ---------------------------------------------------------------
    "目が揺れてる": "nystagmus",
    "眼振": "nystagmus",
    "目がぐるぐる": "nystagmus",
    # ウサギ・チンチラの「お尻が汚れている」は未摂取盲腸便の付着が最多原因
    # （真の下痢より頻度が高い — Harcourt-Brown）。abnormal_cecotropes の
    # ID_SYNONYMS チェーン [cecotrope_impaction, soft_stool, diarrhea] で
    # 非保有種（犬猫等）は従来どおり下痢系へ安全にフォールバックする。
    "お尻が汚れてる": "abnormal_cecotropes",
    "ウジがわいてる": "maggots_visible",  # 2026-10 第81弾: 旧 diarrhea 誤マッピングを是正
    # 2026-10是正: 歯の過長・咬合異常の主訴が疼痛徴候（歯ぎしり=bruxism）に
    # 誤マッピングされ、歯科疾患本体に届いていなかった → 歯科IDへ是正。
    # overgrown_teeth/malocclusion は _ID_SYNONYMS で相互・近縁IDへ解決し、
    # 非保有種は difficulty_eating 系へ安全にフォールバックする。
    "歯が伸びすぎ": "overgrown_teeth",
    "歯が長い": "overgrown_teeth",
    "噛み合わせが悪い": "malocclusion",
    "噛み合わせがおかしい": "malocclusion",
    "噛み合わせがずれ": "malocclusion",
    "かみ合わせが悪い": "malocclusion",
    "かみ合わせがおかしい": "malocclusion",
    "受け口": "malocclusion",
    "うけ口": "malocclusion",
    "出っ歯": "malocclusion",
    "アンダーショット": "malocclusion",
    "オーバーショット": "malocclusion",
    "下の歯が前に出": "malocclusion",
    "上の歯が前に出": "malocclusion",
    "下顎が出て": "malocclusion",
    # 2026-10: 欠歯・未萌出の飼い主表現（犬は missing_teeth ネイティブ、
    # 他種は _ID_SYNONYMS で tooth_loss/difficulty_eating 系へフォールバック）。
    # 「歯が生えてこな」語幹は ない/なくて/ません(正規化後) を全てカバーし、
    # 否定ガードはマッチ範囲後の残り「い」等では発火しない（吐けな と同型）
    "歯が生えてこな": "missing_teeth",
    "歯が生えてきません": "missing_teeth",
    "歯が足りな": "missing_teeth",
    "歯が足りません": "missing_teeth",
    "歯の数が少な": "missing_teeth",
    # 「歯が1本無い/2本足りない」の本数介在形（本+無い/足りない は主訴文脈で
    # 歯以外にほぼ出現しない）
    "本無い": "missing_teeth",
    "本ない": "missing_teeth",
    "本足りな": "missing_teeth",
    "歯が無い": "missing_teeth",
    "歯がない": "missing_teeth",
    "欠歯": "missing_teeth",
    # ---------------------------------------------------------------
    # 鳥追加
    # ---------------------------------------------------------------
    "吐き戻してる": "regurgitation",
    "首を振る": "head_shaking",
    "尾を振る": "labored_breathing",
    "呼吸のたびに尾を振る": "labored_breathing",
    # 足底病変（ソアホック/バンブルフット/足底皮膚炎）は足特異的IDに解決し、
    # 足ID非保有種のみ ID_SYNONYMS 経由で跛行にフォールバックする。
    "足の裏が赤い": "foot_sores",
    "足の裏が赤く": "foot_sores",
    "足の裏が腫れてる": "foot_sores",
    "足の裏が赤く腫れている": "foot_sores",
    "足裏が赤い": "foot_sores",
    "バンブルフット": "lameness_or_limping",
    "bumblefoot": "lameness_or_limping",
    # ---------------------------------------------------------------
    # 爬虫類追加
    # ---------------------------------------------------------------
    "目が腫れて開かない": "eye_swelling",
    # 開瞼不能は眼瞼痙攣・眼脂固着（眼痛）の表現 — 眼球腫大ではない（2026-10 第67弾）
    "目が開かない": "squinting",
    "甲羅に白い斑点": "skin_lesions",
    "甲羅が変色": "skin_lesions",
    "柔らかい部分がある": "soft_bones",
    # ---------------------------------------------------------------
    # 魚追加
    # ---------------------------------------------------------------
    "エラが腫れて": "gill_swelling",
    "エラが白くなった": "gill_paleness",
    # ---------------------------------------------------------------
    # モルモット追加
    # ---------------------------------------------------------------
    "関節が腫れてる": "swollen_joints",
    "関節が腫れて": "swollen_joints",
    "関節腫れ": "swollen_joints",
    # 悲鳴・鳴き声の変化は vocalization_changes（従来の lethargy は明白な誤マッピング —
    # フェレット・モルモット等の疼痛/発作時の悲鳴が「元気消失」に化けていた）
    "キーキー鳴く": "vocalization_changes",
    "キーキー鳴いて": "vocalization_changes",
    "悲鳴を上げる": "vocalization_changes",
    "悲鳴をあげる": "vocalization_changes",
    "鳴き声が変": "vocalization_changes",
    # ---------------------------------------------------------------
    # 獣医師監査: 追加エイリアス (全種共通 + 種別)
    # ---------------------------------------------------------------
    # 猫 — 耳（耳の痒みは ear_scratching → scratching_ears ブリッジで外耳炎/耳ダニがランク）
    "耳をかく": "ear_scratching",
    "耳が臭い": "ear_discharge",
    "耳から悪臭": "ear_odor",
    "黒い耳垢": "ear_discharge",
    "茶色い耳垢": "ear_discharge",
    "耳垢が多い": "ear_discharge",
    # 猫 — 眼
    "目をしょぼしょぼ": "squinting",
    "片目だけ涙": "eye_discharge",
    # 猫 — 体型
    "急に太った": "bloating",
    "お腹だけ大きい": "bloating",
    # 猫 — 脱水
    "脱水してる": "lethargy",
    # 猫 — 毛
    "毛艶が悪い": "poor_coat",
    # ウサギ
    "膿が出てる": "abscess",
    "下顎が腫れてる": "jaw_swelling",
    # 2026-09 第21回精度スイープ: ウサギ歯根膿瘍の古典的主訴「あごの下が腫れて
    # いる」が汎用 swelling にしか落ちず粘液腫症が1位だった — 顎特異IDに直接解決
    "あごの下が腫れ": "jaw_swelling",
    "顎の下が腫れ": "jaw_swelling",
    "あごが腫れ": "jaw_swelling",
    "顎が腫れ": "jaw_swelling",
    "目から膿が出る": "eye_discharge",
    "目から膿": "eye_discharge",
    "顔が腫れてる": "facial_swelling",
    "顔が腫れた": "facial_swelling",
    "うずくまってる": "hunched_posture",
    # ハムスター/ハリネズミ — 眼球突出
    "眼球突出": "eye_bulging",
    # 2026-09 Round 21: 眼球突出の飼い主表現（修飾語が挟まる「目が白く飛び出して
    # いる」は既存の「目が飛び出して…」キーに一致しないため、主語違いの言い換えを補完）
    "眼球が飛び出": "eye_bulging",
    "目玉が飛び出": "eye_bulging",
    "片目が飛び出": "eye_bulging",
    # 白眼系の連用形（「目が白く濁って」より短い stem — 最長一致で既存キーが優先）
    "目が白く": "cloudy_eyes",
    # トカゲ・レオパードゲッコー: 尾は脂肪貯蔵庫 — 尾が細る=削痩（stick tail、
    # クリプトスポリジウム症の教科書的主訴 — Mader 3rd ed）。トカゲ語彙は
    # tail_thinning を保有、他種は ID_SYNONYMS 経由で weight_loss にフォールバック
    "尻尾が細く": "tail_thinning",
    "尾が細く": "tail_thinning",
    "しっぽが細く": "tail_thinning",
    "スティックテール": "tail_thinning",
    "頬袋が出たまま": "cheek_pouch_prolapse",
    "頬袋が戻らない": "cheek_pouch_prolapse",
    # 鳥
    "糞が水っぽい": "diarrhea",
    "糞が緑色": "diarrhea",
    "嘴が伸びてる": "overgrown_beak",
    "嘴過長": "overgrown_beak",
    "眠ってばかり": "lethargy",
    # モルモット
    "歯茎から出血": "bleeding_gums",
    "歯茎から血が出て": "bleeding_gums",
    "歯ぐきから出血": "bleeding_gums",
    "歯ぐきから血": "bleeding_gums",
    "壊血病": "weight_loss",
    # フェレット
    "低血糖": "lethargy",
    # 爬虫類
    "脱皮が途中で止まってる": "dysecdysis",
    "脱皮途中": "dysecdysis",
    "水疱": "skin_lesions",
    # 魚
    "ふわふわした白いもの": "cotton_like_growth",
    "白いもやもやがついてる": "cotton_like_growth",
    "白い綿": "cotton_like_growth",
    "急に死んだ": "sudden_death",
    # ---------------------------------------------------------------
    # 獣医師監査 第2回: 不足エイリアス追加
    # ---------------------------------------------------------------
    # 猫 — 耳疾患
    "耳だれ": "ear_discharge",
    "耳から臭い": "ear_discharge",
    "耳垢が黒い": "ear_discharge",
    "耳の中が汚い": "ear_discharge",
    "耳が痒い": "ear_scratching",
    "耳をかゆがる": "ear_scratching",
    # 犬・猫・ウサギ — 耳血腫（耳介の波動性腫脹）
    "耳が腫れて": "ear_swelling",
    "耳が腫れた": "ear_swelling",
    "耳がぷよぷよ": "ear_swelling",
    "耳がふくらんで": "ear_swelling",
    "耳血腫": "ear_swelling",
    # 犬 — 乾性角結膜炎（ドライアイ）
    "目が乾いて": "dry_eye",
    "目が乾く": "dry_eye",
    "ドライアイ": "dry_eye",
    "目やにがベタベタ": "dry_eye",
    "目やにがべたべた": "dry_eye",
    # 膵炎・急性腹症 — 触診痛（従来は「お腹を触ると嫌がる」のみ）
    "お腹を触ると痛がる": "abdominal_pain",
    "お腹を触られるのを嫌がる": "abdominal_pain",
    # 脱毛のて形（「毛が抜ける/抜けてきた/抜けた」のみで素のて形が欠落）
    "毛が抜けて": "hair_loss",
    # 猫 — 便秘（追加表現）
    "便が硬い": "constipation",
    "排便時に鳴く": "constipation",
    # ハムスター/ハリネズミ — 眼球突出
    "目が出てきた": "eye_bulging",
    "目が出ている": "eye_bulging",
    "目が大きくなった": "enlarged_eye",
    "目が飛び出した": "eye_bulging",
    "目が膨らんでる": "eye_bulging",
    "眼が出てる": "eye_bulging",
    "目が丸くなってる": "eye_bulging",
    # ウサギ — 涙
    "涙が止まらない": "eye_discharge",
    "目の周りが汚れてる": "eye_discharge",
    "目の周りが濡れてる": "eye_discharge",
    # 鳥 — 毛引き/嘴
    # 毛引き（feather destructive behavior）は行動学的疾患で、受動的な羽毛脱落
    # （feather_loss/hair_loss）とは別概念。鳥語彙の feather_plucking に直接解決し、
    # feather_plucking を持たない種では ID_SYNONYMS 経由で feather_loss/self_mutilation
    # にフォールバックする（毛引き症とPBFDの鑑別はどちらも候補に残る）。
    "羽を抜いてる": "feather_plucking",
    "羽を抜いて": "feather_plucking",
    "羽をむしって": "feather_plucking",
    "羽をむしる": "feather_plucking",
    "自咬": "self_mutilation",
    "自分で羽を抜く": "feather_plucking",
    "毛引き": "feather_plucking",
    # 呼吸努力のテイルボビング（尾の上下動）— 鳥の呼吸困難の教科書的所見
    "尾が上下に動": "tail_bobbing",
    "尾が上下して": "tail_bobbing",
    "尻尾が上下に動": "tail_bobbing",
    "テイルボビング": "tail_bobbing",
    "嘴が長い": "overgrown_beak",
    # モルモット — 壊血病の症状
    "歯茎が腫れてる": "bleeding_gums",
    "関節が痛そう": "swollen_joints",
    "毛がバサバサ": "hair_loss",
    # フェレット — 副腎
    "外陰部が腫れてる": "vulvar_swelling",
    "外陰部腫大": "vulvar_swelling",
    "尻尾の毛が抜ける": "hair_loss",
    "体の毛が薄くなった": "hair_loss",
    "前立腺が大きい": "prostatic_enlargement",
    # 爬虫類 — 甲羅/寄生虫
    "甲羅がカビみたい": "shell_discoloration",
    "甲羅が白い": "shell_discoloration",
    "甲羅が変色してる": "shell_discoloration",
    # 2026-09修正: 便中虫体の目撃は worms_in_stool に直接解決（従来の diarrhea への
    # 粗いプロキシは臨床的に誤り。爬虫類等の worms_in_stool 非対応語彙は
    # ID_SYNONYMS のフォールバック鎖 [visible_worms, visible_parasites, diarrhea] で
    # 従来どおり安全に解決される）
    "便に虫がいる": "worms_in_stool",
    "虫が出た": "worms_in_stool",
    "寄生虫": "diarrhea",
    # ウサギ — 肛門/子宮
    "肛門が腫れてる": "perineal_swelling",
    "肛門周囲が腫れ": "perineal_swelling",
    "陰部から出血": "vaginal_bleeding",
    # 鳥 — 貧血
    "貧血": "lethargy",
    "anemia": "lethargy",
    "黒い便": "black_tarry_stool",
    # ---------------------------------------------------------------
    # 獣医師監査 第3回
    # ---------------------------------------------------------------
    # 体重・体型
    "太ってきた": "weight_gain",
    "太った": "weight_gain",
    "毛が薄くなった": "hair_loss",
    "寒がる": "lethargy",
    # 鳥 — そのう
    "口をパクパク": "vomiting",
    "口をパクパクさせてる": "vomiting",
    "泡が出てる": "vomiting",
    # 「口から泡」は嘔吐ではなく泡沫状流涎（発作・中毒・口腔痛・爬虫類呼吸器）
    # — 既存の「泡を吹く」→drooling と整合（2026-09 第23弾で vomiting から是正）
    "口から泡": "drooling",
    # フェレット
    "まだらに抜ける": "hair_loss",
    "腫瘤": "lumps_and_bumps",
    "お腹に腫瘤": "lumps_and_bumps",
    # 魚 — 白点病補強
    "白い点々が全身に": "white_spots",
    "エラが速く動いてる": "rapid_gill_movement",
    # ハリネズミ
    "毛が逆立ってる": "lethargy",
    # ---------------------------------------------------------------
    # 獣医師監査 第4回: 日本語チャット精度向上
    # ---------------------------------------------------------------
    # 体型・体重 (修正: 太った=weight_gain, not weight_loss)
    "体重が増えた": "weight_gain",
    "体重増加": "weight_gain",
    # 皮膚
    "皮膚がカサカサ": "dry_skin",
    "カサカサしてる": "dry_skin",
    "肌がカサカサ": "dry_skin",
    "粉ふいてる": "dry_skin",
    # 四肢冷感
    "足が冷たい": "cold_extremities",
    "冷たい": "cold_extremities",
    "手足が冷たい": "cold_extremities",
    "末端が冷たい": "cold_extremities",
    # 虚脱・倒れる
    "崩れ落ちた": "collapse",
    "バタッと倒れた": "collapse",
    # 呼吸 (鳥・爬虫類向け)
    "口を開けて息してる": "open_mouth_breathing",
    "息が苦しそう": "labored_breathing",
    # 魚 — 擦り付け行動
    "体を擦り付ける": "flashing",
    "擦り付けてる": "flashing",
    "体をこすりつける": "flashing",
    "底砂に体を擦る": "flashing",
    # ハリネズミ — 針
    "針がボロボロ抜ける": "quill_loss",
    "針がたくさん抜ける": "quill_loss",
    # --- 2026-03 追加: 曖昧な主訴 ---
    "具合が悪そう": "lethargy",
    "何か変": "lethargy",
    "動きが遅い": "lethargy",
    # --- 猫特有 ---
    "ゴロゴロ言わなくなった": "behavioral_changes",
    "毛玉を吐く": "vomiting",
    "トイレに何度も行く": "frequent_urination",
    # --- ウサギ特有 ---
    "盲腸便を食べない": "abnormal_cecotropes",
    # --- 鳥特有 ---
    "卵が詰まってる": "egg_binding",
    "羽がボロボロ": "feather_loss",
    "止まり木に止まれない": "weakness",
    "くちばしが伸びてる": "beak_deformity",
    # --- 魚特有 ---
    "底でじっとしている": "lethargy",
    "体が白い": "white_spots",
    # --- 犬特有 ---
    "後ろ足が立たない": "hind_leg_weakness",
    "散歩を嫌がる": "exercise_intolerance",
    "お座りできない": "hind_leg_weakness",
    "耳を掻く": "ear_scratching",
    "お尻を引きずる": "scooting",
    "目やにが多い": "eye_discharge",
    # --- フェレット特有 ---
    "しっぽが細い": "hair_loss",
    "後ろ足がふらつく": "hind_leg_weakness",
    # --- モルモット特有 ---
    "歯が伸びてる": "visible_tooth_overgrowth",
    # --- ハリネズミ特有 ---
    "丸まったまま": "lethargy",
    # --- English colloquial additions ---
    "not eating well": "loss_of_appetite",
    "off feed": "loss_of_appetite",
    "struggling to breathe": "labored_breathing",
    "can't walk": "paralysis",
    "wobbly gait": "ataxia",
    "stumbling": "ataxia",
    "blood in pee": "blood_in_urine",
    "blood in poop": "blood_in_stool",
    "puking": "vomiting",
    "throwing up": "vomiting",
    "swollen belly": "abdominal_distension",
    "lost weight": "weight_loss",
    "gaining weight": "weight_gain",
    "can't poop": "constipation",
    "itchy skin": "scratching",
    "bald patches": "hair_loss",
    "lumps on body": "lumps",
    "bad smell": "foul_odor",
    # ── チンチラ固有エイリアス (Chinchilla-specific aliases) ──
    "ファースリップ": "fur_loss_patches",
    "毛が抜けた": "fur_loss_patches",
    "毛が束で抜ける": "fur_loss_patches",
    "毛が束で抜けた": "fur_loss_patches",
    "毛が大量に抜けた": "fur_loss_patches",
    "fur slip": "fur_loss_patches",
    "毛噛み": "fur_chewing",
    "毛を噛んでいる": "fur_chewing",
    "毛を噛む": "fur_chewing",
    "自分の毛を噛む": "fur_chewing",
    "バーバリング": "fur_chewing",
    "fur chewing": "fur_chewing",
    "barbering": "fur_chewing",
    "砂浴びしない": "poor_coat",
    "砂浴びをしない": "poor_coat",
    "被毛がベタベタ": "poor_coat",
    "よだれで顎が濡れている": "wet_chin",
    "顎が濡れている": "wet_chin",
    "顎が汚れている": "wet_chin",
    "歯が伸びている": "visible_tooth_overgrowth",
    "歯ぎしりしている": "teeth_grinding",
    "食べ方がおかしい": "difficulty_eating",
    "えり好みする": "selective_eating",
    "ペレットしか食べない": "selective_eating",
    "牧草を食べない": "selective_eating",
    "暑がっている": "excessive_panting",
    "耳が赤い": "red_ears",
    "ぐったりしている": "lethargy",
    # ジャンプ回避は猫DJDの最重要飼い主所見（Lascelles 2010）— reluctance_to_jump に
    # 解決し、語彙に無い種は ID_SYNONYMS で reluctance_to_move へフォールバック
    "ジャンプしない": "reluctance_to_jump",
    "ジャンプしなくなった": "reluctance_to_jump",
    "陰茎に毛が巻きついている": "fur_ring_penis",
    "ペニスリング": "fur_ring_penis",
    "penile fur ring": "fur_ring_penis",
    "首が傾いている": "head_tilt",
    "お尻が汚い": "soiled_perineum",
    "お腹が膨れている": "abdominal_distension",
    "糞が出ない": "reduced_fecal_output",
    "便が出ない": "reduced_fecal_output",
    # 2026-09 第25弾: 進行形の言い回し（「出ない」キーは「出ていない」に不一致）
    "便が出ていない": "reduced_fecal_output",
    "便が出てない": "reduced_fecal_output",
    "糞が出ていない": "reduced_fecal_output",
    "痙攣している": "seizures",
    # ---------------------------------------------------------------
    # 両生類用エイリアス (Amphibian-specific aliases) — 重複なし
    # ---------------------------------------------------------------
    # 皮膚・体表
    "皮膚が白い": "white_patches_skin",
    "体が白くなった": "white_patches_skin",
    "白いカビ": "cotton_like_growth",
    "綿みたいなのがついてる": "cotton_like_growth",
    "体が赤い": "skin_redness",
    "お腹が赤い": "red_ventrum",
    "足が赤い": "red_legs",
    "レッドレッグ": "red_legs",
    "red leg": "red_legs",
    "red legs": "red_legs",
    "皮がむけてる": "skin_shedding",
    "皮膚がただれてる": "skin_ulcers",
    "皮膚に穴が開いてる": "skin_ulcers",
    "体にできものがある": "raised_nodules",
    "黒いできもの": "dark_skin_nodules",
    "体がぬるぬる": "excessive_mucus",
    "粘液が多い": "excessive_mucus",
    # 行動・全身 (重複する一般的表現は既存エイリアスに委譲)
    "太ってる": "obesity",
    # 浮腫・膨満
    "お腹が膨らんでる": "bloating",
    "体が膨れてる": "edema",
    "パンパンに膨れてる": "edema",
    "風船みたい": "edema",
    "balloon frog": "edema",
    "水ぶくれ": "skin_blistering",
    "体が浮いてる": "buoyancy_problems",
    "沈めない": "buoyancy_problems",
    "浮いたまま": "buoyancy_problems",
    # 呼吸
    "口を開けてる": "open_mouth_breathing",
    # 鰓（アホロートル等）
    "エラが縮んでる": "gill_shrinkage",
    "エラが小さくなった": "gill_shrinkage",
    "エラがカールしてる": "gill_curling",
    "エラにカビ": "cotton_like_growth",
    # 消化器 (重複する一般的表現は既存エイリアスに委譲)
    "フンが出ない": "constipation",
    "おしりから何か出てる": "cloacal_prolapse",
    # 骨格・四肢
    "足が曲がってる": "limb_deformity",
    "顎が変形してる": "jaw_deformity",
    "後ろ足が動かない": "paralysis",
    "足が細い": "spindly_legs",
    "指が黒くなった": "digit_necrosis",
    "指が取れた": "missing_digits",
    # 眼
    "目がくぼんでる": "sunken_eyes",
    # 神経
    "痙攣してる": "seizures",
    "ふらふらしてる": "incoordination",
    # 英語 (amphibian-specific)
    "shedding too much": "excessive_shedding",
    "skin peeling": "skin_shedding",
    "bloated frog": "bloating",
    "floating upside down": "buoyancy_problems",
    "not metamorphosing": "metamorphosis_failure",
    "won't transform": "metamorphosis_failure",
    "gills shrinking": "gill_shrinkage",
    "gill curl": "gill_curling",
    "spindly legs": "spindly_legs",
    "short tongue": "inability_to_feed",
    "can't catch food": "inability_to_feed",
    "chytrid": "skin_shedding",
    "ツボカビ": "skin_shedding",
    # ---------------------------------------------------------------
    # スパースカバレッジ症状の補強 (Sparse coverage symptom aliases)
    # ---------------------------------------------------------------
    # 口腔
    "mouth ulcer": "oral_ulcers",
    "mouth ulcers": "oral_ulcers",
    "mouth sores": "oral_ulcers",
    "mouth inflammation": "stomatitis",
    "oral inflammation": "stomatitis",
    "口臭がひどい": "foul_breath",
    "halitosis": "foul_breath",
    "飲水量が増えた": "increased_water_intake",
    # 骨格・四肢
    "足が変形してる": "bone_deformity",
    "骨が曲がってる": "bone_deformity",
    "bent legs": "bone_deformity",
    "limb deformity": "bone_deformity",
    "bowed legs": "bone_deformity",
    "よろよろしている": "ataxia",
    "wobbly": "ataxia",
    # 皮膚
    "フケが多い": "dandruff",
    "フケが出る": "dandruff",
    "かさぶたがある": "crusting",
    "scabs": "crusting",
    "scabby": "crusting",
    # 呼吸
    "ゼーゼーいってる": "wheezing",
    "ヒューヒュー音がする": "wheezing",
    "鼻水が出る": "nasal_discharge",
    # 眼
    "watery eyes": "epiphora",
    "tearing": "epiphora",
    # 行動・神経
    "ぐるぐる回る": "circling",
    "同じところを回る": "circling",
    "頭を壁に押し付ける": "head_pressing",
    "head pressing": "head_pressing",
    "体が震える": "tremors",
    "shivering": "tremors",
    # 泌尿
    "おしっこに血が混じる": "blood_in_urine",
    "おしっこが赤い": "blood_in_urine",
    # ---------------------------------------------------------------
    # 飼い主の日常表現（追加カバレッジ）
    # ---------------------------------------------------------------
    "血が出る": "bleeding",
    "出血": "bleeding",
    "血が止まらない": "bleeding",
    "体重が減った": "weight_loss",
    "ゴホゴホ": "coughing",
    "コンコン": "coughing",
    "ブルブル震える": "tremors",
    "腫れている": "swelling",
    "おなかがゴロゴロ": "abdominal_pain",
    "ヨダレ": "drooling",
    "歩き方が変": "limping",
    "ゲーゲー": "vomiting",
    "水ばかり飲む": "increased_water_intake",
    "丸まっている": "hunched_posture",
    "丸くなっている": "hunched_posture",
    # English pet owner phrases (additional)
    "runny eyes": "eye_discharge",
    "watery eye": "eye_discharge",
    "bald spots": "fur_loss_patches",
    "bald patch": "fur_loss_patches",
    "losing fur": "fur_loss_patches",
    "losing hair": "hair_loss",
    "won't walk": "reluctance_to_move",
    "stopped eating": "appetite_loss",
    "throwing up blood": "bloody_stool",
    "swollen eye": "eye_swelling",
    "puffy eye": "eye_swelling",
    "keeps scratching": "itching",
    "constantly scratching": "itching",
    "trouble breathing": "dyspnea",
    "hard to breathe": "dyspnea",
    "peeing blood": "blood_in_urine",
    "straining to poop": "straining_to_defecate",
    # ---------------------------------------------------------------
    # 繁殖関連症状（Reproductive Health）
    # ---------------------------------------------------------------
    # 異常出血・陰部分泌物
    # 部位を特定しない出血表現は汎用 bleeding へ（旧 genital_discharge
    # マッピングは「歯茎から血が出ています」等のあらゆる出血主訴を
    # 陰部分泌物→子宮蓄膿症に誤誘導していた — 2026-09 第55弾で是正。
    # 陰部/膣を明記する表現のみ genital_discharge を維持）
    "異常な出血": "bleeding",
    "出血がある": "bleeding",
    "血が出ている": "bleeding",
    "不正出血": "genital_discharge",
    "陰部からの出血": "vaginal_bleeding",
    "陰部分泌物": "genital_discharge",
    "膣からの出血": "vaginal_bleeding",
    "膣からの分泌": "genital_discharge",
    "abnormal bleeding": "bleeding",
    "vaginal bleeding": "genital_discharge",
    "genital discharge": "genital_discharge",
    "genital bleeding": "genital_discharge",
    "bleeding from genitals": "genital_discharge",
    "vaginal discharge": "genital_discharge",
    # 2026-09 Round 21: 膿性分泌物の飼い主表現（子宮蓄膿症の代表的主訴 —
    # 「陰部から膿が出る」が抽出ゼロだった）
    "陰部から膿": "genital_discharge",
    "外陰部から膿": "genital_discharge",
    "陰部から分泌物": "genital_discharge",
    "おりものが出": "genital_discharge",
    "おりものが増え": "genital_discharge",
    "pus from vulva": "genital_discharge",
    "purulent vulvar discharge": "genital_discharge",
    # 発情異常
    "発情がない": "prolonged_estrus",
    "ヒートが来ない": "prolonged_estrus",
    "発情がこない": "prolonged_estrus",
    "発情来ない": "prolonged_estrus",
    "無発情": "prolonged_estrus",
    "発情停止": "prolonged_estrus",
    "サイレントヒート": "prolonged_estrus",
    "隠れた発情": "prolonged_estrus",
    "no heat": "prolonged_estrus",
    "no estrus": "prolonged_estrus",
    "anoestrus": "prolonged_estrus",
    "silent heat": "prolonged_estrus",
    "not coming into heat": "prolonged_estrus",
    "absent estrus": "prolonged_estrus",
    # 乳腺関連
    "乳房が腫れている": "mammary_swelling",
    "乳房が大きくなった": "mammary_swelling",
    "乳房炎": "mammary_swelling",
    "乳房が硬い": "mammary_swelling",
    "乳房が熱い": "mammary_swelling",
    "乳房が痛い": "mammary_swelling",
    "乳が出ている": "mammary_swelling",
    "乳汁分泌": "mammary_swelling",
    "乳房から膿": "mammary_swelling",
    "乳房から液": "mammary_swelling",
    "swollen udder": "mammary_swelling",
    "inflamed udder": "mammary_swelling",
    "mastitis": "mammary_swelling",
    "swollen breast": "mammary_swelling",
    "hot udder": "mammary_swelling",
    "painful udder": "mammary_swelling",
    "lactation": "mammary_swelling",
    "milk production": "mammary_swelling",
    "discharge from udder": "mammary_swelling",
    "pus from udder": "mammary_swelling",
    # 難産関連
    "出産が進まない": "genital_discharge",
    "難産の兆候": "genital_discharge",
    "子犬が出てこない": "genital_discharge",
    "分娩困難": "genital_discharge",
    "陣痛が続いている": "genital_discharge",
    "出産で苦しんでいる": "genital_discharge",
    "長時間の陣痛": "genital_discharge",
    "分娩がこない": "genital_discharge",
    "prolonged labor": "genital_discharge",
    "dystocia signs": "genital_discharge",
    "labor not progressing": "genital_discharge",
    "difficult birth": "genital_discharge",
    "straining to give birth": "genital_discharge",
    "birth difficulty": "genital_discharge",
    "extended labor": "genital_discharge",
    "no puppies coming": "genital_discharge",
    # 胎児水腫・アナサーカ（新生子犬の全身浮腫）
    "子犬がむくんでいる": "swelling",
    "子犬が腫れている": "swelling",
    "新生子犬の浮腫": "swelling",
    "子犬の全身浮腫": "swelling",
    "生まれた子犬がパンパン": "swelling",
    "子犬が膨らんでいる": "bloated_abdomen",
    "アナサーカ": "swelling",
    "水腫胎児": "swelling",
    "ワルラス症候群": "swelling",
    "胎児水腫": "swelling",
    "子犬が大きすぎる": "swelling",
    "子犬がチアノーゼ": "difficulty_breathing",
    "子犬が青い": "difficulty_breathing",
    "子犬が息をしていない": "difficulty_breathing",
    "puppy swollen": "swelling",
    "swollen puppy": "swelling",
    "anasarca": "swelling",
    "walrus syndrome": "swelling",
    "walrus puppy": "swelling",
    "hydrops fetalis": "swelling",
    "fetal anasarca": "swelling",
    "water puppy": "swelling",
    "water baby puppy": "swelling",
    "neonatal edema": "swelling",
    "puppy edema": "swelling",
    "generalized edema puppy": "swelling",
    "puppy not breathing": "difficulty_breathing",
    "cyanotic puppy": "difficulty_breathing",
    # 流産・妊娠喪失
    "流産した": "genital_discharge",
    "子犬を失った": "genital_discharge",
    "妊娠がダメになった": "genital_discharge",
    "胎仔を失った": "genital_discharge",
    "流産の兆候": "genital_discharge",
    "妊娠を失った": "genital_discharge",
    "子猫が産まれなかった": "genital_discharge",
    "仔馬を失った": "genital_discharge",
    "miscarriage": "genital_discharge",
    "abortion": "genital_discharge",
    "loss of puppies": "genital_discharge",
    "loss of kittens": "genital_discharge",
    "loss of foals": "genital_discharge",
    "pregnancy loss": "genital_discharge",
    "fetal loss": "genital_discharge",
    "miscarriage signs": "genital_discharge",
    # 精液・繁殖オス関連
    "精液が少ない": "genital_discharge",
    "精液が出ない": "genital_discharge",
    "精液がない": "genital_discharge",
    "精子が少ない": "genital_discharge",
    "精液異常": "genital_discharge",
    "精子異常": "genital_discharge",
    "精巣が腫れている": "genital_discharge",
    "精巣のしこり": "genital_discharge",
    "精巣が硬い": "genital_discharge",
    "陰嚢が腫れている": "genital_discharge",
    "poor semen quality": "genital_discharge",
    "low sperm count": "genital_discharge",
    "abnormal semen": "genital_discharge",
    "no sperm": "genital_discharge",
    "azoospermia": "genital_discharge",
    "testicular swelling": "genital_discharge",
    "testicular tumor": "genital_discharge",
    "swollen testes": "genital_discharge",
    "enlarged testicles": "genital_discharge",
    "hard testicles": "genital_discharge",
    # 子宮・生殖器感染
    "子宮感染": "genital_discharge",
    "子宮問題": "genital_discharge",
    "子宮の感染": "genital_discharge",
    "子宮内膜炎": "genital_discharge",
    "子宮蓄膿症": "genital_discharge",
    "膿が溜まった": "genital_discharge",
    "産後出血が続く": "genital_discharge",
    "産後感染": "genital_discharge",
    "uterine infection": "genital_discharge",
    "uterine problem": "genital_discharge",
    "endometritis": "genital_discharge",
    "pyometra": "genital_discharge",
    "pus accumulation": "genital_discharge",
    "postpartum infection": "genital_discharge",
    # 繁殖実績関連
    "受胎困難": "prolonged_estrus",
    "妊娠しない": "prolonged_estrus",
    "何度も妊娠しない": "prolonged_estrus",
    "不妊症": "prolonged_estrus",
    "受精卵着床不全": "prolonged_estrus",
    "着床不全": "prolonged_estrus",
    "失敗した交配": "prolonged_estrus",
    "受胎失敗": "prolonged_estrus",
    "failed conception": "prolonged_estrus",
    "infertility": "prolonged_estrus",
    "implantation failure": "prolonged_estrus",
    "conception failure": "prolonged_estrus",
    "breeding problems": "prolonged_estrus",
    "repeated breeding failures": "prolonged_estrus",
    # 乳汁分泌不全・乳房発育関連
    "乳汁が出ない": "mammary_swelling",
    "乳が出ていない": "mammary_swelling",
    "乳汁分泌が少ない": "mammary_swelling",
    "乳の分泌が悪い": "mammary_swelling",
    "乳房が発達していない": "mammary_swelling",
    "乳房の発育が悪い": "mammary_swelling",
    "分娩後乳房が腫れない": "mammary_swelling",
    "乳房が発育不十分": "mammary_swelling",
    "low milk supply": "mammary_swelling",
    "poor milk production": "mammary_swelling",
    "inadequate lactation": "mammary_swelling",
    "failed lactation": "mammary_swelling",
    "poor mammary development": "mammary_swelling",
    "underdeveloped udder": "mammary_swelling",
    # 胎盤停滞・分娩後関連
    "後産が出てこない": "genital_discharge",
    "胎盤が出ない": "genital_discharge",
    "分娩後の胎盤が出ない": "genital_discharge",
    "胎盤残留": "genital_discharge",
    "分娩後に膜が残る": "genital_discharge",
    "出産後に膜が出ない": "genital_discharge",
    "retained placenta": "genital_discharge",
    "retained fetal membranes": "genital_discharge",
    "afterbirth not coming out": "genital_discharge",
    "placenta not expelled": "genital_discharge",
    "retained membranes": "genital_discharge",
    "placental retention": "genital_discharge",
    # 陣痛・分娩困難関連
    "陣痛が弱い": "genital_discharge",
    "陣痛が来ない": "genital_discharge",
    "陣痛がない": "genital_discharge",
    "分娩陣痛が不足": "genital_discharge",
    "仔馬が出てこない": "genital_discharge",
    "仔犬が出てこない": "genital_discharge",
    "子猫が出てこない": "genital_discharge",
    "分娩が止まった": "genital_discharge",
    "分娩が進行しない": "genital_discharge",
    "出産が停滞": "genital_discharge",
    "weak labor": "genital_discharge",
    "no contractions": "genital_discharge",
    "foal not coming": "genital_discharge",
    "puppy stuck": "genital_discharge",
    "kitten stuck": "genital_discharge",
    "delivery stalled": "genital_discharge",
    "uterine inertia": "genital_discharge",
    "labor halted": "genital_discharge",
    # 出産困難・仔馬救助関連
    "子馬が動かない": "genital_discharge",
    "子馬が出ない": "genital_discharge",
    "難産": "genital_discharge",
    "仔馬の難産": "genital_discharge",
    "出産時トラブル": "genital_discharge",
    "分娩援助が必要": "genital_discharge",
    "foal dystocia": "genital_discharge",
    "difficult foaling": "genital_discharge",
    "delivery complications": "genital_discharge",
    "birthing assistance needed": "genital_discharge",
    # 産道・膣関連損傷
    "産道が裂けた": "genital_discharge",
    "膣が裂けた": "genital_discharge",
    "会陰部が裂けた": "genital_discharge",
    "肛門と陰部の間が裂けた": "genital_discharge",
    "出産による外傷": "genital_discharge",
    "分娩による裂傷": "genital_discharge",
    "perineal laceration": "genital_discharge",
    "vaginal tear": "genital_discharge",
    "birth trauma": "genital_discharge",
    "genital tract injury": "genital_discharge",
    # --- Standard clinical terminology that was previously unmatched ---
    # Respiratory distress (clinical synonyms for labored breathing)
    "dyspnea": "labored_breathing",
    "dyspnoea": "labored_breathing",
    "dyspneic": "labored_breathing",
    "respiratory distress": "labored_breathing",
    "increased respiratory effort": "labored_breathing",
    "呼吸窮迫": "labored_breathing",
    # GI hemorrhage (melena / hematochezia)
    "melena": "blood_in_stool",
    "black stool": "blood_in_stool",
    "black tarry stool": "blood_in_stool",
    "tarry stool": "blood_in_stool",
    "hematochezia": "blood_in_stool",
    "黒色便": "blood_in_stool",
    # Regurgitation (esophageal — distinct from vomiting; falls back to vomiting on legacy dog vocab)
    "regurgitation": "regurgitation",
    "regurgitate": "regurgitation",
    "regurgitating": "regurgitation",
    "食べ物を戻す": "regurgitation",
    # Generalized weakness
    "weakness": "weakness",
    "generalized weakness": "weakness",
    "脱力": "weakness",
    "全身の脱力": "weakness",
    # Ataxia / incoordination
    "ataxia": "ataxia",
    "incoordination": "ataxia",
    "運動失調": "ataxia",
    # Lymphadenopathy
    "enlarged lymph nodes": "swollen_lymph_nodes",
    "リンパ節腫大": "swollen_lymph_nodes",
    "リンパ節が腫れてる": "swollen_lymph_nodes",
    # --- 2026-08 精度監査 第2弾: 実臨床フレーズの抽出漏れ ---
    # 猫 動脈血栓塞栓症（ATE）: 「後ろ足が"突然"動かない」は既存キーの
    # 「後ろ足が動かない」に部分一致しないため抽出ゼロだった
    "後ろ足が突然動かない": "hind_limb_paralysis",
    "後肢が動かない": "hind_limb_paralysis",
    "後ろ足を引きずる": "hind_limb_weakness",
    "痛がって鳴く": "vocalization_changes",
    "痛がって鳴い": "vocalization_changes",
    "鳴き叫ぶ": "vocalization_changes",
    # GDV: 非生産性嘔吐（吐きたそうで吐けない = GDVの定義的サイン）
    "吐きたそうで吐けない": "unproductive_retching",
    "吐きたそうなのに吐けな": "unproductive_retching",
    "吐こうとして吐けない": "unproductive_retching",
    "吐きたそうにしている": "unproductive_retching",
    "空嘔吐": "unproductive_retching",
    # 犬 外耳炎: 頭を振る（耳系の既存エイリアスと違い未登録だった）
    "頭を振る": "head_shaking",
    "頭を振っ": "head_shaking",
    "頭をよく振る": "head_shaking",
    # 爬虫類 MBD: ひらがな表記（既存はソフト（漢字）のみ）
    "甲羅がやわらかい": "soft_bones",
    # 鳥: 「羽を膨らませて」（てる/ている/動かない等の続きに関わらず一致する前方形）
    "羽を膨らませて": "fluffed_feathers",
    "羽がふくらんでいる": "fluffed_feathers",
    # 2026-09 第25弾: かな表記（「羽をふくらませて…」が抽出ゼロだった）
    "羽をふくらませて": "fluffed_feathers",
    "羽をふくらませる": "fluffed_feathers",
    # チンチラ等の耳介下垂 — 外耳炎/中耳炎の随伴所見。ear_drooping は
    # _ID_SYNONYMS で head_tilt/head_shaking/ear_discharge へフォールバック
    "耳が垂れて": "ear_drooping",
    "耳が垂れている": "ear_drooping",
    "片耳が垂れ": "ear_drooping",
    # 猫 尿道閉塞: 排尿時の啼鳴
    "おしっこの時に鳴く": "vocalization_changes",
    "鳴き続ける": "vocalization_changes",
    "鳴く": "vocalization_changes",
    # 甲状腺機能亢進症の hallmark「食べるのに痩せる」
    "食べるのに痩せる": "weight_loss",
    "食べても痩せる": "weight_loss",
    "食べているのに痩せる": "weight_loss",
    # フェレット インスリノーマ triad（後肢のふらつき・ぼーっとする・流涎）
    "後ろ足のふらつき": "hind_leg_weakness",
    "後肢のふらつき": "hind_leg_weakness",
    "ぼーっとする": "staring",
    "ぼーっと": "staring",
    "ぼんやりしている": "staring",
    # （馬の疝痛行動サインは diagnostic_chat.EQUINE_SYMPTOM_ALIASES に登録 —
    #   馬チャットはこの辞書ではなく専用辞書で抽出するため）
    # 前方形（て形）: 「首が傾いて目が揺れている」のように後続語が続いても一致する
    "首が傾いて": "head_tilt",
    "首をかしげて": "head_tilt",
    "目が揺れて": "nystagmus",
    "眼が揺れて": "nystagmus",
    # 爬虫類 マウスロット（感染性口内炎）: 口腔内の膿・開口不能は定義的サイン
    "口の中に膿": "mouth_lesions",
    "口内に膿": "mouth_lesions",
    "口が閉じない": "mouth_lesions",
    "口の周りが汚れて": "mouth_lesions",
    # 2026-09 第21回精度スイープ: 口周囲の腫脹・排膿の飼い主表現（爬虫類マウスロット/
    # 顎膿瘍の主訴）。facial_swelling/oral_discharge を持たない種では抽出段階で
    # ID_SYNONYMS フォールバックに乗るか安全に脱落する
    "口の周りが腫れ": "facial_swelling",
    "口の周りに膿": "oral_discharge",
    "口から膿": "oral_discharge",
    # 口腔内のチーズ状（乾酪様）滲出物 — 爬虫類マウスロットの教科書的所見。
    # 2026-09 第25弾: mucus_in_mouth（口腔粘液は肺炎の泡沫とも共有される
    # 非特異ID）から stomatitis（乾酪様滲出物の実体）へ是正 — 単独入力
    # 「口の中に白いチーズ状のもの」で細菌性肺炎がマウスロットを上回っていた。
    # stomatitis は爬虫類系4種すべての語彙に実在し、他種は _ID_SYNONYMS の
    # チェーン（oral_ulcers→…→mucus_in_mouth）で安全にフォールバックする。
    "口の中にチーズ状": "stomatitis",
    "口の周りにチーズ状": "stomatitis",
    "口にチーズ状": "stomatitis",
    "口内にチーズ状": "stomatitis",
    "チーズ状の膿": "stomatitis",
    "チーズ様物質": "stomatitis",
    "乾酪様物質": "stomatitis",
    # --- 2026-08 第8回精度スイープで検出した抽出漏れ ---
    # 犬: 運動不耐（心疾患の飼い主表現）
    "座り込む": "exercise_intolerance",
    "座りこむ": "exercise_intolerance",
    "散歩の途中で止まる": "exercise_intolerance",
    # 犬: スクーティング（肛門嚢疾患の定義的サイン）
    "おしりを地面にこすりつけ": "scooting",
    "お尻を地面にこすりつけ": "scooting",
    "おしりをこすりつけ": "scooting",
    "お尻をこすりつけ": "scooting",
    "おしりを擦る": "scooting",
    "お尻を擦る": "scooting",
    # 内分泌性脱毛（クッシング/甲状腺機能低下の左右対称性脱毛）
    "左右対称に毛が抜け": "hair_loss",
    "左右対称に抜け": "hair_loss",
    "左右対称に薄い": "hair_loss",
    "毛が薄くなって": "hair_loss",
    # 疼痛姿勢（IVDD等）: 背中を丸める → hunched_posture
    # （ID_SYNONYMS で abdominal_pain、犬レガシーでは reluctance_to_move に解決）
    "背中を丸めて": "hunched_posture",
    "背中を丸めながら": "hunched_posture",
    # 振戦の部位付き表現（「震えてる」だけでは「足が震える」を取りこぼしていた）
    "足が震え": "tremors",
    "脚が震え": "tremors",
    # 爬虫類MBD: 四肢の弯曲（limb_deformity → ID_SYNONYMS で soft_bones 等に解決）
    "脚が曲がって": "limb_deformity",
    "手足が曲がって": "limb_deformity",
    # 直腸脱/クロアカ脱の飼い主表現（rectal_prolapse → ID_SYNONYMS で
    # rectal_protrusion/cloacal_prolapse に解決。該当IDのない種では安全に脱落）
    "お尻から赤いもの": "rectal_prolapse",
    "お尻から何かが出て": "rectal_prolapse",
    "お尻から何か出て": "rectal_prolapse",
    "肛門から何か出て": "rectal_prolapse",
    "肛門から赤いもの": "rectal_prolapse",
    # 注: 「脱腸」はマッピングしない — 獣医学的には鼠径/腹壁ヘルニアを指す用語であり、
    # 直腸脱に解決すると獣医師入力を誤誘導する
    # フェレット副腎疾患: 外陰部腫脹（「外陰部が腫れてる」だけでは
    # 「陰部が腫れている」を取りこぼしていた）
    "陰部が腫れて": "vulvar_swelling",
    "陰部の腫れ": "vulvar_swelling",
    # 尾部脱毛（フェレット副腎の初発サイン）
    "尻尾がハゲ": "hair_loss",
    "しっぽがハゲ": "hair_loss",
    "尻尾の毛が抜け": "hair_loss",
    "しっぽの毛が抜け": "hair_loss",
    # --- 2026-08 精度スイープ第6弾 ---
    # 爬虫類の脱皮不全: 「できない」形が欠落していた（「うまくいかない」のみ収載）
    "脱皮がうまくできない": "dysecdysis",
    "脱皮が残っている": "dysecdysis",
    "皮が残っている": "dysecdysis",
    # 空吐き・悪心の仕草（フェレット胃潰瘍/ヘリコバクターの古典徴候）
    "吐きそうにする": "unproductive_retching",
    "吐きそうな仕草": "unproductive_retching",
    # 鳥の神経徴候: 止まり木からの落下（重金属中毒・痙攣疾患の主訴）
    "止まり木から落ちる": "falling_off_perch",
    "止まり木から落ちた": "falling_off_perch",
    # 円形脱毛（皮膚糸状菌症の教科書的パターン）
    "毛が円形に抜ける": "circular_hair_loss",
    "円形に毛が抜ける": "circular_hair_loss",
    "円形脱毛": "circular_hair_loss",
    # 移動を嫌がる（疼痛の非特異的サイン、草食小動物で重要）
    "歩きたがらない": "reluctance_to_move",
    # --- 2026-08 ホットスポット/暑熱関連皮膚炎 ---
    # 「暑がっている」は既存（→excessive_panting）。基本形と口語形を補完。
    "暑がる": "excessive_panting",
    "暑そうにしている": "excessive_panting",
    # 湿潤性皮膚病変（ホットスポットの owner-reported 表現）。
    # hot_spots はレガシー犬語彙のID — 他種では ID_SYNONYMS 経由で
    # skin_lesions/skin_rashes にフォールバックする。
    "皮膚がジュクジュク": "hot_spots",
    "皮膚がじゅくじゅく": "hot_spots",
    "ジュクジュクしている": "hot_spots",
    "じゅくじゅくしている": "hot_spots",
    "ホットスポット": "hot_spots",
    "急に皮膚がただれた": "hot_spots",
    # 連用形（〜赤く…と続く複合文）は既存の「皮膚が赤い」ではマッチしない
    "皮膚が赤く": "skin_lesions",
    # 「舐めている/舐めてる」（しきりに舐める・executive licking の口語形）
    "舐めている": "excessive_licking",
    "よく舐める": "excessive_licking",
    # 発疹・湿疹・ブツブツ（皮疹の一般語が未収載だった）
    "発疹": "skin_rashes",
    "湿疹": "skin_rashes",
    "皮膚にブツブツ": "skin_rashes",
    "ブツブツができ": "skin_rashes",
    "ブツブツが出": "skin_rashes",
    "ぶつぶつが出": "skin_rashes",
    # --- 2026-08 稀少疾患乗っ取り監査 ---
    # 低体温・擬似冬眠（ハムスター/ハリネズミの torpor 主訴が抽出ゼロだった）。
    # cold_body 等は該当種の語彙にのみ存在 — 他種では抽出段階で安全に落ちる。
    "体が冷たい": "cold_body",
    "体が冷たくなって": "cold_body",
    "呼吸がゆっくり": "slow_breathing",
    "呼吸が遅い": "slow_breathing",
    "反応がない": "unresponsiveness",
    "反応が薄い": "unresponsiveness",
    "動かないが息はしている": "unresponsiveness",
    # --- 2026-08 精度スイープ第8弾 ---
    # 鼻出血（エピスタキシス）— 鼻腔内腫瘍・凝固障害（vWD）・真菌性鼻炎の主訴。
    # epistaxis はウサギ語彙の正規ID。犬レガシーDBにも同IDを追加済み。
    "鼻血": "epistaxis",
    "鼻から血": "epistaxis",
    "鼻から出血": "epistaxis",
    # 視覚喪失（白内障・PRA・緑内障）— 「物にぶつかる」は飼い主の定番表現
    "物にぶつかる": "vision_loss",
    "目が見えていない": "vision_loss",
    "目が見えてない": "vision_loss",
    "目が見えない": "vision_loss",
    "視力が落ちた": "vision_loss",
    "夜目が見えない": "vision_loss",
    # 白内障の飼い主表現（「目が白く濁っている」「目が白い」は既存 — 「見える」形が欠落）
    "目が白く見える": "cloudy_eyes",
    # EPI（膵外分泌不全）の hallmark: 大量の便（voluminous stool）
    "便の量が多い": "voluminous_stool",
    "便がたくさん出る": "voluminous_stool",
    "大量の便": "voluminous_stool",
    # 膝蓋骨脱臼のスキップ様歩行（飼い主の定番表現）
    "スキップするように歩く": "lameness_or_limping",
    "けんけんで歩く": "lameness_or_limping",
    "けんけん歩き": "lameness_or_limping",
    # カタカナ表記＋「しながら」形（ケンケンしながら歩きます — 2026-09第35回監査）
    "ケンケンしながら": "lameness_or_limping",
    "ケンケンで歩く": "lameness_or_limping",
    "ケンケン歩き": "lameness_or_limping",
    "後ろ足を上げて歩く": "lameness_or_limping",
    # 歯根膿瘍（眼窩下瘻管）: 顔面腫脹＋目の下からの排膿
    "顔が腫れて": "facial_swelling",
    "顔の片側が腫れて": "facial_swelling",
    "目の下から膿": "eye_discharge",
    "目の下が腫れて": "facial_swelling",
    # 猫の変形性関節症（DJD）: ジャンプ回避が最重要の飼い主観察所見（Lascelles 2010）
    "ジャンプを嫌がる": "reluctance_to_jump",
    "ジャンプできない": "reluctance_to_jump",
    "高いところに登らなくなった": "reluctance_to_jump",
    "段差を嫌がる": "reluctance_to_jump",
    # 心因性脱毛・過剰グルーミング
    "毛づくろいしすぎ": "excessive_grooming",
    "過剰な毛づくろい": "excessive_grooming",
    "毛づくろいが増えた": "excessive_grooming",
    "毛づくろいばかりして": "excessive_grooming",
    # 2026-08 第9回精度スイープ: 実主訴20例の抽出ゼロ・誤抽出を是正
    # 急性緑内障・眼球突出（「目が赤い」の連用形と「大きく見える」形が欠落していた）
    "目が赤く": "redness_in_eyes",
    # 副詞挿入形（「片目が急に赤くて」が「目が赤く」に不一致だった — 2026-09 第22回）
    "目が急に赤": "redness_in_eyes",
    "片目が赤": "redness_in_eyes",
    "目が充血": "redness_in_eyes",
    "目が大きく見える": "enlarged_eye",
    # 心不全の運動不耐・チアノーゼ（飼い主表現）—「すぐ疲れる」は既存キー
    "疲れやすい": "exercise_intolerance",
    "舌が紫": "cyanosis",
    "舌が青い": "cyanosis",
    "歯茎が紫": "cyanosis",
    # 2026-09 第22回精度スイープ: 鳥の急性翼障害（骨折の代表的主訴）が抽出ゼロだった
    # 逆くしゃみの飼い主表現（「しゃっくりのような呼吸」「ブタのような音」）
    "しゃっくりのような呼吸": "reverse_sneezing",
    "ブタのような音": "reverse_sneezing",
    "豚のような音": "reverse_sneezing",
    "飛べなくなっ": "inability_to_fly",
    "飛べない": "inability_to_fly",
    "翼が下がっ": "wing_droop",
    "羽が下がっ": "wing_droop",
    "翼が垂れ": "wing_droop",
    "羽が垂れ": "wing_droop",
    # 頸部痛（IVDD頸部型の古典的主訴: 疼痛性啼鳴＋頸部保持）
    "キャンと鳴": "pain",
    "首を動かさない": "neck_stiffness",
    "首を触ると痛がる": "neck_stiffness",
    # 鳥の緑色便（ビリベルジン尿 — 肝疾患・オウム病の古典的所見）
    "便が緑": "diarrhea_green",
    "緑色の便": "diarrhea_green",
    "緑色の下痢": "diarrhea_green",
    # セキセイの呼吸器（副鼻腔炎・気嚢炎の飼い主表現）
    "呼吸のたびに音": "wheezing",
    "呼吸するたびに音": "wheezing",
    "呼吸音がする": "wheezing",
    "鼻の周りが汚れ": "nasal_discharge",
    # 爬虫類肺炎（かな表記「あけて」と鼻腔泡沫）
    "口をあけて呼吸": "open_mouth_breathing",
    "口をあけたまま": "open_mouth_breathing",
    "鼻から泡": "nasal_discharge",
    # チンチラ白癬（て形 — 「毛が円形に抜ける」の辞書形のみ収載だった）
    "毛が円形に抜けてる": "circular_hair_loss",
    # クイック入力ボタン新設分（リクガメ・ヘビ・両生類・デグー・フクロモモンガ）
    "甲羅に傷": "shell_lesions",
    "ダニがついてる": "visible_mites",
    "ダニが見える": "visible_mites",
    # ヘビダニ・外部寄生虫の「動く点」表現（鱗の間の赤い点々 = Ophionyssus）
    "点々が動い": "visible_mites",
    "赤い点々が動": "visible_mites",
    "黒い点々が動": "visible_mites",
    "小さな虫が動い": "visible_mites",
    "皮膚に白いもの": "white_patches_skin",
    "尻尾の皮がむけた": "tail_injury",
    "しっぽの皮がむけた": "tail_injury",
    "自分を噛んでしまう": "self_mutilation",
    "自分を噛んでる": "self_mutilation",
    # --- 2026-08 第10回精度スイープ: 実主訴の抽出ゼロを是正 ---
    # 泌尿器（ポラキウリア連用形・猫の尿閉サイン）
    "おしっこの回数が多く": "frequent_urination",
    "トイレの回数が多い": "frequent_urination",
    "おしっこが少ししか出ない": "straining_to_urinate",
    "砂が濡れていない": "decreased_urination",
    "鳴きながらいきむ": "straining_to_urinate",
    # GDV（膨らんで形・吐こうとしても形）
    "お腹が膨らんで": "bloating",
    "お腹がふくらんで": "bloating",
    "吐こうとしても吐けない": "unproductive_retching",
    "吐こうとするが吐けない": "unproductive_retching",
    # 喉頭麻痺（GOLPP: 誤嚥性むせ＋声の変化）
    "むせる": "coughing",
    "むせている": "coughing",
    "声がかすれる": "voice_change",
    "声がかすれて": "voice_change",
    "声が変わった": "voice_change",
    "鳴き声がかすれる": "voice_change",
    # 消化器（ボルボリグミ＋草食べ＝悪心プロキシ）
    "お腹がキュルキュル": "stomach_gurgling",
    "お腹がゴロゴロ鳴": "stomach_gurgling",
    "草を食べたがる": "nausea",
    "草ばかり食べる": "nausea",
    # 眼（進行形「濁ってきた」）
    "目が白く濁ってきた": "cloudy_eye",
    "目が濁ってきた": "cloudy_eyes",
    # 鳥のテイルボビング（する形）と趾瘤症（て形・タコ表現）
    "尾が上下する": "tail_bobbing",
    "呼吸のたびに尾": "tail_bobbing",
    "足の裏が腫れて": "foot_sores",
    "タコのようになって": "foot_sores",
    # フェレット副腎（尾部脱毛の語順違い＋菲薄皮膚）
    "尻尾から毛が抜け": "hair_loss",
    "毛が尻尾から抜け": "hair_loss",
    "皮膚が薄い": "thinning_skin",
    "皮膚が薄く": "thinning_skin",
    # 猫ノトエドレス疥癬（耳介先端の痂皮）・カサカサのて形
    # （「耳にかさぶた」は既存キー(skin_lesions)を維持）
    "耳の先が黒く": "crusting",
    "耳の先が黒い": "crusting",
    "カサカサして": "dry_skin",
    # 犬の趾間皮膚炎・アトピー（足舐め＋趾間紅斑）
    "足を舐め": "excessive_licking",
    "足の裏を舐め": "excessive_licking",
    "舐め続ける": "excessive_licking",
    "舐め続け": "excessive_licking",
    # 指の間が赤い/赤く は 2026-09 第36回監査で paw_redness（部位特異ID）へ移行
    # ポラキウリア（1回量の減少 — 飼い主表現では主語が省略されがち）
    "少ししか出ない": "straining_to_urinate",
    # --- 2026-08 第11回精度スイープ ---
    # 条虫片節・回虫（「便に白い米粒のようなもの」= Dipylidium 片節の古典的主訴）
    "便に白い米粒": "worms_in_stool",
    "白い米粒のようなもの": "worms_in_stool",
    "米粒のようなものが動": "worms_in_stool",
    "便に虫": "worms_in_stool",
    "うんちに虫": "worms_in_stool",
    "便に白いひも": "worms_in_stool",
    "白いひものような虫": "worms_in_stool",
    "お尻に米粒": "worms_in_stool",
    # 産褥テタニー（子癇）の文脈フラグ — 産後・授乳中の震え/痙攣は低Ca血症を最優先鑑別に
    "産後": "postpartum_lactating",
    "出産後": "postpartum_lactating",
    "授乳中": "postpartum_lactating",
    # ハムスター頬袋インパクション（「膨らんだまま戻らない」は既存キーの間に語が挟まり不一致だった）
    "頬袋が膨らんだまま": "cheek_swelling",
    "頬袋が膨らんで": "cheek_swelling",
    # 嘴過長（くちばし形は beak_deformity 済み — 伸びすぎ形を補完）
    "くちばしが伸びすぎ": "overgrown_beak",
    # 疥癬ダニ症（Knemidokoptes/scaly face）— セキセイの代表的皮膚疾患。
    # 飼い主の定番表現「くちばしの周りにかさぶた」「白い粉をふいたよう」
    "くちばしの周りにかさぶた": "crusty_beak",
    "くちばしにかさぶた": "crusty_beak",
    "くちばしの付け根にかさぶた": "crusty_beak",
    "くちばしの周りが白く": "scaly_face",
    "白い粉をふいた": "scaly_face",
    "顔に白いかさぶた": "scaly_face",
    # 白内障・角膜混濁の連用形（「〜濁ってる/〜濁ってきた」のみでは途中形を取りこぼす）
    "目が白く濁って": "cloudy_eye",
    # ヘビ・スペクタクル残留（脱皮不全の眼所見）
    "脱皮した皮が目に残って": "retained_spectacle",
    "目に皮が残って": "retained_spectacle",
    "目の上に皮が残って": "retained_spectacle",
    "目の皮が脱皮できて": "retained_spectacle",
    # --- 2026-08 第13回精度スイープ ---
    # 吐出（未消化物の吐き戻し = 巨大食道症の定義的徴候。嘔吐との臨床的区別）
    "未消化のまま吐く": "regurgitation",
    "未消化のものを吐く": "regurgitation",
    "未消化物を吐く": "regurgitation",
    "食べてすぐ吐く": "regurgitation",
    "食べた後すぐに吐く": "regurgitation",
    "食べた直後に吐く": "regurgitation",
    # 褐色尿（ヘモグロビン尿/ビリルビン尿 — IMHA・バベシアの hallmark）
    "おしっこが茶色い": "dark_urine",
    "尿が茶色い": "dark_urine",
    "茶色い尿": "dark_urine",
    "コーラ色の尿": "dark_urine",
    "尿の色が濃い": "dark_urine",
    # 猫の不適切排泄（高齢猫の頻出主訴 — CKD/FIC/認知機能低下の鑑別入口）
    "粗相する": "inappropriate_urination",
    "粗相をする": "inappropriate_urination",
    "トイレ以外で排尿": "inappropriate_urination",
    "トイレ以外でおしっこ": "inappropriate_urination",
    "トイレ以外の場所で粗相": "inappropriate_urination",
    "トイレを失敗": "inappropriate_urination",
    # 猫の口をくちゃくちゃ（歯痛・FORL・口内炎の owner-reported 徴候）
    "口をくちゃくちゃ": "jaw_chattering",
    "口をクチャクチャ": "jaw_chattering",
    # 頻呼吸の「速い」表記（従来は「早い」のみ収載で取りこぼし）
    "呼吸が速い": "rapid_breathing",
    "呼吸が速く": "rapid_breathing",
    # ウサギ流涎のかな表記（「顎が濡れ」のみ収載であごが取りこぼし）
    "あごが濡れている": "wet_chin",
    "あごが濡れてる": "wet_chin",
    "あごが濡れて": "wet_chin",
    # 眼球突出の「〜てきた」形
    "目が飛び出してきた": "eye_bulging",
    "目が飛び出てきた": "eye_bulging",
    # 斜頸（「片方に」が間に挟まると既存キー「首が傾いて」に不一致だった）
    "首が片方に傾い": "head_tilt",
    "頭が片方に傾い": "head_tilt",
    # 鳥の握力低下・脚力低下（止まり木につかまれない）
    "止まり木を握れない": "inability_to_perch",
    "止まり木につかまれない": "inability_to_perch",
    "脚に力が入らない": "leg_weakness",
    "足に力が入らない": "leg_weakness",
    "脚の力が抜け": "leg_weakness",
    "足の力が抜け": "leg_weakness",
    # フェレット・インスリノーマ発作様エピソード（後弓反張・強直）
    "足を伸ばして硬直": "seizures",
    "体をそらせて硬直": "seizures",
    # 魚の鰓呼吸促迫（「エラの動きが速い」は既存キー — 鰓/えら表記を補完）
    "鰓の動きが速い": "rapid_gill_movement",
    "えらの動きが速い": "rapid_gill_movement",
    # ヘビ・スケールロット（腹側鱗の発赤）
    "お腹のうろこが赤い": "skin_redness",
    "お腹の鱗が赤い": "skin_redness",
    "腹側の鱗が赤い": "skin_redness",
    # --- 2026-08 Round 13 ---
    # 黄疸: 「白目が黄色い」だけでは「白目と歯茎が黄色い」等の複合表現を取りこぼす
    "歯茎が黄色い": "jaundice",
    "目が黄色い": "jaundice",
    "皮膚が黄色い": "jaundice",
    # 頻呼吸: 「息が速い」表記（呼吸が速い/速く は上のブロックで収載済み）
    "息が速い": "rapid_breathing",
    # フェレット低血糖の古典的所見（口を前足で掻く）— 最長一致で「掻く」→itching に勝つ
    "口を前足で掻く": "pawing_at_mouth",
    "口を前足でかく": "pawing_at_mouth",
    "口を前足で掻いて": "pawing_at_mouth",
    "口を掻く": "pawing_at_mouth",
    "口を掻いて": "pawing_at_mouth",
    "口を気にして掻く": "pawing_at_mouth",
    # 流涎泡沫（発作中の「泡吹いてる」→seizures とは別に、意識下の泡沫流涎）
    "泡を吹く": "drooling",
    "泡を吹いて": "drooling",
    # チンチラ熱中症の耳充血（「耳が赤い」のみでは連用形を取りこぼす）
    "耳が赤く": "red_ears",
    # 雄犬の女性化（セルトリ細胞腫）・乳腺腫瘍: 乳首/乳頭表現が未収載だった
    "乳首が腫れ": "mammary_swelling",
    # 「首が腫れて」（リンパ節）の部分一致に負けないよう同長以上で登録（第78弾）
    "乳首が腫れて": "mammary_swelling",
    "乳首がはれ": "mammary_swelling",
    "足首が腫れ": "swollen_joints",
    "手首が腫れ": "swollen_joints",
    "足首が腫れて": "swollen_joints",
    "手首が腫れて": "swollen_joints",
    "乳首が大きく": "mammary_swelling",
    "乳頭が腫れ": "mammary_swelling",
    "乳腺が腫れ": "mammary_swelling",
    "乳房にしこり": "mammary_swelling",
    "乳腺にしこり": "mammary_swelling",
    # 7文字形: 同長タイの「しこりがある」より長くして最長一致で確実に勝つ
    "乳房にしこりが": "mammary_swelling",
    "乳腺にしこりが": "mammary_swelling",
    "乳房のしこり": "mammary_swelling",
    "乳腺のしこり": "mammary_swelling",
    # --- 2026-08 第14回精度スイープ ---
    # 多飲の連用形（「水をたくさん飲んで」はmainの並行第29弾が独立に追加済みの
    # ため再定義しない: ruff F601。「水をよく飲んで」形のみ本セッションで補完）
    "水をよく飲んで": "excessive_thirst",
    # 「お腹だけ膨れてきた」（クッシングのポットベリー — 「お腹が膨れ」系は
    # 収載済みだが助詞「だけ」で不一致だった）
    "お腹だけ膨れ": "bloating",
    # 眼球突出の連用形（「目が飛び出してきた」のみで「〜てきて」を取りこぼし）
    "目が飛び出してきて": "eye_bulging",
    # 色素尿の別表現（「おしっこが茶色い」「尿の色が濃い」に加え「おしっこの
    # 色が濃い」形 — 尿の色が濃い は既収載のため再定義しない: ruff F601）
    "おしっこの色が濃い": "dark_urine",
    # 口腔内腫瘤（従来は「できものがある」→lumps_and_bumps に消費され、
    # 口腔特異的な鑑別（口腔内腫瘍・マウスロット）に到達しなかった）
    "口の中にできもの": "oral_mass",
    "口の中にしこり": "oral_mass",
    "口の中に腫瘤": "oral_mass",
    "歯茎にできもの": "oral_mass",
    "歯ぐきにできもの": "oral_mass",
    # 鳥の疥癬（クヌドコプテス）: 脚の痂皮性病変の口語が皆無だった
    "脚に白いかさぶた": "crusty_lesions_on_legs",
    "足に白いかさぶた": "crusty_lesions_on_legs",
    "脚がガサガサ": "crusty_lesions_on_legs",
    "足がガサガサ": "crusty_lesions_on_legs",
    "脚にかさぶた": "crusty_lesions_on_legs",
    # --- 2026-08 精度スイープ第14弾: 辞書形・連用形・語順ゆれの取りこぼし ---
    # 「関節が腫れてる/腫れて」のみ収載で辞書形「関節が腫れる」が欠落
    # （モルモット壊血病の教科書的主訴が抽出不能だった）
    "関節が腫れる": "swollen_joints",
    # 血便の口語: 「うんちに血」はあるが「便に血」系が欠落
    "便に血が混じ": "blood_in_stool",
    "便に血": "blood_in_stool",
    "お尻から血": "blood_in_stool",
    # 鳥の気嚢炎・呼吸器疾患: クリック音の擬音語（「呼吸のたびに音」では
    # 「呼吸のたびにプチプチ音」を取りこぼす）
    "プチプチ音": "clicking_breathing_sounds",
    "プツプツ音": "clicking_breathing_sounds",
    # 爬虫類マウスロット: 「口の中にチーズ状」のみで「チーズ状のもの」
    # 「口の中が赤く（連用形）」が欠落
    "チーズ状のもの": "stomatitis",  # 2026-09 第25弾: 乾酪様滲出物=マウスロット実体へ是正
    "口の中が赤く": "stomatitis",
    # 代謝性骨疾患（フクロモモンガNSHP等）: 「骨が柔らかい」のみで
    # 「骨が弱い/もろい」が欠落
    "骨が弱い": "soft_bones",
    "骨がもろい": "soft_bones",
    # サワークロップ（そのうカンジダ・そのう炎）の定義的主訴
    "そのうから酸っぱい": "sour_crop_odor",
    "そのうが酸っぱい": "sour_crop_odor",
    "酸っぱい臭い": "sour_crop_odor",
    "酸っぱいにおい": "sour_crop_odor",
    # 犬の整形外科主訴: 「階段を上れない」「後ろ足が震える」が抽出不能で
    # てんかん/甲状腺が上位だった（変形性関節症の代表的主訴）
    "階段を上れない": "stiffness",
    "階段を嫌がる": "stiffness",
    "階段を上りたがらない": "stiffness",
    # 「足が震え」→tremors より長い最長一致で後肢弱化に正しく解決
    "後ろ足が震える": "hind_leg_weakness",
    "後ろ足が震え": "hind_leg_weakness",
    "後肢が震え": "hind_leg_weakness",
    # --- 2026-08 Round 15 sweep ---
    # いびき/睡眠時呼吸音（短頭種気道症候群の代表的主訴。「ガーガー」は
    # 気管虚脱のガチョウ様咳として coughing を維持）
    "いびき": "snoring",
    # 運動不耐・暑熱不耐（BOAS/心疾患の owner-reported 表現）
    "すぐばてる": "exercise_intolerance",
    "暑さに弱い": "exercise_intolerance",
    # 急性後肢不全（IVDD/FCE/ATE/脊椎骨折）: 「立たなくなった」変化形が
    # 既存キー「後ろ足が立たない」に部分一致せず抽出ゼロだった
    "後ろ足が立たなく": "hind_limb_paralysis",
    "後ろ足で立てなく": "hind_limb_paralysis",
    "後ろ足で立てない": "hind_limb_paralysis",
    # て形（「後ろ足を引きずって立てない」— ウサギ脊椎損傷等の複合主訴）
    "後ろ足を引きずって": "hind_limb_weakness",
    # 白猫の耳介先端SCC（日光性皮膚炎→扁平上皮癌の定義的主訴）
    "耳の先にかさぶた": "ear_tip_lesions",
    "かさぶたができて治らない": "non_healing_wound",
    "かさぶたが治らない": "non_healing_wound",
    "治らないかさぶた": "non_healing_wound",
    # 瞳孔不同・散瞳（高血圧性網膜症・網膜剥離・神経疾患の owner 主訴）
    "瞳孔の大きさが違う": "dilated_pupils",
    "片方の瞳孔": "dilated_pupils",
    "瞳孔が開いた": "dilated_pupils",
    "瞳孔が大きい": "dilated_pupils",
    # 爬虫類MBDのラバージョー（かな表記・ぶよぶよ表現が未収載だった）
    "あごが柔らか": "jaw_softening",
    "あごがぶよぶよ": "jaw_softening",
    "顎がぶよぶよ": "jaw_softening",
    # 腹部膨満の強調形（「お腹パンパン」は収載済みだが助詞「が」入りが欠落。
    # 11文字形は「パンパンに膨れている」→edema の自動展開キーより長くして
    # 最長一致で腹部文脈を確実に勝たせる）
    "お腹がパンパン": "bloating",
    "お腹がパンパンに膨れて": "bloating",
    # 吐出の動詞形（ヘビのクリプトスポリジウム症・食後吐き戻しの定義的主訴）
    "吐き戻す": "regurgitation",
    # --- 2026-09 第18回精度スイープ ---
    # 便中虫体の「ひも状」表現（条虫片節・回虫 — 「白い米粒」「白いひも」系は
    # 収載済みだが「ひも状の（白い）虫」が欠落し抽出ゼロだった）
    "ひも状の虫": "worms_in_stool",
    "ひも状の白い虫": "worms_in_stool",
    "便に白い虫": "worms_in_stool",
    "うんちに白い虫": "worms_in_stool",
    # 体表腫瘤の「腫れもの」表現（「できもの」は収載済み）
    "腫れもの": "lumps_and_bumps",
    # 多発性のイボ状腫瘤（若齢=パピローマ / 高齢=脂腺腫 — Muller & Kirk 7th。
    # カタカナ「イボのような」は round-24 のハムスター腫瘤キーとして収載済み）
    "いぼのような": "wart_like_growths",
    "いぼがたくさん": "wart_like_growths",
    "イボがたくさん": "wart_like_growths",
    "いぼが増え": "wart_like_growths",
    "イボが増え": "wart_like_growths",
    "腫れ物": "lumps_and_bumps",
    # 鳥の卵詰まり: 産卵後にケージ底でうずくまる・力む（うずくまり系は
    # hunched_posture に解決し、鳥では ID_SYNONYMS でケージ底着座へフォールバック）
    "ケージの底でうずくまる": "sitting_on_cage_floor",
    "ケージの底にいる": "sitting_on_cage_floor",
    "うずくまる": "hunched_posture",
    "力んで": "straining",
    # フクロモモンガの常同行動・自咬（尾の自咬は tail_chewing 直接解決）
    "自分の尾を噛む": "tail_chewing",
    "尻尾を噛む": "tail_chewing",
    "しっぽを噛む": "tail_chewing",
    "尾を噛んで": "tail_chewing",
    "回転する動き": "circling",
    "同じ動きを繰り返す": "circling",
    # 犬の尾追い（常同障害の定義的主訴 — Overall 2013; Moon-Fanelli 2011）
    "しっぽを追いかけ": "tail_chasing",
    "尻尾を追いかけ": "tail_chasing",
    "自分の尾を追いかけ": "tail_chasing",
    "尾追い": "tail_chasing",
    # --- 2026-08 第14回スイープ: 連用形・語順ゆれの取りこぼし修正 ---
    # 多飲多尿・多食（「水をたくさん飲む」辞書形のみで「飲んで」連用形が欠落）
    "おしっこの量が多い": "excessive_urination",
    "食欲はあるのに痩せ": "increased_appetite",
    # 変形性関節症の飼い主報告（階段回避は犬OAの古典的主訴 — Ettinger 8th）
    "階段を登らな": "stiffness",
    "階段を上がらな": "stiffness",
    "階段を嫌が": "stiffness",
    "散歩を嫌がって": "exercise_intolerance",
    "足が硬い": "stiffness",
    # 急性アレルギー反応（蕁麻疹・血管性浮腫）— ワクチン/虫刺され後の頻出救急主訴
    "じんましん": "hives",
    "蕁麻疹": "hives",
    # 猫ATE救急: 「急に後ろ足が動かなくなった」完全形のみで連用形「〜なって」が欠落
    "後ろ足が動かなくな": "hind_limb_paralysis",
    "大声で鳴": "vocalization_changes",
    # ハリネズミWHS: 「後ろ足のふらつき」のみで「後ろ足がふらついて」形が欠落
    "後ろ足がふらつ": "hind_leg_weakness",
    "震える": "tremors",
    # フクロモモンガ自咬: 「自分を噛んでしまう」のみで部位介在形が欠落
    "自分のお腹を噛": "self_mutilation",
    "自分の体を噛": "self_mutilation",
    "そのうが膨らん": "crop_distension",
    # 鳥そのう疾患: 連用形「そのうが膨らんで」/ 毛引きの語順ゆれ「羽を自分で抜く」
    "羽を自分で抜": "feather_plucking",
    "皮膚が見えて": "feather_loss",
    # --- 2026-09 Round 19 ---
    # 失神・虚脱: 「倒れた」のみで連用形「倒れて」と「意識を失った」が欠落
    # （散歩中の失神は僧帽弁閉鎖不全症/不整脈の代表的主訴 — Ettinger 8th ed）
    "倒れて": "collapse",
    "意識を失っ": "collapse",
    "意識がなくなっ": "collapse",
    "気を失っ": "collapse",
    # GDV: 「お腹がパンパンに膨れて」に副詞（突然/急に）が挟まると
    # 「パンパンに膨れて」→edema の最長一致に負けて腹部文脈が消えていた
    "お腹が突然パンパン": "bloating",
    "お腹が急にパンパン": "bloating",
    # 慢性アトピーの苔癬化・色素沈着（掻きむしる/黒ずみ/ゴワゴワが全て未収載だった）
    "掻きむしっ": "itching",
    "かきむしっ": "itching",
    "皮膚が黒ずん": "skin_thickening",
    "皮膚がゴワゴワ": "skin_thickening",
    "皮膚が厚く": "skin_thickening",
    # 多飲の飼い主表現: 「水をよく飲む/たくさん飲んで」のみで「量が増えた」形が欠落
    "水を飲む量が増え": "excessive_thirst",
    "飲水量が増え": "excessive_thirst",
    # 被毛粗剛（慢性疾患の非特異的サイン: CKD/甲状腺/寄生虫）
    "毛づやが悪": "poor_coat",
    "毛艶が悪": "poor_coat",
    "毛並みが悪": "poor_coat",
    # 前庭疾患: 「首が傾いて」のみで「頭が傾いて」「目が回って」が欠落
    "頭が傾い": "head_tilt",
    "目が回っ": "nystagmus",
    "グルグル回る": "circling",
    "グルグル回っ": "circling",
    "ぐるぐる回っ": "circling",
    # カメの甲羅軟化（MBD）: 「甲羅がやわらかい」（かな）のみで漢字形と「凹む」が欠落
    "甲羅が柔らか": "soft_shell",
    "甲羅が凹": "shell_deformity",
    "甲羅がへこ": "shell_deformity",
    # 腹腔内腫瘤の触知（フェレット・リンパ腫等）と体重減少の連用形
    "痩せてきて": "weight_loss",
    "お腹にしこり": "abdominal_masses",
    "お腹を触るとしこり": "abdominal_masses",
    "お腹の中にしこり": "abdominal_masses",
    # 鳥の水様便（「便が緑/水っぽいうんち」のみで「便が水っぽい」形が欠落）
    "便が水っぽ": "diarrhea",
    "水っぽい便": "diarrhea",
    # --- 2026-09 第23弾スイープ ---
    # 犬膵炎の祈りのポーズ主訴: 「お腹を触ると痛がる」のみで「お腹が痛そう」形が欠落
    "お腹が痛そう": "abdominal_pain",
    "おなかが痛そう": "abdominal_pain",
    "お腹を痛そうに": "abdominal_pain",
    # 心疾患の運動不耐性: 「疲れやすい/すぐ疲れる」のみで連用形「すぐ疲れて」が欠落
    "すぐ疲れ": "exercise_intolerance",
    # 趾間皮膚炎/アトピーの足先咬み（掻痒行動）
    "足先を噛": "itching",
    "足の先を噛": "itching",
    "足先をかじ": "itching",
    # チンチラ毛噛み（バーバリング）: 疾患名は収載済みなのに飼い主表現が皆無だった
    "毛をかじ": "fur_chewing",
    "自分の毛を噛": "fur_chewing",
    "毛が短くなっ": "patchy_short_fur",
    # 爬虫類肺炎の開口呼吸: 「口を開けて呼吸」のみで語順逆転形が欠落
    "呼吸のたびに口を開": "open_mouth_breathing",
    "口を開けたまま呼吸": "open_mouth_breathing",
    # --- 2026-09 第24弾スイープ ---
    # 血尿の口語形（「尿が赤い」「おしっこに血」のみで「おしっこが赤い」系が欠落 —
    # 血尿+頻尿の膀胱炎/尿石症主訴が多飲多尿疾患に誤誘導されていた）
    "おしっこが赤": "blood_in_urine",
    "おしっこの色が赤": "blood_in_urine",
    # 眼瞼痙攣（目が開かない）: 既存「目が開かない」→eye_swelling は温存しつつ、
    # 「開かなくなった」変化形は羞明/疼痛の squinting に解決（猫の角膜潰瘍/FHV-1）
    "目が開かなく": "squinting",
    "片目が開かな": "squinting",
    "目が開けられない": "squinting",
    # 眼球突出の素の連用形（「〜してる/〜した/〜してきた」のみで「〜して」が欠落）
    "目が飛び出して": "eye_bulging",
    # 趾間皮膚炎の肉球表現（肉球の間が赤 は第36回監査で paw_redness へ移行）
    "肉球の間が湿っ": "itching",
    "肉球を舐め": "excessive_licking",
    # マウスロット/MBDの開口不能（「口が閉じない」のみで「閉まらない」形が欠落）
    "口が閉まらな": "mouth_lesions",
    # ハムスター等の皮膚腫瘤の口語（「黒いイボのようなもの」が抽出ゼロだった）
    "イボのような": "wart_like_growths",
    # 鳥の慢性産卵症候群（発情過多）: 疾患は収載済みなのに飼い主表現が皆無だった
    "産卵が止まらない": "excessive_egg_laying",
    "産卵が続い": "excessive_egg_laying",
    "卵を産み続け": "excessive_egg_laying",
    # 発情持続（フェレット高エストロジェン血症 / 鳥の慢性発情はチェーンで解決）
    "発情が続い": "prolonged_estrus",
    "発情が止まらない": "prolonged_estrus",
    # チンチラ流涙/歯科疾患の顔こすり主訴
    "目が濡れ": "eye_discharge",
    "顔をこす": "pawing_at_face",
    # 鳥趾瘤症（バンブルフット）の趾表現（「足の裏が赤い」のみで趾が欠落）
    "足の指が赤く腫れ": "foot_sores",
    "足の指が腫れ": "foot_sores",
    # --- 2026-09 第26弾 ---
    # 食餌性中毒の摂取文脈（レガシー犬DBに中毒エントリ新設 — 摂取の申告自体が
    # 決定的な診断情報。postpartum_lactating と同型の文脈フラグ）
    "玉ねぎを食べ": "onion_ingestion",
    "たまねぎを食べ": "onion_ingestion",
    "タマネギを食べ": "onion_ingestion",
    "ネギを食べ": "onion_ingestion",
    "ねぎを食べ": "onion_ingestion",
    "ニラを食べ": "onion_ingestion",
    "ニンニクを食べ": "onion_ingestion",
    "玉ねぎ入り": "onion_ingestion",
    "ネギ入り": "onion_ingestion",
    "チョコレートを食べ": "chocolate_ingestion",
    "チョコを食べ": "chocolate_ingestion",
    "チョコを盗み食い": "chocolate_ingestion",
    # --- 2026-09 Round 27 ---
    # ブドウ・レーズン摂取（犬の特発性AKI — onion/chocolate と同じ摂取文脈フラグ。
    # 従来は「ぶどうを食べてしまった 嘔吐」が急性胃腸炎1位で中毒が候補に出なかった）
    # 2026-10 audit round 49: xylitol ingestion + residual GDV/tail-bob/
    # anhidrosis gaps
    "散歩に行きたがらな": "exercise_intolerance",
    "散歩に行きたがらず": "exercise_intolerance",
    "散歩に行きたくな": "exercise_intolerance",
    "キシリトール": "xylitol_ingestion",
    "シュガーレスガム": "xylitol_ingestion",
    "ガムを食べ": "xylitol_ingestion",
    "吐こうとしても何も出な": "unproductive_retching",
    "吐こうとしても出な": "unproductive_retching",
    "吐こうとするが何も出な": "unproductive_retching",
    "尾を振って呼吸": "tail_bobbing",
    "尾を上下に振": "tail_bobbing",
    "尻尾を振って呼吸": "tail_bobbing",
    "ぶどうを食べ": "grape_ingestion",
    "ブドウを食べ": "grape_ingestion",
    "葡萄を食べ": "grape_ingestion",
    "レーズンを食べ": "grape_ingestion",
    "干しぶどうを食べ": "grape_ingestion",
    "干しブドウを食べ": "grape_ingestion",
    "レーズンパンを食べ": "grape_ingestion",
    # 猫の蹠行姿勢（かかと歩行）= 糖尿病性神経障害のpathognomonic
    # （cat語彙に plantigrade_stance は実在するのに飼い主表現が皆無だった）
    "かかとをつけて歩": "plantigrade_stance",
    "かかとを地面につけ": "plantigrade_stance",
    "かかとで歩": "plantigrade_stance",
    "ぺたぺた歩": "plantigrade_stance",
    # 高齢猫の毛づくろい低下（「毛づやが悪い」のみでグルーミング低下形が欠落）
    "毛づくろいをしなくな": "poor_coat",
    "毛づくろいしなくな": "poor_coat",
    "毛がボサボサ": "poor_coat",
    "毛並みがボサボサ": "poor_coat",
    # 足裏を気にする舐め行動（「足の裏を舐め」のみで「気にして」介在形が欠落）
    "足の裏を気にし": "excessive_licking",
    "足を気にして舐め": "excessive_licking",
    # 出血斑（両生類レッドレッグ・点状出血の飼い主表現）
    # --- 2026-10 第69弾 ---
    "何度もおしっこ": "frequent_urination",
    "ふらふらと歩": "ataxia",
    "よろよろ歩": "ataxia",
    "よろよろと歩": "ataxia",
    "後ろ足の筋肉が落ち": "muscle_wasting",
    "筋肉が落ち": "muscle_wasting",
    "おしっこが出にくそう": "straining_to_urinate",
    "おしっこが出にく": "straining_to_urinate",
    "尿が出にく": "straining_to_urinate",
    "足を挙げて": "lameness_or_limping",
    "足を挙げたまま": "lameness_or_limping",
    "目の表面が白": "corneal_cloudiness",
    "黒目が白": "cloudy_eye",
    "乳腺のあたりにしこり": "mammary_swelling",
    "乳首のあたりにしこり": "mammary_swelling",
    "乳首の近くにしこり": "mammary_swelling",
    "赤い点々": "petechiae",
    "赤い点が": "petechiae",
    "紫色のあざ": "petechiae",
    "内出血のあざ": "petechiae",
    "あざができ": "petechiae",
    "歯茎に赤い点": "petechiae",
    "首を触ると悲鳴": "neck_pain",
    "首を触るとキャン": "neck_pain",
    "頭を下げたまま": "neck_pain",
    "未消化のまま": "regurgitation",
    "食べたものを戻": "regurgitation",
    "食べた物を戻": "regurgitation",
    "頬が片方だけ腫れ": "cheek_swelling",
    "頬が腫れ": "cheek_swelling",
    "ほっぺが腫れ": "cheek_swelling",
    "まだらに抜け": "hair_loss",
    "止まり木にとまれな": "inability_to_perch",
    "止まり木に乗れな": "inability_to_perch",
    "前足の内側が汚れ": "nasal_discharge",
    "前足が鼻水で汚れ": "nasal_discharge",
    "出血斑": "petechiae",
    "皮膚に赤い斑点": "petechiae",
    # --- 2026-09 Round 26 ---
    # 犬IVDD（胸腰部）の代表的主訴「背中を痛がる・抱き上げると鳴く」が抽出不能だった
    # （馬パスは EQUINE_SYMPTOM_ALIASES の body_back_pain が優先されるため不変）
    "背中を痛が": "back_pain",
    "背中を触ると鳴": "back_pain",
    "抱き上げると鳴": "back_pain",
    "抱き上げると痛が": "back_pain",
    "抱くと鳴": "back_pain",
    "抱っこすると鳴": "back_pain",
    # 急性緑内障の角膜浮腫（「目が白く濁って」は副詞挿入「急に」で不一致だった）
    "急に白く濁っ": "cloudy_eye",
    "片目が白く": "cloudy_eye",
    "片目が濁っ": "cloudy_eye",
    # 腹囲膨満の「大きくなって」語幹形（なった/なってきた形のみ収載で て形が欠落）
    "お腹が大きくなっ": "bloating",
    # 「痛がる」の連用形（「痛がって（いる）」が終止形キーに不一致だった）
    "痛がって": "pain",
    # 斜頸の「かしげたまま」形（「首をかしげて」のみ収載で た形が欠落）→ 語幹キー
    "首をかしげ": "head_tilt",
    # ハムスター頬袋脱（「頬袋から何か飛び出している」が抽出ゼロだった）
    "頬袋から何か": "cheek_pouch_prolapse",
    "頬袋が飛び出": "cheek_pouch_prolapse",
    "頬袋から飛び出": "cheek_pouch_prolapse",
    # 爬虫類の開口呼吸「口をずっと開けている」（ずっと挿入形）
    "口をずっと開け": "open_mouth_breathing",
    # 「餌を食べずに」（ない形のみ収載で ず形が欠落）
    "餌を食べず": "loss_of_appetite",
    # 2026-10 第39回監査: クッシング三徴の飼い主表現（太ってきて・お腹が垂れて・
    # 毛が薄くなり）が語幹・連用形で既存キーに不一致だった
    "太ってき": "weight_gain",
    "体重が増え": "weight_gain",
    "お腹が垂れ": "bloating",
    "毛が薄くな": "hair_loss",
    # 歯科疼痛の飼い主観察（「口を開けるのを嫌がる」「食べるのが遅い」）
    "口を開けるのを嫌が": "difficulty_eating",
    "口を開けたがらな": "difficulty_eating",
    "食べるのが遅": "difficulty_eating",
    # 顔面神経麻痺の飼い主表現（顔の歪み・片側の垂れ・瞬目不能 — 2026-10 新設
    # facial_droop ID へ。犬レガシーは顔面神経麻痺/中耳炎・内耳炎に接続）
    "顔が歪ん": "facial_droop",
    "顔がゆがん": "facial_droop",
    "顔が曲がっ": "facial_droop",
    "顔の片側が垂れ": "facial_droop",
    "まばたきができな": "facial_droop",
    # チンチラ/デグー等の「便が小さい」（ウサギ用「糞が小さく」のみ収載だった）
    "便が小さ": "small_fecal_pellets",
    "便の数が減": "small_fecal_pellets",
    "糞の数が減": "small_fecal_pellets",
    # 受動的脱羽の語幹形（「羽が抜ける」のみで てきた/て形が欠落。行動学的な
    # 「羽を抜く」（毛引き）とは助詞で区別される）
    "羽が抜け": "hair_loss",
    # モルモット尿石症の排尿時発声（squealing_when_urinating が種語彙に実在）
    "おしっこのときにキーキー": "squealing_when_urinating",
    "おしっこのときに鳴": "squealing_when_urinating",
    "排尿時にキーキー": "squealing_when_urinating",
    # 尿への血液混入（「便に血が混じる」等の長いキーが常に優先されるため、
    # 裸の「血が混じる」は排尿文脈の残余フラグメントでのみ発火する）
    "血が混じ": "blood_in_urine",
    # --- 2026-09 Round 27 ---
    # 黄疸の連用形（「白目が黄色い」終止形のみで「白目が黄色くて」が欠落）
    "白目が黄色く": "jaundice",
    "目が黄色く": "jaundice",
    # 濃色尿の短縮形（「おしっこの色が濃い」のみで「おしっこが濃い」が欠落）
    "おしっこが濃い": "dark_urine",
    "尿が濃い": "dark_urine",
    # 歯周病の動揺歯（歯のぐらつき語彙が皆無で「歯がぐらぐら」が抽出ゼロだった。
    # loose_teeth はモルモット壊血病のネイティブID — 他種は ID_SYNONYMS で
    # tooth_loss/bad_breath 系へフォールバック）
    "歯がぐらぐら": "loose_teeth",
    "歯がグラグラ": "loose_teeth",
    "歯が抜けそう": "loose_teeth",
    "歯がゆれ": "loose_teeth",
    "歯が揺れ": "loose_teeth",
    # 口臭の連用形（「口が臭い」終止形のみで「口が臭くて」が欠落）
    "口が臭く": "bad_breath",
    # 瞳孔異常の表現バリアント（「片方の瞳孔だけ大きさが違う」のみ収載だった。
    # 「瞳孔が開いた」は既収載 — line 2236）
    "瞳が開いたまま": "dilated_pupils",
    "瞳の大きさが違": "dilated_pupils",
    "目の色が左右で違": "dilated_pupils",
    # 肉球損傷（パッド損傷の飼い主表現が皆無だった）
    "肉球がえぐれ": "foot_sores",
    "肉球が切れ": "foot_sores",
    "肉球から血": "foot_sores",
    "肉球に傷": "foot_sores",
    "足の裏を痛が": "foot_sores",
    # ハムスター等の活動量低下（回し車は齧歯類の代表的な活動指標）
    "回し車で走らなくなっ": "lethargy",
    "回し車を回さなくなっ": "lethargy",
    "回し車に乗らなくなっ": "lethargy",
    # ---------------------------------------------------------------
    # 2026-09 精度監査 第28弾
    # ---------------------------------------------------------------
    # 多飲の連用形（「水をよく飲む/飲んで」のみ収載で「飲み」を取りこぼし）
    "水をよく飲み": "excessive_thirst",
    # 猫の多尿の飼い主観察（トイレ砂の塊が大きい＝尿量増加の代表的な気づき）
    "トイレの砂の塊が大き": "excessive_urination",
    "砂の塊が大き": "excessive_urination",
    "おしっこの塊が大き": "excessive_urination",
    # ウサギの良性ポルフィリン色素尿はオレンジ〜赤色（赤系のみ収載だった）
    "おしっこがオレンジ": "red_urine",
    "尿がオレンジ": "red_urine",
    "おしっこの色がオレンジ": "red_urine",
    # ウサギ・モルモットの尿路スラッジ（白色泥状尿 = 炭酸Ca沈渣）
    "おしっこが白っぽ": "thick_white_urine",
    "尿が白っぽ": "thick_white_urine",
    "おしっこがドロドロ": "thick_white_urine",
    "ドロドロしたおしっこ": "thick_white_urine",
    "おしっこが白くにご": "thick_white_urine",
    "尿が白くにご": "thick_white_urine",
    "白い尿": "thick_white_urine",
    # ハムスター頬袋の語幹形（「腫れてる/腫れている」のみで「腫れて〜」を取りこぼし）
    "頬袋が腫れ": "cheek_swelling",
    # 開口性の努力呼吸（呼吸文脈を伴うパクパクは gaping — 鳥・爬虫類の呼吸窮迫。
    # 裸の「口をパクパク」→vomiting（そのう疾患の吐出動作）は維持し、
    # 呼吸語を含む長い形のみ最長一致で上書きする）
    "口をパクパクさせて呼吸": "open_mouth_breathing",
    "口を開けてパクパク": "open_mouth_breathing",
    # 腹部膨満の副詞挿入形（「お腹が膨らんで」に「大きく」が割り込むと不一致）
    "お腹が大きく膨らん": "bloating",
    # ヘビの腹側発赤（スケールロット）の連用形・体側一般形
    "鱗が赤く": "skin_redness",
    "うろこが赤く": "skin_redness",
    # 爬虫類ラバージョーの複合形（「あごが腫れて柔らかい」は既存の
    # 「あごが柔らか」語幹が非連続で不一致だった）
    "あごが腫れて柔らか": "jaw_softening",
    # カメの伸頸呼吸（チェロニアン肺炎の教科書的姿勢 — Mader 3rd ed）
    "首を伸ばして呼吸": "respiratory_distress",
    "首を伸ばして息": "respiratory_distress",
    # 骨折疑いの飼い主申告（観察可能な実体は跛行・負重不能）
    "骨が折れたかも": "limping",
    "骨が折れてるかも": "limping",
    "骨折したかも": "limping",
    "骨が折れた": "limping",
    # 毛でつながった便（ウサギ等の毛球・GIうっ滞の古典的な飼い主観察 —
    # Oglesbee, Blackwell's 5-Minute: Small Mammal）
    "便が毛でつながって": "small_fecal_pellets",
    "糞が毛でつながって": "small_fecal_pellets",
    "うんちが毛でつながって": "small_fecal_pellets",
    # 2026-09 第29回精度スイープ
    # レプトスピラ症の疫学的曝露フラグ（川・水たまり・田んぼの水 —
    # Sykes 2011 ACVIM consensus。legacy犬DBの新設エントリに接続）
    "川遊び": "stagnant_water_exposure",
    "川の水を飲": "stagnant_water_exposure",
    "水たまりの水": "stagnant_water_exposure",
    "池の水を飲": "stagnant_water_exposure",
    "田んぼの水": "stagnant_water_exposure",
    "用水路の水": "stagnant_water_exposure",
    # 逆くしゃみの「みたいな」変化形（「しゃっくりのような」のみ収載だった）
    "しゃっくりみたいな呼吸": "reverse_sneezing",
    # 挙上肢位（膝蓋骨脱臼・骨折の飼い主観察「足を上げたまま」）
    "足を上げたまま": "lameness_or_limping",
    # 黒色耳垢（耳ダニの古典的所見 — 「黒い耳垢」のみ収載で
    # 「耳の中が黒い垢だらけ」を取りこぼしていた）
    "耳の中が黒い": "ear_discharge",
    # ヘビの脱力（とぐろを巻けない＝立ち直り反射喪失・弛緩性筋緊張低下。
    # IBD/スターゲイジング等の神経筋疾患の hallmark — Mader 3rd ed。
    # snake は loss_of_righting_reflex をネイティブ保有、他種は
    # ID_SYNONYMS で weakness 系へ安全にフォールバック）
    "とぐろを巻かない": "loss_of_righting_reflex",
    "とぐろを巻けない": "loss_of_righting_reflex",
    "とぐろが巻けない": "loss_of_righting_reflex",
    "とぐろを巻かず": "loss_of_righting_reflex",
    "体がだらんとし": "loss_of_righting_reflex",
    "だらんとして": "loss_of_righting_reflex",
    # ---------------------------------------------------------------
    # 2026-09 精度監査 第30弾（丁寧語正規化と併せた体系スイープの残ミス）
    # ---------------------------------------------------------------
    # 跛行の促音便語幹（「足を引きずる」のみ収載で「引きずって/引きずっている」
    # を取りこぼし — 正規化後も 引きずっている は 引きずる に不一致）
    "足を引きずっ": "lameness_or_limping",
    "脚を引きずっ": "lameness_or_limping",
    "後ろ足を引きずっ": "hind_leg_weakness",
    # 空嘔吐の「吐きそう」系（GDVの定義的主訴 — 既存は「吐きたそうで」のみ）
    "吐きそうなのに吐けな": "unproductive_retching",
    "吐きそうで吐けな": "unproductive_retching",
    "吐こうとしても何も出": "unproductive_retching",
    # 起立不能の促音便語幹（「後ろ足が立たなく」は副詞挿入で不一致だった）
    "立たなくなっ": "hind_limb_paralysis",
    "立てなくなっ": "hind_limb_paralysis",
    # 爬虫類マウスロットの乾酪様滲出物（「チーズ状」のみ収載だった）
    "チーズのような": "stomatitis",
    "チーズみたいな": "stomatitis",
    # ウサギ等のハエウジ症（フライストライク — 会陰部の蛆は数時間単位の救急。
    # Oglesbee; Quesenberry & Carpenter 4th ed）
    "お尻に虫": "maggots_visible",
    "おしりに虫": "maggots_visible",
    "お尻にウジ": "maggots_visible",
    "ウジがわ": "maggots_visible",
    "うじ虫": "maggots_visible",
    "ウジ虫": "maggots_visible",
    "蛆": "maggots_visible",
    # 卵塞の「出かかっている」形（鳥・爬虫類の救急 — 既存は「卵が詰まって」のみ）
    "卵が出かかっ": "egg_binding",
    "卵が出かけ": "egg_binding",
    "卵が途中で止ま": "egg_binding",
    # ---------------------------------------------------------------
    # 2026-09 精度監査 第32弾
    # ---------------------------------------------------------------
    # 外耳炎の耳振り（「耳をパタパタ」= ear flapping の飼い主表現が皆無だった）
    "耳をパタパタ": "head_shaking",
    "耳をぱたぱた": "head_shaking",
    # 頭位傾斜の を格（「首が傾いて」のみ収載で「首を傾けて」が欠落）
    "首を傾け": "head_tilt",
    # 呼吸窮迫の汎用表現（「苦しそうにしている」— 既存は息/呼吸前置形のみ。
    # GDV・CHF等の distress 主訴の標準プロキシ）
    "苦しそうにし": "labored_breathing",
    # 犬猫の結晶尿・尿砂（飼い主は尿中のキラキラした沈殿として観察する。
    # 尿路結石症/膀胱炎ルーティングの proxy — 骨折疑い→limping と同型）
    "おしっこに砂": "blood_in_urine",
    "尿に砂": "blood_in_urine",
    "キラキラした砂": "blood_in_urine",
    # 皮膚の色素性病変（黒色斑の増加 — lentigo/メラノーマ/内分泌性色素沈着の
    # 皮膚科ddxへの proxy ルーティング）
    "皮膚に黒いシミ": "skin_lesions",
    "黒いシミが増え": "skin_lesions",
    # 摂食困難のバリアント（「食べにくそう」のみ収載で づら形・食べこぼしが欠落）
    "食べづら": "difficulty_eating",
    "食べこぼし": "difficulty_eating",
    "食べこぼす": "difficulty_eating",
    # 耳ダニの黒色耳垢（「耳の中が黒い垢だらけ」のみで カス形が欠落）
    "耳の中に黒いカス": "ear_discharge",
    "耳に黒いカス": "ear_discharge",
    # ソアホックの足裏脱毛（既存キーは発赤・腫脹形のみ）
    "足の裏の毛が抜け": "foot_sores",
    # 流涙・眼脂の連用形（「涙が出る」終止形のみで「涙がずっと出て」が不一致）
    "涙が出て": "eye_discharge",
    "目の下が濡れ": "eye_discharge",
    # ハムスター頬袋（「頬袋が〜」のみ収載で「ほっぺた」表記が欠落。
    # 「ほっぺたが片方だけずっと膨らんで」のような割り込み形は片方キーで捕捉）
    "ほっぺたが膨らん": "cheek_swelling",
    "ほっぺが膨らん": "cheek_swelling",
    "ほっぺたが腫れ": "cheek_swelling",
    "ほっぺたが片方": "cheek_swelling",
    "片方のほっぺ": "cheek_swelling",
    # 鳥の異常呼吸音（キュッキュッ — クリック音の擬音語バリアント）
    "キュッキュ": "clicking_breathing_sounds",
    "キューキュー": "clicking_breathing_sounds",
    # 鳥の嘴蒼白（貧血・慢性疾患の徴候 — parakeet はネイティブ、他種は
    # ID_SYNONYMS で pale_comb/anemia へフォールバック）
    "くちばしの色が薄": "pale_mucous_membranes",
    "嘴の色が薄": "pale_mucous_membranes",
    # ---------------------------------------------------------------
    # 2026-09 精度監査 第33弾
    # ---------------------------------------------------------------
    # 外耳炎の耳漏バリアント（「耳から茶色い液が飛び散る」「耳だれ」が皆無だった）
    "耳から茶色い液": "ear_discharge",
    "耳から液": "ear_discharge",
    "みみだれ": "ear_discharge",
    # 多飲の飼い主観察（「水入れの水がすぐなくなる」— 直接の飲水表現を使わない
    # 最も一般的な多飲の報告形。PU/PD スクリーニングの主要トリガー）
    "水がすぐなくな": "excessive_thirst",
    "水がすぐになくな": "excessive_thirst",
    # 多尿の量表現（既存は「おしっこの量が多い」のみで「増えた」形が欠落）
    "おしっこの量が増え": "excessive_urination",
    "尿の量が増え": "frequent_urination",
    # 歯科疼痛の片側咀嚼（chewing on one side — 犬猫歯科疾患の教科書的な
    # 飼い主観察。Niemiec, BSAVA Dental Manual）
    "片側だけで噛": "difficulty_eating",
    "片側で噛": "difficulty_eating",
    "片方の歯で噛": "difficulty_eating",
    # 四肢疼痛の部位付き形（「後ろ足を痛がって」— 馬は EQUINE_SYMPTOM_ALIASES
    # が先に解決。汎用種は lameness_or_limping → 種別跛行IDへフォールバック）
    "後ろ足を痛が": "lameness_or_limping",
    "前足を痛が": "lameness_or_limping",
    "足を痛が": "lameness_or_limping",
    # 触診介在形（「後ろ足を触ると痛がって」— 触ると が割り込むと
    # 「後ろ足を痛が」キーに不一致で抽出ゼロだった。2026-10 第39回監査）
    "後ろ足を触ると痛が": "lameness_or_limping",
    "前足を触ると痛が": "lameness_or_limping",
    "足を触ると痛が": "lameness_or_limping",
    # 蹠行姿勢のカタカナ表記（ひらがな「ぺたぺた歩」のみ収載だった）
    "ペタペタ歩": "plantigrade_stance",
    # うんち表記の排便停止（「便が出ない」ファミリーと同義 — ウサギGIうっ滞の
    # 最重要主訴。「うんちが出ておらず」は ておらず 正規化で ていない 形に到達）
    "うんちが出ていない": "constipation",
    "うんちが出てない": "constipation",
    "うんちが出なく": "constipation",
    # 鳥の多尿（便の周囲の水分増加 = 尿酸塩周囲の尿部分拡大。鳥はネイティブ
    # polyuria、他種は ID_SYNONYMS で frequent_urination 系へフォールバック）
    "便のまわりに水": "polyuria",
    "便の周りに水": "polyuria",
    "便のまわりが水っぽ": "polyuria",
    "便の周りが水っぽ": "polyuria",
    # 喉頭麻痺・気管虚脱の嚥下時むせ+嗄声（既存は「むせる」終止形と
    # 「声がかすれる」のみで、て形とガラガラ声の口語が欠落していた）
    "むせて": "coughing",
    "むせながら": "coughing",
    "声がガラガラ": "voice_change",
    "ガラガラ声": "voice_change",
    "声が変わっ": "voice_change",
    # 排尿困難の飼い主観察（stranguria — 滴下排尿・排尿時間延長。
    # ISCAID 2019 の下部尿路疾患主訴）
    "おしっこに時間がかか": "straining_to_urinate",
    "おしっこするときに時間がかか": "straining_to_urinate",
    "排尿に時間がかか": "straining_to_urinate",
    "ポタポタとしか出": "straining_to_urinate",
    "尿がポタポタ": "straining_to_urinate",
    "おしっこがポタポタ": "straining_to_urinate",
    # 空嘔吐の ず形・えずき（「吐こうとして吐けず」「えずく」— 既存は
    # 〜のに吐けない形のみ。cat毛球/GDVの共通主訴。キーは否定ガードが
    # 自己遮断しないよう な/ず まで含める — 吐きそうなのに吐けな と同型）
    "吐こうとして吐けな": "unproductive_retching",
    "吐こうとして吐けず": "unproductive_retching",
    "えずいて": "unproductive_retching",
    "えずく": "unproductive_retching",
    # 歯肉炎の発赤（bleeding_gums は猫語彙の歯肉炎マーカーID — 発赤は
    # 出血性歯肉炎の前段の同一病態としてプロキシ解決。骨折疑い→limping と同型）
    "歯茎が赤": "bleeding_gums",
    "歯ぐきが赤": "bleeding_gums",
    # 尿中の砂粒（結晶尿・尿砂 — 既存「おしっこに砂」の のようなもの 形）
    "砂のようなものが混ざ": "blood_in_urine",
    "砂のようなものが出": "blood_in_urine",
    # チンチラ熱中症の充血耳（真っ赤 強調形が欠落していた —
    # Quesenberry & Carpenter 4th ed）
    "耳が真っ赤": "red_ears",
    # 横臥（「横になったまま」= 起立不能・重度嗜眠の飼い主表現）
    "横になったまま": "lethargy",
    "横たわったまま": "lethargy",
    # 腹囲膨満の 膨れ 形（既存は「膨らん」形のみ: フェレット腹水・猫FIP等）
    "お腹が大きく膨れ": "bloating",
    "お腹がふくれ": "bloating",
    # 鳥の鼻孔周囲の汚れ（既存「鼻の周りが汚れ」に 穴 が割り込む形）
    "鼻の穴のまわりが汚れ": "nasal_discharge",
    "鼻の穴の周りが汚れ": "nasal_discharge",
    # ---------------------------------------------------------------
    # 2026-09 精度監査 第34弾
    # ---------------------------------------------------------------
    # 尿閉の「ほとんど出ない」形（既存「おしっこが出ない」に ほとんど が
    # 割り込む — ブロック猫の代表的主訴。キーに否定を含めることで
    # 否定ガードの自己遮断を回避する既存慣行に従う）
    "おしっこがほとんど出ない": "decreased_urination",
    "おしっこがほとんど出ていない": "decreased_urination",
    "おしっこがほとんど出てない": "decreased_urination",
    "尿がほとんど出ない": "decreased_urination",
    # 後肢脱力の ず形・足表記（既存は「後ろ足に力が入らない」のみ —
    # フェレット・インスリノーマの代表的主訴が ず形で不達だった）
    "後ろ足に力が入らず": "hind_limb_weakness",
    "後ろ足に力が入らなく": "hind_limb_weakness",
    "足に力が入らず": "leg_weakness",
    "脚に力が入らず": "leg_weakness",
    # デグー尾剥脱の語幹形（既存「尻尾の皮がむけた」は
    # 「むけてしまいました」形に不一致だった）
    "尻尾の皮がむけ": "tail_injury",
    "しっぽの皮がむけ": "tail_injury",
    "尾の皮がむけ": "tail_injury",
    # うずくまり姿勢の促音便語幹（既存「うずくまる/うずくまっている」は
    # 「うずくまっていて」形に不一致 — 自動て語幹展開は漢字必須ガードで
    # かな語幹を生成しないため手動キュレート）
    "うずくまっ": "hunched_posture",
    # 飲水拒否（adipsia — 急性腹症・重度全身疾患の随伴。食欲不振の
    # プロキシとして解決する: 骨が折れたかも→limping と同型の観察実体マップ）
    "水も飲まず": "loss_of_appetite",
    "水も飲まない": "loss_of_appetite",
    "水を飲まず": "loss_of_appetite",
    "水を飲まなくなっ": "loss_of_appetite",
    # 耳基部の掻痒（既存「耳を掻く」に 付け根 が割り込む形 — 猫耳ダニの
    # 代表的主訴）+ 耳ダニの黒色耳垢の「出ます」形
    "耳の付け根を掻": "ear_scratching",
    "耳の付け根をか": "ear_scratching",
    "黒いカスが出": "ear_discharge",
    # ウサギの盲腸便付着（uneaten cecotropes / sticky bottom — 最頻の
    # 飼い主相談の一つなのに付着表現が皆無だった。Harcourt-Brown;
    # 非保有種は ID_SYNONYMS で soft_stool/diarrhea へフォールバック）
    "お尻の周りに軟らかい便": "abnormal_cecotropes",
    "お尻の周りに柔らかい便": "abnormal_cecotropes",
    "お尻に軟らかい便": "abnormal_cecotropes",
    "軟らかい便がつ": "abnormal_cecotropes",
    "柔らかい便がつ": "abnormal_cecotropes",
    "盲腸便がつ": "abnormal_cecotropes",
    "盲腸便が残": "abnormal_cecotropes",
    # ヘビ・スペクタクル残留の位置修飾形（既存「脱皮した皮が目に残って」は
    # 「目のところだけ残って」形に不一致）
    "脱皮した皮が目": "retained_spectacle",
    # 白内障の「白目のあたり」形（飼い主は強膜と水晶体を区別しない —
    # 既存キーは全て「目が白く濁」直結形のみだった）
    "白目のあたりが白く": "cloudy_eye",
    "白目が白く濁": "cloudy_eye",
    "白目が濁っ": "cloudy_eye",
    "目のあたりが白く濁": "cloudy_eye",
    # 悪臭のある滲出液（リクガメ甲羅腐敗の定義的所見 — Mader 3rd ed。
    # foul_odor 非保有種は抽出段階で安全に脱落）
    "臭い液が出": "foul_odor",
    "悪臭のする液": "foul_odor",
    "悪臭のある液": "foul_odor",
    # ---- 2026-09 第36回監査 ----
    # GDVの空嘔吐「吐こうとするのに何も出ません」（のに接続形が全て欠落していた）
    "吐こうとするのに": "unproductive_retching",
    # 黄疸の「〜っぽい」形（白目が黄色っぽくて — っぽ 接尾形が欠落）
    "白目が黄色っぽ": "jaundice",
    "目が黄色っぽ": "jaundice",
    # ブロック猫の教科書的な飼い主誤認シナリオ「トイレで長い時間いきんでいる」
    # （飼い主は便秘と思い込むが、猫のトイレ内怒責は尿道閉塞 until proven
    # otherwise — ISFM/AAFP。constipation との鑑別は _SYN ブリッジと
    # パトグノモニック・ペアが担う）
    "トイレでいきん": "straining_to_urinate",
    "長い時間いきん": "straining_to_urinate",
    "鳴き続け": "vocalization_changes",
    # 口腔痛の行動表現（口を開けるときに痛がる・食事を途中でやめる —
    # FCGS/歯周病/歯の吸収病変の代表的主訴。Niemiec, BSAVA Dental Manual）
    "口を開けると痛": "difficulty_eating",
    "口を開けるときに痛": "difficulty_eating",
    "ご飯を途中でやめ": "difficulty_eating",
    "食べるのを途中でやめ": "difficulty_eating",
    # ウサギ・チンチラ流涎の「あごの下」部位形（あごが濡れ のみ収載だった。
    # いつも挿入形は _ADVERB_STRIP が正規化）
    "あごの下が濡れ": "wet_chin",
    # 鳥の止まり木落下のて形（落ちる/落ちた のみで「落ちて」が不一致だった）
    "止まり木から落ち": "falling_off_perch",
    # 犬の趾間皮膚炎・趾間フルンクローシス（肉球・指間の限局性発赤は
    # 部位診断的 — Muller & Kirk 7th ed。従来は汎用 itching/skin_redness に
    # 解決され趾間疾患が鑑別に出なかった）
    "肉球の間が赤": "paw_redness",
    "指の間が赤い": "paw_redness",
    "指の間が赤く": "paw_redness",
    "指の間が腫れ": "paw_redness",
    "肉球の間が腫れ": "paw_redness",
    # --- 2026-09 第55弾（精度監査 第37弾） ---
    # 肉球自体の発赤・腫脹（「間」を含む形のみ収載で「肉球が真っ赤に腫れて」が
    # 抽出ゼロだった。趾間皮膚炎/趾瘤症の代表的主訴 — Muller & Kirk 7th ed）
    "肉球が赤": "paw_redness",
    "肉球が真っ赤": "paw_redness",
    "肉球が腫れ": "paw_redness",
    # 頭部振盪の連用形語幹（「首を振る」のみ収載で「首を振ります/振りながら」が
    # 不一致 — 外耳炎・耳ダニの定義的随伴徴候）
    "首を振り": "head_shaking",
    # 耳掻痒のて形語幹（「耳をかゆがる」のみ収載で「耳をかゆがって」が不一致）
    "耳をかゆがっ": "ear_scratching",
    # 爪の過長・陥入（高齢猫の巻き爪→肉球陥入は頻出主訴なのに爪語彙が皆無だった。
    # cat=nail_abnormalities native、GP=curled_nails へ ID_SYNONYMS チェーン）
    "爪が伸びすぎ": "nail_abnormalities",
    "爪が肉球に刺さ": "nail_abnormalities",
    "巻き爪": "nail_abnormalities",
    "爪が刺さっ": "nail_abnormalities",
    # 猫の過剰グルーミングの飼い主観察（毛玉の増加 — 心因性脱毛/掻痒の proxy。
    # 「毛玉を吐く」単発は従来どおり vomiting を維持）
    "毛玉が増え": "excessive_grooming",
    "毛玉を吐く回数が増え": "excessive_grooming",
    # 鼻閉のかな表記（「鼻が詰まって」のみ収載で「鼻がつまって」が抽出ゼロだった）
    "鼻がつまっ": "nasal_discharge",
    # 選択的摂食（固いものを残す/避ける）= 歯科疾患の教科書的な飼い主観察
    # （ウサギ・チンチラ・モルモットの臼歯過長 — Harcourt-Brown）
    "固いものを残": "difficulty_eating",
    "硬いものを残": "difficulty_eating",
    "固いものを食べな": "difficulty_eating",
    "硬いものを食べな": "difficulty_eating",
    # ハムスターの下半身湿潤（ウェットテイルの部位表現 — お尻が濡れ のみ収載だった。
    # wet_tail 非保有種は ID_SYNONYMS チェーンで diarrhea へフォールバック）
    "腰のあたりが濡れ": "wet_tail",
    "下半身が濡れ": "wet_tail",
    # 換羽不全・羽質不良（PBFD/栄養性の代表的主訴。「羽がボロボロ」のみ収載で
    # 「羽が生え変わらず」が抽出ゼロだった）
    "羽が生え変わら": "abnormal_feathers",
    "羽の艶がな": "poor_feather_quality",
    "羽艶が悪": "poor_feather_quality",
    # ヘビ・トカゲのダニ目撃の色表現（「点々が動い」のみ収載で
    # 「小さい黒い点が動いて」が抽出ゼロだった）
    "黒い点が動": "visible_mites",
    "小さい点が動": "visible_mites",
    "小さな点が動": "visible_mites",
    # --- 2026-10 第62弾（精度監査 第38弾） ---
    # 蒼白粘膜の口語「白っぽい」（「歯茎が白い/白く」のみ収載で
    # 「歯茎が白っぽくて」が抽出ゼロ — 血管肉腫破裂/IMHAの定義的徴候）
    "歯茎が白っぽ": "pale_gums",
    "歯ぐきが白": "pale_gums",
    "口の中が白っぽ": "pale_gums",
    # 足底の潰瘍・びらんの口語「ただれ」（「足の裏が赤い/毛が抜け」のみ収載で
    # ウサギ・ソアホックの代表的主訴「足の裏がただれて」が bleeding 単独に
    # 落ちて DIC/血小板減少症が上位を占めていた）
    "足の裏がただれ": "foot_sores",
    "足裏がただれ": "foot_sores",
    "足の裏がじゅくじゅく": "foot_sores",
    # 口部疼痛の飼い主観察（「口を痛がる」のみ収載で「口の周りを気にして」
    # 「食べるとき痛そう」が抽出ゼロ — 歯科疾患の教科書的主訴）
    "口の周りを気にし": "difficulty_eating",
    "口元を気にし": "difficulty_eating",
    "食べるとき痛そう": "difficulty_eating",
    "食べるときに痛": "difficulty_eating",
    "食べると痛そう": "difficulty_eating",
    # 猫FLUTD/FICの会陰部過剰グルーミング（Buffington; AAFP — FIC/FLUTD の
    # 症状セットは excessive_grooming を保有。従来は汎用 itching に落ちて
    # 皮膚科疾患が上位を占めていた）
    # 注: 「舐めている」(5字, excessive_licking) と長さタイにならないよう
    # 6字以上のキーで登録する（タイは辞書挿入順で旧キーが勝つ）
    "陰部を舐めて": "genital_licking",
    # 2026-10 第83弾: 副詞「よく」介在形（「よく」は「よく食べる」等で意味を担うため一括除去しない）
    "陰部をよく舐め": "genital_licking",
    "陰部ばかり舐め": "genital_licking",
    "陰部を舐める": "genital_licking",
    "陰部をしきりに舐め": "genital_licking",
    "陰部をずっと舐め": "genital_licking",
    "お尻のまわりを舐め": "excessive_grooming",
    # 排便困難の口語（「おしっこが出にくい」のみ収載で便側の「出にくそう」が
    # 抽出ゼロ — 鳥の卵詰まり・総排泄腔疾患の随伴主訴）
    "うんちが出にく": "constipation",
    "便が出にく": "constipation",
    "フンが出にく": "constipation",
    "ふんが出にく": "constipation",
    # 浮遊（両生類・魚の浮力異常）: 「体が浮いて」のみ収載で主語省略形
    # 「膨れて浮いています」が抽出ゼロ — 両生類浮腫症候群/魚鰾疾患の主訴
    "浮いてい": "buoyancy_problems",
    "水面に浮い": "buoyancy_problems",
    "沈めな": "buoyancy_problems",
    # --- 2026-10 第63弾（精度監査 第39弾） ---
    # 体重減少の進行形「体重が減ってきた」（「体重が減った」のみ収載で
    # 「減ってきました/減ってきて」が抽出ゼロ — PU/PD・慢性下痢の主訴の要）
    "体重が減っ": "weight_loss",
    "体重が落ち": "weight_loss",
    # 尿の「量」表現は多尿（polyuria）。従来は頻尿（pollakiuria → LUTD優先）に
    # 解決されており、高齢猫の「おしっこの量が多くて痩せた」（CKD/甲状腺/
    # 糖尿の古典像）が膀胱炎・尿石症へ誤誘導されていた
    "おしっこの量が多": "excessive_urination",
    "尿の量が多": "excessive_urination",
    "尿量が多": "excessive_urination",
    "尿量が増え": "excessive_urination",
    # 食欲廃絶のず形（「餌を食べず」のみ収載）
    "ご飯を食べず": "loss_of_appetite",
    "ごはんを食べず": "loss_of_appetite",
    "何も食べず": "loss_of_appetite",
    "牧草を食べず": "loss_of_appetite",
    # 腹部圧痛のて形（「お腹を触ると痛がる」終止形のみ収載）
    "お腹を触ると痛が": "abdominal_pain",
    "お腹を触ると嫌が": "abdominal_pain",
    "おなかを触ると痛が": "abdominal_pain",
    # 嘴の変形（PBFD・嘴不正咬合の主訴。「くちばしが伸び」のみ収載）
    "くちばしが変形": "beak_deformity",
    "嘴が変形": "beak_deformity",
    "くちばしがボロボロ": "beak_deformity",
    "くちばしが割れ": "beak_deformity",
    # 猫の粟粒性皮膚炎（頭頸部の小痂皮 — 猫アレルギー性皮膚炎の
    # 反応パターン: ノミアレルギー/アトピー/食物 — Hnilica, Small Animal
    # Dermatology 4th ed）。従来は汎用 skin_lesions に落ちて皮膚糸状菌・
    # 疥癬が上位を独占していた
    "首の周りにかさぶた": "miliary_dermatitis",
    "首にかさぶた": "miliary_dermatitis",
    "首のまわりにかさぶた": "miliary_dermatitis",
    "小さなかさぶたがたくさん": "miliary_dermatitis",
    "ぶつぶつしたかさぶた": "miliary_dermatitis",
    "粟粒性皮膚炎": "miliary_dermatitis",
    # 「足を痛がっています」が「痛がっている」(6字, pain) に最長一致で負け、
    # 跛行が抽出されず pain/lethargy のみになっていた（鳥・猫で再現）。
    # タイは辞書挿入順で旧キーが勝つため7字以上で登録する
    "足を痛がってい": "lameness_or_limping",
    "足を痛がって": "lameness_or_limping",
    "脚を痛がって": "lameness_or_limping",
    "脚を痛がってい": "lameness_or_limping",
    "前足を痛がって": "lameness_or_limping",
    "後ろ足を痛がって": "lameness_or_limping",
    # 尿失禁の口語（「おもらし」のみ収載で動詞形が抽出ゼロ）
    "おしっこをもらす": "incontinence",
    "おしっこを漏らす": "incontinence",
    "おしっこをもらし": "incontinence",
    "おしっこを漏らし": "incontinence",
    # 2026-10 第77弾: 失禁・脂漏・耳の触診痛・鼻端角化・腹痛姿勢・粟粒性皮膚炎の飼い主表現
    "我慢できずに漏ら": "incontinence",
    "寝ている時におしっこ": "incontinence",
    "寝ているときにおしっこ": "incontinence",
    "寝ている間におしっこ": "incontinence",
    "寝床が濡れ": "incontinence",
    "寝ていた場所が濡れ": "incontinence",
    "漏らしてしま": "incontinence",
    "尿を漏らし": "incontinence",
    "毛が脂っぽ": "greasy_skin",
    "皮膚が脂っぽ": "greasy_skin",
    "被毛が脂っぽ": "greasy_skin",
    "体が脂っぽ": "greasy_skin",
    "耳を触ると痛が": "ear_pain",
    "耳を触ると嫌が": "ear_pain",
    "耳を触られるのを嫌が": "ear_pain",
    "耳を痛が": "ear_pain",
    "鼻の頭がひび割れ": "crusting",
    "鼻がひび割れ": "crusting",
    "鼻の頭がカサカサ": "crusting",
    "鼻の頭がガサガサ": "crusting",
    "お腹を丸め": "hunched_posture",
    "おなかを丸め": "hunched_posture",
    "かさぶたが点々": "miliary_dermatitis",
    "点々とかさぶた": "miliary_dermatitis",
    "小さいかさぶたがたくさん": "miliary_dermatitis",
    "耳が折れ曲が": "ear_swelling",
    "耳が曲がってき": "ear_swelling",
    "耳が丸まってき": "ear_swelling",
    "尿が漏れ": "incontinence",
    "尿がもれ": "incontinence",
    # 運動不耐の て形・連用形（「座り込む」終止形のみ収載）
    "座り込ん": "exercise_intolerance",
    "すぐ座り込": "exercise_intolerance",
    # 活動性低下の口語（両生類・爬虫類・魚の主訴で頻出）
    "動きが鈍": "lethargy",
    "動きが悪": "lethargy",
    "あまり動かな": "lethargy",
    # --- 2026-10 第64弾（精度監査 第40弾） ---
    # 軟便の形容詞形（「軟便」「下痢」のみ収載で「便がゆるい」が抽出ゼロ）
    "便がゆる": "diarrhea",
    "便が緩": "diarrhea",
    "うんちがゆる": "diarrhea",
    "うんちが緩": "diarrhea",
    "うんちがやわらか": "diarrhea",
    "便がやわらか": "diarrhea",
    "便が柔らか": "diarrhea",
    # 吐物中の血（吐血）— 裸の「血が混じ」→血尿 に誤誘導されないよう最長一致で上書き
    "毛玉に血が混じ": "vomiting",
    "毛玉に血": "vomiting",
    "吐いたものに血": "vomiting",
    "吐いた物に血": "vomiting",
    "吐物に血": "vomiting",
    "吐いたものが赤": "vomiting",
    "血を吐": "vomiting",
    "吐血": "vomiting",
    # 舌のチアノーゼの飼い主表現
    "舌の色が悪": "cyanosis",
    "舌の色がおかし": "cyanosis",
    "舌の色が変": "cyanosis",
    # 呼吸音（モルモット・ウサギの上気道/肺炎の主訴）
    "呼吸の音が": "wheezing",
    "呼吸音が": "wheezing",
    "ゴロゴロと呼吸": "wheezing",
    "呼吸がゴロゴロ": "wheezing",
    "息がゴロゴロ": "wheezing",
    "ブーブー音": "wheezing",
    # ハリネズミ針脱落の語幹形（「針が抜ける」終止形のみ収載）
    "針が抜け": "quill_loss",
    "針がたくさん抜け": "quill_loss",
    # セキセイのろう膜変色（雄の褐色化＝精巣腫瘍のエストロゲン性変化）
    "鼻の色が茶色": "cere_color_change",
    "鼻が茶色": "cere_color_change",
    "鼻の色が変わ": "cere_color_change",
    "ろう膜が茶色": "cere_color_change",
    "ろう膜の色": "cere_color_change",
    "ろう膜が変色": "cere_color_change",
    # 鼻鏡の乾燥・角化（鼻平面角化症・DLE・天疱瘡・亜鉛反応性の主訴）
    "鼻が乾": "crusting",
    "鼻先がガサガサ": "crusting",
    "鼻先がカサカサ": "crusting",
    "鼻がガサガサ": "crusting",
    "鼻がカサカサ": "crusting",
    # ウサギ耳疥癬（Psoroptes cuniculi）の耳道内痂皮
    "耳の中にかさぶた": "ear_crusting",
    "耳の中がかさぶた": "ear_crusting",
    "耳の中がガサガサ": "ear_crusting",
    "耳の中が白いかさぶた": "ear_crusting",
    # 両生類ツボカビ症の皮膚白濁（過剰脱皮片の付着）
    "皮膚が白く濁": "excessive_shedding",
    "皮膚が白っぽく濁": "excessive_shedding",
    "皮が白く濁": "excessive_shedding",
    "脱皮が多": "excessive_shedding",
    "脱皮の回数が多": "excessive_shedding",
    # 魚の鰭損傷（尾ぐされ病の代表的主訴）
    "ひれがボロボロ": "frayed_fins",
    "鰭がボロボロ": "frayed_fins",
    "ひれが溶け": "frayed_fins",
    "ヒレが溶け": "frayed_fins",
    "ひれが裂け": "frayed_fins",
    "ヒレが裂け": "frayed_fins",
    "尾びれがボロボロ": "frayed_fins",
    # 2026-10 第41回監査: 臨床相談チャットの抽出ゼロ/劣化主訴の補完
    # 犬GDV — 「何度も吐こうとして」（吐けない明記なしの空嘔吐試行）
    "何度も吐こうと": "unproductive_retching",
    "吐こうとしてい": "unproductive_retching",
    # 肛門嚢 — 「床に」位置修飾形（「地面に」形のみ収載だった）
    "お尻を床にこすり": "scooting",
    "おしりを床にこすり": "scooting",
    "お尻をすりつけ": "scooting",
    # 犬の後肢固有感覚障害（ナックリング・交差歩様 — IVDD/DMの古典的観察）
    "後ろ足を交差": "hind_leg_weakness",
    "後ろ足が交差": "hind_leg_weakness",
    "足の甲を地面に": "hind_leg_weakness",
    "ナックリング": "hind_leg_weakness",
    # 急性有痛性眼（充血・眼瞼痙攣）の副詞介在形
    "充血して": "redness_in_eyes",
    "目を閉じて": "squinting",
    "目をつぶって": "squinting",
    "目を開けられ": "squinting",
    "痛そうに目": "pain",
    # 猫の過剰グルーミング（心因性脱毛/アレルギー）— 「舐めすぎ」形
    "舐めすぎて": "excessive_grooming",
    "なめすぎて": "excessive_grooming",
    "舐めすぎる": "excessive_grooming",
    "なめすぎる": "excessive_grooming",
    "毛がなくなっ": "hair_loss",
    "毛がなくなり": "hair_loss",
    "毛が無くなっ": "hair_loss",
    # 多飲の量表現
    "水を大量に": "excessive_thirst",
    "大量に水を": "excessive_thirst",
    # ウサギ等の足底脱毛（ソアホック初期）
    "足の裏がはげ": "foot_sores",
    "足の裏の毛がな": "foot_sores",
    "かかとがはげ": "foot_sores",
    # 鳥のそのう腫脹
    "そのうが腫れ": "crop_distension",
    "嗉嚢が腫れ": "crop_distension",
    "そ嚢が腫れ": "crop_distension",
    # 犬猫の排尿痛（dysuria）— 「おしっこをするときに痛がる」形
    "おしっこをするときに痛": "straining_to_urinate",
    "おしっこの時に痛": "straining_to_urinate",
    "おしっこのときに痛": "straining_to_urinate",
    "排尿時に痛": "straining_to_urinate",
    "排尿のときに痛": "straining_to_urinate",
    # 膿瘍の排膿（語幹形 — 「膿が出てる」のみ収載だった）
    "膿が出て": "abscess",
    "膿が出る": "abscess",
    "膿が出た": "abscess",
    # 猫ざ瘡（下顎の面皰 — 猫で最頻の顎部皮膚病変）
    "下顎に黒い": "chin_swelling",
    "あごに黒い": "chin_swelling",
    "顎に黒い": "chin_swelling",
    "あごの下に黒い": "chin_swelling",
    "あごにぶつぶつ": "chin_swelling",
    "あごにブツブツ": "chin_swelling",
    # 猫尾腺過形成（スタッドテイル）の皮脂過剰
    "しっぽの付け根がべたべた": "greasy_coat",
    "しっぽの付け根がベタベタ": "greasy_coat",
    "尻尾の付け根がべたべた": "greasy_coat",
    "尻尾の付け根がベタベタ": "greasy_coat",
    "尾の付け根がべたべた": "greasy_coat",
    "毛がべたべた": "greasy_coat",
    "毛がベタベタ": "greasy_coat",
    # ウサギ鼓脹の飼い主表現
    "ガスがたまっ": "bloating",
    "ガスが溜まっ": "bloating",
    # フェレット等のメレナ（タール便）
    "タール状": "black_tarry_stool",
    # 2026-10 第80弾
    "便が黒く": "black_tarry_stool",
    "おしりから血": "blood_in_stool",
    "鼻血が出": "epistaxis",
    # 「血が出ている」(6字 → bleeding) に最長一致で負けないよう7字以上で登録
    "鼻血が出ている": "epistaxis",
    "鼻血が出ています": "epistaxis",
    "鼻から血が出ている": "epistaxis",
    "涙がたくさん": "eye_discharge",
    "涙がいっぱい": "eye_discharge",
    # 尾を下げたまま振らない＝尾根部・腰仙部の疼痛（腰仙部狭窄・椎間板・
    # 急性尾部筋障害 — 2026-10 第80弾）
    "尻尾を下げたまま": "back_pain",
    "しっぽを下げたまま": "back_pain",
    "尻尾を振らなくな": "back_pain",
    "肛門から血": "blood_in_stool",
    "尻尾が細い": "tail_thinning",
    "しっぽが細": "tail_thinning",
    "耳が腫れてぷよぷよ": "ear_swelling",
    "耳がぶよぶよ": "ear_swelling",
    "耳がパンパンに腫れ": "ear_swelling",
    "タールのような": "black_tarry_stool",
    "真っ黒な便": "black_tarry_stool",
    "便が真っ黒": "black_tarry_stool",
    # 鳥の関節痛風（痛風結節 — 白色沈着）
    "足に白い塊": "white_deposits_on_joints",
    "足に白いかたまり": "white_deposits_on_joints",
    "関節に白い": "white_deposits_on_joints",
    "足の関節が白": "white_deposits_on_joints",
    # セキセイ疥癬の「〜が」助詞形
    "くちばしの周りがかさぶた": "crusty_beak",
    "くちばしの周りがガサガサ": "crusty_beak",
    "くちばしがガサガサ": "crusty_beak",
    # 爬虫類の総排泄腔脱（「何か」介在形）
    "お尻から何か赤": "rectal_prolapse",
    "総排泄腔から何か": "rectal_prolapse",
    # 2026-10 第42回監査
    # 鳥のそのう膨満（膨れ形 — 膨らん形のみ収載だった）
    "そのうが膨れ": "crop_distension",
    # セキセイ疥癬（クヌドコプテス）の「ボコボコ/デコボコ」表現
    "くちばしの周りがボコボコ": "crusty_beak",
    "くちばしの周りがデコボコ": "crusty_beak",
    "くちばしがボコボコ": "crusty_beak",
    "くちばしがデコボコ": "crusty_beak",
    "嘴がボコボコ": "crusty_beak",
    # 猫・犬の排便努責（「うんちをしようと」形 — いきむ は単独では抽出不能だった）
    "うんちをしようと": "constipation",
    "うんちしようと": "constipation",
    "便をしようと": "constipation",
    "排便しようと": "constipation",
    # 脂漏・マラセチアの皮膚臭・べたつき
    "皮膚がベタベタ": "greasy_coat",
    "皮膚がべたべた": "greasy_coat",
    "体がベタベタ": "greasy_coat",
    "皮膚が臭": "greasy_coat",
    "体が臭": "greasy_coat",
    # 旋回（「同じところを回る」形 — ぐるぐる回る のみ収載だった）
    "同じところを回": "circling",
    "同じ場所を回": "circling",
    "同じ方向に回": "circling",
    "同じ方向へ回": "circling",
    # 夜間頻尿（夜中におしっこに起きる）
    "おしっこに起き": "frequent_urination",
    "夜中におしっこ": "frequent_urination",
    "夜中に何度もおしっこ": "frequent_urination",
    "夜にトイレに起き": "frequent_urination",
    # 眼球サイズ左右差（牛眼＝緑内障・眼球突出）
    "目の大きさが違": "eye_bulging",
    "目の大きさが左右で違": "eye_bulging",
    "片目が大きく": "eye_bulging",
    "片目だけ大き": "eye_bulging",
    # 鼻出血の混入表現
    "鼻水に血": "epistaxis",
    # --- 2026-10 第67弾（チャット精度第43回スイープ） ---
    # 混濁尿・尿臭（膿尿の飼い主表現 → 細菌性膀胱炎）
    "おしっこが濁": "cloudy_urine",
    "おしっこの濁り": "cloudy_urine",
    "尿が濁っ": "cloudy_urine",
    "尿の濁り": "cloudy_urine",
    "おしっこの臭いがきつ": "cloudy_urine",
    "おしっこの臭いが強": "cloudy_urine",
    "おしっこが臭": "cloudy_urine",
    "尿の臭いがきつ": "cloudy_urine",
    "尿の臭いが強": "cloudy_urine",
    "尿が臭": "cloudy_urine",
    # ひらがな「あげ」形の挙上肢位（漢字「上げ」のみ収載だった）
    "足をあげ": "lameness_or_limping",
    "片足をあげ": "lameness_or_limping",
    "足を上げて歩": "lameness_or_limping",
    # 関節痛（多発性関節炎・関節炎）
    "関節を痛が": "joint_pain_or_stiffness",
    "関節が痛": "joint_pain_or_stiffness",
    "関節を触ると痛": "joint_pain_or_stiffness",
    # 眼周囲の腫脹（眼瞼浮腫 — アレルギー/眼瞼炎）
    "目の周りが腫れ": "eye_swelling",
    "まぶたが腫れ": "eye_swelling",
    "瞼が腫れ": "eye_swelling",
    # 鼻をすする（鼻閉・鼻汁 — 上部呼吸器）
    "鼻をすす": "sneezing",
    "鼻がずるずる": "nasal_discharge",
    "鼻をずるずる": "nasal_discharge",
    # 腹式呼吸・努力呼吸（胸水/肺水腫/喘息の飼い主表現）
    "お腹で呼吸": "labored_breathing",
    "おなかで呼吸": "labored_breathing",
    "腹で呼吸": "labored_breathing",
    "腹式呼吸": "labored_breathing",
    "肩で息": "labored_breathing",
    # 猫の粟粒性皮膚炎（小さなかさぶたが多数 — ノミアレルギー等の反応パターン）
    "かさぶたがたくさん": "miliary_dermatitis",
    "小さいかさぶた": "miliary_dermatitis",
    "細かいかさぶた": "miliary_dermatitis",
    "ブツブツしたかさぶた": "miliary_dermatitis",
    # 跳躍不能（猫DJD・神経障害 — 飼い主の最頻観察）
    "飛び乗れな": "reluctance_to_jump",
    "飛び乗らな": "reluctance_to_jump",
    "高い所に上れな": "reluctance_to_jump",
    "高い所へ上れな": "reluctance_to_jump",
    "高いところに登れな": "reluctance_to_jump",
    "高い所に登れな": "reluctance_to_jump",
    # モルモット排尿時発声の言い回し
    "おしっこをするときに鳴": "squealing_when_urinating",
    "おしっこするときに鳴": "squealing_when_urinating",
    "おしっこの時に鳴": "squealing_when_urinating",
    "排尿時に鳴": "squealing_when_urinating",
    # トカゲの趾端脱皮不全（脱皮殻の残留 — 目の残留は最長一致で retained_spectacle）
    "脱皮した皮が": "dysecdysis",
    "皮が指に残": "dysecdysis",
    "指に皮が残": "dysecdysis",
    "脱皮殻が残": "dysecdysis",
    # 2026-10 第43回監査
    # 皮膚発赤（「赤くなっている」(魚の redness_skin)との最長一致タイを避けるため8字以上）
    "皮膚が赤くなって": "skin_redness",
    "皮膚が赤くなってい": "skin_redness",
    "皮膚が赤くなりま": "skin_redness",
    "体が赤くなって": "skin_redness",
    # 耳道発赤（外耳炎）
    "耳の中が赤": "ear_inflammation",
    "耳の内側が赤": "ear_inflammation",
    "耳が赤くて臭": "ear_inflammation",
    "耳の中が臭": "ear_discharge",
    # 黒色便（メレナ）の述語形 — 「黒い便」名詞形のみ収載だった
    "便が黒": "black_tarry_stool",
    "うんちが黒": "black_tarry_stool",
    "ウンチが黒": "black_tarry_stool",
    "うんこが黒": "black_tarry_stool",
    "黒っぽい便": "black_tarry_stool",
    "黒っぽいうんち": "black_tarry_stool",
    # 猫のトイレ内反復姿勢（LUTDの飼い主表現 — 「トイレに何度も行く」形のみだった）
    "トイレで何度も": "frequent_urination",
    "トイレに何度も": "frequent_urination",
    "何度もトイレに": "frequent_urination",
    "トイレに行ったり来たり": "frequent_urination",
    "トイレを行ったり来たり": "frequent_urination",
    # 挙上肢位（ひらがな「あげ」形 — 漢字「上げ」形のみ収載だった）
    "足をあげて": "lameness_or_limping",
    "足をあげたまま": "lameness_or_limping",
    # GDV の終止形・パンパン形
    "吐こうとす": "unproductive_retching",
    "お腹がパンパンにな": "bloating",
    "おなかがパンパン": "bloating",
    # CDS の徘徊（「ぐるぐる回る」形のみ収載だった）
    "ぐるぐる歩": "circling",
    "夜中に歩き回": "circling",
    "夜に歩き回": "circling",
    "夜中にうろうろ": "circling",
    # 虹彩の色調変化（猫ぶどう膜炎・虹彩メラノーシス）
    "目の色が変わ": "iris_color_change",
    "目の色が変化": "iris_color_change",
    "黒目の色が変": "iris_color_change",
    "虹彩の色が変": "iris_color_change",
    # 足底の傷（ソアホック・趾瘤症）
    "足の裏に傷": "foot_sores",
    "足の裏にけが": "foot_sores",
    # 陰部出血（ウサギ子宮腺癌の古典的主訴 — 部位明記形のみ genital_discharge）
    "陰部から血": "vaginal_bleeding",
    "おまたから血": "vaginal_bleeding",
    # 「血が出ている」(bleeding, 6字) に最長一致で負けないための長形
    "陰部から血が出": "vaginal_bleeding",
    "陰部から血が": "vaginal_bleeding",
    # 口腔腫脹・排膿（爬虫類マウスロット）
    "口が腫れて膿": "stomatitis",
    "口に膿": "oral_discharge",
    "口の中が腫れ": "stomatitis",
    # 浮遊（主語省略・連用形）
    # 「沈めない」の「ない」まで含めないと否定ガードが発火する
    "浮いて沈めな": "buoyancy_problems",
    # 魚のフラッシング（「体を〜にこすりつける」形）
    "体をこすりつけ": "flashing",
    "岩にこすりつけ": "flashing",
    "石にこすりつけ": "flashing",
    "体をこすって": "flashing",
    # 尾の損傷・断裂（デグー尾剥脱・自切）
    "尻尾が切れ": "tail_injury",
    "しっぽが切れ": "tail_injury",
    "尾が切れ": "tail_injury",
    "尻尾が取れ": "tail_injury",
    "しっぽが取れ": "tail_injury",
    "尾が取れ": "tail_injury",
    # 羽色の変化（PBFD・栄養性・肝疾患）
    "羽の色が変": "abnormal_feathers",
    "羽の色がおかし": "abnormal_feathers",
    "羽が黒っぽ": "abnormal_feathers",
    # 2026-10 第70弾: ひらがな・語順ゆれ（第45回スイープ）
    "お尻をなめ": "scooting",
    "おしりをなめ": "scooting",
    "床をすべるように": "scooting",
    "お尻を床にすべ": "scooting",
    "足をひきずっ": "lameness_or_limping",
    "後ろ足をひきずっ": "hind_leg_weakness",
    "後ろ足をひきずる": "hind_leg_weakness",
    "指の間にできもの": "paw_redness",
    "指の間にしこり": "paw_redness",
    "指の間に腫れ": "paw_redness",
    "白目の部分が赤": "redness_in_eyes",
    "白目が赤": "redness_in_eyes",
    "白目が充血": "redness_in_eyes",
    "ぶつぶつが顎": "chin_swelling",
    "ブツブツが顎": "chin_swelling",
    "ぶつぶつがあご": "chin_swelling",
    "黒い下痢": "black_tarry_stool",
    "下痢が黒": "black_tarry_stool",
    "黒っぽい下痢": "black_tarry_stool",
    "顎がやわらか": "jaw_softening",
    "顎が柔らか": "jaw_softening",
    "陰部が腫れて出血": "genital_discharge",
    "陰部が腫れて血": "genital_discharge",
    "陰部が腫れ": "vulvar_swelling",
    # 腰背部〜尾根部の脱毛・丘疹はノミアレルギーの好発分布（Muller & Kirk 7th ed）
    "しっぽの付け根に脱毛": "flea_signs",
    # 2026-10 第83弾: 尾根部を噛む＝ノミアレルギーの好発部位の掻痒行動
    "しっぽの付け根を噛": "flea_signs",
    "尻尾の付け根を噛": "flea_signs",
    "尾の付け根を噛": "flea_signs",
    "しっぽの付け根をかじ": "flea_signs",
    "尻尾の付け根をかじ": "flea_signs",
    "しっぽの付け根の毛が": "flea_signs",
    "尻尾の付け根に脱毛": "flea_signs",
    "尻尾の付け根の毛が": "flea_signs",
    "腰から尻尾にかけて": "flea_signs",
    "尿の量が少な": "decreased_urination",
    "おしっこの量が少な": "decreased_urination",
    "口の周りがただれ": "oral_ulcers",
    "唇がただれ": "oral_ulcers",
    "唇が腫れてただれ": "oral_ulcers",
    "あごがやわらか": "jaw_softening",
    "ノミがいる": "flea_signs",
    "ノミがい": "flea_signs",
    "ノミを見つけ": "flea_signs",
    "ノミの糞": "flea_signs",
    "ノミのフン": "flea_signs",
    "しっぽの付け根の毛が抜け": "flea_signs",
    "尻尾の付け根の毛が抜け": "flea_signs",
    "しっぽの付け根にかさぶた": "flea_signs",
    "尻尾の付け根にかさぶた": "flea_signs",
    "腰からしっぽ": "flea_signs",
    "おしっこが漏れ": "incontinence",
    "首を触ると痛が": "neck_pain",
    "首を触ると鳴": "neck_pain",
    "首を触ると嫌が": "neck_pain",
    "水を飲む量が多": "excessive_thirst",
    "飲む量が多": "excessive_thirst",
    "耳の先が赤": "ear_tip_lesions",
    "耳の先が白く": "ear_tip_lesions",
    "耳の先がただれ": "ear_tip_lesions",
    "耳の先がジュクジュク": "ear_tip_lesions",
    "卵を産もうと": "egg_binding",
    "産卵しようと": "egg_binding",
    "卵が産めな": "egg_binding",
    "苦しそうです": "labored_breathing",
    "苦しそうで": "labored_breathing",
    # 2026-10 第70弾（チャット精度第45回）
    "お腹を痛が": "abdominal_pain",
    "お腹を痛そう": "abdominal_pain",
    "水ばかり飲": "excessive_thirst",
    "お腹がぽっこり": "bloating",
    "お腹がぽってり": "bloating",
    "つまずく": "ataxia",
    "つまずき": "ataxia",
    "よくつまず": "ataxia",
    "顔がむくん": "facial_swelling",
    "顔がむく": "facial_swelling",
    "目の周りが赤く腫れ": "eye_swelling",
    "毛をむしっ": "excessive_grooming",
    "毛をむしる": "excessive_grooming",
    "毛を抜いて": "excessive_grooming",
    "お腹がハゲ": "hair_loss",
    "お腹の毛がな": "hair_loss",
    "腫れて熱を持": "abscess",
    "熱を持って腫れ": "abscess",
    "噛まれた傷": "abscess",
    "喧嘩の傷": "abscess",
    "ケンカの傷": "abscess",
    "卵を産めな": "egg_binding",
    "卵を産めず": "egg_binding",
    "卵が産めず": "egg_binding",
    "卵を産もうとして": "egg_binding",
    "お腹が鳴": "stomach_gurgling",
    "お腹がゴロゴロ": "stomach_gurgling",
    "おならが多": "stomach_gurgling",
    "すごく水を飲": "excessive_thirst",
    "たくさん水を飲": "excessive_thirst",
    "大量に水を飲": "excessive_thirst",
    "しっぽのあたりが濡れ": "wet_tail",
    "尻尾のあたりが濡れ": "wet_tail",
    "しっぽが濡れ": "wet_tail",
    "尻尾が濡れ": "wet_tail",
    "下痢が緑": "diarrhea_green",
    "口の中に白い膜": "white_patches_in_mouth",
    "口の中に白いもの": "white_patches_in_mouth",
    "口の中が白く": "white_patches_in_mouth",
    # --- 2026-10 第71弾（チャット精度第46回） ---
    # 頸部の腫瘤（下顎/浅頸リンパ節腫大 — 犬猫の多中心型リンパ腫の古典的主訴）
    "首にしこり": "swollen_lymph_nodes",
    "しこりが首に": "swollen_lymph_nodes",  # 語順ゆれ（2026-10 第83弾）
    "首のしこり": "swollen_lymph_nodes",
    "首に大きなしこり": "swollen_lymph_nodes",
    "首のリンパ節": "swollen_lymph_nodes",
    # 眼の白濁（白内障/核硬化の飼い主表現 — 「っぽい」形が抽出ゼロだった）
    "目が白っぽ": "cloudy_eyes",
    "目の色が白っぽ": "cloudy_eyes",
    # 口腔の腫脹（爬虫類マウスロット・猫口内炎）
    "口が腫れ": "stomatitis",
    # 肛門周囲の腫脹（肛門嚢膿瘍・会陰ヘルニア）
    "お尻のまわりが腫れ": "perianal_swelling",
    "お尻の周りが腫れ": "perianal_swelling",
    "おしりのまわりが腫れ": "perianal_swelling",
    "肛門の周りが腫れ": "perianal_swelling",
    "肛門のわきが腫れ": "perianal_swelling",
    # 粘膜蒼白の強調形（血管肉腫破裂・IMHA）
    "歯茎が真っ白": "pale_gums",
    "歯ぐきが真っ白": "pale_gums",
    "歯茎の色が白": "pale_gums",
    "歯ぐきの色が白": "pale_gums",
    # 疼痛性啼鳴（猫ATEの悲鳴）
    "悲鳴をあげ": "vocalization_changes",
    "悲鳴を上げ": "vocalization_changes",
    # 2026-10 第46回（第71弾）スイープ
    "口がくさ": "bad_breath",
    "口がにおう": "bad_breath",
    "口のにおいがきつ": "bad_breath",
    "歯石がひど": "bad_breath",
    "歯石がたま": "bad_breath",
    "歯石がついて": "bad_breath",
    "おしっこが赤茶": "dark_urine",
    "尿が赤茶": "dark_urine",
    "赤茶色の尿": "dark_urine",
    "赤茶色のおしっこ": "dark_urine",
    "おしっこがコーヒー色": "dark_urine",
    "お尻の横が腫れ": "scooting",
    "おしりの横が腫れ": "scooting",
    "肛門の横が腫れ": "scooting",
    "お尻の横から膿": "scooting",
    "おしりの横から膿": "scooting",
    "肛門の横から膿": "scooting",
    "首にしこりが何個": "swollen_lymph_nodes",
    "首にしこりがいくつ": "swollen_lymph_nodes",
    "首のしこりが複数": "swollen_lymph_nodes",
    "顎の下にしこり": "swollen_lymph_nodes",
    "あごの下にしこり": "swollen_lymph_nodes",
    "リンパ節が腫れ": "swollen_lymph_nodes",
    "皮膚をピクピク": "skin_twitching",
    "皮膚がピクピク": "skin_twitching",
    "背中をピクピク": "skin_twitching",
    "背中がピクピク": "skin_twitching",
    "背中の皮膚が波打": "skin_twitching",
    "耳の内側が黄色": "jaundice",
    "耳が黄色": "jaundice",
    "皮膚が黄色っぽ": "jaundice",
    "座り込み": "exercise_intolerance",
    "舌の色が紫": "cyanosis",
    "舌が紫っぽ": "cyanosis",
    "目が大きくな": "enlarged_eye",
    "痛そうで": "pain",
    "赤くて痛そう": "pain",
    "目が痛そう": "pain",
    "痛そうにし": "pain",
    "鳴き叫": "vocalization_changes",
    "急に歩けな": "hind_limb_paralysis",
    "舐めすぎ": "excessive_grooming",
    "なめすぎ": "excessive_grooming",
    "耳の中にかさぶたがたくさん": "ear_crusting",
    "耳にかさぶたがたくさん": "ear_crusting",
    "足が片方動か": "leg_paralysis",
    "片足が動か": "leg_paralysis",
    "片方の足が動か": "leg_paralysis",
    "腹部が膨れ": "bloating",
    "腹部が膨ら": "bloating",
    # --- 2026-10 第72弾（チャット精度第47回） ---
    "ふらつい": "ataxia",
    "足を浮かせ": "lameness_or_limping",
    "足を浮かして": "lameness_or_limping",
    "お腹に水": "ascites",
    "おなかに水": "ascites",
    "卵が出ず": "egg_binding",
    "卵が出てこな": "egg_binding",
    "おしりから白い虫": "worms_in_stool",
    "お尻から白い虫": "worms_in_stool",
    "おしりから虫": "worms_in_stool",
    "お尻から虫が": "worms_in_stool",
    "肛門から虫": "worms_in_stool",
    "尿のにおいが強": "cloudy_urine",
    "おしっこのにおいが強": "cloudy_urine",
    "尿が濁": "cloudy_urine",
    "トイレの外でおしっこ": "inappropriate_urination",
    "耳を振っ": "head_shaking",
    "耳を振る": "head_shaking",
    "耳垢がたま": "ear_discharge",
    "耳垢が多": "ear_discharge",
    # 「体を触ると痛がって震える」— 部位を特定しない体幹の触診痛は脊椎痛
    # （椎間板ヘルニアの古典的な飼い主表現 — Ettinger 8th ed）。腹部を明記した
    # 「お腹を触ると痛が」は最長一致で abdominal_pain を維持する。
    "体を触ると痛が": "back_pain",
    "体を触ると嫌が": "back_pain",
    "身体を触ると痛が": "back_pain",
    # 2026-10 第73弾（チャット精度第48回）
    "目が飛び出してい": "eye_bulging",
    "目が飛び出しそう": "eye_bulging",
    "耳がくさ": "ear_discharge",
    "耳が臭く": "ear_discharge",
    "耳がにおう": "ear_discharge",
    "耳がにおい": "ear_discharge",
    # 顔面の擦りつけは犬では顔面掻痒（アトピー・外耳炎）の行動
    "顔を床にこす": "pawing_at_face",
    "顔を床にすりつけ": "pawing_at_face",
    "顔をこすりつけ": "pawing_at_face",
    "歯が抜けた": "loose_teeth",
    "歯が抜け落ち": "loose_teeth",
    "歯が取れた": "loose_teeth",
    # 頸部腹側屈曲（猫の低K血症性ミオパチー・チアミン欠乏の古典的姿勢）
    "首を下げたまま": "ventroflexion_of_neck",
    "首が下がっ": "ventroflexion_of_neck",
    "首が下がる": "ventroflexion_of_neck",
    "頭を下げたまま歩": "ventroflexion_of_neck",
    "頭が上がらな": "ventroflexion_of_neck",
    # 腹部・内股の対称性脱毛は猫では過剰グルーミング（アレルギー・心因性）
    "お腹に毛がな": "excessive_grooming",
    "お腹に毛がなくな": "excessive_grooming",
    "お腹の毛が薄くな": "excessive_grooming",
    "お腹の毛が薄い": "excessive_grooming",
    "お腹がはげ": "excessive_grooming",
    "内股の毛がな": "excessive_grooming",
    # 頸部腹側のしこり（猫の甲状腺結節・リンパ節）
    "喉の下にしこり": "palpable_thyroid_nodule",
    "のどの下にしこり": "palpable_thyroid_nodule",
    "喉にしこり": "palpable_thyroid_nodule",
    "のどにしこり": "palpable_thyroid_nodule",
    # 「しこりがあ」(lumps) との重複を最長一致で吸収（汎用腫瘤への希釈防止）
    "喉の下にしこりがあ": "palpable_thyroid_nodule",
    "のどの下にしこりがあ": "palpable_thyroid_nodule",
    "喉にしこりがあ": "palpable_thyroid_nodule",
    "のどにしこりがあ": "palpable_thyroid_nodule",
    "喉の下にしこりがで": "palpable_thyroid_nodule",
    "歯茎から血が出": "bleeding_gums",
    "歯ぐきから血が出": "bleeding_gums",
    "卵を産みすぎ": "excessive_egg_laying",
    "卵をたくさん産": "excessive_egg_laying",
    "産卵が多": "excessive_egg_laying",
    "顎が腫れて柔らか": "jaw_softening",
    # 2026-10 第74弾（チャット精度第49回）
    # 雄の包皮・陰茎からの膿/血（亀頭包皮炎・前立腺肥大症）— 従来は抽出ゼロ
    "陰茎から膿": "preputial_discharge",
    "陰茎から血": "preputial_discharge",
    "陰茎から何か": "preputial_discharge",
    "おちんちんから膿": "preputial_discharge",
    "おちんちんから血": "preputial_discharge",
    "おちんちんの先から": "preputial_discharge",
    "包皮から膿": "preputial_discharge",
    "包皮から膿が出": "preputial_discharge",
    "陰茎から膿が出": "preputial_discharge",
    "陰茎から血が出": "preputial_discharge",
    "包皮から血": "preputial_discharge",
    "包皮が汚れ": "preputial_discharge",
    "包皮から分泌物": "preputial_discharge",
    "ペニスから膿": "preputial_discharge",
    "ペニスから血": "preputial_discharge",
    # 皮膚の赤い丘疹・膿疱（膿皮症の古典的主訴）
    "赤いぶつぶつ": "skin_rashes",
    "赤いブツブツ": "skin_rashes",
    "赤い発疹": "skin_rashes",
    "膿をもったぶつぶつ": "skin_rashes",
    "皮膚にぶつぶつ": "skin_rashes",
    # 束状・斑状の脱毛
    "束になって抜け": "hair_loss",
    "地肌が見え": "hair_loss",
    "地肌が透け": "hair_loss",
    "毛がごっそり抜け": "hair_loss",
    # 尾根部の触診痛は腰仙部痛（馬尾症候群・肛門嚢・尾の挫傷）— 体幹痛として扱う
    "尻尾を触ると痛が": "back_pain",
    "しっぽを触ると痛が": "back_pain",
    "尾を触ると痛が": "back_pain",
    "尻尾の付け根を痛が": "back_pain",
    "しっぽの付け根を痛が": "back_pain",
    # 猫: 頻回のトイレ通い（下部尿路疾患の主訴）
    "トイレに何回も": "frequent_urination",
    "トイレの回数が増え": "frequent_urination",
    "トイレの回数が多": "frequent_urination",
    # 耳の後ろ・耳周囲の掻破（耳ダニ・外耳炎・食物アレルギーの好発部位）
    "耳の後ろを掻": "ear_scratching",
    "耳の後ろをかい": "ear_scratching",
    "耳の後ろをか": "ear_scratching",
    "耳の周りを掻": "ear_scratching",
    "耳の周りをか": "ear_scratching",
    "耳の後ろがハゲ": "ear_scratching",
    # 扁平便・細い便（前立腺腫大・会陰ヘルニアによる直腸圧迫の古典的所見）
    "便が細": "flat_stool",
    "束で抜け": "hair_loss",
    "痩せて": "weight_loss",
    "痩せてしま": "weight_loss",
    "やせてき": "weight_loss",
    "くちばしの周りがかさかさ": "crusty_beak",
    "くちばしの周りがカサカサ": "crusty_beak",
    "嘴の周りがかさかさ": "crusty_beak",
    "嘴の周りがカサカサ": "crusty_beak",
    # 両生類: 皮膚の剥離（ツボカビ症の過剰脱皮）
    "皮膚がはがれ": "excessive_shedding",
    "皮膚が剥がれ": "excessive_shedding",
    "皮膚がめくれ": "excessive_shedding",
    "うんちが細": "constipation",
    "平べったい便": "flat_stool",
    "掻きこわ": "itching",
    "かきこわ": "itching",
    "掻き壊": "itching",
    # 鳥: 首を振る（そのう疾患・トリコモナスの頭振り吐出）
    "首を振っ": "head_shaking",
    # 2026-10 第75弾（チャット精度第50回）
    # 耳道のびらん・排膿（細菌性外耳炎・緑膿菌性外耳炎の典型的主訴）
    "耳の中がただれ": "ear_discharge",
    "耳がただれ": "ear_discharge",
    "耳から膿": "ear_discharge",
    "耳の中から膿": "ear_discharge",
    "耳から黄色い": "ear_discharge",
    "黄色い耳だれ": "ear_discharge",
    # 口腔の発赤（猫慢性歯肉口内炎の主訴）
    "口の中が真っ赤": "stomatitis",
    "歯茎が真っ赤": "stomatitis",
    "歯ぐきが真っ赤": "stomatitis",
    # 「食べたがらない」（ます体「食べたがりません」は正規化で到達）
    "食べたがらな": "loss_of_appetite",
    # 前足で顔をこする（顔面掻痒 — アトピー・食物アレルギー）
    "前足でこす": "pawing_at_face",
    "前足で顔をこす": "pawing_at_face",
    "目の周りが赤": "redness_in_eyes",
    # 肛門周囲の腫瘤（肛門周囲腺腫・肛門嚢腺癌）
    "お尻のまわりにしこり": "perianal_swelling",
    "お尻の周りにしこり": "perianal_swelling",
    "肛門のまわりにしこり": "perianal_swelling",
    "肛門の周りにしこり": "perianal_swelling",
    "肛門のまわりが腫れ": "perianal_swelling",
    # 片側の眼球突出（「目だけ飛び出した」）
    "目だけ飛び出": "eye_bulging",
    "目が飛び出したよう": "eye_bulging",
    # 猫の歯の吸収病変（歯冠が欠けたように溶ける）
    "歯が溶け": "tooth_loss",
    "歯が欠けたように": "tooth_loss",
    "歯がとけ": "tooth_loss",
    # 無尿・飲水廃絶（キーに「な」まで含め否定ガードとの自己衝突を回避）
    "おしっこもしていな": "decreased_urination",
    "おしっこをしていな": "decreased_urination",
    "おしっこが出ていな": "decreased_urination",
    "水を飲まな": "loss_of_appetite",
    # 2026-10 第76弾（チャット精度第51回）
    "足がもつれ": "ataxia",
    "足がもつれる": "ataxia",
    "しっぽの付け根を触ると痛が": "back_pain",
    "尻尾の付け根を触ると痛が": "back_pain",
    "しっぽを振らなくな": "back_pain",
    "目が真っ赤": "redness_in_eyes",
    "白目が真っ赤": "redness_in_eyes",
    "後ろ足が麻痺": "hind_limb_paralysis",
    "後肢が麻痺": "hind_limb_paralysis",
    "足が麻痺": "hind_limb_paralysis",
    "熱が出": "fever",
    "高熱": "fever",
    "顎の下に黒い": "chin_swelling",
    "黄色い皮膚": "jaundice",
    "黄色い色の皮膚": "jaundice",
    "しっぽのまわりが濡れ": "wet_tail",
    "しっぽの周りが濡れ": "wet_tail",
    "尻尾のまわりが濡れ": "wet_tail",
    "ダニがついて": "visible_mites",
    "水入れに浸か": "excessive_soaking",
    "水入れにつか": "excessive_soaking",
    "背中を触ると痛が": "back_pain",
    "腰を触ると痛が": "back_pain",
    "後ろ足の力が弱": "hind_limb_weakness",
    "後ろ足の力がな": "hind_limb_weakness",
    "よろけ": "ataxia",
    "お尻の横が赤く腫れ": "scooting",
    "おしりの横が赤く腫れ": "scooting",
    "おしっこの回数が増え": "frequent_urination",
    "瞳孔が開いて": "dilated_pupils",
    "瞳孔が開いたまま": "dilated_pupils",
    "黒目が大き": "dilated_pupils",
    "耳を痒が": "ear_scratching",
    "耳をかゆが": "ear_scratching",
    "耳を痒そう": "ear_scratching",
    # 「痒がって」(itching)との4字タイを避けるため5字以上で登録
    "耳を痒がっ": "ear_scratching",
    # 少量頻尿（pollakiuria）— 量が少ないのは多尿ではなく下部尿路疾患
    "回数が増えて量が少な": "straining_to_urinate",
    "回数が多くて量が少な": "straining_to_urinate",
    "回数が多いのに量が少な": "straining_to_urinate",
    # 2026-10 第78弾
    "首を痛が": "neck_pain",
    "首が痛そう": "neck_pain",
    "首を動かすと痛": "neck_pain",
    "鼻の上が茶色": "cere_color_change",
    "鼻の上がガサガサ": "cere_color_change",
    "鼻の上がかさかさ": "cere_color_change",
    "鼻の上の色が": "cere_color_change",
    "お腹を触られるのを嫌が": "abdominal_pain",
    "お腹を見せたがらな": "abdominal_pain",
    "お腹を見せたがらず": "abdominal_pain",
    "お乳が出": "lactation",
    "乳が出": "lactation",
    "母乳が出": "lactation",
    "おっぱいが出": "lactation",
    "乳汁が出": "lactation",
    "おっぱいが張": "mammary_swelling",
    "乳が張": "mammary_swelling",
    "おしっこもほとんどしな": "decreased_urination",
    "おしっこをほとんどしな": "decreased_urination",
    "尿がほとんど出な": "decreased_urination",
    # 2026-10 第79弾: 暑熱曝露（熱中症の決定的病歴）・腰のふらつき・舌の蒼白・
    # 粘液便・猫ざ瘡（語順）・高所回避・腹部の脱毛（猫の過剰グルーミング）
    "暑い日に": "heat_exposure",
    "暑い中": "heat_exposure",
    "炎天下": "heat_exposure",
    "車内に": "heat_exposure",
    "車の中に": "heat_exposure",
    "車に置いて": "heat_exposure",
    "暑い部屋": "heat_exposure",
    "エアコンを切": "heat_exposure",
    "熱中症": "heat_exposure",
    "腰がふらつ": "ataxia",
    # 2026-10 第83弾: 腰を左右に振る歩様（股関節形成不全のスウェイ歩様・変性性脊髄症）
    "腰が左右に揺れ": "swaying_gait",
    "腰を左右に振っ": "swaying_gait",
    "お尻を振って歩": "swaying_gait",
    "モンローウォーク": "swaying_gait",
    "腰がふらふら": "ataxia",
    "腰が抜けたよう": "ataxia",
    "舌が白っぽ": "pale_gums",
    "舌の色が白": "pale_gums",
    "舌が白く": "pale_gums",
    "うんちに粘液": "diarrhea",
    "便に粘液": "diarrhea",
    "粘液便": "diarrhea",
    "ゼリー状の便": "diarrhea",
    "粘液と血": "blood_in_stool",
    "顎にぶつぶつ": "chin_swelling",
    "顎に黒いぶつぶつ": "chin_swelling",
    "高い所に登らなくな": "reluctance_to_jump",
    "高い所に上らなくな": "reluctance_to_jump",
    "高いところに登らなくな": "reluctance_to_jump",
    "ジャンプしなくな": "reluctance_to_jump",
    "お腹の毛が抜け": "excessive_grooming",
    "内股の毛が薄": "excessive_grooming",
    # --- 2026-10 第81弾（チャット精度第56回） ---
    # 「〜をかばって」= 患肢を負重しない跛行（「足を引きずる」と同義）
    "前足をかば": "lameness_or_limping",
    "後ろ足をかば": "lameness_or_limping",
    "足をかばっ": "lameness_or_limping",
    "脚をかばっ": "lameness_or_limping",
    # 毛玉を吐こうとして出ない（非生産的なえずき）— 猫では毛球症と、
    # 咳を「毛玉吐き」と誤認しやすい猫喘息の鑑別（Padrid; Little, The Cat）
    "毛玉が出な": "hairball_retching",
    "毛玉を吐こうと": "hairball_retching",
    "毛玉を吐けな": "hairball_retching",
    "毛玉を吐きたそう": "hairball_retching",
    # 眼の混濁・羞明
    "目の色が濁": "cloudy_eyes",
    "目の色が白": "cloudy_eyes",
    "眩しそう": "squinting",
    "眩しが": "squinting",
    # 排尿時の発声（モルモット尿石症）— 「キーキー鳴」(5字)より長い最長一致で確実化
    "おしっこをするときにキーキー": "squealing_when_urinating",
    "おしっこをする時にキーキー": "squealing_when_urinating",
    "おしっこする時にキーキー": "squealing_when_urinating",
    "おしっこするときにキーキー": "squealing_when_urinating",
    "ウジがい": "maggots_visible",
    "うじがい": "maggots_visible",
    "うじがわ": "maggots_visible",
    "ウジがつ": "maggots_visible",
    "足にかさぶた": "crusty_lesions_on_legs",
    "足がかさかさ": "crusty_lesions_on_legs",
    "皮膚がかさかさ": "dry_skin",
    "皮膚がガサガサ": "dry_skin",
    # --- 2026-10 第82弾（チャット精度第57回） ---
    # 排尿後も続く怒責（尿道・膀胱・前立腺の下部尿路徴候 — 便秘と誤認されやすい）
    "おしっこをした後もいきん": "straining_to_urinate",
    "おしっこした後もいきん": "straining_to_urinate",
    "おしっこの後もいきん": "straining_to_urinate",
    "排尿後もいきん": "straining_to_urinate",
    "排尿の後もいきん": "straining_to_urinate",
    # 扁平便・リボン状便（前立腺腫大・会陰ヘルニアによる直腸圧迫）
    "便が平べった": "flat_stool",
    "便も平べった": "flat_stool",
    "便が平た": "flat_stool",
    "リボン状の便": "flat_stool",
    # 足先・爪を擦って歩く（固有位置感覚障害 — ナックリングと同義）
    "爪をこすって歩": "ataxia",
    "爪を擦って歩": "ataxia",
    "足先をこすって歩": "ataxia",
    "足の甲をこすって": "ataxia",
    "爪がすり減": "ataxia",
    # 粘液便（大腸性下痢）
    "便にゼリー": "diarrhea",
    "ゼリー状のもの": "diarrhea",
    "ゼリーのような便": "diarrhea",
    # 流涙・涙やけ（流涙症・結膜炎・眼瞼疾患）
    "涙やけ": "eye_discharge",
    "涙で茶色": "eye_discharge",
    "涙で汚れ": "eye_discharge",
    "目の下が茶色": "eye_discharge",
    # 頸部痛（首を下げた疼痛姿勢）— 「首を下げたまま」(猫の頸部腹側屈曲)より長いキーで確実化
    "首を下げて痛が": "neck_pain",
    "首を下げて歩くと痛": "neck_pain",
    "首を下げて動きたがらな": "neck_pain",
    # 飲水・摂食直後の吐き戻し（吐出 — 巨大食道症の古典的主訴）
    "飲んだ後に吐": "regurgitation",
    "飲んだ後すぐに吐": "regurgitation",
    "食べた直後に吐": "regurgitation",
    # 猫: 鼻梁の治らない痂皮（扁平上皮癌・ヘルペス性皮膚炎の鑑別）
    "鼻の上にかさぶた": "non_healing_wound",
    "かさぶたがあって治らな": "non_healing_wound",
    # 猫: トイレに入っても何も出ない（尿道閉塞 until proven otherwise）
    "トイレに入っては何も出": "decreased_urination",
    "トイレに入っても何も出": "decreased_urination",
    "トイレで何も出": "decreased_urination",
    # ウサギ: 耳の痂皮・尿砂（修飾語介在形）
    "耳の中に茶色いかさぶた": "ear_crusting",
    "耳の中に茶色いカサブタ": "ear_crusting",
    "ざらざらした砂": "thick_white_urine",
    "おしっこにざらざら": "thick_white_urine",
    # 卵塞・脱皮不全の「ず」形
    "卵が出てこず": "egg_binding",
    "脱皮がうまくいかず": "dysecdysis",
    "脱皮がうまくできず": "dysecdysis",
    "脱皮した皮が指": "dysecdysis",
    # 外部寄生虫の数量修飾介在形（「ダニがたくさんついて」）
    "ダニがたくさん": "visible_mites",
    "ダニが沢山": "visible_mites",
    "ダニがいっぱい": "visible_mites",
    # 2026-12 第85弾（チャット精度第59回）
    # 閉鎖性子宮蓄膿症の文脈フラグ: 分泌物の無い閉鎖型こそ重症化するのに、
    # 「未避妊+発情後」という決定的な疫学情報が一切使われていなかった
    "避妊していない": "intact_female_estrus",
    "避妊手術をしていない": "intact_female_estrus",
    "避妊手術はしていない": "intact_female_estrus",
    "未避妊": "intact_female_estrus",
    "発情のあと": "intact_female_estrus",
    "発情の後": "intact_female_estrus",
    "発情後に": "intact_female_estrus",
    "発情が終わっ": "intact_female_estrus",
    # ネギ類中毒の「〜の入った」形（「ネギの入ったスープを飲んで」が抽出ゼロだった）
    "ネギの入った": "onion_ingestion",
    "ねぎの入った": "onion_ingestion",
    "玉ねぎの入った": "onion_ingestion",
    "タマネギの入った": "onion_ingestion",
    "ニラの入った": "onion_ingestion",
    "ニンニクの入った": "onion_ingestion",
    # 発熱の持続形（「熱が下がらず」— FIPの古典的主訴が fever を落としていた）
    "熱が下がら": "fever",
    "熱がさがら": "fever",
    # 鳴声増加の頻度形（高齢猫の甲状腺機能亢進症 — Carney 2016 AAFP）
    "よく鳴い": "vocalization_changes",
    "よく鳴くようにな": "vocalization_changes",
    # 肉球・趾間の刺入異物（トゲ）— 部位特異IDの paw_redness に解決
    # （非保有種は既存チェーンで foot_sores/itching へ安全フォールバック）
    "トゲが刺さ": "paw_redness",
    "とげが刺さ": "paw_redness",
    "棘が刺さ": "paw_redness",
    # 少量頻尿の語順・ず形（「何回もトイレに行くのに少ししか出ず」）
    "何回もトイレに": "frequent_urination",
    "少ししか出ず": "straining_to_urinate",
    # 外耳炎の連用形・性状バリアント（「耳を掻いて頭を振り茶色いカス」）
    "耳を掻い": "ear_scratching",
    "頭を振り": "head_shaking",
    "耳から茶色いカス": "ear_discharge",
    "耳から茶色いかす": "ear_discharge",
    # 誤飲の文脈フラグ（onion/chocolate と同型のゲート設計 — 「おもちゃの破片を
    # 飲み込んでしまい」が急性胃腸炎に誤誘導されていた）
    "飲み込んでしま": "foreign_body_ingestion",
    "誤飲し": "foreign_body_ingestion",
    "誤飲を": "foreign_body_ingestion",
    "おもちゃを飲み": "foreign_body_ingestion",
    "おもちゃを食べ": "foreign_body_ingestion",
    "異物を飲み": "foreign_body_ingestion",
    "石を飲み": "foreign_body_ingestion",
    "ボールを飲み": "foreign_body_ingestion",
    "靴下を食べ": "foreign_body_ingestion",
    "ひもを飲み": "foreign_body_ingestion",
    # フェレットECE等の緑色粘液便（「緑色の粘液のような下痢」）
    "緑色の粘液": "diarrhea_green",
    # 猫SCC: 「かさぶたになって治らない」（既存は「できて治らない」形のみ）
    "かさぶたになって治ら": "non_healing_wound",
    # 両生類の浮遊障害（「水に浮いてしまいます」— 浮いてしま形が不一致だった）
    "水に浮い": "buoyancy_problems",
}

# --- 縮約形「〜てる/〜でる」と完全形「〜ている/〜でいる」の相互補完 ---
# 口語エイリアスの多くは縮約形（「目が揺れてる」）のみ登録されており、
# 完全形（「目が揺れている」）の入力を取りこぼしていた（125キーで欠落）。
# 双方向に自動生成することで、どちらの形で入力されても同じ症状IDに解決する。
for _k, _v in list(SYMPTOM_ALIASES.items()):
    if _k.endswith("てる") or _k.endswith("でる"):
        SYMPTOM_ALIASES.setdefault(_k[:-1] + "いる", _v)
    elif _k.endswith("ている") or _k.endswith("でいる"):
        SYMPTOM_ALIASES.setdefault(_k[:-2] + "る", _v)
del _k, _v

# --- い形容詞の連用形（〜く）自動生成 ---
# 「体が冷たい」は登録済みでも「体が冷たくて動かない」の連用形が取りこぼされる
# ギャップが監査ラウンドで繰り返し検出されてきた（赤く/白く/小さく/熱く…）。
# い で終わるキーから く 形を自動生成する。い形容詞では常に正しい活用
# （赤い→赤く）で、い が形容詞語尾でないキー（例: めまい→めまく）から生成される
# 形は実文に出現しないため照合されず無害。否定内容エイリアス（食欲がない等）も
# 「食欲がなくなった」の形を拾えるようになる。setdefault のためキュレート済みの
# 既存マッピングは決して上書きしない。


def _shadows_curated_prefix(variant: str, target: str) -> bool:
    """生成キーが、より短いキュレート済みキー（別ID）を最長一致で影にする場合 True。

    例: 「甲羅が柔らかい」→soft_bones から く形「甲羅が柔らかく」を生成すると、
    キュレート済み語幹「甲羅が柔らか」→soft_shell（別ID）より長く、最長一致で
    キュレートの意図を上書きしてしまう。既存の接頭辞キーが別IDを指す場合は
    生成しない（同一IDなら生成してよい — 単なる冗長キー）。
    """
    for i in range(3, len(variant)):
        prefix = variant[:i]
        existing = SYMPTOM_ALIASES.get(prefix)
        if existing is not None and existing != target:
            return True
    return False


for _k, _v in list(SYMPTOM_ALIASES.items()):
    if len(_k) >= 3 and _k.endswith("い"):
        _variant = _k[:-1] + "く"
        if not _shadows_curated_prefix(_variant, _v):
            SYMPTOM_ALIASES.setdefault(_variant, _v)
del _k, _v

# --- 〜ている キーの て語幹自動生成 ---
# 「吐いている」は登録済みでも「吐いていて」「吐いており」「吐いてばかり」の
# 接続形が取りこぼされる。ている/でいる で終わるキーから て/で 語幹を生成する。
# 安全ガード: (a) 語幹に漢字を1文字以上含む（かな only の短語幹は誤爆リスク）、
# (b) 語幹3文字以上、(c) 一般語の接尾に一致する危険語幹はブロック
# （「張って」は頑張って/引っ張って/見張って に部分一致するため除外 —
# 主語付きの「お腹が張って」等はブロックされない）。
_TE_STEM_BLOCKLIST = frozenset(
    {
        "張って",
        "出て",
        "して",
        "来て",
        "きて",
        "行って",
        "入って",
        "なって",
        "取って",
        "とって",
        "持って",
        "見て",
        "当てて",
    }
)


def _has_kanji(s: str) -> bool:
    return any("一" <= ch <= "鿿" for ch in s)


for _k, _v in list(SYMPTOM_ALIASES.items()):
    if _k.endswith("ている") or _k.endswith("でいる"):
        _stem = _k[:-2]  # 「〜ている」→「〜て」
        if len(_stem) >= 3 and _has_kanji(_stem) and _stem not in _TE_STEM_BLOCKLIST:
            SYMPTOM_ALIASES.setdefault(_stem, _v)
del _k, _v

# --- 助詞「が」⇄「も」バリアント自動生成 ---
# 複数症状を並べる飼い主入力では2つ目以降の症状が「も」で導入される
# （「餌を食べません。糞**も**小さくなっています」）が、キーは「糞が小さく」の
# が形のみで不一致だった。が を含むキーから も 形を生成する（意味は同一）。
for _k, _v in list(SYMPTOM_ALIASES.items()):
    # 助詞の が のみ置換: 「ながら」の が・「〜がる」動詞語尾（上がる/痛がる）は除外
    # （旧実装は「鳴きながらいきむ」→「鳴きなもらいきむ」のような無意味キーを生成していた）
    _m = re.search(r"(?<!な)が(?![らりるれろっ])", _k) if len(_k) >= 4 else None
    if _m:
        _variant = _k[: _m.start()] + "も" + _k[_m.end() :]
        if not _shadows_curated_prefix(_variant, _v):
            SYMPTOM_ALIASES.setdefault(_variant, _v)
del _k, _v

# --- てる⇄ている 双方向補完の最終パス ---
# 上の派生生成（も形等）で新たに生まれた てる/ている 終わりのキーにも
# 縮約⇄完全形の双子を補完する（生成順序に依存しない不変条件として維持）
for _k, _v in list(SYMPTOM_ALIASES.items()):
    if _k.endswith("てる") or _k.endswith("でる"):
        SYMPTOM_ALIASES.setdefault(_k[:-1] + "いる", _v)
    elif _k.endswith("ている") or _k.endswith("でいる"):
        SYMPTOM_ALIASES.setdefault(_k[:-2] + "る", _v)
del _k, _v
