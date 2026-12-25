"""Species-specific prognosis texts for diseases listed under several species.

What decides the outcome differs by species (gut stasis in hindgut fermenters,
heterophil granulomas in birds and reptiles, ambient temperature in ectotherms,
tumours in ferrets and hedgehogs), so one shared sentence is not used.
Drafts for review by a veterinarian: no doses, no citations.
"""

from __future__ import annotations

PROGNOSIS: dict[tuple[str, str], tuple[str, str]] = {}


def _p(name: str, **by_species: tuple[str, str]) -> None:
    for species, pair in by_species.items():
        PROGNOSIS[(name, species)] = pair


_p(
    "Rhinitis",
    hamster=(
        "鼻だけの軽い例は、床材と換気を直し、早く治療すれば良くなることが多い。体が小さく、肺炎に進むと数日で命に関わる。呼吸が苦しそうな例、体重が減っている例の予後は慎重。",
        "Mild disease limited to the nose usually improves with better bedding, ventilation and early treatment. In so small an animal, spread to the lungs can be fatal within days; laboured breathing or weight loss makes the prognosis guarded.",
    ),
    guinea_pig=(
        "ボルデテラや肺炎球菌などの細菌が関わると、肺炎へ進みやすい。食欲があるうちに治療を始めた例の予後は比較的良い。食べなくなると胃腸の動きが止まり、急に悪化する。ビタミンCの不足があると治りが遅れる。",
        "Bacteria such as Bordetella or pneumococci readily progress to pneumonia. Outcome is fairly good when treatment starts while the animal still eats. Once it stops eating, gut stasis follows and it can decline quickly. Vitamin C deficiency slows recovery.",
    ),
    chinchilla=(
        "砂浴びの砂や牧草のほこりが原因の例は、それを減らすと治まる。細菌感染や、上の歯の歯根が伸びて鼻に影響した例は長引く。歯が原因の例は、完治より症状の管理が目標になることが多い。",
        "Cases caused by bathing dust or hay dust settle when exposure is reduced. Bacterial infection, or elongated upper tooth roots affecting the nasal passages, runs a longer course; with dental causes the aim is often control rather than cure.",
    ),
    ferret=(
        "インフルエンザなどのウイルスによる例は、1〜2週間で回復することが多い。犬ジステンパーの初期にも鼻水が出て、その場合の予後は極めて悪い。発熱、目やに、足裏や顎の皮膚の変化がないかで、見通しが分かれる。",
        "Viral cases such as influenza usually recover in one to two weeks. Nasal discharge is also an early sign of canine distemper, for which the prognosis is grave; fever, ocular discharge and skin changes on the chin or foot pads separate the two.",
    ),
    hedgehog=(
        "低い室温やほこりが引き金の例は、保温と環境の改善、早い治療で良くなることが多い。丸まって症状を隠すため、発見が遅れやすい。肺炎を伴う例や、口や鼻の腫瘍が隠れている例の予後は悪い。",
        "Cases triggered by low room temperature or dust often improve with warmth, a cleaner environment and early treatment. Hedgehogs roll up and hide signs, so detection is often late. Pneumonia or an underlying oral or nasal tumour carries a poor prognosis.",
    ),
    sugar_glider=(
        "体が小さく、食べない時間が続くと低血糖と低体温に陥りやすい。食欲と活動が保たれた早期の例は、保温と治療で回復が見込める。呼吸の音や開口呼吸がある例は、入院管理でも予後は慎重。",
        "Because of their small size, a short period without food leads to hypoglycaemia and hypothermia. Early cases that still eat and move can recover with warmth and treatment. Noisy or open-mouth breathing makes the prognosis guarded even with hospital care.",
    ),
    parakeet=(
        "単純な細菌性の例は治療によく反応する。セキセイインコではビタミンA不足、クラミジア、マイコプラズマ、ダニが背景にあることがあり、原因を外すと再発する。気嚢や肺に広がった例の予後は慎重。",
        "Simple bacterial cases respond well. In budgerigars, vitamin A deficiency, Chlamydia, Mycoplasma or mites may lie behind the signs, and the disease recurs if the cause is missed. Spread to the air sacs or lungs makes the prognosis guarded.",
    ),
    parrot=(
        "早期の例は良くなることが多い。慢性化すると鼻の中に固い塊（鼻石）ができ、鼻孔や鼻甲介の変形が残って再発をくり返す。アスペルギルスなどの真菌が関わる例は、数か月の治療が要り、予後は慎重。",
        "Early cases usually improve. In chronic disease a hard plug (rhinolith) forms, leaving a deformed nostril and conchae and repeated relapses. Fungal involvement such as Aspergillus needs months of treatment and carries a guarded prognosis.",
    ),
    lizard=(
        "治り方は、その種に合った温度を保てるかに大きく左右される。温度と湿度を直した早期の例は回復が見込めるが、数週間かかる。変温動物は症状が出た時には進んでいることが多く、口の炎症や肺炎を伴う例の予後は慎重。",
        "Recovery depends heavily on keeping the species-appropriate temperature. Early cases can recover over several weeks once temperature and humidity are corrected. Disease is often advanced when signs appear in ectotherms, and concurrent stomatitis or pneumonia makes the prognosis guarded.",
    ),
    exotic_other=(
        "動物の種類で見通しが違うため、まず種ごとに多い原因を確かめる。原因が環境の刺激だけなら予後は良い。群れで飼う動物では、1頭を治しても感染源が残ると再発する。",
        "The outlook differs between the species in this group, so the causes common in the species concerned are checked first. It is good when environmental irritation is the only cause. In group-housed animals, treating one individual does not prevent recurrence while the source remains.",
    ),
)
_p(
    "Sinusitis",
    guinea_pig=(
        "細菌性の鼻炎や、上の臼歯の歯根の膿瘍から広がる例が多い。食欲を保てた早期の例は改善が見込める。膿が固く抜けにくいため、歯が原因の例は長引き、再発も多い。",
        "It often extends from bacterial rhinitis or an abscess of an upper cheek-tooth root. Early cases that keep eating can improve. Pus is thick and drains poorly, so tooth-related cases are prolonged and often recur.",
    ),
    chinchilla=(
        "上の臼歯の歯根が伸びる歯の病気が背景にある例では、根本の原因が残るため予後は慎重。歯に異常がない早期の感染は、治療に反応しうる。痛みで食べられないと、胃腸の動きの低下が重なる。",
        "When elongation of the upper cheek-tooth roots is the background, the underlying cause persists and the prognosis is guarded. Early infection without dental disease may respond. Pain that stops eating adds gut stasis.",
    ),
    ferret=(
        "ウイルス感染の後に起きた細菌性の例は、多くが治療に反応する。犬歯の根の感染が原因なら、抜歯で治ることがある。クリプトコックスなどの真菌や鼻の腫瘍では、予後は慎重から不良。",
        "Bacterial sinusitis after a viral infection mostly responds to treatment. If an infected canine root is the cause, extraction may cure it. With fungi such as Cryptococcus, or a nasal tumour, the prognosis is guarded to poor.",
    ),
)
_p(
    "Stomatitis",
    guinea_pig=(
        "臼歯の伸びすぎによる舌や頬の傷が原因の例は、歯を整えると食べ始めることが多いが、歯は伸び続けるため定期的な処置が要る。ビタミンC不足が原因なら、補給で数日から数週間で改善しうる。丸1日食べない例は緊急。",
        "When overgrown cheek teeth injure the tongue or cheeks, eating often resumes after dental correction, but the teeth keep growing and repeated care is needed. Vitamin C deficiency can improve over days to weeks with supplementation. A full day without eating is an emergency.",
    ),
    chinchilla=(
        "臼歯のとげによる傷だけなら、処置で良くなる。歯根まで伸びた歯の病気では、よだれと痛みをくり返し、完治は難しい。体重が落ち続ける例の予後は悪い。",
        "Ulcers from cheek-tooth spurs alone heal after correction. When the roots are also elongated, drooling and pain keep returning and cure is unlikely. Continuing weight loss indicates a poor prognosis.",
    ),
    ferret=(
        "歯石と歯周病による例は、歯科処置で改善が見込める。インスリノーマの低血糖で口を引っかいて傷ついた例や、腎臓病による潰瘍は、元の病気の経過で決まる。口の扁平上皮癌なら予後は悪い。",
        "Cases due to tartar and periodontal disease improve with dental treatment. Self-trauma from pawing at the mouth during insulinoma hypoglycaemia, or uraemic ulcers, follow the course of the underlying disease. Oral squamous cell carcinoma has a poor prognosis.",
    ),
    hedgehog=(
        "歯周病による例は、歯石の除去や抜歯で良くなる。ハリネズミの口のしこりは、歯肉の増殖や慢性の炎症が多いが、扁平上皮癌のこともあり、見た目では区別しにくい。治療しても腫れや出血が続く時は組織の検査が要り、癌であれば予後は悪い。",
        "Periodontal cases improve with scaling or extraction. Oral masses in hedgehogs are often gingival hyperplasia or chronic inflammation, but some are squamous cell carcinoma and look alike. Swelling or bleeding that persists despite treatment calls for tissue sampling; if it is carcinoma the prognosis is poor.",
    ),
    sugar_glider=(
        "甘い餌に偏った食事と歯石が背景にある例は、食事の見直しと歯科処置で改善する。顎の骨まで感染が及んだ例は、治療が長く予後は慎重。食べられない時間が続くと、低血糖で急に弱る。",
        "Cases linked to a sugary diet and tartar improve with dietary correction and dental care. Extension into the jaw bone means long treatment and a guarded prognosis. If the animal cannot eat, it weakens quickly from hypoglycaemia.",
    ),
    degu=(
        "臼歯の不正咬合による傷が主な原因で、処置の直後は良くなっても、数週間から数か月で再発しやすい。デグーは糖尿病になりやすく、血糖が高いと治りが遅い。牧草を食べ続けられるかが見通しを決める。",
        "Injury from cheek-tooth malocclusion is the main cause; improvement after correction is often followed by relapse within weeks to months. Degus are prone to diabetes, and high glucose slows healing. The outlook depends on whether the animal can keep eating hay.",
    ),
    parrot=(
        "カンジダや細菌による例は、早く治療すれば良くなることが多い。ビタミンA不足で口の粘膜が厚くなった例は、食事を直して数週間かかる。ポックスウイルスやトリコモナスで気道がふさがりかけた例の予後は慎重。",
        "Candidal or bacterial cases usually improve with early treatment. Thickened oral mucosa from vitamin A deficiency takes weeks to recover after dietary correction. When poxvirus or Trichomonas lesions threaten the airway, the prognosis is guarded.",
    ),
    exotic_other=(
        "歯が一生伸びる動物では歯の異常、豚や山羊ではウイルス性の水疱性の病気など、種類により原因と見通しが変わる。山羊や豚の口に水疱がある時は、口蹄疫などの届出の要る病気を先に除外する。食欲が戻れば予後は良い。",
        "Causes and outlook vary: dental disease in species with ever-growing teeth, viral vesicular disease in pigs and goats. When a pig or goat has oral vesicles, notifiable diseases such as foot-and-mouth disease must be ruled out first. The outlook is good once appetite returns.",
    ),
)
_p(
    "Cellulitis",
    guinea_pig=(
        "咬み傷や、顎のリンパ節の連鎖球菌感染から広がる例がある。膿が固く排膿しにくいため、切開や摘出まで行った例のほうが治りやすい。使える抗菌薬が限られ、薬による腸炎を起こすと予後は悪くなる。",
        "It may spread from bite wounds or streptococcal infection of the neck lymph nodes. Pus is thick, so cases that are opened or excised do better than those treated by drugs alone. Few antibiotics are safe, and antibiotic-associated enteritis worsens the prognosis.",
    ),
    hedgehog=(
        "針の間の傷は見つけにくく、広がってから気づくことが多い。限られた範囲なら、麻酔下の洗浄と抗菌薬で治りうる。治りの悪い腫れは腫瘍のことがあり、その場合の予後は腫瘍の種類で決まる。",
        "Wounds between the spines are hard to see and often found late. Localised disease can heal with cleaning under anaesthesia and antibiotics. A swelling that does not heal may be a tumour, and the prognosis then depends on its type.",
    ),
    sugar_glider=(
        "仲間との争いや自咬の傷から起こる。傷が浅いうちは治りやすいが、自咬が続くと再び悪化し、尾や指を失うことがある。ストレスの原因を除けるかどうかが、見通しを大きく左右する。",
        "It arises from fighting or self-inflicted wounds. Shallow wounds heal well, but continued self-mutilation reopens them and can cost the tail or digits. Whether the source of stress can be removed largely decides the outcome.",
    ),
)
_p(
    "Nephrocalcinosis",
    guinea_pig=(
        "カルシウムやビタミンDの多い餌、マグネシウムの不足が関わる。軽い例は餌を直せば進行が緩むが、沈着は残る。関節や血管にも石灰がたまる転移性石灰化を伴う例の予後は悪い。",
        "Diets high in calcium or vitamin D and low in magnesium are involved. Correcting the diet slows mild cases, but deposits remain. The prognosis is poor when metastatic calcification also affects joints and vessels.",
    ),
    ferret=(
        "腎嚢胞や慢性の腎臓病に伴って見つかることが多く、見通しは残った腎臓の働きで決まる。血液検査の値が安定している例は、数か月以上保てることがある。貧血や食欲不振が出た例の予後は悪い。",
        "It is often found alongside renal cysts or chronic kidney disease, and the outlook depends on remaining function. Animals with stable blood values may be maintained for months or longer; anaemia or loss of appetite indicates a poor prognosis.",
    ),
    hedgehog=(
        "ハリネズミの腎臓病は症状が乏しく、体重減少や飲水の増加で気づいた時には進んでいることが多い。そのため予後は慎重から不良。早く見つけた例では、輸液と食事の管理で生活の質を保つことが目標になる。",
        "Kidney disease in hedgehogs shows few signs and is often advanced by the time weight loss or increased drinking is noticed, so the prognosis is guarded to poor. When found early, the aim is to maintain quality of life with fluids and diet.",
    ),
    sugar_glider=(
        "カルシウムとリンの比が崩れた食事や、ビタミンDの与えすぎが背景にあることが多い。食事だけの異常で見つかった例は、修正で進行を抑えられる。後肢の弱りや骨折など骨の病気を伴う例では、両方の治療が要り予後は慎重。",
        "An unbalanced calcium-to-phosphorus ratio or excess vitamin D is often behind it. Cases found while only the diet is abnormal can be held by correcting it. When bone disease is also present (hind-limb weakness, fractures), both need treatment and the prognosis is guarded.",
    ),
    degu=(
        "デグーでは、高齢や糖尿病、カルシウムの多い餌が重なって起こりうる。糖尿病があると腎臓の障害が進みやすく、血糖の管理が見通しを左右する。尿が出にくい例では、尿石がないかを確かめる。",
        "In degus, old age, diabetes and calcium-rich feed may act together. Diabetes speeds renal damage, so glucose control influences the outcome. In animals passing little urine, urinary stones must be excluded.",
    ),
)
_p(
    "Muscle Wasting",
    guinea_pig=(
        "臼歯の病気で食べられないことが、いちばん多い原因の一つ。歯の処置と強制給餌で体重が戻り始めた例の予後は良い。ビタミンC不足による痛みも、補給で改善する。処置をくり返しても体重が減る例の予後は悪い。",
        "Inability to eat because of cheek-tooth disease is one of the commonest causes. The outlook is good once weight returns with dental care and assisted feeding, and pain from vitamin C deficiency also improves with supplementation. Continuing loss despite repeated treatment is a poor sign.",
    ),
    ferret=(
        "リンパ腫、インスリノーマ、副腎の病気、心筋症が背景にあることが多い。後肢の弱りがインスリノーマの低血糖によるものなら、治療で動きが戻る。リンパ腫が進んだ例では、筋肉が戻ることは期待しにくい。",
        "Lymphoma, insulinoma, adrenal disease or cardiomyopathy is often behind it. Hind-limb weakness due to insulinoma hypoglycaemia improves with treatment. In advanced lymphoma, recovery of muscle is unlikely.",
    ),
    hedgehog=(
        "ふらつき症候群（脱髄性の神経の病気）による例は進行性で、治す方法がない。34頭の調査では、発症から安楽死までの中央値は約50日で、治療による延命は確かめられていない。椎間板の病気、腫瘍、低体温による冬眠様の状態は見通しが違うため、区別が大切。",
        "In wobbly hedgehog syndrome, a demyelinating disease, wasting is progressive and there is no cure. In a series of 34 hedgehogs the median time from onset to euthanasia was about 50 days, and no treatment was shown to prolong survival. Disc disease, tumours and torpor from cold have a different outlook, so they must be told apart.",
    ),
    degu=(
        "歯の不正咬合と糖尿病が二つの大きな原因。歯が原因なら、処置で食べられる間は体重を保てる。糖尿病が原因なら、糖の多い餌をやめて初めて減少が止まる。両方ある例の予後は慎重。",
        "Malocclusion and diabetes are the two main causes. With dental disease, weight can be held while treatment keeps the animal eating. With diabetes, loss stops only after sugary food is withdrawn. The prognosis is guarded when both are present.",
    ),
)
_p(
    "Heatstroke",
    chinchilla=(
        "厚い毛のため熱を逃がせず、室温が27℃を超えると起こりうる。横に倒れる前に見つけて冷やせた例は助かることがある。横臥、血の混じる唾液や下痢がある例の死亡率は高い。回復後も数日は食欲と便の量を見る。",
        "The dense coat prevents heat loss, and it can occur once room temperature exceeds about 27 °C. Animals cooled before they collapse may survive. Recumbency, blood-stained saliva or diarrhoea carries a high mortality. Appetite and faecal output are watched for several days afterwards.",
    ),
)
_p(
    "Hyperthermia",
    parakeet=(
        "鳥は汗をかけず、口を開けた速い呼吸で熱を逃がす。翼を広げてあえぐ段階で涼しくできれば、多くは回復する。止まり木から落ちる、けいれんするなどの段階では、数十分で亡くなることがある。",
        "Birds cannot sweat and lose heat by rapid open-mouth breathing. Most recover if cooled at the stage of panting with wings held away from the body. Once the bird falls from the perch or convulses, death can follow within tens of minutes.",
    ),
    lizard=(
        "変温動物は自分で体温を下げられず、逃げ場のない日なたや故障した熱源で急に致死の温度に達する。動けるうちに涼しい場所へ移せた例は回復しうる。反応がない例、熱源によるやけどを伴う例の予後は悪い。",
        "Ectotherms cannot lower their own temperature, and full sun without shade or a faulty heat source quickly brings them to a lethal level. Those moved to a cooler place while still mobile may recover. Unresponsive animals, or those also burned by the heat source, have a poor prognosis.",
    ),
)
_p(
    "Heat Stroke",
    parrot=(
        "車内や直射日光の下のケージで起こることが多い。あえぎと翼を広げる姿勢だけなら、すぐに冷やせば回復が見込める。ふらつき、けいれん、意識の低下がある例では、脳や腎臓の障害が残り、数日後に亡くなることもある。",
        "It often happens in cars or in cages placed in direct sun. With only panting and held-out wings, prompt cooling usually allows recovery. Ataxia, seizures or dullness mean brain and kidney damage may persist, and death can occur days later.",
    ),
)
_p(
    "Keel Bone Deformity",
    bird=(
        "命に関わることは少なく、軽い曲がりなら飛翔や産卵に支障はない。止まり木の形や成長期の栄養を直しても、曲がりは戻らない。採卵鶏では、竜骨の骨折を伴うと痛みで動きと産卵が落ちる。",
        "It is rarely life-threatening, and mild curvature does not interfere with flight or laying. Correcting perch shape or growth-period nutrition does not straighten the bone. In laying hens, an accompanying keel fracture causes pain and reduces activity and egg production.",
    ),
    parakeet=(
        "見た目の曲がりだけで元気なセキセイインコは、普通に暮らせる。雌では、カルシウムの不足が続くと卵づまりの危険が高くなるため、骨の曲がりはその手がかりとして扱う。飛べない例では、痩せや腫瘍も調べる。",
        "A budgerigar with a curved keel but normal behaviour can live normally. In females, ongoing calcium deficiency raises the risk of egg binding, so the curvature is treated as a warning sign. If the bird cannot fly, wasting and tumours are also investigated.",
    ),
    parrot=(
        "ひな期に起きた曲がりは一生残るが、多くの飼い鳥で生活に支障はない。ヨウムなどで血中カルシウムが低い例では、けいれんや脚の変形も起こるため、その治療の成否が見通しを決める。",
        "Curvature acquired as a chick is permanent but seldom affects a companion parrot's life. In birds with low blood calcium, such as some grey parrots, seizures and limb deformity also occur, and the outcome depends on whether that is controlled.",
    ),
)
_p(
    "Hepatic Metabolic Disorder",
    parrot=(
        "種子に偏った餌と運動不足による脂肪肝が多い。食べている間に食事を切り替えられた例は、数か月で改善しうる。腹のふくらみ、呼吸の苦しさ、出血しやすさが出た例では、処置中の急死もあり予後は慎重から不良。",
        "Fatty liver from a seed-based diet and inactivity is common. Birds converted to a better diet while still eating may improve over months. With abdominal distension, dyspnoea or a bleeding tendency, sudden death during handling is possible and the prognosis is guarded to poor.",
    ),
    reptile=(
        "爬虫類は代謝が遅く、症状が出るまでに長い時間がかかるため、見つかった時には進んでいることが多い。適温を保って強制給餌を続け、自分で食べ始めた例は回復が見込める。回復には数か月単位の時間が要る。",
        "Because reptile metabolism is slow, signs take a long time to appear and the disease is often advanced when found. Animals that start eating by themselves under correct temperature and assisted feeding can recover, but it takes months.",
    ),
    tortoise=(
        "冬眠の後に食べない例で見つかることが多い。黄疸様の緑色の尿酸や強い脱水がなく、入院で食べ始めた例の予後は比較的良い。食道チューブで数か月給餌して回復する例もある。冬眠前の体重不足は再発の要因になる。",
        "It is often found in tortoises that do not eat after hibernation. The outlook is fairly good without green-stained urates or severe dehydration and when eating resumes in hospital. Some recover after months of oesophageal tube feeding. Low weight before hibernation predisposes to recurrence.",
    ),
    snake=(
        "肥満のヘビが長く絶食した後に起こることがある。季節や脱皮による正常な拒食と違い、体重が落ち続ける。早く気づいて給餌を助けた例は回復しうるが、吐き戻しや衰弱がある例の予後は悪い。",
        "It may follow prolonged fasting in an obese snake. Unlike normal seasonal or pre-shed fasting, weight keeps falling. Early recognition and assisted feeding can lead to recovery, but regurgitation or debility carries a poor prognosis.",
    ),
    exotic_other=(
        "山羊では妊娠末期のケトーシス、ミニ豚では肥満、魚では脂の多い餌など、種類で背景が違う。背景を直せる段階なら回復しうる。妊娠末期の山羊で起立できなくなった例は、母子とも予後が悪い。",
        "The background differs: ketosis of late pregnancy in goats, obesity in miniature pigs, fatty feeds in fish. Recovery is possible while that background can still be corrected. In late-pregnant goats that can no longer stand, the prognosis is poor for both dam and kids.",
    ),
)
_p(
    "Gastrointestinal Inflammatory Disease",
    parrot=(
        "細菌、カンジダ、寄生虫による例は、原因に合う治療で良くなることが多い。未消化の種子が便に出て体重が減る例では、ボルナウイルスによる前胃拡張症が疑われ、その場合の予後は悪い。",
        "Bacterial, candidal and parasitic cases usually improve with specific treatment. Undigested seed in the droppings with weight loss raises suspicion of bornavirus-associated proventricular dilatation disease, for which the prognosis is poor.",
    ),
    reptile=(
        "寄生虫や不適切な温度による例は、駆虫と適温で数週間かけて改善しうる。クリプトスポリジウムでは有効な治療が乏しく、予後は悪い。アメーバ症は進行が速く、同居の個体にも広がる。",
        "Cases due to parasites or incorrect temperature can improve over weeks with deworming and proper heat. Cryptosporidiosis has little effective treatment and a poor prognosis. Amoebiasis progresses fast and spreads to in-contact animals.",
    ),
    tortoise=(
        "果物の多い餌や繊維の不足で腸内の発酵が乱れた例は、草を中心の餌に戻すと落ち着く。回虫や鞭毛虫が多い例も、駆虫で改善しうる。ヘルペスウイルスの感染や、長く食べていない例では予後は慎重。",
        "Cases where fruit-rich, low-fibre feeding has upset gut fermentation settle on return to a grass-based diet, and heavy roundworm or flagellate burdens can improve with treatment. Herpesvirus infection or prolonged anorexia makes the prognosis guarded.",
    ),
    exotic_other=(
        "若い豚や山羊では、下痢による脱水が数時間から1日で命に関わるため、輸液の早さで結果が変わる。成体の軽い例の予後は良い。群れで続けて出る時は、感染症として隔離と原因の検査を優先する。",
        "In young pigs and goats, dehydration from diarrhoea can be fatal within hours to a day, so outcome depends on how soon fluids are given. Mild disease in adults has a good prognosis. When several animals in a group are affected, isolation and testing for infectious causes come first.",
    ),
)
