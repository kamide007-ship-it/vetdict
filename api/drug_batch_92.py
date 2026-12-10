"""Drug batch 92 – 2026-12 第84弾.

One referenced-but-absent agent: equine chorionic gonadotrophin (eCG / PMSG,
marketed in Japan as 動物用セロトロピン). The dictionary already carried hCG and
deslorelin, but not eCG — even though eCG is the **only** product on the
Japanese veterinary market whose label indication list includes canine
cryptorchidism (犬（雄）: 精巣下降不全), so a practitioner looking up the dose for
that indication found nothing.

The canine cryptorchidism entry correctly states that hormonal therapy has
limited efficacy and is not recommended; this monograph supplies the label
numbers for the practitioner who nevertheless needs them, together with the
evidence that argues against the treatment.

Evidence: アスカアニマルヘルス 動物用セロトロピン添付文書 2023年5月版;
Thorsson AV, Christiansen P, Ritzen M. Efficacy and safety of hormonal treatment
of cryptorchidism: current state of the art. Acta Paediatr 2007;96:628-630;
Catt KJ, Harwood JP, Aguilera G, Dufau ML. Hormonal regulation of peptide
receptors and target cell responses. Nature 1979;280:109-116;
Ivell R, Anand-Ivell R. Biology of insulin-like factor 3 in human reproduction.
Hum Reprod Update 2009;15:463-476;
Min KS, et al. Internalization of rat FSH and LH/CG receptors by rec-eCG.
Dev Reprod 2017;21:111-120.
"""

DRUGS_BATCH_92 = [
    {
        "id": "ecg_pmsg",
        # NOTE: bare「eCG」「ECG」は心電図（electrocardiogram）と衝突するため
        # エイリアスに入れない。bare「ゴナドトロピン」も GnRH の部分文字列になるため不使用。
        "search_aliases": [
            "セロトロピン",
            "血清性性腺刺激ホルモン",
            "PMSG",
            "妊馬血清性性腺刺激ホルモン",
            "ウマ絨毛性ゴナドトロピン",
            "エクイン絨毛性ゴナドトロピン",
            "Serotropin",
        ],
        "name": "eCG / PMSG (Equine Chorionic Gonadotrophin, Serum Gonadotrophin)",
        "name_ja": "eCG／PMSG（血清性性腺刺激ホルモン・セロトロピン）",
        "category": "reproductive_hormones",
        "mechanism": (
            "Equine chorionic gonadotrophin is the one gonadotrophin with dual activity: in "
            "non-equid species it elicits both FSH-like and LH-like responses, acting on "
            "granulosa cells and on Leydig cells. Its high sialic-acid content gives a much "
            "longer circulating half-life than hCG, so a single dose produces prolonged "
            "stimulation. In the male the LH-like action drives Leydig-cell testosterone, "
            "which supports the androgen-dependent inguinoscrotal phase of testicular "
            "descent. Note that INSL3 — the Leydig hormone that governs descent through "
            "RXFP2 — is NOT acutely regulated by the pituitary-gonadal axis; LH modulates it "
            "only chronically, through differentiation of mature Leydig cells from "
            "precursors. That is the pharmacological reason why raising the single dose does "
            "not raise the descent signal."
        ),
        "mechanism_ja": (
            "eCGはFSH様活性とLH様活性の両方を持つ唯一のゴナドトロピンで、ウマ以外の動物種では"
            "顆粒層細胞とライディッヒ細胞の双方に作用する。シアル酸含量が高く、hCGより血中半減期が"
            "長いため、単回投与でも作用が持続する。雄では LH様作用がライディッヒ細胞のテストステロン"
            "分泌を促し、精巣下降のアンドロジェン依存相（鼠径陰嚢相）を支える。ただし下降を司る"
            "INSL3（RXFP2 を介する）は視床下部-下垂体-性腺軸による急性の調節を受けず、LHによる調節は"
            "前駆細胞から成熟ライディッヒ細胞への分化を介した慢性的なものである。1回量を増やしても"
            "下降シグナルが増えないのは、この薬理学的理由による。"
        ),
        "species_info": {
            "dog": {
                "safe": True,
                "dosage": (
                    "Label (Japan, 動物用セロトロピン): 50-200 IU per dog SC or IM once daily, "
                    "repeated as required. The label gives one range for every canine "
                    "indication — follicular hypoplasia and oestrus induction in the bitch, "
                    "and CRYPTORCHIDISM (精巣下降不全) in the male — with no indication-specific "
                    "dose. The 50-200 IU span is a body-size allowance, not a titration range "
                    "(cf. horse 500-2,000, cattle 500-2,000, pig 400-1,000 IU on the same "
                    "label). Practical body-size assignment: <3 kg 50 IU, 3-8 kg 100 IU, "
                    "8-15 kg 150 IU, >15 kg 200 IU. Reconstituting the 1,000 IU ampoule with "
                    "the supplied 5 mL of 0.6% NaCl gives ~200 IU/mL, so 50 IU = 0.25 mL. "
                    "The label sets no interval or course length; the usual extrapolation "
                    "from paediatric gonadotrophin protocols is twice weekly (3- and 4-day "
                    "intervals alternating) for 4 weeks, 8 doses, ONE course only."
                ),
                "dosage_ja": (
                    "添付文書（動物用セロトロピン）: 1回 50-200単位 を皮下または筋肉内に1日1回、"
                    "必要に応じて反復投与。犬の効能（雌の卵胞発育障害・無発情期の発情誘起、"
                    "雄の精巣下降不全）はすべて同一の用量範囲で、効能別の区分はない。"
                    "50-200単位の幅は効果の強弱を調整する幅ではなく体格差を吸収する配分である"
                    "（同じ添付文書で馬500-2,000、牛500-2,000、豚400-1,000単位）。"
                    "体格別の割り当て: 3kg未満 50単位、3-8kg 100単位、8-15kg 150単位、15kg超 200単位。"
                    "1,000単位のアンプルを添付の0.6%塩化ナトリウム液5mLで溶解すると約200単位/mLとなり、"
                    "50単位＝0.25mL。添付文書に投与間隔・総日数の規定はない。ヒト小児科の"
                    "ゴナドトロピン療法に準拠した実務上の運用は、週2回（3日間隔と4日間隔を交互）を"
                    "4週間・計8回で1クールとし、クールを反復しない。"
                ),
                "notes": (
                    "Hormonal therapy is NOT the recommended management of canine "
                    "cryptorchidism — bilateral orchiectomy at 6-12 months is, and the defect "
                    "is heritable, so a descended testis must not be taken as a licence to "
                    "breed. If used at all: only for an INGUINAL (palpable or sonographically "
                    "extra-abdominal) testis — abdominal retention does not respond; only "
                    "between about 8 and 16 weeks of age, before inguinal-ring closure; never "
                    "for a retractile testis, which returns to the scrotum on its own and "
                    "inflates apparent success rates. Spontaneous descent occurs up to 4-6 "
                    "months, so a descent after treatment cannot be attributed to the drug. "
                    "Do not escalate the dose for a non-responder: LH-receptor loss is "
                    "dose-dependent (Catt 1979) and eCG is a heterologous equine protein, so "
                    "a larger dose adds antigen and desensitisation, not descent. Stop and go "
                    "to surgery after one course. Reconstitute immediately before use; the "
                    "label directs prompt use after reconstitution, so splitting an ampoule "
                    "for later doses is off-label. Prescription-only (要指示医薬品) in Japan."
                ),
                "notes_ja": (
                    "犬の停留精巣の第一選択はホルモン療法ではなく、6-12ヶ月齢での両側精巣摘出である。"
                    "遺伝形質のため、下降したからといって繁殖に供してはならない。"
                    "実施する場合の条件: 鼠径型（触知可能、または超音波で鼠径輪より外側に確認できる）に限る"
                    "— 腹腔内型は反応しない。適期は概ね8-16週齢で、鼠径輪が閉鎖する前。"
                    "挙睾（retractile testis）には用いない（自然に陰嚢へ戻るため見かけの成功率を押し上げる）。"
                    "4-6ヶ月齢までは自然下降が起こるため、投与後の下降を薬剤の効果と断定できない。"
                    "無効例に増量してはならない — LH受容体の消失は用量依存性であり（Catt 1979）、"
                    "eCGはウマ由来の異種タンパクなので、増量は下降ではなく抗原量と脱感作を増やす。"
                    "1クールで終了し外科へ移行する。用時調製とし、添付文書が溶解後の速やかな使用を"
                    "指示しているため、分注して後日投与するのは適用外。要指示医薬品。"
                ),
            },
            "horse": {
                "safe": True,
                "dosage": (
                    "Label (Japan): 500-2,000 IU SC or IM once daily, repeated as required. "
                    "Mare — follicular developmental failure (ovarian hypoplasia, inactive "
                    "ovaries, ovarian atrophy). Stallion — testicular hypofunction "
                    "(oligospermia, mild necrospermia)."
                ),
                "dosage_ja": (
                    "添付文書: 1回 500-2,000単位 を皮下または筋肉内に1日1回、必要に応じて反復投与。"
                    "牝馬 — 卵胞発育障害（卵巣発育不全・卵巣静止・卵巣萎縮）。"
                    "牡馬 — 精巣機能減退（精子減少症、軽度の精子死滅症）。"
                ),
                "notes": (
                    "eCG has little or no LH-like action in the horse itself (the species of "
                    "origin), so it behaves as an FSH-like agent in equids — unlike the dual "
                    "activity seen in other species. For timed ovulation induction use hCG or "
                    "deslorelin instead. Repeated courses raise anti-eCG antibodies and blunt "
                    "the response."
                ),
                "notes_ja": (
                    "eCGは由来種である馬自身ではLH様作用がほとんどないため、馬ではFSH様製剤として"
                    "振る舞う（他種での二重活性とは異なる）。排卵時期の調整にはhCGまたはデスロレリンを"
                    "用いる。反復投与で抗eCG抗体が生じ反応が鈍化する。"
                ),
            },
            "cat": {
                "safe": False,
                "dosage": (
                    "Dose not established — the Japanese label carries no feline indication. "
                    "For feline ovulation induction or ovarian follicular cysts use hCG, for "
                    "which feline data exist."
                ),
                "dosage_ja": (
                    "用量は確立されていない — 添付文書に猫の効能はない。"
                    "猫の排卵誘起・卵胞嚢胞にはデータのあるhCGを用いる。"
                ),
                "notes": "No label indication and no controlled feline data.",
                "notes_ja": "効能の記載がなく、猫での対照データもない。",
            },
        },
        "contraindications": (
            "Abdominally retained testis (no response). Retractile testis (not a descent "
            "failure). Dogs over 6 months of age. Concurrent inguinal hernia. Previous eCG "
            "exposure with suspected anti-hormone antibody. Known hypersensitivity to "
            "gonadotrophins. Any intention to breed a treated cryptorchid dog (heritable "
            "trait). Label species other than those listed, and use outside the labelled "
            "indications."
        ),
        "contraindications_ja": (
            "腹腔内停留（反応しない）。挙睾（下降不全ではない）。6ヶ月齢を超えた犬。"
            "鼠径ヘルニアの併発。eCG製剤の投与歴があり抗ホルモン抗体が疑われる例。"
            "ゴナドトロピンへの過敏症の既往。治療した停留精巣犬を繁殖に供する意図がある場合"
            "（遺伝形質）。効能・効果に定めた目的以外の使用。"
        ),
        "side_effects": [
            "Hypersensitivity reaction",
            "Injection-site swelling or pain",
            "Anti-hormone antibody formation with loss of effect on repeat courses",
            "Superovulation and multiple pregnancy (females)",
            "LH-receptor downregulation / Leydig-cell desensitisation after high or repeated dosing",
        ],
        "side_effects_ja": [
            "過敏性反応",
            "注射部位の腫脹・疼痛",
            "抗ホルモン抗体の産生による反復投与時の効果減弱",
            "過排卵・多胎妊娠（雌）",
            "高用量・反復投与によるLH受容体のダウンレギュレーションとライディッヒ細胞の脱感作",
        ],
        "drug_interactions": [
            {
                "drug": "hCG (Human Chorionic Gonadotropin)",
                "effect": (
                    "Both act on the same LH receptor. Sequential or combined use accelerates "
                    "receptor downregulation and Leydig-cell desensitisation rather than "
                    "adding effect; it also increases heterologous protein load and antibody "
                    "formation."
                ),
                "effect_ja": (
                    "同一のLH受容体に作用する。連続・併用しても効果は相加せず、受容体の"
                    "ダウンレギュレーションとライディッヒ細胞の脱感作を早める。異種タンパクの負荷と"
                    "抗体産生も増える。"
                ),
                "severity": "moderate",
            },
            {
                "drug": "Deslorelin",
                "effect": (
                    "GnRH-superagonist implants desensitise pituitary gonadotrophs and also "
                    "the Leydig cells to LH (Junaidi 2007), so an eCG course given during or "
                    "after implant suppression gives a blunted or absent testosterone "
                    "response."
                ),
                "effect_ja": (
                    "GnRHスーパーアゴニストのインプラントは下垂体ゴナドトロフに加えライディッヒ細胞の"
                    "LHに対する反応性も脱感作させる（Junaidi 2007）。インプラント抑制中・抑制後に"
                    "eCGを投与してもテストステロン反応は鈍化または消失する。"
                ),
                "severity": "moderate",
            },
        ],
        "references": [
            "アスカアニマルヘルス. 動物用セロトロピン（注射用血清性性腺刺激ホルモン）添付文書. 2023年5月版.",
            "Thorsson AV, Christiansen P, Ritzen M. Efficacy and safety of hormonal treatment of cryptorchidism: current state of the art. Acta Paediatr 2007;96:628-630.",
            "Catt KJ, Harwood JP, Aguilera G, Dufau ML. Hormonal regulation of peptide receptors and target cell responses. Nature 1979;280:109-116.",
            "Ivell R, Anand-Ivell R. Biology of insulin-like factor 3 in human reproduction. Hum Reprod Update 2009;15:463-476.",
            "Min KS, Park JJ, Byambaragchaa M, Kang MH. Internalization of rat FSH and LH/CG receptors by rec-eCG in CHO-K1 cells. Dev Reprod 2017;21:111-120.",
            "Junaidi A, Williamson PE, Martin GB, et al. Pituitary and testicular endocrine responses to exogenous GnRH and LH in male dogs treated with GnRH agonist implants. Reprod Fertil Dev 2007;19:891-898.",
        ],
    },
]
