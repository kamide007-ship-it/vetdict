"""Shared constants for the diagnostic chat system."""

import re

_GENERIC_SPECIES = [
    "dog",
    "cat",
    "rabbit",
    "hamster",
    "chinchilla",
    "guinea_pig",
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
]

SPECIES_LABELS = {
    "dog": {"ja": "犬", "en": "Dog"},
    "cat": {"ja": "猫", "en": "Cat"},
    "horse": {"ja": "馬", "en": "Horse"},
    "rabbit": {"ja": "ウサギ", "en": "Rabbit"},
    "hamster": {"ja": "ハムスター", "en": "Hamster"},
    "chinchilla": {"ja": "チンチラ", "en": "Chinchilla"},
    "guinea_pig": {"ja": "モルモット", "en": "Guinea Pig"},
    "ferret": {"ja": "フェレット", "en": "Ferret"},
    "hedgehog": {"ja": "ハリネズミ", "en": "Hedgehog"},
    "sugar_glider": {"ja": "フクロモモンガ", "en": "Sugar Glider"},
    "degu": {"ja": "デグー", "en": "Degu"},
    "bird": {"ja": "鳥", "en": "Bird"},
    "parakeet": {"ja": "インコ", "en": "Parakeet"},
    "parrot": {"ja": "オウム", "en": "Parrot"},
    "reptile": {"ja": "爬虫類", "en": "Reptile"},
    "tortoise": {"ja": "リクガメ", "en": "Tortoise"},
    "snake": {"ja": "ヘビ", "en": "Snake"},
    "lizard": {"ja": "トカゲ", "en": "Lizard"},
    "amphibian": {"ja": "両生類", "en": "Amphibian"},
    "fish": {"ja": "魚", "en": "Fish"},
    "cattle": {"ja": "牛", "en": "Cattle"},
    "sheep": {"ja": "羊", "en": "Sheep"},
    "exotic_other": {"ja": "その他エキゾチック", "en": "Other Exotic"},
}

# --- Species detection from free-text chat input -------------------------------
# Veterinarians type the species inline ("猫 多飲多尿 体重減少", "5yo dog PU/PD"),
# so the chat must infer the species from the message rather than silently
# defaulting to dog. Multi-character/specific terms are listed before single
# kanji so that an earlier, more specific match wins on ties.
_SPECIES_KEYWORDS_EN = [
    ("puppy", "dog"),
    ("canine", "dog"),
    ("doggy", "dog"),
    ("dog", "dog"),
    ("kitten", "cat"),
    ("feline", "cat"),
    ("kitty", "cat"),
    ("cat", "cat"),
    ("foal", "horse"),
    ("equine", "horse"),
    ("pony", "horse"),
    ("mare", "horse"),
    ("stallion", "horse"),
    ("gelding", "horse"),
    ("thoroughbred", "horse"),
    ("horse", "horse"),
    ("bunny", "rabbit"),
    ("rabbit", "rabbit"),
    ("hamster", "hamster"),
    ("guinea pig", "guinea_pig"),
    ("guinea-pig", "guinea_pig"),
    ("chinchilla", "chinchilla"),
    ("ferret", "ferret"),
    ("hedgehog", "hedgehog"),
    ("sugar glider", "sugar_glider"),
    ("sugar-glider", "sugar_glider"),
    ("degu", "degu"),
    ("budgerigar", "parakeet"),
    ("budgie", "parakeet"),
    ("parakeet", "parakeet"),
    ("cockatiel", "parrot"),
    ("macaw", "parrot"),
    ("cockatoo", "parrot"),
    ("parrot", "parrot"),
    ("tortoise", "tortoise"),
    ("turtle", "tortoise"),
    ("gecko", "lizard"),
    ("iguana", "lizard"),
    ("lizard", "lizard"),
    ("reptile", "reptile"),
    ("salamander", "amphibian"),
    ("newt", "amphibian"),
    ("frog", "amphibian"),
    ("amphibian", "amphibian"),
    ("goldfish", "fish"),
    ("betta", "fish"),
    ("guppy", "fish"),
    ("koi", "fish"),
    ("fish", "fish"),
    ("cattle", "cattle"),
    ("heifer", "cattle"),
    ("heifers", "cattle"),
    ("calf", "cattle"),
    ("calves", "cattle"),
    ("sheep", "sheep"),
    ("lambs", "sheep"),
    ("ewe", "sheep"),
    ("ewes", "sheep"),
    ("snake", "snake"),
    ("bird", "bird"),
]

_SPECIES_KEYWORDS_JA = [
    ("フクロモモンガ", "sugar_glider"),
    ("モモンガ", "sugar_glider"),
    ("ハリネズミ", "hedgehog"),
    ("ハムスター", "hamster"),
    ("モルモット", "guinea_pig"),
    ("ギニアピッグ", "guinea_pig"),
    ("チンチラ", "chinchilla"),
    ("フェレット", "ferret"),
    ("デグー", "degu"),
    ("セキセイインコ", "parakeet"),
    ("インコ", "parakeet"),
    ("オウム", "parrot"),
    ("リクガメ", "tortoise"),
    ("両生類", "amphibian"),
    ("爬虫類", "reptile"),
    ("ヤモリ", "lizard"),
    ("イグアナ", "lizard"),
    ("トカゲ", "lizard"),
    ("イモリ", "amphibian"),
    ("カエル", "amphibian"),
    ("サラブレッド", "horse"),
    ("競走馬", "horse"),
    ("仔馬", "horse"),
    ("子馬", "horse"),
    ("熱帯魚", "fish"),
    ("金魚", "fish"),
    ("メダカ", "fish"),
    ("グッピー", "fish"),
    ("ベタ", "fish"),
    ("文鳥", "bird"),
    ("小鳥", "bird"),
    ("ラビット", "rabbit"),
    ("うさぎ", "rabbit"),
    ("ウサギ", "rabbit"),
    ("仔犬", "dog"),
    ("子犬", "dog"),
    ("わんちゃん", "dog"),
    ("ワンちゃん", "dog"),
    ("仔猫", "cat"),
    ("子猫", "cat"),
    ("にゃんこ", "cat"),
    ("ねこ", "cat"),
    ("ネコ", "cat"),
    ("いぬ", "dog"),
    ("イヌ", "dog"),
    ("ウマ", "horse"),
    ("ヘビ", "snake"),
    ("へび", "snake"),
    ("猫", "cat"),
    ("犬", "dog"),
    ("馬", "horse"),
    ("兎", "rabbit"),
    ("鳥", "bird"),
    ("亀", "tortoise"),
    ("蛇", "snake"),
    ("鯉", "fish"),
    ("魚", "fish"),
    ("乳牛", "cattle"),
    ("子牛", "cattle"),
    ("肉牛", "cattle"),
    ("牛", "cattle"),
    ("子羊", "sheep"),
    ("ひつじ", "sheep"),
    ("ヒツジ", "sheep"),
    ("羊", "sheep"),
]

# Compounds where a species kanji is part of an unrelated word (false positives).
# 2026-10 第42回: 種キーワードが症状語に含まれ、ユーザーが選んだ動物種を
# 誤って上書きしていた（「皮膚がベタベタ」→魚[ベタ]、「肉球に亀裂」→リクガメ、
# 「蛇行して歩く」→ヘビ、「馬尾症候群」→馬、「狂犬病ワクチン」→犬、
# 「焼き鳥の串を食べた」→鳥）。ひらがな「うま」は うまく/うまれつき と
# 衝突するため種キーワードから除外した（ウマ/馬 は引き続き検出）。
_JA_BLOCKED_COMPOUNDS = (
    "猫背",
    "犬歯",
    "海馬",
    "河馬",
    "馬鹿",
    "馬力",
    "鳥肌",
    "魚の目",
    "魚鱗癬",
    "ベタベタ",
    "ベタつ",
    "ベタッ",
    "ベタ付",
    "亀裂",
    "亀頭",
    "蛇行",
    "馬尾",
    "狂犬病",
    "焼き鳥",
    "焼鳥",
    "兎唇",
    "ヘビー",
    # 牛乳・牛肉など、食べ物や別の言葉に入る「牛」は患畜ではない。
    # 「牛乳」は「牛乳房炎」「牛乳頭腫」と重なるため、下の正規表現で扱う。
    "牛肉",
    "牛脂",
    "牛皮",
    "牛骨",
    "牛革",
    "牛すじ",
    "牛スジ",
    "牛筋",
    "牛レバー",
    "牛タン",
    "牛アキレス",
    "牛ひき",
    "牛ミンチ",
    "牛ガム",
    "牛ひづめ",
    "牛タンパク",
    "牛由来",
    "牛血清",
    "牛初乳",
    "牛丼",
    "牛蒡",
    "牛歩",
    "蝸牛",
    "海牛",
    # 羊肉・羊毛・羊水など。「山羊」は別の動物。
    "山羊",
    "羊肉",
    "子羊肉",
    "羊毛",
    "羊水",
    "羊膜",
    "羊皮",
    "羊羹",
    "羊脂",
    "羊革",
    "羊歯",
    "羊腸",
    "羊乳",
    "羊赤血球",
    "羊由来",
    "ひつじ雲",
    "羊の肉",
    "羊のミルク",
    "羊毛布",
)

_JA_COW_MILK = re.compile(r"牛乳(?![房頭熱])")

_EN_KEYWORD_PATTERNS = [(re.compile(r"\b" + re.escape(kw) + r"\b"), sp) for kw, sp in _SPECIES_KEYWORDS_EN]
# "cow's milk" in a diet history is food, not the patient.
_EN_KEYWORD_PATTERNS.append(
    (re.compile(r"\bcows?\b(?!['\u2019]?s?[\s-]+milk\b(?! (?:fever|drop|yield|production)))"), "cattle")
)
# "lamb and rice", "lamb-based diet" and similar are food, not the patient.
_EN_KEYWORD_PATTERNS.append(
    (
        re.compile(
            r"\blamb\b(?!(?:[\s-]+|, )(?:and|&|or|meat|based|flavou?red?|diet|food|kibble|chops?|bones?|lung|treats?|meal|protein|recipe|formula)\b)"
        ),
        "sheep",
    )
)
_EN_KEYWORD_PATTERNS.append((re.compile(r"\brams?\b"), "sheep"))


def detect_species_from_text(message):
    """Infer the patient species from free-text chat input.

    Returns a supported species id (e.g. "cat", "horse") or ``None`` when no
    species keyword is present. The earliest match in the message wins so that
    a leading species token ("猫 …", "dog …") takes precedence; kanji that are
    part of unrelated compounds (e.g. 犬歯 = canine tooth) are ignored.
    """
    if not message or not isinstance(message, str):
        return None
    lower = message.lower()

    blocked_ranges = []
    for compound in _JA_BLOCKED_COMPOUNDS:
        start = 0
        while True:
            j = message.find(compound, start)
            if j == -1:
                break
            blocked_ranges.append((j, j + len(compound)))
            start = j + 1
    blocked_ranges.extend(m.span() for m in _JA_COW_MILK.finditer(message))

    def _is_blocked(pos, length):
        return any(a <= pos and pos + length <= b for a, b in blocked_ranges)

    best = None  # (position, -length, species)
    for pattern, sp in _EN_KEYWORD_PATTERNS:
        m = pattern.search(lower)
        if m:
            cand = (m.start(), -(m.end() - m.start()), sp)
            if best is None or cand < best:
                best = cand
    for kw, sp in _SPECIES_KEYWORDS_JA:
        start = 0
        while True:
            idx = message.find(kw, start)
            if idx == -1:
                break
            if not _is_blocked(idx, len(kw)):
                cand = (idx, -len(kw), sp)
                if best is None or cand < best:
                    best = cand
                break
            start = idx + 1

    return best[2] if best else None
