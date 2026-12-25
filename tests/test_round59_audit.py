"""2026-12 第85弾: チャット精度第59回。

閉鎖性子宮蓄膿症の文脈フラグ（未避妊＋発情後 — 分泌物の無い重症型が拾えなかった）、
誤飲フラグ＋消化管異物閉塞のレガシー新設、ネギ「の入った」形・「熱が下がらず」・
「よく鳴いて」・肉球のトゲ・緑色粘液便・「かさぶたになって治らない」・
「水に浮いてしまう」・馬の蹄叉腐爛（削蹄時所見）等のエイリアス是正。
"""

import warnings

from tests.test_round46_audit import _dog, _horse, _sp

warnings.filterwarnings("ignore")


class TestChatClinicalAccuracyAuditRound59:
    def test_closed_pyometra_surfaces_without_discharge(self):
        ids, top = _dog("避妊していないメスで、発情のあと元気がなく水をたくさん飲みます")
        assert "intact_female_estrus" in ids, ids
        assert "子宮蓄膿症" in top[0], top

    def test_open_pyometra_rank1_unchanged(self):
        ids, top = _dog("陰部から膿が出て水をよく飲みます")
        assert "子宮蓄膿症" in top[0], top

    def test_plain_pupd_not_hijacked_by_pyometra(self):
        _, top = _dog("水をよく飲んで痩せてきました")
        assert not any("子宮蓄膿" in t for t in top), top

    def test_foreign_body_ingestion_ranks_obstruction_first(self):
        ids, top = _dog("おもちゃの破片を飲み込んでしまい、何度も吐いてごはんを食べません")
        assert "foreign_body_ingestion" in ids, ids
        assert "消化管異物閉塞" in top[0], top

    def test_plain_vomiting_anorexia_not_hijacked_by_foreign_body(self):
        _, top = _dog("吐いていて食欲がありません")
        assert not any("異物" in t for t in top), top

    def test_onion_in_food_form_extracts(self):
        ids, top = _dog("さっきネギの入ったスープを飲んでしまいました")
        assert "onion_ingestion" in ids, ids
        assert any("タマネギ" in t or "ニンニク" in t for t in top), top

    def test_cat_senior_vocal_weight_loss_is_hyperthyroid(self):
        ids, top = _sp("高齢の猫が最近よく鳴いて、食べているのに痩せてきました", "cat")
        assert "vocalization_changes" in ids, ids
        assert any("甲状腺" in t for t in top), top

    def test_cat_persistent_fever_distension_is_fip(self):
        ids, top = _sp("若い猫でお腹がふくれて熱が下がらず、元気がありません", "cat", 5)
        assert "fever" in ids, ids
        assert any(("伝染性腹膜炎" in t) or ("FIP" in t) for t in top), top

    def test_cat_faint_jaundice_modifier_stripped(self):
        ids, top = _sp("数日前からごはんを全く食べず、白目がうっすら黄色い気がします", "cat", 4)
        assert "jaundice" in ids, ids
        assert any(("肝" in t) or ("胆管" in t) for t in top), top

    def test_cat_ear_tip_nonhealing_crust_surfaces_scc(self):
        _, top = _sp("耳の先が黒いかさぶたになって治りません", "cat", 4)
        assert any("扁平上皮癌" in t for t in top), top

    def test_dog_paw_thorn_lands_on_interdigital(self):
        ids, top = _dog("散歩のあと肉球の間にトゲが刺さっていました")
        assert "paw_redness" in ids, ids
        assert any("趾間" in t for t in top), top

    def test_ferret_green_mucoid_diarrhea_surfaces_ece(self):
        ids, top = _sp("緑色の粘液のような下痢が続いています", "ferret", 3)
        assert "green_diarrhea" in ids, ids
        assert any(("カタル性腸炎" in t) or ("ECE" in t) for t in top), top

    def test_amphibian_floating_distension(self):
        ids, top = _sp("お腹がぱんぱんに膨れて水に浮いてしまいます", "amphibian", 4)
        assert "buoyancy_problems" in ids and "bloating" in ids, ids
        assert any(("浮腫" in t) or ("浮遊" in t) or ("腹水" in t) for t in top), top

    def test_horse_thrush_farrier_finding(self):
        ids, top = _horse("削蹄のときに蹄の底から黒い臭い液が出ました")
        assert "hoof_thrush" in ids, ids
        assert "蹄叉腐爛" in top[0], top

    def test_cat_pollakiuria_word_order_and_zu_form(self):
        ids, top = _sp("一日に何回もトイレに行くのに少ししか出ず、陰部を舐めています", "cat", 4)
        assert "frequent_urination" in ids and "straining_to_urinate" in ids, ids
        assert any(("膀胱炎" in t) or ("尿" in t) for t in top), top

    def test_dog_otitis_renyokei_variants(self):
        ids, top = _dog("耳をしきりに掻いて頭を振り、耳から茶色いカスが出ます")
        assert {"ear_scratching", "head_shaking", "ear_discharge"} <= ids, ids
        assert any("外耳炎" in t for t in top[:2]), top

    def test_ferret_persistent_estrus_path_unchanged(self):
        ids, _ = _sp("発情が続いて陰部が腫れています", "ferret")
        assert "persistent_estrus" in ids and "intact_female_estrus" not in ids, ids
