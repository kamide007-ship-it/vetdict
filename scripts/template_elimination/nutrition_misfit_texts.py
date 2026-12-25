"""Disease-specific replacements for text that had been stamped with the generic
*nutritional imbalance* template although the disease is not a nutritional one
(e.g. persistent right aortic arch, "once the nutrient imbalance is corrected").

Key: base English name (no parenthesis), optionally ``name|species``.
Fields: P prognosis, V prevention, S clinical signs, T transmission, C causes,
H pathophysiology. Value: (Japanese, English). No doses, no citations: these are
draft texts for review by a veterinarian.
"""

from __future__ import annotations

import json
from pathlib import Path

from nutrition_misfit_prognosis import PROGNOSIS  # noqa: I001

Pair = tuple[str, str]

TEXTS: dict[str, dict[str, Pair]] = {}


def _add(name: str, **fields: Pair) -> None:
    TEXTS[name] = fields


# --------------------------------------------------------------------- dog
_add(
    "Persistent Right Aortic Arch",
    P=(
        "手術を受けた子犬の多くで、吐き戻しは治まるか大きく減る。食道の拡張は手術の後も残ることが多いが、それだけで見通しが悪いとは言えない。一方で、症状が残って食事の工夫を続ける例や、手術の後の数か月に誤嚥性肺炎などで亡くなる例もある。術後も立位での給餌と、肺炎の早期発見が要る。手術をしない場合、食道の拡張が進み、予後は悪い。",
        "In most puppies regurgitation resolves or improves greatly after surgery. Oesophageal dilation often remains afterwards, but on its own it does not mean a poor outcome. Some dogs keep signs and need long-term feeding changes, and some die or are euthanased within the first months, for example because of aspiration pneumonia. Upright feeding and early detection of pneumonia remain important after surgery. Without surgery the dilation progresses and the prognosis is poor.",
    ),
    S=(
        "離乳して固形食に変わる頃から、食後すぐに未消化の食べ物を吐き戻す。食欲はあるのに体重が増えず、同腹の子犬より小さい。"
        "食後に頸の付け根がふくらむことがある。咳・発熱・呼吸が速い場合は、誤嚥性肺炎を疑う。",
        "From weaning onto solid food, undigested food is regurgitated soon after eating. Appetite is good but the puppy fails to gain weight and is "
        "smaller than its littermates. The neck may bulge after meals. Cough, fever or rapid breathing suggest aspiration pneumonia.",
    ),
    T=(
        "感染しない。胎子期の大動脈弓の発生異常による先天性の病気。ジャーマン・シェパードやアイリッシュ・セターなどで多く、遺伝の関与が疑われる。",
        "Not contagious. A congenital defect of aortic arch development in the fetus. German Shepherds and Irish Setters are over-represented and a "
        "hereditary component is suspected.",
    ),
)
_add(
    "Hypertrophic Osteodystrophy",
    P=(
        "軽症から中等症では、予後は良いことが多い。成長板が閉じるまでは、再発をくり返す子犬がいる。高熱・食欲廃絶・起立不能を伴う重症型では、予後は慎重に見る。骨の変形が残ることや、命に関わることがある。",
        "The prognosis is usually good in mild to moderate cases. Some puppies relapse until the growth plates close. In severe forms with high fever, anorexia and inability to stand the prognosis is guarded; permanent bone deformity can remain and some cases are fatal.",
    ),
    S=(
        "急速に成長する大型犬の子犬で、手首の上（橈骨・尺骨の遠位）や足首の上が左右とも腫れて熱をもち、触ると強く痛がる。"
        "跛行、動きたがらない、立てない、発熱、元気・食欲の低下がみられる。",
        "In rapidly growing large-breed puppies, the distal radius/ulna and distal tibia are swollen, warm and very painful on both sides. Lameness, "
        "reluctance to move or stand, fever, lethargy and poor appetite are seen.",
    ),
    T=(
        "犬から犬へうつることは確認されていない。原因は不明で、成長の速い大型犬・超大型犬の子犬に起こる。",
        "Dog-to-dog transmission has not been shown. The cause is unknown; it occurs in fast-growing large- and giant-breed puppies.",
    ),
)
_add(
    "Weimaraner Hypertrophic Osteodystrophy",
    P=(
        "治療に早く反応し、成長とともに治まる子犬が多い。きょうだい犬にもHODがある子犬では、再発が多いと報告されている。非ステロイド性抗炎症薬だけでは治まらない例もあり、反応が乏しければ治療を見直す。高熱や多臓器の症状が続く例では、命に関わることがあり、慎重に見る。",
        "Many puppies respond quickly to treatment and recover as they mature. Relapse is reported more often in puppies whose littermates are also affected. Some cases do not settle on non-steroidal anti-inflammatory drugs alone, so treatment is reviewed when the response is poor. Cases with persistent high fever or multi-organ signs can be fatal, so the prognosis is guarded.",
    ),
    S=(
        "ワイマラナーの子犬で、四肢の骨端近くの腫れと強い痛み、高熱、起立困難が急に現れる。下痢、呼吸器の症状、皮膚の膿疱など、骨以外の症状を伴うことがある。"
        "ワクチン接種の後に始まった例が報告されている。同腹の複数の子犬に起こることがある。",
        "Weimaraner puppies suddenly develop swelling and severe pain near the growth plates, high fever and difficulty standing. Signs outside the "
        "skeleton such as diarrhoea, respiratory signs or skin pustules may occur. Onset after vaccination has been reported, and several littermates "
        "may be affected.",
    ),
    T=(
        "感染は確認されていない。同腹の子犬に集まることから、遺伝的な素因と免疫の異常の関与が疑われる。",
        "Transmission has not been shown. Clustering within litters suggests a hereditary predisposition and immune dysregulation.",
    ),
)
_add(
    "Fanconi Syndrome",
    P=(
        "原因と腎機能で変わる。ジャーキーなどの食品・薬剤・中毒による後天性の例は、原因を除くと回復することがある。遺伝性の例は治らないが、重炭酸と電解質の補正を続け、定期的に血液ガスと腎機能を調べると、長く生きる犬が多い。バセンジーが中心の60頭の調査では、診断後の生存期間の中央値は約5年で、寿命は大きく縮まなかった。腎不全や重い代謝性アシドーシスに進むと、予後は悪い。",
        "Depends on the cause and renal function. Acquired cases caused by foods such as jerky treats, drugs or toxins may recover once the cause is removed. The inherited form is not curable, but many dogs live for years with ongoing bicarbonate and electrolyte correction and regular monitoring of blood gases and renal function. In a survey of 60 dogs, mostly Basenjis, median survival after diagnosis was about 5 years and lifespan was not substantially shortened. Progression to renal failure or severe metabolic acidosis carries a poor prognosis.",
    ),
    V=(
        "遺伝性の例は、バセンジーなど素因のある犬種で、遺伝子検査の結果を見て交配を決める。素因のある犬種では、尿糖を定期的に調べると早く見つかる。"
        "後天性の例は、腎毒性のある薬の使用中に腎機能と尿を調べ、原因の疑われるジャーキー類のおやつを避ける。",
        "For the inherited form, use genetic testing when planning matings in predisposed breeds such as the Basenji; periodic urine glucose checks allow "
        "early detection. For the acquired form, monitor renal function and urine during nephrotoxic drug therapy and avoid jerky-type treats that have "
        "been implicated.",
    ),
    S=(
        "多飲・多尿、体重減少、元気の低下、筋力の低下。血糖は正常なのに尿糖が出ることが手がかりになる。進むと脱水、食欲不振、嘔吐がみられる。",
        "Polyuria/polydipsia, weight loss, lethargy and muscle weakness. Glucosuria with normal blood glucose is the key clue. Dehydration, anorexia and "
        "vomiting appear as it progresses.",
    ),
    T=(
        "感染しない。バセンジーでは遺伝する。ほかの犬種では、薬剤・中毒・感染症などによる腎尿細管の障害で後天的に起こる。",
        "Not contagious. Inherited in the Basenji; in other dogs it is acquired through tubular injury from drugs, toxins or infection.",
    ),
    C=(
        "近位尿細管の再吸収の障害による。遺伝性はバセンジーに多い。後天性の原因には、ゲンタマイシンなどのアミノグリコシド系抗菌薬、期限切れのテトラサイクリン、"
        "重金属、レプトスピラ症、銅関連性肝症、ジャーキー類のおやつがある。",
        "Failure of proximal tubular reabsorption. The inherited form is most common in the Basenji. Acquired causes include aminoglycosides such as "
        "gentamicin, outdated tetracycline, heavy metals, leptospirosis, copper-associated hepatopathy and jerky-type treats.",
    ),
    H=(
        "近位尿細管が、ブドウ糖・アミノ酸・リン・重炭酸・カリウムなどを再吸収できず、尿に失う。そのため血糖が正常でも尿糖が出る。"
        "重炭酸の喪失で代謝性アシドーシス、カリウムの喪失で筋力低下が起こる。浸透圧利尿で多尿となり、水を多く飲む。進むと腎不全に至ることがある。",
        "The proximal tubule fails to reabsorb glucose, amino acids, phosphate, bicarbonate and potassium, which are lost in urine. Glucosuria therefore "
        "occurs with normal blood glucose. Bicarbonate loss causes metabolic acidosis and potassium loss causes weakness. Osmotic diuresis leads to "
        "polyuria and compensatory polydipsia. Renal failure may follow.",
    ),
)
_add(
    "Phosphofructokinase",
    P=(
        "治す方法はないが、発作の誘因を避ければ、日常生活を送れる犬が多い。激しい運動・興奮・暑さでの過呼吸を避けることが要になる。"
        "重い溶血の発作では、貧血や腎障害で命に関わることがある。",
        "There is no cure, but many dogs live a near-normal life if triggers are avoided: strenuous exercise, excitement and panting in the heat. "
        "A severe haemolytic crisis can be life-threatening through anaemia or renal injury.",
    ),
    S=(
        "運動・興奮・激しいあえぎの後に、赤褐色の尿、黄疸、元気の低下、発熱がみられる。発作の間は、軽い貧血だけのことが多い。運動を嫌う、筋肉がけいれんする犬もいる。",
        "After exercise, excitement or heavy panting: red-brown urine, jaundice, lethargy and fever. Between episodes there is often only mild anaemia. "
        "Some dogs are exercise-intolerant or have muscle cramps.",
    ),
    T=(
        "感染しない。常染色体劣性遺伝で、両親から変異を1つずつ受け継いだ犬が発症する。",
        "Not contagious. Autosomal recessive: dogs that inherit one mutated copy from each parent are affected.",
    ),
    C=(
        "筋型ホスホフルクトキナーゼ（PFKM）遺伝子の変異による遺伝病。イングリッシュ・スプリンガー・スパニエル、アメリカン・コッカー・スパニエルなどにみられる。"
        "発作の誘因は、激しい運動、興奮、過呼吸である。",
        "An inherited disease caused by a mutation in the muscle-type phosphofructokinase (PFKM) gene, seen in English Springer Spaniels, American Cocker "
        "Spaniels and others. Crises are triggered by strenuous exercise, excitement and hyperventilation.",
    ),
)
_add(
    "Pyruvate Kinase Deficiency",
    P=(
        "犬では予後が悪い。慢性の溶血性貧血が続き、骨髄線維症・骨硬化症や、鉄の沈着による肝不全が進む。寿命は短くなり、数年で亡くなる例が多いが、犬種で差がある。ウエスト・ハイランド・ホワイト・テリアでは、貧血に適応して長く生きる例もある。輸血などの支持療法は、進行を止めない。",
        "Poor in dogs. Chronic haemolytic anaemia continues while myelofibrosis/osteosclerosis and iron-related liver failure progress. Lifespan is shortened, often to a few years, but it varies by breed; some West Highland White Terriers adapt to the anaemia and live longer. Supportive care such as transfusion does not stop progression.",
    ),
    S=(
        "若い犬で、粘膜が白い、疲れやすい、運動を嫌う、成長が遅い。脾臓・肝臓の腫れ、頻脈、心雑音、軽い黄疸がみられる。貧血はゆっくり進むため、重い数値の割に元気なことがある。",
        "Young dogs show pale mucous membranes, fatigue, exercise intolerance and slow growth, with enlarged spleen and liver, tachycardia, a heart murmur "
        "and mild jaundice. Because anaemia develops slowly, dogs may look brighter than the numbers suggest.",
    ),
    T=(
        "感染しない。常染色体劣性遺伝で、両親から変異を1つずつ受け継いだ犬が発症する。",
        "Not contagious. Autosomal recessive: dogs that inherit one mutated copy from each parent are affected.",
    ),
    C=(
        "赤血球のピルビン酸キナーゼをつくるPKLR遺伝子の変異による遺伝病。バセンジー、ビーグル、ウエスト・ハイランド・ホワイト・テリアなどで報告がある。"
        "赤血球がエネルギーをつくれず、早く壊れる。",
        "An inherited disease caused by mutations in the PKLR gene, which encodes red-cell pyruvate kinase. Reported in Basenjis, Beagles, West Highland "
        "White Terriers and others. Red cells cannot make enough energy and are destroyed early.",
    ),
)
# ------------------------------------------------------- rabbit / hamster
_add(
    "Bladder Sludge",
    P=(
        "軽い例は、水分を増やし、食事のカルシウムを見直し、膀胱を洗浄すると、良くなることが多い。再発しやすいため、管理を続ける。"
        "結石や尿道の閉塞、腎障害があると、予後は慎重になる。",
        "Mild cases usually improve with more water intake, a review of dietary calcium and bladder flushing. Recurrence is common, so management must "
        "continue. Stones, urethral obstruction or renal disease make the prognosis guarded.",
    ),
    V=(
        "水を十分に飲ませる（皿と給水器の併用、葉物野菜）。成兎ではチモシーなどのイネ科の牧草を主にし、アルファルファとカルシウム補助食品を避ける。"
        "運動の機会を増やし、肥満を防ぐ。トイレを清潔にし、排尿を我慢させない。",
        "Encourage drinking (bowl plus bottle, leafy greens). Feed adults mainly grass hay such as timothy; avoid alfalfa and calcium supplements. "
        "Provide exercise, prevent obesity and keep the litter area clean so urine is not retained.",
    ),
    C=(
        "ウサギは食事中のカルシウムを多く吸収し、余りを尿に出す。カルシウムの多い食事、飲水の不足、運動不足、肥満、痛みや脊椎の病気で膀胱を空にできないことが重なり、カルシウムの沈殿がたまる。",
        "Rabbits absorb much of their dietary calcium and excrete the excess in urine. Calcium-rich diets, low water intake, inactivity, obesity and "
        "incomplete bladder emptying due to pain or spinal disease combine so that calcium sediment builds up.",
    ),
)
_add(
    "Cannibalism of Kits",
    P=(
        "食べられた仔は助からないが、母兎の健康と次の繁殖への影響は少ないことが多い。初産やストレスによる例は、環境を整えると次の出産で起こらないことがある。"
        "くり返す母兎は、繁殖から外すことを考える。",
        "Affected kits are lost, but the doe's health and later breeding are usually little affected. Cases linked to a first litter or stress may not "
        "recur once the environment is improved. Does that repeat the behaviour should be considered for removal from breeding.",
    ),
    V=(
        "出産前から静かな場所に置き、巣箱と十分な巣材を早めに用意する。出産の前後は、のぞき込みや仔への接触を控え、犬・猫やほかの兎を近づけない。"
        "妊娠中・授乳中は、水を切らさず、食事を十分に与える。死んだ仔は早く取り除く。",
        "Keep the doe in a quiet place and provide a nest box and ample nesting material well before kindling. Avoid inspecting or handling kits around "
        "birth and keep dogs, cats and other rabbits away. Never let water run out and feed adequately during pregnancy and lactation. Remove dead kits "
        "promptly.",
    ),
)
_add(
    "Hibernation Attempt",
    P=(
        "早く気づき、ゆっくり温めた例は、回復することが多い。低体温が長く続いた例、高齢、ほかの病気がある例では、死亡の危険が高い。回復後も、低血糖と脱水に注意する。",
        "Good if noticed early and rewarmed gradually. Prolonged hypothermia, old age or concurrent disease carry a high risk of death. Watch for "
        "hypoglycaemia and dehydration after recovery.",
    ),
    V=(
        "室温を一定に保ち、夜間や冬の冷え込みを防ぐ（5℃を下回ると冬眠に入りやすい）。1日の明るい時間を一定にし、巣材と食べ物・水を切らさない。動かない個体は、死んだと決めつけず、体温と呼吸を確かめる。",
        "Keep the room temperature steady and prevent night-time or winter chills (hibernation is likely below 5 °C). Keep day length constant and never let bedding, food or water run out. Do not assume an immobile hamster is dead; check for warmth and breathing.",
    ),
    C=(
        "室温の低下、日照時間の短縮、食べ物や水の不足が引き金になり、体温と代謝が大きく下がる。飼育下では、備えのないまま低体温に陥るため危険である。",
        "Triggered by low room temperature, shortened day length or lack of food and water, with a marked fall in body temperature and metabolism. In "
        "captivity the animal is not prepared for it and slips into dangerous hypothermia.",
    ),
)
_add(
    "Pericarditis",
    P=(
        "慎重から不良。小さな体のため、見つかった時には進んでいることが多い。心膜液がたまり心タンポナーデになると、急に悪化して死亡することがある。",
        "Guarded to poor. In such a small animal the disease is often advanced when found. Pericardial effusion with cardiac tamponade can cause sudden "
        "deterioration and death.",
    ),
    V=(
        "確実な予防法はない。呼吸器感染や咬傷などの細菌感染を早く治療し、同居個体とのけんかを避け、床材を清潔に保つ。呼吸が速い、動かない時は、早めに受診する。",
        "There is no sure prevention. Treat bacterial infections such as respiratory disease and bite wounds early, avoid fighting between cage mates and "
        "keep bedding clean. Seek care early for rapid breathing or inactivity.",
    ),
)
_add(
    "Neonatal Mortality",
    P=(
        "死亡した仔は戻らないが、原因を直せば、次の出産での生存は改善することが多い。残った仔は、母親が育てているか、保温と授乳が足りているかで決まる。",
        "Losses in the litter cannot be reversed, but survival in later litters usually improves once the cause is corrected. For surviving pups the "
        "outcome depends on maternal care, warmth and milk intake.",
    ),
    V=(
        "出産前にケージを掃除し、巣材を十分に入れ、出産後は少なくとも7日、巣に触らない。静かで暗めの場所に置き、オスを分ける。室温の低下を防ぎ、水と食事を切らさない。若すぎる、または高齢のメスの繁殖を避ける。",
        "Clean the cage and provide ample nesting material before birth, then leave the nest undisturbed for at least 7 days. Keep the cage quiet and dim and separate the male. Prevent chilling and never let food or water run out. Avoid breeding very young or old females.",
    ),
)
# ------------------------------------------------ shared small-animal names
_add(
    "Rhinitis",
    P=(
        "刺激物やアレルギーによる軽い鼻炎は、環境を直すと良くなることが多い。細菌感染は、早く治療すれば予後は良いが、慢性化や再発もある。"
        "肺炎に進んだ例、食べられなくなった例では、慎重に見る。",
        "Mild rhinitis from irritants or allergy usually improves once the environment is corrected. Bacterial cases do well if treated early but may "
        "become chronic or recur. The prognosis is guarded if pneumonia develops or the animal stops eating.",
    ),
    V=(
        "換気を良くし、アンモニア・ほこり・煙・香りの強い物を避ける。床材はほこりの少ない物を選び、こまめに替える。その動物に合う温度と湿度を保つ。"
        "新しく迎えた個体は、しばらく分けて様子を見る。くしゃみや鼻汁がある個体は離す。",
        "Ventilate well and avoid ammonia, dust, smoke and strong scents. Use low-dust bedding, changed often, and keep temperature and humidity suitable "
        "for the species. Quarantine new arrivals and separate animals that sneeze or have nasal discharge.",
    ),
)
_add(
    "Rhinitis|bird",
    P=TEXTS["Rhinitis"]["P"],
    V=(
        "換気を良くし、ほこり・煙・調理の煙・スプレー類を避ける。ケージを清潔にし、適度な湿度を保つ。種子だけの食事はビタミンA不足から粘膜を弱くするため、ペレットと緑黄色野菜を取り入れる。"
        "新しく迎えた鳥は分け、クラミジアなどの検査を考える。",
        "Ventilate well and avoid dust, smoke, cooking fumes and aerosols. Keep the cage clean and the humidity moderate. All-seed diets can weaken mucosa "
        "through vitamin A deficiency, so include pellets and dark-green or orange vegetables. Quarantine new birds and consider testing for Chlamydia.",
    ),
)
_add(
    "Rhinitis|lizard",
    P=TEXTS["Rhinitis"]["P"],
    V=(
        "種に合う温度勾配と湿度を保つ。低温、湿りすぎ、乾きすぎは、呼吸器の病気を招く。換気を確保し、床材を清潔に保つ。新しく迎えた個体は分けて飼い、鼻汁や開口呼吸があれば早めに受診する。",
        "Maintain a species-appropriate temperature gradient and humidity; cold, overly damp or overly dry conditions predispose to respiratory disease. "
        "Ensure ventilation and clean substrate. Quarantine new animals and seek care early for nasal discharge or open-mouth breathing.",
    ),
)
_add(
    "Sinusitis",
    P=(
        "早く原因を見つけて治療すれば、改善することが多い。慢性化した例や、歯根の感染が原因の例は、長い治療が要り、再発もある。食べられない状態が続くと、予後は悪くなる。",
        "Often improves if the cause is found and treated early. Chronic cases and those caused by tooth-root infection need long treatment and may recur. "
        "Prolonged failure to eat worsens the prognosis.",
    ),
    V=(
        "鼻炎と歯の病気を早く治療する。定期的に口と歯を調べる。換気を良くし、ほこりとアンモニアを減らす。ストレスと急な温度の変化を避け、くしゃみや鼻汁のある個体は離す。",
        "Treat rhinitis and dental disease early and have the mouth and teeth checked regularly. Ventilate well, reduce dust and ammonia, avoid stress and "
        "sudden temperature changes, and separate animals with sneezing or nasal discharge.",
    ),
)
_add(
    "Stomatitis",
    P=(
        "原因を除き、痛みを抑えて食べられるようになれば、良くなることが多い。歯の病気、腎臓病、腫瘍、免疫の低下が背景にあると、長引いたり再発したりする。食べない時間が長いほど、全身の状態が悪くなる。",
        "Usually improves once the cause is removed, pain is controlled and the animal eats again. Underlying dental disease, renal disease, neoplasia or "
        "immunosuppression makes it persistent or recurrent. The longer the animal does not eat, the worse its general condition.",
    ),
    V=(
        "定期的に口の中と歯を調べ、歯の伸びすぎや歯周病を早く治療する。とがった物や刺激物をかじらせない。食器と飲み水を清潔に保つ。よだれ、食べこぼし、口を気にするしぐさがあれば、早めに受診する。",
        "Check the mouth and teeth regularly and treat overgrown teeth or periodontal disease early. Prevent chewing of sharp or caustic items and keep "
        "bowls and water clean. Seek care early for drooling, dropping food or pawing at the mouth.",
    ),
)
_add(
    "Stomatitis|parrot",
    P=TEXTS["Stomatitis"]["P"],
    V=(
        "食器と飲み水を毎日洗い、傷みやすい食べ物を残さない。種子に偏らない食事でビタミンAの不足を防ぐ。カンジダ、トリコモナス、ポックスウイルスなどの感染を早く調べ、新しく迎えた鳥は分ける。",
        "Wash food and water dishes daily and remove perishable food. Avoid all-seed diets to prevent vitamin A deficiency. Test early for infections such "
        "as Candida, Trichomonas and poxvirus, and quarantine new birds.",
    ),
)
_add(
    "Oral Ulceration",
    P=(
        "軽い外傷や刺激による潰瘍は、原因を除くと治ることが多い。腎臓病による尿毒症、消化管の病気、歯の病気が背景にある例は、その病気の経過で決まる。",
        "Ulcers from minor trauma or irritants usually heal once the cause is removed. When uraemia, gastrointestinal or dental disease is behind them, the "
        "outcome follows that disease.",
    ),
    V=(
        "刺激物や電気コード、とがったおもちゃをかじらせない。定期的に歯を調べる。中高齢では血液検査で腎機能を調べる。よだれ、歯ぎしり、口を前肢でかくしぐさがあれば、早めに受診する。",
        "Prevent access to caustic substances, cables and sharp toys. Have the teeth checked regularly and screen renal function in middle-aged and older "
        "ferrets. Seek care early for drooling, tooth grinding or pawing at the mouth.",
    ),
)
_add(
    "Cellulitis",
    P=(
        "早く抗菌薬の治療を始め、傷を処置すれば、多くは良くなる。膿瘍や組織の壊死、敗血症に進むと、予後は慎重から不良になる。",
        "Most cases do well when antibacterial therapy and wound care start early. Progression to abscess, tissue necrosis or sepsis makes the prognosis "
        "guarded to poor.",
    ),
    V=(
        "けんかによる咬傷を防ぎ、相性の悪い個体を分ける。床材を清潔で乾いた状態に保ち、ケージのとがった部分をなくす。小さな傷も、早く洗って様子を見る。腫れ、熱感、痛みがあれば、早めに受診する。",
        "Prevent bite wounds by separating incompatible animals. Keep bedding clean and dry and remove sharp cage edges. Clean and watch even small wounds, "
        "and seek care early for swelling, heat or pain.",
    ),
    C=(
        "咬傷、とがった物による傷、注射や手術の創、足底皮膚炎などから、ブドウ球菌・レンサ球菌・パスツレラなどの細菌が皮下に入り、広がって起こる。不衛生な床材と免疫の低下が危険を高める。",
        "Bacteria such as Staphylococcus, Streptococcus or Pasteurella enter the subcutis through bites, punctures, injection or surgical wounds or "
        "pododermatitis, and spread. Dirty bedding and immunosuppression increase the risk.",
    ),
)
_add(
    "Nephrocalcinosis",
    P=(
        "腎臓に沈着したカルシウムは、元に戻りにくい。早く見つかり、原因を直せた例は、進行を抑えられることがある。腎不全の症状が出た例では、予後は慎重から不良。",
        "Calcium already deposited in the kidney rarely clears. If found early and the cause is corrected, progression may be slowed. Once signs of renal "
        "failure appear the prognosis is guarded to poor.",
    ),
    V=(
        "水をいつでも十分に飲めるようにする。カルシウム、リン、ビタミンDのとりすぎを避け、補助食品は獣医師に相談して使う。中高齢では、血液検査と尿検査で腎機能を定期的に調べる。",
        "Provide water at all times. Avoid excess calcium, phosphorus and vitamin D, and use supplements only on veterinary advice. Check renal function by "
        "blood and urine tests regularly in middle-aged and older animals.",
    ),
)
_add(
    "Muscle Wasting",
    P=(
        "元の病気で決まる。歯の病気、痛み、治療できる感染が原因なら、治療と栄養の支えで筋肉は戻りうる。進んだ腫瘍、腎不全、心不全、進行性の神経の病気が原因なら、予後は悪い。",
        "Depends on the underlying disease. Muscle can recover with treatment and nutritional support when dental disease, pain or a treatable infection is "
        "responsible. Advanced neoplasia, renal or cardiac failure, or progressive neurological disease carry a poor prognosis.",
    ),
    V=(
        "毎週体重をはかり、減り始めを早く見つける。歯、関節、腎臓の検査を定期的に受ける。十分に動ける広さを用意する。食べる量が減ったら、早めに受診する。",
        "Weigh weekly to detect loss early. Have teeth, joints and kidneys checked regularly and provide enough space to move. Seek care early when food "
        "intake falls.",
    ),
    C=(
        "多くは、ほかの病気の結果として起こる。歯の病気などで食べられない、慢性の感染、腎臓病、心臓病、腫瘍、関節や神経の病気で動かないことが主な原因である。高齢による筋肉の減少もある。",
        "Usually the result of another disease: inability to eat (e.g. dental disease), chronic infection, renal or heart disease, neoplasia, or disuse "
        "from joint or neurological disease. Age-related muscle loss also occurs.",
    ),
)
_add(
    "Thyroid Hyperplasia",
    P=(
        "甲状腺機能亢進を伴う例も、薬で症状を抑えられれば、良い状態を保てることが多い。治療をやめると再発する。腫瘍化、心臓の病気、著しい削痩があると、予後は慎重になる。",
        "Even with hyperthyroidism, many animals keep a good quality of life while signs are controlled medically; signs return if treatment stops. "
        "Neoplastic change, heart disease or marked wasting make the prognosis guarded.",
    ),
    V=(
        "確実な予防法はない。中高齢では、体重・食欲・心拍数の変化に注意し、頸の触診を定期的に受ける。よく食べるのにやせる時は、甲状腺ホルモンを調べる。",
        "There is no sure prevention. In middle-aged and older animals watch weight, appetite and heart rate and have the neck palpated regularly. Measure "
        "thyroid hormone if the animal loses weight despite a good appetite.",
    ),
    C=(
        "中高齢で、甲状腺の濾胞細胞が増えて起こる。増えた組織がホルモンを出しすぎると、甲状腺機能亢進症になる。増殖が始まる理由は分かっていない。腺腫や癌との区別が要る。",
        "Follicular cells of the thyroid proliferate in middle-aged and older animals; when the tissue over-produces hormone, hyperthyroidism results. Why "
        "the proliferation begins is unknown. It must be distinguished from adenoma and carcinoma.",
    ),
)
_HEAT_P = (
    "早く冷やし、短い時間で体温が戻った例は、回復することがある。41℃を超える高体温が続いた例、けいれん、意識の低下、血便、出血傾向がある例は、死亡率が高い。"
    "回復したように見えても、数日は腎臓・肝臓・消化管の障害に注意する。",
    "Animals cooled early, with rapid return to normal temperature, may recover. Prolonged temperature above 41 °C, seizures, reduced consciousness, bloody "
    "stools or bleeding carry a high mortality. Watch for renal, hepatic and gastrointestinal injury for several days even if the animal seems recovered.",
)
_add(
    "Heatstroke",
    P=_HEAT_P,
    V=(
        "室温をおよそ18〜26℃、湿度を低めに保つ。夏はエアコンを使い、停電や故障に備える。直射日光の当たる場所や閉めきった車内に置かない。大理石や金属の冷える板を置き、水を切らさない。",
        "Keep the room at about 18-26 °C with low humidity. Use air conditioning in summer and plan for power failure. Never leave a chinchilla in direct sun or a closed car. Provide a cool stone or metal plate and constant water.",
    ),
)
_add(
    "Hyperphosphatemia",
    P=(
        "原因で決まる。急性の腎障害や脱水で、治療に反応する例は良くなることがある。慢性腎不全による例は、進行を遅らせる治療になり、予後は慎重から不良。",
        "Depends on the cause. Acute kidney injury or dehydration that responds to treatment may resolve. With chronic renal failure treatment only slows "
        "progression and the prognosis is guarded to poor.",
    ),
    V=(
        "水を切らさず、脱水を防ぐ。リンの多い食べ物に偏らせない。腎毒性のある薬は、獣医師の指示で使う。中高齢では、腎機能とカルシウム・リンを定期的に調べる。",
        "Provide constant water and prevent dehydration. Avoid diets dominated by phosphorus-rich foods. Use nephrotoxic drugs only under veterinary "
        "direction, and check renal function, calcium and phosphorus regularly in older animals.",
    ),
)
_add(
    "Hyperphosphatemia|reptile",
    P=(
        "食事や紫外線の不足による例は、早く直せば良くなることが多い。進んだ腎臓病による例は、予後が悪い。カルシウムとリンの値が両方高いと、臓器の石灰化が進みやすい。",
        "Cases due to diet or lack of UVB often improve if corrected early. Advanced renal disease carries a poor prognosis. When calcium and phosphorus are "
        "both high, soft-tissue mineralisation is more likely.",
    ),
    V=(
        "種に合うカルシウムとリンの比の食事を与え、UVBライトを適切な距離と期間で使う。温浴や水場で水分を十分にとらせる。種に合う温度を保つ。定期的に血液検査で腎機能を調べる。",
        "Feed a diet with a suitable calcium:phosphorus ratio for the species and use UVB lamps at the right distance, replaced on schedule. Ensure hydration "
        "by soaking or water access, keep appropriate temperatures and check renal function by blood tests regularly.",
    ),
)
_add(
    "Nasal Discharge",
    P=(
        "原因で決まる。環境の刺激による例は、環境を直すと良くなる。細菌感染は、早く治療すれば良いことが多い。歯根の病気が原因の例と、肺炎を伴う例は、長引きやすい。",
        "Depends on the cause. Irritant-related discharge resolves when the environment is corrected. Bacterial infection usually responds to early treatment. "
        "Tooth-root disease or pneumonia tends to run a longer course.",
    ),
    V=(
        "換気を良くし、ほこりとアンモニアを減らす。砂浴びの砂はほこりの少ない物を選び、時間を限る。歯を定期的に調べる。湿気と温度の急な変化を避け、鼻汁のある個体は離す。",
        "Ventilate well and reduce dust and ammonia. Use low-dust bathing sand for limited periods. Have the teeth checked regularly, avoid humidity and "
        "sudden temperature changes, and separate animals with nasal discharge.",
    ),
)
_add(
    "Disseminated Idiopathic Myofasciitis",
    P=(
        "不良。従来は、多くが死亡または安楽死となってきた。早く見つけて免疫を抑える治療などを行い、回復した例の報告もあるが、数は少ない。",
        "Poor. Historically most affected ferrets have died or been euthanised. Recovery after early recognition and immunosuppressive-based treatment has been "
        "reported, but in few animals.",
    ),
    S=(
        "若いフェレットに、抗菌薬に反応しない高熱、強い元気の低下、動きたがらない、触ると痛がる、後肢の力が入らない、食欲不振が急に現れる。血液検査では、好中球の著しい増加がみられることが多い。",
        "Young ferrets suddenly develop high fever unresponsive to antibiotics, marked lethargy, reluctance to move, pain on handling, hindlimb weakness and "
        "anorexia. Marked neutrophilia is common on blood tests.",
    ),
    T=(
        "フェレットからフェレットへうつることは確認されていない。原因は分かっていない。",
        "Ferret-to-ferret transmission has not been shown. The cause is unknown.",
    ),
    C=(
        "原因は不明。免疫の異常が疑われているが、確かめられていない。主に18か月齢より若いフェレットに起こる。",
        "Unknown. An immune-mediated mechanism is suspected but unproven. It mainly affects ferrets younger than about 18 months.",
    ),
)
_add(
    "Aortic Thrombosis",
    P=(
        "不良。フェレットではまれで、背景に心臓病があることが多い。後肢の血流が戻らない例、低体温、心不全を伴う例では、特に悪い。歩けるまで回復しても、再発の危険が残る。",
        "Poor. It is rare in ferrets and usually associated with heart disease. Absent return of hindlimb blood flow, hypothermia or heart failure make it "
        "worse. Even with recovery of walking, the risk of recurrence remains.",
    ),
)
_add(
    "Hedgehog Balloon Syndrome",
    P=(
        "皮下の空気を抜き、原因の傷が治れば、予後は良いことが多い。再び空気がたまる例では、くり返しの処置や手術が要る。肺の損傷や敗血症を伴う例は、慎重に見る。",
        "Usually good once the subcutaneous air is removed and the causative wound heals. Re-accumulation may require repeated drainage or surgery. Cases with "
        "lung injury or sepsis are guarded.",
    ),
    V=(
        "確実な予防法はない。落下、挟まれ、回し車の事故、けんかによる外傷を防ぐ。体がふくらむ、丸くなれない、呼吸が荒い時は、すぐに受診する。",
        "There is no sure prevention. Avoid trauma from falls, crushing, wheel accidents and fights. Seek care at once if the body balloons, the hedgehog cannot "
        "curl up or breathing is laboured.",
    ),
    C=(
        "皮下に空気がたまって起こる。外傷による肺や気道の損傷、皮膚の傷からの空気の流入、ガスをつくる細菌の感染が考えられている。原因が分からない例もある。",
        "Air accumulates under the skin. Trauma to the lung or airway, air entering through a skin wound and gas-producing bacterial infection are proposed "
        "causes; in some cases no cause is found.",
    ),
)
_add(
    "Quill Loss",
    P=(
        "原因で決まる。ダニや皮膚糸状菌症は、治療すれば針が生えそろうことが多い。若い個体の生え替わりは、自然に終わる。腫瘍や全身の病気が背景にある例は、慎重に見る。",
        "Depends on the cause. Mites and dermatophytosis usually respond to treatment and quills regrow. Quilling in youngsters ends naturally. Cases with "
        "neoplasia or systemic disease are guarded.",
    ),
    V=(
        "床材を清潔に保ち、新しく迎えた個体は皮膚検査をして分けて飼う。皮膚の乾燥を防ぎ、洗いすぎない。フケ、かゆみ、針の根元の赤みがあれば、早めに皮膚検査を受ける。",
        "Keep bedding clean; skin-test and quarantine new hedgehogs. Avoid dry skin and over-bathing. Have the skin tested early if there is scale, itching or "
        "redness at the quill base.",
    ),
    C=(
        "疥癬などのダニの寄生と皮膚糸状菌症が多い。ほかに細菌性皮膚炎、アレルギー、皮膚の乾燥、腫瘍、全身の病気がある。若い個体では、正常な針の生え替わりでも抜ける。",
        "Mite infestation and dermatophytosis are common causes. Others include bacterial dermatitis, allergy, dry skin, neoplasia and systemic disease. In young "
        "hedgehogs normal quill replacement also causes shedding.",
    ),
)
# ------------------------------------------------------------------- birds
_add(
    "Keel Bone Deformity",
    P=(
        "曲がった竜骨は元に戻らないが、日常生活に支障がない鳥が多い。骨が軟らかい段階で見つかれば、進行を止められる。ほかの骨の変形や骨折、産卵の障害があると、慎重に見る。",
        "A bent keel does not straighten, but most birds live normally. If found while bones are still soft, progression can be stopped. Other bone deformity, "
        "fractures or egg-laying problems make the prognosis more guarded.",
    ),
    V=(
        "育雛期の挿し餌は、カルシウムとビタミンD3を満たす配合の物を使う。成鳥は、種子だけの食事を避け、ペレットを主にする。UVBを含む光を当てる。硬い床や細すぎる止まり木で胸を圧迫しないようにする。",
        "Use hand-feeding formulas that supply adequate calcium and vitamin D3. In adults avoid all-seed diets and base the diet on pellets. Provide light "
        "containing UVB, and avoid pressure on the breast from hard floors or unsuitable perches.",
    ),
    C=(
        "成長期のカルシウム・ビタミンD3の不足や、カルシウムとリンの比の乱れで骨が軟らかくなり、体重や止まり木の圧迫で竜骨が曲がる。骨折の治り方の異常や、生まれつきの変形もある。",
        "Inadequate calcium or vitamin D3, or a poor calcium:phosphorus ratio during growth, softens the bone, and body weight or perch pressure bends the keel. "
        "Malunion after fracture and congenital deformity also occur.",
    ),
)
_add(
    "Gastrointestinal Obstruction",
    P=(
        "部分閉塞は、早く見つけて輸液や排出を促す治療を行えば、良くなることがある。反応しない例は、内視鏡や手術が要る。完全閉塞、穿孔、鉛や亜鉛の中毒を伴う例では、危険が高い。",
        "Partial obstruction may resolve with early fluid therapy and medical management. Non-responders need endoscopy or surgery. Complete obstruction, "
        "perforation or lead/zinc toxicosis carry a high risk.",
    ),
    V=(
        "ひも、布の繊維、ゴム、金属片、コードなど、飲み込める物をなくす。おもちゃは、ほつれや欠けを定期的に調べる。放鳥中は目を離さない。便が減る、吐く、元気がない時は、すぐに受診する。",
        "Remove items that can be swallowed: string, fabric fibres, rubber, metal pieces and cords. Check toys regularly for fraying or breakage and supervise "
        "time out of the cage. Seek care at once if droppings decrease or the bird vomits or is lethargic.",
    ),
)
_add(
    "Reproductive Metabolic Disease",
    P=(
        "原因で決まる。産卵の続きすぎによる低カルシウム血症は、早く治療すれば良いことが多い。卵詰まり、卵黄性腹膜炎、骨折を伴う例は、慎重に見る。産卵を抑えないと、再発しやすい。",
        "Depends on the cause. Hypocalcaemia from excessive laying usually responds to early treatment. Egg binding, yolk peritonitis or fractures make the "
        "prognosis guarded. Recurrence is likely unless laying is controlled.",
    ),
    V=(
        "産卵をくり返させない。明るい時間を短くし、巣になる物や発情をうながす相手・おもちゃを除く。産卵する鳥には、カルシウムと紫外線を十分に与える。体重と産卵の回数を記録する。",
        "Prevent repeated laying: shorten day length and remove nest-like items and stimulating mates or toys. Provide laying birds with adequate calcium and UV "
        "light. Record body weight and the number of eggs.",
    ),
)
_add(
    "Feather Follicle Cyst",
    P=(
        "嚢胞を毛包ごと完全に切除できた例は、予後が良い。切開して中身を出すだけでは、再発しやすい。多発する鳥では、別の毛包に新しくできることがある。",
        "Good when the cyst is completely removed with its follicle. Lancing and emptying alone often leads to recurrence. Birds with multiple cysts may develop "
        "new ones in other follicles.",
    ),
    V=(
        "素因のある系統や、多発する個体を繁殖に使わない。羽をかじる行動や翼のけがを防ぎ、伸びかけの羽を無理に抜かない。しこりを見つけたら、小さいうちに受診する。",
        "Do not breed from predisposed lines or birds with multiple cysts. Prevent feather damaging behaviour and wing injuries, and do not pull growing "
        "feathers. Have lumps examined while they are small.",
    ),
    S=(
        "翼・尾・背などの皮下に、だ円形の硬いふくらみができる。中に、巻いた羽と黄白色のチーズ状の物がたまる。大きくなると、出血、かさぶた、二次感染、つつく行動、飛びにくさがみられる。",
        "Oval, firm swellings under the skin of the wing, tail or back, filled with a coiled feather and yellowish-white caseous keratin. Larger cysts may bleed, "
        "crust, become infected, be picked at or interfere with flight.",
    ),
    T=(
        "感染しない。遺伝的な素因、毛包の外傷、感染の後などに起こる。",
        "Not contagious. It follows hereditary predisposition, follicle trauma or previous infection.",
    ),
    C=(
        "伸びる羽が皮膚の外に出られず、毛包の中で巻いて、角質とともにたまる。カナリアの一部の系統には遺伝的な素因がある。セキセイインコなどでは、羽をかじる、抜く、翼のけがなどの毛包の損傷がきっかけになる。",
        "A growing feather fails to emerge and coils inside the follicle with keratin. Some canary lines are genetically predisposed; in budgerigars and other "
        "birds follicle damage from feather chewing, plucking or wing trauma is a trigger.",
    ),
)
_add(
    "Cere Hypertrophy",
    P=(
        "発情期のメスのセキセイインコの褐色の肥厚は、多くが無害で、予後は良い。鼻孔をふさいだ例も、角質を軟らかくして除くと良くなる。"
        "オスの蝋膜が褐色に変わった時は、精巣腫瘍の疑いがあり、その予後は慎重になる。",
        "Brown thickening in hen budgerigars in breeding condition is usually harmless and the prognosis is good; blocked nostrils improve once the keratin is "
        "softened and removed. In a male, a cere that turns brown suggests a testicular tumour, for which the prognosis is guarded.",
    ),
    V=(
        "メスでは、明るい時間を短くし、巣になる物を除いて、発情の続きすぎを防ぐ。鼻孔がふさがっていないかを見る。無理にはがさない。オスの蝋膜の色が変わったら、早めに受診する。",
        "In hens, avoid prolonged breeding condition by shortening day length and removing nest-like items. Check that the nostrils are open and do not pull the "
        "tissue off. Have a male examined early if the cere changes colour.",
    ),
    S=(
        "蝋膜が褐色になり、厚く、かさかさになる。角のように伸びることもある。鼻孔をふさぐと、呼吸の音、口を開けた呼吸がみられる。元気と食欲は、ふつう変わらない。",
        "The cere becomes brown, thick and crusty, sometimes forming horn-like growths. If the nostrils are blocked there may be noisy or open-mouth breathing. "
        "General condition and appetite are usually normal.",
    ),
    T=(
        "感染しない。性ホルモンの影響で起こる。疥癬（トリヒゼンダニ）による蝋膜の変化はうつるため、区別が要る。",
        "Not contagious; it reflects sex-hormone influence. Cere changes caused by Knemidocoptes mites are contagious and must be distinguished.",
    ),
    C=(
        "エストロゲンの影響で、蝋膜の角質が増えて起こる。発情期のメスのセキセイインコに多い。オスでは、エストロゲンを出す精巣腫瘍が原因になりうる。",
        "Oestrogen increases keratin production in the cere. It is common in hen budgerigars in breeding condition; in males an oestrogen-secreting testicular "
        "tumour may be responsible.",
    ),
    H=(
        "エストロゲンが続いて高いと、蝋膜の表皮の角化が進み、角質がはがれずに積み重なる。色は褐色になり、厚みが増す。鼻孔の上に積もると、空気の通り道が狭くなる。",
        "Sustained oestrogen stimulation increases keratinisation of the cere epidermis, and keratin accumulates instead of shedding. The cere turns brown and "
        "thickens; build-up over the nostrils narrows the airway.",
    ),
)
_add(
    "Oviduct Prolapse",
    P=(
        "早く受診し、組織が湿っていて生きている例は、戻せることが多い。時間がたって乾燥・壊死した例、中に卵が残る例、くり返す例は、慎重から不良。産卵を抑えないと再発しやすい。",
        "Often reducible if seen early while the tissue is moist and viable. Drying or necrosis, a retained egg or repeated prolapse make the prognosis guarded "
        "to poor. Recurrence is likely unless laying is controlled.",
    ),
    V=(
        "産卵のくり返しを防ぐ（明るい時間を短くし、巣になる物を除く）。産卵する鳥には、カルシウムを十分に与え、肥満を防ぐ。いきみや、総排泄腔から赤い組織が出ているのを見たら、乾かさないようにしてすぐに受診する。",
        "Prevent repeated laying (shorter days, no nest-like items). Give laying birds adequate calcium and prevent obesity. If the bird strains or red tissue "
        "protrudes from the vent, keep it moist and seek care at once.",
    ),
)
_add(
    "Hematological Metabolic Disease",
    P=(
        "いくつもの病気を含む呼び名のため、予後は原因で決まる。鉛・亜鉛の中毒や出血など、治療できる原因なら良くなることがある。骨髄の病気や、重い肝臓・腎臓の病気が背景にあると、予後は悪い。",
        "This label covers several diseases, so prognosis depends on the cause. Treatable causes such as lead/zinc toxicosis or haemorrhage may resolve. Bone-marrow "
        "disease or severe liver or kidney disease carries a poor prognosis.",
    ),
    V=(
        "鉛・亜鉛を含む金具やおもちゃ、塗料を避ける。偏りのない食事を与える。定期的に健康診断と血液検査を受ける。粘膜が白い、出血が止まりにくい時は、早めに受診する。",
        "Avoid fittings, toys and paints containing lead or zinc. Feed a varied, balanced diet. Have regular health checks with blood tests, and seek care early for "
        "pale mucosa or prolonged bleeding.",
    ),
    C=(
        "血液の細胞や成分の異常をまとめた呼び名で、1つの原因はない。鉛・亜鉛の中毒、慢性の感染や炎症、出血、肝臓・腎臓の病気、ビタミンKや鉄の不足、骨髄の病気が原因になる。",
        "An umbrella term for abnormalities of blood cells or components, without a single cause. Lead/zinc toxicosis, chronic infection or inflammation, "
        "haemorrhage, liver or kidney disease, vitamin K or iron deficiency and bone-marrow disease can be responsible.",
    ),
)
_add(
    "Reproductive Inflammatory Disease",
    P=(
        "早く見つけ、抗菌薬などの治療に反応した例は、良くなることがある。卵黄性腹膜炎、敗血症、卵の残留を伴う例は、慎重から不良。卵管の障害が残ると、再発しやすい。",
        "May resolve when detected early and responsive to antibacterial and supportive treatment. Yolk peritonitis, sepsis or retained eggs make it guarded to poor. "
        "Residual oviduct damage predisposes to recurrence.",
    ),
    V=(
        "産卵の続きすぎを防ぐ。巣とケージを清潔に保つ。肥満を防ぎ、産卵する鳥にはカルシウムを十分に与える。おなかのふくらみ、いきみ、元気の低下があれば、早めに受診する。",
        "Prevent excessive laying. Keep nest and cage clean, prevent obesity and give laying birds adequate calcium. Seek care early for abdominal swelling, "
        "straining or lethargy.",
    ),
)
_add(
    "Systemic Inflammatory Response",
    P=(
        "慎重から不良。原因を早く見つけ、輸液・保温・感染の治療をすぐに始めた例ほど、助かる見込みがある。ショックや多臓器の障害に進むと、死亡率が高い。",
        "Guarded to poor. Survival is most likely when the cause is found early and fluids, warmth and treatment of infection start at once. Shock or multi-organ "
        "dysfunction carries a high mortality.",
    ),
    V=(
        "感染、外傷、やけどを早く治療する。ケージ、食器、飲み水を清潔に保つ。新しく迎えた鳥は分けて検査する。鳥は病気を隠すため、ふくらんで動かない時は、その日のうちに受診する。",
        "Treat infection, trauma and burns early. Keep cage, dishes and water clean and quarantine and test new birds. Birds hide illness, so a fluffed, inactive "
        "bird should be seen the same day.",
    ),
)
_add(
    "Chronic Wasting Disease",
    P=(
        "原因で決まる。寄生虫や細菌・真菌の感染は、治療で体重が戻ることがある。前胃拡張症、抗酸菌症、腫瘍、進んだ臓器の病気では、予後が悪い。",
        "Depends on the cause. Weight may be regained when parasitic, bacterial or fungal infection is treated. Proventricular dilatation disease, mycobacteriosis, "
        "neoplasia or advanced organ disease carries a poor prognosis.",
    ),
    V=(
        "体重を毎週はかり、減り始めを早く見つける。新しく迎えた鳥は分け、便の検査とボルナウイルスなどの検査を考える。ケージと食器を清潔に保つ。よく食べるのにやせる時は、早めに受診する。",
        "Weigh weekly to detect loss early. Quarantine new birds and consider faecal tests and tests for avian bornavirus. Keep cage and dishes clean. Seek care "
        "early if the bird loses weight despite eating.",
    ),
    C=(
        "長くやせ続ける状態をまとめた呼び名。メガバクテリア（マクロラブダス）、寄生虫、抗酸菌症、前胃拡張症、慢性の肝臓・腎臓の病気、腫瘍が原因になる。シカの慢性消耗病（プリオン病）とは別のもの。",
        "An umbrella term for prolonged weight loss. Macrorhabdus, parasites, mycobacteriosis, proventricular dilatation disease, chronic liver or kidney disease and "
        "neoplasia are possible causes. It is unrelated to chronic wasting disease of deer (a prion disease).",
    ),
)
_add(
    "Idiopathic Inflammatory Disease",
    P=(
        "臓器と重さで変わる。抗炎症治療に反応する例は、安定することが多い。治療をやめると再発することがある。原因が後から分かる例もあるため、検査を続ける。",
        "Varies with the organ and severity. Cases responsive to anti-inflammatory treatment often stabilise but may relapse when it stops. A cause may emerge "
        "later, so follow-up testing should continue.",
    ),
    V=(
        "原因が分からないため、確実な予防法はない。煙や化学物質の刺激を避け、感染の機会を減らし、定期的に健康診断を受ける。体重と食欲を記録し、変化があれば受診する。",
        "There is no sure prevention because the cause is unknown. Avoid smoke and chemical irritants, limit exposure to infection and have regular health checks. "
        "Record weight and appetite and seek care if they change.",
    ),
    C=(
        "検査をしても、感染・中毒・腫瘍などの原因が見つからない炎症をさす。免疫の異常が疑われる例がある。まず感染症（クラミジア、ボルナウイルス、真菌など）を除くことが要る。",
        "Inflammation for which testing finds no infectious, toxic or neoplastic cause. Immune dysregulation is suspected in some birds. Infection (Chlamydia, avian "
        "bornavirus, fungi and others) must be ruled out first.",
    ),
)
_add(
    "Hyperkalemia",
    P=(
        "原因と、心臓への影響で決まる。脱水や急性の腎障害で、早く治療に反応した例は回復しうる。不整脈や徐脈が出た例、腎不全が進んだ例では、突然死の危険がある。",
        "Depends on the cause and cardiac effects. Dehydration or acute kidney injury may recover with prompt treatment. Arrhythmia, bradycardia or advanced renal "
        "failure carry a risk of sudden death.",
    ),
    V=(
        "水を切らさず、脱水を防ぐ。鉛・亜鉛などの腎毒性のある物を避ける。病気の時は、早めに血液検査を受ける。採血後の溶血や、血漿の分離の遅れで値が高く出るため、疑わしい時は測り直す。",
        "Provide constant water and prevent dehydration. Avoid nephrotoxic substances such as lead and zinc. Test blood early during illness. Haemolysis or delayed "
        "plasma separation falsely raises potassium, so repeat doubtful results.",
    ),
)
_add(
    "Hypokalemia",
    P=(
        "軽い例は、原因を治療し、カリウムを補うと良くなることが多い。重い例では、筋力の低下や不整脈で危険になる。食べられない状態や下痢が続くと、再発する。",
        "Mild cases usually resolve with treatment of the cause and potassium replacement. Severe cases are dangerous because of weakness and arrhythmia. It recurs "
        "if anorexia or diarrhoea continues.",
    ),
    V=(
        "食欲不振、吐出、下痢を早く治療する。長い輸液や利尿薬の使用中は、電解質を定期的に測る。食べない鳥には、早めに強制給餌などで栄養を補う。",
        "Treat anorexia, regurgitation and diarrhoea early. Monitor electrolytes during prolonged fluid therapy or diuretic use. Provide assisted feeding early in "
        "birds that do not eat.",
    ),
)
_add(
    "Hypernatremia",
    P=(
        "軽い脱水による例は、ゆっくり補正すれば良くなることが多い。神経の症状がある例は、慎重から不良。急に補正すると、脳浮腫を起こす危険がある。",
        "Mild cases from dehydration usually recover with slow correction. Neurological signs make the prognosis guarded to poor. Rapid correction risks cerebral "
        "oedema.",
    ),
    V=(
        "給水器の詰まりを毎日確かめ、水を切らさない。人の塩辛い食べ物を与えない。暑い日や下痢の時は、飲む量に注意する。",
        "Check drinkers daily for blockage and never let water run out. Do not give salty human food. Watch water intake in hot weather or during diarrhoea.",
    ),
)
_add(
    "Hyponatremia",
    P=(
        "原因と、下がり方の速さで決まる。消化管からの喪失による軽い例は、輸液で良くなることが多い。けいれんや意識の低下がある例は、慎重に見る。急な補正は、神経の障害を招くことがある。",
        "Depends on the cause and speed of onset. Mild cases from gastrointestinal loss usually respond to fluids. Seizures or reduced consciousness make it guarded. "
        "Overly rapid correction can cause neurological injury.",
    ),
    V=(
        "下痢・吐出・多尿を早く治療する。輸液の間は、電解質を測りながら内容を調整する。多飲が続く時は、腎臓などの病気を調べる。",
        "Treat diarrhoea, regurgitation and polyuria early. Adjust fluids according to measured electrolytes. Investigate renal and other disease when excessive "
        "drinking persists.",
    ),
)
_add(
    "Hyperthermia|parakeet",
    P=_HEAT_P,
    V=(
        "直射日光の当たる窓辺や、閉めきった車内・部屋に置かない。夏は室温と風通しを保ち、水を切らさない。水浴びができるようにする。口を開けて呼吸し、翼を体から離す時は、すぐに涼しい所へ移す。",
        "Never leave the bird by a sunny window or in a closed car or room. Keep the room cool and ventilated in summer, with constant water and access to bathing. "
        "Move the bird to a cool place at once if it pants with the wings held away from the body.",
    ),
)
_add(
    "Failure to Thrive",
    P=(
        "早く原因を見つけ、保温と給餌を直した例は、追いつくことが多い。感染や先天異常がある例、長く体重が増えなかった例では、死亡や発育の遅れが残る危険がある。",
        "Chicks often catch up when the cause is found early and warmth and feeding are corrected. Infection, congenital defects or prolonged failure to gain weight "
        "carry a risk of death or permanent stunting.",
    ),
    V=(
        "毎朝、そ嚢が空の時に体重をはかり、記録する。挿し餌の温度・濃さ・回数を守り、器具を消毒する。日齢に合う温度と湿度を保つ。体重が増えない日が続いたら、早めに受診する。",
        "Weigh chicks every morning with an empty crop and record it. Keep the formula at the correct temperature, consistency and frequency and disinfect utensils. "
        "Maintain age-appropriate temperature and humidity. Seek care early if weight gain stalls.",
    ),
    C=(
        "挿し餌の量・濃さ・温度の誤り、保温の不足、そ嚢の停滞、細菌・カンジダ・ウイルス（ポリオーマ、サーコ）の感染、寄生虫、先天異常、親鳥の育児放棄がある。",
        "Errors in the amount, consistency or temperature of hand-feeding formula, chilling, crop stasis, bacterial, Candida or viral (polyomavirus, circovirus) "
        "infection, parasites, congenital defects and parental neglect.",
    ),
)
_add(
    "Beak Rot",
    P=(
        "表面だけの感染は、壊れた角質を除き、原因に合う薬を使えば良くなることが多い。骨に及んだ例、成長する部分が壊れた例では、変形が残る。サーコウイルス（PBFD）が背景にあると、予後は悪い。",
        "Superficial infection usually improves with debridement and treatment matched to the cause. Bone involvement or damage to the growth zone leaves permanent "
        "deformity. Underlying circovirus (PBFD) carries a poor prognosis.",
    ),
    V=(
        "食器と止まり木を清潔に保ち、嘴についた食べかすを残さない。嘴のけがと疥癬を早く治療する。種子に偏らない食事を与える。嘴のひび、軟化、変色を見たら、早めに受診する。",
        "Keep dishes and perches clean and do not let food debris build up on the beak. Treat beak injuries and mites early. Avoid all-seed diets. Seek care early for "
        "cracks, softening or discoloration.",
    ),
    C=(
        "けがや、湿った食べかすの付着で傷んだ嘴に、細菌や真菌（カンジダなど）が増えて起こる。疥癬、ビタミンAの不足、肝臓の病気、サーコウイルス（PBFD）による免疫の低下が背景にあることがある。",
        "Bacteria or fungi such as Candida multiply in a beak damaged by trauma or adherent moist food. Mites, vitamin A deficiency, liver disease or immunosuppression "
        "from circovirus (PBFD) may lie behind it.",
    ),
)
_add(
    "Tail Feather Loss",
    P=(
        "換羽、けが、驚いて抜けた例は、次の羽が生えて元に戻る。毛包が傷んだ例では、生えないか、変形した羽になる。サーコウイルス（PBFD）が原因の例は、予後が悪い。",
        "Loss from moult, trauma or fright is followed by normal regrowth. Damaged follicles may produce no feather or a deformed one. Loss caused by circovirus "
        "(PBFD) carries a poor prognosis.",
    ),
    V=(
        "尾が当たらない広さのケージを使う。夜の物音や急な光を避け、パニックを防ぐ。羽をかじる鳥には、遊びと運動を増やす。新しく迎えた鳥は、PBFDの検査をする。",
        "Use a cage large enough that the tail does not rub. Avoid night-time noise and sudden light to prevent panic. Offer more foraging and exercise to feather-chewing "
        "birds, and test new birds for PBFD.",
    ),
    C=(
        "正常な換羽、ケージでのすれ、驚いて暴れた時の脱落（夜間のパニック）、羽をかじる行動、毛包の感染、外部寄生虫、ポリオーマウイルスやサーコウイルス（PBFD）の感染がある。",
        "Normal moult, cage abrasion, loss during night frights, feather damaging behaviour, follicle infection, external parasites and polyomavirus or circovirus (PBFD) "
        "infection.",
    ),
)
_GOUT_T = (
    "感染しない。尿酸が体から出せずにたまる代謝の病気で、多くは腎臓の障害や脱水が関わる。",
    "Not contagious. A metabolic disorder in which uric acid is not cleared, usually linked to renal impairment or dehydration.",
)
_add(
    "Gout",
    P=(
        "慎重から不良。関節型は、痛みを抑え、尿酸を下げる治療で、しばらく保てる例がある。内臓型は、生前に見つけにくく、急に亡くなることが多い。腎臓の障害が進んだ例ほど悪い。",
        "Guarded to poor. The articular form can sometimes be managed for a time with pain control and uric-acid-lowering treatment. The visceral form is hard to detect "
        "in life and often causes sudden death. More advanced renal damage means a worse outcome.",
    ),
    V=(
        "水をいつでも飲めるようにし、脱水を防ぐ。種に合う量のたんぱく質を与え、ビタミンDとカルシウムをとりすぎない。腎毒性のある薬は、獣医師の指示で使う。定期的に血液検査で尿酸を調べる。",
        "Provide water at all times and prevent dehydration. Feed protein suited to the species and avoid excess vitamin D and calcium. Use nephrotoxic drugs only under "
        "veterinary direction and check uric acid regularly by blood test.",
    ),
    S=(
        "関節型は、足や趾の関節に白色から黄色の硬いふくらみができ、痛みで止まり木に止まれない、足を上げる、歩きたがらない。内臓型は、元気と食欲の低下、体重減少などのはっきりしない症状だけで、急に亡くなることがある。",
        "Articular form: hard white to yellow swellings at the foot and toe joints, pain, inability to perch, lifting a foot and reluctance to walk. Visceral form: only "
        "vague signs such as lethargy, poor appetite and weight loss, sometimes with sudden death.",
    ),
    T=_GOUT_T,
)
_add(
    "Heat Stroke|parrot",
    P=_HEAT_P,
    V=(
        "直射日光の当たる窓辺や、閉めきった車内・部屋に置かない。夏は室温と風通しを保ち、日陰と水浴びの場所を用意する。水を切らさない。肥満を防ぐ。",
        "Never leave the bird by a sunny window or in a closed car or room. In summer keep the room cool and ventilated and offer shade and bathing. Provide constant water "
        "and prevent obesity.",
    ),
    S=(
        "口を開けた速い呼吸、翼を体から離す、羽を体に密着させる、足が熱い。進むと、ふらつき、立てない、けいれん、意識の低下がみられ、短い時間で亡くなることがある。",
        "Rapid open-mouth breathing, wings held away from the body, feathers held tight and hot feet. This progresses to ataxia, collapse, seizures and reduced "
        "consciousness, and death can follow quickly.",
    ),
    T=(
        "感染しない。高い気温、直射日光、換気の不足で起こる。",
        "Not contagious. It results from high ambient temperature, direct sun or poor ventilation.",
    ),
    H=(
        "鳥には汗腺がなく、呼吸と皮膚から熱を逃がす。気温や湿度が高く、熱を逃がしきれないと体温が上がり続ける。高体温は細胞のたんぱく質を壊し、血管の内側を傷める。"
        "その結果、ショック、血液凝固の異常、脳・腎臓・肝臓・消化管の障害が起こる。",
        "Birds have no sweat glands and lose heat through respiration and skin. When ambient heat or humidity prevents this, body temperature keeps rising. Hyperthermia "
        "denatures cell proteins and injures vascular endothelium, leading to shock, coagulopathy and damage to brain, kidney, liver and gut.",
    ),
    C=(
        "直射日光、閉めきった車内や部屋、換気の悪い移動用ケージ、夏の停電などで起こる。肥満、呼吸器の病気、水の不足が危険を高める。",
        "Direct sunlight, closed cars or rooms, poorly ventilated carriers and summer power failure. Obesity, respiratory disease and lack of water increase the risk.",
    ),
)
_add(
    "Eclectus Feather Disease",
    P=(
        "原因で決まる。食事や環境、ストレスによる羽の異常は、直すと次の換羽で良くなることがある。毛齧りが習慣になった例は、長引く。サーコウイルス（PBFD）による例は、予後が悪い。",
        "Depends on the cause. Feather changes from diet, environment or stress may improve at the next moult once corrected. Established feather plucking tends to persist. "
        "Circovirus (PBFD) carries a poor prognosis.",
    ),
    V=(
        "果物と野菜を多くした食事を与え、ビタミン・ミネラルの補助食品を使いすぎない。遊びと採食の工夫、十分な睡眠、水浴びを用意する。新しく迎えた鳥は分け、PBFDとポリオーマウイルスの検査をする。",
        "Offer a diet rich in fruit and vegetables without over-supplementing vitamins and minerals. Provide foraging, sufficient sleep and bathing. Quarantine new birds "
        "and test for PBFD and polyomavirus.",
    ),
    C=(
        "オオハナインコに多い羽の異常をまとめた呼び名で、原因は1つではない。食事の偏りや補助食品のとりすぎ、ストレスによる毛引き、皮膚の感染、肝臓の病気、サーコウイルス（PBFD）が考えられる。",
        "An umbrella term for feather abnormalities common in Eclectus parrots, without a single cause. Unbalanced diet or over-supplementation, stress-related plucking, skin "
        "infection, liver disease and circovirus (PBFD) are possible causes.",
    ),
)
# ------------------------------------------------------- hepatic metabolic
_HEP_P = (
    "早く見つかり、栄養の支えと原因の治療ができた例は、回復しうる。長く食べていない例、黄疸や神経の症状がある例では、予後は慎重から不良。回復には、数週間から数か月かかる。",
    "Recovery is possible when found early and nutritional support and treatment of the cause are given. Prolonged anorexia, jaundice or neurological signs make the "
    "prognosis guarded to poor. Recovery takes weeks to months.",
)
_add(
    "Hepatic Metabolic Disorder",
    P=_HEP_P,
    V=(
        "肥満を防ぎ、その動物に合う食事を与える。食べない時間を長く続けさせない。毒になる物を避ける。定期的に体重をはかり、健康診断で肝臓の値を調べる。",
        "Prevent obesity and feed a species-appropriate diet. Do not allow prolonged fasting. Avoid toxins. Weigh regularly and check liver values at health examinations.",
    ),
    C=(
        "肝臓の代謝が乱れる状態をまとめた呼び名で、肝リピドーシス（脂肪肝）が代表。肥満、急な食欲不振、偏った食事、中毒、感染、ほかの代謝の病気が原因になる。",
        "An umbrella term for disturbed liver metabolism, typified by hepatic lipidosis. Obesity, sudden anorexia, unbalanced diet, toxins, infection and other metabolic "
        "disease are possible causes.",
    ),
)
_add(
    "Hepatic Metabolic Disorder|parrot",
    P=_HEP_P,
    V=(
        "ヒマワリなど脂肪の多い種子に偏らせず、ペレットと野菜を主にする。飛ぶ・登る機会を増やし、肥満を防ぐ。産卵の続きすぎを防ぐ。毎週体重をはかる。",
        "Base the diet on pellets and vegetables rather than fatty seeds such as sunflower. Encourage flying and climbing, prevent obesity and excessive laying, and weigh "
        "weekly.",
    ),
    C=(
        "脂肪の多い種子に偏った食事、運動不足、肥満による脂肪肝（肝リピドーシス）が多い。ほかに、産卵の続きすぎ、クラミジアなどの感染、鉛や真菌毒素の中毒、ヘモクロマトーシスがある。",
        "Fatty liver (hepatic lipidosis) from high-fat seed diets, inactivity and obesity is common. Excessive laying, infection such as Chlamydia, lead or mycotoxin poisoning "
        "and haemochromatosis are others.",
    ),
)
_add(
    "Hepatic Metabolic Disorder|reptile",
    P=_HEP_P,
    V=(
        "与えすぎを避け、種と年齢に合う回数で給餌する。種に合う温度勾配を保つ。体重を記録し、食べない期間が長い時は、早めに受診する。冬眠させる種では、前に健康診断を受ける。",
        "Avoid overfeeding and feed at intervals suited to species and age. Maintain the correct temperature gradient. Record weight and seek care early if the animal stops eating. "
        "Have hibernating species examined beforehand.",
    ),
    C=(
        "肥満、長い食欲不振、低い飼育温度、産卵や冬眠の後の消耗による脂肪肝（肝リピドーシス）が多い。ほかに、細菌・ウイルス・寄生虫の感染と中毒がある。",
        "Hepatic lipidosis from obesity, prolonged anorexia, low environmental temperature or exhaustion after egg laying or hibernation is common. Bacterial, viral or parasitic "
        "infection and toxins are other causes.",
    ),
)
_add(
    "Gastrointestinal Inflammatory Disease",
    P=(
        "軽い例は、原因の治療と水分・栄養の支えで良くなることが多い。強い脱水、血便、体重減少が続く例は、慎重に見る。慢性の例は、再発をくり返すことがある。",
        "Mild cases usually improve with treatment of the cause and fluid and nutritional support. Severe dehydration, bloody faeces or continuing weight loss make it guarded. "
        "Chronic cases may relapse repeatedly.",
    ),
    V=(
        "食器と飲み水を清潔に保ち、傷んだ食べ物を与えない。食事を急に変えない。便の検査を定期的に受ける。新しく迎えた個体は分け、下痢のある個体は離す。",
        "Keep dishes and water clean and never feed spoiled food. Change diets gradually. Have faeces tested regularly, quarantine new animals and separate those with diarrhoea.",
    ),
)
_add(
    "Gastrointestinal Inflammatory Disease|reptile",
    P=TEXTS["Gastrointestinal Inflammatory Disease"]["P"],
    V=(
        "種に合う温度を保ち、消化を助ける。床材と水を清潔に保ち、砂などの誤飲を防ぐ。便の検査で、原虫や線虫を定期的に調べる。新しく迎えた個体は分けて飼う。",
        "Maintain species-appropriate temperatures to support digestion. Keep substrate and water clean and prevent ingestion of sand. Test faeces regularly for protozoa and "
        "nematodes and quarantine new animals.",
    ),
)
_add(
    "Gastrointestinal Motility Disorder",
    P=(
        "温度と脱水を直し、原因を除けた例は、良くなることが多い。異物や結石、重い感染、腎臓病による例は、慎重に見る。長く食べていない例ほど、回復に時間がかかる。",
        "Usually improves once temperature and hydration are corrected and the cause removed. Foreign material, stones, severe infection or renal disease make it guarded. The longer "
        "the anorexia, the slower the recovery.",
    ),
    V=(
        "種に合う温度勾配を保ち、温浴などで水分を十分にとらせる。草食の種では、繊維の多い食事を与える。砂や小石の誤飲を防ぐ。便の回数を記録し、出ない時は早めに受診する。",
        "Maintain the correct temperature gradient and ensure hydration, for example by soaking. Feed herbivorous species a high-fibre diet. Prevent ingestion of sand or gravel. "
        "Record defecation and seek care early if it stops.",
    ),
)
# ---------------------------------------------------------------- reptiles
_add(
    "Articular Gout",
    P=(
        "慎重から不良。関節にたまった尿酸塩は、元に戻りにくい。早く見つけ、水分と痛みの管理、尿酸を下げる治療を続けると、生活の質を保てる例がある。腎不全や内臓型を伴う例は、予後が悪い。",
        "Guarded to poor. Urate already deposited in joints rarely clears. Early detection with hydration, pain control and uric-acid-lowering treatment can maintain quality of life "
        "in some animals. Renal failure or visceral gout carries a poor prognosis.",
    ),
    V=(
        "温浴や水場で、水分を十分にとらせる。草食のリクガメに、ドッグフードなどの動物性たんぱく質を与えない。種に合う温度と湿度を保つ。腎毒性のある薬は、獣医師の指示で使う。",
        "Ensure hydration through soaking and water access. Do not feed animal protein such as dog food to herbivorous tortoises. Keep suitable temperature and humidity and use "
        "nephrotoxic drugs only under veterinary direction.",
    ),
    S=(
        "肢の関節が硬く腫れ、動かすと痛がる。歩きたがらない、足を引きずる、食欲と元気が低下する。腫れた関節に、白いチョーク状の尿酸塩がみられることがある。",
        "Firm, painful swelling of limb joints, reluctance to walk, lameness, poor appetite and lethargy. White chalky urate may be visible in the swollen joints.",
    ),
    T=_GOUT_T,
)
_add(
    "Cystic Calculi",
    P=(
        "手術で取り除けた例は、予後が良いことが多い。大きい結石、膀胱の損傷、腎臓病、卵詰まりを伴う例は、慎重に見る。水分と食事を直さないと、再発する。",
        "Usually good when the stone is removed surgically. Large stones, bladder damage, renal disease or egg retention make it guarded. It recurs unless hydration and diet are "
        "corrected.",
    ),
    V=(
        "定期的な温浴と、いつでも飲める水で、脱水を防ぐ。湿度を種に合わせる。たんぱく質とシュウ酸の多い食べ物に偏らせない。定期的にX線検査を受けると、小さいうちに見つかる。",
        "Prevent dehydration with regular soaking and constant water, and keep humidity suited to the species. Avoid diets high in protein or oxalate. Periodic radiographs find stones "
        "while small.",
    ),
    S=(
        "初めは症状がないことが多い。大きくなると、いきみ、血の混じった尿酸、食欲不振、便秘、後肢の動きの悪さ、総排泄腔脱がみられる。",
        "Often no signs at first. Larger stones cause straining, blood-tinged urates, anorexia, constipation, hindlimb weakness and cloacal prolapse.",
    ),
    T=(
        "感染しない。脱水で尿が濃くなり、尿酸塩が膀胱で固まって起こる。",
        "Not contagious. Dehydration concentrates the urine and urates solidify in the bladder.",
    ),
)
_add(
    "Thermal Gradient Deficiency Disease",
    P=(
        "早く温度を直せば、食欲と消化が戻り、予後は良いことが多い。呼吸器感染、敗血症、長い食欲不振を伴う例は、慎重に見る。",
        "Usually good if temperatures are corrected early, with return of appetite and digestion. Respiratory infection, sepsis or prolonged anorexia make it guarded.",
    ),
    V=(
        "ケージの中に、暖かい場所と涼しい場所をつくり、種に合う範囲（POTZ）に保つ。温度計を両端に置き、毎日確かめる。サーモスタットを使い、夜の冷え込みと停電に備える。",
        "Provide a warm and a cool end within the species' preferred optimal temperature zone (POTZ). Place thermometers at both ends and check daily. Use a thermostat and plan for "
        "night chills and power failure.",
    ),
    C=(
        "飼育ケージに適切な温度の差がなく、ヘビが体温を調節できないことで起こる。ヒーターの不足や故障、狭すぎるケージ、温度計を置いていないことが多い。",
        "The enclosure lacks a proper temperature gradient, so the snake cannot regulate its body temperature. Inadequate or failed heating, an enclosure that is too small and missing "
        "thermometers are typical.",
    ),
)
_add(
    "Hyperthermia|lizard",
    P=_HEAT_P,
    V=(
        "バスキングの温度を、サーモスタットと温度計で管理する。ケージに必ず涼しい場所を残す。直射日光の当たる所に、ガラスケージを置かない。閉めきった車内に残さない。水をいつでも飲めるようにする。",
        "Control basking temperature with a thermostat and thermometer and always leave a cool retreat. Never place a glass enclosure in direct sun or leave the lizard in a closed car. "
        "Provide water at all times.",
    ),
    S=(
        "口を開けた呼吸、涼しい所へ逃げようと激しく動く、体色の変化。進むと、ふらつき、ひっくり返って戻れない、けいれん、反応の低下がみられる。",
        "Open-mouth breathing, frantic attempts to escape to a cool place and colour change. This progresses to ataxia, loss of the righting reflex, seizures and unresponsiveness.",
    ),
    T=(
        "感染しない。ケージの過熱や直射日光など、飼育環境の問題で起こる。",
        "Not contagious. It results from husbandry problems such as an overheated enclosure or direct sun.",
    ),
    H=(
        "トカゲは外の温度で体温が決まり、場所を移って調節する。涼しい逃げ場がないと、体温は種の限界を超えて上がる。高体温で酵素や細胞膜が壊れ、脱水、ショック、脳・腎臓・筋肉の障害が起こる。",
        "Lizards depend on external heat and regulate by moving. Without a cool retreat, body temperature exceeds the species' critical limit. Enzymes and cell membranes fail, "
        "causing dehydration, shock and injury to brain, kidney and muscle.",
    ),
    C=(
        "ヒーターやライトの出力が強すぎる、サーモスタットの故障、涼しい場所のないケージ、直射日光の当たるガラスケージ、車内への放置で起こる。",
        "Over-powered heaters or lamps, thermostat failure, an enclosure without a cool area, a glass tank in direct sun, or being left in a car.",
    ),
)
# ------------------------------------------------------------ exotic other
_add(
    "Obesity",
    P=(
        "ゆっくり減量できれば、予後は良い。急に食べなくなると肝リピドーシスを起こし、命に関わる。足底皮膚炎、関節の病気、心臓や呼吸の負担があると、治療が長くなる。",
        "Good with gradual weight loss. Sudden anorexia can trigger life-threatening hepatic lipidosis. Pododermatitis, joint disease or cardiorespiratory strain prolong treatment.",
    ),
    V=(
        "草食の種は、牧草を主にし、ペレット・種子・果物・おやつの量を決める。毎週体重をはかる。毎日、ケージの外や広い場所で運動させる。急に食事を減らさない。",
        "Feed herbivorous species mainly hay and limit pellets, seeds, fruit and treats. Weigh weekly and allow daily exercise in a larger space. Do not cut food abruptly.",
    ),
    S=(
        "体に脂肪がつき、肋骨に触れにくい。顎の下・わき・おなかがたるむ。動きたがらない、毛づくろいができずに毛やお尻が汚れる、足の裏が赤くなる、呼吸が荒いなどがみられる。",
        "Fat deposits with ribs that are hard to feel and folds at the dewlap, axillae and abdomen. Reluctance to move, poor grooming with soiled fur or perineum, reddened soles and "
        "laboured breathing.",
    ),
    T=(
        "感染しない。与える量と運動の量の釣り合いが崩れて起こる。",
        "Not contagious. It results from an imbalance between food intake and exercise.",
    ),
)
_add(
    "Hematological Disease",
    P=TEXTS["Hematological Metabolic Disease"]["P"],
    V=(
        "外部寄生虫を防ぎ、鉛や抗凝固性殺鼠剤などの毒になる物を避ける。その動物に合う食事を与える。定期的に健康診断と血液検査を受ける。粘膜が白い、あざ、出血が止まりにくい時は、早めに受診する。",
        "Prevent external parasites and avoid toxins such as lead and anticoagulant rodenticides. Feed a species-appropriate diet. Have regular health checks with blood tests, and seek "
        "care early for pale mucosa, bruising or prolonged bleeding.",
    ),
    C=(
        "血液の病気をまとめた呼び名で、1つの原因はない。出血、寄生虫、感染、中毒、免疫による破壊、慢性の腎臓病、骨髄の病気や腫瘍が原因になる。",
        "An umbrella term for blood disorders, without a single cause. Haemorrhage, parasites, infection, toxins, immune-mediated destruction, chronic renal disease and bone-marrow "
        "disease or neoplasia can be responsible.",
    ),
)
_add(
    "Dehydration",
    P=(
        "軽い例は、水分の補給と原因の治療で、早く良くなる。重い例、腎臓の障害やショックを伴う例は、慎重に見る。小さな動物ほど、短い時間で悪化する。",
        "Mild cases recover quickly with rehydration and treatment of the cause. Severe dehydration with renal injury or shock is guarded. The smaller the animal, the faster it "
        "deteriorates.",
    ),
    V=(
        "新鮮な水を切らさず、給水器の詰まりを毎日確かめる。その動物に合う温度と湿度を保つ。下痢・嘔吐・食欲不振の時は、早めに受診する。移動や暑い日は、水分をこまめに与える。",
        "Never let fresh water run out and check drinkers daily for blockage. Keep suitable temperature and humidity. Seek care early for diarrhoea, vomiting or anorexia, and offer water "
        "often during travel and hot weather.",
    ),
)
_add(
    "Urogenital Inflammatory Disease",
    P=(
        "細菌感染は、早く治療すれば良いことが多い。結石や尿道の閉塞、子宮蓄膿症、腎盂腎炎を伴う例は、慎重に見る。原因が残ると再発する。",
        "Bacterial infection usually responds to early treatment. Stones, urethral obstruction, pyometra or pyelonephritis make it guarded. It recurs if the cause remains.",
    ),
    V=(
        "水を十分に飲ませ、床材とトイレを清潔に乾いた状態に保つ。肥満を防ぐ。子宮の病気が多い種では、避妊手術を獣医師と相談する。血尿、頻尿、いきみ、陰部の分泌物があれば、早めに受診する。",
        "Encourage drinking and keep bedding and toilet areas clean and dry. Prevent obesity. In species prone to uterine disease discuss spaying with a veterinarian. Seek care early for "
        "bloody urine, frequent urination, straining or genital discharge.",
    ),
)

# class used for ``name|class`` lookups
SPECIES_CLASS = {
    "bird": "bird",
    "parakeet": "bird",
    "parrot": "bird",
    "reptile": "reptile",
    "tortoise": "reptile",
    "snake": "reptile",
    "lizard": "reptile",
}


# Entries reviewed in this batch: base name -> species.
TARGETS: dict[str, tuple[str, ...]] = {
    "Hypertrophic Osteodystrophy": ("dog",),
    "Fanconi Syndrome": ("dog",),
    "Persistent Right Aortic Arch": ("dog",),
    "Phosphofructokinase": ("dog",),
    "Pyruvate Kinase Deficiency": ("dog",),
    "Weimaraner Hypertrophic Osteodystrophy": ("dog",),
    "Bladder Sludge": ("rabbit",),
    "Cannibalism of Kits": ("rabbit",),
    "Hibernation Attempt": ("hamster",),
    "Rhinitis": (
        "hamster",
        "guinea_pig",
        "chinchilla",
        "ferret",
        "hedgehog",
        "sugar_glider",
        "parakeet",
        "parrot",
        "lizard",
        "exotic_other",
    ),
    "Pericarditis": ("hamster",),
    "Neonatal Mortality": ("hamster",),
    "Sinusitis": (
        "guinea_pig",
        "chinchilla",
        "ferret",
    ),
    "Stomatitis": (
        "guinea_pig",
        "chinchilla",
        "ferret",
        "hedgehog",
        "sugar_glider",
        "degu",
        "parrot",
        "exotic_other",
    ),
    "Cellulitis": (
        "guinea_pig",
        "hedgehog",
        "sugar_glider",
    ),
    "Nephrocalcinosis": (
        "guinea_pig",
        "ferret",
        "hedgehog",
        "sugar_glider",
        "degu",
    ),
    "Muscle Wasting": (
        "guinea_pig",
        "ferret",
        "hedgehog",
        "degu",
    ),
    "Thyroid Hyperplasia": (
        "guinea_pig",
        "chinchilla",
    ),
    "Heatstroke": ("chinchilla",),
    "Hyperphosphatemia": (
        "chinchilla",
        "tortoise",
        "lizard",
    ),
    "Nasal Discharge": ("chinchilla",),
    "Disseminated Idiopathic Myofasciitis": ("ferret",),
    "Aortic Thrombosis": ("ferret",),
    "Oral Ulceration": ("ferret",),
    "Hedgehog Balloon Syndrome": ("hedgehog",),
    "Quill Loss": ("hedgehog",),
    "Keel Bone Deformity": (
        "bird",
        "parakeet",
        "parrot",
    ),
    "Gastrointestinal Obstruction": ("bird",),
    "Reproductive Metabolic Disease": ("bird",),
    "Feather Follicle Cyst": ("parakeet",),
    "Cere Hypertrophy": ("parakeet",),
    "Oviduct Prolapse": ("parakeet",),
    "Hematological Metabolic Disease": ("parakeet",),
    "Reproductive Inflammatory Disease": ("parakeet",),
    "Systemic Inflammatory Response": ("parakeet",),
    "Chronic Wasting Disease": ("parakeet",),
    "Idiopathic Inflammatory Disease": ("parakeet",),
    "Hyperkalemia": ("parakeet",),
    "Hypokalemia": ("parakeet",),
    "Hypernatremia": ("parakeet",),
    "Hyponatremia": ("parakeet",),
    "Hyperthermia": (
        "parakeet",
        "lizard",
    ),
    "Failure to Thrive": ("parakeet",),
    "Beak Rot": ("parakeet",),
    "Tail Feather Loss": ("parakeet",),
    "Gout": ("parrot",),
    "Heat Stroke": ("parrot",),
    "Eclectus Feather Disease": ("parrot",),
    "Hepatic Metabolic Disorder": (
        "parrot",
        "reptile",
        "tortoise",
        "snake",
        "exotic_other",
    ),
    "Gastrointestinal Inflammatory Disease": (
        "parrot",
        "reptile",
        "tortoise",
        "exotic_other",
    ),
    "Gastrointestinal Motility Disorder": (
        "reptile",
        "tortoise",
    ),
    "Articular Gout": ("tortoise",),
    "Cystic Calculi": ("tortoise",),
    "Thermal Gradient Deficiency Disease": ("snake",),
    "Obesity": ("exotic_other",),
    "Hematological Disease": ("exotic_other",),
    "Dehydration": ("exotic_other",),
    "Urogenital Inflammatory Disease": ("exotic_other",),
}

# Stored name -> disease name used on the site.
STORED_ALIASES = {
    ("tortoise", "Gout (Articular)"): "Articular Gout",
    ("tortoise", "Bladder Stone (Urate)"): "Cystic Calculi",
    ("tortoise", "Bladder Stone"): "Cystic Calculi",
}


# Second batch: texts checked against veterinary sources, kept as data.
# "revise" replaces texts above; "add" covers entries that still had the template.
_BATCH2 = json.loads((Path(__file__).with_name("nutrition_texts_batch2.json")).read_text(encoding="utf-8"))
SUPERSEDED: dict[str, str] = {}  # old stored text -> its replacement
for _key, _fields in _BATCH2["revise"].items():
    for _field, _pair in _fields.items():
        if _field in TEXTS[_key]:
            SUPERSEDED.update(zip(TEXTS[_key][_field], _pair, strict=True))
        TEXTS[_key][_field] = (_pair[0], _pair[1])
ADDED: dict[tuple[str, str], dict[str, Pair]] = {
    (item["name"], species): {k: (v[0], v[1]) for k, v in item["texts"].items()}
    for item in _BATCH2["add"]
    for species in item["species"]
}
# Prognoses written for one species; keyed by the full stored name.
SPECIES_PROGNOSIS: dict[tuple[str, str], Pair] = {
    (item["name"], item["species"]): (item["P"][0], item["P"][1]) for item in _BATCH2["species_prognosis"]
}
# Corrections from the independent check against sources; these win over everything above.
FINAL: dict[tuple[str, str], dict[str, Pair]] = {
    (item["name"], item["species"]): {k: (v[0], v[1]) for k, v in item["texts"].items()} for item in _BATCH2["final"]
}


def lookup(name: str, species: str) -> dict[str, Pair]:
    """Texts for a disease; the second batch fills fields the first left open."""
    base = STORED_ALIASES.get((species, name), name).split("(")[0].strip()
    texts = {**ADDED.get((base, species), {}), **_first_batch(base, species)}
    own = SPECIES_PROGNOSIS.get((name, species))
    if own:
        texts["P"] = own
    return {**texts, **FINAL.get((name, species), {})}


def _first_batch(base: str, species: str) -> dict[str, Pair]:
    """First-batch texts: species-specific, then class-specific, then general."""
    if species not in TARGETS.get(base, ()):
        return {}
    for key in (f"{base}|{species}", f"{base}|{SPECIES_CLASS.get(species, '-')}", base):
        if key in TEXTS:
            texts = dict(TEXTS[key])
            if (base, species) in PROGNOSIS:
                texts["P"] = PROGNOSIS[(base, species)]
            return texts
    return {}
