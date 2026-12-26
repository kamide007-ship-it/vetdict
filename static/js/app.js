const SPECIES_ICONS={dog:"\u{1F415}",cat:"\u{1F408}",horse:"\u{1F434}",rabbit:"\u{1F407}",hamster:"\u{1F439}",guinea_pig:"\u{1F43E}",chinchilla:"\u{1F43E}",ferret:"\u{1F43E}",hedgehog:"\u{1F994}",sugar_glider:"\u{1F43E}",degu:"\u{1F43E}",bird:"\u{1F426}",parakeet:"\u{1F424}",parrot:"\u{1F99C}",reptile:"\u{1F98E}",tortoise:"\u{1F422}",snake:"\u{1F40D}",lizard:"\u{1F98E}",amphibian:"\u{1F438}",fish:"\u{1F41F}",cattle:"\u{1F404}",sheep:"\u{1F411}",exotic_other:"\u{1F43E}"};

/* ===== Admin / Pro access control ===== */
// Admin verification handled server-side
// OPEN BETA: All users get Pro access for free.
// Set to false when launching paid plans.
const OPEN_BETA=true;
let isAdmin=false;
let isPro=false;

// Debug logging — only emits when running locally or with ?debug=1
const _DEBUG=(()=>{try{const h=location.hostname;return h==="localhost"||h==="127.0.0.1"||h===""||location.search.indexOf("debug=1")>=0;}catch(e){return false;}})();
function debugWarn(){if(_DEBUG&&typeof console!=="undefined")console.warn.apply(console,arguments);}
function debugError(){if(_DEBUG&&typeof console!=="undefined")console.error.apply(console,arguments);}

// Clipboard helper with execCommand fallback for older/iframe-blocked contexts.
async function copyToClipboard(text){
  try{
    if(navigator.clipboard&&window.isSecureContext){
      await navigator.clipboard.writeText(text);
      return true;
    }
  }catch(e){debugWarn("clipboard.writeText failed, falling back",e);}
  try{
    const ta=document.createElement("textarea");
    ta.value=text;
    ta.setAttribute("readonly","");
    ta.style.position="fixed";ta.style.top="-1000px";ta.style.opacity="0";
    document.body.appendChild(ta);
    ta.select();
    const ok=document.execCommand("copy");
    document.body.removeChild(ta);
    return ok;
  }catch(e){debugError("copy fallback failed",e);return false;}
}

// Coerce a possibly string/undefined field into an array. Some drug entries
// store list fields (side_effects, routes, …) as comma-separated strings;
// rendering them as arrays without this guard throws and blanks the whole list.
function toList(v){
  if(Array.isArray(v))return v;
  if(typeof v==="string")return v.split(/[、,，]/).map(s=>s.trim()).filter(Boolean);
  return v==null?[]:[v];
}

/* Guarded localStorage accessors. iOS Safari with "Block All Cookies" (and some
   private-browsing modes) throws a SecurityError on ANY localStorage access, so a
   single bare call in the boot path used to kill the entire init (no bottom nav,
   no tab handlers — every tap dead on mobile). All storage access goes through
   these; a blocked store degrades to "no persistence", never to a dead page. */
function lsGet(k){try{return window.localStorage.getItem(k);}catch(_){return null;}}
function lsSet(k,v){try{window.localStorage.setItem(k,v);}catch(_){}}
function lsRemove(k){try{window.localStorage.removeItem(k);}catch(_){}}

async function checkAccess(){
  const params=new URLSearchParams(location.search);
  if(OPEN_BETA) isPro=true;
  if(params.get("pro")==="activated"){
    lsSet("vetdict-pro","1");
    isPro=true;
    history.replaceState(null,"",location.pathname+location.hash);
  }
  const adminParam=params.get("admin");
  if(adminParam){
    try{
      const r=await fetchWithTimeout("/api/admin/verify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({token:adminParam})},5000);
      const d=await r.json();
      if(d.valid){lsSet("vetdict-admin","1");isAdmin=true;isPro=true;}
      else{lsRemove("vetdict-admin");}
    }catch(e){/* network error — skip admin */}
    history.replaceState(null,"",location.pathname+location.hash);
  } else if(lsGet("vetdict-admin")==="1"){
    isAdmin=true;isPro=true;
  }
  if(!OPEN_BETA&&lsGet("vetdict-pro")==="1"){
    isPro=true;
    const subId=lsGet("vetdict-subscription-id");
    if(subId){
      fetchWithTimeout("/api/paypal/verify",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({subscription_id:subId})},5000)
      .then(function(r){return r.json();})
      .then(function(d){if(!d.active){lsRemove("vetdict-pro");lsRemove("vetdict-subscription-id");isPro=false;document.body.classList.remove("is-pro");}})
      .catch(function(){});
    }
  }
  document.body.classList.toggle("is-admin",isAdmin);
  document.body.classList.toggle("is-pro",isPro);
  if(isAdmin){
    const badge=document.createElement("div");
    badge.className="admin-badge";
    badge.textContent="Admin";
    badge.title=t("adminBadgeTitle")||"Admin mode";
    document.body.appendChild(badge);
  }
}

/* ===== Bilingual i18n system ===== */
let currentLang="ja";
/* 疾患数はサーバーが <html data-diseases> に入れる（api/disease_count.py）。ここに数字を書かない */
const DISEASES_LABEL=document.documentElement.dataset.diseases||"";
const I18N={
  ja:{
    skipLink:"メインコンテンツへスキップ",
    logoSub:"獣医師のための臨床意思決定支援",
    navChecker:"鑑別診断",navDatabase:"疾患データベース",navChat:"臨床相談",navDrugs:"薬品辞書",navAnesthesia:"鎮静・麻酔",navEmergency:"🚨 緊急対応",
    cardEmergency:"🚨 緊急プロトコル / クイックリファレンス",emergencyImportant:"⚠ 重要:",emergencyDisclaimer:"緊急時は同時並行的に対応が必要です。本プロトコルは標準的な対応の参考ですが、実際の施行には熟練した獣医師の臨床判断が必須です。各薬品の用量・投与経路は処方前に必ず再確認してください。",
    emergencyTriggerSigns:"認識すべき徴候",emergencyKeyDrugs:"主要薬剤",emergencyMonitoring:"モニタリング指標",emergencyStepsTitle:"対応プロトコル",emergencyTimeTarget:"目標時間",
    landingChatTitle:"臨床症状から鑑別診断",
    heroTrustSpecies:"犬猫〜エキゾチック23動物種対応",heroTrustRef:"190+学術文献に基づく",heroTrustTests:"3,800+自動テスト検証済み",heroTrustOss:"オープンソース開発",
    landingChatHint:'臨床症状を入力すると鑑別疾患リストを生成します。<br/><span style="font-size:.76rem;color:var(--gray-500)">例: 「嘔吐 食欲不振 体重減少」「polyuria polydipsia lethargy」</span>',
    heroBadge:"現役獣医師が開発 — 臨床現場の鑑別診断を支援",
    heroAudience:"獣医師・獣医学生のための臨床支援ツール",
    heroLead:"臨床症状から鑑別疾患リストを即座に生成。",
    heroCta:"動物種を選択して鑑別診断を開始",heroCtaDb:"疾患データベースを見る",
    statDiseases:"疾患数",statSpecies:"対応動物種",statSymptoms:"症状項目",statDrugs:"薬品数",statProtocols:"麻酔プロトコル",
    heroStatsAria:"データベース統計",
    heroCredit:'開発: <a href="https://www.minamisoma-vet.com/" target="_blank" rel="noopener noreferrer">南相馬アニマルクリニック</a> 獣医師 上手 健太郎',
    sponsorDesc:"獣医師考案・国内製造・競走馬理化学研究所検査合格",
    sponsorCta:"詳細 →",
    sponsorAria:"スポンサー: Equine & Canine Vet Nutrition (caninevet.jp) — 別タブで開きます",
    selectSpecies:"動物種を選択",
    cardSymptoms:"&#9745; 症状を選択",cardResults:"&#128202; 検索結果",
    breedLabel:"品種を選択（任意）",breedNone:"品種を選択しない",
    symptomSearchPh:"症状を検索... (例: 咳, vomiting, 下痢)",
    analyzeBtn:"鑑別疾患を検索",checkerGuide:'💡 <strong>使い方:</strong> 上の症状リストからチェックを入れ、「鑑別疾患を検索」を押してください。<br/>症状が多いほど精度が向上します（3つ以上推奨）。',
    labSectionTitle:"&#128300; 検査値を入力（任意）",
    labCatRenal:"腎機能",labCatHepatic:"肝機能",labCatMetabolic:"代謝・膵",labCatElectrolyte:"電解質",labCatCBC:"CBC",labCatEndocrine:"内分泌・炎症・尿",
    labClear:"検査値をクリア",
    labImport:"📷 画像/テキストから取込",
    painScaleTitle:"&#x1F9D1;&#x200D;&#x2695;&#xFE0F; 痛みの評価 (CSU Pain Scale)",
    painScaleHint:"Colorado State University 犬急性痛みスケール（0〜4）を選択してください。",
    painDesc0:"快適、リラックス、尾を振る",
    painDesc1:"やや落ち着かない、リップリッキング",
    painDesc2:"体位変換、うめき声、食欲低下",
    painDesc3:"鳴き声、動かない、触ると攻撃的",
    painDesc4:"横臥、叫び声、硬直、無反応",
    resultsEmpty:'動物種を選択し、症状にチェックを入れて<br/>「鑑別疾患を検索」を押してください',
    resultsSelectSymptom:"症状を選択してください",
    selectSpeciesFirst:"まず動物種を選択すると、その種の症状リストが表示されます",
    selectSpeciesFirstBtn:"動物種を選択する",
    cardDiseaseDb:"&#128218; 疾患データベース",
    diseaseSearchPh:"疾患名で検索... (例: 腎臓, colic, 感染)",
    cardChat:"&#128172; 症状相談",
    chatWelcome:'臨床症状を日本語または英語で入力してください。<br/>例: 「3歳猫 嘔吐 食欲廃絶 黄疸」「5yo dog PU/PD weight loss」<br/><br/><em style="font-size:.76rem;color:var(--gray-500)">※ 本ツールは臨床意思決定支援を目的とした参考情報を提供するものです。確定診断には臨床所見・検査結果との総合判断が必要です。</em>',
    chatInputPh:"臨床症状を入力...",chatSend:"送信",
    chatModeFree:"自由入力",chatModeGuided:"問診モード",
    guidedStart:"問診を開始",guidedNext:"次へ",guidedFinish:"結果を見る",guidedMore:"他の症状もある",guidedRestart:"最初からやり直す",
    guidedSelectCategory:"カテゴリを選んでください",guidedSelectSymptoms:"当てはまる症状を選んでください",
    guidedInterimTitle:"現在の診断候補",guidedFinalTitle:"問診結果",
    cardDrugs:"&#128138; 薬品辞書",
    cardAnesthesia:"&#128137; 鎮静・麻酔プロトコル",
    anesthesiaSearchPh:"薬品名・プロトコルを検索... (例: propofol, ketamine, 鎮静)",
    noAnesthesiaMatch:"該当するプロトコルがありません",
    anesthesiaOverviewLabel:"概要",anesthesiaFastingLabel:"絶食指針",
    anesthesiaRiskLow:"低リスク",anesthesiaRiskModerate:"中リスク",anesthesiaRiskHigh:"高リスク",
    anesthesiaDose:"用量",anesthesiaRoute:"投与経路",anesthesiaOnset:"効果発現",anesthesiaDuration:"持続時間",
    anesthesiaMonitoring:"モニタリング項目",anesthesiaTarget:"目標値",
    anesthesiaBreedConsider:"品種別注意事項",anesthesiaSelectSpecies:"動物種を選択すると、種別の鎮静・麻酔プロトコルが表示されます",
    anesthesiaAsaTitle:"ASA身体状態分類",anesthesiaAsaGuidance:"麻酔管理指針",
    anesthesiaWeightLabel:"体重",anesthesiaEmergency:"緊急プロトコル",anesthesiaCalcDose:"計算投与量",anesthesiaCalcRange:"範囲",
    anesthesiaPrint:"麻酔チェックリスト印刷",anesthesiaPrintTitle:"麻酔チェックリスト",
    anesthesiaPrintPatient:"患者情報",anesthesiaPrintSpecies:"動物種",anesthesiaPrintWeight:"体重",anesthesiaPrintDate:"日付",
    anesthesiaPrintPreop:"術前チェック",anesthesiaPrintIntraop:"術中チェック",anesthesiaPrintPostop:"術後チェック",
    anesthesiaPrintPreopItems:"絶食確認,体重測定,血液検査,胸部X線,心電図,静脈カテーテル留置,輸液準備",
    anesthesiaPrintIntraopItems:"モニター装着（SpO2/ETCO2/ECG/BP）,気管チューブサイズ確認,緊急薬品準備（アトロピン/エピネフリン）,保温装置,輸液速度設定",
    anesthesiaPrintPostopItems:"抜管タイミング確認,体温モニタリング,疼痛評価,覚醒状態確認,飲水・食事再開時期",
    anesthesiaAsaFilter:"ASA分類",anesthesiaAsaAll:"全ASA",
    anesthesiaSafetyTitle:"安全性情報",
    anesthesiaContraindicated:"禁忌",anesthesiaCaution:"慎重投与",anesthesiaMonitorExtra:"要モニタリング",
    drugSearchPh:"薬品名・商品名で検索... (例: バイトリル, メロキシカム)",
    drugBrandHit:"商品名",
    drugNoMatchHint:"一般名（エンロフロキサシン）・商品名（バイトリル）・英語名（enrofloxacin）のいずれでも検索できます。",
    drugClearFilters:"フィルタを解除して %n% 件を表示",
    allCategories:"全カテゴリ",allSpecies:"全動物種",speciesAny:"動物種（任意）",
    calcTitle:"🧮 臨床計算機（用量・CRI・輸液・カロリー・チョコ中毒・輸血・BSA）",
    emergencyCalcLink:"🧮 臨床計算機を開く（CRI・輸液・チョコ中毒・輸血）",
    interactionCheckerTitle:"⚠️ 薬品相互作用チェッカー",interactionCheckerDesc:"複数の薬品を併用する際の相互作用を確認します。薬品名（一般名・商品名・日英どちらでも可）をカンマ区切りで入力するか、薬品リストの「相互作用チェックに追加」からワンタップで追加できます。",interactionCheckBtn:"チェック",interactionInputPh:"例: バイトリル, メロキシカム",
    drugCompareTitle:"他の獣医薬リファレンスとの比較",
    drugCompareHint:"（クリックで展開）",
    drugCompareIntro:"日常診療での使い分けの参考に、VetDict・Plumb's Veterinary Drugs・VIN（Veterinary Information Network）の特徴を比較しました。",
    drugCompareColFeature:"機能",
    drugCompareRowSource:"主な情報源",
    drugCompareVetdictSource:"Plumb's (9th ed.) / Papich (5th ed.) / BSAVA / Carpenter Formulary 等",
    drugCompareCompetitorSource1:"自社編集チームによる最新薬理データ",
    drugCompareCompetitorSource2:"複数の専門書 + 専門医の臨床知見",
    drugCompareRowFreq:"更新頻度",
    drugCompareVetdictFreq:"定期的（開発者による手動更新）",
    drugCompareCompetitorFreq1:"リアルタイム（新薬・副作用情報）",
    drugCompareCompetitorFreq2:"随時（フォーラムでの議論が先行）",
    drugCompareRowSpecies:"対応動物種",
    drugCompareVetdictSpecies:"21種（魚・エキゾチック等に強い）",
    drugCompareCompetitorSpecies1:"主要ペット・馬・産業動物",
    drugCompareCompetitorSpecies2:"全方位",
    drugCompareRowInteraction:"相互作用チェック",
    drugCompareVetdictInteraction:"疾患DB内の記述・麻酔禁忌ルールに基づく",
    drugCompareCompetitorInteraction1:"専用の相互作用シミュレーターあり",
    drugCompareCompetitorInteraction2:"検索・フォーラムでの相談",
    drugCompareRowOwner:"飼い主用資料",
    drugCompareVetdictOwner:"なし（臨床家向け特化）",
    drugCompareCompetitorOwner1:"多言語のクライアントハンドアウト付",
    drugCompareCompetitorOwner2:"飼い主向け解説サイト（Veterinary Partner）",
    drugCompareRowLang:"言語",
    drugCompareVetdictLang:"日本語・英語",
    drugCompareCompetitorLang1:"英語",
    drugCompareCompetitorLang2:"英語（一部機械翻訳）",
    drugCompareAnalysisTitle:"忖度なしの詳細分析",
    drugComparePoint1Title:"検索精度と「出典」の信頼性",
    drugComparePoint1Body:"VetDictはPlumb's・BSAVA等の世界標準の文献をベースに、現役の獣医師が日本語で整理。「日本で手に入る薬剤の一般名・商品名」で検索できる実用性が強み。一方、Plumb's最新版は米FDAの最新認可情報が即座に反映され、学術的な「最先端の正確性」では出版社直営ツールが最強。",
    drugComparePoint2Title:"「使い勝手」という名の精度",
    drugComparePoint2Body:"VetDictは「嘔吐」と日本語で入力 → 鑑別疾患 → 推奨薬剤への導線が短い。VIN等は情報量が多いぶん、特定薬剤の「今すぐ知りたい用量」に辿り着くまで時間がかかる場合あり。",
    drugComparePoint3Title:"エキゾチック・特殊動物の網羅性",
    drugComparePoint3Body:"ハリネズミ・フクロモモンガ・魚といった通常の薬剤ハンドブックでは情報が薄い動物種の投与量を日本語でまとめている点は他にない強み。Carpenter's Formulary等のエッセンスを一つの窓口で提供。",
    drugCompareConclTitle:"結論：使い分けの推奨",
    drugCompareConclDailyLabel:"日常診療（VetDict）:",
    drugCompareConclDailyBody:"「この疾患に対する一般的な用量は？」「エキゾチックの投与量は？」を日本語で即座に引きたい場面に最適。",
    drugCompareConclAdvLabel:"難症例・新薬（Plumb's / VIN）:",
    drugCompareConclAdvBody:"複数薬剤の相互作用や副作用の最新報告（エビデンス）を原文で確認したい場合は、Plumb's（有料版）やVINの専門医ネットワークを参照。",
    drugCompareDisclaimer:"※ 比較は2026年時点の各サービス公開情報に基づく一般的な傾向であり、個別の機能差は変動します。最終判断は必ず原典・添付文書をご確認ください。",
    sponsorTagline:"獣医師が考案・国内製造 — 競走馬理化学研究所の検査合格",
    sponsorSpecies:"対応動物種: 馬・犬・猫",
    sponsorIntro:"獣医師が考案・国内製造 — 競走馬理化学研究所の検査合格",
    sponsorSpecies:"対応動物種: 馬・犬・猫",
    spCatMetabolic:"代謝サポート",
    spNmnName:"NMN-ミトコンドリアアシスト",
    spNmnDesc:"NMN 5000mg + システイン 10500mg + α-リポ酸配合。NAD+産生をサポート。",
    spCatAmino:"アミノ酸",
    spAminoDesc:"BCAA + 全必須アミノ酸 + カルニチン + シトルリン + グルタミン + ビタミンC配合。",
    spCatGut:"消化管サポート",
    spCpDesc:"サイリウム + プレバイオティクス + プロバイオティクス配合。",
    spCatJoint:"関節・運動器",
    spJointDesc:"高容量MSM配合。関節・筋肉・腱のサポートに。",
    spHorseDog:"馬・犬",
    sponsorOthers:"その他:",
    labUsgUnit:"比重",
    sponsorEquine:"馬用サプリメント",sponsorCanine:"犬用サプリメント",
    footerDisclaimer:"※ 本サービスは獣医師の臨床意思決定を支援するための参考情報を提供するものであり、確定診断を代替するものではありません。",
    footerCredit:'開発: <a href="https://www.minamisoma-vet.com/" target="_blank" rel="noopener noreferrer">南相馬アニマルクリニック</a> 獣医師 上手 健太郎 (Kentaro Kamide, DVM)',
    refTitle1:"引用文献・参考資料 ― 疾患データベース",
    refTitle2:"品種疾患リスク・遺伝疾患",
    refTitle3:"症状の臨床的重み付け・尤度比",
    refTitle4:"エキゾチック動物・鳥類・爬虫類",
    refTitle5:"馬疾患データベース",
    refTitle6:"関連サービス・データベース",refTitle7:"薬品辞書",refTitle8:"魚病・水産学",
    // Dynamic UI strings
    analyzing:"解析中...",
    noSymptomData:"症状データを読み込めませんでした",
    noMatchingSymptom:"該当する症状がありません",
    noSymptomsSelected:"症状が選択されていません",
    noDiseasesFound:"一致する疾患は見つかりませんでした",
    loadFailed:"読み込みに失敗しました",
    retry:"再試行",
    reload:"再読み込み",
    networkError:"サーバーとの通信に失敗しました。ネットワーク接続を確認してください。",
    networkErrorTimeout:"接続がタイムアウトしました。",
    networkErrorOffline:"オフラインです。ネットワーク接続を確認してください。",
    networkErrorServer:"サーバーエラーが発生しました。",
    networkErrorDetail:"詳細: ",
    noDiseaseMatch:"該当する疾患がありません",
    noDrugMatch:"該当する薬品がありません",
    errorPrefix:"エラー: ",
    overallAssessment:"総合評価: ",
    commError:"通信エラーが発生しました。ネットワーク接続を確認の上、再試行してください。",
    noResponse:"応答を取得できませんでした",
    diseaseCount:"%filtered% / %total% 件表示",
    catLabels:{respiratory:"呼吸器",digestive:"消化器",neurological:"神経",musculoskeletal:"運動器",dermatological:"皮膚",urinary:"泌尿器",ophthalmological:"眼",cardiovascular:"循環器",cardiac:"循環器",behavioral:"行動",udder:"乳房",general:"全身",skin:"体表・外観",fins:"鰭",gills:"鰓",eyes:"眼",eye:"眼",ocular:"眼",ears:"耳",eyes_ears:"眼・耳",oral:"口腔",internal:"内科・全身",developmental:"発達",limb:"四肢",hoof:"蹄",dental:"歯科",repository_exam:"検査所見",toxic:"中毒",foal:"子馬",immune:"免疫",endocrine:"内分泌",misc:"その他",body:"腹部・体型",parasites:"寄生虫",emergency:"急変",reproductive:"繁殖",behavior:"行動",other:"その他"},
    sevLabels:{low:"軽度",moderate:"中等度",high:"重度",emergency:"緊急"},
    dtDescription:"説明",dtPathophysiology:"病態生理",dtCauses:"原因",dtPrevention:"予防",dtTreatment:"治療",dtPrognosis:"予後",
    dtClinicalSigns:"臨床徴候",dtDiagnosis:"診断",
    dtMatchedSymptoms:"一致した症状",dtRecommendedTests:"推奨検査",dtRecTestList:"推奨検査一覧:",
    dtSymptoms:"症状",
    dtContraindications:"禁忌事項",dtRoutes:"投与経路",dtFormulations:"製剤",dtInteractions:"薬物相互作用",dtSpeciesInfo:"動物種別情報:",dtMechanism:"作用機序",dtSideEffects:"主な副作用",
    safe:"安全",contraindicated:"禁忌",dosageLabel:"投与量: ",
    sponsorVetLabel:"獣医師考案・国内製造・競走馬理化学研究所検査合格",
    productDetails:"製品詳細 \u2192",
    speciesCardDisease:"疾患",speciesCardDrug:"薬品",
    quickNavDiseaseDb:"疾患データベース",quickNavDrugs:"薬品辞書",quickNavChat:"臨床相談",quickNavAnesthesia:"鎮静・麻酔",quickNavChecker:"鑑別診断",quickNavEmergency:"緊急対応",
    quickNavPrompt:"機能を選択してください",
    quickNavDefault:"データベースを直接閲覧",
    emptyStateSelectSpecies:"動物種を選択してください",
    emptyStateDiseaseDb:"動物種を選択すると、その種に対応する疾患データベースが表示されます",
    emptyStateDiseaseDbHint:"または上の検索ボックスに病名を入力すると、全23動物種から横断検索できます",
    xspeciesSearching:"全動物種から検索中…",
    xspeciesResultsLabel:"全種横断の検索結果（種を選ばずに調べられます）",
    emptyStateDrugs:"薬品辞書は動物種に関わらず全薬品を表示できます",
    emptyStateAnesthesia:"動物種を選択すると、種別の鎮静・麻酔プロトコルが表示されます",
    emptyStateSelectBtn:"動物種を選択する",
    breadcrumbHome:"トップ",breadcrumbNoSpecies:"動物種未選択",
    kbdShortcutsHint:"キーボード: Ctrl+1〜5でタブ切替",
    globalSearchPh:"疾患・薬品・症状・救急を検索（例: バイトリル, 嘔吐）",
    menuOpen:"メニューを開く",menuClose:"メニューを閉じる",
    removeLabel:"%s%を削除",
    painLabels:["痛みなし","軽度","中等度","中〜重度","重度"],
    painScoreLabel:"スコア",
    showMoreItems:"さらに表示 (残り%n%件)",
    metabSupport:"代謝サポート",aminoAcid:"アミノ酸",digestSupport:"消化管サポート",jointSupport:"関節・運動器",
    mdCombinations:"疾患の組み合わせ候補",mdAmbiguous:"曖昧な症状が検出されました",mdConfidence:"信頼度分析",mdClarifying:"確認質問",mdGuidance:"診断ガイダンス",mdRecommendations:"推奨事項",mdActive:"複合疾患モード",mdAnalyzing:"複合疾患の組み合わせを分析中...",
    resultsDisclaimer:"本結果は鑑別診断の参考情報です。確定診断・治療方針は臨床所見・検査結果と併せて総合的にご判断ください。",
    feedbackQuestion:"この鑑別診断リストは臨床的に参考になりましたか？",
    feedbackYes:"参考になった",
    feedbackNo:"改善の余地あり",
    feedbackThanks:"フィードバックありがとうございます。",
    shareResults:"鑑別診断結果を共有",shareCopy:"コピー",shareCopied:"コピー済み",
    husbandryTitle:"飼育環境ガイド",husbandryTemp:"適正温度",husbandryHumidity:"適正湿度",husbandryHousing:"飼育環境",husbandryDiet:"食事",husbandryEnrichment:"エンリッチメント",husbandrySocial:"社会性",husbandryNotes:"その他の注意",husbandryLoading:"飼育環境情報を読み込み中...",husbandryError:"飼育環境情報の取得に失敗しました",
    offlineBanner:"オフラインです — 一部機能が制限されます",
    mobileNavChecker:"鑑別",mobileNavDatabase:"疾患DB",mobileNavChat:"相談",mobileNavDrugs:"薬品",mobileNavAnesthesia:"麻酔",mobileNavEmergency:"緊急",
    sortByConfidence:"信頼度順",sortBySeverity:"重症度順",sortByDefault:"標準",
    speciesFilterPh:"動物種を検索...",
    stepSpecies:"動物種",stepSymptoms:"症状",stepResults:"結果",
    // Header / aria-labels (i18n via data-i18n-aria / data-i18n-title)
    ariaHomeLink:"VetDict ホーム",
    ariaSearchInput:"疾患・薬品を検索",
    ariaSpeciesFilter:"動物種でフィルター",
    titleSpeciesFilter:"動物種で絞り込み",
    ariaCategoryFilter:"カテゴリーでフィルター",
    titleCategoryFilter:"症状カテゴリーで絞り込み",
    ariaCloseFilter:"閉じる",
    ariaMainNav:"メインナビゲーション",
    ariaLangToggle:"表示言語",
    ariaClearSearch:"検索をクリア",
    ariaSpeciesFilterDialog:"動物種フィルター",
    ariaCategoryFilterDialog:"症状カテゴリーフィルター",
    speciesFilterTitle:"動物種で絞り込み",
    categoryFilterTitle:"症状カテゴリーで絞り込み",
    filterReset:"リセット",
    // Cookie consent
    cookieConsentRegion:"Cookieに関するお知らせ",
    cookieConsentText:"当サイトでは利用状況の改善のためGoogle Analyticsを使用しています。あなたの選択は localStorage に保存され、後から設定変更できます。",
    cookiePrivacyLink:"プライバシーポリシー",
    cookieAccept:"同意する",
    cookieReject:"拒否する",
    cookieDismiss:"後で決める",
    cookieDismissAria:"同意せずに閉じる",
    dashboardOpen:"統計ダッシュボード",
    dashboardOpenAria:"統計ダッシュボードを開く",
    helpButton:"使い方ガイド",
    helpGuideAria:"使い方ガイドを開く",
    helpTitle:"VetDict — 使い方ガイド",
    helpClose:"閉じる",
    // Pricing
    pricingSubtitle:"現在オープンベータ — 獣医師・獣医学生は全機能を無料でご利用いただけます",
    pricingBadge:"オープンベータ",
    pricingHeader:"全機能無料",
    pricingPeriodOriginal:"¥980/月",
    pricingFeature1:"鑑別診断リスト生成（全23動物種）",
    pricingFeature2:`疾患データベース<strong>${DISEASES_LABEL}疾患</strong>閲覧`,
    pricingFeature3:"薬品辞書<strong>600+薬品</strong>・種別投与量",
    pricingFeature4:"臨床相談チャット<strong>無制限</strong>",
    pricingFeature5:"検査値入力・疼痛スケール対応",
    pricingFeature6:"エキゾチック含む全23動物種対応",
    pricingCtaText:"現在すべて無料でご利用中",
    pricingNote:"正式リリース後は一部機能が有料プラン（¥980/月）に移行予定です",
    signupHeading:"🔔 正式リリース時に<span style=\"color:var(--green)\">早期割引</span>で通知を受け取る",
    signupSubtext:"ベータ期間中にご登録の獣医師限定の特典あり",
    signupEmailPh:"メールアドレス",
    signupBtn:"無料で登録",
    signupBtnSubmitting:"登録中...",
    signupBtnDone:"登録済み",
    signupSpamNote:"※ スパムは送りません。配信停止はいつでも可能です。",
    signupInvalidEmail:"有効なメールアドレスを入力してください",
    signupSuccess:"登録完了！正式リリース時にお知らせします。",
    signupGenericError:"エラーが発生しました",
    signupNetworkError:"通信エラー。時間をおいて再度お試しください。",
    // Footer / share
    shareSection:"VetDictを広める",
    shareXLabel:"X (Twitter) でポストする",
    shareFbLabel:"Facebook でシェアする",
    shareLineLabel:"LINE で送る",
    sharePostX:"X (Twitter)",sharePostXSub:"でポストする",
    sharePostFb:"Facebook",sharePostFbSub:"でシェアする",
    sharePostLine:"LINE",sharePostLineSub:"で送る",
    footerRegulatory:"本サービスは獣医師・獣医学生を対象とした臨床意思決定支援ツールです。AI解析結果は鑑別診断の参考情報であり、確定診断・治療方針の決定には臨床所見・検査結果との総合判断が必要です。本サービスは医療機器・動物用医療機器としての承認・認証を受けておらず、FDA（米国食品医薬品局）未承認、農林水産省動物用医療機器未認証です。",
    footerAiDisclosure:"⚠️ AI生成データの開示: 本データベースの治療プロトコル・症状・推奨検査の一部はAI支援で生成され獣医師レビューを経ています。エビデンスグレード（A/B/C/D）でデータ品質を可視化していますが、用量・薬品相互作用は処方前に必ず原典（Plumb's等）で再確認してください。",
    footerDeveloperHeading:"開発者",
    footerDatabaseHeading:"データベース",
    footerDbDiseases:"疾患データベース",
    footerDbSymptoms:"症状から調べる",
    footerDbDrugs:"動物用医薬品辞典",
    footerDbAnesthesia:"鎮静・麻酔プロトコル",
    footerLinksHeading:"リンク",
    footerLegalHeading:"法務",
    footerLegalTerms:"利用規約",
    footerLegalPrivacy:"プライバシーポリシー",
    footerLegalTokushoho:"特定商取引法に基づく表記",footerLegalCookies:"Cookie設定",
    footerCopyright:"© 2026 Equine Vet Synapse. All rights reserved.",
    footerPaypal:"PayPal: equinevet.owners@gmail.com",
    // Analyze button states
    analyzeSearchingDb:"データベース検索中...",
    diseasesFoundToast:"%n%件の疾患が見つかりました",
    diseasesNoneFoundToast:"該当疾患が見つかりませんでした。症状を追加してください。",
    // Admin
    adminBadgeTitle:"管理者モード — 全機能アンロック済み",
  },
  en:{
    skipLink:"Skip to main content",
    logoSub:"Clinical Decision Support for Veterinarians",
    navChecker:"Differential Dx",navDatabase:"Disease Database",navChat:"Clinical Chat",navDrugs:"Drug Dictionary",navAnesthesia:"Anesthesia",navEmergency:"🚨 Emergency",
    cardEmergency:"🚨 Emergency Protocols / Quick Reference",emergencyImportant:"⚠ Important:",emergencyDisclaimer:"Emergencies require simultaneous parallel actions. These protocols are standard references; actual execution requires experienced clinical judgment. Always verify drug doses and routes before administration.",
    emergencyTriggerSigns:"Recognize",emergencyKeyDrugs:"Key drugs",emergencyMonitoring:"Monitoring",emergencyStepsTitle:"Protocol",emergencyTimeTarget:"Time target",
    landingChatTitle:"Differential Diagnosis from Clinical Signs",
    heroTrustSpecies:"23 species — from dogs & cats to exotics",heroTrustRef:"Based on 190+ academic references",heroTrustTests:"Verified by 3,800+ automated tests",heroTrustOss:"Open-source development",
    landingChatHint:'Enter clinical signs to generate a differential diagnosis list.<br/><span style="font-size:.76rem;color:var(--gray-500)">e.g. "vomiting anorexia weight loss" "polyuria polydipsia lethargy"</span>',
    heroBadge:"Built by a practicing veterinarian — Clinical decision support",
    heroAudience:"A clinical tool for veterinarians and veterinary students",
    heroLead:"Instantly generate differential diagnosis lists from clinical signs.",
    heroCta:"Select a species to begin differential diagnosis",heroCtaDb:"Browse Disease Database",
    statDiseases:"Diseases",statSpecies:"Species",statSymptoms:"Symptoms",statDrugs:"Drugs",statProtocols:"Anesthesia",
    heroStatsAria:"Database statistics",
    heroCredit:'Developed by: <a href="https://www.minamisoma-vet.com/" target="_blank" rel="noopener noreferrer">Minamisoma Animal Clinic</a> — Kentaro Kamide, DVM',
    sponsorDesc:"Formulated by a veterinarian — Made in Japan — Passed racing lab tests",
    sponsorCta:"Details →",
    sponsorAria:"Sponsor: Equine & Canine Vet Nutrition (caninevet.jp) — opens in a new tab",
    selectSpecies:"Select Species",
    cardSymptoms:"&#9745; Select Symptoms",cardResults:"&#128202; Results",
    breedLabel:"Select breed (optional)",breedNone:"No breed selected",
    symptomSearchPh:"Search symptoms... (e.g. cough, vomiting, diarrhea)",
    analyzeBtn:"Search Differential Diagnoses",checkerGuide:'💡 <strong>How to use:</strong> Check symptoms from the list above, then press "Search Differential Diagnoses".<br/>More symptoms = better accuracy (3+ recommended).',
    labSectionTitle:"&#128300; Enter lab values (optional)",
    labCatRenal:"Renal",labCatHepatic:"Hepatic",labCatMetabolic:"Metabolic / Pancreas",labCatElectrolyte:"Electrolytes",labCatCBC:"CBC",labCatEndocrine:"Endocrine / Inflammation / Urine",
    labClear:"Clear lab values",
    labImport:"📷 Import from image/text",
    painScaleTitle:"&#x1F9D1;&#x200D;&#x2695;&#xFE0F; Pain assessment (CSU Pain Scale)",
    painScaleHint:"Select Colorado State University Canine Acute Pain Scale (0–4).",
    painDesc0:"Comfortable, relaxed, wagging tail",
    painDesc1:"Slightly restless, lip-licking",
    painDesc2:"Repositioning, whimpering, reduced appetite",
    painDesc3:"Vocalizing, immobile, aggressive when touched",
    painDesc4:"Lateral recumbency, screaming, rigid, unresponsive",
    resultsEmpty:'Select a species, check symptoms, and<br/>press "Search Differential Diagnoses"',
    resultsSelectSymptom:"Please select symptoms",
    selectSpeciesFirst:"Pick a species first to load its symptom checklist",
    selectSpeciesFirstBtn:"Choose a species",
    cardDiseaseDb:"&#128218; Disease Database",
    diseaseSearchPh:"Search diseases... (e.g. renal, colic, infection)",
    cardChat:"&#128172; Symptom Chat",
    chatWelcome:'Enter clinical signs in Japanese or English.<br/>Examples: "3yo cat vomiting anorexia icterus" "5yo dog PU/PD weight loss"<br/><br/><em style="font-size:.76rem;color:var(--gray-500)">Note: This tool provides clinical decision support. Definitive diagnosis requires integration with clinical findings and diagnostic results.</em>',
    chatInputPh:"Enter clinical signs...",chatSend:"Send",
    chatModeFree:"Free Text",chatModeGuided:"Guided",
    guidedStart:"Start Consultation",guidedNext:"Next",guidedFinish:"See Results",guidedMore:"More Symptoms",guidedRestart:"Start Over",
    guidedSelectCategory:"Select a category",guidedSelectSymptoms:"Select symptoms that apply",
    guidedInterimTitle:"Current Candidates",guidedFinalTitle:"Consultation Results",
    cardDrugs:"&#128138; Drug Dictionary",
    cardAnesthesia:"&#128137; Sedation & Anesthesia Protocols",
    anesthesiaSearchPh:"Search protocols... (e.g. propofol, ketamine, sedation)",
    noAnesthesiaMatch:"No matching protocols",
    anesthesiaOverviewLabel:"Overview",anesthesiaFastingLabel:"Fasting Guidelines",
    anesthesiaRiskLow:"Low Risk",anesthesiaRiskModerate:"Moderate Risk",anesthesiaRiskHigh:"High Risk",
    anesthesiaDose:"Dose",anesthesiaRoute:"Route",anesthesiaOnset:"Onset",anesthesiaDuration:"Duration",
    anesthesiaMonitoring:"Monitoring Parameters",anesthesiaTarget:"Target",
    anesthesiaBreedConsider:"Breed-Specific Considerations",anesthesiaSelectSpecies:"Select a species to view sedation & anesthesia protocols",
    anesthesiaAsaTitle:"ASA Physical Status Classification",anesthesiaAsaGuidance:"Anesthesia Management Guidance",
    anesthesiaWeightLabel:"Weight",anesthesiaEmergency:"Emergency",anesthesiaCalcDose:"Calculated Dose",anesthesiaCalcRange:"range",
    anesthesiaPrint:"Print Checklist",anesthesiaPrintTitle:"Anesthesia Checklist",
    anesthesiaPrintPatient:"Patient Information",anesthesiaPrintSpecies:"Species",anesthesiaPrintWeight:"Weight",anesthesiaPrintDate:"Date",
    anesthesiaPrintPreop:"Preoperative Checklist",anesthesiaPrintIntraop:"Intraoperative Checklist",anesthesiaPrintPostop:"Postoperative Checklist",
    anesthesiaPrintPreopItems:"Fasting confirmed,Body weight recorded,Blood work,Thoracic radiographs,ECG,IV catheter placed,Fluids prepared",
    anesthesiaPrintIntraopItems:"Monitors attached (SpO2/ETCO2/ECG/BP),ETT size confirmed,Emergency drugs ready (atropine/epinephrine),Warming device,Fluid rate set",
    anesthesiaPrintPostopItems:"Extubation timing confirmed,Temperature monitoring,Pain assessment,Recovery status,Water/food resumption timing",
    anesthesiaAsaFilter:"ASA Class",anesthesiaAsaAll:"All ASA",
    anesthesiaSafetyTitle:"Safety Information",
    anesthesiaContraindicated:"Contraindicated",anesthesiaCaution:"Use with Caution",anesthesiaMonitorExtra:"Extra Monitoring",
    drugSearchPh:"Search drugs by generic or brand name... (e.g. Baytril, meloxicam)",
    drugBrandHit:"Brand",
    drugNoMatchHint:"You can search by generic name (enrofloxacin), brand name (Baytril), or Japanese name.",
    drugClearFilters:"Clear filters to show %n% matches",
    allCategories:"All Categories",allSpecies:"All Species",speciesAny:"Species (optional)",
    calcTitle:"🧮 Clinical Calculators (Dose, CRI, Fluids, Calories, Chocolate Tox, Transfusion, BSA)",
    emergencyCalcLink:"🧮 Open clinical calculators (CRI, fluids, chocolate tox, transfusion)",
    interactionCheckerTitle:"⚠️ Drug Interaction Checker",interactionCheckerDesc:"Check interactions when combining multiple drugs. Enter comma-separated drug names (generic, brand, Japanese or English all work), or tap \"Add to interaction checker\" on any drug card.",interactionCheckBtn:"Check",interactionInputPh:"e.g. Baytril, meloxicam",
    drugCompareTitle:"How VetDict compares to other veterinary drug references",
    drugCompareHint:"(click to expand)",
    drugCompareIntro:"A side-by-side look at VetDict, Plumb's Veterinary Drugs, and VIN (Veterinary Information Network) to help you pick the right tool for the job.",
    drugCompareColFeature:"Feature",
    drugCompareRowSource:"Primary sources",
    drugCompareVetdictSource:"Plumb's (9th ed.) / Papich (5th ed.) / BSAVA / Carpenter Formulary, etc.",
    drugCompareCompetitorSource1:"In-house editorial team with current pharmacology data",
    drugCompareCompetitorSource2:"Multiple textbooks + clinical insight from board-certified specialists",
    drugCompareRowFreq:"Update cadence",
    drugCompareVetdictFreq:"Periodic (manual updates by maintainer)",
    drugCompareCompetitorFreq1:"Real-time (new drugs and adverse-event data)",
    drugCompareCompetitorFreq2:"Continuous (forum discussion often leads the update)",
    drugCompareRowSpecies:"Species coverage",
    drugCompareVetdictSpecies:"21 species — strong on fish & exotics",
    drugCompareCompetitorSpecies1:"Major pets, equine, food animals",
    drugCompareCompetitorSpecies2:"Broad coverage across all domains",
    drugCompareRowInteraction:"Interaction checking",
    drugCompareVetdictInteraction:"Based on disease-DB notes and anesthesia contraindication rules",
    drugCompareCompetitorInteraction1:"Dedicated interaction simulator",
    drugCompareCompetitorInteraction2:"Search and forum-based consultation",
    drugCompareRowOwner:"Owner-facing materials",
    drugCompareVetdictOwner:"None (clinician-focused)",
    drugCompareCompetitorOwner1:"Multilingual client handouts included",
    drugCompareCompetitorOwner2:"Owner education site (Veterinary Partner)",
    drugCompareRowLang:"Languages",
    drugCompareVetdictLang:"Japanese & English",
    drugCompareCompetitorLang1:"English",
    drugCompareCompetitorLang2:"English (some machine translation)",
    drugCompareAnalysisTitle:"Honest analysis",
    drugComparePoint1Title:"Search accuracy & source credibility",
    drugComparePoint1Body:"VetDict is curated in Japanese by a practicing veterinarian on top of world-standard sources (Plumb's, BSAVA, etc.). Its strength is searching by the generic and brand names actually available in Japan. For pure academic currency on US-FDA approvals, the publisher-run tools (Plumb's latest edition) remain the gold standard.",
    drugComparePoint2Title:"Usability as a form of accuracy",
    drugComparePoint2Body:"In VetDict you can type a Japanese symptom like 「嘔吐」 and reach the differential and recommended drugs in two clicks. Information-dense tools like VIN can take longer to surface the specific dose you need right now.",
    drugComparePoint3Title:"Exotic & special-species coverage",
    drugComparePoint3Body:"Dosing data for hedgehogs, sugar gliders, fish and similar species is thin in mainstream drug handbooks. VetDict consolidates the essence of references like Carpenter's Formulary into a single Japanese-language interface — a unique advantage.",
    drugCompareConclTitle:"Recommendation: how to use them together",
    drugCompareConclDailyLabel:"Daily practice (VetDict):",
    drugCompareConclDailyBody:"Best for quickly answering 'what's the typical dose for this disease?' or 'what's the dose in this exotic species?' in Japanese.",
    drugCompareConclAdvLabel:"Complex cases / new drugs (Plumb's / VIN):",
    drugCompareConclAdvBody:"For multi-drug interaction concerns or the latest adverse-event evidence in the original language, consult Plumb's (paid) or the VIN specialist network.",
    drugCompareDisclaimer:"Note: Comparison reflects publicly available information on each service as of 2026 and represents general tendencies. Always verify against the primary source and product labeling before clinical decisions.",
    sponsorTagline:"Formulated by a veterinarian — Made in Japan — Passed racing lab tests",
    sponsorSpecies:"Supported species: Horse, Dog, Cat",
    sponsorIntro:"Formulated by a veterinarian, made in Japan — passed testing by the Laboratory of Racing Chemistry",
    sponsorSpecies:"For horses, dogs and cats",
    spCatMetabolic:"Metabolic support",
    spNmnName:"NMN Mitochondria Assist",
    spNmnDesc:"NMN 5000 mg + cysteine 10500 mg + α-lipoic acid. Supports NAD+ production.",
    spCatAmino:"Amino acids",
    spAminoDesc:"BCAAs + all essential amino acids + carnitine + citrulline + glutamine + vitamin C.",
    spCatGut:"Digestive support",
    spCpDesc:"Psyllium + prebiotics + probiotics.",
    spCatJoint:"Joints and mobility",
    spJointDesc:"High-dose MSM. Supports joints, muscles and tendons.",
    spHorseDog:"Horses, dogs",
    sponsorOthers:"Also:",
    labUsgUnit:"specific gravity",
    sponsorEquine:"Equine Supplements",sponsorCanine:"Canine Supplements",
    footerDisclaimer:"Note: This service provides clinical decision support for veterinary professionals. It does not replace definitive diagnosis.",
    footerCredit:'Developed by: <a href="https://www.minamisoma-vet.com/" target="_blank" rel="noopener noreferrer">Minamisoma Animal Clinic</a> — Kentaro Kamide, DVM',
    refTitle1:"References — Disease Database",
    refTitle2:"Breed Disease Risks & Genetic Disorders",
    refTitle3:"Clinical Symptom Weighting & Likelihood Ratios",
    refTitle4:"Exotic Animals, Birds & Reptiles",
    refTitle5:"Equine Disease Database",
    refTitle6:"Related Services & Databases",refTitle7:"Drug Dictionary",refTitle8:"Fish Diseases & Aquatic Medicine",
    analyzing:"Analyzing...",
    noSymptomData:"Failed to load symptom data",
    noMatchingSymptom:"No matching symptoms",
    noSymptomsSelected:"No symptoms selected",
    noDiseasesFound:"No matching diseases found",
    loadFailed:"Failed to load",
    retry:"Retry",
    reload:"Reload",
    networkError:"Failed to connect to server. Please check your network.",
    networkErrorTimeout:"The request timed out.",
    networkErrorOffline:"You appear to be offline. Please check your connection.",
    networkErrorServer:"Server error.",
    networkErrorDetail:"Details: ",
    noDiseaseMatch:"No matching diseases",
    noDrugMatch:"No matching drugs",
    errorPrefix:"Error: ",
    overallAssessment:"Overall: ",
    commError:"A communication error occurred. Please check your network and retry.",
    noResponse:"Could not retrieve response",
    diseaseCount:"%filtered% / %total% shown",
    catLabels:{respiratory:"Respiratory",digestive:"Digestive",neurological:"Neurological",musculoskeletal:"Musculoskeletal",dermatological:"Dermatological",urinary:"Urinary",ophthalmological:"Ophthalmological",cardiovascular:"Cardiovascular",cardiac:"Cardiac",behavioral:"Behavioral",udder:"Udder",general:"General",skin:"Skin & Appearance",fins:"Fins",gills:"Gills",eyes:"Eyes",eye:"Eyes",ocular:"Ocular",ears:"Ears",eyes_ears:"Eyes & Ears",oral:"Oral",internal:"Internal & Systemic",developmental:"Developmental",limb:"Limbs",hoof:"Hoof",dental:"Dental",repository_exam:"Exam Findings",toxic:"Toxic",foal:"Foal",immune:"Immune",endocrine:"Endocrine",misc:"Miscellaneous",body:"Body & Shape",parasites:"Parasites",emergency:"Emergency",reproductive:"Reproductive",behavior:"Behavior",other:"Other"},
    sevLabels:{low:"Mild",moderate:"Moderate",high:"Severe",emergency:"Emergency"},
    dtDescription:"Description",dtPathophysiology:"Pathophysiology",dtCauses:"Causes",dtPrevention:"Prevention",dtTreatment:"Treatment",dtPrognosis:"Prognosis",
    dtClinicalSigns:"Clinical Signs",dtDiagnosis:"Diagnosis",
    dtMatchedSymptoms:"Matched Symptoms",dtRecommendedTests:"Recommended Tests",dtRecTestList:"Recommended Tests:",
    dtSymptoms:"Symptoms",
    dtContraindications:"Contraindications",dtRoutes:"Routes",dtFormulations:"Formulations",dtInteractions:"Drug Interactions",dtSpeciesInfo:"Species Information:",dtMechanism:"Mechanism of Action",dtSideEffects:"Common Side Effects",
    safe:"Safe",contraindicated:"Contraindicated",dosageLabel:"Dosage: ",
    sponsorVetLabel:"Formulated by a veterinarian — Made in Japan — Passed racing lab tests",
    productDetails:"Product details \u2192",
    speciesCardDisease:"diseases",speciesCardDrug:"drugs",
    quickNavDiseaseDb:"Disease Database",quickNavDrugs:"Drug Dictionary",quickNavChat:"Clinical Chat",quickNavAnesthesia:"Anesthesia",quickNavChecker:"Differential Dx",quickNavEmergency:"Emergency",
    quickNavPrompt:"Select a feature",
    quickNavDefault:"Browse databases directly",
    emptyStateSelectSpecies:"Select a species",
    emptyStateDiseaseDb:"Select a species to view its disease database",
    emptyStateDiseaseDbHint:"Or type a disease name in the search box above to search across all 23 species",
    xspeciesSearching:"Searching all species…",
    xspeciesResultsLabel:"Cross-species results (no species selection needed)",
    emptyStateDrugs:"The drug dictionary shows all drugs regardless of species",
    emptyStateAnesthesia:"Select a species to view sedation & anesthesia protocols",
    emptyStateSelectBtn:"Select a species",
    breadcrumbHome:"Home",breadcrumbNoSpecies:"No species selected",
    kbdShortcutsHint:"Keyboard: Ctrl+1-5 to switch tabs",
    globalSearchPh:"Search diseases, drugs, symptoms, emergencies…",
    menuOpen:"Open menu",menuClose:"Close menu",
    removeLabel:"Remove %s%",
    painLabels:["No Pain","Mild","Moderate","Severe","Excruciating"],
    painScoreLabel:"Score",
    showMoreItems:"Show more (%n% remaining)",
    metabSupport:"Metabolic Support",aminoAcid:"Amino Acids",digestSupport:"Digestive Support",jointSupport:"Joint & Mobility",
    mdCombinations:"Possible Disease Combinations",mdAmbiguous:"Ambiguous Symptoms Detected",mdConfidence:"Confidence Analysis",mdClarifying:"Clarifying Questions",mdGuidance:"Diagnostic Guidance",mdRecommendations:"Recommendations",mdActive:"Multi-Disease Mode Active",mdAnalyzing:"Analyzing multi-disease combinations...",
    resultsDisclaimer:"These results are for clinical reference. Final diagnosis and treatment decisions should integrate clinical findings and diagnostic results.",
    feedbackQuestion:"Was this differential diagnosis list clinically useful?",
    feedbackYes:"Helpful",
    feedbackNo:"Could improve",
    feedbackThanks:"Thank you for your feedback.",
    shareResults:"Share results",shareCopy:"Copy",shareCopied:"Copied!",
    husbandryTitle:"Care Environment Guide",husbandryTemp:"Temperature",husbandryHumidity:"Humidity",husbandryHousing:"Housing",husbandryDiet:"Diet",husbandryEnrichment:"Enrichment",husbandrySocial:"Socialization",husbandryNotes:"Additional Notes",husbandryLoading:"Loading care information...",husbandryError:"Failed to load care information",
    offlineBanner:"You are offline — Some features may be limited",
    mobileNavChecker:"Dx",mobileNavDatabase:"Diseases",mobileNavChat:"Chat",mobileNavDrugs:"Drugs",mobileNavAnesthesia:"Anesth.",mobileNavEmergency:"ER",
    sortByConfidence:"By Confidence",sortBySeverity:"By Severity",sortByDefault:"Default",
    speciesFilterPh:"Filter species...",
    stepSpecies:"Species",stepSymptoms:"Symptoms",stepResults:"Results",
    // Header / aria-labels
    ariaHomeLink:"VetDict home",
    ariaSearchInput:"Search diseases & drugs",
    ariaSpeciesFilter:"Filter by species",
    titleSpeciesFilter:"Filter by species",
    ariaCategoryFilter:"Filter by category",
    titleCategoryFilter:"Filter by symptom category",
    ariaCloseFilter:"Close",
    ariaMainNav:"Main navigation",
    ariaLangToggle:"Display language",
    ariaClearSearch:"Clear search",
    ariaSpeciesFilterDialog:"Species filter",
    ariaCategoryFilterDialog:"Symptom category filter",
    speciesFilterTitle:"Filter by species",
    categoryFilterTitle:"Filter by symptom category",
    filterReset:"Reset",
    // Cookie consent
    cookieConsentRegion:"Cookie notice",
    cookieConsentText:"This site uses Google Analytics to improve usability. Your choice is saved in localStorage and can be changed later.",
    cookiePrivacyLink:"Privacy policy",
    cookieAccept:"Accept",
    cookieReject:"Reject",
    cookieDismiss:"Decide later",
    cookieDismissAria:"Close without accepting",
    dashboardOpen:"Statistics Dashboard",
    dashboardOpenAria:"Open statistics dashboard",
    helpButton:"Quick Guide",
    helpGuideAria:"Open quick guide",
    helpTitle:"VetDict — Quick Guide",
    helpClose:"Close",
    // Pricing
    pricingSubtitle:"Open beta — Veterinarians and veterinary students get full access for free",
    pricingBadge:"Open Beta",
    pricingHeader:"All features free",
    pricingPeriodOriginal:"¥980/month",
    pricingFeature1:"Differential diagnosis list (all 23 species)",
    pricingFeature2:`Disease database <strong>${DISEASES_LABEL} diseases</strong>`,
    pricingFeature3:"Drug dictionary <strong>600+ drugs</strong> with species-specific dosing",
    pricingFeature4:"Clinical chat <strong>unlimited</strong>",
    pricingFeature5:"Lab values & pain scale input",
    pricingFeature6:"All 23 species (incl. exotics)",
    pricingCtaText:"All features currently free",
    pricingNote:"After official launch, some features will move to a paid plan (¥980/month)",
    signupHeading:"🔔 Get notified at launch with an <span style=\"color:var(--green)\">early-bird discount</span>",
    signupSubtext:"Exclusive benefits for veterinarians who sign up during beta",
    signupEmailPh:"Email address",
    signupBtn:"Sign up free",
    signupBtnSubmitting:"Signing up...",
    signupBtnDone:"Signed up",
    signupSpamNote:"No spam. Unsubscribe anytime.",
    signupInvalidEmail:"Please enter a valid email address",
    signupSuccess:"Sign-up complete! We'll notify you at launch.",
    signupGenericError:"An error occurred",
    signupNetworkError:"Network error. Please try again later.",
    // Footer / share
    shareSection:"Spread the word",
    shareXLabel:"Share on X (Twitter)",
    shareFbLabel:"Share on Facebook",
    shareLineLabel:"Send via LINE",
    sharePostX:"X (Twitter)",sharePostXSub:"Post",
    sharePostFb:"Facebook",sharePostFbSub:"Share",
    sharePostLine:"LINE",sharePostLineSub:"Send",
    footerRegulatory:"This service is a clinical decision support tool for veterinarians and veterinary students. AI analysis is a reference for differential diagnosis; definitive diagnosis and treatment decisions require integration with clinical findings and diagnostic results. This service is not approved or certified as a medical device or veterinary medical device — not FDA-approved (US) and not certified by Japan's Ministry of Agriculture, Forestry and Fisheries.",
    footerAiDisclosure:"⚠️ AI-Generated Data Disclosure: Portions of treatment protocols, symptoms, and recommended diagnostics in this database are AI-assisted and reviewed by veterinarians. Evidence grades (A/B/C/D) indicate data quality, but always verify doses and drug interactions against authoritative sources (Plumb's, etc.) before prescribing.",
    footerDeveloperHeading:"Developer",
    footerDatabaseHeading:"Database",
    footerDbDiseases:"Disease Database",
    footerDbSymptoms:"Browse by Symptom",
    footerDbDrugs:"Veterinary Drug Dictionary",
    footerDbAnesthesia:"Anesthesia Protocols",
    footerLinksHeading:"Links",
    footerLegalHeading:"Legal",
    footerLegalTerms:"Terms of Use",
    footerLegalPrivacy:"Privacy Policy",
    footerLegalTokushoho:"Specified Commercial Transactions Act Disclosure",footerLegalCookies:"Cookie settings",
    footerCopyright:"© 2026 Equine Vet Synapse. All rights reserved.",
    footerPaypal:"PayPal: equinevet.owners@gmail.com",
    // Analyze button states
    analyzeSearchingDb:"Searching database...",
    diseasesFoundToast:"Found %n% diseases",
    diseasesNoneFoundToast:"No matching diseases found. Try adding more symptoms.",
    // Admin
    adminBadgeTitle:"Admin mode — all features unlocked",
  }
};

function t(key){return (I18N[currentLang]&&I18N[currentLang][key])||key;}

function haptic(ms){try{if(navigator.vibrate)navigator.vibrate(ms||10);}catch(e){}}

function fetchWithTimeout(url,opts={},timeoutMs=10000){
  const ctrl=new AbortController();
  const timer=setTimeout(()=>ctrl.abort(),timeoutMs);
  return fetch(url,{...opts,signal:ctrl.signal}).finally(()=>clearTimeout(timer));
}

/* Classify a fetch failure for user-facing messaging.
   Returns {title, detail} pulled from current i18n. */
function describeFetchError(err){
  const msg=String(err&&err.message?err.message:err||"");
  let title=t("networkError");
  let detail="";
  if(typeof navigator!=="undefined"&&navigator.onLine===false){
    title=t("networkErrorOffline");
  }else if(err&&(err.name==="AbortError"||/aborted|timeout/i.test(msg))){
    title=t("networkErrorTimeout");
  }else if(/^HTTP 5\d{2}/.test(msg)){
    title=t("networkErrorServer");
    detail=msg;
  }else if(/^HTTP 4\d{2}/.test(msg)){
    title=t("networkErrorServer");
    detail=msg;
  }else if(msg){
    detail=msg;
  }
  return {title,detail};
}

function applyLanguage(){
  document.documentElement.lang=currentLang;
  document.title=currentLang==="ja"
    ?"VetDict — 獣医師のための臨床意思決定支援ツール | 鑑別診断・疾患DB・薬品辞書"
    :"VetDict — Clinical Decision Support for Veterinarians | Differential Diagnosis, Disease DB, Drug Dictionary";
  // Update data-i18n (textContent)
  document.querySelectorAll("[data-i18n]").forEach(el=>{
    const key=el.getAttribute("data-i18n");
    const val=t(key);
    if(val&&val!==key)el.textContent=val;
  });
  // Update data-i18n-html (innerHTML — sanitized to allow only safe tags)
  document.querySelectorAll("[data-i18n-html]").forEach(el=>{
    const key=el.getAttribute("data-i18n-html");
    const val=t(key);
    if(val&&val!==key){
      const tmp=document.createElement("div");tmp.innerHTML=val;
      // Allowlist: only keep safe elements and attributes
      const SAFE_TAGS=new Set(["a","br","strong","em","span","b","i","u","small","sub","sup"]);
      const SAFE_ATTRS=new Set(["href","target","rel","style","class"]);
      tmp.querySelectorAll("*").forEach(n=>{
        if(!SAFE_TAGS.has(n.tagName.toLowerCase())){n.remove();return;}
        for(const a of[...n.attributes]){if(!SAFE_ATTRS.has(a.name))n.removeAttribute(a.name);}
        if(n.tagName==="A"){const hr=n.getAttribute("href")||"";if(hr.startsWith("javascript:"))n.removeAttribute("href");}
      });
      el.innerHTML=tmp.innerHTML;
    }
  });
  // Update data-i18n-ph (placeholder)
  document.querySelectorAll("[data-i18n-ph]").forEach(el=>{
    const key=el.getAttribute("data-i18n-ph");
    const val=t(key);
    if(val&&val!==key)el.placeholder=val;
  });
  // Update data-i18n-aria (aria-label)
  document.querySelectorAll("[data-i18n-aria]").forEach(el=>{
    const key=el.getAttribute("data-i18n-aria");
    const val=t(key);
    if(val&&val!==key)el.setAttribute("aria-label",val);
  });
  // Update data-i18n-title (title attribute)
  document.querySelectorAll("[data-i18n-title]").forEach(el=>{
    const key=el.getAttribute("data-i18n-title");
    const val=t(key);
    if(val&&val!==key)el.setAttribute("title",val);
  });
  // Update lang toggle active state
  document.querySelectorAll(".lang-toggle button").forEach(b=>{
    const isActive=b.dataset.lang===currentLang;
    b.classList.toggle("active",isActive);
    b.setAttribute("aria-checked",isActive);
  });
  // Re-render dynamic content
  renderSpeciesGrid();
  if(symptomData.length)renderSymptomList(symptomData);
  renderSelectedSymptoms();
  if(allDiseases.length){diseaseNavMode=currentLang==="ja"?"category":"az";diseaseFilter="";renderAzNav();renderDiseaseDb();}
  if(drugsLoaded)renderDrugList();
  if(anesthesiaLoaded)reloadAnesthesiaForSpecies();
  /* 臨床計算機は描画済みの場合のみ現在言語で再描画（入力値は失われるが
     言語切替は稀な操作で、ラベル・注意書きの整合を優先） */
  (()=>{const cb=document.getElementById("calcBody");if(cb&&cb.dataset.rendered&&cb.dataset.rendered!==currentLang)renderCalculators(true);})();
  updateBreadcrumb();
  const mbn=document.getElementById("mobileBottomNav");
  if(mbn){
    mbn.setAttribute("aria-label",currentLang==="ja"?"メインナビゲーション":"Main navigation");
    const views=["checker","database","chat","drugs","anesthesia","emergency"];
    mbn.querySelectorAll("button[data-view]").forEach((btn,i)=>{const v=views[i];if(!v)return;const sp=btn.querySelector("span");if(sp)sp.textContent=t("mobileNav"+v.charAt(0).toUpperCase()+v.slice(1));});
  }
  const ob=document.getElementById("offlineBanner");
  if(ob)ob.textContent=t("offlineBanner");
  /* Re-attach chat quick suggestion buttons — applyLanguage rewrites #chatWelcome's
     innerHTML via data-i18n-html which wipes the dynamically added suggestion row. */
  if(typeof addChatQuickSuggestions==="function")addChatQuickSuggestions();
  // Refresh pain-scale labels (array-keyed i18n)
  const _painLabels=t("painLabels");
  if(Array.isArray(_painLabels)){
    document.querySelectorAll(".pain-label-text[data-pain-label]").forEach(el=>{
      const i=parseInt(el.getAttribute("data-pain-label"),10);
      if(_painLabels[i])el.textContent=_painLabels[i];
    });
    // Refresh the selected-score badge if visible
    const _badge=document.getElementById("painScaleBadge");
    const _checked=document.querySelector('#painScaleOptions input[name="painScore"]:checked');
    if(_badge&&_checked){
      const _i=parseInt(_checked.value,10);
      const _scoreLabel=t("painScoreLabel")||"Score";
      if(_painLabels[_i])_badge.textContent=`${_scoreLabel} ${_i}: ${_painLabels[_i]}`;
    }
  }
}

function setupLanguageToggle(){
  const toggle=document.querySelector(".lang-toggle");
  if(!toggle){debugWarn(".lang-toggle element not found");return;}
  toggle.addEventListener("click",e=>{
    const btn=e.target.closest("[data-lang]");
    if(!btn||btn.dataset.lang===currentLang)return;
    currentLang=btn.dataset.lang;
    lsSet("vetdict-lang",currentLang);
    /* URL に ?lang= が残っていると再読込で元の言語へ戻るため、選択に合わせる */
    try{
      const u=new URL(location.href);
      if(u.searchParams.has("lang")){u.searchParams.set("lang",currentLang);history.replaceState(history.state,"",u);}
    }catch(e){}
    applyLanguage();
    /* 表示中の鑑別結果も描き直す。再解析すると地域別有病率で順位が変わるため、同じ結果を使う */
    if(_lastAnalysis&&document.querySelector("#resultsArea .results-disclaimer")){
      const y=window.scrollY;
      renderResults(_lastAnalysis);
      window.scrollTo(0,y);
    }
  });
  // ?lang=en / ?lang=ja（hreflang・共有リンク）は保存済みの設定より優先する
  let wanted=null;
  try{wanted=new URLSearchParams(location.search).get("lang");}catch(e){}
  if(wanted!=="ja"&&wanted!=="en")wanted=lsGet("vetdict-lang");
  if(wanted==="ja"||wanted==="en"){currentLang=wanted;applyLanguage();}
}
/* ===== End i18n system ===== */

let SPECIES=[];

/* ===== GA4 Analytics Helper ===== */
function trackEvent(name,params){
  if(typeof gtag==="function") gtag("event",name,params||{});
}

let currentSpecies=null,currentView="checker",selectedSymptoms=new Set(),symptomData=[],allDiseases=[],diseaseFilter="",currentBreed="";
// Species used for the free-text chat. Seeded by an explicit species selection
// and updated from each response's detected species so multi-turn follow-ups
// (which may omit the species word) stay on the same animal.
let chatSpecies="";
let symptomRequestId=0,diseaseRequestId=0,breedRequestId=0;
let symptomSortMode="category";

/* ---- Sticky-chrome scroll offset -----------------------------------------
   Every in-page navigation (tabs, hamburger, mobile bottom nav, breadcrumbs,
   deep links, keyboard shortcuts, skip-link, hash routing) ultimately scrolls a
   target to the top of the scrollport. The sticky .header + .breadcrumb-bar
   overlay that top edge, so without an offset the target's own heading and
   search box land *underneath* the header and the view looks like it jumped to
   the wrong place. CSS handles the offset via --sticky-offset (scroll-margin-top
   on targets + scroll-padding-top for native anchors); the real height differs
   per breakpoint (header 52/46px, breadcrumb 30/28px, breadcrumb sometimes
   hidden), so measure it live instead of hardcoding. */
function _syncStickyOffset(){
  try{
    let off=0;
    /* ヘッダーの実高さ（モバイルは検索行込みで約82px）を --header-h に公開し、
       パンくずをその直下に貼り付ける。固定値 top:46px だとパンくずがヘッダーの
       裏に潜り、和で計算した offset が実際の表示より約40px大きくなって
       着地位置がずれていた。 */
    const hdr=document.querySelector(".header");
    if(hdr){
      const h=Math.round(hdr.getBoundingClientRect().height);
      if(h>0)document.documentElement.style.setProperty("--header-h",h+"px");
    }
    for(const sel of [".header",".breadcrumb-bar"]){
      const el=document.querySelector(sel);
      if(!el)continue;
      const cs=getComputedStyle(el);
      /* Only chrome that actually overlays the scrollport counts. */
      if(cs.display==="none"||cs.visibility==="hidden")continue;
      if(cs.position!=="sticky"&&cs.position!=="fixed")continue;
      off+=el.getBoundingClientRect().height;
    }
    /* +10px so the target does not sit flush against the header. */
    const px=off>0?Math.round(off)+10:112;
    document.documentElement.style.setProperty("--sticky-offset",px+"px");
  }catch(_){/* keep the CSS fallback */}
}
window.addEventListener("resize",_syncStickyOffset,{passive:true});
window.addEventListener("orientationchange",_syncStickyOffset,{passive:true});
/* Measured again on first paint AND before each navigation scroll (see
   switchView): the breadcrumb bar is display:none until a view becomes active,
   so a DOMContentLoaded-only measurement misses its height permanently. */
document.addEventListener("DOMContentLoaded",_syncStickyOffset);

/* Scroll a navigation target to just below the sticky chrome.
   Replaces bare el.scrollIntoView({block:"start"}) at every in-page navigation
   site. Two failures made the old calls land in the wrong place:
     1. No sticky-chrome offset — the target's heading/search box ended up behind
        the header (measured 47-50px buried on both mobile and desktop).
     2. Async clamping — panels fill in after the click (drug dictionary grows the
        document to ~50,000px, anaesthesia ~20,000px). While the panel is still
        empty the document is short, so the browser clamps the scroll to the old
        scrollHeight; when the content arrives the target is far off-screen
        (measured: drug panel 3,250px below the viewport on first open). So
        re-assert the position while the document is still growing.
   Uses window.scrollTo with an explicitly computed y (programmatic scrollTo is
   not affected by scroll-padding-top, so the offset is applied once, not twice). */
let _anchorWatchRelease=null;
function scrollToAnchor(el,opts){
  if(!el)return;
  opts=opts||{};
  /* 直前の settle ウォッチャーを必ず解放する。ウォッチャーは最長12秒生きて
     ターゲットの文書内位置を監視し続けるが、ユーザー操作(wheel/touch/key)で
     しか解放されなかったため、タブ切替（プログラムスクロール）では前タブの
     ウォッチャーが生存したまま非表示になったターゲット（rect=0）へ向けて
     再アンカーし、新しいスクロールを先頭付近へ引き戻していた
     （「疾患DBを押しても直ぐにそこへ飛ばない」の実測原因）。 */
  if(_anchorWatchRelease)_anchorWatchRelease();
  _syncStickyOffset();
  const reduced=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  /* opts.extraOffset: 追加で画面上部を覆う要素（スマホで詳細パネル内に貼り付く
     セクション・ジャンプバー等）の高さ — その下に着地させる（2026-10 第80弾） */
  const offset=()=>(parseInt(getComputedStyle(document.documentElement).getPropertyValue("--sticky-offset"),10)||112)+(opts.extraOffset||0);
  const wantY=()=>Math.max(0,Math.round(el.getBoundingClientRect().top+window.scrollY-offset()));
  const first=wantY();
  /* Distance-aware motion. The content panels sit ~3,400px below the landing
     sections, so animating a tab switch smoothly meant a ~1.5s flight past the
     hero, species grid and every other section — read as "it scrolled to a
     random place / to the bottom". Worse, a long animation can be starved by the
     panel's own render (the drug dictionary lays out ~600 rows) and stall
     part-way. Jumps beyond ~1.2 viewports are therefore instant: predictable and
     interruption-proof. Short, local moves keep smooth motion, which genuinely
     helps orientation. */
  const far=Math.abs(first-window.scrollY)>window.innerHeight*1.2;
  const behavior=(reduced||opts.instant||far)?"auto":"smooth";
  window.scrollTo({top:first,behavior:behavior});
  if(opts.settle===false)return;
  /* Re-anchor while the layout is still settling.
     Two independent shifts move the target after the click, and both were
     measured on the live page:
       - content arriving INSIDE the panel (drug dictionary grows the document
         from 7k to 50k px, and takes >1.5s to lay out ~600 rows), and
       - the layout ABOVE the panel changing height (~28px), which silently
         re-anchored every view about 18px behind the sticky header.
     Watching the target's own document offset catches both causes without
     having to know which element moved. Runs on rAF (cheap: one rect read per
     frame), bounded, and yields immediately to the user's own scrolling. */
  let cancelled=false,raf=0;
  const evs=["wheel","touchstart","keydown"];
  function release(){
    if(cancelled)return;
    cancelled=true;
    if(raf)cancelAnimationFrame(raf);
    evs.forEach(ev=>window.removeEventListener(ev,release));
    if(_anchorWatchRelease===release)_anchorWatchRelease=null;
  }
  evs.forEach(ev=>window.addEventListener(ev,release,{passive:true}));
  _anchorWatchRelease=release;
  const docTopOf=()=>el.getBoundingClientRect().top+window.scrollY;
  const now=()=>(window.performance&&performance.now?performance.now():Date.now());
  const doc=document.documentElement;
  let lastDocTop=docTopOf(),lastY=null,lastH=doc.scrollHeight,stillFrames=0;
  /* Generous window: a slow panel render (drug dictionary on a phone-class
     device) can take several seconds to finish laying out, and the correction is
     worthless if it expires first. The early-exit below keeps the common case to
     a couple of frames. */
  const started=now();
  const deadline=started+12000;
  /* An empty panel is trivially "settled" the frame after the scroll, so exiting
     on convergence alone released the watcher before the panel's content had
     even been fetched — the very shift it exists to absorb. Keep watching for at
     least this long so an async render is always covered. */
  const minWatchMs=2000;
  const settle=()=>{
    if(cancelled)return;
    /* ターゲットが非表示になったら（タブ切替でパネルごと隠れた等）即終了 —
       rect=0 の要素へ再アンカーすると先頭へ吹き飛ぶ */
    if(!el.isConnected||el.offsetParent===null)return release();
    const y=Math.round(window.scrollY);
    const docTop=docTopOf();
    const want=Math.max(0,Math.round(docTop-offset()));
    const moved=Math.abs(docTop-lastDocTop)>1;
    const grew=doc.scrollHeight!==lastH;
    /* "Still" = neither the scroll position nor the layout changed since the
       last frame, i.e. any smooth animation has finished. Only then is an
       off-target position a real error rather than an animation in progress —
       correcting mid-animation would cancel the user's smooth scroll. */
    const still=(lastY!==null&&y===lastY&&!moved&&!grew);
    stillFrames=still?stillFrames+1:0;
    if(Math.abs(want-y)>4&&(moved||stillFrames>=2)){
      window.scrollTo({top:want,behavior:"auto"});
      lastY=null;stillFrames=0;
    }else{
      lastY=y;
    }
    lastDocTop=docTop;lastH=doc.scrollHeight;
    /* Done once we are on target, nothing has moved for a few frames, and the
       minimum watch window has elapsed (so a late render cannot slip through). */
    const elapsed=now()-started;
    if(elapsed>=minWatchMs&&stillFrames>=6&&Math.abs(want-Math.round(window.scrollY))<=4)return release();
    if(now()<deadline)raf=requestAnimationFrame(settle);
    else release();
  };
  raf=requestAnimationFrame(settle);
}

/* Keep a reference element pinned to its on-screen position across a DOM update
   that changes document height.

   The disease list re-renders on every debounced keystroke. On mobile the list is
   in normal document flow (.disease-db-list is max-height:none / overflow:visible
   below the tablet breakpoint), so the *page* scrolls, not the list. Filtering
   from ~100 rows down to a handful therefore collapses the document by thousands
   of pixels; the browser clamps scrollY, and the open soft keyboard re-scrolls to
   the caret — so the page lurched up and down while typing ("いきなり上下"). On
   desktop the list is its own scroll container (fixed max-height), so the height
   never changes and delta is ~0 — this is a harmless no-op there.

   Reading the rect after the synchronous render forces a layout, so the
   correction lands in the same frame with no visible flash, and because it is a
   single synchronous adjustment per render it cannot oscillate. */
function _renderPinningAnchor(anchorEl, render) {
  if (!anchorEl || !anchorEl.isConnected) {
    render();
    return;
  }
  const before = anchorEl.getBoundingClientRect().top;
  render();
  const after = anchorEl.getBoundingClientRect().top;
  const delta = after - before;
  if (Math.abs(delta) > 1) window.scrollBy(0, delta);
}

/* In-page anchor links (skip-link, "#speciesSection", reference jumps).
   The browser's native jump uses html{scroll-padding-top}, which is only as
   fresh as the last measurement — on a first click the breadcrumb bar has not
   been shown yet, so the skip-link landed 38px under the header. Routing these
   clicks through scrollToAnchor() re-measures at click time and re-anchors after
   the layout settles, so anchor links land in the same correct place as tab
   navigation. View hashes (#database, #chat, …) are deliberately left alone:
   those are routed to switchView() by the hash router. */
document.addEventListener("click",function(e){
  const a=e.target.closest?e.target.closest('a[href^="#"]'):null;
  if(!a)return;
  const href=a.getAttribute("href")||"";
  if(href==="#"||href.length<2)return;
  const id=decodeURIComponent(href.slice(1));
  if(["checker","database","chat","drugs","anesthesia","emergency"].includes(id))return;
  const target=document.getElementById(id);
  if(!target)return;
  e.preventDefault();
  /* Keep the URL bookmarkable, and move focus so the jump is announced to
     screen readers rather than being a silent visual-only scroll. */
  try{history.pushState(null,null,href);}catch(_){/* ignore */}
  if(!target.hasAttribute("tabindex"))target.setAttribute("tabindex","-1");
  try{target.focus({preventScroll:true});}catch(_){target.focus();}
  scrollToAnchor(target);
});

/* Session engagement tracking */
const _sessionStart=Date.now();
let _maxScrollPct=0;
window.addEventListener("scroll",function(){const h=document.documentElement;const pct=Math.round((h.scrollTop/(h.scrollHeight-h.clientHeight||1))*100);if(pct>_maxScrollPct)_maxScrollPct=pct;},{passive:true});
document.addEventListener("visibilitychange",function(){if(document.visibilityState==="hidden"){const dur=Math.round((Date.now()-_sessionStart)/1000);trackEvent("session_engagement",{duration_sec:dur,max_scroll_pct:_maxScrollPct,species_used:currentSpecies||"none",analyses_done:loadDiagnosisHistory().length});}});

/* Boot-step isolation: one failed setup step must never kill the rest of the
   boot. Before this wrapper existed the whole init ran inside a single
   try/catch, so a throw in ANY early step (e.g. blocked localStorage, a missing
   element on a stale service-worker-cached HTML shell) silently skipped
   everything after it — including setupNavigation/setupMobileBottomNav, leaving
   every tab and species tap dead on mobile. */
function _boot(name,fn){
  try{
    const r=fn();
    if(r&&typeof r.catch==="function")r.catch(e=>debugError("boot:"+name,e));
    return r;
  }catch(e){debugError("boot:"+name,e);}
}

document.addEventListener("DOMContentLoaded",async()=>{
  /* Funnel step 0: page load */
  _boot("trackPageLoad",()=>trackEvent("funnel_page_load",{referrer:document.referrer.substring(0,100),lang:currentLang}));
  try{
    try{await checkAccess();}catch(e){debugError("boot:checkAccess",e);}
    _boot("loadSpeciesStats",loadSpeciesStats);
    _boot("setupNavigation",setupNavigation);
    _boot("setupChat",setupChat);
    _boot("setupGuidedConsultation",setupGuidedConsultation);
    _boot("setupHamburger",setupHamburger);
    _boot("setupLanguageToggle",setupLanguageToggle);
    const symptomSearch=document.getElementById("symptomSearch");
    _boot("checkerSearchWiring",()=>{
    const analyzeBtn=document.getElementById("analyzeBtn");
    const diseaseSearch=document.getElementById("diseaseSearch");
    if(symptomSearch)symptomSearch.addEventListener("input",debounce(()=>{renderSymptomList(symptomData);if(symptomSearch.value.length>=2)trackEvent("symptom_search",{species:currentSpecies,query:symptomSearch.value.substring(0,50)});},300));
    if(analyzeBtn)analyzeBtn.addEventListener("click",doAnalyze);
    if(diseaseSearch)diseaseSearch.addEventListener("input",debounce(()=>{diseaseDisplayLimit=100;_renderPinningAnchor(diseaseSearch,renderDiseaseDb);},200));
    });
    _boot("setupGlobalSearch",setupGlobalSearch);
    _boot("listSearchEnter",setupListSearchEnter);
    // Restore view from URL hash (silent: don't auto-focus inputs on initial load —
    // would pop the mobile keyboard for users landing on /#chat etc.)
    _boot("hashRouting",()=>{
    const hash=location.hash.replace("#","");
    if(hash&&["checker","database","chat","drugs","anesthesia","emergency"].includes(hash))switchView(hash,{silent:true});
    else if(hash)_handleDeepLinkHash(hash);
    });
    // Handle ?species= query param (from sitemap/SEO links)
    _boot("speciesParam",()=>{
    const spParam=new URLSearchParams(location.search).get("species");
    if(spParam&&SPECIES_ICONS[spParam])selectSpecies(spParam);
    else renderSymptomEmptyState();
    });
    // Search clear buttons (replaces inline onclick)
    _boot("searchMiscWiring",()=>{
    document.querySelectorAll('[data-action="clear-search"]').forEach(btn=>{
      btn.addEventListener("click",()=>{const inp=btn.previousElementSibling;inp.value='';inp.dispatchEvent(new Event('input'));inp.focus();});
    });
    // Escape clears any focused search input (a11y / keyboard convenience)
    document.querySelectorAll('.symptom-search input[type="search"]').forEach(inp=>{
      inp.addEventListener("keydown",e=>{
        if(e.key==="Escape"&&inp.value){e.preventDefault();inp.value="";inp.dispatchEvent(new Event("input"));}
      });
    });
    // Symptom search Enter: add first visible match (productivity shortcut for clinicians)
    if(symptomSearch){
      symptomSearch.addEventListener("keydown",e=>{
        if(e.key!=="Enter"||e.isComposing)return;
        e.preventDefault();
        const list=document.getElementById("symptomList");
        const first=list&&list.querySelector('.symptom-item[aria-checked="false"]');
        if(first){
          toggleSymptom(first.dataset.id);
          symptomSearch.value="";
          symptomSearch.dispatchEvent(new Event("input"));
          symptomSearch.focus();
        }
      });
    }
    // Clear lab values button
    const clearLabBtn=document.getElementById("clearLabBtn");
    if(clearLabBtn)clearLabBtn.addEventListener("click",clearLabValues);
    // Lab import (OCR / text paste) button
    const labImportBtn=document.getElementById("labImportBtn");
    if(labImportBtn)labImportBtn.addEventListener("click",openLabImportModal);
    // References toggle (replaces inline onclick)
    const refHeader=document.querySelector(".ref-header");
    if(refHeader){
      refHeader.addEventListener("click",()=>{
        const expanded=refHeader.getAttribute("aria-expanded")==="false";
        refHeader.setAttribute("aria-expanded",expanded);
        document.getElementById("refContent").classList.toggle("ref-open");
      });
      refHeader.addEventListener("keydown",(e)=>{
        if(e.key==="Enter"||e.key===" "){e.preventDefault();refHeader.click();}
      });
    }
    });
    /* Attach click/keyboard handlers to all DB list containers at init (event delegation).
       These containers exist in static HTML and never get replaced — only their innerHTML changes.
       Attaching once at init avoids timing issues with async data loading. */
    _boot("dbListDelegation",()=>{
    ["diseaseDbList","drugList","anesthesiaList","emergencyList"].forEach(id=>{
      const el=document.getElementById(id);
      if(el&&!el.dataset.handlersAttached){el.dataset.handlersAttached="1";_attachDbItemHandlers(el);}
    });
    });
    /* Chat containers: candidate cards embed drug links (renderMentionedDrugs) and
       "open in disease DB" buttons, but these containers never had a delegated
       handler — the dotted-underline drug links fell through to a bare #drugs hash
       jump that landed at the top of the drugs tab instead of on the drug itself.
       Delegation attaches once per container (innerHTML resets don't detach it). */
    _boot("chatDelegation",()=>{
    ["chatMessages","landingChatMessages","guidedMessages"].forEach(id=>{
      const el=document.getElementById(id);
      if(el&&!el.dataset.chatNavAttached){el.dataset.chatNavAttached="1";_attachChatNavHandlers(el);}
    });
    });
    /* Hero CTA: in-app database tab navigation */
    _boot("heroWiring",()=>{
    const heroDbBtn=document.querySelector(".hero-btn.secondary");
    if(heroDbBtn){
      heroDbBtn.addEventListener("click",e=>{
        e.preventDefault();
        switchView("database");
        const target=_navLandingTarget("database");
        if(target)scrollToAnchor(target);
      });
    }
    /* Hero stats: clickable navigation */
    setupHeroStats();
    /* Dashboard modal trigger */
    const dashBtn=document.getElementById("dashboardBtn");
    if(dashBtn)dashBtn.addEventListener("click",openDashboard);
    /* Help/Tour modal trigger */
    const helpBtn=document.getElementById("helpGuideBtn");
    if(helpBtn)helpBtn.addEventListener("click",openHelpGuide);
    });
    /* Breadcrumb bar below header */
    _boot("updateBreadcrumb",updateBreadcrumb);
    /* Keyboard shortcuts for tab switching */
    _boot("setupKeyboardShortcuts",setupKeyboardShortcuts);
    /* Mobile bottom tab bar */
    _boot("setupMobileBottomNav",setupMobileBottomNav);
    /* First-visit nudge to select a species */
    _boot("setupFirstVisitCoach",setupFirstVisitCoach);
    /* Swipe gesture for tab switching */
    _boot("setupSwipeGesture",setupSwipeGesture);
    /* Offline indicator */
    _boot("setupOfflineIndicator",setupOfflineIndicator);
    /* Returning user welcome */
    _boot("showReturningUserBanner",showReturningUserBanner);
    /* Global keyboard shortcuts */
    _boot("globalKeydown",()=>{
    document.addEventListener("keydown",e=>{
      if(e.target.matches("input,textarea,select,[contenteditable]"))return;
      if(e.key==="Escape"){
        const kb=document.getElementById("kbShortcutsPanel");
        if(kb&&kb.classList.contains("visible")){_kbPanelClose();return;}
        const spPanel=document.getElementById("speciesFilterPanel");
        if(spPanel&&spPanel.style.display!=="none"){
          spPanel.style.display="none";
          const trig=document.getElementById("searchFilterBtn");
          if(trig){trig.setAttribute("aria-expanded","false");trig.focus();}
          return;
        }
        const catPanel=document.getElementById("categoryFilterPanel");
        if(catPanel&&catPanel.style.display!=="none"){
          catPanel.style.display="none";
          const trig=document.getElementById("categoryFilterBtn");
          if(trig){trig.setAttribute("aria-expanded","false");trig.focus();}
          return;
        }
        const open=document.querySelector(".disease-detail.open");
        if(open){const item=open.closest(".disease-db-item");if(item)toggleDbItem(item);}
        return;
      }
      if(e.key==="?"){toggleKbShortcuts();return;}
      if(e.key==="/"&&!e.ctrlKey&&!e.metaKey){e.preventDefault();const gs=document.getElementById("globalSearch");if(gs){gs.focus();gs.select();}return;}
      if(e.key>="1"&&e.key<="6"&&!e.ctrlKey&&!e.metaKey&&!e.altKey){
        const views=["checker","database","chat","drugs","anesthesia","emergency"];
        switchView(views[parseInt(e.key,10)-1]);return;
      }
    });
    const kbBtn=document.getElementById("kbHintBtn");
    if(kbBtn)kbBtn.addEventListener("click",toggleKbShortcuts);
    });
  }catch(e){
    debugError("Error in DOMContentLoaded:",e);
  }
});

function setupHeroStats(){
  const mapping={statDiseases:"database",statDrugs:"drugs",statProtocols:"anesthesia"};
  Object.entries(mapping).forEach(([id,view])=>{
    const stat=document.getElementById(id);
    if(!stat)return;
    const wrapper=stat.closest(".hero-stat");
    if(!wrapper)return;
    wrapper.classList.add("hero-stat-clickable");
    wrapper.setAttribute("role","button");
    wrapper.setAttribute("tabindex","0");
    wrapper.addEventListener("click",()=>{
      switchView(view);
      const target=_navLandingTarget(view);
      if(target)scrollToAnchor(target);
    });
    wrapper.addEventListener("keydown",e=>{
      if(e.key==="Enter"||e.key===" "){e.preventDefault();wrapper.click();}
    });
  });
}

let globalSearchSpeciesFilter=null;
let globalSearchTypeFilter=null;
let globalSearchReqId=0;

function saveRecentSearch(type,name,nameJa,extra){
  try{
    let recent=JSON.parse(lsGet("vetdict-recent-searches")||"[]");
    recent=recent.filter(r=>r.name!==name);
    recent.unshift(Object.assign({type,name,name_ja:nameJa,ts:Date.now()},extra||{}));
    if(recent.length>8)recent.length=8;
    lsSet("vetdict-recent-searches",JSON.stringify(recent));
  }catch(e){}
}
function getRecentSearches(){
  try{return JSON.parse(lsGet("vetdict-recent-searches")||"[]");}catch(e){return[];}
}
function showRecentSearches(results){
  const recent=getRecentSearches();
  if(!recent.length){results.style.display="none";return;}
  const title=currentLang==="ja"?"最近の検索":"Recent searches";
  results.innerHTML=`<div class="search-recent-title" style="padding:8px 14px;font-size:.72rem;color:var(--gray-400);font-weight:600;border-bottom:1px solid var(--gray-100)">${title}</div>`+
    recent.map(m=>{
      const icon=m.type==="disease"?"\u{1F4D6}":m.type==="emergency"?"\u{1F6A8}":"\u{1F48A}";
      const label=currentLang==="ja"?(m.name_ja||m.name):(m.name||m.name_ja);
      return`<div class="search-result-item" role="option" data-type="${m.type}" data-name="${escapeHtml(m.name||"")}" data-name-ja="${escapeHtml(m.name_ja||"")}" data-species="${escapeHtml(m.species||"")}" data-proto="${escapeHtml(m.proto||"")}">${icon} ${escapeHtml(label)}</div>`;
    }).join("");
  results.style.display="block";
}

/* Omnibox-only cache of emergency protocols (data, no UI). Deliberately
   separate from emergencyData so the emergency tab's own loader/renderer and
   navigateToEmergencyProtocol's readiness poll keep their exact semantics. */
let _omniEmergencyPromise=null,_omniEmergency=null;
function ensureEmergencySearchData(){
  if(_omniEmergency)return Promise.resolve(_omniEmergency);
  if(emergencyData&&emergencyData.length){_omniEmergency=emergencyData;return Promise.resolve(_omniEmergency);}
  if(_omniEmergencyPromise)return _omniEmergencyPromise;
  _omniEmergencyPromise=fetchWithTimeout("/api/emergency/protocols",{},30000).then(r=>r.json()).then(d=>{_omniEmergency=(d&&d.protocols)||[];return _omniEmergency;}).catch(err=>{_omniEmergencyPromise=null;debugWarn("omnibox emergency fetch failed:",err);return[];});
  return _omniEmergencyPromise;
}

/* Omnibox → clinical-calculator routing: keyword regex (tested against the
   NFKC-lowered, kana-folded query) → calculator tab id. First match wins. */
const _CALC_SEARCH_TABS=[
  [/チョコ|テオブロミン|chocolate|theobromine/,"choco"],
  [/輸液|点滴|fluid/,"fluid"],
  [/(^|[^a-z])cri([^a-z]|$)|シリンジポンプ|持続投与/,"cri"],
  [/カロリー|給餌量|(^|[^a-z])(rer|mer)([^a-z]|$)/,"energy"],
  [/輸血|transfusion/,"transfusion"],
  [/体表面積|(^|[^a-z])bsa([^a-z]|$)/,"bsa"],
  [/(^|[^a-z])iris([^a-z]|$)|腎ステージ|ckdステージ|(^|[^a-z])sdma([^a-z]|$)/,"iris"],
  [/(^|[^a-z])mgcs([^a-z]|$)|昏睡スケール|グラスゴー|glasgow/,"mgcs"],
  // 年齢換算は「換算」(→conv) より先に照合する
  [/年齢換算|犬年齢|犬の年齢|ヒト年齢|人間の年齢|人間でいう|dog ?age|human ?age/,"dogage"],
  [/換算|(^|[^a-z])mmol|conversion/,"conv"],
  [/計算|用量|投与量|calculator/,"dose"],
];
function _calcTabLabel(tabId){
  const ja=currentLang==="ja";
  return({dose:ja?"用量":"Dose",cri:"CRI",fluid:ja?"輸液":"Fluids",energy:ja?"カロリー":"Calories",choco:ja?"チョコ中毒":"Chocolate",transfusion:ja?"輸血":"Transfusion",bsa:"BSA",iris:"IRIS",mgcs:"MGCS",conv:ja?"単位換算":"Convert",dogage:ja?"犬年齢換算":"Dog age"})[tabId]||tabId;
}
function setupGlobalSearch(){
  const input=document.getElementById("globalSearch");
  const results=document.getElementById("globalSearchResults");
  if(!input||!results)return;
  /* Keep aria-expanded in sync with dropdown visibility (WAI-ARIA combobox pattern). */
  new MutationObserver(()=>{
    const open=results.style.display!=="none"&&!!results.innerHTML.trim();
    input.setAttribute("aria-expanded",open?"true":"false");
  }).observe(results,{attributes:true,attributeFilter:["style"],childList:true,subtree:false});
  let debounceTimer=null;
  /* Omnibox 2.0 (2026-09): one box reaches everything. Drugs match by the same
     kana/width-normalised name+brand-alias rule as the drug tab (バイトリル
     used to be 0 hits here), the dictionary is loaded on first use instead of
     waiting for a species tap, emergency protocols join the results, and a
     fixed action block (symptom → checker, anesthesia search, clinical chat
     with the query pre-filled) guarantees no query dead-ends. */
  let _drugLoadKicked=false;
  function _rerunWhenDrugsLoaded(reqId,tries){
    if(reqId!==globalSearchReqId)return;
    if(drugsLoaded){runSearch();return;}
    /* 第74弾: Render無料プランのコールドスタートは10〜45秒かかる（だからこそ
       /api/drugs の fetchタイムアウトは45秒）。旧実装はここを6秒（30×200ms）で
       打ち切っていたため、コールドスタート中に検索した利用者には辞書到着後も
       「該当する疾患・薬品が見つかりません」のまま永久に更新されなかった
       （デポメドロール→ガバペンチンの実機報告の経路）。ロードが in-flight の間は
       ポーリングを続け（上限60秒 > 45秒タイムアウト）、完了した時点で必ず再検索する。
       in-flight でないのに未ロード＝ロード失敗: 再キックせず（ダウン中のサーバーへの
       無限リトライを避ける — 次のキー入力が既存設計どおり再キックする）、
       「読み込み中…」行だけを失敗の案内にその場で差し替える。 */
    const n=(tries||0)+1;
    if(_drugLoadInFlight||n<=5){
      if(n<=300)setTimeout(()=>_rerunWhenDrugsLoaded(reqId,n),200);
      return;
    }
    const pendEl=results.querySelector(".omni-drug-pending");
    if(pendEl)pendEl.textContent=currentLang==="ja"?"薬品辞書の読み込みに失敗しました — もう一度入力すると再試行します":"Failed to load the drug formulary — type again to retry";
  }
  function _speciesTag(spId){
    const sp=spId?SPECIES.find(s=>s.id===spId):null;
    return sp?`<span class="search-result-species">${SPECIES_ICONS[spId]||""} ${escapeHtml(currentLang==="ja"?sp.name:sp.nameEn)}</span>`:"";
  }
  function _entityRow(m){
    const icon=m.type==="disease"?"\u{1F4D6}":m.type==="emergency"?"\u{1F6A8}":"\u{1F48A}";
    const label=currentLang==="ja"?(m.name_ja||m.name):(m.name||m.name_ja);
    const sub=currentLang==="ja"?(m.name||""):(m.name_ja||"");
    const typeLabel=m.type==="disease"?(currentLang==="ja"?"疾患":"Disease"):m.type==="emergency"?(currentLang==="ja"?"救急":"Emergency"):(currentLang==="ja"?"薬品":"Drug");
    const brand=m.brand?` <span class="drug-brand-hit">${currentLang==="ja"?"商品名":"Brand"}: ${escapeHtml(m.brand)}</span>`:"";
    /* 名前ではなく治療文などの本文で一致した疾患行には理由タグを付ける
       （薬品名クエリで「腕神経叢損傷」等が並ぶのは治療にその薬を使うため —
       無言で並べると無関係なノイズに見える） */
    const bodyHit=m.type==="disease"&&m.nameHit===false?` <span class="drug-brand-hit">${currentLang==="ja"?"治療文に一致":"Matches treatment text"}</span>`:"";
    return`<div class="search-result-item" role="option" data-type="${m.type}" data-name="${escapeHtml(m.name||m.name_ja||"")}" data-name-ja="${escapeHtml(m.name_ja||"")}" data-species="${escapeHtml(m.species||"")}" data-proto="${escapeHtml(m.proto||"")}">${icon} <strong>${escapeHtml(label)}</strong>${sub?` <span style="color:var(--gray-400);font-size:.78rem">${escapeHtml(sub)}</span>`:""}${brand}${bodyHit}${_speciesTag(m.species)} <span class="search-result-type">${typeLabel}</span></div>`;
  }
  function _actionRows(rawQ,nq){
    const rows=[];
    /* Symptom → checker: the vet thinks symptom-first; match the loaded
       checker vocabulary of the current species (never guesses a species). */
    if(currentSpecies&&Array.isArray(symptomData)&&symptomData.length){
      const hits=symptomData.filter(s=>normalizeDrugSearchText(s.name_ja||"").includes(nq)||normalizeDrugSearchText(s.name_en||"").includes(nq)).slice(0,2);
      hits.forEach(s=>{
        const nm=currentLang==="ja"?(s.name_ja||s.name_en||""):(s.name_en||s.name_ja||"");
        const lbl=currentLang==="ja"?`症状「${nm}」で鑑別チェック`:`Differential check for symptom “${nm}”`;
        rows.push(`<div class="search-result-item search-action-item" role="option" data-action="checker" data-symptom="${escapeHtml(s.id)}" data-q="${escapeHtml(rawQ)}">\u{1FA7A} <strong>${escapeHtml(lbl)}</strong>${_speciesTag(currentSpecies)}</div>`);
      });
    }
    /* Calculator intent → the clinical calculator suite was unreachable from
       the omnibox (typing 輸液 / CRI / チョコ中毒 dead-ended). One row, first
       matching tab; nq is NFKC-lower + kana-folded so hiragana works too. */
    const calcHit=_CALC_SEARCH_TABS.find(([re])=>re.test(nq));
    if(calcHit){
      const tabLbl=(_calcTabLabel(calcHit[1])||"").trim();
      const calcLbl=currentLang==="ja"?`臨床計算機（${tabLbl}）を開く`:`Open clinical calculator (${tabLbl})`;
      rows.push(`<div class="search-result-item search-action-item" role="option" data-action="calculator" data-calctab="${escapeHtml(calcHit[1])}" data-q="${escapeHtml(rawQ)}">\u{1F9EE} <strong>${escapeHtml(calcLbl)}</strong></div>`);
    }
    const anesLbl=currentLang==="ja"?`麻酔プロトコルを「${rawQ}」で検索`:`Search anesthesia protocols for “${rawQ}”`;
    rows.push(`<div class="search-result-item search-action-item" role="option" data-action="anesthesia" data-q="${escapeHtml(rawQ)}">\u{1F489} <strong>${escapeHtml(anesLbl)}</strong></div>`);
    const chatLbl=currentLang==="ja"?`「${rawQ}」を相談チャットで相談する`:`Ask the clinical chat about “${rawQ}”`;
    rows.push(`<div class="search-result-item search-action-item" role="option" data-action="chat" data-q="${escapeHtml(rawQ)}">\u{1F4AC} <strong>${escapeHtml(chatLbl)}</strong></div>`);
    const head=currentLang==="ja"?"他の探し方":"Other ways to find it";
    return`<div class="search-recent-title search-action-head">${head}</div>`+rows.join("");
  }
  function runSearch(){
    clearTimeout(debounceTimer);
    const rawQ=input.value.trim();
    const q=rawQ.toLowerCase();
    if(q.length<2){
      if(document.activeElement===input)showRecentSearches(results);
      else{results.style.display="none";results.innerHTML="";}
      return;
    }
    const nq=normalizeDrugSearchText(rawQ);
    const reqId=++globalSearchReqId;
    let drugsPending=false;
    function renderMatches(matches){
      if(reqId!==globalSearchReqId)return;
      const actions=_actionRows(rawQ,nq);
      /* 第74弾: 辞書ロード中の0件は「見つかりません」ではなくロード中の案内を見出しにする
         （初回アクセスのコールドスタート中に薬品名を検索すると「見つかりません」と断定して
         いた — 結果はロード完了時に自動更新される）。.omni-drug-pending は失敗時に
         _rerunWhenDrugsLoaded がその場で文言を差し替えるためのフック。 */
      const pending=drugsPending?`<div class="search-result-item omni-drug-pending" style="color:var(--gray-400);font-size:.78rem">${currentLang==="ja"?"薬品辞書を読み込んでいます…（初回アクセスは時間がかかることがあります。結果は自動で更新されます）":"Loading the drug formulary… (the first visit can take a while; results update automatically)"}</div>`:"";
      if(matches.length===0){
        const none=drugsPending?"":`<div class="search-result-item" style="color:var(--gray-500)">${currentLang==="ja"?"該当する疾患・薬品が見つかりません — 下の方法をお試しください":"No matching disease or drug — try one of the options below"}</div>`;
        results.innerHTML=`${none}${pending}${actions}`;
        results.style.display="block";return;
      }
      results.innerHTML=matches.slice(0,15).map(_entityRow).join("")+(matches.length>15?`<div class="search-result-item" style="color:var(--gray-400);font-size:.78rem;text-align:center">${currentLang==="ja"?`他${matches.length-15}件`:`${matches.length-15} more...`}</div>`:"")+pending+actions;
      results.style.display="block";
    }
    debounceTimer=setTimeout(()=>{
      const matches=[];
      const seen=new Set();
      if(globalSearchTypeFilter!=="drug"){
        allDiseases.forEach(d=>{
          if(normalizeDrugSearchText(d.name||"").includes(nq)||normalizeDrugSearchText(d.name_ja||"").includes(nq)){const key="d:"+(d.name||d.name_ja||"")+":"+(currentSpecies||"");if(!seen.has(key)){seen.add(key);matches.push({type:"disease",name:d.name,name_ja:d.name_ja,species:currentSpecies||"",nameHit:true});}}
        });
      }
      if(globalSearchTypeFilter!=="disease"){
        if(!drugsLoaded||!allDrugs.length){
          drugsPending=true;
          /* ロード失敗後も次のキー入力で再キックする（in-flight中は loadDrugDictionary が
             no-op なので重複フェッチにはならない）。旧 _drugLoadKicked の一回限りガードは
             失敗後に「薬品辞書を読み込み中…」のまま永久に固まるバグの原因だった。 */
          if(!drugsLoaded)loadDrugDictionary();
          _rerunWhenDrugsLoaded(reqId,0);
        }else{
          allDrugs.forEach(d=>{
            if(globalSearchSpeciesFilter&&d.species_info&&!d.species_info[globalSearchSpeciesFilter])return;
            const hit=_drugMatchesSearch(d,nq);
            if(hit)matches.push({type:"drug",name:d.name,name_ja:d.name_ja,brand:hit.hit==="alias"?hit.alias:"",nameHit:true});
          });
        }
      }
      renderMatches(matches);
      /* 第74弾: 並び順は「名前一致 > 治療文など本文一致」を最優先にする。
         従来は type のみ（疾患 > 薬品）でソートしていたため、薬品名クエリ
         （例: ガバペンチン）で /api/diseases の治療文一致の疾患が20件返ると、
         正確な薬品ヒットが上位15件制限の圏外に埋もれて「見つからない」ように
         見えた（ガバペンチン/デポメドロールの実機報告の経路その2）。 */
      const _order=t=>t==="disease"?0:t==="drug"?1:2;
      const _cmp=(a,b)=>((b.nameHit?1:0)-(a.nameHit?1:0))||(_order(a.type)-_order(b.type));
      /* 全種横断: 動物種を選ばなくても全23種から疾患をヒットさせる（ローカルに無い種の疾患を補完） */
      if(globalSearchTypeFilter!=="drug"){
        const spFilter=globalSearchSpeciesFilter?"&species="+encodeURIComponent(globalSearchSpeciesFilter):"";
        fetchWithTimeout(`/api/diseases?q=${encodeURIComponent(rawQ)}&limit=20${spFilter}`).then(r=>r.json()).then(data=>{
          if(reqId!==globalSearchReqId)return;
          const extra=(data&&data.diseases)||[];
          extra.forEach(d=>{
            const key="d:"+(d.name||d.name_ja||"")+":"+(d.species||"");
            if(seen.has(key))return;seen.add(key);
            matches.push({type:"disease",name:d.name,name_ja:d.name_ja,species:d.species||"",nameHit:normalizeDrugSearchText(d.name||"").includes(nq)||normalizeDrugSearchText(d.name_ja||"").includes(nq)});
          });
          matches.sort(_cmp);
          renderMatches(matches);
        }).catch(err=>{debugWarn("global cross-species search failed:",err);});
      }
      /* 救急プロトコル: タイトル・トリガー徴候で照合（fetch-once、タブ未訪問でもヒット） */
      if(globalSearchTypeFilter!=="drug"){
        ensureEmergencySearchData().then(protos=>{
          if(reqId!==globalSearchReqId||!protos.length)return;
          let added=0;
          protos.forEach(p=>{
            if(globalSearchSpeciesFilter&&!(p.species||[]).includes(globalSearchSpeciesFilter))return;
            const hay=[p.title_ja,p.title_en,...(p.trigger_signs_ja||[]),...(p.trigger_signs_en||[])].map(x=>normalizeDrugSearchText(x||"")).join("\n");
            if(!hay.includes(nq))return;
            const key="e:"+p.id;if(seen.has(key))return;seen.add(key);
            const titleHit=normalizeDrugSearchText(p.title_ja||"").includes(nq)||normalizeDrugSearchText(p.title_en||"").includes(nq);
            matches.push({type:"emergency",name:p.title_en||p.title_ja,name_ja:p.title_ja||p.title_en,proto:p.id,species:(p.species||[]).includes(currentSpecies)?currentSpecies:(p.species||[])[0]||"",nameHit:titleHit});
            added++;
          });
          if(added){matches.sort(_cmp);renderMatches(matches);}
        });
      }
    },200);
  }
  input.addEventListener("input",runSearch);
  input.addEventListener("focus",()=>{if(input.value.trim().length<2)showRecentSearches(results);});
  /* Warm the drug formulary on idle so the very first omnibox query already
     covers drugs (previously the prefetch only started after a species tap). */
  if(!drugsLoaded){
    const _pf=()=>{if(!drugsLoaded&&!_drugLoadKicked){_drugLoadKicked=true;loadDrugDictionary();}};
    if("requestIdleCallback" in window)requestIdleCallback(_pf,{timeout:3000});
    else setTimeout(_pf,1500);
  }
  function _closeBox(){input.value="";results.style.display="none";}
  results.addEventListener("click",e=>{
    const item=e.target.closest(".search-result-item");
    if(!item)return;
    if(item.dataset.action){
      const rawQ=item.dataset.q||"";
      if(item.dataset.action==="chat"){
        _pushNavHistory(currentView,"chat","");
        switchView("chat");
        if(typeof switchChatMode==="function")switchChatMode("free");
        const ci=document.getElementById("chatInput");
        if(ci){ci.value=rawQ;setTimeout(()=>ci.focus(),60);}
        trackEvent("chat_from_search",{query:rawQ});
        const p=document.querySelector(".chat-mode-toggle")||document.getElementById("viewChat");
        if(p)scrollToAnchor(p);
      }else if(item.dataset.action==="anesthesia"){
        _pushNavHistory(currentView,"anesthesia","");
        switchView("anesthesia");
        _showBackNav("anesthesiaBackNav","anesthesiaSearch");
        const inp=document.getElementById("anesthesiaSearch");
        if(inp)inp.value=rawQ;
        if(anesthesiaLoaded)renderAnesthesiaList();
        trackEvent("anesthesia_from_search",{query:rawQ});
        const p=document.getElementById("anesthesiaList");
        if(p)scrollToAnchor(p);
      }else if(item.dataset.action==="checker"){
        _runCheckerWithSymptoms(currentSpecies||"dog",[item.dataset.symptom],"checker_from_search");
      }else if(item.dataset.action==="calculator"){
        trackEvent("calculator_from_search",{query:rawQ,tab:item.dataset.calctab||""});
        openClinicalCalculators({tab:item.dataset.calctab||"dose"});
      }
      _closeBox();return;
    }
    if(!item.dataset.type)return;
    saveRecentSearch(item.dataset.type,item.dataset.name,item.dataset.nameJa||"",{species:item.dataset.species||"",proto:item.dataset.proto||""});
    if(item.dataset.type==="disease"){
      const sp=item.dataset.species||"";
      if(sp&&sp!==currentSpecies)openDiseaseAcrossSpecies(item.dataset.name,sp);
      else navigateToDiseaseDb(item.dataset.name);
    }
    else if(item.dataset.type==="emergency"){navigateToEmergencyProtocol(item.dataset.proto);}
    else{navigateToDrug(item.dataset.name);}
    _closeBox();
  });
  document.addEventListener("click",e=>{
    if(!input.contains(e.target)&&!results.contains(e.target))results.style.display="none";
    const spPanel=document.getElementById("speciesFilterPanel");
    const catPanel=document.getElementById("categoryFilterPanel");
    const spBtn=document.getElementById("searchFilterBtn");
    const catBtn=document.getElementById("categoryFilterBtn");
    if(spPanel&&!spPanel.contains(e.target)&&!e.target.closest("#searchFilterBtn")&&spPanel.style.display!=="none"){
      spPanel.style.display="none";
      if(spBtn)spBtn.setAttribute("aria-expanded","false");
    }
    if(catPanel&&!catPanel.contains(e.target)&&!e.target.closest("#categoryFilterBtn")&&catPanel.style.display!=="none"){
      catPanel.style.display="none";
      if(catBtn)catBtn.setAttribute("aria-expanded","false");
    }
  });
  /* Keyboard navigation for global search dropdown (Arrow/Enter/Escape). */
  let activeIdx=-1;
  function _items(){return Array.from(results.querySelectorAll(".search-result-item[data-type]"));}
  function _highlight(items,idx){
    items.forEach((el,i)=>{
      if(i===idx){el.classList.add("active");el.setAttribute("aria-selected","true");el.scrollIntoView({block:"nearest"});}
      else{el.classList.remove("active");el.removeAttribute("aria-selected");}
    });
  }
  input.addEventListener("keydown",e=>{
    if(e.key==="Escape"){results.style.display="none";input.blur();activeIdx=-1;return;}
    if(results.style.display==="none")return;
    const items=_items();
    if(!items.length)return;
    if(e.key==="ArrowDown"){e.preventDefault();activeIdx=(activeIdx+1)%items.length;_highlight(items,activeIdx);}
    else if(e.key==="ArrowUp"){e.preventDefault();activeIdx=(activeIdx-1+items.length)%items.length;_highlight(items,activeIdx);}
    else if(e.key==="Enter"&&activeIdx>=0){e.preventDefault();items[activeIdx].click();activeIdx=-1;}
    /* スマホのキーボードの「検索/開く」キー（ハイライト無しの Enter）は先頭の結果を開く
       — 従来は何も起きず、結果をタップし直す必要があった（2026-10 第74弾） */
    else if(e.key==="Enter"&&!e.isComposing){
      e.preventDefault();
      /* 名前（括弧前）がクエリと一致する結果を優先 — 薬品名で検索して治療文が言及する疾患へ飛ばない */
      const q=normalizeDrugSearchText(input.value||"").split(/[(（]/)[0].trim();
      const base=v=>normalizeDrugSearchText(v||"").split(/[(（]/)[0].trim();
      const pick=(q&&items.find(it=>base(it.dataset.name)===q||base(it.dataset.nameJa)===q))||items[0];
      pick.click();activeIdx=-1;input.blur();
    }
  });
  /* Reset highlight whenever the result list re-renders. */
  const _resetIdx=new MutationObserver(()=>{activeIdx=-1;});
  _resetIdx.observe(results,{childList:true});
  setupSearchFilters(runSearch);
}

function setupSearchFilters(runSearch){
  const spBtn=document.getElementById("searchFilterBtn");
  const spPanel=document.getElementById("speciesFilterPanel");
  const spList=document.getElementById("speciesFilterList");
  const spClose=document.getElementById("filterCloseBtn");
  const spReset=document.getElementById("filterResetBtn");
  const catBtn=document.getElementById("categoryFilterBtn");
  const catPanel=document.getElementById("categoryFilterPanel");
  const catList=document.getElementById("categoryFilterList");
  const catClose=document.getElementById("categoryFilterCloseBtn");
  const catReset=document.getElementById("categoryFilterResetBtn");

  function setPanelOpen(panel,btn,open){
    if(!panel||!btn)return;
    panel.style.display=open?"block":"none";
    btn.setAttribute("aria-expanded",open?"true":"false");
    if(!open&&document.activeElement&&panel.contains(document.activeElement)){
      btn.focus();
    }
  }
  function bindPanelKeydown(panel,btn){
    if(!panel||!btn)return;
    panel.addEventListener("keydown",e=>{
      if(e.key==="Escape"){e.stopPropagation();setPanelOpen(panel,btn,false);}
    });
  }

  if(spBtn&&spPanel&&spList){
    spBtn.setAttribute("aria-expanded","false");
    spBtn.setAttribute("aria-haspopup","dialog");
    bindPanelKeydown(spPanel,spBtn);
    spBtn.addEventListener("click",()=>{
      const show=spPanel.style.display==="none";
      setPanelOpen(spPanel,spBtn,show);
      if(catPanel&&catBtn)setPanelOpen(catPanel,catBtn,false);
      if(show){
        renderSpeciesFilterList();
        const first=spPanel.querySelector(".filter-checkbox,.filter-close");
        if(first)setTimeout(()=>first.focus(),50);
      }
    });
    if(spClose)spClose.addEventListener("click",()=>setPanelOpen(spPanel,spBtn,false));
    if(spReset)spReset.addEventListener("click",()=>{
      globalSearchSpeciesFilter=null;
      spBtn.classList.remove("filter-active");
      renderSpeciesFilterList();
      runSearch();
    });
    spList.addEventListener("click",e=>{
      const item=e.target.closest(".filter-checkbox");
      if(!item)return;
      const id=item.dataset.species;
      if(globalSearchSpeciesFilter===id){globalSearchSpeciesFilter=null;spBtn.classList.remove("filter-active");}
      else{globalSearchSpeciesFilter=id;spBtn.classList.add("filter-active");selectSpecies(id);}
      renderSpeciesFilterList();
      setPanelOpen(spPanel,spBtn,false);
      runSearch();
    });
  }

  if(catBtn&&catPanel&&catList){
    catBtn.setAttribute("aria-expanded","false");
    catBtn.setAttribute("aria-haspopup","dialog");
    bindPanelKeydown(catPanel,catBtn);
    catBtn.addEventListener("click",()=>{
      const show=catPanel.style.display==="none";
      setPanelOpen(catPanel,catBtn,show);
      if(spPanel&&spBtn)setPanelOpen(spPanel,spBtn,false);
      if(show){
        renderCategoryFilterList();
        const first=catPanel.querySelector(".filter-checkbox,.filter-close");
        if(first)setTimeout(()=>first.focus(),50);
      }
    });
    if(catClose)catClose.addEventListener("click",()=>setPanelOpen(catPanel,catBtn,false));
    if(catReset)catReset.addEventListener("click",()=>{
      globalSearchTypeFilter=null;
      catBtn.classList.remove("filter-active");
      renderCategoryFilterList();
      runSearch();
    });
    catList.addEventListener("click",e=>{
      const item=e.target.closest(".filter-checkbox");
      if(!item)return;
      const type=item.dataset.type;
      if(globalSearchTypeFilter===type){globalSearchTypeFilter=null;catBtn.classList.remove("filter-active");}
      else{globalSearchTypeFilter=type;catBtn.classList.add("filter-active");}
      renderCategoryFilterList();
      setPanelOpen(catPanel,catBtn,false);
      runSearch();
    });
  }
}

function renderSpeciesFilterList(){
  const list=document.getElementById("speciesFilterList");
  if(!list)return;
  list.innerHTML=SPECIES.map(sp=>{
    const active=globalSearchSpeciesFilter===sp.id?"active":"";
    const checked=globalSearchSpeciesFilter===sp.id?"checked":"";
    const label=currentLang==="ja"?sp.name:sp.nameEn;
    return`<div class="filter-checkbox ${active}" data-species="${sp.id}"><input type="radio" name="speciesFilter" ${checked} tabindex="-1"/><label>${sp.icon} ${escapeHtml(label)}</label></div>`;
  }).join("");
}

function renderCategoryFilterList(){
  const list=document.getElementById("categoryFilterList");
  if(!list)return;
  const types=[
    {type:"disease",icon:"\u{1F4D6}",ja:"疾患のみ",en:"Diseases only"},
    {type:"drug",icon:"\u{1F48A}",ja:"薬品のみ",en:"Drugs only"}
  ];
  list.innerHTML=types.map(t=>{
    const active=globalSearchTypeFilter===t.type?"active":"";
    const checked=globalSearchTypeFilter===t.type?"checked":"";
    const label=currentLang==="ja"?t.ja:t.en;
    return`<div class="filter-checkbox ${active}" data-type="${t.type}"><input type="radio" name="typeFilter" ${checked} tabindex="-1"/><label>${t.icon} ${label}</label></div>`;
  }).join("");
}

function showReturningUserBanner(){
  const history=loadDiagnosisHistory();
  if(!history.length)return;
  const heroContent=document.querySelector(".hero-content");
  if(!heroContent)return;
  const lastEntry=history[0];
  const sp=SPECIES.find(s=>s.id===lastEntry.species);
  if(!sp)return;
  const spName=currentLang==="ja"?sp.name:sp.nameEn;
  const topDisease=lastEntry.topDiseases&&lastEntry.topDiseases[0]?(currentLang==="ja"?(lastEntry.topDiseases[0].name_ja||lastEntry.topDiseases[0].name):lastEntry.topDiseases[0].name):"";
  const date=new Date(lastEntry.date).toLocaleDateString(currentLang==="ja"?"ja-JP":"en-US",{month:"short",day:"numeric"});
  const banner=document.createElement("div");
  banner.style.cssText="margin-top:12px;padding:10px 16px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2);border-radius:8px;font-size:.82rem;color:rgba(255,255,255,.9);backdrop-filter:blur(4px)";
  banner.innerHTML=currentLang==="ja"
    ?`📋 前回の診断: <strong>${escapeHtml(spName)}</strong> — ${escapeHtml(topDisease)} (${date}) <a href="/?species=${lastEntry.species}#checker" style="color:var(--green);margin-left:8px;font-weight:600">続きを見る →</a>`
    :`📋 Last diagnosis: <strong>${escapeHtml(spName)}</strong> — ${escapeHtml(topDisease)} (${date}) <a href="/?species=${lastEntry.species}#checker" style="color:var(--green);margin-left:8px;font-weight:600">Continue →</a>`;
  heroContent.appendChild(banner);
}

/* --- Hamburger menu --- */
function setupHamburger(){
  const btn=document.getElementById("hamburgerBtn");
  const nav=document.getElementById("mainNav");
  if(!btn||!nav){debugWarn("hamburgerBtn or mainNav not found");return;}
  btn.addEventListener("click",()=>{
    const open=nav.classList.toggle("open");
    btn.setAttribute("aria-expanded",open);
    btn.setAttribute("aria-label",open?t("menuClose"):t("menuOpen"));
  });
  // Close on tab selection (mobile)
  nav.addEventListener("click",e=>{if(e.target.closest("[role=tab]")){nav.classList.remove("open");btn.setAttribute("aria-expanded","false");}});
}

/* --- Animate count with Intersection Observer --- */
let statsAnimated=false;
function initStatsObserver(){
  const stats=document.querySelector(".hero-stats");
  if(!stats||statsAnimated)return;
  const prefersReduced=matchMedia("(prefers-reduced-motion:reduce)").matches;
  const observer=new IntersectionObserver(entries=>{
    entries.forEach(entry=>{
      if(entry.isIntersecting&&!statsAnimated){
        statsAnimated=true;
        triggerStatsAnimation(prefersReduced);
        observer.disconnect();
      }
    });
  },{threshold:0.3});
  observer.observe(stats);
}

let pendingStats={};
function triggerStatsAnimation(instant){
  const dur=instant?0:undefined;
  if(pendingStats.diseases!==undefined)animateCount(document.getElementById("statDiseases"),pendingStats.diseases,dur||1200);
  if(pendingStats.species!==undefined)animateCount(document.getElementById("statSpecies"),pendingStats.species,dur||800);
  if(pendingStats.symptoms!==undefined)animateCount(document.getElementById("statSymptoms"),pendingStats.symptoms,dur||1000);
  if(pendingStats.drugs!==undefined)animateCount(document.getElementById("statDrugs"),pendingStats.drugs,dur||1000);
  if(pendingStats.protocols!==undefined)animateCount(document.getElementById("statProtocols"),pendingStats.protocols,dur||900);
}

function animateCount(el,target,duration){
  if(!el||target<=0){if(el)el.textContent="0";return;}
  if(duration===0){el.textContent=target.toLocaleString();return;}
  const start=performance.now();
  const fmt=n=>n.toLocaleString();
  (function step(now){
    const t=Math.min((now-start)/duration,1);
    const ease=1-Math.pow(1-t,3);
    el.textContent=fmt(Math.round(target*ease));
    if(t<1)requestAnimationFrame(step);
  })(start);
}

/* --- Load stats with Promise.allSettled (degrades gracefully) --- */
function loadSpeciesStats(){
  Promise.allSettled([
    fetchWithTimeout("/api/dashboard-stats").then(r=>r.json()),
    fetchWithTimeout("/api/species-stats").then(r=>r.json()),
    fetchWithTimeout("/api/health-check/symptoms").then(r=>r.json())
  ]).then(([dashRes,speciesRes,symRes])=>{
    const dashStats=dashRes.status==="fulfilled"?dashRes.value:{};
    const speciesData=speciesRes.status==="fulfilled"?speciesRes.value:null;
    const sd=symRes.status==="fulfilled"?symRes.value:{};
    if(dashRes.status==="rejected")debugError("dashboard-stats failed:",dashRes.reason);
    if(speciesRes.status==="rejected")debugError("species-stats failed:",speciesRes.reason);
    if(symRes.status==="rejected")debugError("health-check/symptoms failed:",symRes.reason);
    try{
      if(!speciesData||!Array.isArray(speciesData.species)){
        // Critical fallback: species list is required for the grid
        setDefaultStats();
        return;
      }
      SPECIES=speciesData.species.map(sp=>({...sp,icon:SPECIES_ICONS[sp.id]||"\u{1F43E}"}));
      pendingStats={
        diseases:dashStats.total_diseases||0,
        species:dashStats.total_species||SPECIES.length,
        drugs:dashStats.total_drugs||0,
        symptoms:sd.symptoms?sd.symptoms.length:0,
        protocols:dashStats.total_protocols||0
      };
      renderSpeciesGrid();
      initStatsObserver();
      if(!statsAnimated){
        const rect=document.querySelector(".hero-stats");
        if(rect&&rect.getBoundingClientRect().top<window.innerHeight){
          statsAnimated=true;
          triggerStatsAnimation(matchMedia("(prefers-reduced-motion:reduce)").matches);
        }
      }
    }catch(e){
      debugError("Error processing species stats:",e);
      setDefaultStats();
    }
  });
}

function setDefaultStats(){
  SPECIES=[
    {id:"dog",name:"犬",nameEn:"Dog",icon:"\u{1F415}",diseases:609,drugs:625,description:"Comprehensive disease dictionary for dogs",description_ja:"最も一般的なペットの疾患辞典"},
    {id:"cat",name:"猫",nameEn:"Cat",icon:"\u{1F408}",diseases:548,drugs:602,description:"Feline-specific diseases and symptoms",description_ja:"猫特有の疾患と症状"},
    {id:"horse",name:"馬",nameEn:"Horse",icon:"\u{1F434}",diseases:594,drugs:368,description:"Equine diseases and musculoskeletal disorders",description_ja:"馬の疾患・運動器障害を網羅"},
    {id:"rabbit",name:"うさぎ",nameEn:"Rabbit",icon:"\u{1F407}",diseases:418,drugs:262,description:"Common rabbit digestive and dental diseases",description_ja:"うさぎに多い消化器・歯科疾患"},
    {id:"hamster",name:"ハムスター",nameEn:"Hamster",icon:"\u{1F439}",diseases:280,drugs:72,description:"Hamster tumors, skin conditions, and more",description_ja:"ハムスターの腫瘍・皮膚疾患など"},
    {id:"guinea_pig",name:"モルモット",nameEn:"Guinea Pig",icon:"\u{1F43E}",diseases:306,drugs:132,description:"Vitamin C deficiency and respiratory diseases",description_ja:"ビタミンC欠乏症や呼吸器疾患"},
    {id:"chinchilla",name:"チンチラ",nameEn:"Chinchilla",icon:"\u{1F43E}",diseases:230,drugs:92,description:"Chinchilla dental and digestive conditions",description_ja:"チンチラの歯科・消化器疾患"},
    {id:"ferret",name:"フェレット",nameEn:"Ferret",icon:"\u{1F43E}",diseases:248,drugs:199,description:"Ferret endocrine and neoplastic diseases",description_ja:"フェレットの内分泌・腫瘍疾患"},
    {id:"hedgehog",name:"ハリネズミ",nameEn:"Hedgehog",icon:"\u{1F994}",diseases:224,drugs:64,description:"Hedgehog skin and neurological conditions",description_ja:"ハリネズミの皮膚・神経疾患"},
    {id:"sugar_glider",name:"フクロモモンガ",nameEn:"Sugar Glider",icon:"\u{1F43E}",diseases:197,drugs:77,description:"Nutritional diseases and stress-related conditions",description_ja:"栄養性疾患やストレス関連症状"},
    {id:"degu",name:"デグー",nameEn:"Degu",icon:"\u{1F43E}",diseases:178,drugs:154,description:"Degu diabetes and dental diseases",description_ja:"デグーの糖尿病・歯科疾患"},
    {id:"bird",name:"鳥",nameEn:"Bird",icon:"\u{1F426}",diseases:500,drugs:244,description:"Avian infections and nutritional diseases",description_ja:"鳥類全般の感染症・栄養疾患"},
    {id:"parakeet",name:"インコ",nameEn:"Parakeet",icon:"\u{1F99C}",diseases:413,drugs:244,description:"Parakeet respiratory and feather disorders",description_ja:"インコの呼吸器・羽毛疾患"},
    {id:"parrot",name:"オウム",nameEn:"Parrot",icon:"\u{1F99C}",diseases:262,drugs:244,description:"Psittacosis, PBFD, and large parrot diseases",description_ja:"オウム病やPBFDなど大型鳥の疾患"},
    {id:"reptile",name:"爬虫類",nameEn:"Reptile",icon:"\u{1F98E}",diseases:264,drugs:103,description:"Metabolic bone disease and general reptile conditions",description_ja:"爬虫類全般の代謝性骨疾患など"},
    {id:"tortoise",name:"リクガメ",nameEn:"Tortoise",icon:"\u{1F422}",diseases:254,drugs:110,description:"Tortoise shell and respiratory disorders",description_ja:"リクガメの甲羅・呼吸器疾患"},
    {id:"snake",name:"ヘビ",nameEn:"Snake",icon:"\u{1F40D}",diseases:221,drugs:109,description:"Snake respiratory infections and dysecdysis",description_ja:"ヘビの呼吸器感染症・脱皮異常"},
    {id:"lizard",name:"トカゲ",nameEn:"Lizard",icon:"\u{1F98E}",diseases:218,drugs:105,description:"Lizard parasitic and metabolic diseases",description_ja:"トカゲの寄生虫症・代謝疾患"},
    {id:"amphibian",name:"両生類",nameEn:"Amphibian",icon:"\u{1F438}",diseases:251,drugs:19,description:"Chytrid fungus and amphibian diseases",description_ja:"カエル・イモリのツボカビ症など"},
    {id:"fish",name:"魚",nameEn:"Fish",icon:"\u{1F41F}",diseases:106,drugs:29,description:"Ich, fin rot, dropsy and aquarium fish diseases",description_ja:"白点病・尾ぐされ病・松かさ病など観賞魚の疾患"},
    {id:"cattle",name:"牛",nameEn:"Cattle",icon:"\u{1F404}",diseases:56,drugs:0,description:"Displaced abomasum, milk fever, mastitis and calf scours",description_ja:"第四胃変位・乳熱・乳房炎・子牛の下痢"},
    {id:"sheep",name:"羊",nameEn:"Sheep",icon:"\u{1F411}",diseases:80,drugs:0,description:"Barber's pole worm, footrot, pregnancy toxemia and flystrike",description_ja:"捻転胃虫・腐蹄症・妊娠中毒症・ハエうじ症"},
    {id:"exotic_other",name:"その他エキゾチック",nameEn:"Exotic Other",icon:"\u{1F43E}",diseases:265,drugs:3,description:"Diseases of other exotic animals",description_ja:"その他のエキゾチックアニマルの疾患"},
  ];
  pendingStats={
    diseases:6525,
    species:23,
    drugs:685,
    symptoms:110,
    protocols:188
  };
  renderSpeciesGrid();
  initStatsObserver();
  if(!statsAnimated){
    const rect=document.querySelector(".hero-stats");
    if(rect&&rect.getBoundingClientRect().top<window.innerHeight){
      statsAnimated=true;
      triggerStatsAnimation(matchMedia("(prefers-reduced-motion:reduce)").matches);
    }
  }
}

function renderSpeciesGrid(){
  const grid=document.getElementById("speciesGrid");
  if(!grid){debugWarn("speciesGrid element not found");return;}
  if(!currentSpecies)updateCheckerProgress(1);
  const section=document.getElementById("speciesSection");
  if(section&&!section.querySelector(".species-filter-input")){
    const filterInput=document.createElement("input");
    filterInput.type="search";filterInput.className="species-filter-input";
    filterInput.placeholder=t("speciesFilterPh");
    filterInput.setAttribute("aria-label",t("speciesFilterPh"));
    section.insertBefore(filterInput,grid);
    filterInput.addEventListener("input",debounce(()=>{
      const q=filterInput.value.trim().toLowerCase();
      grid.querySelectorAll(".species-card").forEach(card=>{
        const text=(card.textContent||"").toLowerCase();
        card.style.display=(!q||text.includes(q))?"":"none";
      });
      grid.querySelectorAll(".species-group-label").forEach(label=>{
        const next=label.nextElementSibling;
        let hasVisible=false;
        let el=label.nextElementSibling;
        while(el&&!el.classList.contains("species-group-label")){
          if(el.classList.contains("species-card")&&el.style.display!=="none")hasVisible=true;
          el=el.nextElementSibling;
        }
        label.style.display=(!q||hasVisible)?"":"none";
      });
    },150));
  }
  const groups=currentLang==="ja"?{
    "犬・猫":["dog","cat"],
    "小動物":["rabbit","hamster","guinea_pig","chinchilla","ferret","hedgehog","sugar_glider","degu"],
    "鳥類":["bird","parakeet","parrot"],
    "爬虫類・両生類・魚":["reptile","tortoise","snake","lizard","amphibian","fish"],
    "馬・牛・羊・その他":["horse","cattle","sheep","exotic_other"],
  }:{
    "Dogs & Cats":["dog","cat"],
    "Small Animals":["rabbit","hamster","guinea_pig","chinchilla","ferret","hedgehog","sugar_glider","degu"],
    "Birds":["bird","parakeet","parrot"],
    "Reptiles, Amphibians & Fish":["reptile","tortoise","snake","lizard","amphibian","fish"],
    "Horses, Cattle, Sheep & Other":["horse","cattle","sheep","exotic_other"],
  };
  let html="";
  for(const[groupName,ids] of Object.entries(groups)){
    const members=ids.map(id=>SPECIES.find(s=>s.id===id)).filter(Boolean);
    if(!members.length)continue;
    html+=`<div class="species-group-label">${groupName}</div>`;
    html+=members.map(sp=>{
      const primary=currentLang==="ja"?sp.name:sp.nameEn;
      const secondary=currentLang==="ja"?sp.nameEn:sp.name;
      const desc=currentLang==="ja"?(sp.description_ja||sp.description||""):(sp.description||sp.description_ja||"");
      const dLabel=t("speciesCardDisease"),drLabel=t("speciesCardDrug");
      return`<div class="species-card" role="button" tabindex="0" aria-pressed="${currentSpecies===sp.id}" data-species="${sp.id}">
        <span class="icon" aria-hidden="true">${sp.icon}</span>
        <div class="name">${primary}</div>
        <div class="count">${secondary}</div>
        ${desc?`<div class="species-desc">${desc}</div>`:""}
        <div class="species-stats"><span>\u{1F4CB} ${sp.diseases} ${dLabel}</span>${sp.drugs?`<span>\u{1F48A} ${sp.drugs} ${drLabel}</span>`:""}</div>
      </div>`}).join("");
  }
  grid.innerHTML=html;
  // Event delegation for species cards
  if(grid.dataset.bound==="1")return;
  grid.dataset.bound="1";
  grid.addEventListener("click",e=>{
    const card=e.target.closest(".species-card");
    if(card)selectSpecies(card.dataset.species,{scroll:true});
  });
  grid.addEventListener("keydown",e=>{
    const card=e.target.closest(".species-card");
    if(!card)return;
    if(e.key==="Enter"||e.key===" "){e.preventDefault();selectSpecies(card.dataset.species,{scroll:true});return;}
    if(["ArrowRight","ArrowLeft","ArrowDown","ArrowUp"].includes(e.key)){
      e.preventDefault();
      const cards=[...grid.querySelectorAll('.species-card:not([style*="display: none"])')];
      const idx=cards.indexOf(card);if(idx<0)return;
      const cols=Math.round(grid.offsetWidth/(card.offsetWidth||1))||3;
      let next=-1;
      if(e.key==="ArrowRight")next=idx+1;
      else if(e.key==="ArrowLeft")next=idx-1;
      else if(e.key==="ArrowDown")next=idx+cols;
      else if(e.key==="ArrowUp")next=idx-cols;
      if(next>=0&&next<cards.length){cards[next].focus();haptic(5);}
    }
  });
}

function selectSpecies(id,opts){
  trackEvent("select_species",opts&&opts.auto?{species:id,auto:true}:{species:id});
  /* Remember the last-used species so species-gated tabs (疾患DB/麻酔) can
     auto-restore it next visit instead of demanding a fresh pick (第61弾). */
  lsSet("vetdict-last-species",id);
  currentSpecies=id;selectedSymptoms.clear();currentBreed="";
  document.querySelectorAll(".species-card").forEach(c=>{
    const sel=c.dataset.species===id;
    c.setAttribute("aria-pressed",sel);
  });
  renderSelectedSymptoms();loadSymptoms(id);loadDiseaseDb(id);loadBreeds(id);updateLabRangesForSpecies(id);updatePainScaleVisibility();loadHusbandry(id);reloadAnesthesiaForSpecies();updateCheckerProgress(2);if(typeof renderLabCalculators==="function")renderLabCalculators();
  resetSpeciesChat(id);
  // Reset guided consultation if active
  const guidedCont=document.getElementById("chatGuidedContainer");
  if(guidedCont&&!guidedCont.classList.contains("hidden")){startGuidedConsultation();}
  else{guidedState.species=id;}
  const sp=SPECIES.find(s=>s.id===id);
  if(sp&&typeof showToast==="function"&&!(opts&&opts.quiet)){const label=currentLang==="ja"?sp.name:sp.nameEn;showToast(currentLang==="ja"?`${label}を選択しました`:`${label} selected`,"success");}
  const resultsArea=document.getElementById("resultsArea");
  if(resultsArea){resultsArea.innerHTML=`<div class="results-empty"><span class="big-icon" aria-hidden="true">\u{1F50D}</span><p>${t("resultsSelectSymptom")}</p></div>${renderHistoryPanel()}`;attachHistoryHandlers(resultsArea);}
  updateBreadcrumb();
  updateTabBadges(id);
  /* Dismiss the first-visit coach once a species is chosen. */
  const _coach=document.querySelector(".first-visit-coach");
  if(_coach){_coach.remove();try{lsSet("vetdict-coach-seen","1");}catch(e){}}
  /* Prefetch the drug dictionary on idle so the first drug-tab open is instant. */
  if(!drugsLoaded){
    const _pf=()=>{if(!drugsLoaded)loadDrugDictionary();};
    if("requestIdleCallback" in window)requestIdleCallback(_pf,{timeout:2500});
    else setTimeout(_pf,1200);
  }
  /* 種選択を薬品辞書へ即時反映する。loadDrugDictionary はロード完了時に
     しか currentSpecies を同期しないため、プリフェッチ済み（種選択前に
     ロード）だと species フィルタが「全種」のまま固定され、種を押しても
     薬品辞書に用量ボックスが出なかった。ここで常に同期して再描画する。 */
  if(drugsLoaded){
    const drugSp=document.getElementById("drugSpeciesFilter");
    if(drugSp&&drugSp.value!==id){drugSp.value=id;renderDrugList();}
  }
  /* On a user tap of a species card, carry the viewport to the next action so
     the tap never looks like a no-op. The species grid is a standalone section
     reachable from EVERY tab:
       - checker view: land on the "select symptoms" step (従来どおり)
       - any other view (drugs/database/anesthesia/emergency/chat): land back on
         that view's own landing target — e.g. from the drug dictionary, tapping
         犬 returns to the (now dog-filtered) drug search. 従来は非表示の
         チェッカーパネルだけを対象にしていたため、薬品辞書タブ中に種を押すと
         何も起きなかった（「動物種を押しても薬品辞書が表示されない」）。
     Programmatic calls (deep link, history restore, cross-view flows) pass no
     opts and never move the page. */
  if(opts&&opts.scroll){
    let target=document.querySelector("#viewChecker .panels");
    if(!target||target.offsetParent===null){
      target=(currentView&&currentView!=="checker")?_navLandingTarget(currentView):null;
    }
    if(target&&target.offsetParent!==null){
      const top=target.getBoundingClientRect().top;
      const stickyOffset=parseInt(getComputedStyle(document.documentElement).getPropertyValue("--sticky-offset"),10)||112;
      const comfy=top>=stickyOffset&&top<window.innerHeight*0.6;
      if(!comfy)requestAnimationFrame(()=>scrollToAnchor(target));
    }
  }
}

function updateTabBadges(speciesId){
  const sp=speciesId?SPECIES.find(s=>s.id===speciesId):null;
  const tabs={
    "tab-database":sp?sp.diseases:null,
    "tab-drugs":sp?sp.drugs:null
  };
  Object.entries(tabs).forEach(([tabId,count])=>{
    const tab=document.getElementById(tabId);
    if(!tab)return;
    let badge=tab.querySelector(".tab-badge");
    if(count&&count>0){
      if(!badge){badge=document.createElement("span");badge.className="tab-badge";tab.appendChild(badge);}
      badge.textContent=count;
    }else if(badge){badge.remove();}
  });
}

/* First-visit coach: a single dismissible nudge to select a species. Shown once
   (localStorage), only before any species is chosen. Auto-dismisses on selection
   (handled in selectSpecies). */
function setupFirstVisitCoach(){
  try{if(lsGet("vetdict-coach-seen"))return;}catch(e){}
  if(currentSpecies)return;
  const anchor=document.getElementById("speciesSection");
  if(!anchor||anchor.querySelector(".first-visit-coach"))return;
  const tip=document.createElement("div");
  tip.className="first-visit-coach";
  tip.setAttribute("role","note");
  const msg=currentLang==="ja"?"まず動物種を選択してください":"Start by selecting a species";
  const closeLabel=currentLang==="ja"?"ヒントを閉じる":"Dismiss hint";
  tip.innerHTML=`<span class="first-visit-coach-arrow" aria-hidden="true">\u{1F447}</span><span>${msg}</span><button type="button" class="first-visit-coach-close" aria-label="${closeLabel}">×</button>`;
  anchor.insertBefore(tip,anchor.firstChild);
  tip.querySelector(".first-visit-coach-close").addEventListener("click",()=>{
    tip.remove();try{lsSet("vetdict-coach-seen","1");}catch(e){}
  });
}

const VIEW_LABELS={
  checker:{ja:"鑑別診断",en:"Differential Dx"},
  database:{ja:"疾患データベース",en:"Disease Database"},
  chat:{ja:"臨床相談",en:"Clinical Chat"},
  drugs:{ja:"薬品辞書",en:"Drug Dictionary"},
  anesthesia:{ja:"鎮静・麻酔",en:"Anesthesia"},
  emergency:{ja:"緊急対応",en:"Emergency"}
};

function updateBreadcrumb(){
  let bar=document.getElementById("breadcrumbBar");
  if(!bar){
    bar=document.createElement("div");
    bar.id="breadcrumbBar";
    bar.className="breadcrumb-bar";
    bar.setAttribute("aria-label","Breadcrumb");
    const header=document.querySelector(".header");
    if(header)header.after(bar);else return;
  }
  const sp=currentSpecies?SPECIES.find(s=>s.id===currentSpecies):null;
  const spLabel=sp?(currentLang==="ja"?sp.name:sp.nameEn):t("breadcrumbNoSpecies");
  const spIcon=currentSpecies?SPECIES_ICONS[currentSpecies]||"":"";
  const viewLabel=(VIEW_LABELS[currentView]||{})[currentLang==="ja"?"ja":"en"]||currentView;
  bar.innerHTML=`<nav class="breadcrumb-inner" aria-label="Breadcrumb">`
    +`<a href="#" class="breadcrumb-item breadcrumb-home" data-action="home">${t("breadcrumbHome")}</a>`
    +`<span class="breadcrumb-sep" aria-hidden="true">/</span>`
    +`<span class="breadcrumb-item breadcrumb-species${currentSpecies?" breadcrumb-species-active":""}" data-action="species">${spIcon?`<span aria-hidden="true">${spIcon}</span> `:""}${escapeHtml(spLabel)}</span>`
    +`<span class="breadcrumb-sep" aria-hidden="true">/</span>`
    +`<span class="breadcrumb-item breadcrumb-current" aria-current="page">${escapeHtml(viewLabel)}</span>`
    +`</nav>`;
  if(!bar._listening){
    bar._listening=true;
    bar.addEventListener("click",breadcrumbClick);
  }
}

function breadcrumbClick(e){
  const item=e.target.closest("[data-action]");
  if(!item)return;
  e.preventDefault();
  if(item.dataset.action==="home"){
    window.scrollTo({top:0,behavior:"smooth"});
  }else if(item.dataset.action==="species"){
    const sp=document.getElementById("speciesSection");
    if(sp)scrollToAnchor(sp);
  }
}

function setupKeyboardShortcuts(){
  const viewMap=["checker","database","chat","drugs","anesthesia","emergency"];
  document.addEventListener("keydown",e=>{
    if(!e.ctrlKey&&!e.metaKey)return;
    if(e.target.matches("input,textarea,select,[contenteditable]"))return;
    const num=parseInt(e.key,10);
    if(num>=1&&num<=viewMap.length){
      e.preventDefault();
      switchView(viewMap[num-1]);
      const panel=document.getElementById("view"+viewMap[num-1].charAt(0).toUpperCase()+viewMap[num-1].slice(1));
      if(panel)scrollToAnchor(panel);
    }
  });
}

function setupMobileBottomNav(){
  if(document.getElementById("mobileBottomNav"))return;
  const views=["checker","database","chat","drugs","anesthesia","emergency"];
  const icons={
    checker:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11"/></svg>',
    database:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>',
    chat:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/></svg>',
    drugs:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M10.5 1.5H8.25A2.25 2.25 0 006 3.75v16.5a2.25 2.25 0 002.25 2.25h7.5A2.25 2.25 0 0018 20.25V3.75a2.25 2.25 0 00-2.25-2.25H13.5m-3 0V3h3V1.5m-3 0h3m-6 9h6m-6 4h6"/></svg>',
    anesthesia:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
    emergency:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>'
  };
  const nav=document.createElement("nav");
  nav.id="mobileBottomNav";
  nav.className="mobile-bottom-nav";
  nav.setAttribute("aria-label",currentLang==="ja"?"メインナビゲーション":"Main navigation");
  views.forEach(v=>{
    const btn=document.createElement("button");
    btn.type="button";
    btn.dataset.view=v;
    btn.className=v===currentView?"active":"";
    btn.innerHTML=icons[v]+'<span>'+t("mobileNav"+v.charAt(0).toUpperCase()+v.slice(1))+'</span>';
    btn.setAttribute("aria-label",t("mobileNav"+v.charAt(0).toUpperCase()+v.slice(1)));
    nav.appendChild(btn);
  });
  nav.addEventListener("click",e=>{
    const btn=e.target.closest("button[data-view]");
    if(!btn)return;
    haptic(10);
    switchView(btn.dataset.view,{focusSearch:true});
    const target=_navLandingTarget(btn.dataset.view);
    if(target)scrollToAnchor(target);
  });
  document.body.appendChild(nav);
}

function updateMobileBottomNav(){
  const nav=document.getElementById("mobileBottomNav");
  if(!nav)return;
  nav.querySelectorAll("button[data-view]").forEach(btn=>{
    btn.classList.toggle("active",btn.dataset.view===currentView);
  });
}

function setupSwipeGesture(){
  const views=["checker","database","chat","drugs","anesthesia","emergency"];
  let touchStartX=0,touchStartY=0,touchStartTime=0;
  document.addEventListener("touchstart",e=>{
    if(e.target.closest(".chat-container,#chatGuidedContainer,.global-search-results,input,textarea,select"))return;
    touchStartX=e.touches[0].clientX;
    touchStartY=e.touches[0].clientY;
    touchStartTime=Date.now();
  },{passive:true});
  document.addEventListener("touchend",e=>{
    if(e.target.closest(".chat-container,#chatGuidedContainer,.global-search-results,input,textarea,select"))return;
    const dx=e.changedTouches[0].clientX-touchStartX;
    const dy=e.changedTouches[0].clientY-touchStartY;
    const dt=Date.now()-touchStartTime;
    if(Math.abs(dx)<60||Math.abs(dy)>Math.abs(dx)*0.7||dt>500)return;
    const idx=views.indexOf(currentView);
    if(idx<0)return;
    let nextIdx=-1;
    if(dx<-60&&idx<views.length-1)nextIdx=idx+1;
    else if(dx>60&&idx>0)nextIdx=idx-1;
    if(nextIdx>=0){
      haptic(15);
      switchView(views[nextIdx]);
      const panel=document.getElementById("view"+views[nextIdx].charAt(0).toUpperCase()+views[nextIdx].slice(1));
      if(panel)scrollToAnchor(panel);
    }
  },{passive:true});
}

let _kbPanelOpener=null;
function toggleKbShortcuts(){
  let panel=document.getElementById("kbShortcutsPanel");
  if(!panel){
    panel=document.createElement("div");panel.id="kbShortcutsPanel";panel.className="kb-shortcuts-panel";
    panel.setAttribute("role","dialog");
    panel.setAttribute("aria-modal","true");
    panel.setAttribute("aria-labelledby","kbShortcutsTitle");
    const isJa=currentLang==="ja";
    const closeLabel=isJa?"閉じる":"Close";
    panel.innerHTML=`<div class="kb-shortcuts-inner"><div class="kb-shortcuts-header"><h3 id="kbShortcutsTitle">${isJa?"キーボードショートカット":"Keyboard Shortcuts"}</h3><button type="button" class="kb-close" aria-label="${closeLabel}">✕</button></div><div class="kb-shortcuts-body"><div class="kb-group"><div class="kb-title">${isJa?"ナビゲーション":"Navigation"}</div><div class="kb-row"><kbd>1</kbd><span>${isJa?"症状チェッカー":"Symptom Checker"}</span></div><div class="kb-row"><kbd>2</kbd><span>${isJa?"疾患データベース":"Disease Database"}</span></div><div class="kb-row"><kbd>3</kbd><span>${isJa?"AIチャット":"AI Chat"}</span></div><div class="kb-row"><kbd>4</kbd><span>${isJa?"薬品辞書":"Drug Dictionary"}</span></div><div class="kb-row"><kbd>5</kbd><span>${isJa?"鎮静・麻酔":"Anesthesia"}</span></div><div class="kb-row"><kbd>6</kbd><span>${isJa?"緊急対応":"Emergency"}</span></div></div><div class="kb-group"><div class="kb-title">${isJa?"操作":"Actions"}</div><div class="kb-row"><kbd>/</kbd><span>${isJa?"検索にフォーカス":"Focus search"}</span></div><div class="kb-row"><kbd>Esc</kbd><span>${isJa?"パネルを閉じる":"Close panel"}</span></div><div class="kb-row"><kbd>?</kbd><span>${isJa?"このヘルプ":"This help"}</span></div><div class="kb-row"><kbd>←→↑↓</kbd><span>${isJa?"動物種グリッドを移動":"Navigate species grid"}</span></div><div class="kb-row"><kbd>↑↓</kbd><span>${isJa?"疾患・薬品リストを移動 / Enterで開く":"Move through disease/drug list · Enter to open"}</span></div></div></div></div>`;
    document.body.appendChild(panel);
    panel.querySelector(".kb-close").addEventListener("click",()=>_kbPanelClose());
    panel.addEventListener("click",e=>{if(e.target===panel)_kbPanelClose();});
  }
  const willOpen=!panel.classList.contains("visible");
  panel.classList.toggle("visible",willOpen);
  if(willOpen){
    _kbPanelOpener=document.activeElement;
    const closeBtn=panel.querySelector(".kb-close");
    if(closeBtn)setTimeout(()=>closeBtn.focus(),20);
  }else{
    _kbPanelClose();
  }
}
function _kbPanelClose(){
  const panel=document.getElementById("kbShortcutsPanel");
  if(!panel)return;
  panel.classList.remove("visible");
  if(_kbPanelOpener&&typeof _kbPanelOpener.focus==="function"){
    try{_kbPanelOpener.focus();}catch(_){}
    _kbPanelOpener=null;
  }
}

function setupOfflineIndicator(){
  const banner=document.createElement("div");
  banner.className="offline-banner";
  banner.id="offlineBanner";
  banner.textContent=t("offlineBanner");
  document.body.prepend(banner);
  function update(){banner.classList.toggle("visible",!navigator.onLine);}
  window.addEventListener("online",update);
  window.addEventListener("offline",update);
  update();
  const prog=document.createElement("div");
  prog.className="reading-progress";prog.id="readingProgress";
  document.body.appendChild(prog);
}

function resetSpeciesChat(species){
  chatAccumulatedSymptoms=[];
  chatSpecies=species||"";
  const sp=SPECIES.find(s=>s.id===species);
  const spLabel=sp?(currentLang==="ja"?sp.name:sp.nameEn):(species||"dog");
  const hint=currentLang==="ja"?`${spLabel}の症状を入力してください。`:`Please describe ${spLabel} symptoms.`;
  /* Quick symptom buttons per species */
  const quickSymptoms=currentLang==="ja"?{
    dog:["嘔吐している","元気がない","下痢している","咳が出る","足を引きずる","皮膚が痒い","おしりを地面にこすりつける","鼻血が出た","お腹が膨らんで吐こうとしても吐けない","便に白い米粒のようなもの","耳が腫れてぷよぷよしている","食べた後すぐに未消化のまま吐く","乳腺にしこりがある","口の中にできものがある","いびきがひどく呼吸がガーガー鳴る","顔が腫れてじんましんが出た","階段を登らなくなった","散歩中に急に倒れて意識を失った","陰部から膿が出て水をよく飲む","目やにがひどくて目が開かない","チョコレートを食べてしまった","ぶどうを食べてしまった","川や水たまりの水を飲んだ後に発熱","自分のしっぽを追いかけてかじる","急に首を傾けてぐるぐる回る","水を飲むとむせて声がガラガラ","顔の片側が腫れて目の下から膿が出る","肉球の間が赤く腫れて舐め続ける","発熱があり関節を痛がって歩かない"],
    cat:["食べない","吐いた","くしゃみ","目やにが出る","おしっこが出ない","毛が抜ける","ジャンプしなくなった","トイレ以外の場所で粗相する","口をくちゃくちゃさせる","耳の先にかさぶたができて治らない","急に後ろ足が動かなくなった","水を飲む量が増えて痩せてきた","お尻を舐めてばかりいる","水をよく飲みトイレの砂の塊が大きい","かかとをつけてペタペタ歩く","耳の付け根を掻いて黒いカスが出る","爪が伸びすぎて肉球に刺さっている","首の周りにかさぶたがある","後ろ足がふらつき高い所へ飛び乗れない","目の色が変わってきた","喉の下にしこりがある","首を下げたまま歩く"],
    horse:["お腹を痛がっている（疝痛）","前脚をかばって歩く","後ろ足を痛がる","蹄が熱い","毛が長くて換毛しない","食べない","咳が出る","飲み込めず鼻から餌が出てくる","後肢が突っ張って歩き尿が茶色い","皮膚にイボ状のできものがある","目を細めて涙が多い","口から餌をこぼす","背中を触ると痛がる","下痢がひどく元気がない","後ろ足がむくんでいる"],
    rabbit:["糞が小さい","食べない","歯ぎしり","首が傾いている","お腹が張っている","鼻水","あごが濡れている","あごの下が腫れている","便が毛でつながっている","おしっこが白っぽくてドロドロしている","お尻の周りに軟らかい便がつく","お尻が汚れていて臭い","耳の中にかさぶたがある","陰部から血が出る"],
    chinchilla:["よだれが出る","毛が抜ける","食べない","糞が出ない","歯が伸びている","砂浴びしない","耳が赤くて呼吸が速い","毛をかじって短くなっている","目が濡れて顔をこする","耳が垂れて耳から臭い"],
    hamster:["下痢","元気がない","毛が抜ける","目が開かない","お腹が膨れている","食べない","頬袋が膨らんだまま戻らない","腰に黒いイボのようなもの"],
    guinea_pig:["食べない","鼻水","足を引きずる","脱毛","下痢","くしゃみ","関節が腫れる"],
    ferret:["ぐったり","脱毛","下痢","後ろ足がふらつく","嘔吐","食べない","陰部が腫れている","足を伸ばして硬直する","口を前足で掻いてよだれ","便に血が混じる","黒い下痢が出る","お腹を触るとしこりがある"],
    hedgehog:["針が抜ける","フケ","ふらつく","食べない","目が出ている","体重が減った"],
    bird:["羽を膨らませている","食べない","下痢","鼻水","羽が抜ける","くしゃみ","自分で羽を抜く","脚に白いかさぶた","急に飛べなくなって翼が下がっている","発情が続いて産卵が止まらない","お尻から卵が出かかっている"],
    parakeet:["食べない","膨らんでいる","呼吸のたびに音がする","吐き戻しが増えた","そのうが膨らんでいる","お尻でいきんでいる","くちばしが変形している","鼻の色が茶色くなった"],
    parrot:["食べない","自分で羽を抜く","くしゃみ","下痢","元気がない","吐き戻しが増えた"],
    reptile:["食べない","口をあけたまま呼吸","鼻水が出る","脱皮がうまくできない","目が開かない","痩せてきた"],
    tortoise:["食べない","甲羅がやわらかい","鼻水が出る","目が腫れている","いきんでいる","甲羅に傷がある","首を伸ばして呼吸している"],
    snake:["食べない","口の中が赤い","脱皮がうまくできない","口をあけたまま呼吸","ダニがついている","吐き戻しが増えた","脱皮した皮が目に残っている","脱皮した皮が体に残っている"],
    lizard:["食べない","脚が曲がってきた","ふらつく","脱皮がうまくできない","口をあけたまま呼吸","尻尾が細くなってきた","あごが柔らかくてぶよぶよ","後ろ足が震えて歩き方がおかしい"],
    amphibian:["食べない","皮膚が赤い","お腹が膨れている","皮膚に白いもの","元気がない","浮かんだまま沈めない","皮膚が白く濁っている"],
    fish:["体に白い点々","ヒレがボロボロ","体をこすりつける","水面で口をパクパク","お腹が膨れている","泳ぎ方がおかしい"],
    degu:["食べない","よだれが出る","毛が抜ける","尻尾の皮がむけた","下痢","ぐったりしている"],
    sugar_glider:["食べない","自分を噛んでしまう","後ろ足がふらつく","毛が抜ける","下痢","ぐったりしている"],
    exotic_other:["食べない","元気がない","下痢","毛が抜ける"],
  }:{
    dog:["vomiting","lethargic","diarrhea","coughing","limping","itchy skin"],
    cat:["not eating","vomiting","sneezing","eye discharge","can't urinate","hair loss"],
    rabbit:["small feces","not eating","teeth grinding","head tilt","bloated","nasal discharge"],
  };
  const btns=(quickSymptoms[species]||[]).map(s=>
    `<button class="quick-sym-btn" style="display:inline-block;padding:4px 10px;margin:2px;background:var(--gray-50);border:1px solid var(--gray-200);border-radius:12px;font-size:.76rem;cursor:pointer;color:var(--navy);transition:all .15s" data-symptom="${escapeHtml(s)}">${s}</button>`
  ).join("");
  const quickHtml=btns?`<div style="margin-top:6px;font-size:.72rem;color:var(--gray-400)">${currentLang==="ja"?"💬 タップで入力:":"💬 Quick input:"}</div><div class="quick-sym-row" style="margin-top:4px">${btns}</div>`:"";
  ["chatMessages","landingChatMessages"].forEach(id=>{
    const el=document.getElementById(id);
    if(el){
      /* Reset the once-per-session disclaimer flag for the new species. */
      delete el.dataset.disclaimerShown;
      el.innerHTML=`<div class="chat-msg bot">${escapeHtml(hint)}${quickHtml}</div>`;
      el.querySelectorAll(".quick-sym-btn").forEach(btn=>{
        btn.addEventListener("click",function(){
          /* Route to the chat panel the chip actually lives in: both the hero
             (landing) chat and the main chat exist in the DOM at all times, so
             the previous chatInput-first lookup sent landing-panel taps to the
             off-screen main chat and the reply rendered where the user was not
             looking (the landing panel appeared dead). */
          const isLanding=!!this.closest("#landingChatMessages");
          const input=document.getElementById(isLanding?"landingChatInput":"chatInput")
            ||document.getElementById("chatInput")||document.getElementById("landingChatInput");
          const send=document.getElementById(isLanding?"landingChatSend":"chatSend")
            ||document.getElementById("chatSend")||document.getElementById("landingChatSend");
          if(input){input.value=this.dataset.symptom||this.textContent;}
          if(send)send.click();
        });
      });
    }
  });
}

let cachedBreeds=[];
function loadBreeds(species){
  const requestId=++breedRequestId;
  const area=document.getElementById("breedSelectArea");
  const select=document.getElementById("breedSelect");
  if(!select)return;
  select.innerHTML=`<option value="">${t("breedNone")}</option>`;
  currentBreed="";cachedBreeds=[];
  const ecoPanel=document.getElementById("breedEcologyPanel");
  if(ecoPanel)ecoPanel.innerHTML="";
  fetchWithTimeout("/api/breeds/"+species).then(r=>r.json()).then(data=>{
    if(requestId!==breedRequestId||species!==currentSpecies)return;
    if(data.breeds&&data.breeds.length>0){
      cachedBreeds=data.breeds;
      data.breeds.forEach(b=>{select.insertAdjacentHTML("beforeend",`<option value="${escapeHtml(b.id)}">${escapeHtml(b.name_ja)} (${escapeHtml(b.name)})</option>`);});
      area.classList.remove("hidden");
    }else{area.classList.add("hidden");}
  }).catch(()=>{if(requestId===breedRequestId)area.classList.add("hidden");});
  select.onchange=function(){currentBreed=this.value;showBreedEcologyPanel(this.value);};
}
function showBreedEcologyPanel(breedId){
  const panel=document.getElementById("breedEcologyPanel");
  if(!panel)return;
  if(!breedId){panel.innerHTML="";return;}
  const breed=cachedBreeds.find(b=>b.id===breedId);
  const eco=breed&&breed.ecology?breed.ecology:null;
  if(!eco){panel.innerHTML="";return;}
  const bName=currentLang==="ja"?(breed.name_ja||breed.name):breed.name;
  const rows=[];
  if(eco.lifespan)rows.push({icon:"⏱",label:currentLang==="ja"?"平均寿命":"Lifespan",val:`${eco.lifespan.min}–${eco.lifespan.max} ${eco.lifespan.unit==="years"?(currentLang==="ja"?"年":"yrs"):eco.lifespan.unit}`});
  if(eco.weight)rows.push({icon:"⚖️",label:currentLang==="ja"?"体重":"Weight",val:`${eco.weight.min}–${eco.weight.max} ${eco.weight.unit}`});
  if(eco.temperature)rows.push({icon:"🌡",label:currentLang==="ja"?"適正温度":"Temperature",val:`${eco.temperature.min}–${eco.temperature.max}${eco.temperature.unit}`});
  if(eco.humidity)rows.push({icon:"💧",label:currentLang==="ja"?"適正湿度":"Humidity",val:`${eco.humidity.min}–${eco.humidity.max}${eco.humidity.unit}`});
  const diet=currentLang==="ja"?(eco.diet_ja||eco.diet||""):(eco.diet||eco.diet_ja||"");
  const housing=currentLang==="ja"?(eco.housing_ja||eco.housing||""):(eco.housing||eco.housing_ja||"");
  const notes=currentLang==="ja"?(eco.notes_ja||eco.notes||""):(eco.notes||eco.notes_ja||"");
  panel.innerHTML=`<div class="breed-ecology-section" style="margin-top:10px">
    <div class="breed-ecology-header">🐾 ${escapeHtml(bName)} ${currentLang==="ja"?"の生態・飼育環境":"Ecology & Husbandry"}</div>
    <div class="breed-ecology-grid">${rows.map(r=>`<div class="breed-ecology-item"><span class="breed-ecology-icon">${r.icon}</span><span class="breed-ecology-label">${r.label}</span><span class="breed-ecology-val">${r.val}</span></div>`).join("")}</div>
    ${diet?`<div class="breed-ecology-field"><strong>${currentLang==="ja"?"食事":"Diet"}:</strong> ${escapeHtml(diet)}</div>`:""}
    ${housing?`<div class="breed-ecology-field"><strong>${currentLang==="ja"?"飼育環境":"Housing"}:</strong> ${escapeHtml(housing)}</div>`:""}
    ${notes?`<div class="breed-ecology-field"><strong>${currentLang==="ja"?"特記事項":"Notes"}:</strong> ${escapeHtml(notes)}</div>`:""}
  </div>`;
}

function loadSymptoms(species){
  const requestId=++symptomRequestId;
  const list=document.getElementById("symptomList");
  if(list)list.innerHTML='<div class="skeleton skeleton-line" style="margin:12px"></div><div class="skeleton skeleton-line medium" style="margin:12px"></div><div class="skeleton skeleton-line short" style="margin:12px"></div><div class="skeleton skeleton-line" style="margin:12px"></div>';
  fetchWithTimeout(`/api/species/${species}/symptoms`).then(r=>r.json()).then(data=>{
    if(requestId!==symptomRequestId||species!==currentSpecies)return;
    if(data.symptoms&&data.symptoms.length){
      symptomData=data.symptoms;
      renderSymptomList(symptomData);
      return;
    }
    return fetchWithTimeout("/api/health-check/symptoms").then(r=>r.ok?r.json():Promise.reject(new Error("HTTP "+r.status))).then(data=>{
      if(requestId!==symptomRequestId||species!==currentSpecies)return;
      symptomData=data.symptoms||[];
      renderSymptomList(symptomData);
    });
  }).catch(()=>{
    if(requestId!==symptomRequestId)return;
    const sl=document.getElementById("symptomList");if(sl)sl.innerHTML=`<div style="padding:20px;text-align:center;color:var(--gray-500)">${t("loadFailed")}</div>`;
  });
}

function toggleSymptomSort(){symptomSortMode=symptomSortMode==="category"?(currentLang==="ja"?"kana":"az"):"category";renderSymptomList(symptomData);}
function renderSymptomList(symptoms){
  const symptomSearch=document.getElementById("symptomSearch");
  const list=document.getElementById("symptomList");
  if(!list){debugWarn("symptomList element not found");return;}
  const search=(symptomSearch?.value||"").toLowerCase();
  const sortLabel=symptomSortMode==="category"?(currentLang==="ja"?"あいうえお順":"A-Z"):(currentLang==="ja"?"カテゴリ順":"By Category");
  let html=`<button class="symptom-sort-toggle" aria-label="Switch sort mode">${escapeHtml(sortLabel)}</button>`;
  let matchCount=0;
  const mkItem=s=>{const sel=selectedSymptoms.has(s.id);const primary=currentLang==="ja"?(s.name_ja||s.name_en):(s.name_en||s.name_ja);const secondary=currentLang==="ja"?(s.name_en||""):(s.name_ja||"");return`<div class="symptom-item" role="checkbox" aria-checked="${sel}" tabindex="0" data-id="${escapeHtml(s.id)}"><span class="sym-icon" aria-hidden="true">${sel?"\u2713":"+"}</span><span>${escapeHtml(primary)} <span style="color:var(--gray-600)">${escapeHtml(secondary)}</span></span></div>`;};
  const matchSearch=s=>{if(!search)return true;return(s.name_ja||"").toLowerCase().includes(search)||(s.name_en||"").toLowerCase().includes(search)||(s.id||"").toLowerCase().includes(search);};
  if(symptomSortMode==="category"){
    const categories={};
    symptoms.forEach(s=>{const cat=s.category||"other";if(!categories[cat])categories[cat]=[];categories[cat].push(s);});
    const catLabels=t("catLabels");
    for(const[cat,items]of Object.entries(categories)){
      const filtered=items.filter(matchSearch);
      if(!filtered.length)continue;
      matchCount+=filtered.length;
      const hasSelected=filtered.some(s=>selectedSymptoms.has(s.id));
      const selCount=filtered.filter(s=>selectedSymptoms.has(s.id)).length;
      const badge=selCount?` <span class="cat-badge">${selCount}</span>`:"";
      const open=search||hasSelected?"open":"";
      html+=`<details class="symptom-cat-group" ${open}><summary class="symptom-cat" role="heading" aria-level="4">${catLabels[cat]||cat}${badge}<span class="cat-chevron" aria-hidden="true"></span></summary><div class="symptom-cat-items">`;
      for(const s of filtered)html+=mkItem(s);
      html+=`</div></details>`;
    }
  }else{
    const sorted=symptoms.filter(matchSearch).slice().sort((a,b)=>{const an=currentLang==="ja"?(a.name_ja||a.name_en||""):(a.name_en||a.name_ja||"");const bn=currentLang==="ja"?(b.name_ja||b.name_en||""):(b.name_en||b.name_ja||"");return an.localeCompare(bn,currentLang==="ja"?"ja":"en");});
    matchCount=sorted.length;
    for(const s of sorted)html+=mkItem(s);
  }
  if(matchCount===0){
    const noMatch=escapeHtml(t("noMatchingSymptom"));
    const clearLabel=currentLang==="ja"?"検索をクリア":"Clear search";
    const tipText=currentLang==="ja"?"別の言い回し（日本語・英語）でも検索できます":"Try alternate phrasing or switch language";
    const clearAction=search?`<button type="button" class="symptom-search-clear-inline" style="margin-top:8px;padding:6px 14px;background:var(--navy);color:#fff;border:none;border-radius:6px;font-size:.78rem;cursor:pointer">${escapeHtml(clearLabel)}</button>`:"";
    html+=`<div style="padding:20px;text-align:center;color:var(--gray-500);font-size:.84rem">${noMatch}<div style="margin-top:4px;font-size:.76rem;color:var(--gray-400)">${escapeHtml(tipText)}</div>${clearAction}</div>`;
  }
  list.innerHTML=html;
  const sortToggle=list.querySelector(".symptom-sort-toggle");
  if(sortToggle)sortToggle.addEventListener("click",toggleSymptomSort);
  const inlineClear=list.querySelector(".symptom-search-clear-inline");
  if(inlineClear)inlineClear.addEventListener("click",()=>{
    if(symptomSearch){symptomSearch.value="";symptomSearch.dispatchEvent(new Event("input"));symptomSearch.focus();}
  });
  list.onclick=e=>{const item=e.target.closest(".symptom-item");if(item)toggleSymptom(item.dataset.id);};
  list.onkeydown=e=>{const item=e.target.closest(".symptom-item");if(item&&(e.key==="Enter"||e.key===" ")){e.preventDefault();toggleSymptom(item.dataset.id);}};
}

function renderSymptomEmptyState(){
  /* Shown before any species is picked: the symptom list would otherwise be a
     blank card with just a search box, which reads as broken. */
  const list=document.getElementById("symptomList");
  if(!list||currentSpecies)return;
  list.innerHTML=`<div class="symptom-empty-state"><span class="symptom-empty-icon" aria-hidden="true">\u{1F43E}</span><p>${escapeHtml(t("selectSpeciesFirst"))}</p><button type="button" class="symptom-empty-btn">${escapeHtml(t("selectSpeciesFirstBtn"))}</button></div>`;
  const btn=list.querySelector(".symptom-empty-btn");
  if(btn)btn.addEventListener("click",()=>{const s=document.getElementById("speciesSection");if(s)scrollToAnchor(s);});
}

function toggleSymptom(id){const adding=!selectedSymptoms.has(id);if(adding)selectedSymptoms.add(id);else selectedSymptoms.delete(id);haptic(adding?12:6);renderSelectedSymptoms();renderSymptomList(symptomData);if(adding)trackEvent("add_symptom",{species:currentSpecies,symptom:id,total:selectedSymptoms.size});}

function renderSelectedSymptoms(){
  const area=document.getElementById("selectedSymptoms"),btn=document.getElementById("analyzeBtn");
  const disabledHint=currentLang==="ja"?"症状を1つ以上選択してください":"Select at least one symptom";
  if(selectedSymptoms.size===0){area.innerHTML=`<span style="color:var(--gray-500);font-size:.78rem">${t("noSymptomsSelected")}</span>`;btn.disabled=true;btn.setAttribute("aria-disabled","true");btn.setAttribute("title",disabledHint);updateSymptomFloater(0);return;}
  btn.disabled=false;btn.setAttribute("aria-disabled","false");btn.removeAttribute("title");
  const clearLabel=currentLang==="ja"?"全解除":"Clear All";
  const clearAriaLabel=currentLang==="ja"?"選択した症状をすべて解除":"Clear all selected symptoms";
  area.innerHTML=[...selectedSymptoms].map(id=>{const sym=symptomData.find(s=>s.id===id);const label=sym?(currentLang==="ja"?(sym.name_ja||sym.name_en):(sym.name_en||sym.name_ja)):id;const ariaLabel=t("removeLabel").replace("%s%",label);return`<span class="selected-tag">${escapeHtml(label)} <button class="remove" type="button" aria-label="${escapeHtml(ariaLabel)}" data-id="${escapeHtml(id)}">&times;</button></span>`;}).join("")+`<button class="clear-all-btn" type="button" aria-label="${escapeHtml(clearAriaLabel)}">${clearLabel}</button>`;
  area.querySelectorAll(".remove").forEach(b=>b.addEventListener("click",e=>{e.stopPropagation();toggleSymptom(b.dataset.id);}));
  const clearBtn=area.querySelector(".clear-all-btn");
  if(clearBtn)clearBtn.addEventListener("click",()=>{
    const prev=[...selectedSymptoms];
    selectedSymptoms.clear();renderSymptomList(symptomData);renderSelectedSymptoms();
    if(typeof showToast==="function"&&prev.length){
      const msg=currentLang==="ja"?`${prev.length}件の症状を解除しました`:`Cleared ${prev.length} symptom${prev.length>1?"s":""}`;
      const undoLabel=currentLang==="ja"?"元に戻す":"Undo";
      showToast(msg,"info",5000,{label:undoLabel,onClick:()=>{
        prev.forEach(id=>selectedSymptoms.add(id));
        renderSelectedSymptoms();renderSymptomList(symptomData);
      }});
    }
  });
  updateSymptomFloater(selectedSymptoms.size);
}

function updateSymptomFloater(count){
  let floater=document.getElementById("symptomFloater");
  if(count<1){if(floater)floater.classList.remove("visible");return;}
  if(!floater){
    floater=document.createElement("div");floater.id="symptomFloater";floater.className="symptom-floater";
    document.body.appendChild(floater);
    floater.addEventListener("click",()=>{const area=document.getElementById("selectedSymptoms");if(area)area.scrollIntoView({behavior:"smooth",block:"center"});});
  }
  floater.textContent=currentLang==="ja"?`${count}個の症状を選択中`:`${count} symptom${count>1?"s":""} selected`;
  floater.classList.add("visible");
}

function updateCheckerProgress(step){
  const cp=document.getElementById("checkerProgress");if(!cp)return;
  const steps=cp.querySelectorAll(".progress-step");
  const lines=cp.querySelectorAll(".progress-line");
  steps.forEach(s=>{
    const n=parseInt(s.dataset.step,10);
    s.classList.remove("active","completed");
    if(n<step)s.classList.add("completed");
    else if(n===step)s.classList.add("active");
  });
  lines.forEach((l,i)=>{l.classList.toggle("done",i<step-1);});
}

function collectPainScore(){
  const checked=document.querySelector('#painScaleOptions input[name="painScore"]:checked');
  return checked?parseInt(checked.value,10):null;
}
function updatePainScaleVisibility(){
  const section=document.getElementById("painScaleDetails");
  if(section) section.style.display=(currentSpecies==="dog")?"":"none";
}
document.addEventListener("change",e=>{
  if(e.target.matches('#painScaleOptions input[name="painScore"]')){
    const score=parseInt(e.target.value,10);
    const badge=document.getElementById("painScaleBadge");
    const labels=t("painLabels")||["No Pain","Mild","Moderate","Severe","Excruciating"];
    const scoreLabel=t("painScoreLabel")||"Score";
    const colors=["#16a34a","#65a30d","#eab308","#ea580c","#dc2626"];
    if(badge){badge.style.display="inline";badge.textContent=`${scoreLabel} ${score}: ${labels[score]||""}`;badge.style.background=colors[score];}
  }
});

function collectLabValues(){
  const vals={};
  document.querySelectorAll("#labValuesGrid input[data-lab]").forEach(el=>{
    if(el.value.trim()!==""){const v=parseFloat(el.value);if(!isNaN(v))vals[el.dataset.lab]=v;}
  });
  return Object.keys(vals).length>0?vals:null;
}
let _labRangesCache={};
function updateLabRangesForSpecies(species){
  if(_labRangesCache[species]){_applyLabRanges(_labRangesCache[species]);return;}
  fetchWithTimeout(`/api/lab-ranges/${encodeURIComponent(species)}`)
    .then(r=>r.ok?r.json():null)
    .then(data=>{
      if(!data||!data.ranges||species!==currentSpecies)return;
      _labRangesCache[species]=data.ranges;
      _applyLabRanges(data.ranges);
    }).catch(()=>{/* lab ranges optional; fall back to default placeholders */});
}
function _applyLabRanges(ranges){
  document.querySelectorAll("#labValuesGrid input[data-lab]").forEach(el=>{
    const id=el.dataset.lab;
    const r=ranges[id];
    if(!r)return;
    el.dataset.lo=r.low;
    el.dataset.hi=r.high;
    el.placeholder=`${r.low}–${r.high===99?"":r.high}`;
  });
  highlightLabAbnormals();
}
function highlightLabAbnormals(){
  let filled=0,abnormal=0;
  const isJa=currentLang==="ja";
  const highTxt=isJa?"\u57fa\u6e96\u7bc4\u56f2\u3088\u308a\u9ad8\u5024":"above reference range";
  const lowTxt=isJa?"\u57fa\u6e96\u7bc4\u56f2\u3088\u308a\u4f4e\u5024":"below reference range";
  document.querySelectorAll("#labValuesGrid input[data-lab]").forEach(el=>{
    const v=parseFloat(el.value),lo=parseFloat(el.dataset.lo),hi=parseFloat(el.dataset.hi);
    const flag=el.nextElementSibling;
    el.classList.remove("lab-high","lab-low");
    el.removeAttribute("aria-invalid");
    if(flag){
      flag.textContent="";
      // Marker has no accessible name when empty, so it can stay hidden from AT.
      flag.setAttribute("aria-hidden","true");
      flag.removeAttribute("aria-label");
    }
    if(isNaN(v)||el.value.trim()==="")return;
    filled++;
    if(v>hi){
      el.classList.add("lab-high");el.setAttribute("aria-invalid","true");
      if(flag){
        flag.textContent="\u2191";flag.style.color="#e74c3c";
        // Make the marker accessible: name = "above reference range"
        flag.removeAttribute("aria-hidden");
        flag.setAttribute("role","img");
        flag.setAttribute("aria-label",highTxt);
      }
      abnormal++;
    } else if(v<lo){
      el.classList.add("lab-low");el.setAttribute("aria-invalid","true");
      if(flag){
        flag.textContent="\u2193";flag.style.color="#2980b9";
        flag.removeAttribute("aria-hidden");
        flag.setAttribute("role","img");
        flag.setAttribute("aria-label",lowTxt);
      }
      abnormal++;
    }
  });
  const badge=document.getElementById("labSummaryBadge");
  if(!badge)return;
  if(filled>0){
    const filledLabel=currentLang==="ja"?`${filled}\u9805\u76ee\u5165\u529b`:`${filled} entered`;
    const abnLabel=currentLang==="ja"?` / ${abnormal}\u7570\u5e38`:` / ${abnormal} abnormal`;
    badge.style.display="inline";
    badge.textContent=abnormal>0?(filledLabel+abnLabel):filledLabel;
    badge.style.background=abnormal>0?"#e74c3c":"var(--green)";
  }else{
    badge.style.display="none";
    badge.textContent="";
  }
}
function clearLabValues(){
  document.querySelectorAll("#labValuesGrid input[data-lab]").forEach(el=>{el.value="";});
  highlightLabAbnormals();
  renderLabCalculators();
}

/* --- Lab import from image/text --- */
function openLabImportModal(){
  trackEvent("open_lab_import");
  let modal=document.getElementById("labImportModal");
  if(modal){modal.classList.add("open");document.body.style.overflow="hidden";openModalA11y(modal,".dashboard-close");return;}
  const isJa=currentLang==="ja";
  modal=document.createElement("div");
  modal.id="labImportModal";
  modal.className="dashboard-modal";
  modal.setAttribute("role","dialog");
  modal.setAttribute("aria-modal","true");
  modal.setAttribute("aria-labelledby","labImportTitle");
  modal.innerHTML=`<div class="dashboard-backdrop"></div><div class="dashboard-panel" style="max-width:700px"><div class="dashboard-header"><h2 id="labImportTitle">📷 ${isJa?"検査値の取り込み":"Import Lab Values"}</h2><button class="dashboard-close" aria-label="${isJa?"閉じる":"Close"}">✕</button></div><div class="dashboard-body">
    <div class="lab-import-tabs" role="tablist" style="display:flex;gap:6px;border-bottom:2px solid var(--gray-200);margin-bottom:14px">
      <button class="lab-import-tab active" data-tab="image" role="tab" aria-selected="true" style="padding:8px 16px;background:none;border:none;border-bottom:3px solid var(--navy);color:var(--navy);font-weight:700;cursor:pointer">${isJa?"🖼️ 画像":"🖼️ Image"}</button>
      <button class="lab-import-tab" data-tab="text" role="tab" aria-selected="false" style="padding:8px 16px;background:none;border:none;border-bottom:3px solid transparent;color:var(--gray-500);font-weight:600;cursor:pointer">${isJa?"📝 テキスト":"📝 Text"}</button>
    </div>
    <div class="lab-import-content lab-tab-image">
      <div id="labDropZone" style="border:2px dashed var(--gray-300);border-radius:10px;padding:30px;text-align:center;cursor:pointer;transition:all .2s;background:var(--gray-50)">
        <div style="font-size:2rem;margin-bottom:8px">📤</div>
        <div style="font-weight:600;color:var(--navy);margin-bottom:4px">${isJa?"クリックして画像を選択":"Click to choose image"}</div>
        <div style="font-size:.78rem;color:var(--gray-500)">${isJa?"または、ドラッグ&ドロップ／クリップボードから貼り付け (Ctrl+V)":"Or drag-and-drop / paste from clipboard (Ctrl+V)"}</div>
        <div style="font-size:.72rem;color:var(--gray-400);margin-top:6px">${isJa?"PNG/JPEG ≤ 8 MB":"PNG/JPEG ≤ 8 MB"}</div>
      </div>
      <input type="file" id="labImageInput" accept="image/*" capture="environment" style="display:none">
      <div id="labImagePreview" style="display:none;margin-top:14px;text-align:center"></div>
      <div id="labOcrProgress" style="display:none;text-align:center;padding:16px;color:var(--gray-600);font-size:.84rem"><div class="loader" style="display:inline-block;width:20px;height:20px;border:3px solid var(--gray-300);border-top-color:var(--navy);border-radius:50%;animation:spin 1s linear infinite;vertical-align:middle"></div> <span>${isJa?"画像を解析中…":"Analyzing image…"}</span></div>
    </div>
    <div class="lab-import-content lab-tab-text" style="display:none">
      <textarea id="labTextInput" rows="10" placeholder="${isJa?"検査結果テキストをここに貼り付けてください\n例:\nBUN 45 mg/dL\nクレアチニン 3.2 mg/dL\nALT 220 U/L":"Paste lab report text here\nExample:\nBUN 45 mg/dL\nCreatinine 3.2 mg/dL\nALT 220 U/L"}" style="width:100%;padding:10px;border:1.5px solid var(--gray-300);border-radius:6px;font-family:monospace;font-size:.84rem;resize:vertical"></textarea>
      <div style="margin-top:8px;display:flex;justify-content:flex-end"><button id="labTextParseBtn" style="padding:8px 16px;background:var(--navy);color:var(--white);border:none;border-radius:6px;cursor:pointer;font-weight:600">${isJa?"解析する":"Parse"}</button></div>
    </div>
    <div id="labImportResults" style="display:none;margin-top:14px"></div>
  </div></div>`;
  document.body.appendChild(modal);
  // Tab switching
  modal.querySelectorAll(".lab-import-tab").forEach(tab=>{
    tab.addEventListener("click",()=>{
      modal.querySelectorAll(".lab-import-tab").forEach(t=>{t.classList.remove("active");t.style.borderBottomColor="transparent";t.style.color="var(--gray-500)";t.setAttribute("aria-selected","false");});
      tab.classList.add("active");tab.style.borderBottomColor="var(--navy)";tab.style.color="var(--navy)";tab.setAttribute("aria-selected","true");
      modal.querySelector(".lab-tab-image").style.display=tab.dataset.tab==="image"?"block":"none";
      modal.querySelector(".lab-tab-text").style.display=tab.dataset.tab==="text"?"block":"none";
    });
  });
  // Close handlers
  modal.querySelector(".dashboard-close").addEventListener("click",closeLabImportModal);
  modal.querySelector(".dashboard-backdrop").addEventListener("click",closeLabImportModal);
  document.addEventListener("keydown",e=>{if(e.key==="Escape"&&modal.classList.contains("open"))closeLabImportModal();});
  // Image upload
  const dropZone=modal.querySelector("#labDropZone");
  const fileInput=modal.querySelector("#labImageInput");
  dropZone.addEventListener("click",()=>fileInput.click());
  fileInput.addEventListener("change",e=>{if(e.target.files[0])_handleLabImageFile(e.target.files[0]);});
  dropZone.addEventListener("dragover",e=>{e.preventDefault();dropZone.style.borderColor="var(--navy)";dropZone.style.background="rgba(26,48,104,.05)";});
  dropZone.addEventListener("dragleave",()=>{dropZone.style.borderColor="var(--gray-300)";dropZone.style.background="var(--gray-50)";});
  dropZone.addEventListener("drop",e=>{
    e.preventDefault();dropZone.style.borderColor="var(--gray-300)";dropZone.style.background="var(--gray-50)";
    const f=e.dataTransfer.files[0];if(f&&f.type.startsWith("image/"))_handleLabImageFile(f);
  });
  // Paste from clipboard
  modal.addEventListener("paste",e=>{
    const items=e.clipboardData.items;
    for(const item of items){
      if(item.type.startsWith("image/")){
        const file=item.getAsFile();
        if(file)_handleLabImageFile(file);
        break;
      }
    }
  });
  // Text parse
  modal.querySelector("#labTextParseBtn").addEventListener("click",()=>{
    const txt=modal.querySelector("#labTextInput").value.trim();
    if(!txt)return;
    _parseLabText(txt);
  });
  modal.classList.add("open");
  document.body.style.overflow="hidden";
  openModalA11y(modal,".dashboard-close");
}

function closeLabImportModal(){
  const modal=document.getElementById("labImportModal");
  if(modal)modal.classList.remove("open");
  document.body.style.overflow="";
  closeModalA11y(modal);
}

function _handleLabImageFile(file){
  if(file.size>8*1024*1024){showToast(currentLang==="ja"?"画像が大きすぎます（8MB以下）":"Image too large (max 8MB)","error");return;}
  const preview=document.getElementById("labImagePreview");
  const progress=document.getElementById("labOcrProgress");
  const results=document.getElementById("labImportResults");
  results.style.display="none";
  // Show preview
  const reader=new FileReader();
  reader.onload=e=>{
    preview.style.display="block";
    preview.innerHTML=`<img src="${e.target.result}" alt="${currentLang==="ja"?"検査結果プレビュー":"Lab preview"}" style="max-width:100%;max-height:200px;border:1px solid var(--gray-300);border-radius:6px">`;
  };
  reader.readAsDataURL(file);
  // Upload + OCR
  progress.style.display="block";
  const fd=new FormData();
  fd.append("image",file);
  fetchWithTimeout("/api/lab-ocr/image",{method:"POST",body:fd},60000)
    .then(r=>r.json())
    .then(data=>{
      progress.style.display="none";
      if(data.error){
        showToast((currentLang==="ja"?"OCR失敗: ":"OCR failed: ")+(data.error||""),"error");
        if(data.fallback)showToast(currentLang==="ja"?"📝 テキストタブに切り替えて手入力もできます":"📝 Try Text tab for manual input","info");
        return;
      }
      _renderExtractedLabs(data.labs||{},data.ocr_text||"");
    })
    .catch(err=>{
      progress.style.display="none";
      showToast((currentLang==="ja"?"取り込み失敗: ":"Failed: ")+err.message,"error");
    });
}

function _parseLabText(text){
  const results=document.getElementById("labImportResults");
  results.style.display="none";
  fetchWithTimeout("/api/lab-ocr/text",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text})},30000)
    .then(r=>r.json())
    .then(data=>{
      if(data.error){showToast((currentLang==="ja"?"解析失敗: ":"Parse failed: ")+data.error,"error");return;}
      _renderExtractedLabs(data.labs||{},text);
    })
    .catch(err=>{showToast((currentLang==="ja"?"解析失敗: ":"Failed: ")+err.message,"error");});
}

function _renderExtractedLabs(labs,sourceText){
  const container=document.getElementById("labImportResults");
  const isJa=currentLang==="ja";
  const keys=Object.keys(labs);
  if(!keys.length){
    container.style.display="block";
    container.innerHTML=`<div style="padding:14px;background:#fef3c7;border-left:3px solid #f59e0b;border-radius:6px;color:#78350f;font-size:.86rem">${isJa?"検査値を検出できませんでした。テキストの一部を直接入力してください。":"No lab values detected. Try entering values directly."}</div>`;
    return;
  }
  let html=`<div style="padding:10px;background:rgba(18,129,60,.06);border-left:3px solid var(--green);border-radius:6px;margin-bottom:10px;font-size:.84rem"><strong style="color:var(--green)">${keys.length}${isJa?"件の検査値を検出":" lab values detected"}</strong> — ${isJa?"確認して取り込みボタンをクリック":"review and click Apply"}</div>`;
  html+=`<div style="max-height:280px;overflow-y:auto;border:1px solid var(--gray-200);border-radius:6px">`;
  html+=`<table style="width:100%;border-collapse:collapse;font-size:.84rem"><thead><tr style="background:var(--gray-100)"><th style="padding:6px 8px;text-align:left;border-bottom:1px solid var(--gray-200)">${isJa?"検査":"Lab"}</th><th style="padding:6px 8px;text-align:right;border-bottom:1px solid var(--gray-200)">${isJa?"値":"Value"}</th><th style="padding:6px 8px;text-align:left;border-bottom:1px solid var(--gray-200)">${isJa?"単位":"Unit"}</th><th style="padding:6px 8px;text-align:center;border-bottom:1px solid var(--gray-200)"><input type="checkbox" id="labImportAll" checked aria-label="${isJa?"全選択":"Select all"}"></th></tr></thead><tbody>`;
  for(const[k,v]of Object.entries(labs)){
    const input=document.querySelector(`input[data-lab="${k}"]`);
    const label=input?(input.closest(".lab-group")?.querySelector("label")?.textContent||k):k;
    html+=`<tr><td style="padding:6px 8px;border-bottom:1px solid var(--gray-100);font-weight:600">${escapeHtml(label.replace(/\s+/g," ").trim())}</td><td style="padding:6px 8px;text-align:right;border-bottom:1px solid var(--gray-100);font-family:monospace"><input type="number" step="any" value="${v.value}" data-lab-import="${escapeHtml(k)}" style="width:80px;padding:3px 6px;border:1px solid var(--gray-300);border-radius:4px;text-align:right;font-family:monospace"></td><td style="padding:6px 8px;border-bottom:1px solid var(--gray-100);color:var(--gray-500);font-size:.78rem">${escapeHtml(v.unit||"")}</td><td style="padding:6px 8px;text-align:center;border-bottom:1px solid var(--gray-100)"><input type="checkbox" class="lab-import-cb" data-lab-key="${escapeHtml(k)}" checked></td></tr>`;
  }
  html+=`</tbody></table></div>`;
  html+=`<div style="margin-top:12px;display:flex;justify-content:space-between;gap:8px"><button id="labImportApplyBtn" style="padding:8px 18px;background:var(--green);color:var(--white);border:none;border-radius:6px;cursor:pointer;font-weight:700">${isJa?"✓ 選択した値を取込":"✓ Apply Selected"}</button><button id="labImportCancelBtn" style="padding:8px 18px;background:var(--white);color:var(--gray-600);border:1px solid var(--gray-300);border-radius:6px;cursor:pointer">${isJa?"キャンセル":"Cancel"}</button></div>`;
  container.style.display="block";
  container.innerHTML=html;
  // Select-all toggle
  const selAll=container.querySelector("#labImportAll");
  selAll.addEventListener("change",e=>{container.querySelectorAll(".lab-import-cb").forEach(cb=>{cb.checked=e.target.checked;});});
  // Apply button
  container.querySelector("#labImportApplyBtn").addEventListener("click",()=>{
    let applied=0;
    container.querySelectorAll(".lab-import-cb:checked").forEach(cb=>{
      const k=cb.dataset.labKey;
      const valInput=container.querySelector(`input[data-lab-import="${k}"]`);
      const target=document.querySelector(`input[data-lab="${k}"]`);
      if(target&&valInput){
        target.value=valInput.value;
        applied++;
      }
    });
    highlightLabAbnormals();
    renderLabCalculators();
    closeLabImportModal();
    if(applied>0){
      showToast((currentLang==="ja"?"✓ ":"✓ ")+applied+(currentLang==="ja"?"件の検査値を取り込みました":" lab values imported"),"success");
      // Open lab section if collapsed
      const labDetails=document.getElementById("labDetails");
      if(labDetails)labDetails.open=true;
      trackEvent("lab_import_applied",{count:applied});
    }
  });
  container.querySelector("#labImportCancelBtn").addEventListener("click",closeLabImportModal);
}
document.addEventListener("input",e=>{if(e.target.matches("#labValuesGrid input")){highlightLabAbnormals();renderLabCalculators();}});

/* --- Clinical lab calculators (derived values from entered labs) --- */
function _getLabFloat(id){
  const el=document.getElementById(id);
  if(!el||!el.value.trim())return null;
  const v=parseFloat(el.value);
  return isNaN(v)?null:v;
}

function renderLabCalculators(){
  const container=document.getElementById("labCalculators");
  if(!container)return;
  const calcs=[];
  /* 1. Anion Gap = (Na + K) - (Cl + HCO3); normal dog 12-24, cat 13-27 */
  const na=_getLabFloat("lab-sodium"),k=_getLabFloat("lab-potassium"),cl=_getLabFloat("lab-chloride"),hco3=_getLabFloat("lab-hco3");
  if(na!==null&&k!==null&&cl!==null&&hco3!==null){
    const ag=(na+k)-(cl+hco3);
    const high=ag>24;
    const interp=high?(currentLang==="ja"?"高アニオンギャップ — DKA/乳酸/中毒/尿毒症":"High AG — DKA/lactic/toxin/uremia"):(currentLang==="ja"?"正常":"Normal");
    calcs.push({name:currentLang==="ja"?"アニオンギャップ":"Anion Gap",value:ag.toFixed(1),unit:"mEq/L",interp,high});
  }
  /* 2. Corrected Calcium for albumin (dog): Cor_Ca = Ca - Alb + 3.5 */
  const ca=_getLabFloat("lab-calcium"),alb=_getLabFloat("lab-albumin");
  if(ca!==null&&alb!==null){
    const corrected=ca-alb+3.5;
    const lo=8.5,hi=11.5;
    const flag=corrected>hi?"high":(corrected<lo?"low":"");
    const interp=flag==="high"?(currentLang==="ja"?"アルブミン補正で高Ca（リンパ腫/上皮小体機能亢進/ビタミンD中毒）":"Albumin-corrected hypercalcemia (lymphoma/hyperparathyroid/Vit D)"):
                 flag==="low"?(currentLang==="ja"?"補正後も低Ca（PLE/腎不全/低Mg）":"Corrected hypocalcemia (PLE/renal/hypoMg)"):
                 (currentLang==="ja"?"正常":"Normal");
    calcs.push({name:currentLang==="ja"?"アルブミン補正Ca":"Albumin-corrected Ca",value:corrected.toFixed(2),unit:"mg/dL",interp,high:flag==="high",low:flag==="low"});
  }
  /* 3. BUN:Creatinine ratio (>20 → prerenal/GI bleed; <10 → liver/protein loss) */
  const bun=_getLabFloat("lab-bun"),cre=_getLabFloat("lab-creatinine");
  if(bun!==null&&cre!==null&&cre>0){
    const ratio=bun/cre;
    const interp=ratio>20?(currentLang==="ja"?"高比 — 脱水/前腎性/消化管出血":"High ratio — dehydration/prerenal/GI bleed"):
                 ratio<10?(currentLang==="ja"?"低比 — 肝不全/タンパク漏出":"Low ratio — liver failure/protein-losing"):
                 (currentLang==="ja"?"正常範囲":"Normal range");
    calcs.push({name:currentLang==="ja"?"BUN:Cre 比":"BUN:Cre Ratio",value:ratio.toFixed(1),unit:"",interp,high:ratio>20,low:ratio<10});
  }
  /* 4. ALT:ALP ratio (>2 hepatocellular; <1 cholestatic) */
  const alt=_getLabFloat("lab-alt"),alp=_getLabFloat("lab-alp");
  if(alt!==null&&alp!==null&&alp>0){
    const r=alt/alp;
    const interp=r>2?(currentLang==="ja"?"肝細胞障害優位":"Hepatocellular predominant"):
                 r<1?(currentLang==="ja"?"胆汁うっ滞優位":"Cholestatic predominant"):
                 (currentLang==="ja"?"混合":"Mixed");
    calcs.push({name:"ALT:ALP",value:r.toFixed(2),unit:"",interp});
  }
  /* 5. Na:K ratio (<27 → Addisonian; 27-32 → suspicious; >32 → normal) */
  if(na!==null&&k!==null&&k>0){
    const r=na/k;
    const interp=r<27?(currentLang==="ja"?"アジソン病疑い (<27)":"Addisonian suspicion (<27)"):
                 r<32?(currentLang==="ja"?"要精査 (27-32)":"Borderline (27-32)"):
                 (currentLang==="ja"?"正常":"Normal");
    calcs.push({name:currentLang==="ja"?"Na:K 比":"Na:K Ratio",value:r.toFixed(1),unit:"",interp,low:r<27});
  }
  /* 6. Calcium × Phosphorus product (>70 → soft-tissue mineralization risk) */
  const ph=_getLabFloat("lab-phosphorus");
  if(ca!==null&&ph!==null){
    const prod=ca*ph;
    const high=prod>70;
    const interp=high?(currentLang==="ja"?"Ca×P > 70 軟部組織石灰化リスク":"Ca×P > 70 mineralization risk"):
                 (currentLang==="ja"?"正常":"Normal");
    calcs.push({name:"Ca × P",value:prod.toFixed(1),unit:"",interp,high});
  }
  /* Render */
  if(!calcs.length){
    container.innerHTML=`<div style="font-size:.72rem;color:var(--gray-500);font-style:italic">${currentLang==="ja"?"💡 検査値を入力すると自動計算（アニオンギャップ・補正Ca・BUN:Cre比・Na:K比・Ca×P 等）":"💡 Enter labs above to auto-compute (Anion Gap, corrected Ca, BUN:Cre, Na:K, Ca×P, etc.)"}</div>`;
    return;
  }
  const header=`<div style="font-size:.78rem;font-weight:700;color:var(--navy);margin-bottom:6px">${currentLang==="ja"?"📐 自動計算":"📐 Auto Calculations"}</div>`;
  const items=calcs.map(c=>{
    const color=c.high?"#e74c3c":c.low?"#2980b9":"var(--gray-700)";
    const arrow=c.high?"↑":c.low?"↓":"";
    return`<div class="lab-calc-row" style="display:flex;justify-content:space-between;align-items:center;padding:4px 0;border-bottom:1px dashed var(--gray-200);font-size:.76rem"><span style="font-weight:600">${escapeHtml(c.name)}</span><span style="color:${color};font-weight:700">${escapeHtml(c.value)} ${escapeHtml(c.unit)} ${arrow}</span><span style="color:var(--gray-600);font-size:.72rem;flex:1;text-align:right;margin-left:8px">${escapeHtml(c.interp)}</span></div>`;
  }).join("");
  container.innerHTML=header+items;
}


function buildFieldFallback(label,name){
  if(currentLang==="ja")return `${name}の${label}に関する詳細情報は現在準備中です。`;
  return `Detailed ${label.toLowerCase()} information for ${name} is being prepared.`;
}


function escapeHtml(value){
  return String(value??"").replace(/[&<>"']/g,ch=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[ch]));
}

/* Turn a raw snake_case test id (e.g. "abdominal_ultrasound", "fpl_test") into
   a readable label. Leaves entries that already contain spaces or CJK text
   (already-translated names) untouched, and keeps common abbreviations upper. */
const _TEST_ABBR=new Set(["cbc","pcr","mri","ct","ecg","ekg","crp","bun","alt","alp","ggt","sdma","usg","fpl","cpl","pcv","wbc","plt","t4","fpli","cpli","snap","ofa","csf","fna","tli","ck","ldh","ast","ph"]);
function humanizeTestId(tid){
  if(typeof tid!=="string"||!tid)return tid;
  if(/\s/.test(tid)||/[　-鿿＀-￯]/.test(tid))return tid;
  if(tid.indexOf("_")<0)return _TEST_ABBR.has(tid.toLowerCase())?tid.toUpperCase():tid;
  return tid.split("_").map(p=>_TEST_ABBR.has(p.toLowerCase())?p.toUpperCase():(p.charAt(0).toUpperCase()+p.slice(1))).join(" ");
}

/* --- Modal focus management (a11y) ---
   Saves the trigger element on open so focus can be restored on close,
   moves keyboard focus into the modal, and installs a Tab-cycle trap so
   focus cannot escape into background content. */
const _modalLastFocus=new WeakMap();
const _modalTrapHandlers=new WeakMap();
const _FOCUSABLE_SEL='button:not([disabled]),[href],input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';
function _modalFocusables(modal){
  return Array.from(modal.querySelectorAll(_FOCUSABLE_SEL))
    .filter(el=>el.offsetParent!==null||el.getClientRects().length>0);
}
function openModalA11y(modal,initialFocusSel){
  if(!modal)return;
  const prev=document.activeElement;
  if(prev&&prev!==document.body)_modalLastFocus.set(modal,prev);
  // Defer to allow display:flex / classList transition to apply.
  requestAnimationFrame(()=>{
    let target=null;
    if(initialFocusSel)target=modal.querySelector(initialFocusSel);
    if(!target)target=modal.querySelector(".dashboard-close,[autofocus]")
      ||modal.querySelector(_FOCUSABLE_SEL);
    if(target&&typeof target.focus==="function"){try{target.focus({preventScroll:true});}catch(_){target.focus();}}
  });
  // Tab/Shift+Tab cycling trap. One handler per modal — removed on close.
  if(!_modalTrapHandlers.has(modal)){
    const handler=function(e){
      if(e.key!=="Tab")return;
      if(!modal.classList.contains("open"))return;
      const items=_modalFocusables(modal);
      if(!items.length){e.preventDefault();return;}
      const first=items[0],last=items[items.length-1];
      const active=document.activeElement;
      if(e.shiftKey){
        if(active===first||!modal.contains(active)){e.preventDefault();last.focus();}
      }else{
        if(active===last||!modal.contains(active)){e.preventDefault();first.focus();}
      }
    };
    _modalTrapHandlers.set(modal,handler);
    modal.addEventListener("keydown",handler);
  }
}
function closeModalA11y(modal){
  if(!modal)return;
  const prev=_modalLastFocus.get(modal);
  _modalLastFocus.delete(modal);
  if(prev&&typeof prev.focus==="function"&&document.body.contains(prev)){
    try{prev.focus({preventScroll:true});}catch(_){prev.focus();}
  }
}

/* Product page URLs on caninevet.jp — mirrors api/data/sponsor_adjuncts.PRODUCT_URLS
   (consistency pinned by tests/test_ecvn_pr_label.py). Tapping a product name
   in the sponsor block lands directly on its own product page. */
const ECVN_PRODUCT_URLS={
  "For Joint":"https://www.caninevet.jp/canine%E3%82%B5%E3%83%97%E3%83%AA%E3%83%A1%E3%83%B3%E3%83%88/for-joint/",
  "For Antioxidant":"https://www.caninevet.jp/canine%E3%82%B5%E3%83%97%E3%83%AA%E3%83%A1%E3%83%B3%E3%83%88/for-antioxidant-asta-melon-vitamine-cysteine/",
  "MSM+アミノコンプリート":"https://www.caninevet.jp/canine%E3%82%B5%E3%83%97%E3%83%AA%E3%83%A1%E3%83%B3%E3%83%88/msm-%E3%82%A2%E3%83%9F%E3%83%8E%E3%82%B3%E3%83%B3%E3%83%97%E3%83%AA%E3%83%BC%E3%83%88/",
  "NMNミトコンドリアアシスト":"https://www.caninevet.jp/canine%E3%82%B5%E3%83%97%E3%83%AA%E3%83%A1%E3%83%B3%E3%83%88/nmn-%E3%83%9F%E3%83%88%E3%82%B3%E3%83%B3%E3%83%89%E3%83%AA%E3%82%A2%E3%82%A2%E3%82%B7%E3%82%B9%E3%83%88/",
  "CPパウダー":"https://www.caninevet.jp/canine%E3%82%B5%E3%83%97%E3%83%AA%E3%83%A1%E3%83%B3%E3%83%88/prebiotics-probiotocs-%E3%82%B5%E3%82%A4%E3%83%AA%E3%82%A6%E3%83%A0/",
  "Relax & CBD":"https://www.caninevet.jp/canine%E3%82%B5%E3%83%97%E3%83%AA%E3%83%A1%E3%83%B3%E3%83%88/canine-vet-relax-cbd/",
  "Protain":"https://www.caninevet.jp/canine%E3%82%B5%E3%83%97%E3%83%AA%E3%83%A1%E3%83%B3%E3%83%88/canine-vet-protain/",
  "Booster & Relax":"https://www.caninevet.jp/canine%E3%82%B5%E3%83%97%E3%83%AA%E3%83%A1%E3%83%B3%E3%83%88/canine-vet-booster-relax/",
  "カミデミルク":"https://www.caninevet.jp/canine%E3%82%B5%E3%83%97%E3%83%AA%E3%83%A1%E3%83%B3%E3%83%88/%E3%82%AB%E3%83%9F%E3%83%87%E3%83%9F%E3%83%AB%E3%82%AF-1kg/"
};
function renderTreatmentWithAdjunct(text){
  const raw=String(text??"");
  const marker="[ECVN:Block]";
  const idx=raw.indexOf(marker);
  if(idx===-1) return escapeHtml(raw);
  const main=raw.slice(0,idx).replace(/\s+$/,"");
  let adjunct=raw.slice(idx+marker.length).replace(/^\s+/,"");
  // Drop the data-side header line (【…】 / […]) — the UI supplies its own PR label.
  adjunct=adjunct.replace(/^\s*[【\[][^\n]*\n?/,"").replace(/^\s+/,"");
  let adjHtml=escapeHtml(adjunct).replace(
    /caninevet\.jp/g,
    '<a href="https://www.caninevet.jp/" target="_blank" rel="sponsored noopener noreferrer">caninevet.jp</a>'
  );
  /* Linkify each product name to its caninevet.jp product page (longest name
     first so e.g. "Booster & Relax" is never split by a shorter key). */
  const _pnames=Object.keys(ECVN_PRODUCT_URLS).sort((a,b)=>b.length-a.length);
  for(const pn of _pnames){
    const esc=escapeHtml(pn);
    if(adjHtml.indexOf(esc)===-1)continue;
    adjHtml=adjHtml.split(esc).join(`<a href="${ECVN_PRODUCT_URLS[pn]}" target="_blank" rel="sponsored noopener noreferrer">${esc}</a>`);
  }
  const mainHtml=main?escapeHtml(main):"";
  const en=(typeof currentLang!=="undefined"&&currentLang==="en");
  const labelTxt=en?"PR · Sponsored (adjunct options)":"PR・自社製品（補助療法オプション）";
  const disclaimer=en
    ?"The following is a manufacturer's product promotion, not standard evidence-based treatment."
    :"以下は自社製品の紹介（広告）です。標準治療・エビデンスに基づく治療ではありません。";
  const aria=en?"Sponsored product information (advertisement)":"自社製品の広告（PR）";
  const vendorLink='<a href="https://www.caninevet.jp/" target="_blank" rel="sponsored noopener noreferrer">Equine &amp; Canine Vet Nutrition</a>';
  /* Collapsed by default (<details>): the sponsor note must never compete
     with the treatment protocol or clutter search/reading flows — one tap on
     the compact PR summary expands it, and each product links to its page. */
  return `${mainHtml}<details class="ecvn-adjunct-block" role="complementary" aria-label="${aria}">`
    +`<summary class="ecvn-adjunct-label"><span class="ecvn-pr-badge">PR</span>${escapeHtml(labelTxt)}</summary>`
    +`<div class="ecvn-adjunct-disclaimer">${escapeHtml(disclaimer)} · ${vendorLink}</div>`
    +`<div class="ecvn-adjunct-body">${adjHtml}</div></details>`;
}

// Cache of fetched drug-disease results keyed by `${species}::${diseaseName}::${lang}`
const _diseaseDrugCache=new Map();
function _drugDiseaseCacheKey(species,diseaseName){return `${species||""}::${diseaseName||""}::${currentLang||""}`;}

function buildTreatmentDrugsPlaceholder(species,diseaseName){
  if(!species||!diseaseName) return "";
  const key=_drugDiseaseCacheKey(species,diseaseName);
  const cached=_diseaseDrugCache.get(key);
  const heading=currentLang==="ja"?"治療に関連する薬品":"Related Drugs";
  if(cached){
    if(!cached.length){
      return `<div class="treatment-drugs-section" data-rendered="1"><div class="treatment-drugs-heading">${heading}</div><div class="treatment-drugs-empty">${currentLang==="ja"?"該当薬品なし":"No drug links found"}</div></div>`;
    }
    return _renderTreatmentDrugsList(cached,heading);
  }
  // Async loading placeholder; will be hydrated by hydrateTreatmentDrugs()
  const encSp=escapeHtml(species);
  const encName=escapeHtml(diseaseName);
  return `<div class="treatment-drugs-section" data-treatment-drugs="1" data-species="${encSp}" data-disease="${encName}" data-rendered="0"><div class="treatment-drugs-heading">${heading}</div><div class="treatment-drugs-loading">${currentLang==="ja"?"読み込み中…":"Loading…"}</div></div>`;
}

function _renderTreatmentDrugsList(drugs,heading){
  const items=drugs.slice(0,15).map(d=>{
    const label=currentLang==="ja"?(d.name_ja||d.name||""):(d.name||d.name_ja||"");
    const cat=d.category||"";
    return `<a class="treatment-drug-chip" href="#drugs" data-drug="${escapeHtml(d.name_ja||d.name||"")}"><span class="treatment-drug-name">${escapeHtml(label)}</span>${cat?`<span class="treatment-drug-cat">${escapeHtml(cat)}</span>`:""}</a>`;
  }).join("");
  /* Polypharmacy safety pivot: a disease's treatment routinely stacks
     several of these drugs — one tap loads the set into the interaction
     checker instead of retyping each name (names resolve server-side). */
  let ixBtn="";
  if(drugs.length>=2){
    const names=drugs.slice(0,10).map(d=>d.name_ja||d.name||"").filter(Boolean);
    if(names.length>=2){
      const label=currentLang==="ja"
        ?`⚠️ この治療薬セットで相互作用チェック（${names.length}剤）`
        :`⚠️ Check interactions across these ${names.length} drugs`;
      ixBtn=`<button type="button" class="treatment-drugs-ix-check" data-drugs="${escapeHtml(names.join("||"))}">${label}</button>`;
    }
  }
  return `<div class="treatment-drugs-section" data-rendered="1"><div class="treatment-drugs-heading">${heading}</div><div class="treatment-drugs-list">${items}</div>${ixBtn}</div>`;
}

/* Load a whole drug-name set into the interaction checker (drugs tab),
   open the accordion, land on it, and auto-run the pairwise check.
   Used by the disease-view "この治療薬セットで相互作用チェック" pivot. */
function runInteractionCheckWithDrugs(namesJoined){
  const names=(namesJoined||"").split("||").map(s=>s.trim()).filter(Boolean);
  if(names.length<2)return;
  _pushNavHistory(currentView,"drugs","");
  switchView("drugs");
  const input=document.getElementById("interactionDrugIds");
  const acc=document.querySelector("details.interaction-checker");
  if(!input)return;
  input.value=names.join(", ");
  if(acc)acc.open=true;
  scrollToAnchor(acc||input);
  trackEvent("interaction_check_from_disease",{count:names.length});
  runInteractionCheck();
}

// --- Reverse direction: drug → diseases (rendered in drug detail panel) ---
const _drugDiseasesCache=new Map();
function _drugDiseasesCacheKey(drugId,species){return `${drugId}::${species||"all"}::${currentLang||""}`;}

function buildDrugDiseasesPlaceholder(drugId){
  if(!drugId) return "";
  const headingJa="この薬品を使う疾患";
  const headingEn="Diseases Treated";
  const heading=currentLang==="ja"?headingJa:headingEn;
  const key=_drugDiseasesCacheKey(drugId,"");
  const cached=_drugDiseasesCache.get(key);
  if(cached!==undefined){
    return _renderDrugDiseasesList(cached,heading,drugId);
  }
  return `<div class="drug-diseases-section" data-drug-diseases="1" data-drug-id="${escapeHtml(drugId)}" data-rendered="0"><div class="drug-diseases-heading">${heading}</div><div class="drug-diseases-loading">${currentLang==="ja"?"読み込み中…":"Loading…"}</div></div>`;
}

function _renderDrugDiseasesList(diseases,heading,drugId){
  if(!diseases||!diseases.length){
    return `<div class="drug-diseases-section" data-rendered="1"><div class="drug-diseases-heading">${heading}</div><div class="drug-diseases-empty">${currentLang==="ja"?"該当疾患なし":"No diseases found"}</div></div>`;
  }
  // Group by species for readability
  const bySpecies=new Map();
  diseases.forEach(d=>{const s=d.species||"";if(!bySpecies.has(s))bySpecies.set(s,[]);bySpecies.get(s).push(d);});
  const urgencyColor={emergency:"badge-emergency",high:"badge-high",urgent:"badge-high",moderate:"badge-moderate",normal:"badge-normal"};
  const groups=[...bySpecies.entries()].map(([sp,list])=>{
    const spObj=SPECIES.find(x=>x.id===sp);
    const spLabel=spObj?(currentLang==="ja"?spObj.name:spObj.nameEn):sp;
    const chips=list.slice(0,12).map(d=>{
      const label=currentLang==="ja"?(d.name_ja||d.name||""):(d.name||d.name_ja||"");
      const urg=d.urgency||"";
      const badge=urg?`<span class="drug-disease-urgency ${urgencyColor[urg]||""}">${escapeHtml(urg)}</span>`:"";
      return `<a class="drug-disease-chip" href="#database" data-disease="${escapeHtml(label)}" data-species="${escapeHtml(sp)}">${escapeHtml(label)}${badge}</a>`;
    }).join("");
    const more=list.length>12?`<span class="drug-disease-more">+${list.length-12}</span>`:"";
    return `<div class="drug-disease-group"><div class="drug-disease-species-label">${escapeHtml(spLabel)} <span class="drug-disease-count">(${list.length})</span></div><div class="drug-disease-chips">${chips}${more}</div></div>`;
  }).join("");
  return `<div class="drug-diseases-section" data-rendered="1"><div class="drug-diseases-heading">${heading} <span class="drug-disease-total">${diseases.length}</span></div>${groups}</div>`;
}

function hydrateDrugDiseases(container){
  const root=container||document;
  const placeholders=root.querySelectorAll('[data-drug-diseases="1"][data-rendered="0"]');
  placeholders.forEach(ph=>{
    const drugId=ph.getAttribute("data-drug-id")||"";
    if(!drugId)return;
    ph.setAttribute("data-rendered","loading");
    const heading=currentLang==="ja"?"この薬品を使う疾患":"Diseases Treated";
    fetchWithTimeout(`/api/drugs/${encodeURIComponent(drugId)}/diseases?limit=80`)
      .then(r=>r.ok?r.json():null)
      .then(data=>{
        const diseases=(data&&Array.isArray(data.diseases))?data.diseases:[];
        _drugDiseasesCache.set(_drugDiseasesCacheKey(drugId,""),diseases);
        const html=_renderDrugDiseasesList(diseases,heading,drugId);
        const wrap=document.createElement("div");
        wrap.innerHTML=html;
        const newNode=wrap.firstElementChild;
        /* Clicks are handled by the delegated .drug-disease-chip handler in
           _attachDbItemHandlers (openDiseaseAcrossSpecies), which also covers the
           cache-rendered path and waits for a cross-species list load instead of
           racing it. No per-node listeners here — they would double-fire. */
        if(newNode&&ph.parentNode)ph.parentNode.replaceChild(newNode,ph);
      })
      .catch(()=>{
        ph.setAttribute("data-rendered","error");
        ph.innerHTML=`<div class="drug-diseases-heading">${heading}</div><div class="drug-diseases-empty">${currentLang==="ja"?"取得に失敗しました":"Failed to load"}</div>`;
      });
  });
}

function hydrateTreatmentDrugs(container){
  // Find unhydrated placeholders within the container and fetch their drug lists
  const root=container||document;
  const placeholders=root.querySelectorAll('[data-treatment-drugs="1"][data-rendered="0"]');
  placeholders.forEach(ph=>{
    const species=ph.getAttribute("data-species")||"";
    const disease=ph.getAttribute("data-disease")||"";
    if(!species||!disease)return;
    const key=_drugDiseaseCacheKey(species,disease);
    // Mark in-flight to avoid duplicate fetches
    ph.setAttribute("data-rendered","loading");
    const params=new URLSearchParams({species,name:disease,lang:currentLang||""});
    fetchWithTimeout("/api/drugs/for-disease?"+params.toString())
      .then(r=>r.ok?r.json():null)
      .then(data=>{
        const drugs=(data&&Array.isArray(data.drugs))?data.drugs:[];
        _diseaseDrugCache.set(key,drugs);
        const heading=currentLang==="ja"?"治療に関連する薬品":"Related Drugs";
        const html=drugs.length
          ? _renderTreatmentDrugsList(drugs,heading)
          : `<div class="treatment-drugs-section" data-rendered="1"><div class="treatment-drugs-heading">${heading}</div><div class="treatment-drugs-empty">${currentLang==="ja"?"該当薬品なし":"No drug links found"}</div></div>`;
        // Replace placeholder element
        const wrap=document.createElement("div");
        wrap.innerHTML=html;
        const newNode=wrap.firstElementChild;
        /* Clicks are handled by the delegated .treatment-drug-chip handlers
           (disease DB list + checker results area), which also cover the
           cache-rendered path. No per-node listeners — they would double-fire. */
        if(newNode&&ph.parentNode)ph.parentNode.replaceChild(newNode,ph);
      })
      .catch(()=>{
        ph.setAttribute("data-rendered","error");
        const heading=currentLang==="ja"?"治療に関連する薬品":"Related Drugs";
        ph.innerHTML=`<div class="treatment-drugs-heading">${heading}</div><div class="treatment-drugs-empty">${currentLang==="ja"?"取得に失敗しました":"Failed to load"}</div>`;
      });
  });
}

function sanitizeUrl(value){
  try{
    const url=new URL(String(value??""),window.location.origin);
    return ["http:","https:"].includes(url.protocol)?url.href:"#";
  }catch{
    return "#";
  }
}

function renderOrthopedicReferences(d){
  const sections=[
    {key:"prognosis_references",label:currentLang==="ja"?"予後エビデンス":"Prognosis Evidence"},
    {key:"rehabilitation_references",label:currentLang==="ja"?"リハビリ文献":"Rehabilitation References"},
    {key:"nutrition_references",label:currentLang==="ja"?"栄養管理文献":"Nutrition References"},
  ];
  const rendered=sections.map(sec=>{
    const refs=(d[sec.key]&&Array.isArray(d[sec.key].references))?d[sec.key].references:[];
    if(!refs.length)return "";
    const items=refs.map(r=>{
      // Authors: string "FirstAuthor, SecondAuthor, ..." → extract first + " et al."
      const authStr=r.authors||"Unknown";
      const authors=(typeof authStr==="string"&&authStr.length>0)
        ?authStr.split(",")[0].trim()+(authStr.includes(",")?"":" et al.")
        :"Unknown";
      const year=r.year||"";
      const journal=r.journal?`<em>${escapeHtml(r.journal)}</em>`:"";
      const vol=r.volume?` ${r.volume}`:""
      const pages=r.pages?`:${r.pages}`:"";
      const doi=r.doi?`<a href="https://doi.org/${encodeURIComponent(r.doi)}" target="_blank" rel="noopener noreferrer" style="color:var(--green);font-size:.78rem">DOI</a>`:"";
      const pmid=r.pmid?`<a href="https://pubmed.ncbi.nlm.nih.gov/${encodeURIComponent(r.pmid)}/" target="_blank" rel="noopener noreferrer" style="color:var(--blue,#2563eb);font-size:.78rem">PMID</a>`:"";
      const evid=r.evidence_level?`<span style="font-size:.75rem;color:var(--gray-500)">[${escapeHtml(r.evidence_level)}]</span>`:"";
      const links=[doi,pmid].filter(Boolean).join(" ");
      return `<li style="margin-bottom:4px"><span style="font-weight:600">${escapeHtml(authors)} (${year})</span> ${escapeHtml(r.title||"")}. ${journal}${vol}${pages}. ${links} ${evid}</li>`;
    }).join("");
    return `<div style="margin-top:8px"><div style="font-size:.8rem;font-weight:700;color:var(--gray-600);margin-bottom:4px">${sec.label}</div><ul style="list-style:none;padding:0;margin:0;font-size:.82rem;color:var(--gray-700)">${items}</ul></div>`;
  }).filter(Boolean).join("");
  if(!rendered)return "";
  return `<div class="ortho-refs" style="margin-top:12px;padding:10px;background:var(--gray-50,#f9fafb);border-radius:6px;border-left:3px solid var(--green)"><div style="font-size:.78rem;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:var(--green);margin-bottom:6px">📚 ${currentLang==="ja"?"参考文献（エビデンスベース）":"References (Evidence-based)"}</div>${rendered}</div>`;
}

/* Map a content field id (e.g. "treatment", "pathophysiology_ja") to a readable
   bilingual label so quality notes never expose raw internal field names. */
const _FIELD_LABEL_KEYS={description:"dtDescription",pathophysiology:"dtPathophysiology",causes:"dtCauses",prevention:"dtPrevention",treatment:"dtTreatment",prognosis:"dtPrognosis",clinical_signs:"dtClinicalSigns",diagnosis:"dtDiagnosis",transmission:"dtTransmission"};
function fieldLabel(field){
  const base=String(field||"").replace(/_ja$/,"");
  const key=_FIELD_LABEL_KEYS[base];
  if(key){const v=t(key);if(v&&v!==key)return v;}
  return base.replace(/_/g," ").replace(/\b\w/g,c=>c.toUpperCase());
}
/* "Data needs review" note: collapse _ja variants, drop the always auto-generated
   per-query summary fields (they aren't clinical-data gaps), and show readable
   labels. Returns "" when nothing meaningful is missing. */
function renderDataReviewNote(item){
  const raw=(item&&Array.isArray(item.missing_fields))?item.missing_fields:[];
  const seen=new Set();
  const labels=[];
  raw.forEach(f=>{
    const base=String(f||"").replace(/_ja$/,"");
    if(!base||base==="symptoms_summary"||base==="literature_summary"||seen.has(base))return;
    seen.add(base);
    labels.push(fieldLabel(base));
  });
  if(!labels.length)return "";
  return `<div class="missing-note">${currentLang==="ja"?"AI補完項目（要獣医師確認）":"AI-generated (clinician review advised)"}: ${escapeHtml(labels.join(", "))}</div>`;
}
function contentOriginLabel(origin){
  const map=currentLang==="ja"
    ?{sourced:"出典あり",mixed:"一部AI補完",generated:"AI生成"}
    :{sourced:"Sourced",mixed:"Partially AI-generated",generated:"AI-generated"};
  return map[origin]||origin;
}

function renderReferenceLinks(item){
  const refs=(item&&Array.isArray(item.evidence_sources))?item.evidence_sources:[];
  if(!refs.length)return "";
  const label=currentLang==="ja"?"参考文献":"References";
  return `<div class="missing-note">${label}: ${refs.map(r=>`<a href="${r&&r.url?sanitizeUrl(r.url):"#"}" target="_blank" rel="noopener noreferrer">${escapeHtml(r&&r.name)}</a>`).join(" | ")}</div>`;
}

function renderCitationMap(item){
  const cmap=(item&&item.citation_map&&typeof item.citation_map==="object")?item.citation_map:{};
  const refs=(item&&Array.isArray(item.evidence_sources))?item.evidence_sources:[];
  const idToNumber={};
  refs.forEach(ref=>{
    if(ref&&ref.id){
      if(ref.number)idToNumber[ref.id]=String(ref.number);
      else{
        const m=String(ref.id).match(/^ref-(\d+)$/);
        if(m)idToNumber[ref.id]=m[1];
      }
    }
  });
  const entries=Object.entries(cmap).filter(([,ids])=>Array.isArray(ids)&&ids.length>0);
  if(!entries.length)return "";
  const label=currentLang==="ja"?"引用対応":"Citation map";
  return `<div class="missing-note">${label}: ${entries.map(([k,ids])=>`${escapeHtml(fieldLabel(k))} → ${ids.map(id=>idToNumber[id]?`[${escapeHtml(idToNumber[id])}]`:escapeHtml(id)).join(", ")}`).join(" / ")}</div>`;
}

function showRelatedSuggestions(){
  if(!currentSpecies||selectedSymptoms.size===0||selectedSymptoms.size>=3)return;
  const existing=document.getElementById("relatedSuggestions");
  if(existing)existing.remove();
  fetchWithTimeout(`/api/related-symptoms/${encodeURIComponent(currentSpecies)}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({symptoms:[...selectedSymptoms]})})
  .then(r=>r.json())
  .then(data=>{
    if(!data.related||data.related.length===0)return;
    const container=document.createElement("div");
    container.id="relatedSuggestions";
    container.className="related-suggestions";
    const label=currentLang==="ja"?"関連する症状を追加すると精度が向上します:":"Adding related symptoms improves accuracy:";
    container.innerHTML=`<p class="related-label">${label}</p>`;
    const btns=document.createElement("div");
    btns.className="related-btns";
    data.related.forEach(s=>{
      const btn=document.createElement("button");
      btn.type="button";
      btn.className="related-sym-btn";
      btn.textContent=`+ ${currentLang==="ja"?s.name_ja:s.name_en}`;
      btn.onclick=()=>{
        selectedSymptoms.add(s.id);
        renderSelectedSymptoms();
        renderSymptomList(symptomData);
        btn.disabled=true;
        btn.classList.add("added");
        btn.textContent=`\u2713 ${currentLang==="ja"?s.name_ja:s.name_en}`;
      };
      btns.appendChild(btn);
    });
    container.appendChild(btns);
    const resultsArea=document.getElementById("resultsArea");
    if(resultsArea)resultsArea.parentNode.insertBefore(container,resultsArea);
  })
  .catch(err=>{debugWarn("related-symptoms fetch failed:",err);});
}

function doAnalyze(){
  if(!currentSpecies||selectedSymptoms.size===0)return;
  showRelatedSuggestions();
  /* Kick off the contraindication-rules fetch in parallel with the analysis so
     the "anesthesia considerations" box can render on the results (the rules
     used to load only when the anesthesia tab was opened first). */
  ensureAnesthesiaContraRules();
  trackEvent("analyze_symptoms",{species:currentSpecies,symptom_count:selectedSymptoms.size});
  const btn=document.getElementById("analyzeBtn");if(btn){btn.disabled=true;btn.innerHTML=`<span class="spinner"></span> ${t("analyzing")}`;}
  const progress=document.getElementById("analyzeProgress");
  if(progress)progress.classList.add("active");
  const payload={species:currentSpecies,symptoms:[...selectedSymptoms],lang:currentLang};
  if(currentBreed)payload.breed=currentBreed;
  const labVals=collectLabValues();
  if(labVals)payload.lab_values=labVals;
  const painVal=collectPainScore();
  if(painVal!==null)payload.pain_score=painVal;
  const slowTimer=setTimeout(()=>{btn.innerHTML=`<span class="spinner"></span> ${t("analyzeSearchingDb")}`;},3000);
  fetchWithTimeout("/api/analyze-symptoms",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)})
  .then(r=>{if(!r.ok)throw new Error(`HTTP ${r.status}: ${r.statusText}`);return r.json();})
  .then(data=>{clearTimeout(slowTimer);renderResults(data);trackEvent("view_results",{species:currentSpecies,result_count:data.suspected_diseases?.length||0,symptom_count:selectedSymptoms.size});if(typeof showToast==="function"){const n=data.suspected_diseases?.length||0;if(n>0)showToast(t("diseasesFoundToast").replace("%n%",n),"success");else showToast(t("diseasesNoneFoundToast"),"warning");}const ra=document.getElementById("resultsArea");if(ra)scrollToAnchor(ra);})
  .catch(err=>{trackEvent("api_error",{endpoint:"analyze-symptoms",error:String(err.message||"unknown").substring(0,100),species:currentSpecies});const ra=document.getElementById("resultsArea");if(ra){const info=describeFetchError(err);const detailHtml=info.detail?`<div class="results-error-detail">${escapeHtml(t("networkErrorDetail")+info.detail)}</div>`:"";ra.innerHTML=`<div class="results-error" role="alert"><strong>${escapeHtml(info.title)}</strong>${detailHtml}<button class="retry-analyze-btn" type="button">${escapeHtml(t("retry"))}</button></div>`;const retryBtn=ra.querySelector(".retry-analyze-btn");if(retryBtn){retryBtn.addEventListener("click",doAnalyze);setTimeout(()=>retryBtn.focus(),50);}}})
  .finally(()=>{clearTimeout(slowTimer);if(btn){btn.disabled=false;btn.textContent=t("analyzeBtn");}if(progress)progress.classList.remove("active");});
}

function createResultsDisclaimer(){
  const d=document.createElement("div");
  d.className="results-disclaimer";
  d.innerHTML='<strong>&#9888; </strong><span data-i18n="resultsDisclaimer">'+t("resultsDisclaimer")+'</span>';
  return d;
}

function createFeedbackWidget(){
  const w=document.createElement("div");
  w.className="feedback-widget";
  w.innerHTML='<span data-i18n="feedbackQuestion">'+t("feedbackQuestion")+'</span><div class="feedback-btns"><button type="button" class="feedback-btn helpful">&#128077; '+t("feedbackYes")+'</button><button type="button" class="feedback-btn not-helpful">&#128078; '+t("feedbackNo")+'</button></div>';
  w.querySelector(".feedback-btn.helpful").addEventListener("click",function(){sendFeedback(true);});
  w.querySelector(".feedback-btn.not-helpful").addEventListener("click",function(){sendFeedback(false);});
  return w;
}

function sendFeedback(helpful){
  const species=currentSpecies||"unknown";
  const symptoms=[...selectedSymptoms].join(",");
  if(typeof gtag==="function")gtag("event","diagnosis_feedback",{helpful:helpful,species:species,symptom_count:selectedSymptoms.size});
  const btns=document.querySelectorAll(".feedback-btn");
  btns.forEach(b=>b.disabled=true);
  const widget=document.querySelector(".feedback-widget");
  if(widget){widget.innerHTML='<span class="feedback-thanks">'+t("feedbackThanks")+'</span>';}
}

function createShareWidget(diseases){
  const w=document.createElement("div");
  w.className="share-widget";
  const speciesName=SPECIES_ICONS[currentSpecies]||"";
  const sp=SPECIES.find(s=>s.id===currentSpecies);
  const spLabel=sp?(currentLang==="ja"?sp.name:sp.nameEn):(currentSpecies||"");
  const topDisease=diseases.length>0?(currentLang==="ja"?(diseases[0].name_ja||diseases[0].name):(diseases[0].name||diseases[0].name_ja)):"";
  const shareText=currentLang==="ja"
    ?`VetDictで${speciesName}の鑑別診断: ${topDisease} 他${diseases.length}疾患`
    :`VetDict differential diagnosis: ${topDisease} and ${diseases.length} more`;
  /* Share URL: link to top disease page if available, else species index */
  const topDiseaseEn=diseases.length>0?(diseases[0].name||""):"";
  const topSlug=topDiseaseEn.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
  const shareUrl=topSlug?`https://vetdict.info/diseases/${currentSpecies}/${topSlug}`:`https://vetdict.info/?species=${currentSpecies}#checker`;
  const twitterUrl=`https://twitter.com/intent/tweet?text=${encodeURIComponent(shareText)}&url=${encodeURIComponent(shareUrl)}`;
  const lineUrl=`https://social-plugins.line.me/lineit/share?url=${encodeURIComponent(shareUrl)}&text=${encodeURIComponent(shareText)}`;
  /* 詳細結果テキスト生成 */
  const sympList=[...selectedSymptoms].map(id=>{const s=symptomData.find(x=>x.id===id);return s?(currentLang==="ja"?(s.name_ja||s.name_en):s.name_en):id;}).join(", ");
  const diseaseLines=diseases.slice(0,10).map((d,i)=>{const name=currentLang==="ja"?(d.name_ja||d.name):d.name;const pct=d.match_percent||d.confidence||0;return`${i+1}. ${name} (${pct}%)`;}).join("\n");
  const fullText=currentLang==="ja"
    ?`【VetDict 鑑別診断結果】\n動物種: ${spLabel}\n症状: ${sympList}\n\n${diseaseLines}\n\n※ 鑑別の参考情報です。最終診断は臨床所見・検査結果と併せてご判断ください。\n${shareUrl}`
    :`[VetDict Differential Diagnosis]\nSpecies: ${spLabel}\nSymptoms: ${sympList}\n\n${diseaseLines}\n\nNote: differential reference only. Integrate with clinical findings and diagnostic results.\n${shareUrl}`;
  w.innerHTML=`<span>${t("shareResults")}</span><div class="share-btns"><a href="${twitterUrl}" target="_blank" rel="noopener noreferrer" class="share-btn twitter">X</a><a href="${lineUrl}" target="_blank" rel="noopener noreferrer" class="share-btn line">LINE</a><button type="button" class="share-btn copy">${t("shareCopy")}</button><button type="button" class="share-btn copy-full" style="background:var(--navy)">${currentLang==="ja"?"詳細コピー":"Copy Full"}</button></div>`;
  w.querySelector(".share-btn.twitter").addEventListener("click",function(){trackEvent("share_results",{method:"twitter",species:currentSpecies});});
  w.querySelector(".share-btn.line").addEventListener("click",function(){trackEvent("share_results",{method:"line",species:currentSpecies});});
  function _bindCopy(btn,text,trackMethod){
    if(!btn)return;
    btn.dataset.origText=btn.textContent;
    btn.addEventListener("click",function(){
      if(btn.dataset.busy==="1")return;
      btn.dataset.busy="1";
      const orig=btn.dataset.origText;
      copyToClipboard(text).then(ok=>{
        btn.textContent=ok?t("shareCopied"):(currentLang==="ja"?"コピー失敗":"Copy failed");
        if(ok)trackEvent("share_results",{method:trackMethod,species:currentSpecies});
        if(btn._restoreTimer)clearTimeout(btn._restoreTimer);
        btn._restoreTimer=setTimeout(()=>{btn.textContent=orig;btn.dataset.busy="0";},2000);
      });
    });
  }
  _bindCopy(w.querySelector(".share-btn.copy"),shareText+" "+shareUrl,"copy");
  _bindCopy(w.querySelector(".share-btn.copy-full"),fullText,"copy_full");
  return w;
}

/* Initial-display caps for differential cards. The engine returns the full
   ranked list (often 100+ low-match entries), but showing every card at once
   buries the clinically relevant differentials. We render a focused set and
   tuck the long tail behind a "show more" toggle (all cards stay in the DOM,
   so search/print/expand-all keep working). */
const DX_CAP_COMMON=12,DX_CAP_RARE=6,DX_CAP_FLAT=15;
/* 2026-10 第83弾: 鑑別チェッカー結果の候補ジャンプ・ストリップ。スマホでは候補カードが
   数画面に及び（第1相/第2相の見出し・各カードの治療抜粋）、2位以下を確認するのに長い
   スクロールが要った — 相談チャット（第81弾）と同じ「1位 疾患名」チップを結果の先頭に
   表示し、タップでそのカードへ sticky ヘッダー直下に着地する。並べ替えのたびに再構築。 */
function _renderCheckerCandJump(contentDiv){
  if(!contentDiv)return;
  const old=contentDiv.querySelector(".checker-cand-jump");if(old)old.remove();
  const area=contentDiv.querySelector(".results-cards-area");
  if(!area)return;
  const cards=[...area.querySelectorAll(".disease-result:not(.dx-hidden)")].slice(0,5);
  if(cards.length<2)return;
  const jump=document.createElement("div");
  jump.className="chat-cand-jump checker-cand-jump";
  jump.setAttribute("role","navigation");
  jump.setAttribute("aria-label",currentLang==="ja"?"鑑別候補へジャンプ":"Jump to candidate");
  jump.innerHTML=cards.map((c,i)=>{
    const el=c.querySelector(".disease-name");
    const nm=((el&&el.textContent)||"").trim();
    const short=nm.length>12?nm.slice(0,11)+"…":nm;
    return `<button type="button" class="chat-cand-jump-btn checker-cand-jump-btn" data-idx="${i}">${i+1}${currentLang==="ja"?"位":"."} ${escapeHtml(short)}</button>`;
  }).join("");
  area.parentNode.insertBefore(jump,area);
}

function renderDxCards(diseases,data,cap){
  let out="";
  diseases.forEach((d,i)=>{
    let card=renderDiseaseCard(d,data);
    if(i>=cap)card=card.replace('<div class="disease-result ','<div class="disease-result dx-hidden ');
    out+=card;
  });
  if(diseases.length>cap){
    const more=diseases.length-cap;
    const label=currentLang==="ja"?`さらに${more}件の鑑別を表示`:`Show ${more} more differential${more!==1?"s":""}`;
    out+=`<button type="button" class="dx-show-more" data-action="dx-show-more" aria-label="${label}">${label} ▾</button>`;
  }
  return out;
}

let _lastAnalysis=null;
function renderResults(data){
  _lastAnalysis=data;
  updateCheckerProgress(3);
  _cardIndex=0;
  const area=document.getElementById("resultsArea");
  const diseases=data.suspected_diseases||data.possible_conditions||[];
  const diseasesByPhase=data.suspected_diseases_by_phase||{};
  const tests=data.recommended_tests_display||data.recommended_tests||[];
  const severity=data.severity||"low";
  const adviceJa=data.general_advice_ja||"";
  if(diseases.length===0){
    const tipsJa=[
      "\u75c7\u72b6\u30921\u301c2\u500b\u306b\u7d5e\u308a\u8fbc\u307f\u3001\u6700\u3082\u9855\u8457\u306a\u3082\u306e\u304b\u3089\u691c\u7d22\u3057\u3066\u307f\u3066\u304f\u3060\u3055\u3044",
      "\u4ee3\u66ff\u8868\u73fe\uff08\u4f8b: \u300c\u4e0b\u75e2\u300d\u2194\u300c\u8edf\u4fbf\u300d\u3001\u300cPU/PD\u300d\u2194\u300c\u591a\u98f2\u591a\u5c3f\u300d\uff09\u3092\u8a66\u3057\u3066\u304f\u3060\u3055\u3044",
      "\u75c7\u72b6\u540d\u3092\u82f1\u8a9e\u307e\u305f\u306f\u65e5\u672c\u8a9e\u306b\u5207\u308a\u66ff\u3048\u3066\u691c\u7d22",
      "\u95a2\u9023\u75c7\u72b6\uff08\u98df\u6b32\u30fb\u5143\u6c17\u30fb\u4f53\u91cd\u5909\u5316\u306a\u3069\uff09\u3092\u8ffd\u52a0",
    ];
    const tipsEn=[
      "Try narrowing to 1\u20132 most prominent symptoms",
      "Try synonyms (e.g., 'diarrhea' \u2194 'loose stool', 'PU/PD' \u2194 'polyuria/polydipsia')",
      "Switch language and try the symptom name in English or Japanese",
      "Add related vital signs (appetite, energy, weight change)",
    ];
    const tips=currentLang==="ja"?tipsJa:tipsEn;
    const heading=currentLang==="ja"?"\u8a72\u5f53\u3059\u308b\u75be\u60a3\u304c\u898b\u3064\u304b\u308a\u307e\u305b\u3093\u3067\u3057\u305f":"No matching diseases found";
    const subheading=currentLang==="ja"?"\u9451\u5225\u7cbe\u5ea6\u3092\u4e0a\u3052\u308b\u305f\u3081\u306e\u30d2\u30f3\u30c8:":"Try these tips to improve matching:";
    /* Zero-result state used to be a dead end (tips only). Offer the two
       remedies the tips describe as one-tap pivots: the guided consultation
       (structured narrowing) and the free-text chat, whose 530+ colloquial
       aliases parse phrasings the checkbox vocabulary cannot express. The
       selected symptom names carry into the chat input so the user can
       reword around them instead of starting over. */
    const pivotGuided=currentLang==="ja"?"\ud83e\ude7a \u554f\u8a3a\u30e2\u30fc\u30c9\u3067\u6bb5\u968e\u7684\u306b\u7d5e\u308a\u8fbc\u3080":"\ud83e\ude7a Narrow down in guided consultation";
    const pivotChat=currentLang==="ja"?"\ud83d\udcac \u76f8\u8ac7\u30c1\u30e3\u30c3\u30c8\u3067\u81ea\u7531\u5165\u529b\u3067\u76f8\u8ac7\u3059\u308b":"\ud83d\udcac Describe it in the clinical chat";
    area.innerHTML=`<div class="results-empty"><span class="big-icon">\ud83d\udd0d</span><p style="font-weight:600;color:var(--navy);margin-bottom:6px">${escapeHtml(heading)}</p><p style="font-size:.82rem;color:var(--gray-600);margin-bottom:10px">${escapeHtml(subheading)}</p><ul style="text-align:left;display:inline-block;margin:0 auto;padding-left:18px;font-size:.82rem;color:var(--gray-700);line-height:1.6">${tips.map(x=>`<li>${escapeHtml(x)}</li>`).join("")}</ul><div class="results-empty-pivots" style="margin-top:14px;display:flex;flex-wrap:wrap;gap:8px;justify-content:center"><button type="button" class="guided-consult-link results-empty-guided">${pivotGuided} \u2192</button><button type="button" class="guided-consult-link results-empty-chat">${pivotChat} \u2192</button></div></div>`;
    area.querySelector(".results-empty").insertAdjacentHTML("beforeend",_caseFeedbackOther("checker",currentSpecies||"dog",[...selectedSymptoms],[]));
    const emptyGuided=area.querySelector(".results-empty-guided");
    const emptyChat=area.querySelector(".results-empty-chat");
    const symptomWords=()=>{
      const words=[];
      selectedSymptoms.forEach(id=>{const s=(symptomData||[]).find(x=>x.id===id);if(s)words.push(currentLang==="ja"?(s.name_ja||s.name_en||""):(s.name_en||s.name_ja||""));});
      return words.filter(Boolean).join(" ");
    };
    if(emptyGuided)emptyGuided.addEventListener("click",()=>{
      trackEvent("guided_from_checker_empty",{species:currentSpecies||"dog"});
      switchView("chat");switchChatMode("guided");
      const p=document.getElementById("viewChat");if(p)scrollToAnchor(p);
    });
    if(emptyChat)emptyChat.addEventListener("click",()=>{
      trackEvent("chat_from_checker_empty",{species:currentSpecies||"dog"});
      switchView("chat");switchChatMode("free");
      const input=document.getElementById("chatInput");
      if(input){const pre=symptomWords();if(pre&&!input.value)input.value=pre;setTimeout(()=>input.focus(),60);}
      const p=document.getElementById("viewChat");if(p)scrollToAnchor(p);
    });
    return;
  }
  const sevLabels=t("sevLabels");
  let html=`<div class="severity-bar ${severity}">${t("overallAssessment")}${sevLabels[severity]||severity}</div>`;
  /* Low-confidence warning: alert when symptom count <=2 or top confidence <50% */
  const topPct=diseases[0]?diseases[0].match_percent||diseases[0].confidence||0:0;
  const symCount=selectedSymptoms?selectedSymptoms.size:0;
  if(symCount<=2||topPct<50){
    const warnMsg=currentLang==="ja"
      ?`⚠ 入力症状が${symCount}個${symCount<=2?"（推奨: 3個以上）":""}のため、鑑別精度が制限されています（最高信頼度 ${topPct.toFixed(1)}%）。症状を追加すると精度が大幅に向上します。`
      :`⚠ With only ${symCount} symptom${symCount!==1?"s":""} entered${symCount<=2?" (3+ recommended)":""}, diagnostic accuracy is limited (top confidence ${topPct.toFixed(1)}%). Adding more symptoms will significantly improve results.`;
    /* One-tap pivot into the guided consultation: the structured step-by-step
       questioning is exactly the remedy this banner recommends. Species carries
       over (guided flow reads currentSpecies). Routed by the delegated handler. */
    const consultLabel=currentLang==="ja"?"🩺 問診モードで症状を段階的に確認する":"🩺 Continue in guided consultation";
    html+=`<div role="status" aria-live="polite" style="padding:10px 14px;margin-bottom:12px;border-radius:var(--radius);font-size:.82rem;font-weight:500;background:#fef3c7;border-left:4px solid #f59e0b;color:#92400e">${warnMsg}<div style="margin-top:8px"><button type="button" class="guided-consult-link">${consultLabel} →</button></div></div>`;
  }
  /* Next steps banner based on severity */
  const nextSteps=currentLang==="ja"?{
    emergency:"⚠️ 緊急トリアージ：安定化を最優先し、緊急対応・必要に応じ二次診療施設への紹介を。",
    high:"🔴 高リスク：24時間以内の精査（血液検査・画像診断等）と治療介入を優先。",
    moderate:"🟡 中等度：数日以内の精査を。追加検査で鑑別を絞り込んでください。",
    low:"🟢 低リスク：経過観察。症状の持続・悪化があれば精査を検討。",
  }:{
    emergency:"⚠️ Emergency triage: prioritize stabilization and emergency management; refer to a 24h/specialty facility if needed.",
    high:"🔴 High risk: prioritize diagnostic workup (bloodwork, imaging) and intervention within 24 hours.",
    moderate:"🟡 Moderate: evaluate within a few days; narrow the differential with targeted diagnostics.",
    low:"🟢 Low risk: monitor; pursue workup if symptoms persist or worsen.",
  };
  if(nextSteps[severity])html+=`<div style="padding:10px 14px;margin-bottom:12px;border-radius:var(--radius);font-size:.84rem;font-weight:500;background:var(--gray-50);border-left:4px solid ${severity==='emergency'||severity==='high'?'#ef4444':severity==='moderate'?'#f59e0b':'#22a853'}">${nextSteps[severity]}</div>`;
  html+=`<div class="results-sort-bar" role="group" aria-label="${currentLang==="ja"?"結果の並び替え":"Sort results"}"><span style="font-size:.74rem;color:var(--gray-500)">${currentLang==="ja"?"並び替え:":"Sort:"}</span><button type="button" class="results-sort-btn active" data-sort="default" aria-pressed="true">${t("sortByDefault")}</button><button type="button" class="results-sort-btn" data-sort="confidence" aria-pressed="false">${t("sortByConfidence")}</button><button type="button" class="results-sort-btn" data-sort="severity" aria-pressed="false">${t("sortBySeverity")}</button></div>`;
  if(data.lab_boost_applied&&data.lab_values){
    const labNames={bun:"BUN",creatinine:"Cre",sdma:"SDMA",alt:"ALT",alp:"ALP",ggt:"GGT",tbil:"T-Bil",albumin:"Alb",glucose:"Glu",lipase:"Lipase",potassium:"K",sodium:"Na",calcium:"Ca",phosphorus:"P",wbc:"WBC",pcv:"PCV",platelets:"PLT",t4:"T4",crp:"CRP",usg:"USG"};
    const sp=currentSpecies||"dog";
    const cachedRanges=_labRangesCache[sp]||{};
    const defaultRanges={bun:[7,27],creatinine:[0.5,1.8],sdma:[0,14],alt:[10,125],alp:[23,212],ggt:[0,11],tbil:[0,0.5],albumin:[2.3,4],glucose:[74,143],lipase:[10,160],potassium:[3.5,5.8],sodium:[140,155],calcium:[7.9,12],phosphorus:[2.5,6.8],wbc:[5.5,16.9],pcv:[37,55],platelets:[175,500],t4:[1,4],crp:[0,10],usg:[1.03,99]};
    let bars="";let abnCount=0;
    for(const[k,v]of Object.entries(data.lab_values)){
      const cr=cachedRanges[k];
      const lo=cr?cr.low:defaultRanges[k]?defaultRanges[k][0]:0;
      const hi=cr?cr.high:defaultRanges[k]?defaultRanges[k][1]:100;
      if(hi===99||hi===0)continue;
      const name=escapeHtml(labNames[k]||k);
      const isHigh=v>hi,isLow=v<lo,isAbn=isHigh||isLow;
      if(isAbn)abnCount++;
      const range=hi-lo;const margin=range*0.5;
      const scaleMin=Math.max(0,lo-margin),scaleMax=hi+margin;
      const scaleRange=scaleMax-scaleMin;
      const normLo=((lo-scaleMin)/scaleRange*100).toFixed(1);
      const normHi=((hi-scaleMin)/scaleRange*100).toFixed(1);
      const valPos=Math.max(0,Math.min(100,((v-scaleMin)/scaleRange*100))).toFixed(1);
      const dotColor=isHigh?"#e74c3c":isLow?"#2980b9":"#16a34a";
      const flag=isHigh?"\u2191":isLow?"\u2193":"";
      bars+=`<div class="lab-bar-row"><span class="lab-bar-label" style="color:${isAbn?dotColor:"var(--gray-700)"};font-weight:${isAbn?700:500}">${name} <b>${v}</b>${flag}</span><div class="lab-bar-track"><div class="lab-bar-normal" style="left:${normLo}%;width:${normHi-normLo}%"></div><div class="lab-bar-dot" style="left:${valPos}%;background:${dotColor}"></div></div><span class="lab-bar-range">${lo}–${hi}</span></div>`;
    }
    const title=currentLang==="ja"?(abnCount>0?`\u{1F4CA} 血液検査: ${abnCount}項目に異常`:`\u{1F4CA} 血液検査: 基準値内`):(abnCount>0?`\u{1F4CA} Lab Results: ${abnCount} abnormal`:`\u{1F4CA} Lab Results: within range`);
    html+=`<div class="lab-results-viz"><div class="lab-viz-title" style="color:${abnCount>0?"#e74c3c":"#16a34a"}">${title}</div>${bars}</div>`;
  }
  // Pain score display
  if(data.pain_score!==undefined&&data.pain_score!==null&&currentSpecies==="dog"){
    const ps=Math.max(0,Math.min(4,parseInt(data.pain_score,10)||0));
    const painLabels=t("painLabels")||["No Pain","Mild","Moderate","Severe","Excruciating"];
    const painColors=["#16a34a","#65a30d","#eab308","#ea580c","#dc2626"];
    const painPct=ps*25;
    html+=`<div class="lab-results-viz" style="border-color:${painColors[ps]}33"><div class="lab-viz-title" style="color:${painColors[ps]}">&#x1F9D1;&#x200D;&#x2695;&#xFE0F; ${currentLang==="ja"?"痛み評価":"Pain Assessment"}: ${painLabels[ps]} (${ps}/4)</div><div class="pain-meter"><div class="pain-meter-fill" style="width:${painPct}%;background:${painColors[ps]}"></div></div>${ps>=3?`<div style="font-size:.74rem;color:${painColors[ps]};margin-top:4px;font-weight:600">${currentLang==="ja"?"⚠ 強い痛みが検出されました。早急な鎮痛処置を検討してください。":"⚠ Severe pain detected. Consider immediate analgesic intervention."}</div>`:""}</div>`;
  }
  const adviceText=currentLang==="ja"?adviceJa:(data.general_advice||adviceJa);
  if(adviceText)html+=`<div style="font-size:.82rem;color:var(--gray-700);margin-bottom:12px;padding:8px 12px;background:var(--gray-50);border-radius:var(--radius)">${escapeHtml(adviceText)}</div>`;

  // Stepwise differential diagnosis: Phase 1 (common) vs Phase 2 (rare)
  const phase1=diseasesByPhase.phase_1_common||[];
  const phase2=diseasesByPhase.phase_2_rare||[];

  html+=`<div class="results-cards-area">`;
  // Render Phase 1 (Common/Very Common)
  if(phase1.length>0){
    html+=`<div class="dx-group" style="margin-bottom:16px"><div style="font-size:.86rem;font-weight:700;color:var(--green);padding:8px 12px;background:rgba(18,129,60,.08);border-left:4px solid var(--green);border-radius:var(--radius);margin-bottom:10px">🎯 ${currentLang==="ja"?"最初に検討すべき疾患（よくある疾患）":"Primary Differential (Common diseases)"}</div>`;
    html+=renderDxCards(phase1,data,DX_CAP_COMMON);
    html+=`</div>`;
  }

  // Render Phase 2 (Uncommon/Rare)
  if(phase2.length>0){
    html+=`<div class="dx-group" style="margin-bottom:16px"><div style="font-size:.86rem;font-weight:700;color:var(--orange);padding:8px 12px;background:rgba(240,133,14,.08);border-left:4px solid var(--orange);border-radius:var(--radius);margin-bottom:10px">🔍 ${currentLang==="ja"?"さらに検討すべき疾患（稀な疾患）":"Secondary Differential (Rare/Uncommon diseases)"}</div>`;
    html+=renderDxCards(phase2,data,DX_CAP_RARE);
    html+=`</div>`;
  }

  // Fallback: render all diseases if no phase info（フラット表示時は一般的鑑別ノートを先頭に）
  if(phase1.length===0&&phase2.length===0){
    html+=`<div class="dx-group">${commonDxNote(diseases,DX_CAP_FLAT)}${renderDxCards(diseases,data,DX_CAP_FLAT)}</div>`;
  }
  html+=`</div>`;

  if(tests.length){html+=`<div style="margin-top:16px"><strong style="font-size:.86rem">${t("dtRecTestList")}</strong><ul class="test-list">${tests.map(x=>{let label;if(typeof x==="string"){label=humanizeTestId(x);}else{label=currentLang==="ja"?(x.name_ja||x.name_en||x.name||x.id):(x.name_en||x.name||x.name_ja||x.id);}const priority=x.priority?` <span style="color:var(--gray-500);font-size:.75rem">[${escapeHtml(x.priority)}]</span>`:"";return`<li>\u{1F52C} ${escapeHtml(label)}${priority}</li>`;}).join("")}</ul></div>`;}
  /* n8n×AI: 結果セット全体へのセカンドオピニオン（サーバー構成時のみ表示） */
  if(diseases.length){
    html+=_aiSecondOpinionBlock("checker",currentSpecies||"dog",[...selectedSymptoms],
      diseases.slice(0,5).map(d=>({name:d.name||"",name_ja:d.name_ja||"",confidence:(d.match_percent!=null?d.match_percent:(d.confidence_percent!=null?d.confidence_percent:null))})));
  }
  html+=_caseFeedbackOther("checker",currentSpecies||"dog",[...selectedSymptoms],data.suspected_diseases||diseases);
  html+=`<div id="commonDiseasesArea"></div><div id="breedEcologyArea"></div>`;
  area.innerHTML="";
  area.appendChild(createResultsDisclaimer());
  const contentDiv=document.createElement("div");
  contentDiv.innerHTML=html;
  /* Disease card expand/collapse — event delegation on contentDiv */
  contentDiv.addEventListener("click",function(e){
    const moreBtn=e.target.closest(".dx-show-more");
    if(moreBtn){
      const parent=moreBtn.parentElement;
      if(parent)parent.querySelectorAll(".disease-result.dx-hidden").forEach(c=>c.classList.remove("dx-hidden"));
      moreBtn.remove();
      return;
    }
    const drugLink=e.target.closest(".drug-nav-link");
    if(drugLink){e.preventDefault();navigateToDrug(drugLink.dataset.drug);return;}
    const dbLink=e.target.closest(".disease-db-nav-link");
    if(dbLink){e.preventDefault();navigateToDiseaseDb(dbLink.dataset.name);return;}
    /* Cache-rendered related-drug chips carry no per-node listeners — delegate. */
    const tChip=e.target.closest(".treatment-drug-chip");
    if(tChip){e.preventDefault();navigateToDrug(tChip.dataset.drug,{landDose:true});return;}
    /* n8n×AI: second-opinion button + case-feedback chip (第84弾). */
    const soBtn=e.target.closest(".ai-so-btn");
    if(soBtn){e.preventDefault();runAiSecondOpinion(soBtn);return;}
    const fbBtn=e.target.closest(".case-fb-btn");
    if(fbBtn){e.preventDefault();handleCaseFeedback(fbBtn);return;}
    /* Treatment-drug set → interaction checker (polypharmacy pivot). */
    const ixSet=e.target.closest(".treatment-drugs-ix-check");
    if(ixSet){e.preventDefault();runInteractionCheckWithDrugs(ixSet.dataset.drugs||"");return;}
    /* Anesthesia-considerations footer: jump to the species-synced anesthesia tab. */
    const anesthLink=e.target.closest(".anesthesia-nav-link");
    if(anesthLink){e.preventDefault();_pushNavHistory(currentView,"anesthesia","");switchView("anesthesia");_showBackNav("anesthesiaBackNav","anesthesiaSearch");const p=document.getElementById("viewAnesthesia");if(p)scrollToAnchor(p);return;}
    /* Emergency cross link: open the matching 緊急対応 protocol expanded. */
    const emLink=e.target.closest(".emergency-nav-link");
    if(emLink){e.preventDefault();navigateToEmergencyProtocol(emLink.dataset.proto);return;}
    /* Disease → clinical calculator (chocolate risk band / IRIS staging). */
    const calcLink=e.target.closest(".calc-nav-link");
    if(calcLink){e.preventDefault();trackEvent("calculator_from_disease",{tab:calcLink.dataset.calctab||""});openClinicalCalculators({tab:calcLink.dataset.calctab||"dose"});return;}
    /* Low-confidence banner: one-tap pivot into the guided consultation with
       the checker's species carried over, landing scrolled to the chat panel. */
    const consultLink=e.target.closest(".guided-consult-link");
    if(consultLink){
      e.preventDefault();
      trackEvent("guided_consult_from_checker",{species:currentSpecies||"dog"});
      switchView("chat");
      switchChatMode("guided");
      const p=document.getElementById("viewChat");
      if(p)scrollToAnchor(p);
      return;
    }
    if(e.target.closest("a"))return;
    const head=e.target.closest(".disease-head");
    if(head)toggleDetail(head);
  });
  contentDiv.addEventListener("keydown",function(e){if(e.key==="Enter"||e.key===" "){const head=e.target.closest(".disease-head");if(head){e.preventDefault();toggleDetail(head);}}});
  /* Sort buttons — "default" restores phase grouping; others render a flat sorted list */
  contentDiv.addEventListener("click",function(e){
    const sortBtn=e.target.closest(".results-sort-btn");
    if(!sortBtn)return;
    contentDiv.querySelectorAll(".results-sort-btn").forEach(b=>{b.classList.remove("active");b.setAttribute("aria-pressed","false");});
    sortBtn.classList.add("active");
    sortBtn.setAttribute("aria-pressed","true");
    const mode=sortBtn.dataset.sort;
    const cardsArea=contentDiv.querySelector(".results-cards-area");
    if(!cardsArea)return;
    _cardIndex=0;
    if(mode==="default"){
      let groupHtml="";
      if(phase1.length>0){
        groupHtml+=`<div class="dx-group" style="margin-bottom:16px"><div style="font-size:.86rem;font-weight:700;color:var(--green);padding:8px 12px;background:rgba(18,129,60,.08);border-left:4px solid var(--green);border-radius:var(--radius);margin-bottom:10px">🎯 ${currentLang==="ja"?"最初に検討すべき疾患（よくある疾患）":"Primary Differential (Common diseases)"}</div>`;
        groupHtml+=renderDxCards(phase1,data,DX_CAP_COMMON);
        groupHtml+=`</div>`;
      }
      if(phase2.length>0){
        groupHtml+=`<div class="dx-group" style="margin-bottom:16px"><div style="font-size:.86rem;font-weight:700;color:var(--orange);padding:8px 12px;background:rgba(240,133,14,.08);border-left:4px solid var(--orange);border-radius:var(--radius);margin-bottom:10px">🔍 ${currentLang==="ja"?"さらに検討すべき疾患（稀な疾患）":"Secondary Differential (Rare/Uncommon diseases)"}</div>`;
        groupHtml+=renderDxCards(phase2,data,DX_CAP_RARE);
        groupHtml+=`</div>`;
      }
      if(phase1.length===0&&phase2.length===0){
        groupHtml+=`<div class="dx-group">${commonDxNote(diseases,DX_CAP_FLAT)}${renderDxCards(diseases,data,DX_CAP_FLAT)}</div>`;
      }
      cardsArea.innerHTML=groupHtml;
      _renderCheckerCandJump(contentDiv);
      return;
    }
    const sevOrder={emergency:0,high:1,moderate:2,low:3};
    let sorted=[...diseases];
    if(mode==="confidence")sorted.sort((a,b)=>(b.match_percent||b.confidence||0)-(a.match_percent||a.confidence||0));
    else if(mode==="severity")sorted.sort((a,b)=>(sevOrder[a.severity]??4)-(sevOrder[b.severity]??4));
    cardsArea.innerHTML=`<div class="dx-group">${renderDxCards(sorted,data,DX_CAP_FLAT)}</div>`;
    _renderCheckerCandJump(contentDiv);
  });
  /* 候補ジャンプ・ストリップのクリック → 該当カードへ sticky ヘッダー補正で着地 */
  contentDiv.addEventListener("click",function(e){
    const b=e.target.closest(".checker-cand-jump-btn");
    if(!b)return;
    e.preventDefault();
    const card=contentDiv.querySelectorAll(".results-cards-area .disease-result:not(.dx-hidden)")[+b.dataset.idx];
    if(!card)return;
    scrollToAnchor(card);
    card.classList.add("chat-card-flash");
    setTimeout(()=>card.classList.remove("chat-card-flash"),1200);
    trackEvent("checker_candidate_jump",{rank:+b.dataset.idx+1});
  });
  area.appendChild(contentDiv);
  revealAiSecondOpinion(contentDiv);
  _renderCheckerCandJump(contentDiv);
  area.appendChild(createFeedbackWidget());
  area.appendChild(createShareWidget(diseases));
  area.appendChild(createPrintButton());
  loadCommonDiseases(currentSpecies);
  loadBreedEcology(currentSpecies,currentBreed);
  /* Hydrate treatment-drug placeholders within result cards (async fetch) */
  if(typeof hydrateTreatmentDrugs==="function")hydrateTreatmentDrugs(area);
  /* Save diagnosis to history (localStorage) */
  saveDiagnosisHistory(data,diseases);
}

/* ===== Print / Export ===== */
function createPrintButton(){
  const wrap=document.createElement("div");
  wrap.className="results-actions-bar";
  wrap.style.cssText="display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin:12px auto";
  const btn=document.createElement("button");
  btn.type="button";
  btn.className="print-results-btn";
  btn.style.cssText="padding:10px 24px;background:var(--white);border:2px solid var(--navy);color:var(--navy);border-radius:8px;font-size:.84rem;font-weight:600;cursor:pointer";
  btn.textContent=currentLang==="ja"?"🖨 印刷／PDF保存":"🖨 Print / Save PDF";
  btn.title=currentLang==="ja"?"ブラウザ印刷で「PDFに保存」を選択するとPDF化できます":"Use browser print dialog \"Save as PDF\" option";
  btn.addEventListener("click",function(){
    trackEvent("print_results",{species:currentSpecies});
    document.body.classList.add("print-mode-results");
    // Auto-expand all closed disease details for printing
    document.querySelectorAll(".disease-detail").forEach(d=>{if(!d.classList.contains("open"))d.classList.add("print-expanded");});
    setTimeout(()=>{
      window.print();
      // Cleanup after print dialog closes
      setTimeout(()=>{
        document.body.classList.remove("print-mode-results");
        document.querySelectorAll(".disease-detail.print-expanded").forEach(d=>d.classList.remove("print-expanded"));
      },500);
    },50);
  });
  wrap.appendChild(btn);
  /* JSON export of result data */
  const jsonBtn=document.createElement("button");
  jsonBtn.className="export-results-btn";
  jsonBtn.style.cssText="padding:10px 24px;background:var(--white);border:2px solid var(--green);color:var(--green);border-radius:8px;font-size:.84rem;font-weight:600;cursor:pointer";
  jsonBtn.textContent=currentLang==="ja"?"💾 結果をJSON保存":"💾 Export JSON";
  jsonBtn.addEventListener("click",function(){
    try{
      const history=loadDiagnosisHistory();
      const latest=history[0];
      if(!latest)return;
      const blob=new Blob([JSON.stringify(latest,null,2)],{type:"application/json"});
      const url=URL.createObjectURL(blob);
      const a=document.createElement("a");
      a.href=url;a.download=`vetdict-case-${new Date().toISOString().slice(0,10)}.json`;
      document.body.appendChild(a);a.click();
      setTimeout(()=>{document.body.removeChild(a);URL.revokeObjectURL(url);},300);
      trackEvent("export_case_json",{species:currentSpecies});
    }catch(e){if(typeof showToast==="function")showToast(currentLang==="ja"?"エクスポート失敗":"Export failed","error");}
  });
  wrap.appendChild(jsonBtn);
  return wrap;
}

/* ===== Diagnosis History (localStorage) ===== */
function saveDiagnosisHistory(data,diseases){
  try{
    const entry={
      id:Date.now(),
      date:new Date().toISOString(),
      species:currentSpecies,
      symptoms:[...selectedSymptoms],
      topDiseases:diseases.slice(0,5).map(d=>({name:d.name||"",name_ja:d.name_ja||"",confidence:d.match_percent||d.confidence||0})),
      severity:data.severity||"",
    };
    const history=JSON.parse(lsGet("vetdict-history")||"[]");
    history.unshift(entry);
    if(history.length>50)history.length=50;
    lsSet("vetdict-history",JSON.stringify(history));
  }catch(e){/* quota exceeded or private mode */}
}

function loadDiagnosisHistory(){
  try{return JSON.parse(lsGet("vetdict-history")||"[]");}catch(e){return[];}
}

/* --- Dashboard modal: detailed VetDict statistics --- */
let _dashboardLoaded=false;
let _dashboardCache=null;

function openDashboard(){
  trackEvent("open_dashboard");
  if(_dashboardLoaded&&_dashboardCache){
    _showDashboardModal(_dashboardCache);
    return;
  }
  // Show loading skeleton
  _showDashboardModal(null);
  fetchWithTimeout("/api/dashboard-stats/detailed")
    .then(r=>r.ok?r.json():null)
    .then(data=>{
      if(!data)return;
      _dashboardCache=data;
      _dashboardLoaded=true;
      _showDashboardModal(data);
    })
    .catch(err=>{
      const body=document.getElementById("dashboardModalBody");
      if(body)body.innerHTML=`<div style="padding:24px;text-align:center;color:var(--gray-500)">${currentLang==="ja"?"統計の取得に失敗しました":"Failed to load statistics"}<br><small>${escapeHtml(err.message||"")}</small></div>`;
    });
}

function _showDashboardModal(data){
  let modal=document.getElementById("dashboardModal");
  if(!modal){
    modal=document.createElement("div");
    modal.id="dashboardModal";
    modal.className="dashboard-modal";
    modal.setAttribute("role","dialog");
    modal.setAttribute("aria-modal","true");
    modal.setAttribute("aria-labelledby","dashboardTitle");
    modal.innerHTML=`<div class="dashboard-backdrop"></div><div class="dashboard-panel"><div class="dashboard-header"><h2 id="dashboardTitle">${currentLang==="ja"?"📊 統計ダッシュボード":"📊 Statistics Dashboard"}</h2><button class="dashboard-close" aria-label="${currentLang==="ja"?"閉じる":"Close"}">✕</button></div><div class="dashboard-body" id="dashboardModalBody"><div class="dashboard-loading">${currentLang==="ja"?"読み込み中…":"Loading…"}</div></div></div>`;
    document.body.appendChild(modal);
    modal.querySelector(".dashboard-close").addEventListener("click",closeDashboard);
    modal.querySelector(".dashboard-backdrop").addEventListener("click",closeDashboard);
    document.addEventListener("keydown",e=>{if(e.key==="Escape"&&modal.classList.contains("open"))closeDashboard();});
  }
  modal.classList.add("open");
  document.body.style.overflow="hidden";
  openModalA11y(modal,".dashboard-close");
  if(!data)return;
  const body=document.getElementById("dashboardModalBody");
  if(!body)return;
  body.innerHTML=_renderDashboardContent(data);
}

function closeDashboard(){
  const modal=document.getElementById("dashboardModal");
  if(modal)modal.classList.remove("open");
  document.body.style.overflow="";
  closeModalA11y(modal);
}

/* --- In-app Help / Tour modal (educational content) --- */
function openHelpGuide(){
  trackEvent("open_help_guide");
  let modal=document.getElementById("helpGuideModal");
  if(!modal){
    modal=document.createElement("div");
    modal.id="helpGuideModal";
    modal.className="dashboard-modal";
    modal.setAttribute("role","dialog");
    modal.setAttribute("aria-modal","true");
    modal.setAttribute("aria-labelledby","helpGuideTitle");
    modal.innerHTML=`<div class="dashboard-backdrop"></div><div class="dashboard-panel"><div class="dashboard-header"><h2 id="helpGuideTitle">${currentLang==="ja"?"📖 "+t("helpTitle"):"📖 "+t("helpTitle")}</h2><button class="dashboard-close" aria-label="${t("helpClose")}">✕</button></div><div class="dashboard-body">${_renderHelpGuideContent()}</div></div>`;
    document.body.appendChild(modal);
    modal.querySelector(".dashboard-close").addEventListener("click",closeHelpGuide);
    modal.querySelector(".dashboard-backdrop").addEventListener("click",closeHelpGuide);
    document.addEventListener("keydown",e=>{if(e.key==="Escape"&&modal.classList.contains("open"))closeHelpGuide();});
  } else {
    /* Refresh content for language change */
    const body=modal.querySelector(".dashboard-body");
    if(body)body.innerHTML=_renderHelpGuideContent();
  }
  modal.classList.add("open");
  document.body.style.overflow="hidden";
  openModalA11y(modal,".dashboard-close");
}

function closeHelpGuide(){
  const modal=document.getElementById("helpGuideModal");
  if(modal)modal.classList.remove("open");
  document.body.style.overflow="";
  closeModalA11y(modal);
}

function _renderHelpGuideContent(){
  const isJa=currentLang==="ja";
  const sections=isJa?[
    {
      title:"🩺 1. 鑑別診断（症状チェッカー）",
      steps:[
        "対応動物種（23種）から該当する種を選択",
        "観察された臨床症状をチェックボックスで選択（複数可）",
        "任意：血液検査値・痛みスコア・年齢・品種を入力",
        "「鑑別診断を実行」で IDF重み付け＋特異度＋有病率補正のランキング表示",
        "各候補をクリックで病態生理・治療プロトコル・関連薬品を確認",
      ],
      tips:"💡 症状3つ以上で精度が向上。検査値が入力されると lab_factor (最大1.4倍) でスコア調整",
    },
    {
      title:"💬 2. AI 臨床相談チャット",
      steps:[
        "自由入力モード：自然言語で症状を記述（「3日前から嘔吐と下痢」等）",
        "問診モード：カテゴリ→症状→年齢→犬種→診断 のステップバイステップ",
        "AI が onset/age/breed を自動抽出して鑑別ランキングに反映",
        "結果はリアルタイムで確信度バーと共に表示",
      ],
      tips:"💡 「3週間前」「2ヶ月前」等の時間表現を自動認識し急性/亜急性/慢性を判定",
    },
    {
      title:"💊 3. 薬品辞書（600+薬品）",
      steps:[
        "薬品名（日英）・カテゴリ・動物種でフィルタ検索",
        "種別の安全性 ✓/✗ と用量（mg/kg）を表示",
        "体重を入力すると計算用量を自動表示",
        "薬物相互作用は重要度別（⛔ MAJOR / ⚠️ MODERATE / ℹ️ MINOR）で表示",
        "「この薬品を使う疾患」リンクで逆方向ナビゲーション",
      ],
      tips:"💡 治療プロトコル中の薬品名をクリックすると、そのまま薬品詳細にジャンプ",
    },
    {
      title:"💉 4. 鎮静・麻酔プロトコル（188件）",
      steps:[
        "動物種・カテゴリ（鎮静/麻酔導入/維持/緊急/CRI）でフィルタ",
        "ASA分類でリスク別表示",
        "薬品名クリックで薬品詳細にジャンプ",
        "禁忌・モニタリングパラメータ・参考文献を確認",
      ],
      tips:"💡 体重入力で計算用量を表示。チェックリストは印刷可能",
    },
    {
      title:"🚨 5. 緊急対応プロトコル（25件）",
      steps:[
        "CPR・敗血症・GDV・マムシ咬傷など25シナリオ",
        "各シナリオは time-target 付きステップ（0-5分・15-30分・以降）",
        "key_drugs と monitoring パラメータを併記",
        "RECOVER/Surviving Sepsis Campaign/CURATIVE 等のガイドライン準拠",
      ],
    },
    {
      title:"📊 6. 統計ダッシュボード・症例履歴",
      steps:[
        "📊 ボタンで動物種別疾患数・薬品カテゴリ・ECVN カバレッジを可視化",
        "診断履歴は最大50件 localStorage に保存",
        "CSV/JSON エクスポートで Excel・他システム連携",
        "印刷は全疾患詳細を自動展開して PDF 化可能",
      ],
      tips:"💡 すべての結果はブラウザ内のみで処理（個人情報外部送信なし）",
    },
  ]:[
    {
      title:"🩺 1. Differential Diagnosis (Symptom Checker)",
      steps:[
        "Select the species from 21 supported animals",
        "Check observed clinical symptoms (multiple selection)",
        "Optional: enter lab values, pain score, age, breed",
        "Click \"Run Differential\" to see IDF-weighted ranking with specificity & prevalence correction",
        "Click any candidate to expand pathophysiology, treatment, related drugs",
      ],
      tips:"💡 3+ symptoms improve accuracy. Entered labs apply lab_factor (up to 1.4×) to relevant diseases",
    },
    {
      title:"💬 2. AI Clinical Consultation Chat",
      steps:[
        "Free-input mode: natural language symptom descriptions",
        "Guided mode: step-by-step category→symptoms→age→breed",
        "AI auto-extracts onset/age/breed for ranking refinement",
        "Real-time confidence bars on results",
      ],
      tips:"💡 Auto-detects time expressions like \"3 weeks ago\" → acute/subacute/chronic",
    },
    {
      title:"💊 3. Drug Dictionary (600+ drugs)",
      steps:[
        "Filter by name (JP/EN), category, or species",
        "Species-specific safety ✓/✗ and dosing (mg/kg) shown",
        "Auto-calculate dose by patient weight",
        "Interactions ranked by severity (⛔ MAJOR / ⚠️ MODERATE / ℹ️ MINOR)",
        "Reverse-link: see diseases treated with this drug",
      ],
      tips:"💡 Click any drug name in a treatment protocol to jump directly to drug detail",
    },
    {
      title:"💉 4. Sedation/Anesthesia Protocols (188 items)",
      steps:[
        "Filter by species & category (sedation/induction/maintenance/emergency/CRI)",
        "ASA classification risk filter",
        "Click drug names to jump to drug detail",
        "View contraindications, monitoring params, references",
      ],
      tips:"💡 Weight input auto-calculates doses. Checklist is printable",
    },
    {
      title:"🚨 5. Emergency Protocols (25 scenarios)",
      steps:[
        "CPR, sepsis, GDV, mamushi snakebite, etc. — 25 scenarios",
        "Each has time-targeted steps (0-5 min, 15-30 min, etc.)",
        "Key drugs and monitoring parameters listed",
        "Following RECOVER, Surviving Sepsis Campaign, CURATIVE guidelines",
      ],
    },
    {
      title:"📊 6. Statistics Dashboard & Case History",
      steps:[
        "📊 button visualizes species-disease counts, drug categories, ECVN coverage",
        "Up to 50 diagnosis cases saved in localStorage",
        "CSV/JSON export for Excel & other system integration",
        "Print auto-expands all disease details for PDF generation",
      ],
      tips:"💡 All processing happens in your browser (no personal data sent externally)",
    },
  ];
  const intro=`<div style="padding:10px 14px;background:rgba(18,129,60,.06);border-left:3px solid var(--green);border-radius:6px;margin-bottom:14px;font-size:.82rem;color:var(--gray-700)">${isJa?"VetDict の主要機能と使い方を6セクションで解説します。各機能は独立して動作するため、必要な部分だけ参照できます。":"6 sections covering all VetDict features. Each feature works independently — reference only what you need."}</div>`;
  const sectionsHtml=sections.map(s=>{
    const stepsHtml=s.steps.map((step,i)=>`<li style="margin-bottom:4px">${escapeHtml(step)}</li>`).join("");
    const tipsHtml=s.tips?`<div style="margin-top:8px;padding:6px 10px;background:rgba(26,48,104,.05);border-radius:5px;font-size:.74rem;color:var(--gray-600)">${escapeHtml(s.tips)}</div>`:"";
    return `<details class="help-section" style="margin-bottom:10px;border:1px solid var(--gray-200);border-radius:6px;padding:0" open><summary style="cursor:pointer;padding:10px 14px;font-weight:700;color:var(--navy);background:var(--gray-50);border-radius:6px;font-size:.86rem;user-select:none">${escapeHtml(s.title)}</summary><div style="padding:10px 14px"><ol style="margin:0;padding-left:20px;font-size:.78rem;color:var(--gray-700);line-height:1.6">${stepsHtml}</ol>${tipsHtml}</div></details>`;
  }).join("");
  const disclaimer=`<div style="margin-top:14px;padding:10px;background:#fef3c7;border-left:3px solid #f59e0b;border-radius:5px;font-size:.74rem;color:#78350f">${isJa?"⚠ VetDict は臨床意思決定支援ツールであり、確定診断は獣医師の判断と検査結果との総合判断が必要です。獣医師法・FDA・農水省未認証のオフラベル投与量を含む場合があります。":"⚠ VetDict is a clinical decision-support tool. Definitive diagnosis requires veterinary judgment with diagnostic results. May contain off-label dosages not approved by veterinary boards/FDA/MAFF."}</div>`;
  return intro+sectionsHtml+disclaimer;
}

function _renderDashboardContent(data){
  const isJa=currentLang==="ja";
  /* Section 1: Overall totals */
  const totalDiseases=data.species_disease_counts.reduce((sum,s)=>sum+s.count,0);
  const totalDrugs=data.drug_category_counts.reduce((sum,c)=>sum+c.count,0);
  const totalProtocols=data.total_emergency_protocols||0;
  const overview=`<div class="dashboard-section"><h3>${isJa?"概要":"Overview"}</h3><div class="dashboard-kpi-grid">
    <div class="dashboard-kpi"><div class="kpi-value">${totalDiseases.toLocaleString()}</div><div class="kpi-label">${isJa?"総疾患数":"Total Diseases"}</div></div>
    <div class="dashboard-kpi"><div class="kpi-value">${data.species_disease_counts.length}</div><div class="kpi-label">${isJa?"対応動物種":"Species"}</div></div>
    <div class="dashboard-kpi"><div class="kpi-value">${totalDrugs}</div><div class="kpi-label">${isJa?"総薬品数":"Drugs"}</div></div>
    <div class="dashboard-kpi"><div class="kpi-value">${data.drug_category_counts.length}</div><div class="kpi-label">${isJa?"薬品カテゴリ":"Drug Categories"}</div></div>
    <div class="dashboard-kpi"><div class="kpi-value">${totalProtocols}</div><div class="kpi-label">${isJa?"緊急プロトコル":"Emergency Protocols"}</div></div>
    <div class="dashboard-kpi"><div class="kpi-value">${data.lab_combination_patterns}</div><div class="kpi-label">${isJa?"検査値パターン":"Lab Patterns"}</div></div>
  </div></div>`;

  /* Section 2: Species disease counts (bar chart) */
  const sortedSp=[...data.species_disease_counts].sort((a,b)=>b.count-a.count);
  const maxSp=sortedSp[0]?sortedSp[0].count:1;
  const speciesBars=sortedSp.map(s=>{
    const spObj=SPECIES.find(x=>x.id===s.species);
    const label=spObj?(isJa?spObj.name:spObj.nameEn):s.species;
    const pct=Math.round(s.count/maxSp*100);
    return`<div class="dashboard-bar-row"><span class="bar-label">${escapeHtml(label)}</span><div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div><span class="bar-value">${s.count}</span></div>`;
  }).join("");
  const speciesSection=`<div class="dashboard-section"><h3>${isJa?"動物種別 疾患数":"Diseases by Species"}</h3><div class="dashboard-bars">${speciesBars}</div></div>`;

  /* Section 3: Drug category breakdown */
  const drugRows=data.drug_category_counts.slice(0,15);
  const maxDrug=drugRows[0]?drugRows[0].count:1;
  const drugBars=drugRows.map(c=>{
    const label=isJa?(c.name_ja||c.category):(c.name_en||c.category);
    const pct=Math.round(c.count/maxDrug*100);
    return`<div class="dashboard-bar-row"><span class="bar-label">${escapeHtml(label)}</span><div class="bar-track"><div class="bar-fill bar-fill-drug" style="width:${pct}%"></div></div><span class="bar-value">${c.count}</span></div>`;
  }).join("");
  const drugSection=`<div class="dashboard-section"><h3>${isJa?"薬品カテゴリ別 (上位15)":"Drug Categories (Top 15)"}</h3><div class="dashboard-bars">${drugBars}</div></div>`;

  /* Section 4: ECVN coverage */
  const ecvnRows=Object.entries(data.ecvn_coverage||{}).map(([sp,info])=>{
    const spObj=SPECIES.find(x=>x.id===sp);
    const label=spObj?(isJa?spObj.name:spObj.nameEn):sp;
    return{label,pct:info.pct,covered:info.covered,total:info.total};
  }).sort((a,b)=>b.pct-a.pct);
  const ecvnBars=ecvnRows.map(r=>{
    return`<div class="dashboard-bar-row"><span class="bar-label">${escapeHtml(r.label)}</span><div class="bar-track"><div class="bar-fill bar-fill-ecvn" style="width:${r.pct}%"></div></div><span class="bar-value">${r.covered}/${r.total} (${r.pct}%)</span></div>`;
  }).join("");
  const ecvnSection=`<div class="dashboard-section"><h3>${isJa?"ECVN補助療法カバレッジ":"ECVN Adjunct Coverage"}</h3><div class="dashboard-bars">${ecvnBars}</div></div>`;

  /* Section 5: Emergency category breakdown */
  const emRows=Object.entries(data.emergency_categories||{}).map(([k,v])=>({cat:k,count:v})).sort((a,b)=>b.count-a.count);
  const emBars=emRows.map(r=>{
    return`<div class="dashboard-bar-row"><span class="bar-label">${escapeHtml(r.cat||"-")}</span><div class="bar-track"><div class="bar-fill bar-fill-emergency" style="width:${Math.round(r.count/(emRows[0]?.count||1)*100)}%"></div></div><span class="bar-value">${r.count}</span></div>`;
  }).join("");
  const emSection=`<div class="dashboard-section"><h3>${isJa?"緊急プロトコル カテゴリ":"Emergency Protocol Categories"}</h3><div class="dashboard-bars">${emBars}</div></div>`;

  /* Section 6: User's diagnosis history */
  const history=loadDiagnosisHistory();
  let historySection="";
  if(history.length){
    const sp_counts={};
    history.forEach(h=>{if(h.species)sp_counts[h.species]=(sp_counts[h.species]||0)+1;});
    const hRows=Object.entries(sp_counts).map(([k,v])=>({sp:k,count:v})).sort((a,b)=>b.count-a.count);
    const max=hRows[0]?.count||1;
    const hBars=hRows.map(r=>{
      const spObj=SPECIES.find(x=>x.id===r.sp);
      const label=spObj?(isJa?spObj.name:spObj.nameEn):r.sp;
      return`<div class="dashboard-bar-row"><span class="bar-label">${escapeHtml(label)}</span><div class="bar-track"><div class="bar-fill bar-fill-history" style="width:${Math.round(r.count/max*100)}%"></div></div><span class="bar-value">${r.count}</span></div>`;
    }).join("");
    historySection=`<div class="dashboard-section"><h3>${isJa?"あなたの診断履歴 ("+history.length+"件)":"Your Diagnosis History ("+history.length+" cases)"}</h3><div class="dashboard-bars">${hBars}</div><div style="margin-top:10px;text-align:right"><button class="dashboard-export-btn" data-action="csv" style="margin-right:8px;padding:6px 12px;background:var(--white);border:1px solid var(--green);color:var(--green);border-radius:6px;cursor:pointer;font-size:.78rem">📊 CSV</button><button class="dashboard-export-btn" data-action="json" style="padding:6px 12px;background:var(--white);border:1px solid var(--navy);color:var(--navy);border-radius:6px;cursor:pointer;font-size:.78rem">💾 JSON</button></div></div>`;
  }

  return overview+speciesSection+drugSection+ecvnSection+emSection+historySection;
}

// Wire history export buttons after modal content loaded
document.addEventListener("click",e=>{
  const exportBtn=e.target.closest(".dashboard-export-btn");
  if(!exportBtn)return;
  if(exportBtn.dataset.action==="csv")exportHistoryAsCSV();
  else if(exportBtn.dataset.action==="json")exportHistoryAsJSON();
});

/* --- Drug interaction rendering with severity classification --- */
function _classifyInteractionSeverity(di){
  // Honor explicit severity if present
  const sev=(di.severity||"").toLowerCase();
  if(sev==="major"||sev==="severe"||sev==="contraindicated")return"major";
  if(sev==="moderate")return"moderate";
  if(sev==="minor"||sev==="mild")return"minor";
  // Heuristic: infer from effect text keywords
  const txt=((di.effect||"")+" "+(di.effect_ja||"")).toLowerCase();
  if(/contraindicat|fatal|lethal|death|severe|life.?threatening|seizure|cardiac arrest|致死|禁忌|生命|重篤/.test(txt))return"major";
  if(/toxicity|nephrotox|hepatotox|ototox|coagulopath|bleeding|hemorrhage|hypotension|arrhythmi|qt|肝毒|腎毒|耳毒|出血|低血圧|不整脈/.test(txt))return"moderate";
  return"minor";
}

/* Resolve a drug_interactions[].drug reference (a drug id or name) to a loaded
   drug so the reference can be made navigable. Many references are drug classes
   (e.g. "aminoglycosides") with no single entry — those return null and stay
   plain text. */
function _resolveInteractionDrug(ref){
  if(!ref||typeof allDrugs==="undefined"||!Array.isArray(allDrugs)||!allDrugs.length)return null;
  const key=String(ref).trim().toLowerCase();
  if(!key)return null;
  const exact=allDrugs.find(d=>(d.id||"").toLowerCase()===key||(d.name||"").toLowerCase()===key||(d.name_ja||"").toLowerCase()===key);
  if(exact)return exact;
  /* Base-name match: formulary names carry parenthetical suffixes the interaction
     texts omit ("Enoxaparin (Lovenox)" vs ref "Enoxaparin", "Insulin (Veterinary -
     Vetsulin…)" vs ref "Insulin") and refs carry qualifiers the names don't
     ("N-acetylcysteine (oral)"). Compare with parentheticals stripped from both
     sides — still equality, never fuzzy, so class words stay plain text. */
  const base=s=>String(s||"").toLowerCase().replace(/\s*[（(].*$/,"").trim();
  const refBase=base(key);
  if(!refBase)return null;
  return allDrugs.find(d=>base(d.name)===refBase||base(d.name_ja)===refBase||refBase===(d.id||"").toLowerCase())||null;
}
/* Build the drug-name cell of one interaction tag. A reference that resolves as a
   whole becomes a single link. Compound references like "Ketoconazole/itraconazole"
   or "metoclopramide/cisapride/mosapride" name several real drugs in one cell and
   never resolve as a whole — split on "/" and link each component that is itself in
   the manual, so every named drug stays one tap away. Class references ("NSAIDs",
   "aminoglycosides") resolve nowhere and remain plain text. */
function _interactionDrugCell(ref){
  const title=currentLang==="ja"?"この薬品の詳細を開く":"Open this drug";
  const partLink=(m,label)=>`<a href="#drugs" class="interaction-drug-part drug-nav-link" data-drug="${escapeHtml(m.name||label)}" title="${title}">${escapeHtml(label)}</a>`;
  const match=_resolveInteractionDrug(ref);
  if(match)return `<a href="#drugs" class="interaction-drug drug-nav-link" data-drug="${escapeHtml(match.name||ref)}" title="${title}">${escapeHtml(ref)}</a>`;
  if(ref.indexOf("/")!==-1){
    const parts=ref.split("/");
    const resolved=parts.map(p=>_resolveInteractionDrug(p.trim()));
    if(resolved.some(Boolean)){
      const html=parts.map((p,i)=>resolved[i]?partLink(resolved[i],p):escapeHtml(p)).join("/");
      return `<span class="interaction-drug">${html}</span>`;
    }
  }
  return `<span class="interaction-drug">${escapeHtml(ref)}</span>`;
}
function renderDrugInteractionsList(interactions){
  if(!interactions||!interactions.length)return"";
  // Sort by severity: major > moderate > minor
  const order={major:0,moderate:1,minor:2};
  const sorted=[...interactions].sort((a,b)=>order[_classifyInteractionSeverity(a)]-order[_classifyInteractionSeverity(b)]);
  return sorted.map(di=>{
    const sev=_classifyInteractionSeverity(di);
    const label=currentLang==="ja"?(di.effect_ja||di.effect||""):(di.effect||di.effect_ja||"");
    const sevLabel={
      major:currentLang==="ja"?"重度":"MAJOR",
      moderate:currentLang==="ja"?"中等度":"MODERATE",
      minor:currentLang==="ja"?"軽度":"MINOR",
    }[sev]||sev.toUpperCase();
    const icon={major:"⛔",moderate:"⚠️",minor:"ℹ️"}[sev]||"";
    const ref=di.drug||"";
    // When the referenced drug is itself in the manual, make it a click target
    // that jumps to and expands that drug — one tap from "reverse with X" to X.
    const drugCell=_interactionDrugCell(ref);
    return `<span class="drug-interaction-tag severity-${sev}"><span class="severity-badge">${icon} ${sevLabel}</span>${drugCell}<span class="interaction-effect">${escapeHtml(label)}</span></span>`;
  }).join("");
}

function exportHistoryAsCSV(){
  const history=loadDiagnosisHistory();
  if(!history.length){if(typeof showToast==="function")showToast(currentLang==="ja"?"履歴なし":"No history","warning");return;}
  /* CSV header */
  const headers=["id","date","species","severity","symptom_count","symptoms","top1_name","top1_confidence","top2_name","top2_confidence","top3_name","top3_confidence"];
  const escapeCsv=s=>{const t=String(s??"");return /[",\n]/.test(t)?`"${t.replace(/"/g,'""')}"`:t;};
  const rows=history.map(h=>{
    const td=h.topDiseases||[];
    return [
      h.id,
      h.date||"",
      h.species||"",
      h.severity||"",
      (h.symptoms||[]).length,
      (h.symptoms||[]).join("|"),
      td[0]?(td[0].name||td[0].name_ja||""):"",
      td[0]?td[0].confidence:"",
      td[1]?(td[1].name||td[1].name_ja||""):"",
      td[1]?td[1].confidence:"",
      td[2]?(td[2].name||td[2].name_ja||""):"",
      td[2]?td[2].confidence:"",
    ].map(escapeCsv).join(",");
  });
  const csv="﻿"+headers.join(",")+"\n"+rows.join("\n");
  const blob=new Blob([csv],{type:"text/csv;charset=utf-8"});
  const url=URL.createObjectURL(blob);
  const a=document.createElement("a");
  a.href=url;a.download=`vetdict-history-${new Date().toISOString().slice(0,10)}.csv`;
  document.body.appendChild(a);a.click();
  setTimeout(()=>{document.body.removeChild(a);URL.revokeObjectURL(url);},300);
  trackEvent("export_history_csv",{count:history.length});
}

function exportHistoryAsJSON(){
  const history=loadDiagnosisHistory();
  if(!history.length){if(typeof showToast==="function")showToast(currentLang==="ja"?"履歴なし":"No history","warning");return;}
  const blob=new Blob([JSON.stringify({exported:new Date().toISOString(),count:history.length,cases:history},null,2)],{type:"application/json"});
  const url=URL.createObjectURL(blob);
  const a=document.createElement("a");
  a.href=url;a.download=`vetdict-history-${new Date().toISOString().slice(0,10)}.json`;
  document.body.appendChild(a);a.click();
  setTimeout(()=>{document.body.removeChild(a);URL.revokeObjectURL(url);},300);
  trackEvent("export_history_json",{count:history.length});
}

function renderHistoryPanel(){
  const history=loadDiagnosisHistory();
  if(!history.length)return"";
  const sp=id=>SPECIES.find(s=>s.id===id);
  const items=history.slice(0,10).map(h=>{
    const s=sp(h.species);
    const icon=s?s.icon:"🐾";
    const spName=s?(currentLang==="ja"?s.name:s.nameEn):(h.species||"");
    const date=new Date(h.date).toLocaleDateString(currentLang==="ja"?"ja-JP":"en-US",{month:"short",day:"numeric",hour:"2-digit",minute:"2-digit"});
    const top=h.topDiseases&&h.topDiseases[0]?(currentLang==="ja"?(h.topDiseases[0].name_ja||h.topDiseases[0].name):h.topDiseases[0].name):"";
    return`<div class="history-item" data-id="${h.id}" style="padding:8px 12px;border-bottom:1px solid var(--gray-100);cursor:pointer;font-size:.82rem"><span>${icon}</span> <strong>${escapeHtml(spName)}</strong> <span style="color:var(--gray-500)">${date}</span><br><span style="color:var(--navy)">${escapeHtml(top)}</span> <span style="color:var(--gray-400)">${h.symptoms?h.symptoms.length:0}症状</span></div>`;
  }).join("");
  return`<div class="history-panel" style="margin-top:12px"><div style="font-size:.82rem;font-weight:700;color:var(--navy);padding:8px 12px;border-bottom:2px solid var(--green)">${currentLang==="ja"?"📋 診断履歴":"📋 Diagnosis History"} <span style="font-size:.7rem;color:var(--gray-500);font-weight:400">(${history.length})</span></div>${items}<div class="history-actions" style="padding:8px 12px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap"><div style="display:flex;gap:6px;flex-wrap:wrap"><button type="button" class="history-export-csv" aria-label="${currentLang==="ja"?"CSV保存":"Export CSV"}" style="font-size:.72rem;color:var(--green);background:var(--white);border:1px solid var(--green);padding:4px 10px;border-radius:6px;cursor:pointer">${currentLang==="ja"?"📊 CSV":"📊 CSV"}</button><button type="button" class="history-export-json" aria-label="${currentLang==="ja"?"JSON保存":"Export JSON"}" style="font-size:.72rem;color:var(--navy);background:var(--white);border:1px solid var(--navy);padding:4px 10px;border-radius:6px;cursor:pointer">${currentLang==="ja"?"💾 JSON":"💾 JSON"}</button></div><button type="button" class="history-clear-btn" aria-label="${currentLang==="ja"?"診断履歴をすべて削除":"Clear diagnosis history"}" style="font-size:.72rem;color:var(--gray-400);background:none;border:none;cursor:pointer;text-decoration:underline">${currentLang==="ja"?"履歴をクリア":"Clear history"}</button></div></div>`;
}

function attachHistoryHandlers(container){
  container.querySelectorAll(".history-item").forEach(item=>{
    item.addEventListener("click",()=>{
      const id=Number(item.dataset.id);
      const history=loadDiagnosisHistory();
      const entry=history.find(h=>h.id===id);
      if(!entry)return;
      if(entry.species&&entry.species!==currentSpecies)selectSpecies(entry.species);
      if(entry.symptoms&&entry.symptoms.length){
        selectedSymptoms.clear();
        entry.symptoms.forEach(s=>selectedSymptoms.add(s));
        renderSelectedSymptoms();
        renderSymptomList(symptomData);
        const analyzeBtn=document.getElementById("analyzeBtn");
        if(analyzeBtn){analyzeBtn.disabled=false;analyzeBtn.click();}
      }
    });
  });
  const clearBtn=container.querySelector(".history-clear-btn");
  if(clearBtn){clearBtn.addEventListener("click",e=>{
    e.stopPropagation();
    let prev=null;
    try{prev=lsGet("vetdict-history");}catch(_){}
    try{lsRemove("vetdict-history");}catch(_){}
    const panel=container.querySelector(".history-panel");
    if(panel)panel.remove();
    if(typeof showToast==="function"){
      const msg=currentLang==="ja"?"履歴をクリアしました":"History cleared";
      const undoLabel=currentLang==="ja"?"元に戻す":"Undo";
      showToast(msg,"success",5000,prev?{label:undoLabel,onClick:()=>{
        try{lsSet("vetdict-history",prev);}catch(_){}
        const resultsArea=document.getElementById("resultsArea");
        if(resultsArea&&!resultsArea.querySelector(".history-panel")){
          const tmp=document.createElement("div");tmp.innerHTML=renderHistoryPanel();
          while(tmp.firstChild)resultsArea.appendChild(tmp.firstChild);
          attachHistoryHandlers(resultsArea);
        }
      }}:null);
    }
  });}
  const csvBtn=container.querySelector(".history-export-csv");
  if(csvBtn)csvBtn.addEventListener("click",e=>{e.stopPropagation();exportHistoryAsCSV();});
  const jsonBtn=container.querySelector(".history-export-json");
  if(jsonBtn)jsonBtn.addEventListener("click",e=>{e.stopPropagation();exportHistoryAsJSON();});
}

/* Resolve a prevalence name (e.g. "Gout (Articular)") to the actual browsable
   disease name in the loaded DB list, so navigation opens the right entry even
   when the prevalence label differs from the canonical name. Conservative — only
   confident matches (exact, identical token set, or a unique substring either
   way) are remapped; otherwise the original name is returned so we never open
   the wrong disease. Returns the resolved name to search for. */
function _resolveCommonDiseaseName(name){
  const q=(name||"").trim();
  if(!q||!Array.isArray(allDiseases)||!allDiseases.length)return q;
  const norm=s=>(s||"").toLowerCase();
  const tokset=s=>norm(s).split(/[^a-z0-9]+/).filter(Boolean).sort().join(" ");
  const ql=norm(q),qt=tokset(q);
  // 1. exact name / name_ja
  let hit=allDiseases.find(d=>norm(d.name)===ql||norm(d.name_ja)===ql);
  // 2. identical token set (handles word-order flips like "Gout (Articular)" ↔ "Articular Gout")
  if(!hit&&qt)hit=allDiseases.find(d=>tokset(d.name)===qt);
  // 3. unique substring match either direction (handles suffixes like "(CKD)"/"(BPH)")
  if(!hit){
    const cand=allDiseases.filter(d=>{const n=norm(d.name);return n&&(n.includes(ql)||ql.includes(n));});
    if(cand.length===1)hit=cand[0];
  }
  return hit?hit.name:q;
}
/* Delegate clicks on common-disease chips to the disease DB detail. Attached
   once per container (guard) so re-renders never stack listeners. */
function _attachCommonDiseaseNav(container){
  if(!container||container.dataset.cdNav)return;
  container.dataset.cdNav="1";
  container.addEventListener("click",function(e){
    const btn=e.target.closest(".common-disease-tag");
    if(btn&&btn.dataset.disease){e.preventDefault();navigateToDiseaseDb(_resolveCommonDiseaseName(btn.dataset.disease));}
  });
}
function loadCommonDiseases(species){
  const area=document.getElementById("commonDiseasesArea");
  if(!area||!species)return;
  fetchWithTimeout(`/api/species/${encodeURIComponent(species)}/common-diseases`).then(r=>r.json()).then(data=>{
    if(species!==currentSpecies)return;
    const diseases=data.common_diseases||[];
    if(!diseases.length){area.innerHTML="";return;}
    const veryCommon=diseases.filter(d=>d.prevalence==="very_common");
    const common=diseases.filter(d=>d.prevalence==="common");
    const renderList=(list,cls)=>list.map(d=>{
      const name=currentLang==="ja"?(d.name_ja||d.name):d.name;
      const sub=currentLang==="ja"?d.name:(d.name_ja||"");
      const inner=`${escapeHtml(name)}${sub?` <span class="common-disease-sub">${escapeHtml(sub)}</span>`:""}`;
      /* Each disease opens its full entry in the disease DB (species already
         loaded there) — one tap from "common in this species" to the detail.
         data-disease carries the canonical English name; the click handler
         resolves it against the browsable list before navigating. */
      return `<button type="button" class="common-disease-tag ${cls}" data-disease="${escapeHtml(d.name||name)}" title="${currentLang==="ja"?"疾患の詳細を開く":"Open disease details"}">${inner}</button>`;
    }).join("");
    area.innerHTML=`<div class="common-diseases-section">
      <div class="common-diseases-header">${currentLang==="ja"?"📋 この動物種でよくみられる疾患":"📋 Common diseases in this species"}</div>
      ${veryCommon.length?`<div class="common-diseases-group"><span class="common-diseases-tier tier-very-common">${currentLang==="ja"?"非常に多い":"Very Common"}</span>${renderList(veryCommon,"tag-very-common")}</div>`:""}
      ${common.length?`<div class="common-diseases-group"><span class="common-diseases-tier tier-common">${currentLang==="ja"?"多い":"Common"}</span>${renderList(common,"tag-common")}</div>`:""}
      <div class="common-diseases-hint">${currentLang==="ja"?"※ 疾患をタップすると詳細を表示。鑑別診断の参考としてご活用ください":"※ Tap a disease to view details. Use as reference for differential diagnosis"}</div>
    </div>`;
    _attachCommonDiseaseNav(area);
  }).catch(()=>{if(area)area.innerHTML="";});
}

function loadBreedEcology(species,breedId){
  const area=document.getElementById("breedEcologyArea");
  if(!area||!species)return;
  fetchWithTimeout(`/api/breeds/${encodeURIComponent(species)}`).then(r=>r.ok?r.json():Promise.reject(new Error("HTTP "+r.status))).then(data=>{
    const breeds=data.breeds||[];
    const breed=breedId?breeds.find(b=>b.id===breedId):null;
    const eco=breed&&breed.ecology?breed.ecology:null;
    if(!eco){area.innerHTML="";return;}
    const bName=currentLang==="ja"?(breed.name_ja||breed.name):breed.name;
    const rows=[];
    if(eco.lifespan)rows.push({icon:"⏱",label:currentLang==="ja"?"平均寿命":"Lifespan",val:`${eco.lifespan.min}–${eco.lifespan.max} ${eco.lifespan.unit==="years"?(currentLang==="ja"?"年":"yrs"):eco.lifespan.unit}`});
    if(eco.weight)rows.push({icon:"⚖️",label:currentLang==="ja"?"体重":"Weight",val:`${eco.weight.min}–${eco.weight.max} ${eco.weight.unit}`});
    if(eco.temperature)rows.push({icon:"🌡",label:currentLang==="ja"?"適正温度":"Temperature",val:`${eco.temperature.min}–${eco.temperature.max}${eco.temperature.unit}`});
    if(eco.humidity)rows.push({icon:"💧",label:currentLang==="ja"?"適正湿度":"Humidity",val:`${eco.humidity.min}–${eco.humidity.max}${eco.humidity.unit}`});
    const diet=currentLang==="ja"?(eco.diet_ja||eco.diet||""):(eco.diet||eco.diet_ja||"");
    const housing=currentLang==="ja"?(eco.housing_ja||eco.housing||""):(eco.housing||eco.housing_ja||"");
    const notes=currentLang==="ja"?(eco.notes_ja||eco.notes||""):(eco.notes||eco.notes_ja||"");
    area.innerHTML=`<div class="breed-ecology-section">
      <div class="breed-ecology-header">🐾 ${bName} ${currentLang==="ja"?"の生態・飼育環境":"Ecology & Husbandry"}</div>
      <div class="breed-ecology-grid">${rows.map(r=>`<div class="breed-ecology-item"><span class="breed-ecology-icon">${r.icon}</span><span class="breed-ecology-label">${r.label}</span><span class="breed-ecology-val">${r.val}</span></div>`).join("")}</div>
      ${diet?`<div class="breed-ecology-field"><strong>${currentLang==="ja"?"食事":"Diet"}:</strong> ${escapeHtml(diet)}</div>`:""}
      ${housing?`<div class="breed-ecology-field"><strong>${currentLang==="ja"?"飼育環境":"Housing"}:</strong> ${escapeHtml(housing)}</div>`:""}
      ${notes?`<div class="breed-ecology-field"><strong>${currentLang==="ja"?"特記事項":"Notes"}:</strong> ${escapeHtml(notes)}</div>`:""}
    </div>`;
  }).catch(()=>{if(area)area.innerHTML="";});
}

function renderMissingKeySymptoms(d,data){
  const missingKeys=d.missing_key_symptoms||[];
  if(!missingKeys.length)return "";
  const symNames=data.symptom_names||{};
  const items=missingKeys.map(s=>{
    const n=symNames[s];
    if(!n)return `<span class="missing-sym-tag">${s}</span>`;
    const label=currentLang==="ja"?`${n.ja} <span class="missing-sym-sub">${n.en}</span>`:`${n.en} <span class="missing-sym-sub">${n.ja}</span>`;
    return `<span class="missing-sym-tag">${label}</span>`;
  }).join("");
  const title=currentLang==="ja"?"確認すべき症状（未報告）":"Key symptoms to check (not reported)";
  return `<div class="detail-missing-symptoms"><div class="detail-missing-header">\u{1F50E} ${title}</div><div class="detail-missing-list">${items}</div><div class="detail-missing-hint">${currentLang==="ja"?"これらの症状の有無を確認すると、鑑別精度が向上します。":"Checking for these symptoms will improve diagnostic accuracy."}</div></div>`;
}

function renderScoringDetail(d){
  const sd=d.scoring_detail;
  if(!sd)return "";
  const pctBar=(val,label,color)=>{
    const w=Math.min(Math.round(val*100),100);
    return `<div class="score-row"><span class="score-label">${label}</span><div class="score-bar-track"><div class="score-bar-fill" style="width:${w}%;background:${color}"></div></div><span class="score-value">${w}%</span></div>`;
  };
  const recallLabel=currentLang==="ja"?"症状一致度":"Symptom Recall";
  const coverageLabel=currentLang==="ja"?"疾患カバレッジ":"Disease Coverage";
  let html=`<div class="detail-scoring"><div class="detail-scoring-header">\u{1F9E0} ${currentLang==="ja"?"診断根拠スコア":"Diagnostic Evidence Score"}</div>`;
  html+=pctBar(sd.weighted_recall||0,recallLabel,"#22c55e");
  html+=pctBar(sd.coverage||0,coverageLabel,"#3b82f6");
  const badges=[];
  if(sd.cluster_boost&&sd.cluster_boost>1)badges.push(`<span class="score-badge boost">${currentLang==="ja"?"病徴パターン一致":"Pathognomonic Match"} +${Math.round((sd.cluster_boost-1)*100)}%</span>`);
  if(sd.negative_penalty&&sd.negative_penalty<1)badges.push(`<span class="score-badge penalty">${currentLang==="ja"?"欠如症状ペナルティ":"Missing Symptom Penalty"} -${Math.round((1-sd.negative_penalty)*100)}%</span>`);
  if(sd.specificity_bonus&&sd.specificity_bonus>0)badges.push(`<span class="score-badge boost">${currentLang==="ja"?"高特異度ボーナス":"High Specificity Bonus"} +${Math.round(sd.specificity_bonus*100)}%</span>`);
  if(sd.prevalence_prior&&sd.prevalence_prior!==1)badges.push(`<span class="score-badge ${sd.prevalence_prior>1?"boost":"penalty"}">${currentLang==="ja"?"有病率調整":"Prevalence Adj."} ${sd.prevalence_prior>1?"+":""}${Math.round((sd.prevalence_prior-1)*100)}%</span>`);
  if(badges.length)html+=`<div class="score-badges">${badges.join("")}</div>`;
  html+=`</div>`;
  return html;
}

/* Map disease name/category to anesthesia condition tags */
const DISEASE_ANESTHESIA_MAP={
  /* Keywords in disease name → condition tags */
  "cardiac":"cardiac_disease","heart":"cardiac_disease","cardiomyopathy":"cardiomyopathy",
  "hcm":"cat_hcm","dcm":"cardiac_disease","valve":"cardiac_disease","stenosis":"cardiac_disease",
  "arrhythmia":"cardiac_disease","bradycardia":"bradycardia",
  "renal":"renal_disease","kidney":"renal_disease","ckd":"ckd","nephro":"renal_disease",
  "hepatic":"hepatic_disease","liver":"hepatic_disease","lipidosis":"hepatic_lipidosis",
  "seizure":"seizure","epilep":"epilepsy","convulsion":"seizure",
  "gastric dilatation":"gdv","gdv":"gdv","bloat":"gdv",
  "diabetes":"diabetes","diabetic":"diabetes","insulinoma":"insulinoma",
  "coagulo":"coagulopathy","thrombocyto":"thrombocytopenia","dic":"dic","hemophilia":"coagulopathy",
  "brachycephalic":"brachycephalic","短頭":"brachycephalic",
  "laryngeal":"laryngeal_paralysis","tracheal collapse":"upper_airway_obstruction",
  "pregnancy":"pregnancy","dystocia":"pregnancy","pyometra":"pregnancy",
  "腎":"renal_disease","心":"cardiac_disease","肝":"hepatic_disease",
  "てんかん":"epilepsy","痙攣":"seizure","糖尿":"diabetes",
  "胃拡張":"gdv","妊娠":"pregnancy","難産":"pregnancy",
};
function renderAnesthesiaConsiderations(d){
  if(!anesthesiaContraRules||!anesthesiaContraRules.length)return"";
  const name=((d.name||"")+" "+(d.name_ja||"")).toLowerCase();
  /* Find matching condition tags from disease name */
  const tags=new Set();
  for(const[kw,tag]of Object.entries(DISEASE_ANESTHESIA_MAP)){
    if(name.includes(kw.toLowerCase()))tags.add(tag);
  }
  if(!tags.size)return"";
  /* Check all rules against these tags + species */
  const sp=(currentSpecies||"").toLowerCase();
  const allTags=new Set([...tags]);
  if(sp)allTags.add(sp);
  const warnings=[];
  const seen=new Set();
  for(const rule of anesthesiaContraRules){
    const condMatch=rule.conditions.some(c=>allTags.has(c.toLowerCase()));
    if(!condMatch)continue;
    const key=rule.drug_patterns[0]+"|"+rule.severity;
    if(seen.has(key))continue;
    seen.add(key);
    warnings.push(rule);
  }
  if(!warnings.length)return"";
  const sevColors={contraindicated:"#dc2626",caution:"#ea580c",monitor:"#ca8a04"};
  const sevIcons={contraindicated:"⛔",caution:"⚠️",monitor:"🔍"};
  const sevLabels={contraindicated:t("anesthesiaContraindicated"),caution:t("anesthesiaCaution"),monitor:t("anesthesiaMonitorExtra")};
  const title=currentLang==="ja"?"🏥 この疾患の麻酔注意事項":"🏥 Anesthesia Considerations for This Condition";
  let html=`<div class="detail-anesthesia-notes" style="margin-top:10px;padding:10px 14px;background:#fffbeb;border:1px solid #fde68a;border-radius:8px"><strong style="font-size:.84rem">${title}</strong><div style="margin-top:6px;display:flex;flex-direction:column;gap:4px">`;
  warnings.slice(0,6).forEach(w=>{
    const msg=currentLang==="ja"?(w.message_ja||w.message_en):(w.message_en||w.message_ja);
    /* Patterns that resolve in the drug dictionary (server-annotated drug_links)
       become one-tap links to the exact formulary entry; class terms ("NSAIDs")
       and discontinued agents stay plain text. */
    const linkByPattern={};
    (w.drug_links||[]).forEach(l=>{linkByPattern[l.pattern]=l;});
    const drugTitle=currentLang==="ja"?"この薬品の用量・詳細を開く":"Open this drug's dosage";
    const drugs=w.drug_patterns.slice(0,3).map(p=>{
      const l=linkByPattern[p];
      if(!l)return escapeHtml(p);
      return `<a href="#drugs" class="drug-nav-link anesthesia-contra-drug" data-drug="${escapeHtml(l.name||p)}" title="${drugTitle}">${escapeHtml(p)}</a>`;
    }).join(", ");
    const sev=w.severity;
    html+=`<div style="font-size:.8rem;padding:4px 0;border-bottom:1px dotted #fde68a"><span class="anesthesia-contra-badge" style="background:${sevColors[sev]||"#ea580c"}">${sevIcons[sev]||"⚠️"} ${escapeHtml(sevLabels[sev]||sev)}</span> <strong>${drugs}</strong>: ${escapeHtml(msg)}</div>`;
  });
  const protoLabel=currentLang==="ja"?"💉 この動物種の麻酔プロトコルを見る":"💉 View anesthesia protocols for this species";
  html+=`</div><div style="margin-top:8px"><a href="#anesthesia" class="anesthesia-nav-link" data-species="${escapeHtml(currentSpecies||"")}" style="font-size:.8rem;color:var(--navy);font-weight:600;text-decoration:none">${protoLabel} →</a></div></div>`;
  return html;
}
/* Disease → emergency-protocol cross link (2026-08). Mirrors the
   disease → anesthesia considerations pattern: when a viewed disease matches a
   緊急対応 protocol, render a one-tap jump that opens that exact protocol.
   Species arrays mirror api/emergency_protocols.py (kept in sync by test) so a
   dog/cat-dosed protocol is never offered for a species it does not cover. */
const DISEASE_EMERGENCY_MAP=[
  [/胃拡張捻転|gastric dilatation[- ]?volvulus|\bGDV\b/i,"gdv",["dog"]],
  [/アナフィラキシー|蕁麻疹|血管性浮腫|anaphylaxis|urticaria|angioedema/i,"anaphylaxis",["dog","cat","horse","rabbit","ferret"]],
  [/てんかん重積|status epilepticus/i,"status_epilepticus",["dog","cat"]],
  [/低血糖|インスリノーマ|hypoglycemia|insulinoma/i,"hypoglycemia",["dog","cat","ferret"]],
  [/熱中症|heat ?stroke/i,"heatstroke",["dog","cat"]],
  [/尿道閉塞|尿路閉塞|尿道栓子|urethral (?:obstruction|plug)|urinary obstruction/i,"feline_urinary_obstruction",["cat"]],
  [/子宮蓄膿症|pyometra/i,"pyometra",["dog","cat"]],
  [/気胸|pneumothorax/i,"pneumothorax",["dog","cat"]],
  [/チョコレート中毒|chocolate (?:toxicosis|poisoning)/i,"chocolate_toxicosis",["dog"]],
  [/キシリトール|xylitol/i,"xylitol_toxicosis",["dog"]],
  [/抗凝固性殺鼠剤|殺鼠剤中毒|rodenticide/i,"anticoagulant_rodenticide",["dog","cat"]],
  [/ケトアシドーシス|\bDKA\b/i,"dka",["dog","cat"]],
  [/アジソン|副腎皮質機能低下|hypoadrenocorticism|addison/i,"addisonian_crisis",["dog","cat"]],
  [/難産|dystocia/i,"dystocia",["dog","cat"]],
  [/ユリ中毒|lily (?:toxicosis|poisoning)/i,"lily_toxicosis_cat",["cat"]],
  [/肺水腫|うっ血性心不全|congestive heart failure|pulmonary edema/i,"acute_chf",["dog","cat"]],
  [/敗血症(?!性関節)|sepsis|septic shock|septic[ae]emia/i,"sepsis_septic_shock",["dog","cat"]],
  [/マムシ咬傷|mamushi/i,"mamushi_envenomation",["dog","cat"]],
  [/子癇|産褥テタニー|eclampsia|puerperal tetany/i,"postpartum_eclampsia",["dog","cat"]],
  [/急性腎障害|急性腎不全|acute kidney injury|acute renal failure/i,"aki",["dog","cat"]],
  [/ブドウ・レーズン中毒|grape.{0,10}raisin toxicosis/i,"aki",["dog"]],
  [/レプトスピラ|leptospirosis/i,"aki",["dog"]],
  [/喉頭麻痺|気管虚脱|短頭種気道|上気道閉塞|laryngeal paralysis|tracheal collapse|brachycephalic airway|airway obstruction/i,"respiratory_failure",["dog","cat","rabbit"]],
  [/血管肉腫|脾破裂|hemangiosarcoma|splenic rupture/i,"hemorrhagic_shock",["dog","cat"]],
  [/肺血栓塞栓|pulmonary thromboembolism|\bARDS\b/i,"ards_pulmonary_thromboembolism",["dog","cat"]],
];
function _emergencyProtoForDisease(d,sp){
  const name=((d.name||"")+" "+(d.name_ja||""));
  for(const[re,proto,species]of DISEASE_EMERGENCY_MAP){
    if(re.test(name)&&species.includes(sp))return proto;
  }
  return null;
}
function renderEmergencyCrossLink(d){
  const sp=currentSpecies||"dog";
  const proto=_emergencyProtoForDisease(d,sp);
  if(!proto)return"";
  const label=currentLang==="ja"?"🚨 この疾患の緊急対応プロトコルを開く":"🚨 Open the emergency protocol for this condition";
  return `<div style="margin-top:8px"><a href="#emergency" class="emergency-nav-link" data-proto="${escapeHtml(proto)}" style="font-size:.8rem;color:#dc2626;font-weight:700;text-decoration:none">${label} →</a></div>`;
}
/* 疾患→臨床計算機のワンタップ導線（計算機→疾患の逆方向は既存 — チョコ計算機の
   「疾患エントリを開く」）。判定計算がそのまま次のアクションになる疾患のみ:
   チョコレート中毒→摂取量リスク計算、CKD→IRISステージング（犬猫で検証された
   スケールのため種ゲート）。マップが解決しない疾患にはボタン自体を出さない。 */
const DISEASE_CALC_MAP=[
  [/チョコレート中毒|chocolate (?:toxicosis|poisoning)/i,"choco",["dog"],
   {ja:"🧮 チョコレート中毒計算機でリスク評価",en:"🧮 Estimate risk with the chocolate calculator"}],
  [/慢性腎臓病|chronic kidney disease|\bCKD\b/i,"iris",["dog","cat"],
   {ja:"🧮 IRIS CKDステージングを開く",en:"🧮 Open IRIS CKD staging"}],
  // 化学療法が mg/m² 換算の腫瘍群（CHOP・ビンブラスチン・ドキソルビシン・カルボプラチン等）
  // → BSA計算機。用量計算がそのまま次のアクションになる（2026-09 第53弾）
  [/リンパ腫|lymphoma|肥満細胞腫|mast cell tumou?r|骨肉腫|osteosarcoma|血管肉腫|hemangiosarcoma|メラノーマ|melanoma/i,"bsa",["dog","cat"],
   {ja:"🧮 BSA（体表面積）計算機を開く — mg/m²換算",en:"🧮 Open BSA calculator for mg/m² chemo dosing"}],
];
function _calcTabForDisease(d,sp){
  const name=((d.name||d.name_en||"")+" "+(d.name_ja||""));
  for(const[re,tab,species,labels]of DISEASE_CALC_MAP){
    if(re.test(name)&&species.includes(sp))return{tab,labels};
  }
  return null;
}
function renderCalculatorCrossLink(d,sp){
  const hit=_calcTabForDisease(d,sp||currentSpecies||"dog");
  if(!hit)return"";
  const label=currentLang==="ja"?hit.labels.ja:hit.labels.en;
  return `<div style="margin-top:8px"><a href="#drugs" class="calc-nav-link" data-calctab="${escapeHtml(hit.tab)}" style="font-size:.8rem;color:#b45309;font-weight:700;text-decoration:none">${label} →</a></div>`;
}
/* Chat candidate cards (free chat + guided final results): when a ranked
   disease is an emergency-class condition (GDV, urethral obstruction, heat
   stroke…), surface a one-tap link to the matching 緊急対応 protocol. The
   checker results and DB detail already have this pivot; chat was the one
   surface where a minute-level emergency ranked #1 with no direct route. */
function _chatEmergencyLink(nameEn,nameJa,sp){
  if(typeof _emergencyProtoForDisease!=="function")return"";
  const proto=_emergencyProtoForDisease({name:nameEn||"",name_ja:nameJa||""},sp||"dog");
  if(!proto)return"";
  const label=currentLang==="ja"?"🚨 緊急対応プロトコルを開く":"🚨 Open emergency protocol";
  return `<div class="chat-disease-nav"><a href="#emergency" class="emergency-nav-link" data-proto="${escapeHtml(proto)}" style="color:#dc2626;font-weight:700">${label} →</a></div>`;
}
/* チャット候補カード→臨床計算機（チョコ中毒のリスク帯計算・CKDのIRISステージング）。
   摂取量の申告でチョコレート中毒が1位に出た瞬間、次のアクションは量からのリスク
   計算そのもの — dead end にしない（renderCalculatorCrossLink のチャット版）。 */
function _chatCalcLink(nameEn,nameJa,sp){
  if(typeof _calcTabForDisease!=="function")return"";
  const hit=_calcTabForDisease({name:nameEn||"",name_ja:nameJa||""},sp||"dog");
  if(!hit)return"";
  const label=currentLang==="ja"?hit.labels.ja:hit.labels.en;
  return `<div class="chat-disease-nav"><a href="#drugs" class="calc-nav-link" data-calctab="${escapeHtml(hit.tab)}" style="color:#b45309;font-weight:700">${label} →</a></div>`;
}
/* ===== n8n×AI連携（第84弾）: AIセカンドオピニオン + 症例フィードバックループ =====
   n8n ワークフロー（→ Claude API）への橋渡し。セカンドオピニオンはサーバーが
   N8N_SECOND_OPINION_URL を構成した時だけ /api/n8n/status が有効を返し、
   ボタンが現れる（未構成デプロイでは一切UIを出さない dead-UI ゼロ設計）。
   フィードバック（この疾患で確定した）はローカルSQLiteで完結するため常時表示し、
   確定診断がランク外だった症例 = 診断エンジンの改善対象として蓄積される。 */
let _n8nStatusP=null;
function ensureN8nStatus(){
  if(_n8nStatusP)return _n8nStatusP;
  _n8nStatusP=fetchWithTimeout("/api/n8n/status",{},8000)
    .then(r=>r.ok?r.json():{enabled:false,features:{}})
    .catch(()=>{_n8nStatusP=null;return{enabled:false,features:{}};});
  return _n8nStatusP;
}
function _aiSecondOpinionBlock(source,species,ids,cands){
  const idStr=(ids||[]).filter(Boolean).slice(0,40).join(",");
  const candJson=JSON.stringify((cands||[]).slice(0,5));
  const label=currentLang==="ja"?"🤖 AIセカンドオピニオンを求める（β）":"🤖 Ask AI second opinion (beta)";
  return `<div class="ai-so-wrap ai-so-hidden" data-source="${escapeHtml(source)}" data-species="${escapeHtml(species||"")}" data-ids="${escapeHtml(idStr)}" data-cands="${escapeHtml(candJson)}"><button type="button" class="ai-so-btn">${label}</button><div class="ai-so-out" aria-live="polite"></div></div>`;
}
function revealAiSecondOpinion(root){
  if(!root)return;
  ensureN8nStatus().then(st=>{
    if(st&&st.features&&st.features.second_opinion){
      root.querySelectorAll(".ai-so-wrap.ai-so-hidden").forEach(el=>el.classList.remove("ai-so-hidden"));
    }
  });
}
function runAiSecondOpinion(btn){
  const wrap=btn.closest(".ai-so-wrap");
  if(!wrap||btn.disabled)return;
  const out=wrap.querySelector(".ai-so-out");
  let cands=[];
  try{cands=JSON.parse(wrap.dataset.cands||"[]");}catch(e){cands=[];}
  const payload={
    species:wrap.dataset.species||currentSpecies||"dog",
    lang:currentLang,
    source:wrap.dataset.source||"checker",
    symptoms:(wrap.dataset.ids||"").split(",").filter(Boolean),
    candidates:cands
  };
  const origLabel=btn.textContent;
  btn.disabled=true;
  btn.textContent=currentLang==="ja"?"🤖 AIが検討中…（最大60秒ほどかかります）":"🤖 AI is reviewing… (may take up to 60s)";
  trackEvent("ai_second_opinion",{species:payload.species,source:payload.source,symptom_count:payload.symptoms.length});
  fetchWithTimeout("/api/n8n/second-opinion",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)},120000)
    .then(r=>r.json().then(j=>({ok:r.ok,j})))
    .then(({ok,j})=>{
      if(!ok||!j.opinion)throw new Error((currentLang==="ja"?j.message_ja:j.message_en)||j.error||"error");
      const disclaimer=currentLang==="ja"?(j.disclaimer_ja||""):(j.disclaimer_en||"");
      if(out)out.innerHTML=`<div class="ai-opinion-box" role="note"><div class="ai-opinion-head">🤖 ${currentLang==="ja"?"AIセカンドオピニオン":"AI second opinion"}</div><div class="ai-opinion-body">${escapeHtml(j.opinion)}</div>${disclaimer?`<div class="ai-opinion-disclaimer">⚠️ ${escapeHtml(disclaimer)}</div>`:""}</div>`;
      btn.remove();
    })
    .catch(err=>{
      btn.disabled=false;btn.textContent=origLabel;
      const msg=String(err&&err.message||"")||(currentLang==="ja"?"エラーが発生しました":"An error occurred");
      if(typeof showToast==="function")showToast(msg,"error");
      if(out)out.innerHTML=`<div class="ai-opinion-error">${escapeHtml(msg)}</div>`;
    });
}
function _caseFeedbackChip(source,species,ids,nameEn,nameJa,rank){
  if(!(nameEn||nameJa))return"";
  const idStr=(ids||[]).filter(Boolean).slice(0,40).join(",");
  const label=currentLang==="ja"?"✓ この疾患で確定した":"✓ Confirmed diagnosis";
  return `<div class="case-fb-wrap"><button type="button" class="case-fb-btn" data-source="${escapeHtml(source)}" data-species="${escapeHtml(species||"")}" data-ids="${escapeHtml(idStr)}" data-name="${escapeHtml(nameEn||"")}" data-nameja="${escapeHtml(nameJa||"")}" data-rank="${rank||""}">${label}</button></div>`;
}
/* 候補に無い病気で確定した時の記録欄。候補カードのチップだけでは、エンジンが
   まったく挙げられなかった症例（いちばん直すべき外れ）が残らないため。
   入力名が表示中の候補と同じなら、その順位で記録する。 */
let _cfoSeq=0;
function _caseFeedbackOther(source,species,ids,cands){
  const idStr=(ids||[]).filter(Boolean).slice(0,40).join(",");
  const names=(cands||[]).slice(0,60).map(c=>[c.name||c.name_en||"",c.name_ja||""]);
  const ja=currentLang==="ja";
  const uid="cfo"+(++_cfoSeq);
  return `<details class="case-fb-other" data-source="${escapeHtml(source)}" data-species="${escapeHtml(species||"")}" data-ids="${escapeHtml(idStr)}" data-cands="${escapeHtml(JSON.stringify(names))}"><summary>${ja?"候補に無い病気で確定した":"Confirmed a disease not listed here"}</summary><div class="case-fb-other-body"><label for="${uid}">${ja?"確定した病名":"Confirmed disease"}</label><div class="case-fb-other-row"><input type="text" id="${uid}" class="case-fb-other-input" list="${uid}l" maxlength="120" autocomplete="off" placeholder="${ja?"例: 胆嚢粘液嚢腫":"e.g. Gallbladder mucocele"}"><button type="button" class="case-fb-other-btn">${ja?"記録する":"Record"}</button></div><datalist id="${uid}l"></datalist><p class="case-fb-other-note">${ja?"病名だけを入れてください。飼い主さんや動物の名前は書かないでください。":"Enter the disease name only. Do not include owner or patient names."}</p></div></details>`;
}
let _cfoTimer=null;
document.addEventListener("input",e=>{
  const inp=e.target;
  if(!inp||!inp.classList||!inp.classList.contains("case-fb-other-input"))return;
  clearTimeout(_cfoTimer);
  const q=inp.value.trim();
  if(q.length<2)return;
  _cfoTimer=setTimeout(()=>{
    const box=inp.closest(".case-fb-other");
    if(!box)return;
    fetchWithTimeout(`/api/diseases?q=${encodeURIComponent(q)}&limit=8&species=${encodeURIComponent(box.dataset.species||"dog")}`).then(r=>r.json()).then(j=>{
      const dl=box.querySelector("datalist");
      if(!dl||inp.value.trim()!==q)return;
      dl._items=(j&&j.diseases)||[];
      dl.innerHTML=dl._items.map(d=>`<option value="${escapeHtml(currentLang==="ja"?(d.name_ja||d.name||""):(d.name||d.name_ja||""))}"></option>`).join("");
    }).catch(()=>{});
  },250);
});
document.addEventListener("keydown",e=>{
  if(e.key!=="Enter"||e.isComposing||!e.target.classList||!e.target.classList.contains("case-fb-other-input"))return;
  e.preventDefault();
  const b=e.target.closest(".case-fb-other").querySelector(".case-fb-other-btn");
  if(b)b.click();
});
document.addEventListener("click",e=>{
  const btn=e.target&&e.target.closest?e.target.closest(".case-fb-other-btn"):null;
  if(!btn||btn.disabled)return;
  e.preventDefault();
  const box=btn.closest(".case-fb-other");
  const inp=box.querySelector(".case-fb-other-input");
  const typed=inp.value.trim();
  if(!typed){inp.focus();return;}
  const same=x=>x&&x.trim().toLowerCase()===typed.toLowerCase();
  let cands=[];
  try{cands=JSON.parse(box.dataset.cands||"[]");}catch(err){cands=[];}
  const idx=cands.findIndex(c=>same(c[0])||same(c[1]));
  const items=box.querySelector("datalist")._items||[];
  const hit=items.find(d=>same(d.name)||same(d.name_ja));
  const nameEn=idx>=0?cands[idx][0]:(hit?hit.name:"");
  const nameJa=idx>=0?cands[idx][1]:(hit?hit.name_ja:"");
  btn.disabled=true;
  _sendCaseFeedback({source:box.dataset.source,species:box.dataset.species,ids:box.dataset.ids,name:nameEn||nameJa||typed,nameja:nameJa||"",rank:idx>=0?idx+1:null})
    .then(()=>{
      const done=document.createElement("div");
      done.className="case-fb-done";
      done.setAttribute("role","status");
      done.textContent=currentLang==="ja"?`✓ 「${typed}」で記録しました（精度改善に活用されます）`:`✓ Recorded "${typed}" — used to improve accuracy`;
      box.replaceWith(done);
    })
    .catch(()=>{btn.disabled=false;_caseFeedbackFailed();});
});
function _caseFeedbackFailed(){
  if(typeof showToast==="function")showToast(currentLang==="ja"?"記録に失敗しました。もう一度お試しください":"Could not record feedback","error");
}
function _sendCaseFeedback(f){
  const payload={
    species:f.species||currentSpecies||"dog",
    symptoms:(f.ids||"").split(",").filter(Boolean),
    diagnosis:f.name||f.nameja||"",
    diagnosis_ja:f.nameja||"",
    rank:f.rank||null,
    outcome:"confirmed",
    source:f.source||"checker",
    lang:currentLang
  };
  trackEvent("case_feedback",{species:payload.species,source:payload.source,rank:payload.rank||0});
  return fetchWithTimeout("/api/n8n/case-feedback",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)},15000)
    .then(r=>r.ok?r.json():Promise.reject(new Error("http")));
}
function handleCaseFeedback(btn){
  if(btn.disabled)return;
  btn.disabled=true;
  const d=btn.dataset;
  _sendCaseFeedback({source:d.source,species:d.species,ids:d.ids,name:d.name,nameja:d.nameja,rank:d.rank?parseInt(d.rank,10):null})
    .then(()=>{
      const done=document.createElement("span");
      done.className="case-fb-done";
      done.textContent=currentLang==="ja"?"✓ 記録しました（精度改善に活用されます）":"✓ Recorded — used to improve accuracy";
      btn.replaceWith(done);
    })
    .catch(()=>{btn.disabled=false;_caseFeedbackFailed();});
}

/* Reverse of DISEASE_EMERGENCY_MAP: each emergency protocol links back to the
   full disease-DB entry (pathophysiology, complete treatment, related drugs,
   and from there the 鑑別チェック / anesthesia pivots). Names are exact served
   base names verified against the DB so openDiseaseAcrossSpecies lands on the
   right row; a missing name would still fall back safely to filtered search. */
const EMERGENCY_TO_DISEASE_MAP={
  gdv:[["dog","Gastric Dilatation-Volvulus (GDV/Bloat)"]],
  anaphylaxis:[["dog","Acute Urticaria and Angioedema"],["cat","Feline Anaphylaxis"],["horse","Anaphylaxis"]],
  status_epilepticus:[["dog","Epilepsy"],["cat","Feline Status Epilepticus"]],
  hypoglycemia:[["ferret","Insulinoma"],["dog","Insulinoma"]],
  heatstroke:[["dog","Heat Stroke"],["cat","Feline Heat Stroke"]],
  feline_urinary_obstruction:[["cat","Feline Urethral Plug"]],
  pyometra:[["dog","Pyometra"],["cat","Pyometra"]],
  pneumothorax:[["cat","Feline Pneumothorax"]],
  chocolate_toxicosis:[["dog","Chocolate Toxicosis"]],
  xylitol_toxicosis:[["dog","Xylitol Poisoning"]],
  anticoagulant_rodenticide:[["dog","Anticoagulant Rodenticide Toxicosis"]],
  dka:[["dog","Diabetic Ketoacidosis (DKA)"],["cat","Diabetic Ketoacidosis (DKA)"]],
  addisonian_crisis:[["dog","Addison's Disease"],["cat","Hypoadrenocorticism (Addison's Disease)"]],
  dystocia:[["dog","Dystocia"],["cat","Dystocia (Difficult Birth)"]],
  lily_toxicosis_cat:[["cat","Lily Toxicosis"]],
  acute_chf:[["dog","Mitral Valve Disease (MMVD)"],["cat","Feline Congestive Heart Failure"]],
  sepsis_septic_shock:[["dog","Sepsis and SIRS"]],
  mamushi_envenomation:[["dog","Mamushi Pit Viper Envenomation (Japan)"]],
  postpartum_eclampsia:[["dog","Eclampsia (Milk Fever)"]],
  aki:[["cat","Acute Kidney Injury (AKI)"]],
};
function _emergencyDiseaseFor(protoId){
  const entries=EMERGENCY_TO_DISEASE_MAP[protoId];
  if(!entries||!entries.length)return null;
  const cur=entries.find(e=>e[0]===currentSpecies);
  return cur||entries[0];
}
function navigateToEmergencyProtocol(protoId){
  _pushNavHistory(currentView,"emergency","");
  switchView("emergency");
  trackEvent("emergency_from_disease",{proto:protoId});
  const tryOpen=(attempt)=>{
    if(!emergencyData||!emergencyData.length){
      if(attempt<24)setTimeout(()=>tryOpen(attempt+1),250);
      return;
    }
    /* Clear filters so the target row is guaranteed to be in the list. */
    const s=document.getElementById("emergencySearch");
    const c=document.getElementById("emergencyCategoryFilter");
    const spSel=document.getElementById("emergencySpeciesFilter");
    if(s)s.value="";if(c)c.value="";if(spSel)spSel.value="";
    renderEmergencyList();
    const list=document.getElementById("emergencyList");
    const row=list?list.querySelector(`.disease-db-item[data-proto-id="${CSS.escape(protoId)}"]`):null;
    if(row&&!row.querySelector(".disease-detail.open"))toggleDbItem(row);
  };
  setTimeout(()=>tryOpen(0),100);
}
function renderMentionedDrugs(d){
  const drugs=d.mentioned_drugs;
  if(!drugs||!drugs.length)return"";
  const title=currentLang==="ja"?"💊 関連薬品・投与量":"💊 Related Drugs & Dosage";
  let html=`<div class="detail-drugs" style="margin-top:10px"><strong style="font-size:.84rem">${title}</strong><div style="display:flex;flex-direction:column;gap:6px;margin-top:6px">`;
  drugs.forEach(dr=>{
    const name=currentLang==="ja"?(dr.name_ja||dr.name):(dr.name||dr.name_ja);
    const hasDosage=dr.dosage||dr.dosage_ja;
    const dosage=currentLang==="ja"?(dr.dosage_ja||dr.dosage):(dr.dosage||dr.dosage_ja);
    const notes=currentLang==="ja"?(dr.notes_ja||dr.notes):(dr.notes||dr.notes_ja);
    const safeClass=dr.safe===false?"drug-unsafe":"drug-safe";
    const safeIcon=dr.safe===false?"✗":"✓";
    const safeLabel=dr.safe===false?(currentLang==="ja"?"禁忌":"Contraindicated"):"";
    html+=`<div class="drug-mention-card" style="padding:8px 12px;background:${dr.safe===false?"#fef2f2":"#f0f7ff"};border:1px solid ${dr.safe===false?"#fecaca":"#bfdbfe"};border-radius:6px;font-size:.82rem">`;
    const drugSearchName=dr.name||dr.name_ja||"";
    html+=`<div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap"><a href="#drugs" class="drug-nav-link" data-drug="${escapeHtml(drugSearchName)}" style="font-weight:600;color:var(--navy);text-decoration:underline;text-decoration-style:dotted;cursor:pointer">${escapeHtml(name)}</a>`;
    if(dr.safe===false)html+=`<span style="color:#dc2626;font-weight:600;font-size:.75rem">⚠ ${safeLabel}</span>`;
    html+=`</div>`;
    if(hasDosage&&dr.safe!==false)html+=`<div style="margin-top:3px;color:var(--gray-700)"><span style="font-weight:500">${currentLang==="ja"?"投与量":"Dosage"}:</span> ${escapeHtml(dosage)}</div>`;
    if(notes&&dr.safe!==false)html+=`<div style="margin-top:2px;color:var(--gray-500);font-size:.76rem">${escapeHtml(notes)}</div>`;
    html+=`</div>`;
  });
  html+=`</div><div style="font-size:.7rem;color:var(--gray-400);margin-top:4px">${currentLang==="ja"?"※ 投与量は参考値です。必ず獣医師の指示に従ってください。":"※ Dosages are for reference only. Always follow veterinary guidance."}</div></div>`;
  return html;
}

let _cardIndex=0;
function renderDiseaseCard(d,data){
  const nameEn=d.name||d.name_ja||"",nameJa=d.name_ja||"";
  const name=currentLang==="ja"?(nameJa||nameEn):nameEn;
  const nameSecondary=currentLang==="ja"?nameEn:nameJa;
  const pct=d.match_percent||d.confidence||0;
  const likelihood=d.likelihood||(pct>=50?"high":pct>=30?"moderate":"low");
  const desc=currentLang==="ja"?(d.description_ja||d.description||""):(d.description||d.description_ja||"");
  const diseaseName=nameJa||name||"Disease";
  const matchSymptoms=d.matching_symptoms||[],recTests=d.recommended_tests||[];
  const lf=currentLang==="ja"?"_ja":"";const lf2=currentLang==="ja"?"":"_ja";
  const pick=(ja,en)=>currentLang==="ja"?(ja||en||""):(en||ja||"");
  const symNames=data.symptom_names||{};
  const patho=pick(d.pathophysiology_ja,d.pathophysiology)||buildFieldFallback(t("dtPathophysiology"),diseaseName);
  const causes=pick(d.causes_ja,d.causes)||buildFieldFallback(t("dtCauses"),diseaseName);
  const prevention=pick(d.prevention_ja,d.prevention)||buildFieldFallback(t("dtPrevention"),diseaseName);
  const treatment=pick(d.treatment_ja,d.treatment)||buildFieldFallback(t("dtTreatment"),diseaseName);
  const prognosis=pick(d.prognosis_ja,d.prognosis)||buildFieldFallback(t("dtPrognosis"),diseaseName);
  /* Clinical signs / diagnostic work-up: already computed by the matcher and sent
     to the client, but previously dropped in this card. Show only when present. */
  const clinicalSigns=pick(d.clinical_signs_ja,d.clinical_signs);
  const diagnosis=pick(d.diagnosis_ja,d.diagnosis);
  const matchDisplay=matchSymptoms.map(s=>{const n=symNames[s];if(!n)return escapeHtml(s);return currentLang==="ja"?`${escapeHtml(n.ja)} <span style="color:var(--gray-500);font-size:.78rem">${escapeHtml(n.en)}</span>`:`${escapeHtml(n.en)} <span style="color:var(--gray-500);font-size:.78rem">${escapeHtml(n.ja)}</span>`;}).join("&ensp;|&ensp;");
  const prevalenceTier=d.prevalence_tier||"unknown";
  const prevalenceLabel={very_common:(currentLang==="ja"?"非常に一般的":"Very Common"),common:(currentLang==="ja"?"一般的":"Common"),uncommon:(currentLang==="ja"?"稀":"Uncommon"),rare:(currentLang==="ja"?"非常に稀":"Rare"),unknown:(currentLang==="ja"?"不明":"Unknown")}[prevalenceTier]||"";

  const urgencyIcon=likelihood==="high"?"\u26A0\uFE0F":likelihood==="moderate"?"\u{1F7E1}":"\u{1F7E2}";
  const delay=Math.min(_cardIndex++*60,600);
  const inputCount=(typeof selectedSymptoms!=="undefined"&&selectedSymptoms&&selectedSymptoms.size)||0;
  const matchedCount=matchSymptoms.length;
  const matchRatioLabel=inputCount>0&&matchedCount>0
    ?(currentLang==="ja"?`${matchedCount}/${inputCount}症状一致`:`${matchedCount}/${inputCount} symptoms matched`)
    :"";
  let html=`<div class="disease-result disease-${escapeHtml(likelihood)}" style="animation-delay:${delay}ms">
    <div class="disease-head" role="button" tabindex="0" aria-expanded="false">
      <div class="disease-head-info">
        <div class="disease-name-row">
          <span class="disease-name">${escapeHtml(name)}</span>
          ${nameSecondary&&nameSecondary!==name?`<span class="disease-name-ja">${escapeHtml(nameSecondary)}</span>`:""}
          ${prevalenceLabel?`<span class="prevalence-badge">${escapeHtml(prevalenceLabel)}</span>`:""}
        </div>
        <div class="disease-match-bar-row">
          <div class="disease-match-bar"><div class="disease-match-fill disease-match-${likelihood}" style="width:${Math.min(pct,100)}%"></div></div>
          <span class="disease-match-label">${urgencyIcon} ${pct}%</span>
          ${matchRatioLabel?`<span class="disease-match-ratio" aria-label="${escapeHtml(matchRatioLabel)}">${escapeHtml(matchRatioLabel)}</span>`:""}
        </div>
      </div>
      <span class="expand-icon">&#9660;</span>
    </div>
    <div class="disease-detail">
      <div class="detail-grid">
        <div class="detail-section">
          <div class="detail-section-header"><span class="detail-icon">\u{1F4CB}</span> ${t("dtDescription")}</div>
          <div class="detail-section-body">${escapeHtml(desc||buildFieldFallback(t("dtDescription"),diseaseName))}</div>
        </div>
        ${clinicalSigns?`<div class="detail-section" data-jump="signs">
          <div class="detail-section-header"><span class="detail-icon">\u{1FA7A}</span> ${t("dtClinicalSigns")}</div>
          <div class="detail-section-body">${escapeHtml(clinicalSigns)}</div>
        </div>`:""}
        <div class="detail-section">
          <div class="detail-section-header"><span class="detail-icon">\u{1F9EC}</span> ${t("dtPathophysiology")}</div>
          <div class="detail-section-body">${escapeHtml(patho)}</div>
        </div>
        <div class="detail-section">
          <div class="detail-section-header"><span class="detail-icon">\u{1F50D}</span> ${t("dtCauses")}</div>
          <div class="detail-section-body">${escapeHtml(causes)}</div>
        </div>
        ${diagnosis?`<div class="detail-section" data-jump="diagnosis">
          <div class="detail-section-header"><span class="detail-icon">\u{1F52C}</span> ${t("dtDiagnosis")}</div>
          <div class="detail-section-body">${escapeHtml(diagnosis)}</div>
        </div>`:""}
        <div class="detail-section" data-jump="treatment">
          <div class="detail-section-header"><span class="detail-icon">\u{1F48A}</span> ${t("dtTreatment")} ${evidenceBadge(quickAssessGrade(treatment))}</div>
          <div class="detail-section-body">${renderTreatmentWithAdjunct(treatment)}${buildTreatmentDrugsPlaceholder(currentSpecies||"dog",d.name_ja||d.name||"")}</div>
        </div>
        <div class="detail-section">
          <div class="detail-section-header"><span class="detail-icon">\u{1F6E1}\uFE0F</span> ${t("dtPrevention")}</div>
          <div class="detail-section-body">${escapeHtml(prevention)}</div>
        </div>
        <div class="detail-section" data-jump="prognosis">
          <div class="detail-section-header"><span class="detail-icon">\u{1F4CA}</span> ${t("dtPrognosis")}</div>
          <div class="detail-section-body">${escapeHtml(prognosis)}</div>
        </div>
      </div>
      ${matchSymptoms.length?`<div class="detail-matched"><strong>${t("dtMatchedSymptoms")}:</strong> ${matchDisplay}</div>`:""}
      ${renderMissingKeySymptoms(d,data)}
      ${renderScoringDetail(d)}
      ${(()=>{const display=d.recommended_tests_display;const list=(display&&display.length)?display:recTests;if(!list||!list.length)return"";const chips=list.map(x=>{let label;if(display&&display.length){label=currentLang==="ja"?(x.name_ja||x.name_en||x.id):(x.name_en||x.name_ja||x.id);}else{label=humanizeTestId(typeof x==="string"?x:(currentLang==="ja"?(x.name_ja||x.name):(x.name||x.name_ja)));}return`<span style="display:inline-block;padding:3px 8px;background:#f0f7ff;border:1px solid #bfdbfe;border-radius:4px;font-size:.78rem;color:var(--navy)">\u{1F52C} ${escapeHtml(label)}</span>`;}).join("");return`<div class="detail-tests"><strong>${t("dtRecommendedTests")}:</strong><div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:4px">${chips}</div></div>`;})()}
      ${renderMentionedDrugs(d)}
      ${renderAnesthesiaConsiderations(d)}
      ${renderEmergencyCrossLink(d)}
      ${renderCalculatorCrossLink(d)}
      ${_caseFeedbackChip("checker",currentSpecies||"dog",[...selectedSymptoms],nameEn,d.name_ja||"",((data.suspected_diseases||[]).indexOf(d)+1)||null)}
      <div class="detail-page-link"><button type="button" class="disease-db-nav-link" data-name="${escapeHtml(nameEn)}" style="font-size:.82rem;color:var(--navy);font-weight:600;background:none;border:none;padding:0;cursor:pointer;text-decoration:none">${currentLang==="ja"?"🔍 疾患データベースで開く":"🔍 Open in disease database"} →</button> <a href="/diseases/${encodeURIComponent(currentSpecies)}/${encodeURIComponent(nameEn.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,''))}" target="_blank" rel="noopener noreferrer" style="font-size:.82rem;color:var(--green);font-weight:600;text-decoration:none;margin-left:12px">${currentLang==="ja"?"📖 詳細ページを見る":"📖 View full disease page"} →</a></div>
      ${d.content_origin?`<div class="missing-note">${currentLang==="ja"?"データソース":"Content source"}: ${escapeHtml(contentOriginLabel(d.content_origin))}</div>`:""}${renderCitationMap(d)}${renderReferenceLinks(d)}${renderDataReviewNote(d)}
    </div>
  </div>`;
  return html;
}

/* ===== Husbandry / Care Environment ===== */
let husbandryRequestId=0;
function loadHusbandry(species){
  const requestId=++husbandryRequestId;
  const container=document.getElementById("husbandryPanel");
  if(!container)return;
  container.innerHTML=`<div class="skeleton skeleton-line" style="margin:12px"></div>`;
  const card=document.getElementById("husbandryCard");
  fetchWithTimeout(`/api/species/${encodeURIComponent(species)}/husbandry`).then(r=>r.ok?r.json():Promise.reject(new Error("HTTP "+r.status))).then(data=>{
    if(requestId!==husbandryRequestId||species!==currentSpecies)return;
    if(data.husbandry){renderHusbandry(data.husbandry,container);if(card)card.style.display="";}
    else if(card){card.style.display="none";}
  }).catch(err=>{
    if(requestId!==husbandryRequestId||species!==currentSpecies)return;
    debugWarn("husbandry load failed:",err);
    if(card)card.style.display="none";
  });
}
function renderHusbandry(h,container){
  const lang=currentLang;
  const icon=k=>({"temperature":"\uD83C\uDF21\uFE0F","humidity":"\uD83D\uDCA7","housing":"\uD83C\uDFE0","diet":"\uD83C\uDF7D\uFE0F","enrichment":"\uD83C\uDFAE","socialization":"\uD83E\uDD1D","notes":"\uD83D\uDCCB"}[k]||"");
  const labelKey=k=>({"temperature":"husbandryTemp","humidity":"husbandryHumidity","housing":"husbandryHousing","diet":"husbandryDiet","enrichment":"husbandryEnrichment","socialization":"husbandrySocial","notes":"husbandryNotes"}[k]||k);
  const fields=["temperature","humidity","housing","diet","enrichment","socialization","notes"];
  function renderCards(data){
    let out="";
    for(const f of fields){
      const val=data[f];if(!val)continue;
      const text=val[lang]||val.en||val.ja||"";
      out+=`<div class="husbandry-card"><div class="husbandry-card-icon">${icon(f)}</div><div class="husbandry-card-label">${t(labelKey(f))}</div><div class="husbandry-card-text">${escapeHtml(text)}</div></div>`;
    }
    return out;
  }
  let html=`<h3 class="husbandry-title">${icon("notes")} ${t("husbandryTitle")}</h3><div class="husbandry-grid">${renderCards(h)}</div>`;
  if(h.subtypes&&h.subtypes.length){
    html+=`<div class="husbandry-subtypes">`;
    for(const st of h.subtypes){
      const stName=lang==="ja"?(st.name_ja||st.name):(st.name||st.name_ja);
      html+=`<details class="husbandry-subtype"><summary class="husbandry-subtype-title">${escapeHtml(stName)}</summary><div class="husbandry-grid">${renderCards(st)}</div></details>`;
    }
    html+=`</div>`;
  }
  container.innerHTML=html;
}

function loadDiseaseDb(species){
  const requestId=++diseaseRequestId;
  const list=document.getElementById("diseaseDbList");
  if(!list){debugWarn("diseaseDbList element not found");return;}
  /* Warm the contraindication rules so the per-disease anesthesia box
     hydrates instantly on the first panel expand. */
  ensureAnesthesiaContraRules();
  list.innerHTML='<div style="padding:12px"><div class="skeleton skeleton-card"></div><div class="skeleton skeleton-card" style="height:80px"></div><div class="skeleton skeleton-card" style="height:100px"></div></div>';
  fetchWithTimeout(`/api/health-check/diseases?species=${encodeURIComponent(species)}`).then(r=>r.json()).then(data=>{if(requestId!==diseaseRequestId||species!==currentSpecies)return;if(data.diseases){allDiseases=data.diseases;renderAzNav();renderDiseaseDb();const dbTab=document.getElementById("tab-database");if(dbTab){let b=dbTab.querySelector(".tab-badge");if(!b){b=document.createElement("span");b.className="tab-badge";dbTab.appendChild(b);}b.textContent=allDiseases.length;}}})
  .catch(err=>{if(requestId===diseaseRequestId&&list){debugError("diseaseDb load failed:",err);list.innerHTML=`<div role="alert" style="padding:20px;text-align:center;color:var(--gray-500)">${t("loadFailed")}<br><button type="button" class="retry-db-btn" style="margin-top:10px;padding:8px 20px;background:var(--navy);color:var(--white);border:none;border-radius:6px;cursor:pointer;font-size:.84rem">${t("reload")}</button></div>`;const rb=list.querySelector(".retry-db-btn");if(rb)rb.addEventListener("click",()=>loadDiseaseDb(species));}});
}

const DISEASE_CATEGORIES={
  /* 注意: 部分一致の罠 — crypto は Cryptorchidism（停留精巣）、skin は Dyskinesia、
     cardi は Nocardiosis、cystit は Dacryocystitis、bladder は Gallbladder に誤マッチした
     実績があるため、病原体名は全綴り・語境界で指定する（利用者報告: 生殖器カテゴリに
     停留精巣が無い）。 */
  infectious:{en:"Infectious",ja:"感染症",keywords:/infect|viral|virus|bacter|streptococc|staphylococc|salmon\s*poisoning|feline\s+(herpes|calici|immuno|leuk|panleuk)|parvovir|distemper|leptospir|bordetella|chlamyd|mycoplasm|fungal|aspergill|cryptococc|cryptospor|blastomyc|histoplasm|fip\b|fiv\b|felv\b|septice|abscess|pyometra|peritonitis|pneumonia|ehrlich|anaplasm|babesi|leishman|borreli|bartonell|neorick|hemoplasm|mycobact|nocardi|actinomyc|pythio|coccidio|dermatophyt|ringworm|sporotrich/i},
  neoplastic:{en:"Neoplastic",ja:"腫瘍",keywords:/tumor|tumour|neoplas|cancer|carcinom|lymphom|sarcoma|melanom|adenocarcin|fibrosarcom|hemangio|mast\s*cell|leukemia|lymphosarcom|meningiom|osteosarcom|squamous\s*cell|thymom|insulinom|pheochromocyt|chemodectom|histiocyt|plasmacytom|seminoma|mammary.*neoplas/i},
  cardiovascular:{en:"Cardiovascular",ja:"循環器",keywords:/cardi|heart|arrhythm|murmur|endocardi|myocardi|pericard|thromboembol|aortic|hypertens|dcm\b|hcm\b|valve|congesti.*heart|patent\s*ductus|tetralogy|atrial|ventricul|tachy|brady|fibrillat/i},
  respiratory:{en:"Respiratory",ja:"呼吸器",keywords:/respir|pulmonar|lung|bronch|trache|laryn|pleural|pneumothorax|asthma|rhinit|nasal.*polyp|brachycephal.*airway|collaps.*trache|pyothorax|chylothorax|diaphragm|ciliary\s*dyskinesia/i},
  gastrointestinal:{en:"Gastrointestinal",ja:"消化器",keywords:/gastro|intestin|digest|bowel|colitis|enterit|pancrea|hepat|liver|cholang|cholecyst|gallbladder|mucocele|esophag|megaesoph|bloat|gastric.*dilat|volvulus|obstruct|foreign\s*body|ibd\b|exocrine|lipidos|cirrhos|portosystem|intussuscept|megacolon|constipat|ileus|stomatit|gingivit/i},
  renal:{en:"Renal/Urinary",ja:"泌尿器",keywords:/renal|kidney|urinar|urolithi|\bcystit|(?:^|[^l])bladder|ureter|urethr|nephro|glomerul|polycyst(?!.*liver)|azotemi|ckd\b|akut.*kidney|flutd|fus\b|hydronephros/i},
  endocrine:{en:"Endocrine",ja:"内分泌",keywords:/endocrin|thyroid|diabet|cushing|addison|adrenal|hyperadrenocort|hypoadrenocort|insulin|pituitar|parathyroid|hypoglyce|hyperglyce|hypothyroid|hyperthyroid|acromegal/i},
  dermatological:{en:"Dermatological",ja:"皮膚",keywords:/dermat|\bskin|cutane|alopecia|pyoderma|atop|allerg.*dermat|hot\s*spot|mange|demodex|scabies|flea.*allerg|pemphig|lupus.*erythematos|sebace|follicul|acne|interdig|pododermat|erythem|pruritus|urticar/i},
  neurological:{en:"Neurological",ja:"神経",keywords:/neurolog|brain|spinal|seizure|epilep|vestibul|mening|encephal|myelop|disc\s*disease|ivdd|paralys|paresis|neuropath|polyneuropath|myasthenia|degenerat.*myelop|cerebell|hydrocephal|cognit.*dysfunction|wobbler|syringomyel|narcolep|head\s*tilt|ataxia/i},
  musculoskeletal:{en:"Musculoskeletal",ja:"筋骨格",keywords:/musculoskelet|orthop|fractur|luxat|cruciat|ligament|arthrit|dysplasia|osteochondr|spondyl|myosit|polymyosit|rhabdomyol|tendon|patella|elbow|hip\s*dysplasia|legg.*calve|hypertrophic.*osteodystro/i},
  ophthalmological:{en:"Ophthalmological",ja:"眼科",keywords:/ophthalm|eye|ocular|cornea|conjunctiv|glaucom|catarct|uveitis|retinal|keratit|dacryocyst|lacrimal|ulcer.*cornea|corneal.*ulcer|cherry\s*eye|entropion|ectropion|prolapse.*eye|proptosis|lens.*luxat|progressive.*retinal|pannus|dry\s*eye|kcs\b|exophthalm/i},
  hematological:{en:"Hematological",ja:"血液",keywords:/hematolog|anemia|anaemia|thrombocytopen|pancytopen|coagulopath|hemolyt|polycythem|von\s*willebrand|hemophilia|dic\b|disseminat.*intravas|immune.*mediat.*anemia|imha\b|itp\b|blood.*parasit/i},
  dental:{en:"Dental",ja:"歯科",keywords:/dental|tooth|teeth|periodon|oral.*mass|epulis|oral.*tumor|gingiv|stomatit|resorptive.*lesion|odontoclast/i},
  parasitic:{en:"Parasitic",ja:"寄生虫",keywords:/parasit|heartworm|dirofilar|hookworm|roundworm|whipworm|tapeworm|giardia|coccidia|toxoplasm|tick.*borne|flea\b|mite|demodic|sarcoptic|ear\s*mite|cheyletiell|toxocar|ancylostom|trichuris|isospora|tritrichomonas/i},
  reproductive:{en:"Reproductive",ja:"生殖器",keywords:/reproduct|uterine|ovarian|testicular|prostat|mammary(?!.*neoplas)|dystocia|eclampsia|mastitis|cryptorchid|vaginal|vulvar|penile|balanoposthit/i},
  toxicological:{en:"Toxicological",ja:"中毒",keywords:/toxic|poison|intoxicat|overdose|envenomation|xylitol|chocolate|antifreeze|lily\s*toxic|nsaid.*toxic|acetaminophen|rat.*poison|rodenticide|organophos|ethylene\s*glycol/i},
  behavioral:{en:"Behavioral",ja:"行動",keywords:/behavio|anxiety|aggress|compulsive|phobia|cognit.*dysfunct|separ.*anxiety|noise.*phobia/i},
  congenital:{en:"Congenital",ja:"先天性",keywords:/congenit|develop|heredit|portosystem.*shunt|cleft.*palate|megaesoph.*congenit|atresia/i},
  immune:{en:"Immune-mediated",ja:"免疫",keywords:/immune.*mediat|auto.*immune|sle\b|systemic.*lupus|pemphig|polyarthrit.*immune|vasculit|eosinophil.*granulom/i},
};
const DISEASE_CAT_ORDER=["infectious","neoplastic","cardiovascular","respiratory","gastrointestinal","renal","endocrine","dermatological","neurological","musculoskeletal","ophthalmological","hematological","dental","parasitic","reproductive","toxicological","behavioral","congenital","immune"];
/* 疾患名パス用の照合順（表示順とは別）: 泌尿器を消化器より先に（「尿道閉塞」が GI の
   obstruct に先取りされない）、眼科を筋骨格より先に（「水晶体脱臼」が luxat に
   先取りされない）。説明文パスとカテゴリグリッドの表示順は DISEASE_CAT_ORDER のまま
   （説明文は長文で泌尿器語を付随的に含みやすく、順序入替は胃潰瘍→泌尿器のような
   誤分類を生むため名前パス限定）。 */
const DISEASE_CAT_MATCH_ORDER=["infectious","neoplastic","cardiovascular","respiratory","renal","gastrointestinal","endocrine","dermatological","neurological","ophthalmological","musculoskeletal","hematological","dental","parasitic","reproductive","toxicological","behavioral","congenital","immune"];
function classifyDisease(d){
  /* 2パス分類: まず疾患名（キュレート済みで最も信頼できる）だけで判定し、
     名前で決まらない場合のみ説明文も含めて再判定する。説明文は
     「increasing cancer risk」「infection risk」のような付随言及を含むため、
     1パス目に混ぜると停留精巣が腫瘍/感染症カテゴリに流れる等の誤分類を生む
     （利用者報告: 生殖器カテゴリに停留精巣が無い）。 */
  const nameText=(d.name||"")+" "+(d.name_ja||"");
  for(const catId of DISEASE_CAT_MATCH_ORDER){
    if(DISEASE_CATEGORIES[catId].keywords.test(nameText))return catId;
  }
  const text=nameText+" "+(d.description||"");
  for(const catId of DISEASE_CAT_ORDER){
    if(DISEASE_CATEGORIES[catId].keywords.test(text))return catId;
  }
  return "other";
}

let diseaseNavMode=null;
function _buildCatCounts(){
  const counts={};
  if(!allDiseases)return counts;
  allDiseases.forEach(d=>{const c=classifyDisease(d);counts[c]=(counts[c]||0)+1;});
  return counts;
}
function renderAzNav(){
  const azNav=document.getElementById("azNav");
  const catGrid=document.getElementById("diseaseCategoryGrid");
  if(!azNav){debugWarn("azNav element not found");return;}
  if(diseaseNavMode===null)diseaseNavMode="category";
  const modeLabels={az:{next:"kana",label:"A-Z",switchLabel:currentLang==="ja"?"あいうえお順へ":"Switch to Kana"},kana:{next:"category",label:currentLang==="ja"?"あいうえお順":"Kana",switchLabel:currentLang==="ja"?"カテゴリ別へ":"Switch to Category"},category:{next:"az",label:currentLang==="ja"?"カテゴリ別":"Category",switchLabel:"A-Z"}};
  const cur=modeLabels[diseaseNavMode]||modeLabels.az;
  if(diseaseNavMode==="category"){
    azNav.style.display="none";
    if(catGrid){
      catGrid.style.display="";
      const counts=_buildCatCounts();
      const cats=[...DISEASE_CAT_ORDER,"other"];
      catGrid.innerHTML=`<div class="disease-cat-grid-header"><span>${currentLang==="ja"?"カテゴリで探す":"Browse by Category"}</span><button class="az-mode-toggle" aria-label="Switch sort mode">${cur.switchLabel}</button></div><div class="disease-cat-grid-body">`+cats.map(c=>{
        const cat=DISEASE_CATEGORIES[c];
        const lbl=currentLang==="ja"?(cat?.ja||"その他"):(cat?.en||"Other");
        const cnt=counts[c]||0;
        if(cnt===0)return"";
        const isActive=diseaseFilter===c;
        return`<button class="disease-cat-card${isActive?" active":""}" data-cat="${escapeHtml(c)}" aria-label="${escapeHtml(lbl)}"><span class="disease-cat-label">${escapeHtml(lbl)}</span><span class="disease-cat-count">${cnt}</span></button>`;
      }).join("")+`</div>`;
      const toggleBtn=catGrid.querySelector(".az-mode-toggle");
      if(toggleBtn)toggleBtn.addEventListener("click",function(){diseaseNavMode=cur.next;diseaseFilter='';renderAzNav();renderDiseaseDb();});
      if(!catGrid.dataset.handlersAttached){
        catGrid.dataset.handlersAttached="1";
        catGrid.addEventListener("click",e=>{
          const btn=e.target.closest(".disease-cat-card[data-cat]");
          if(!btn)return;
          const cat=btn.dataset.cat;
          if(diseaseFilter===cat){diseaseFilter='';btn.classList.remove("active");}
          else{catGrid.querySelectorAll(".disease-cat-card").forEach(b=>b.classList.remove("active"));btn.classList.add("active");diseaseFilter=cat;}
          diseaseDisplayLimit=100;renderDiseaseDb();
          _revealFilteredList("diseaseDbList");
        });
      }
    }
  }else{
    azNav.style.display="";
    if(catGrid)catGrid.style.display="none";
    const isAz=diseaseNavMode==="az";
    const letters=isAz?"ABCDEFGHIJKLMNOPQRSTUVWXYZ".split(""):"あ か さ た な は ま や ら わ".split(" ");
    azNav.innerHTML=`<button class="az-mode-toggle" aria-label="Switch sort mode">${cur.switchLabel}</button><button class="active" data-letter="" aria-label="Show all">ALL</button>`+letters.map(l=>`<button data-letter="${l}" aria-label="Filter by ${l}">${l}</button>`).join("");
    const toggleBtn=azNav.querySelector(".az-mode-toggle");
    if(toggleBtn)toggleBtn.addEventListener("click",function(){diseaseNavMode=cur.next;diseaseFilter='';renderAzNav();renderDiseaseDb();});
    if(!azNav.dataset.handlersAttached){
      azNav.dataset.handlersAttached="1";
      azNav.addEventListener("click",e=>{const btn=e.target.closest("button[data-letter]");if(btn)filterDiseaseDb(btn.dataset.letter);});
    }
  }
}

function filterDiseaseDb(letter){
  diseaseFilter=letter;
  diseaseDisplayLimit=100;
  document.querySelectorAll(".az-nav button:not(.az-mode-toggle)").forEach(b=>b.classList.toggle("active",b.dataset.letter===letter));
  renderDiseaseDb();
  _revealFilteredList("diseaseDbList");
}

/* Bring a freshly-filtered list to a usable reading position after an explicit
   filter tap (category card / A-Z letter). Two layouts, both handled:
     - Desktop: the list is its own scroll container (fixed max-height), so it
       keeps its previous scrollTop after a re-render — the filtered results would
       start part-way down. Reset it so they start at the top.
     - Mobile: the list is in page flow below the filter chrome; if the user had
       scrolled the results, the new top can sit above the sticky header. Re-anchor
       it just below the sticky chrome. Skipped when already comfortably in view so
       a tap on a filter that's already at the top never yanks the page.
   Deliberately NOT called from the search-typing path, which uses
   _renderPinningAnchor to hold position while the soft keyboard is open. */
function _revealFilteredList(listId){
  const list=document.getElementById(listId);
  if(!list)return;
  if(list.scrollTop>0)list.scrollTop=0;
  if(list.offsetParent===null)return;
  const top=list.getBoundingClientRect().top;
  const stickyOffset=parseInt(getComputedStyle(document.documentElement).getPropertyValue("--sticky-offset"),10)||112;
  const comfy=top>=stickyOffset-4&&top<window.innerHeight*0.6;
  if(!comfy)requestAnimationFrame(()=>scrollToAnchor(list,{settle:false}));
}

/* Emergency flag for disease-DB rows. Only the "emergency" severity is badged —
   it is a clean, high-precision signal (verified: pyothorax, saddle thrombus,
   blocked cat, DKA…), so a clinician scanning the list spots true emergencies at
   a glance without the badge becoming noise. */
/* 頻度チップ（開発者フィードバック「一般的な疾患が見落とされがち」対策）。
   common/very_common は緑、uncommon/rare はグレー。ティア不明はチップなし（ノイズ回避）。 */
function freqChip(tier){
  const ja=currentLang==="ja";
  if(tier==="very_common")return`<span class="freq-chip freq-common">${ja?"高頻度":"Very common"}</span>`;
  if(tier==="common")return`<span class="freq-chip freq-common">${ja?"よくみられる":"Common"}</span>`;
  if(tier==="uncommon")return`<span class="freq-chip freq-rare">${ja?"やや稀":"Uncommon"}</span>`;
  if(tier==="rare")return`<span class="freq-chip freq-rare">${ja?"稀な疾患":"Rare"}</span>`;
  return"";
}

/* 一般的鑑別ノート: 1位が common/very_common でないとき、リスト内の一般的な疾患を
   順位付きで明示して見落としを防ぐ。ランキング自体は変えない — 緊急疾患を上位に
   出す安全ブーストは臨床上意図的なため、「危険な疾患の提示」と「一般的な疾患の
   可視化」を両立させる。 */
function commonDxNote(list,limit){
  if(!list||!list.length)return"";
  const tier=x=>(x&&x.prevalence_tier)||"";
  const isCommon=t=>t==="very_common"||t==="common";
  if(isCommon(tier(list[0])))return"";
  const ja=currentLang==="ja";
  const names=[];
  for(let i=1;i<Math.min(list.length,limit||5);i++){
    if(isCommon(tier(list[i]))){
      const n=ja?(list[i].name_ja||list[i].name_en||list[i].name||""):(list[i].name_en||list[i].name||list[i].name_ja||"");
      if(n)names.push(escapeHtml(n)+(ja?`（${i+1}位）`:` (#${i+1})`));
    }
    if(names.length>=3)break;
  }
  if(!names.length)return"";
  return`<div class="common-dx-note" role="note">\u{1F4A1} ${ja?"一般的な疾患の鑑別も確認":"Also consider these common differentials"}: ${names.join(ja?"・":", ")}</div>`;
}

function severityBadge(sev){
  if((sev||"").toLowerCase()!=="emergency")return "";
  return `<span class="d-urgency-badge badge-emergency" title="${currentLang==="ja"?"緊急疾患":"Emergency"}">🚨 ${currentLang==="ja"?"緊急":"Emergency"}</span>`;
}
let diseaseDisplayLimit=100;
function renderDiseaseDb(){
  const list=document.getElementById("diseaseDbList");
  const rawSearch=(document.getElementById("diseaseSearch").value||"").trim();
  const search=rawSearch.toLowerCase();
  /* 種未選択でも調べられるように: 動物種が未選択のまま検索した場合は全種横断APIで検索 */
  if(!currentSpecies&&rawSearch.length>=2){renderCrossSpeciesDiseaseSearch(rawSearch);return;}
  let filtered=allDiseases;
  if(diseaseFilter){
    if(diseaseNavMode==="kana"){
      /* あいうえお行フィルタ: localeCompare("ja")で漢字も読み順でグループ化 */
      const kanaRanges={"あ":["あ","か"],"か":["か","さ"],"さ":["さ","た"],"た":["た","な"],"な":["な","は"],"は":["は","ま"],"ま":["ま","や"],"や":["や","ら"],"ら":["ら","わ"],"わ":["わ","\uffff"]};
      const kanaRow={"あ":"あいうえお","か":"かきくけこがぎぐげご","さ":"さしすせそざじずぜぞ","た":"たちつてとだぢづでど","な":"なにぬねの","は":"はひふへほばびぶべぼぱぴぷぺぽ","ま":"まみむめも","や":"やゆよ","ら":"らりるれろ","わ":"わをん"};
      const range=kanaRanges[diseaseFilter];
      const row=kanaRow[diseaseFilter]||diseaseFilter;
      filtered=filtered.filter(d=>{
        /* name_ja_sort があればまずそれで判定 */
        const sort=(d.name_ja_sort||"");
        if(sort&&row.includes(sort.charAt(0)))return true;
        /* localeCompare レンジチェック（漢字を読み順で判定） */
        const ja=(d.name_ja||"");
        if(!ja)return false;
        if(range&&ja.localeCompare(range[0],"ja")>=0&&ja.localeCompare(range[1],"ja")<0)return true;
        return row.includes(ja.charAt(0));
      });
    }else if(diseaseNavMode==="category"){
      filtered=filtered.filter(d=>classifyDisease(d)===diseaseFilter);
    }else{
      filtered=filtered.filter(d=>(d.name||"").toUpperCase().startsWith(diseaseFilter));
    }
  }
  if(search)filtered=filtered.filter(d=>(d.name||"").toLowerCase().includes(search)||(d.name_ja||"").toLowerCase().includes(search)||(d.description||"").toLowerCase().includes(search)||(d.description_ja||"").toLowerCase().includes(search));
  const sortJa=(a,b)=>(a.name_ja_sort||a.name_ja||a.name||"").localeCompare(b.name_ja_sort||b.name_ja||b.name||"","ja");
  const sortEn=(a,b)=>(a.name||"").localeCompare(b.name||"","en");
  const sortFn=currentLang==="ja"?sortJa:sortEn;
  if(diseaseNavMode==="category"&&!diseaseFilter){
    /* カテゴリ別グループ表示: カテゴリごとにヘッダー + あいうえお/A-Z順 */
    filtered=filtered.slice().map(d=>({...d,_cat:classifyDisease(d)}));
    const groups={};
    filtered.forEach(d=>{const c=d._cat;if(!groups[c])groups[c]=[];groups[c].push(d);});
    for(const k of Object.keys(groups))groups[k].sort(sortFn);
    const orderedCats=[...DISEASE_CAT_ORDER,"other"].filter(c=>groups[c]&&groups[c].length);
    filtered=[];
    orderedCats.forEach(c=>{filtered.push({_catHeader:c});filtered.push(...groups[c]);});
  }else{
    filtered=filtered.slice().sort(sortFn);
  }
  const totalCount=filtered.filter(d=>!d._catHeader).length;
  const dbCountEl=document.getElementById("diseaseDbCount");if(dbCountEl)dbCountEl.textContent=t("diseaseCount").replace("%filtered%",totalCount).replace("%total%",allDiseases.length);
  if(totalCount===0){
    if(!currentSpecies&&!search){list.innerHTML=renderEmptyState("database");}
    else{
      const hasFilter=!!diseaseFilter;
      const heading=t("noDiseaseMatch");
      const tipsJa=[];const tipsEn=[];
      if(search){tipsJa.push("検索キーワードを短くする（例:「腎」「kidney」）","スペルや表記ゆれ（カタカナ↔英語）を確認");tipsEn.push("Try a shorter keyword (e.g., 'kidn' instead of 'kidney')","Check spelling or try the other language");}
      if(hasFilter){tipsJa.push("カテゴリ／頭文字フィルタを解除して再検索");tipsEn.push("Clear the category / A-Z filter and search again");}
      if(!search&&!hasFilter){tipsJa.push("他の動物種を選択してみる");tipsEn.push("Try selecting a different species");}
      const tips=currentLang==="ja"?tipsJa:tipsEn;
      const subheading=currentLang==="ja"?"次の方法をお試しください:":"Try one of the following:";
      const clearBtnLbl=currentLang==="ja"?"フィルタをクリア":"Clear filters";
      const showClearBtn=search||hasFilter;
      list.innerHTML=`<div style="padding:32px 20px;text-align:center;color:var(--gray-600);background:linear-gradient(180deg,var(--gray-50),transparent);border-radius:var(--radius-lg)"><div style="font-size:2rem;margin-bottom:8px;opacity:.5">🔍</div><p style="font-weight:600;color:var(--navy);margin-bottom:4px">${escapeHtml(heading)}</p><p style="font-size:.82rem;color:var(--gray-500);margin-bottom:10px">${escapeHtml(subheading)}</p><ul style="text-align:left;display:inline-block;margin:0 auto 14px;padding-left:18px;font-size:.82rem;color:var(--gray-700);line-height:1.6">${tips.map(x=>`<li>${escapeHtml(x)}</li>`).join("")}</ul>${showClearBtn?`<div><button type="button" id="diseaseDbClearAll" class="clear-all-btn">${clearBtnLbl}</button></div>`:""}</div>`;
      const clearAllBtn=document.getElementById("diseaseDbClearAll");
      if(clearAllBtn)clearAllBtn.addEventListener("click",()=>{
        const ds=document.getElementById("diseaseSearch");if(ds){ds.value="";ds.dispatchEvent(new Event("input"));}
        diseaseFilter="";renderAzNav();renderDiseaseDb();
      });
    }
    return;
  }
  const pk=(ja,en)=>currentLang==="ja"?(ja||en||""):(en||ja||"");
  const shown=filtered.slice(0,diseaseDisplayLimit);
  list.innerHTML=shown.map(d=>{
    if(d._catHeader){const cat=DISEASE_CATEGORIES[d._catHeader];const lbl=currentLang==="ja"?(cat?.ja||"その他"):(cat?.en||"Other");return`<div class="disease-cat-header" role="heading" aria-level="3">${lbl}</div>`;}
    const diseaseName=d.name_ja||d.name||"Disease";
    const desc=pk(d.description_ja,d.description)||buildFieldFallback(t("dtDescription"),diseaseName);
    const patho=pk(d.pathophysiology_ja,d.pathophysiology)||buildFieldFallback(t("dtPathophysiology"),diseaseName);
    const causes=pk(d.causes_ja,d.causes)||buildFieldFallback(t("dtCauses"),diseaseName);
    const prevention=pk(d.prevention_ja,d.prevention)||buildFieldFallback(t("dtPrevention"),diseaseName);
    const treatment=pk(d.treatment_ja,d.treatment)||buildFieldFallback(t("dtTreatment"),diseaseName);
    const prognosis=pk(d.prognosis_detailed_ja,d.prognosis_detailed)||pk(d.prognosis_ja,d.prognosis)||buildFieldFallback(t("dtPrognosis"),diseaseName);
    /* Clinical signs (臨床徴候) and diagnostic work-up (診断) are evidence-grounded
       fields present in the record but historically not surfaced. Show them only
       when real content exists (no auto-fallback) so records without them stay clean. */
    const clinicalSigns=pk(d.clinical_signs_ja,d.clinical_signs);
    const diagnosis=pk(d.diagnosis_ja,d.diagnosis);
    const dNameEn=highlightMatch(d.name||"",search);
    const dNameJa=highlightMatch(d.name_ja||"",search);
    const dPrimary=currentLang==="ja"?dNameJa:dNameEn;
    const dSecondary=currentLang==="ja"?dNameEn:dNameJa;
    const dDesc=desc.substring(0,80)+(desc.length>80?"...":"");
    const rehab=d.rehabilitation_protocol_ja||d.rehabilitation_protocol||"";
    const nutrition=d.nutrition_management_ja||d.nutrition_management||"";
    const recoveryWeeks=d.recovery_timeline_weeks;
    const successRate=d.success_rate;
    const mortalityRate=d.mortality_rate;
    const hasEnrichment=rehab||nutrition||recoveryWeeks||successRate!==undefined;
    const _dCat=d._cat||classifyDisease(d);
    const _dCatObj=DISEASE_CATEGORIES[_dCat];
    const _dCatLbl=currentLang==="ja"?(_dCatObj?.ja||"その他"):(_dCatObj?.en||"Other");
    return`<div class="disease-db-item" role="button" tabindex="0" aria-expanded="false" data-name="${escapeHtml(d.name||"")}" data-name-ja="${escapeHtml(d.name_ja||"")}">
      <div class="d-name">${dPrimary} <span class="d-name-ja">${dSecondary}</span></div>
      <div class="d-meta"><span class="d-cat-badge" data-cat="${escapeHtml(_dCat)}">${escapeHtml(_dCatLbl)}</span>${severityBadge(d.severity)}</div>
      <div class="d-desc">${highlightMatch(dDesc,search)}</div>
      <div class="disease-detail"><dl>
        <dt>${t("dtDescription")}</dt><dd>${escapeHtml(desc)}</dd>
        ${clinicalSigns?`<dt data-jump="signs">${t("dtClinicalSigns")}</dt><dd>${escapeHtml(clinicalSigns)}</dd>`:""}
        <dt>${t("dtPathophysiology")}</dt><dd>${escapeHtml(patho)}</dd>
        <dt>${t("dtCauses")}</dt><dd>${escapeHtml(causes)}</dd>
        ${diagnosis?`<dt data-jump="diagnosis">${t("dtDiagnosis")}</dt><dd>${escapeHtml(diagnosis)}</dd>`:""}
        <dt data-jump="prevention">${t("dtPrevention")}</dt><dd>${escapeHtml(prevention)}</dd>
        <dt data-jump="treatment">${t("dtTreatment")} ${evidenceBadge(quickAssessGrade(treatment))}</dt><dd>${renderTreatmentWithAdjunct(treatment)}${buildTreatmentDrugsPlaceholder(currentSpecies||"dog",d.name_ja||d.name||"")}</dd>
        <dt data-jump="prognosis">${t("dtPrognosis")}</dt><dd>${escapeHtml(prognosis)}</dd>
        ${(d.symptoms_display&&d.symptoms_display.length)?`<dt>${t("dtSymptoms")}</dt><dd>${escapeHtml(d.symptoms_display.map(s=>currentLang==="ja"?(s.name_ja||s.id):(s.name_en||s.id)).join("、"))}${_differentialCheckButton(d)}</dd>`:(d.symptoms?`<dt>${t("dtSymptoms")}</dt><dd>${escapeHtml(Array.isArray(d.symptoms)?d.symptoms.join(", "):(typeof d.symptoms==="object"?Object.keys(d.symptoms).join(", "):String(d.symptoms)))}${_differentialCheckButton(d)}</dd>`:"")}
        ${(d.recommended_tests_display&&d.recommended_tests_display.length)?`<dt>${t("dtRecommendedTests")}</dt><dd>${escapeHtml(d.recommended_tests_display.map(x=>currentLang==="ja"?(x.name_ja||x.id):(x.name_en||x.id)).join("、"))}</dd>`:(d.recommended_tests?`<dt>${t("dtRecommendedTests")}</dt><dd>${escapeHtml(d.recommended_tests.join(", "))}</dd>`:"")}
        ${rehab?`<dt>${currentLang==="ja"?"リハビリテーション":"Rehabilitation"}</dt><dd><pre style="white-space:pre-wrap;font-family:inherit;margin:0">${escapeHtml(rehab)}</pre></dd>`:""}
        ${nutrition?`<dt>${currentLang==="ja"?"栄養管理":"Nutrition Management"}</dt><dd><pre style="white-space:pre-wrap;font-family:inherit;margin:0">${escapeHtml(nutrition)}</pre></dd>`:""}
        ${recoveryWeeks?`<dt>${currentLang==="ja"?"回復期間":"Recovery Timeline"}</dt><dd>${currentLang==="ja"?`${recoveryWeeks}週間`:`${recoveryWeeks} weeks`}</dd>`:""}
        ${successRate!==undefined?`<dt>${currentLang==="ja"?"成功率":"Success Rate"}</dt><dd>${(successRate*100).toFixed(1)}%</dd>`:""}
        ${mortalityRate!==undefined?`<dt>${currentLang==="ja"?"死亡率":"Mortality Rate"}</dt><dd>${(mortalityRate*100).toFixed(1)}%</dd>`:""}
      </dl>${renderOrthopedicReferences(d)}<div class="anes-considerations-slot" data-anes="1" data-dn="${escapeHtml(d.name||"")}" data-dnja="${escapeHtml(d.name_ja||"")}"></div><div class="related-diseases-section" data-related="1" data-disease="${escapeHtml(d.name||"")}"></div><div class="cross-nav-links"><a href="#drugs" class="cross-nav-btn drug-nav-link" data-drug="${escapeHtml(d.name||"")}">\u{1F48A} ${currentLang==="ja"?"薬品辞書で検索":"Search Drug Dictionary"}</a><a href="#anesthesia" class="cross-nav-btn anesthesia-nav-link" data-species="${escapeHtml(currentSpecies||"")}">\u{1F489} ${currentLang==="ja"?"麻酔プロトコル":"Anesthesia Protocols"}</a>${(()=>{const proto=_emergencyProtoForDisease(d,currentSpecies||"dog");return proto?`<a href="#emergency" class="cross-nav-btn emergency-nav-link" data-proto="${escapeHtml(proto)}" style="color:#dc2626;border-color:#fecaca">\u{1F6A8} ${currentLang==="ja"?"緊急対応プロトコル":"Emergency Protocol"}</a>`:"";})()}${(()=>{const hit=_calcTabForDisease(d,currentSpecies||"dog");return hit?`<a href="#drugs" class="cross-nav-btn calc-nav-link" data-calctab="${escapeHtml(hit.tab)}" style="color:#b45309;border-color:#fcd34d">\u{1F9EE} ${currentLang==="ja"?"臨床計算機":"Clinical calculator"}</a>`:"";})()}<button type="button" class="cross-nav-btn owner-handout-btn" data-dn="${escapeHtml(d.name||"")}" data-dnja="${escapeHtml(d.name_ja||"")}">\u{1F5A8} ${currentLang==="ja"?"飼い主向け説明シートを印刷":"Print owner handout"}</button><button type="button" class="cross-nav-btn share-link-btn" data-kind="disease" data-a="${escapeHtml(currentSpecies||"")}" data-b="${escapeHtml(d.name||d.name_ja||"")}" data-title="${escapeHtml(currentLang==="ja"?(d.name_ja||d.name||""):(d.name||d.name_ja||""))}">\u{1F517} ${currentLang==="ja"?"この疾患へのリンクを共有":"Share link to this disease"}</button></div><div style="margin-top:8px"><a href="/diseases/${encodeURIComponent(currentSpecies)}/${encodeURIComponent((d.name||"").toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,''))}" target="_blank" rel="noopener noreferrer" style="font-size:.82rem;color:var(--green);font-weight:600;text-decoration:none">📖 ${currentLang==="ja"?"詳細ページを見る":"View full page"} →</a></div>${d.content_origin?`<div class="missing-note">${currentLang==="ja"?"データソース":"Content source"}: ${escapeHtml(contentOriginLabel(d.content_origin))}</div>`:""}${renderCitationMap(d)}${renderReferenceLinks(d)}${renderDataReviewNote(d)}</div>
    </div>`}).join("");
  const shownCount=shown.filter(d=>!d._catHeader).length;
  if(totalCount>shownCount){
    const remaining=totalCount-shownCount;
    const showMoreBtn=document.createElement("button");
    showMoreBtn.type="button";
    showMoreBtn.className="show-more-btn";
    showMoreBtn.style.cssText="display:block;margin:16px auto;padding:8px 24px;border:1px solid var(--gray-300);border-radius:6px;background:var(--white);cursor:pointer";
    showMoreBtn.textContent=t("showMoreItems").replace("%n%",remaining);
    showMoreBtn.addEventListener("click",function(){diseaseDisplayLimit+=100;renderDiseaseDb();});
    list.appendChild(showMoreBtn);
  }
}

function renderEmptyState(tab){
  const icons={database:"\u{1F4D6}",drugs:"\u{1F48A}",anesthesia:"\u{1F489}"};
  const msgs={database:t("emptyStateDiseaseDb"),drugs:t("emptyStateDrugs"),anesthesia:t("emptyStateAnesthesia")};
  const hint=tab==="database"?`<p class="empty-state-desc empty-state-hint">${t("emptyStateDiseaseDbHint")}</p>`:"";
  return`<div class="empty-state-prompt"><span class="empty-state-icon" aria-hidden="true">${icons[tab]||"\u{1F50D}"}</span><p class="empty-state-title">${t("emptyStateSelectSpecies")}</p><p class="empty-state-desc">${msgs[tab]||""}</p>${hint}<button type="button" class="empty-state-btn" data-action="scroll-to-species">${t("emptyStateSelectBtn")}</button></div>`;
}

/* 全種横断の疾患検索（動物種未選択時にDBタブから直接調べられるようにする） */
let _xspeciesDiseaseReqId=0;
function renderCrossSpeciesDiseaseSearch(query){
  const list=document.getElementById("diseaseDbList");
  if(!list)return;
  const reqId=++_xspeciesDiseaseReqId;
  const dbCountEl=document.getElementById("diseaseDbCount");if(dbCountEl)dbCountEl.textContent="";
  list.innerHTML=`<div class="xspecies-searching" style="padding:16px;text-align:center;color:var(--gray-500)">${escapeHtml(t("xspeciesSearching"))}</div>`;
  fetchWithTimeout(`/api/diseases?q=${encodeURIComponent(query)}&limit=60`).then(r=>r.json()).then(data=>{
    if(reqId!==_xspeciesDiseaseReqId)return;
    const diseases=(data&&data.diseases)||[];
    const _searchBox=document.getElementById("diseaseSearch");
    if(!diseases.length){_renderPinningAnchor(_searchBox,()=>{list.innerHTML=`<div role="status" style="padding:20px;text-align:center;color:var(--gray-500)">${escapeHtml(t("noDiseaseMatch"))}</div>`;});return;}
    const items=diseases.map(d=>{
      const spId=d.species||"";
      const sp=SPECIES.find(s=>s.id===spId);
      const spIcon=SPECIES_ICONS[spId]||"\u{1F43E}";
      const spLabel=sp?(currentLang==="ja"?sp.name:sp.nameEn):spId;
      const label=currentLang==="ja"?(d.name_ja||d.name||""):(d.name||d.name_ja||"");
      const sub=currentLang==="ja"?(d.name||""):(d.name_ja||"");
      return`<button type="button" class="xspecies-result" data-name="${escapeHtml(d.name||d.name_ja||"")}" data-species="${escapeHtml(spId)}"><span class="xspecies-result-sp"><span aria-hidden="true">${spIcon}</span> ${escapeHtml(spLabel)}</span><span class="xspecies-result-name">${escapeHtml(label)}${sub?`<span class="xspecies-result-sub">${escapeHtml(sub)}</span>`:""}</span></button>`;
    }).join("");
    _renderPinningAnchor(_searchBox,()=>{list.innerHTML=`<div class="xspecies-results-label">${escapeHtml(t("xspeciesResultsLabel"))}</div>${items}`;});
    if(dbCountEl)dbCountEl.textContent=t("diseaseCount").replace("%filtered%",diseases.length).replace("%total%",diseases.length);
  }).catch(err=>{
    if(reqId!==_xspeciesDiseaseReqId)return;
    debugError("cross-species disease search failed:",err);
    list.innerHTML=`<div role="alert" style="padding:20px;text-align:center;color:var(--gray-500)">${escapeHtml(t("loadFailed"))}</div>`;
  });
}

/* 横断検索結果クリック時: その種を選択して疾患DBで該当疾患を開く */
/* Deep links (2026-10): "#drug=<id>" and "#disease=<species>:<name>" jump
   straight to an expanded drug/disease detail. Lets a vet share or bookmark
   the exact entry (or open it from a home-screen shortcut) and land on it in
   one tap on mobile, instead of re-searching. Waits for the async lists
   (drug dictionary / species disease DB) before landing. */
function _deepLinkFor(kind,a,b){
  const base=location.origin+location.pathname;
  if(kind==="drug")return base+"#drug="+encodeURIComponent(a||"");
  return base+"#disease="+encodeURIComponent(a||"")+":"+encodeURIComponent(b||"");
}
function _parseDeepLinkHash(hash){
  const h=(hash||"").replace(/^#/,"");
  let m=h.match(/^drug=(.+)$/);
  if(m){let id="";try{id=decodeURIComponent(m[1]);}catch(_){return null;}return id?{kind:"drug",id}:null;}
  m=h.match(/^disease=([^:]+):(.+)$/);
  if(m){let sp="",nm="";try{sp=decodeURIComponent(m[1]);nm=decodeURIComponent(m[2]);}catch(_){return null;}
    if(!nm||!SPECIES_ICONS[sp])return null;return{kind:"disease",species:sp,name:nm};}
  return null;
}
function _handleDeepLinkHash(hash){
  const link=_parseDeepLinkHash(hash);
  if(!link)return false;
  if(link.kind==="drug"){
    switchView("drugs",{silent:true});
    if(!drugsLoaded)loadDrugDictionary();
    let tries=0;
    const land=()=>{
      if(!drugsLoaded){if(tries++<60)setTimeout(land,200);return;}
      const q=link.id.toLowerCase();
      const findLocal=key=>allDrugs.find(x=>(x.id||"").toLowerCase()===key)||allDrugs.find(x=>(x.name||"").toLowerCase()===key||(x.name_ja||"")===link.id||(x.aliases||[]).some(a=>String(a).toLowerCase()===key));
      const go=d=>navigateToDrug(currentLang==="ja"?(d.name_ja||d.name):(d.name||d.name_ja));
      const notFound=()=>showToast(currentLang==="ja"?"リンク先の薬品が見つかりませんでした":"Linked drug not found","error");
      const d=findLocal(q);
      if(d){go(d);return;}
      /* 2026-10 第76弾: 統合・改名された旧 id（例: palladia→toceranib）のブックマーク・共有リンクは
         サーバーの別名解決（/api/drugs/<id>）で正準 id に読み替えてから着地する。 */
      fetchWithTimeout(`/api/drugs/${encodeURIComponent(link.id)}`).then(r=>r.ok?r.json():null).then(j=>{
        const cid=((j&&(j.drug||j))||{}).id;
        const hit=cid?findLocal(String(cid).toLowerCase()):null;
        if(hit)go(hit);else notFound();
      }).catch(notFound);
    };
    land();
    return true;
  }
  if(link.species!==currentSpecies){openDiseaseAcrossSpecies(link.name,link.species);return true;}
  switchView("database",{silent:true});
  let tries=0;
  const wait=()=>{
    const ready=allDiseases.some(d=>d.name===link.name||d.name_ja===link.name);
    if(!ready&&tries++<40){setTimeout(wait,150);return;}
    openDiseaseAcrossSpecies(link.name,link.species);
  };
  wait();
  return true;
}
async function shareDeepLink(url,title){
  try{
    if(navigator.share&&/Mobi|Android|iPhone|iPad/i.test(navigator.userAgent||"")){await navigator.share({title:title||"VetDict",url});return;}
  }catch(e){if(e&&e.name==="AbortError")return;}
  try{
    if(navigator.clipboard&&navigator.clipboard.writeText){await navigator.clipboard.writeText(url);showToast(currentLang==="ja"?"リンクをコピーしました":"Link copied","success");return;}
  }catch(_){}
  window.prompt(currentLang==="ja"?"このリンクをコピーしてください":"Copy this link",url);
}
function openDiseaseAcrossSpecies(name,species,opts){
  const needSwitch=species&&species!==currentSpecies;
  /* Cross-view entries (chat candidate cards, drug → "diseases using this drug",
     emergency/calculator pivots) had no way back to where the vet was — offer the
     same "← 戻る" bar as navigateToDiseaseDb, returning to the tapped card
     (2026-10 第77弾). */
  const fromView=currentView;
  if(fromView&&fromView!=="database")_pushNavHistory(fromView,"database",name);
  if(needSwitch&&typeof selectSpecies==="function")selectSpecies(species);
  switchView("database");
  if(fromView&&fromView!=="database")_showBackNav("diseaseBackNav","diseaseSearch");
  const panel=document.getElementById("viewDatabase");
  if(panel)scrollToAnchor(panel);
  let tries=0;
  const apply=()=>{
    /* 種切替後は loadDiseaseDb が非同期で allDiseases を更新する。対象疾患がロード済みになるまで待つ
       （前の種のデータが残っていても誤って処理しないよう、疾患名の存在で判定） */
    if(needSwitch){
      const ready=currentSpecies===species&&allDiseases.some(d=>d.name===name||d.name_ja===name);
      if(!ready&&tries++<25){setTimeout(apply,150);return;}
    }
    diseaseFilter="";diseaseDisplayLimit=100;
    const input=document.getElementById("diseaseSearch");
    if(input)input.value=name;
    renderDiseaseDb();
    const list=document.getElementById("diseaseDbList");
    if(list){
      const pick=_pickListItemByName(list,name);
      if(pick&&!pick.querySelector(".disease-detail.open"))toggleDbItem(pick);
      /* 2026-10 第79弾: chat candidate cards' 「💊 治療を見る」 lands directly on the
         treatment section (the reason the vet tapped) instead of the panel top —
         on a phone description/pathophysiology/causes came first, several screens
         above. Waits for the detail to render, then re-anchors (the new
         scrollToAnchor releases toggleDbItem's settle watcher). */
      const sec=opts&&opts.section;
      if(pick&&sec){
        let n=0;
        const go=()=>{
          const det=pick.querySelector(".disease-detail.open");
          const el=det&&(sec==="drugs"?det.querySelector(".treatment-drugs-section"):det.querySelector(`[data-jump="${sec}"]`));
          if(el){scrollToAnchor(el,{settle:false});return;}
          if(n++<20)setTimeout(go,100);
        };
        setTimeout(go,350);
      }
    }
  };
  setTimeout(apply,needSwitch?200:0);
}
document.addEventListener("click",function(e){
  const btn=e.target.closest('[data-action="scroll-to-species"]');
  if(!btn)return;
  const target=document.getElementById("speciesSection");
  if(target)scrollToAnchor(target);
});

/* --- Cross-view navigation history (shared by all views) --- */
let _navHistory=[];
/* Return-point capture (2026-10 第77弾): remember what was tapped right before a
   cross-view jump (a treatment-drug chip inside a disease card, a chat candidate
   card's DB link…) so "← 戻る" lands back on that exact card/section instead of the
   top of the originating tab — on a phone the vet otherwise had to scroll back
   through a long protocol to find where they were reading. */
let _lastNavTrigger=null;
document.addEventListener("click",function(e){_lastNavTrigger=e.target;},true);
function _navReturnAnchor(el){
  if(!el||!el.closest)return null;
  return el.closest(".treatment-drugs-section,.cross-nav,.detail-section")||el.closest(".disease-db-item,.disease-result,.chat-disease-card,.chat-msg")||null;
}
function _pushNavHistory(fromView,toView,query){
  _navHistory.push({from:fromView,to:toView,query:query||"",ts:Date.now(),anchor:_navReturnAnchor(_lastNavTrigger)});
  if(_navHistory.length>10)_navHistory.shift();
}
function _showBackNav(containerId,searchInputId){
  const c=document.getElementById(containerId);
  if(!c||!_navHistory.length)return;
  const last=_navHistory[_navHistory.length-1];
  const vn={checker:{ja:"鑑別診断",en:"Checker"},database:{ja:"疾患DB",en:"Disease DB"},chat:{ja:"臨床相談",en:"Chat"},drugs:{ja:"薬品辞書",en:"Drugs"},anesthesia:{ja:"麻酔",en:"Anesthesia"},emergency:{ja:"緊急",en:"Emergency"}};
  const fn=vn[last.from]?(currentLang==="ja"?vn[last.from].ja:vn[last.from].en):last.from;
  c.innerHTML=`<button type="button" class="nav-back-btn" data-cid="${containerId}" data-sid="${searchInputId}">← ${fn}${currentLang==="ja"?"に戻る":""}</button><button type="button" class="nav-clear-btn" data-cid="${containerId}" data-sid="${searchInputId}">✕ ${currentLang==="ja"?"検索クリア":"Clear"}</button>`;
  c.style.display="flex";
}
document.addEventListener("click",function(e){
  const bb=e.target.closest(".nav-back-btn");
  if(bb){const si=bb.dataset.sid;if(si){const inp=document.getElementById(si);if(inp){inp.value="";inp.dispatchEvent(new Event("input"));}}const ci=document.getElementById(bb.dataset.cid);if(ci){ci.style.display="none";ci.innerHTML="";}if(_navHistory.length){const last=_navHistory.pop();switchView(last.from);
    /* switchView only auto-scrolls when the mobile menu was open, so a back tap on
       desktop switched the tab but left the page at its previous scroll position —
       the returned panel (which sits far below the landing sections) could be
       off-screen. Carry the viewport to the returned view's useful entry point,
       mirroring the tab-click and cross-link navigation. */
    const rv=last.from;const target=rv==="checker"?document.getElementById("speciesSection"):document.getElementById("view"+rv.charAt(0).toUpperCase()+rv.slice(1));
    /* Prefer the exact card/section that was tapped (still in the DOM and visible
       after the view switch); fall back to the view's entry point. */
    const back=last.anchor&&last.anchor.isConnected&&last.anchor.offsetParent!==null?last.anchor:null;
    if(back)scrollToAnchor(back);else if(target)scrollToAnchor(target);}return;}
  const cb=e.target.closest(".nav-clear-btn");
  if(cb){const si=cb.dataset.sid;if(si){const inp=document.getElementById(si);if(inp){inp.value="";inp.dispatchEvent(new Event("input"));}}const ci=document.getElementById(cb.dataset.cid);if(ci){ci.style.display="none";ci.innerHTML="";}return;}
});

let _drugNavReturnView=null;
function navigateToDrug(drugName,opts){
  _pushNavHistory(currentView,"drugs",drugName);
  _drugNavReturnView=currentView;
  switchView("drugs");
  const input=document.getElementById("drugSearch");
  if(input){input.value=drugName;input.dispatchEvent(new Event("input"));}
  _showBackNav("drugBackNav","drugSearch");
  const panel=document.getElementById("viewDrugs");
  if(panel)scrollToAnchor(panel);
  setTimeout(()=>{
    const list=document.getElementById("drugList");
    if(!list)return;
    /* Prefer the item whose base name exactly matches the search term. The drug
       filter is a substring match, so "デトミジン" also lists Medetomidine and
       "メデトミジン" also lists Dexmedetomidine; matching the base name (before any
       brand suffix in parentheses) lands on the intended drug, not the first row. */
    const pick=_pickListItemByName(list,drugName);
    if(pick&&!pick.querySelector(".disease-detail.open"))toggleDbItem(pick);
    /* 2026-10 第78弾: 疾患の「治療に関連する薬品」チップから来た場合は、その動物種の
       用量カードに直接着地する（スマホでは作用機序・副作用・禁忌の数画面下にあり、
       獣医師が薬品を開く目的はまさにその1行）。カードは展開時に描画されるため短時間待つ。 */
    /* toggleDbItem's own reading-position scroll runs on the next frame — land after it. */
    if(pick&&opts&&opts.landDose)setTimeout(()=>_landOnSpeciesDose(pick,0,opts.species),300);
  },350);
}
/* 2026-10 第82弾: species を渡すとその動物種の用量カード（data-sp）に着地する —
   チャット回答の薬品リンクは相談中の動物種が currentSpecies と異なることがあるため。 */
function _landOnSpeciesDose(item,tries,sp){
  const n=tries||0;
  const open=".disease-detail.open ";
  const hl=(sp&&item.querySelector(open+'.drug-species-card[data-sp="'+CSS.escape(sp)+'"]'))||item.querySelector(open+".drug-species-highlight");
  if(hl){
    if(sp&&!hl.classList.contains("drug-species-highlight")){hl.classList.add("chat-card-flash");setTimeout(()=>hl.classList.remove("chat-card-flash"),1200);}
    scrollToAnchor(hl,{settle:false});trackEvent("drug_dose_landing",{});return;
  }
  if(n<12)setTimeout(()=>_landOnSpeciesDose(item,n+1,sp),120);
}
/* Differential pivot: one tap from a disease-detail symptom list to the symptom
   checker pre-filled with that disease's own signs, auto-analyzed. Lets a vet
   reading a disease immediately see what else presents the same way ("reverse
   lookup"), landing directly on the ranked results. Symptom IDs are filtered
   against the checker vocabulary for the loaded species, so an unmappable set
   degrades to a toast instead of a broken checker state. */
function _differentialCheckButton(d){
  let ids=[];
  if(Array.isArray(d.symptoms_display)&&d.symptoms_display.length)ids=d.symptoms_display.map(s=>s&&s.id).filter(Boolean);
  else if(Array.isArray(d.symptoms))ids=d.symptoms.filter(s=>typeof s==="string");
  else if(d.symptoms&&typeof d.symptoms==="object")ids=Object.keys(d.symptoms);
  if(!ids.length)return "";
  return `<div class="diff-check-nav"><button type="button" class="differential-check-btn" data-ids="${escapeHtml(ids.join(","))}">\u{1F50D} ${currentLang==="ja"?"この症状セットで鑑別チェック（似た疾患を探す）":"Run differential with these signs"} →</button></div>`;
}
function runDifferentialFromDisease(idsCsv){
  const ids=String(idsCsv||"").split(",").filter(Boolean);
  const valid=new Set((symptomData||[]).map(s=>s.id));
  const usable=ids.filter(id=>valid.has(id));
  if(!usable.length){
    if(typeof showToast==="function")showToast(currentLang==="ja"?"この疾患の症状はチェッカー項目に対応していません":"These signs are not in the checker's symptom list","warning");
    return;
  }
  selectedSymptoms=new Set(usable);
  renderSelectedSymptoms();
  renderSymptomList(symptomData);
  _pushNavHistory(currentView,"checker","");
  switchView("checker");
  trackEvent("differential_from_disease",{species:currentSpecies,symptom_count:usable.length});
  doAnalyze();
}
/* Guided-consultation → checker pivot: carry the interview's confirmed symptom
   set into the checkbox checker pre-selected and auto-analyzed, so the vet can
   fine-tune signs one checkbox at a time instead of restarting the interview.
   Completes the two-way flow with the checker's low-confidence banner, which
   already pivots checker → guided mode. Waits for the species' checker
   vocabulary to load when the guided species differs from the loaded one. */
function _runCheckerWithSymptoms(sp,ids,evName){
  /* Shared carry-over: pre-select a symptom-ID set in the checkbox checker,
     switch to it (waiting out an async species load if needed) and auto-run
     the analysis. Used by the guided-consultation final result and the
     free-input chat result (2026-08: the free-chat path previously had no
     refine pivot, so adjusting one sign meant re-typing the whole complaint). */
  if(!ids.length)return;
  const needSwitch=sp!==currentSpecies;
  if(needSwitch&&typeof selectSpecies==="function")selectSpecies(sp);
  let tries=0;
  const apply=()=>{
    const valid=new Set((symptomData||[]).map(s=>s.id));
    const usable=ids.filter(id=>valid.has(id));
    if(needSwitch&&(currentSpecies!==sp||!usable.length)&&tries++<25){setTimeout(apply,150);return;}
    if(!usable.length){
      if(typeof showToast==="function")showToast(currentLang==="ja"?"症状セットをチェッカーに引き継げませんでした":"Could not carry the symptom set into the checker","warning");
      return;
    }
    selectedSymptoms=new Set(usable);
    renderSelectedSymptoms();
    renderSymptomList(symptomData);
    _pushNavHistory(currentView,"checker","");
    switchView("checker");
    trackEvent(evName,{species:sp,symptom_count:usable.length});
    doAnalyze();
  };
  setTimeout(apply,needSwitch?200:0);
}
function runCheckerFromGuided(){
  const sp=guidedState.species||currentSpecies||"dog";
  _runCheckerWithSymptoms(sp,(guidedState.selectedSymptoms||[]).slice(),"checker_from_guided");
}
/* Related diseases: compute the closest differentials for a disease by counting
   shared symptoms across the currently-loaded species list (allDiseases), mirroring
   the server-rendered SEO page. Rendered lazily on expand so browsing stays fast.
   Clicking a chip jumps to that disease and expands it (navigateToDiseaseDb). */
function _diseaseSymptomSet(d){
  const s=d&&d.symptoms;
  if(Array.isArray(s))return new Set(s);
  if(s&&typeof s==="object")return new Set(Object.keys(s));
  return new Set();
}
function computeRelatedDiseases(diseaseName,maxItems){
  if(!Array.isArray(allDiseases)||!allDiseases.length)return [];
  const self=allDiseases.find(x=>(x.name||"")===diseaseName||(x.name_ja||"")===diseaseName);
  if(!self)return [];
  const mine=_diseaseSymptomSet(self);
  if(mine.size<2)return [];
  const out=[];
  for(const other of allDiseases){
    if(other===self||other._catHeader)continue;
    if((other.name||"")===(self.name||""))continue;
    let shared=0;
    const os=_diseaseSymptomSet(other);
    for(const sym of os){if(mine.has(sym)){shared++;}}
    if(shared>=2)out.push({name:other.name||"",name_ja:other.name_ja||"",shared:shared});
  }
  out.sort((a,b)=>b.shared-a.shared);
  return out.slice(0,maxItems||6);
}
function hydrateRelatedDiseases(root){
  const holders=(root||document).querySelectorAll(".related-diseases-section[data-related='1']");
  holders.forEach(holder=>{
    holder.dataset.related="0";
    const name=holder.dataset.disease||"";
    const related=computeRelatedDiseases(name,6);
    if(!related.length){holder.remove();return;}
    const heading=currentLang==="ja"?"関連する疾患（共通症状）":"Related Diseases (shared signs)";
    const chips=related.map(r=>{
      const label=currentLang==="ja"?(r.name_ja||r.name):(r.name||r.name_ja);
      return `<button type="button" class="related-disease-chip" data-name="${escapeHtml(r.name||r.name_ja)}">${escapeHtml(label)}<span class="related-disease-shared">${r.shared}</span></button>`;
    }).join("");
    holder.innerHTML=`<div class="related-diseases-heading">${heading}</div><div class="related-diseases-list">${chips}</div>`;
  });
}
/* Pick the list row whose name exactly matches the navigation query. The list
   filter is a substring match, so navigating to "Gastritis" also lists
   "Chronic Gastritis" (which sorts first) — expanding the first row then opens
   the WRONG disease. Prefer an exact base-name match (before any parenthetical
   suffix, case-insensitive) in either language, mirroring the same fix already
   applied to drug navigation; fall back to the first row only when nothing
   matches exactly. */
/* 2026-10 第74弾: 疾患DB・薬品・麻酔・救急タブの検索欄で Enter（スマホの「検索」キー）を
   押すとキーボードを閉じ、結果の先頭（名前が完全一致する行、または結果が1件ならその行を展開）へ
   着地する。従来は Enter を押しても何も起きず、キーボードが結果を覆ったままだった。
   入力の debounce（200ms）後の再描画を待ってから着地する。 */
function setupListSearchEnter(){
  const pairs={diseaseSearch:"diseaseDbList",drugSearch:"drugList",anesthesiaSearch:"anesthesiaList",emergencySearch:"emergencyList"};
  Object.entries(pairs).forEach(([inputId,listId])=>{
    const input=document.getElementById(inputId);
    if(!input||input.dataset.enterLanding)return;
    input.dataset.enterLanding="1";
    input.addEventListener("keydown",e=>{
      if(e.key!=="Enter"||e.isComposing)return;
      e.preventDefault();
      input.blur();
      const q=(input.value||"").trim();
      setTimeout(()=>{
        const list=document.getElementById(listId);
        if(!list)return;
        const items=[...list.querySelectorAll(".disease-db-item")];
        if(!items.length){scrollToAnchor(list);return;}
        const base=v=>String(v||"").toLowerCase().split(/[(（]/)[0].trim();
        const exact=q&&items.find(it=>base(it.dataset.name)===base(q)||base(it.dataset.nameJa)===base(q));
        const target=exact||items[0];
        /* 行展開は toggleDbItem 自身が読みやすい位置へ1回だけスクロールする */
        if((exact||items.length===1)&&target.getAttribute("aria-expanded")!=="true"&&typeof toggleDbItem==="function"){
          toggleDbItem(target);
        }else{
          scrollToAnchor(target,{settle:false});
        }
      },260);
    });
  });
}
function _pickListItemByName(list,query){
  const items=[...list.querySelectorAll(".disease-db-item")];
  if(!items.length)return null;
  const base=s=>String(s||"").toLowerCase().split(/[(（]/)[0].trim();
  const target=base(query);
  return items.find(it=>base(it.dataset.name)===target||base(it.dataset.nameJa)===target)||items[0];
}
function navigateToDiseaseDb(query){
  _pushNavHistory(currentView,"database",query);
  switchView("database");
  const input=document.getElementById("diseaseSearch");
  if(input){input.value=query;input.dispatchEvent(new Event("input"));}
  _showBackNav("diseaseBackNav","diseaseSearch");
  const panel=document.getElementById("viewDatabase");
  if(panel)scrollToAnchor(panel);
  setTimeout(()=>{
    const list=document.getElementById("diseaseDbList");
    if(!list)return;
    const pick=_pickListItemByName(list,query);
    if(pick&&!pick.querySelector(".disease-detail.open"))toggleDbItem(pick);
  },350);
}

/* タブ/メニューのタップ後に着地させる要素。検索主体のビュー（薬品/疾患DB/麻酔/救急）は
   パネル先頭ではなく検索入力欄に直接着地させ、タップ→即入力できるようにする。
   薬品タブはパネル先頭に比較表・相互作用チェッカーのアコーディオンがあり、
   パネル先頭着地では検索欄が画面外に残っていた（利用者報告）。 */
function _navLandingTarget(view){
  if(view==="checker")return document.getElementById("speciesSection")||document.getElementById("viewChecker");
  /* 相談タブ: モード切替（自由入力/問診）＋チャット欄が見える位置に着地 */
  if(view==="chat")return document.querySelector("#viewChat .chat-mode-toggle")||document.getElementById("viewChat");
  const searchInputs={database:"diseaseSearch",drugs:"drugSearch",anesthesia:"anesthesiaSearch",emergency:"emergencySearch"};
  const input=searchInputs[view]?document.getElementById(searchInputs[view]):null;
  if(input)return input.closest(".symptom-search")||input;
  return document.getElementById("view"+view.charAt(0).toUpperCase()+view.slice(1));
}
function switchView(view,opts){
  /* opts.silent — skip event tracking + auto-focus (used for initial hash routing
     on page load so the soft keyboard does not pop up unexpectedly on mobile).
     opts.focusSearch — focus the view's primary search input within the tap gesture
     so the mobile soft keyboard opens (used for explicit tab/menu taps). */
  opts=opts||{};
  if(!opts.silent)trackEvent("switch_view",{view:view});
  currentView=view;
  const views=["checker","database","chat","drugs","anesthesia","emergency"];
  const prefersReduced=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  views.forEach(v=>{
    const tab=document.getElementById("tab-"+v);
    const panel=document.getElementById("view"+v.charAt(0).toUpperCase()+v.slice(1));
    if(tab)tab.setAttribute("aria-selected",v===view);
    if(panel){
      if(v===view){panel.classList.remove("hidden");if(!prefersReduced&&!opts.silent)panel.style.animation="fade-tab-in .3s ease-out";}
      else{panel.classList.add("hidden");panel.style.animation="";}
    }
  });
  history.replaceState(null,null,"#"+view);
  updateBreadcrumb();
  updateMobileBottomNav();
  /* Re-measure the sticky chrome AFTER the breadcrumb is shown/updated: the
     breadcrumb bar is display:none until a view becomes active, so it only
     becomes measurable once this switch has happened. Measuring any earlier
     (page load, or before the switch) undercounts it and the first navigation
     lands with the panel heading tucked under the header. Callers scroll after
     switchView returns, so the offset is correct by then. */
  _syncStickyOffset();
  /* 第61弾: 動物種未選択で種依存タブ（疾患DB/麻酔）を開いたら、前回使った種
     （無ければ犬）を自動選択して検索欄＋カテゴリ＋リストを即表示する —
     「タブ→種選択画面→種タップ→戻る」の往復を1クリック削減。
     PC/スマホ下部ナビ/ハンバーガーの全経路が switchView を通るため挙動は同一。
     初期ハッシュルーティング（opts.silent）ではトーストを出さない。
     種はいつでも動物種カードから変更できる（selectSpecies が全タブへ同期）。
     薬品辞書は意図的に対象外: 全薬品リスト（全カテゴリ・全動物種）＋検索＋
     カテゴリ選択がそのまま1クリックで開く（利用者指定の画面）。 */
  if(!currentSpecies&&(view==="database"||view==="anesthesia")){
    let autoSp=lsGet("vetdict-last-species");
    if(!autoSp||!SPECIES.some(s=>s.id===autoSp))autoSp="dog";
    try{selectSpecies(autoSp,{auto:true,quiet:!!opts.silent});}catch(e){debugError("autoSpecies",e);}
  }
  if(view==="drugs"&&!drugsLoaded)loadDrugDictionary();
  if(view==="anesthesia"&&!anesthesiaLoaded)loadAnesthesiaProtocols();
  if(view==="emergency"&&!emergencyLoaded)loadEmergencyProtocols();
  /* 自動種選択が失敗した場合の安全網: 空白ではなく案内（種選択 + 横断検索ヒント）を表示 */
  if(view==="database"&&!currentSpecies){
    const dbList=document.getElementById("diseaseDbList");
    if(dbList&&!dbList.children.length)dbList.innerHTML=renderEmptyState("database");
  }
  /* フォーカス制御:
     - opts.silent（初期ハッシュルーティング）: フォーカスしない（モバイルでキーボードが勝手に出ない）
     - opts.focusSearch（タブ/メニューのタップ）: 検索ボックスへ同期フォーカス → モバイルでキーボードが開く
     - それ以外（既定）: パネル自体へプログラムフォーカス（キーボードは出さない） */
  const activePanel=document.getElementById("view"+view.charAt(0).toUpperCase()+view.slice(1));
  const searchIds={database:"diseaseSearch",chat:"chatInput",drugs:"drugSearch",anesthesia:"anesthesiaSearch",emergency:"emergencySearch"};
  const searchEl=searchIds[view]?document.getElementById(searchIds[view]):null;
  if(opts.silent){
    /* 初期ルーティング: フォーカスもキーボードも出さない */
  }else if(opts.focusSearch&&searchEl){
    /* ユーザー操作と同じ同期コンテキストで focus → iOS/Android でソフトキーボードが起動する */
    try{searchEl.focus({preventScroll:true});}catch(_){searchEl.focus();}
  }else if(activePanel){
    if(!activePanel.hasAttribute("tabindex"))activePanel.setAttribute("tabindex","-1");
    try{activePanel.focus({preventScroll:true});}catch(_){activePanel.focus();}
  }
  /* モバイル: ハンバーガーメニューを閉じる + コンテンツへスクロール */
  const nav=document.getElementById("mainNav");
  if(nav&&nav.classList.contains("open")){
    nav.classList.remove("open");
    const hb=document.querySelector(".hamburger");
    if(hb)hb.setAttribute("aria-expanded","false");
    if(activePanel)setTimeout(()=>scrollToAnchor(_navLandingTarget(view)||activePanel),100);
  }
}

function setupNavigation(){
  const nav=document.getElementById("mainNav");
  if(!nav){debugWarn("mainNav element not found");return;}
  nav.addEventListener("click",e=>{
    const tab=e.target.closest("[role=tab]");
    if(!tab)return;
    const view=tab.dataset.view;
    const menuWasOpen=nav.classList.contains("open");
    switchView(view,{focusSearch:true});
    /* On desktop the content panels sit far below the landing sections, so a
       bare view switch happens off-screen and looks like a no-op. Scroll the
       chosen panel (or the species picker, which is the checker's entry point)
       into view. switchView already scrolls when the mobile menu was open. */
    if(!menuWasOpen){
      const target=_navLandingTarget(view);
      if(target)scrollToAnchor(target);
    }
  });
  // Keyboard navigation: arrow keys between tabs
  nav.addEventListener("keydown",e=>{
    const tabs=[...nav.querySelectorAll("[role=tab]")];
    const idx=tabs.indexOf(document.activeElement);
    if(idx<0)return;
    let next=-1;
    if(e.key==="ArrowRight")next=(idx+1)%tabs.length;
    else if(e.key==="ArrowLeft")next=(idx-1+tabs.length)%tabs.length;
    if(next>=0){e.preventDefault();tabs[next].focus();switchView(tabs[next].dataset.view);}
  });
  // Listen for hash changes (browser back/forward)
  window.addEventListener("hashchange",()=>{
    const hash=location.hash.replace("#","");
    if(["checker","database","chat","drugs","anesthesia","emergency"].includes(hash))switchView(hash);
    else _handleDeepLinkHash(hash);
  });
}

function setupChat(){
  const chatSend=document.getElementById("chatSend");
  const chatInput=document.getElementById("chatInput");
  const landingChatSend=document.getElementById("landingChatSend");
  const landingChatInput=document.getElementById("landingChatInput");
  if(chatSend)chatSend.addEventListener("click",()=>sendChatMessage());
  if(chatInput)chatInput.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.isComposing)sendChatMessage();});
  if(landingChatSend)landingChatSend.addEventListener("click",()=>sendLandingChat());
  if(landingChatInput)landingChatInput.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.isComposing)sendLandingChat();});
  attachChatCharCounter(chatInput);
  addChatQuickSuggestions();
}

function attachChatCharCounter(input){
  if(!input||!input.maxLength||input.maxLength<=0)return;
  const row=input.closest(".chat-input-row");
  if(!row||row.querySelector(".chat-char-counter"))return;
  const max=input.maxLength;
  const counter=document.createElement("div");
  counter.className="chat-char-counter";
  counter.setAttribute("aria-live","off");
  const update=()=>{
    const n=input.value.length;
    counter.textContent=`${n}/${max}`;
    counter.classList.toggle("near-limit",n>=Math.floor(max*0.8));
    counter.classList.toggle("at-limit",n>=max);
  };
  input.addEventListener("input",update);
  row.insertAdjacentElement("afterend",counter);
  update();
}

function addChatQuickSuggestions(){
  const welcome=document.getElementById("chatWelcome");
  if(!welcome||welcome.querySelector(".chat-quick-suggestions"))return;
  const suggestions=currentLang==="ja"
    ?["犬 嘔吐 食欲不振","猫 くしゃみ 鼻水 目やに","犬 多飲多尿 体重減少","猫 血尿 頻尿","ウサギ 食べない お腹が張っている"]
    :["dog vomiting lethargy","cat sneezing nasal discharge","dog PU/PD weight loss","cat hematuria stranguria","rabbit anorexia bloating"];
  const div=document.createElement("div");
  div.className="chat-quick-suggestions";
  div.innerHTML=`<span class="chat-quick-label">${currentLang==="ja"?"💬 タップで入力:":"💬 Quick input:"}</span>`
    +suggestions.map(s=>`<button class="chat-quick-btn">${s}</button>`).join("");
  div.querySelectorAll(".chat-quick-btn").forEach(btn=>{
    btn.addEventListener("click",()=>{
      const input=document.getElementById("chatInput");
      const send=document.getElementById("chatSend");
      if(input)input.value=btn.textContent;
      if(send)send.click();
    });
  });
  welcome.appendChild(div);
}
function stripGuidanceFromResponse(response,guidance){
  if(!response||!guidance)return response||"";
  return response.startsWith(guidance)?response.slice(guidance.length).trimStart():response;
}

function renderSpeciesGuidance(containerId,guidance){
  if(!guidance)return;
  const msgs=document.getElementById(containerId);
  if(!msgs)return;
  const div=document.createElement("div");
  div.className="species-guidance";
  div.textContent=guidance;
  msgs.appendChild(div);
  msgs.scrollTop=msgs.scrollHeight;
}

/* 2026-10 第42回: サーバーがメッセージ内の動物種名（「猫 …」等）で解析種を
   切り替えた場合、その旨を必ず表示する。従来は「皮膚がベタベタ」が魚（ベタ）に
   誤検出されても無言で切り替わり、選択した種と違う鑑別が出ていた。 */
function _noteChatSpeciesSwitch(sentSpecies,data,container){
  if(!data||!data.species||!sentSpecies||data.species===sentSpecies)return;
  const sp=SPECIES.find(s=>s.id===data.species);
  const label=sp?(currentLang==="ja"?sp.name:sp.nameEn):data.species;
  const msg=currentLang==="ja"
    ?`メッセージ内の動物種名から「${label}」として解析しました。別の動物種の場合は動物種を選び直してください。`
    :`Analysed as ${label} based on the species named in your message. Re-select the species if this is wrong.`;
  if(container&&container.id!=="chatMessages"){
    const d=document.createElement("div");d.className="chat-msg bot-brief species-switch-note";d.setAttribute("role","status");d.textContent=msg;container.appendChild(d);
  }else{
    addChatMsg(msg,"bot-brief");
  }
}

const _CHAT_MAX_RETRIES=3;
let _landingChatRetries=0;
let _chatRetries=0;

function sendLandingChat(isRetry){
  const input=document.getElementById("landingChatInput"),text=input.value.trim();if(!text)return;
  const sendBtn=input.closest(".chat-input-row")?.querySelector("button");
  // Reset retry counter for a fresh user-initiated send so a previous failure
  // doesn't prevent retries on a new question.
  if(!isRetry)_landingChatRetries=0;
  input.value="";input.disabled=true;if(sendBtn)sendBtn.disabled=true;
  const msgs=document.getElementById("landingChatMessages");
  const userDiv=document.createElement("div");userDiv.className="chat-msg user";userDiv.textContent=text;msgs.appendChild(userDiv);msgs.scrollTop=msgs.scrollHeight;
  const species=chatSpecies||currentSpecies||"dog";
  const loading=document.createElement("div");loading.className="chat-msg bot typing-indicator";loading.innerHTML='<span class="dot"></span><span class="dot"></span><span class="dot"></span>';msgs.appendChild(loading);msgs.scrollTop=msgs.scrollHeight;
  fetchWithTimeout("/api/diagnostic-chat/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:text,species:species,previous_symptoms:chatAccumulatedSymptoms,lang:currentLang})},20000)
  .then(r=>{if(!r.ok)throw new Error(`HTTP ${r.status}`);return r.json();})
  .then(data=>{
    loading.remove();input.disabled=false;if(sendBtn)sendBtn.disabled=false;input.focus();
    if(!data){addChatMsg(t("noResponse"),"bot");return;}
    _noteChatSpeciesSwitch(species,data,msgs);
    if(data.species)chatSpecies=data.species;
    if(data.accumulated_symptoms) chatAccumulatedSymptoms=data.accumulated_symptoms;
    renderChatResult(msgs,data);
    /* Keep a single "Continue in Clinical Chat" affordance — remove any from a
       previous response so they don't stack up across multiple messages. */
    msgs.querySelectorAll(".landing-chat-continue").forEach(el=>el.remove());
    const continueBtn=document.createElement("div");
    continueBtn.className="landing-chat-continue";
    continueBtn.innerHTML=`<button class="landing-continue-btn">${currentLang==="ja"?"臨床相談で詳しく相談する →":"Continue in Clinical Chat →"}</button>`;
    continueBtn.querySelector("button").addEventListener("click",()=>{
      switchView("chat");
      const mainMsgs=document.getElementById("chatMessages");
      if(mainMsgs){
        const clones=msgs.querySelectorAll(".chat-msg");
        clones.forEach(c=>{if(!c.classList.contains("typing-indicator")){const cl=c.cloneNode(true);mainMsgs.appendChild(cl);}});
        mainMsgs.scrollTop=mainMsgs.scrollHeight;
      }
      const chatPanel=document.getElementById("viewChat");
      if(chatPanel)scrollToAnchor(chatPanel);
    });
    msgs.appendChild(continueBtn);
    msgs.scrollTop=msgs.scrollHeight;
    _landingChatRetries=0;
  })
  .catch(err=>{
    loading.remove();input.disabled=false;if(sendBtn)sendBtn.disabled=false;
    debugError("Chat error:",err);
    // Restore user input so they don't lose it
    if(!input.value)input.value=text;
    const errDiv=document.createElement("div");errDiv.className="chat-msg bot";errDiv.setAttribute("role","alert");
    const canRetry=_landingChatRetries<_CHAT_MAX_RETRIES;
    const retryBtnHtml=`<button type="button" class="landing-retry-btn" style="margin-top:6px;margin-right:6px;padding:6px 14px;background:var(--navy);color:var(--white);border:none;border-radius:6px;font-size:.78rem;cursor:pointer">${t("retry")}</button>`;
    if(canRetry){
      errDiv.innerHTML=escapeHtml(t("commError"))+" "+retryBtnHtml;
      errDiv.querySelector(".landing-retry-btn").addEventListener("click",()=>{_landingChatRetries++;input.value=text;errDiv.remove();sendLandingChat(true);});
    }else{
      const giveUpMsg=currentLang==="ja"?"接続に失敗しました。ネットワークをご確認のうえ、しばらくしてから再度お試しください。":"Connection failed. Please check your network and try again later.";
      const reloadLabel=currentLang==="ja"?"ページを再読み込み":"Reload page";
      const reloadBtn=`<button type="button" class="landing-reload-btn" style="margin-top:6px;padding:6px 14px;background:var(--gray-200);color:var(--gray-800);border:none;border-radius:6px;font-size:.78rem;cursor:pointer">${reloadLabel}</button>`;
      errDiv.innerHTML=escapeHtml(giveUpMsg)+"<div style=\"margin-top:6px\">"+retryBtnHtml+reloadBtn+"</div>";
      errDiv.querySelector(".landing-retry-btn").addEventListener("click",()=>{_landingChatRetries=0;input.value=text;errDiv.remove();sendLandingChat(true);});
      errDiv.querySelector(".landing-reload-btn").addEventListener("click",()=>location.reload());
    }
    msgs.appendChild(errDiv);
    msgs.scrollTop=msgs.scrollHeight;
  });
}

// Accumulated symptoms for chat conversation continuity
let chatAccumulatedSymptoms=[];
let chatDeniedSymptoms=[];

function _sendSymptomUpdate(symptomId,confirmed){
  const species=chatSpecies||currentSpecies||"dog";
  if(!confirmed)chatDeniedSymptoms.push(symptomId);
  const msgs=document.getElementById("chatMessages");
  // Show brief status
  const statusMsg=confirmed?(currentLang==="ja"?"症状を追加しました。再解析中...":"Added symptom. Re-analyzing..."):(currentLang==="ja"?"了解しました。他の症状を確認します。":"Understood. Checking other symptoms.");
  addChatMsg(statusMsg,"bot-brief");
  const loading=document.createElement("div");loading.className="chat-msg bot typing-indicator";loading.innerHTML='<span class="dot"></span><span class="dot"></span><span class="dot"></span>';msgs.appendChild(loading);msgs.scrollTop=msgs.scrollHeight;
  fetchWithTimeout("/api/diagnostic-chat/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:confirmed?symptomId:"",species:species,previous_symptoms:chatAccumulatedSymptoms})})
  .then(r=>{if(!r.ok)throw new Error(`HTTP ${r.status}`);return r.json();})
  .then(data=>{
    loading.remove();
    if(!data)return;
    if(data.species)chatSpecies=data.species;
    if(data.accumulated_symptoms)chatAccumulatedSymptoms=data.accumulated_symptoms;
    renderChatResult(msgs,data);
  })
  .catch(err=>{loading.remove();debugError("Symptom update error:",err);});
}

function sendChatMessage(isRetry){
  const input=document.getElementById("chatInput"),text=input.value.trim();if(!text)return;
  const sendBtn=document.getElementById("chatSend");
  // Reset retry counter on a fresh user-initiated send so a previous failure
  // doesn't prevent retries on a new question.
  if(!isRetry)_chatRetries=0;
  input.value="";input.disabled=true;if(sendBtn){sendBtn.disabled=true;sendBtn.setAttribute("aria-busy","true");}
  trackEvent("chat_message",{species:chatSpecies||currentSpecies||"dog",message_length:text.length});
  addChatMsg(text,"user");const species=chatSpecies||currentSpecies||"dog";
  const msgs=document.getElementById("chatMessages");
  const loading=document.createElement("div");loading.className="chat-msg bot typing-indicator";loading.setAttribute("aria-label",currentLang==="ja"?"解析中":"Analyzing");loading.innerHTML='<span class="dot"></span><span class="dot"></span><span class="dot"></span>';msgs.appendChild(loading);msgs.scrollTop=msgs.scrollHeight;
  const slowTimer=setTimeout(()=>{loading.innerHTML='<span class="dot"></span><span class="dot"></span><span class="dot"></span><div style="font-size:.72rem;color:var(--gray-400);margin-top:4px">'+(currentLang==="ja"?"解析中... 通常より時間がかかっています":"Analyzing... taking longer than usual")+'</div>';},3000);
  fetchWithTimeout("/api/diagnostic-chat/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:text,species:species,previous_symptoms:chatAccumulatedSymptoms,lang:currentLang})},20000)
  .then(r=>{if(!r.ok)throw new Error(`HTTP ${r.status}`);return r.json();})
  .then(data=>{
    clearTimeout(slowTimer);loading.remove();input.disabled=false;if(sendBtn){sendBtn.disabled=false;sendBtn.removeAttribute("aria-busy");}
    /* タッチ端末では回答後に入力欄へ再フォーカスしない — キーボードが回答を覆い、
       ページが入力欄位置へ引き戻されて鑑別候補が画面外に残っていた（2026-10 第65弾） */
    if(!_isTouchUI())input.focus();
    if(!data){addChatMsg(t("noResponse"),"bot");return;}
    _noteChatSpeciesSwitch(species,data);
    if(data.species)chatSpecies=data.species;
    if(data.accumulated_symptoms) chatAccumulatedSymptoms=data.accumulated_symptoms;
    renderChatResult(msgs,data);
    _chatRetries=0;
  })
  .catch(err=>{
    clearTimeout(slowTimer);loading.remove();input.disabled=false;if(sendBtn){sendBtn.disabled=false;sendBtn.removeAttribute("aria-busy");}
    debugError("Chat error:",err);
    trackEvent("api_error",{endpoint:"diagnostic-chat",error:String(err.message||"unknown").substring(0,100),species:currentSpecies});
    // Restore user input so it isn't lost
    if(!input.value)input.value=text;
    const errDiv=document.createElement("div");errDiv.className="chat-msg bot";errDiv.setAttribute("role","alert");
    const canRetry=_chatRetries<_CHAT_MAX_RETRIES;
    const retryHtml=`<button type="button" class="chat-retry-btn" style="margin-top:6px;margin-right:6px;padding:6px 14px;background:var(--navy);color:var(--white);border:none;border-radius:6px;font-size:.78rem;cursor:pointer">${t("retry")}</button>`;
    if(canRetry){
      errDiv.innerHTML=escapeHtml(t("commError"))+" "+retryHtml;
      errDiv.querySelector(".chat-retry-btn").addEventListener("click",()=>{_chatRetries++;input.value=text;errDiv.remove();sendChatMessage(true);});
    }else{
      const giveUpMsg=currentLang==="ja"?"接続に失敗しました。ネットワークをご確認のうえ、しばらくしてから再度お試しください。":"Connection failed. Please check your network and try again later.";
      const reloadLabel=currentLang==="ja"?"ページを再読み込み":"Reload page";
      const reloadBtn=`<button type="button" class="chat-reload-btn" style="margin-top:6px;padding:6px 14px;background:var(--gray-200);color:var(--gray-800);border:none;border-radius:6px;font-size:.78rem;cursor:pointer">${reloadLabel}</button>`;
      errDiv.innerHTML=escapeHtml(giveUpMsg)+"<div style=\"margin-top:6px\">"+retryHtml+reloadBtn+"</div>";
      errDiv.querySelector(".chat-retry-btn").addEventListener("click",()=>{_chatRetries=0;input.value=text;errDiv.remove();sendChatMessage(true);});
      errDiv.querySelector(".chat-reload-btn").addEventListener("click",()=>location.reload());
    }
    msgs.appendChild(errDiv);msgs.scrollTop=msgs.scrollHeight;
  });
}

/* 長い回答（鑑別候補カード等）は最下部ではなく回答の先頭に着地させる — スマホで
   最下部（免責文）に着地すると1位候補を読むために毎回スクロールで戻る必要があった。
   短い回答は従来どおり最下部（会話の流れを維持）。2026-10 第65弾。 */
function _isTouchUI(){try{return window.matchMedia("(pointer:coarse)").matches;}catch(e){return false;}}
function _revealChatMsg(container,el){
  if(!container||!el)return;
  /* 直前のタブ切替の settle ウォッチャー（最長12秒）が回答描画後もページを旧アンカーへ
     引き戻していた（実測: 回答直後に+338px移動）— 回答の着地を優先して解放する */
  if(_anchorWatchRelease)_anchorWatchRelease();
  const tall=el.offsetHeight>container.clientHeight*0.6;
  if(!tall){container.scrollTop=container.scrollHeight;return;}
  const top=el.getBoundingClientRect().top-container.getBoundingClientRect().top+container.scrollTop-8;
  container.scrollTop=Math.max(0,top);
  el.dataset.revealedTop="1";
}

function renderChatResult(container,data){
  const wrapper=document.createElement("div");
  wrapper.className="chat-msg bot chat-result";

  // 0. AI/clinical disclaimer banner — show only on the first result in this
  //    container to avoid repetitive noise after multiple exchanges. The
  //    persistent disclaimer in the chat welcome message + the per-result
  //    short footer (step 6) still keep the warning visible.
  if(!container.dataset.disclaimerShown){
    const disclaim=document.createElement("div");
    disclaim.className="chat-disclaimer-banner";
    disclaim.setAttribute("role","note");
    const disclaimText=currentLang==="ja"
      ?"⚠ AI鑑別診断結果は参考情報です。確定診断には病歴・身体検査・追加検査との総合判断が必要です。"
      :"⚠ AI differential diagnosis results are reference information. Definitive diagnosis requires integration with history, physical exam, and additional diagnostics.";
    disclaim.style.cssText="font-size:.74rem;color:#92400e;background:#fef3c7;border-left:3px solid #d97706;padding:8px 10px;border-radius:4px;margin-bottom:10px;line-height:1.5";
    disclaim.textContent=disclaimText;
    wrapper.appendChild(disclaim);
    container.dataset.disclaimerShown="1";
  }

  // 0.5. Clinical reasoning (Vetlexicon-style structured support)
  if(data.clinical_reasoning){
    const cr=renderClinicalReasoning(data.clinical_reasoning);
    if(cr)wrapper.appendChild(cr);
  }

  // 1. Species guidance
  if(data.species_guidance){
    const g=document.createElement("div");
    g.className="chat-species-guidance";
    g.textContent=data.species_guidance;
    wrapper.appendChild(g);
  }

  // 2. Extracted symptoms tags
  const symptoms=data.symptom_details||[];
  if(symptoms.length>0){
    const symDiv=document.createElement("div");
    symDiv.className="chat-symptoms-tags";
    const label=document.createElement("span");
    label.className="chat-symptoms-label";
    label.textContent=currentLang==="ja"?"\u691c\u51fa\u3055\u308c\u305f\u75c7\u72b6: ":"Detected symptoms: ";
    symDiv.appendChild(label);
    symptoms.forEach(s=>{
      const tag=document.createElement("span");
      tag.className="chat-symptom-tag";
      tag.textContent=currentLang==="ja"?(s.name_ja||s.name_en||s.id):(s.name_en||s.name_ja||s.id);
      symDiv.appendChild(tag);
    });
    wrapper.appendChild(symDiv);
  }

  // 3. Low-info warning (when 1-2 symptoms only) — with a one-tap pivot into
  //    the guided consultation, mirroring the checker's low-confidence banner
  //    (the structured step-by-step interview is exactly what the warning
  //    recommends; previously this box was text-only and left the user to
  //    rephrase their complaint from scratch).
  if(data.low_info_warning){
    const warnDiv=document.createElement("div");
    warnDiv.style.cssText="padding:8px 12px;margin:8px 0;background:#fff8e1;border-left:3px solid #f59e0b;border-radius:6px;font-size:.8rem;color:#92400e";
    warnDiv.textContent=data.low_info_warning;
    const pivotWrap=document.createElement("div");
    pivotWrap.style.cssText="margin-top:6px";
    const pivotBtn=document.createElement("button");
    pivotBtn.type="button";
    pivotBtn.className="guided-consult-link chat-guided-pivot";
    pivotBtn.textContent=(currentLang==="ja"?"🩺 問診モードで症状を段階的に確認する":"🩺 Check symptoms step-by-step in guided mode")+" →";
    pivotWrap.appendChild(pivotBtn);
    warnDiv.appendChild(pivotWrap);
    wrapper.appendChild(warnDiv);
  }

  // 4. Disease candidate cards
  const candidates=data.disease_candidates||[];
  if(candidates.length>0){
    const listDiv=document.createElement("div");
    listDiv.className="chat-disease-list";
    // 1位が一般的な疾患でない場合、リスト内の一般的な疾患を先頭で明示（見落とし防止）
    listDiv.insertAdjacentHTML("afterbegin",commonDxNote(candidates.slice(0,5),5));
    /* 候補ジャンプ・ストリップ: スマホでは5枚の候補カードが数画面に及び、2位以下を
       読むのに長いスクロールが要った — 「2位 疾患名」をタップでそのカードへ着地
       （2026-10 第81弾） */
    if(candidates.length>1){
      const jump=document.createElement("div");
      jump.className="chat-cand-jump";
      jump.setAttribute("role","navigation");
      jump.setAttribute("aria-label",currentLang==="ja"?"鑑別候補へジャンプ":"Jump to candidate");
      jump.innerHTML=candidates.slice(0,5).map((c,i)=>{
        const nm=currentLang==="ja"?(c.name_ja||c.name_en||c.disease_id||""):(c.name_en||c.name_ja||c.disease_id||"");
        const short=nm.length>12?nm.slice(0,11)+"…":nm;
        return `<button type="button" class="chat-cand-jump-btn" data-rank="${i+1}">${i+1}${currentLang==="ja"?"位":"."} ${escapeHtml(short)}</button>`;
      }).join("");
      listDiv.insertBefore(jump,listDiv.firstChild);
    }
    const _symIds=(symptoms||[]).map(s=>s&&s.id).filter(Boolean);
    candidates.slice(0,5).forEach((c,i)=>{
      const card=document.createElement("div");
      card.className="chat-disease-card";
      card.dataset.rank=String(i+1);
      // Prefer the backend-calibrated confidence_percent (IDF + prevalence + cluster boost)
      // over the raw Jaccard similarity_score so vets see the same value the model ranks by.
      const pct=Math.round(c.confidence_percent!=null?c.confidence_percent:(c.similarity_score||0)*100);
      const sevClass=c.severity==="high"||c.severity==="critical"?"sev-high":c.severity==="medium"?"sev-med":"sev-low";
      card.innerHTML=`
        <div class="chat-disease-head">
          <span class="chat-disease-rank">${i+1}</span>
          <span class="chat-disease-name">${escapeHtml(currentLang==="ja"?(c.name_ja||c.name_en||c.disease_id):(c.name_en||c.name_ja||c.disease_id))}</span>
          <span class="chat-disease-name-en">${escapeHtml(currentLang==="ja"?(c.name_en||""):(c.name_ja||""))}</span>
          ${freqChip(c.prevalence_tier)}
          <span class="chat-disease-pct ${sevClass}">${pct}%</span>
        </div>
        <div class="chat-disease-bar-bg"><div class="chat-disease-bar ${sevClass}" style="width:${pct}%"></div></div>
        ${(currentLang==="ja"?(c.description_ja||c.description):(c.description||c.description_ja))?`<div class="chat-disease-desc">${escapeHtml(currentLang==="ja"?(c.description_ja||c.description):(c.description||c.description_ja))}</div>`:""}
        ${c.matched_symptoms&&c.matched_symptoms.length?`<div class="chat-disease-matched">${currentLang==="ja"?"\u4e00\u81f4: ":"Matched: "}${escapeHtml(c.matched_symptoms.map(sid=>{const f=(symptoms||[]).find(s=>s&&s.id===sid);return f?(currentLang==="ja"?(f.name_ja||f.name_en||sid):(f.name_en||f.name_ja||sid)):sid;}).join(", "))}</div>`:""}
        ${c.mentioned_drugs&&c.mentioned_drugs.length?renderMentionedDrugs(c):""}
        <div class="chat-disease-nav"><button type="button" class="chat-disease-open" data-name="${escapeHtml(c.name_en||c.name_ja||c.disease_id||"")}" data-species="${escapeHtml(chatSpecies||currentSpecies||"dog")}">\u{1F50D} ${currentLang==="ja"?"\u75be\u60a3DB\u3067\u8a73\u7d30\u3092\u958b\u304f":"Open in disease DB"} \u2192</button><button type="button" class="chat-disease-open chat-disease-treat" data-section="treatment" data-name="${escapeHtml(c.name_en||c.name_ja||c.disease_id||"")}" data-species="${escapeHtml(chatSpecies||currentSpecies||"dog")}">\u{1F48A} ${currentLang==="ja"?"治療を見る":"Treatment"}</button></div>
        ${_chatEmergencyLink(c.name_en,c.name_ja,chatSpecies||currentSpecies||"dog")}
        ${_chatCalcLink(c.name_en,c.name_ja,chatSpecies||currentSpecies||"dog")}
        ${_caseFeedbackChip("chat",chatSpecies||currentSpecies||"dog",_symIds,c.name_en,c.name_ja,i+1)}
      `;
      listDiv.appendChild(card);
    });
    wrapper.appendChild(listDiv);
    // Checker-refine pivot (parity with the guided-consultation final result):
    // carry the extracted symptom IDs into the checkbox checker so one sign can
    // be added/removed without re-typing the whole complaint. IDs the current
    // species vocabulary can't resolve are dropped safely by the shared helper.
    if(symptoms.length>0){
      const refineDiv=document.createElement("div");
      refineDiv.className="chat-disease-nav chat-refine-nav";
      const refineBtn=document.createElement("button");
      refineBtn.type="button";
      refineBtn.className="chat-checker-refine";
      refineBtn.dataset.species=chatSpecies||currentSpecies||"dog";
      refineBtn.dataset.ids=symptoms.map(s=>s.id).filter(Boolean).join(",");
      refineBtn.textContent=(currentLang==="ja"?"\u{1F9EA} チェッカーで症状を微調整して再解析":"\u{1F9EA} Refine signs in the checker")+" →";
      refineDiv.appendChild(refineBtn);
      wrapper.appendChild(refineDiv);
    }
    /* n8n×AI: 結果セット全体へのセカンドオピニオン（サーバー構成時のみ可視化） */
    wrapper.insertAdjacentHTML("beforeend",_aiSecondOpinionBlock("chat",chatSpecies||currentSpecies||"dog",_symIds,
      candidates.slice(0,5).map(c=>({name:c.name_en||"",name_ja:c.name_ja||"",confidence:(c.confidence_percent!=null?c.confidence_percent:(c.similarity_score!=null?Math.round(c.similarity_score*100):null))}))));
    revealAiSecondOpinion(wrapper);
    wrapper.insertAdjacentHTML("beforeend",_caseFeedbackOther("chat",chatSpecies||currentSpecies||"dog",_symIds,candidates));
  } else if(symptoms.length>0){
    const noMatch=document.createElement("div");
    noMatch.className="chat-no-match";
    const headJa="\u8a72\u5f53\u3059\u308b\u75be\u60a3\u304c\u898b\u3064\u304b\u308a\u307e\u305b\u3093\u3067\u3057\u305f";
    const headEn="No matching diseases found";
    const tipsJa=["\u4ed6\u306e\u75c7\u72b6\uff08\u98df\u6b32\u30fb\u5143\u6c17\u30fb\u4f53\u91cd\u5909\u5316\u306a\u3069\uff09\u3092\u8ffd\u52a0\u3057\u3066\u307f\u308b","\u4ee3\u66ff\u8868\u73fe\uff08\u4f8b: \u300c\u4e0b\u75e2\u300d\u2194\u300c\u8edf\u4fbf\u300d\u3001\u300cPU/PD\u300d\u2194\u300c\u591a\u98f2\u591a\u5c3f\u300d\uff09\u3092\u8a66\u3059","\u52d5\u7269\u7a2e\u304c\u6b63\u3057\u304f\u9078\u629e\u3055\u308c\u3066\u3044\u308b\u304b\u78ba\u8a8d"];
    const tipsEn=["Add related signs (appetite, energy, weight change)","Try synonyms (e.g., 'diarrhea' \u2194 'loose stool')","Verify the correct species is selected"];
    const tips=currentLang==="ja"?tipsJa:tipsEn;
    const head=currentLang==="ja"?headJa:headEn;
    noMatch.innerHTML=`<div style="font-weight:600;color:var(--navy);margin-bottom:4px">${escapeHtml(head)}</div><ul style="text-align:left;display:inline-block;margin:0;padding-left:18px;font-size:.78rem;color:var(--gray-700);line-height:1.6">${tips.map(x=>`<li>${escapeHtml(x)}</li>`).join("")}</ul>`;
    wrapper.appendChild(noMatch);
    wrapper.insertAdjacentHTML("beforeend",_caseFeedbackOther("chat",chatSpecies||currentSpecies||"dog",symptoms.map(s=>s.id),[]));
  } else {
    const noSym=document.createElement("div");
    noSym.className="chat-no-symptoms";
    noSym.textContent=currentLang==="ja"?"\u75c7\u72b6\u3092\u691c\u51fa\u3067\u304d\u307e\u305b\u3093\u3067\u3057\u305f\u3002\u5177\u4f53\u7684\u306a\u75c7\u72b6\u3092\u5165\u529b\u3057\u3066\u304f\u3060\u3055\u3044\u3002\n\u4f8b: \u300c\u54b3\u304c\u51fa\u308b\u300d\u300c\u8ddb\u884c\u3057\u3066\u3044\u308b\u300d\u300c\u5143\u6c17\u304c\u306a\u3044\u300d":"No symptoms detected. Please enter specific symptoms.\nExample: coughing, limping, lethargy";
    wrapper.appendChild(noSym);
  }

  // 4. Follow-up questions (interactive consultation style)
  const fqs=data.follow_up_questions||[];
  if(fqs.length>0){
    const fqDiv=document.createElement("div");
    fqDiv.className="chat-followup";
    const fqLabel=document.createElement("div");
    fqLabel.className="chat-followup-label";
    fqLabel.textContent=currentLang==="ja"?"追加の確認をさせてください：":"Let me ask a few more questions:";
    fqDiv.appendChild(fqLabel);
    fqs.forEach(fq=>{
      if(fq.type==="symptom_check"&&fq.options&&fq.options.length>=2){
        // Interactive yes/no symptom question
        const qRow=document.createElement("div");
        qRow.className="chat-symptom-question";
        const qText=document.createElement("span");
        qText.className="chat-q-text";
        qText.textContent=currentLang==="ja"?(fq.question_ja||""):(fq.question_en||"");
        qRow.appendChild(qText);
        const btnGroup=document.createElement("span");
        btnGroup.className="chat-q-btns";
        fq.options.forEach(opt=>{
          const btn=document.createElement("button");
          btn.type="button";
          const isYes=opt.value.startsWith("+");
          btn.className="chat-q-btn "+(isYes?"chat-q-yes":"chat-q-no");
          btn.textContent=currentLang==="ja"?(opt.label_ja||""):(opt.label_en||"");
          btn.addEventListener("click",()=>{
            // Disable all buttons in this question row
            qRow.querySelectorAll("button").forEach(b=>{b.disabled=true;b.classList.add("answered");});
            btn.classList.add("selected");
            if(isYes){
              const sid=opt.value.substring(1);
              chatAccumulatedSymptoms.push(sid);
              // Auto-trigger re-analysis with updated symptoms
              _sendSymptomUpdate(sid,true);
            }else{
              _sendSymptomUpdate(fq.symptom_id,false);
            }
          });
          btnGroup.appendChild(btn);
        });
        qRow.appendChild(btnGroup);
        fqDiv.appendChild(qRow);
      }else{
        // Onset / age / free-text questions (existing behavior)
        if(fq.options&&fq.options.length>0){
          const qRow=document.createElement("div");
          qRow.className="chat-symptom-question";
          const qText=document.createElement("span");
          qText.className="chat-q-text";
          qText.textContent=currentLang==="ja"?(fq.question_ja||""):(fq.question_en||"");
          qRow.appendChild(qText);
          const btnGroup=document.createElement("span");
          btnGroup.className="chat-q-btns";
          fq.options.forEach(opt=>{
            const btn=document.createElement("button");
            btn.type="button";
            btn.className="chat-followup-btn";
            btn.textContent=currentLang==="ja"?(opt.label_ja||""):(opt.label_en||"");
            btn.addEventListener("click",()=>{
              qRow.querySelectorAll("button").forEach(b=>{b.disabled=true;b.classList.add("answered");});
              btn.classList.add("selected");
              const chatInput=document.getElementById("chatInput");
              if(chatInput){chatInput.value=btn.textContent;sendChatMessage();}
            });
            btnGroup.appendChild(btn);
          });
          qRow.appendChild(btnGroup);
          fqDiv.appendChild(qRow);
        }else{
          const btn=document.createElement("button");
          btn.type="button";
          btn.className="chat-followup-btn";
          btn.textContent=currentLang==="ja"?(fq.question_ja||""):(fq.question_en||"");
          btn.addEventListener("click",()=>{
            const chatInput=document.getElementById("chatInput");
            if(chatInput){chatInput.value=btn.textContent;sendChatMessage();}
          });
          fqDiv.appendChild(btn);
        }
      }
    });
    wrapper.appendChild(fqDiv);
  }

  // 5. Common diseases & breed ecology for chat
  if(candidates.length>0&&currentSpecies){
    const chatRef=document.createElement("div");
    chatRef.className="chat-reference-section";
    wrapper.appendChild(chatRef);
    fetchWithTimeout(`/api/species/${encodeURIComponent(currentSpecies)}/common-diseases`).then(r=>r.json()).then(data=>{
      const diseases=data.common_diseases||[];
      if(!diseases.length)return;
      const veryCommon=diseases.filter(d=>d.prevalence==="very_common");
      const common=diseases.filter(d=>d.prevalence==="common");
      const renderTags=(list,cls)=>list.map(d=>{
        const n=currentLang==="ja"?(d.name_ja||d.name):d.name;
        return `<button type="button" class="common-disease-tag ${cls}" data-disease="${escapeHtml(d.name||n)}" title="${currentLang==="ja"?"疾患の詳細を開く":"Open disease details"}">${escapeHtml(n)}</button>`;
      }).join("");
      chatRef.innerHTML=`<div class="common-diseases-section compact">
        <div class="common-diseases-header">${currentLang==="ja"?"📋 この動物種でよくみられる疾患":"📋 Common diseases in this species"}</div>
        ${veryCommon.length?`<div class="common-diseases-group">${renderTags(veryCommon,"tag-very-common")}</div>`:""}
        ${common.length?`<div class="common-diseases-group">${renderTags(common,"tag-common")}</div>`:""}
      </div>`;
      _attachCommonDiseaseNav(chatRef);
    }).catch(err=>{debugWarn("common-diseases fetch failed:",err);});
  }

  // 6. Disclaimer
  const disc=document.createElement("div");
  disc.className="chat-disclaimer";
  disc.textContent=currentLang==="ja"?"\u203b \u3053\u3061\u3089\u306f\u53c2\u8003\u60c5\u5831\u3067\u3059\u3002\u7363\u533b\u5e2b\u306e\u8a3a\u5bdf\u3092\u53d7\u3051\u3066\u304f\u3060\u3055\u3044\u3002":"\u203b This is reference information. Please consult a veterinarian.";
  wrapper.appendChild(disc);

  container.appendChild(wrapper);
  _revealChatMsg(container,wrapper);
}

function addChatMsg(text,type){
  const msgs=document.getElementById("chatMessages"),div=document.createElement("div");
  div.className=`chat-msg ${type}`;div.textContent=text;
  msgs.appendChild(div);msgs.scrollTop=msgs.scrollHeight;
}

// =============================================================================
// GUIDED CONSULTATION (問診モード)
// =============================================================================
let guidedState={
  species:null,
  selectedSymptoms:[],
  answeredCategories:[],
  onset:null,
  ageYears:null,
  phase:"start"
};

function setupGuidedConsultation(){
  const freeBtn=document.getElementById("chatModeFree");
  const guidedBtn=document.getElementById("chatModeGuided");
  if(!freeBtn||!guidedBtn)return;
  freeBtn.addEventListener("click",()=>switchChatMode("free"));
  guidedBtn.addEventListener("click",()=>switchChatMode("guided"));
}

function switchChatMode(mode){
  const freeBtn=document.getElementById("chatModeFree");
  const guidedBtn=document.getElementById("chatModeGuided");
  const freeCont=document.getElementById("chatFreeContainer");
  const guidedCont=document.getElementById("chatGuidedContainer");
  if(!freeCont||!guidedCont)return;
  if(mode==="guided"){
    freeBtn.classList.remove("active");guidedBtn.classList.add("active");
    freeBtn.setAttribute("aria-selected","false");guidedBtn.setAttribute("aria-selected","true");
    freeCont.classList.add("hidden");guidedCont.classList.remove("hidden");
    startGuidedConsultation();
  } else {
    guidedBtn.classList.remove("active");freeBtn.classList.add("active");
    guidedBtn.setAttribute("aria-selected","false");freeBtn.setAttribute("aria-selected","true");
    guidedCont.classList.add("hidden");freeCont.classList.remove("hidden");
  }
}

function startGuidedConsultation(){
  guidedState={species:currentSpecies||"dog",selectedSymptoms:[],answeredCategories:[],onset:null,ageYears:null,ageCategory:null,painScore:null,phase:"start",breed:currentBreed||""};
  const msgs=document.getElementById("guidedMessages");
  const actions=document.getElementById("guidedActions");
  if(msgs)msgs.innerHTML="";
  if(actions)actions.innerHTML="";
  // Pre-fetch breeds for autocomplete if not already cached for current species
  if((!cachedBreeds||cachedBreeds.length===0)&&guidedState.species){
    fetchWithTimeout("/api/breeds/"+guidedState.species).then(r=>r.json()).then(data=>{
      if(data&&data.breeds)cachedBreeds=data.breeds;
    }).catch(()=>{});
  }
  guidedFetch("start");
}

function guidedAddMsg(html,type){
  const msgs=document.getElementById("guidedMessages");
  if(!msgs)return;
  const div=document.createElement("div");
  div.className=`chat-msg ${type||"bot"}`;
  div.innerHTML=html;
  msgs.appendChild(div);
  if(type==="user")msgs.scrollTop=msgs.scrollHeight;else _revealChatMsg(msgs,div);
}

function guidedSetActions(html){
  const actions=document.getElementById("guidedActions");
  if(!actions)return;
  actions.innerHTML=html;
  const msgs=document.getElementById("guidedMessages");
  const last=msgs&&msgs.lastElementChild;
  if(msgs&&!(last&&last.dataset.revealedTop))msgs.scrollTop=msgs.scrollHeight;
}

var _guidedFetching=false;
function guidedFetch(phase,extra){
  if(_guidedFetching)return;
  _guidedFetching=true;
  // Disable all action buttons to prevent double-submission
  document.querySelectorAll("#guidedActions button").forEach(b=>{b.disabled=true;});
  const body={
    species:guidedState.species,
    phase:phase,
    selected_symptoms:guidedState.selectedSymptoms,
    answered_categories:guidedState.answeredCategories,
    onset:guidedState.onset,
    age_years:guidedState.ageYears,
    age_category:guidedState.ageCategory,
    pain_score:guidedState.painScore,
    breed:guidedState.breed||"",
    lang:currentLang,
    ...(extra||{})
  };
  guidedAddMsg('<span class="dot"></span><span class="dot"></span><span class="dot"></span>',"bot typing-indicator");
  fetchWithTimeout("/api/diagnostic-chat/consultation",{
    method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)
  })
  .then(r=>{if(!r.ok)throw new Error(`HTTP ${r.status}`);return r.json();})
  .then(data=>{
    _guidedFetching=false;
    // Remove typing indicator
    const msgs=document.getElementById("guidedMessages");
    const typing=msgs?.querySelector(".typing-indicator");
    if(typing)typing.remove();
    guidedHandleResponse(data);
  })
  .catch(err=>{
    _guidedFetching=false;
    const msgs=document.getElementById("guidedMessages");
    const typing=msgs?.querySelector(".typing-indicator");
    if(typing)typing.remove();
    guidedAddMsg(escapeHtml(t("commError")+" ("+err.message+")"),"bot");
    guidedSetActions(`<div class="guided-bottom-actions"><button class="guided-action-btn secondary" id="guidedRetryBtn">${currentLang==="ja"?"やり直す":"Start Over"}</button></div>`);
    const rb=document.getElementById("guidedRetryBtn");
    if(rb)rb.addEventListener("click",()=>{guidedSetActions("");startGuidedConsultation();});
  });
}

function guidedHandleResponse(data){
  const lang=currentLang;
  const msgKey=lang==="ja"?"message_ja":"message_en";
  if(data[msgKey])guidedAddMsg(escapeHtml(data[msgKey]),"bot");

  if(data.phase==="select_category"){
    guidedRenderCategories(data.categories||[]);
  } else if(data.phase==="show_symptoms"){
    guidedRenderSymptoms(data);
  } else if(data.phase==="interim_results"){
    guidedRenderInterim(data);
  } else if(data.phase==="context_questions"){
    guidedRenderContextQuestions(data.questions||[]);
  } else if(data.phase==="final_results"){
    guidedRenderFinalResults(data);
  } else if(data.error){
    guidedAddMsg(escapeHtml(data.error),"bot");
    guidedSetActions(`<div class="guided-bottom-actions"><button class="guided-action-btn secondary" id="guidedRetryBtn">${currentLang==="ja"?"やり直す":"Start Over"}</button></div>`);
    const rb=document.getElementById("guidedRetryBtn");
    if(rb)rb.addEventListener("click",()=>{guidedSetActions("");startGuidedConsultation();});
  } else if(!data.phase&&!data[msgKey]){
    guidedAddMsg(currentLang==="ja"?"予期しないレスポンスです。やり直してください。":"Unexpected response. Please start over.","bot");
    guidedSetActions(`<div class="guided-bottom-actions"><button class="guided-action-btn secondary" id="guidedRetryBtn">${currentLang==="ja"?"やり直す":"Start Over"}</button></div>`);
    const rb2=document.getElementById("guidedRetryBtn");
    if(rb2)rb2.addEventListener("click",()=>{guidedSetActions("");startGuidedConsultation();});
  }
}

function guidedRenderCategories(categories){
  let html='<div class="guided-category-grid">';
  categories.forEach(c=>{
    const label=currentLang==="ja"?c.name_ja:c.name_en;
    html+=`<button class="guided-cat-btn" data-cat="${c.id}"><span class="guided-cat-name">${label}</span><span class="guided-cat-count">${c.symptom_count}</span></button>`;
  });
  html+='</div>';
  guidedSetActions(html);
  document.querySelectorAll(".guided-cat-btn").forEach(btn=>{
    btn.addEventListener("click",()=>{
      const cat=btn.dataset.cat;
      const label=currentLang==="ja"?btn.querySelector(".guided-cat-name").textContent:btn.querySelector(".guided-cat-name").textContent;
      guidedAddMsg(label,"user");
      guidedSetActions("");
      guidedFetch("select_symptoms",{selected_category:cat});
    });
  });
}

function guidedRenderSymptoms(data){
  const symptoms=data.symptoms||[];
  const selected=new Set(guidedState.selectedSymptoms);
  let html='<div class="guided-symptom-grid">';
  symptoms.forEach(s=>{
    const label=currentLang==="ja"?s.name_ja:s.name_en;
    const cls=selected.has(s.id)?"guided-sym-btn selected":"guided-sym-btn";
    html+=`<button class="${cls}" data-sid="${s.id}">${label}</button>`;
  });
  html+='</div>';
  html+=`<div class="guided-bottom-actions">`;
  html+=`<button class="guided-action-btn text" id="guidedBackToCategories">${currentLang==="ja"?"← カテゴリに戻る":"← Back"}</button>`;
  html+=`<button class="guided-action-btn primary" id="guidedConfirmSymptoms">${t("guidedNext")}</button>`;
  html+=`</div>`;
  guidedSetActions(html);

  // Toggle symptoms
  document.querySelectorAll(".guided-sym-btn").forEach(btn=>{
    btn.addEventListener("click",()=>{
      const sid=btn.dataset.sid;
      if(btn.classList.contains("selected")){
        btn.classList.remove("selected");
        selected.delete(sid);
      } else {
        btn.classList.add("selected");
        selected.add(sid);
      }
    });
  });

  // Back to categories
  const backBtn=document.getElementById("guidedBackToCategories");
  if(backBtn)backBtn.addEventListener("click",()=>{
    guidedSetActions("");
    guidedFetch("start");
  });

  // Confirm
  const confirmBtn=document.getElementById("guidedConfirmSymptoms");
  if(confirmBtn)confirmBtn.addEventListener("click",()=>{
    const newSymptoms=[...selected];
    if(newSymptoms.length===0){return;}
    guidedState.selectedSymptoms=newSymptoms;
    if(!guidedState.answeredCategories.includes(data.category)){
      guidedState.answeredCategories.push(data.category);
    }
    // Show selected symptoms as user message
    const labels=symptoms.filter(s=>selected.has(s.id)).map(s=>currentLang==="ja"?s.name_ja:s.name_en);
    guidedAddMsg(labels.join("、"),"user");
    guidedSetActions("");
    guidedFetch("next_category");
  });
}

function guidedRenderInterim(data){
  // Show current symptom tags (removable)
  const details=data.symptom_details||[];
  if(details.length>0){
    let tagsHtml='<div class="chat-symptoms-tags guided-removable-tags"><span class="chat-symptoms-label">'+(currentLang==="ja"?"選択中の症状 (×で解除): ":"Selected (tap × to remove): ")+'</span>';
    details.forEach(s=>{
      tagsHtml+=`<span class="chat-symptom-tag removable" data-sid="${escapeHtml(s.id)}">${currentLang==="ja"?s.name_ja:s.name_en} <button class="guided-tag-remove" type="button" aria-label="${currentLang==="ja"?"解除":"Remove"}">&times;</button></span>`;
    });
    tagsHtml+='</div>';
    guidedAddMsg(tagsHtml,"bot chat-result");
    // Wire up removal handlers
    document.querySelectorAll(".guided-removable-tags .guided-tag-remove").forEach(btn=>{
      btn.addEventListener("click",function(){
        const tag=this.closest(".chat-symptom-tag");
        if(!tag)return;
        const sid=tag.dataset.sid;
        guidedState.selectedSymptoms=guidedState.selectedSymptoms.filter(s=>s!==sid);
        tag.remove();
        if(guidedState.selectedSymptoms.length>0){
          // Re-run interim diagnosis with updated symptoms
          guidedSetActions("");
          guidedFetch("next_category");
        } else {
          // No symptoms left — go back to category selection
          guidedSetActions("");
          guidedFetch("start");
        }
      });
    });
  }

  // Show disease candidates
  const candidates=data.disease_candidates||[];
  if(candidates.length>0){
    let html=`<div class="guided-interim-label">${t("guidedInterimTitle")}</div>`;
    html+='<div class="chat-disease-list">';
    candidates.slice(0,3).forEach((c,i)=>{
      // Use backend-calibrated confidence_percent (same field used in free-input chat results).
      const pct=Math.round(c.confidence_percent!=null?c.confidence_percent:(c.similarity_score||0)*100);
      const sevClass=pct>=70?"sev-high":pct>=45?"sev-med":"sev-low";
      html+=`<div class="chat-disease-card">
        <div class="chat-disease-head">
          <span class="chat-disease-rank">${i+1}</span>
          <span class="chat-disease-name">${escapeHtml(currentLang==="ja"?(c.name_ja||c.name_en):(c.name_en||c.name_ja))}</span>
          <span class="chat-disease-pct ${sevClass}">${pct}%</span>
        </div>
        <div class="chat-disease-bar-bg"><div class="chat-disease-bar ${sevClass}" style="width:${pct}%"></div></div>
      </div>`;
    });
    html+='</div>';
    guidedAddMsg(html,"bot chat-result");
  }

  // Action buttons
  const nextCats=data.next_categories||[];
  let actHtml='<div class="guided-next-actions">';
  if(nextCats.length>0){
    actHtml+=`<div class="guided-next-label">${currentLang==="ja"?"さらに確認したいカテゴリ:":"Check more categories:"}</div>`;
    actHtml+='<div class="guided-category-grid compact">';
    nextCats.forEach(c=>{
      const label=currentLang==="ja"?c.name_ja:c.name_en;
      actHtml+=`<button class="guided-cat-btn suggested" data-cat="${c.id}"><span class="guided-cat-name">${label}</span></button>`;
    });
    actHtml+='</div>';
  }
  actHtml+=`<div class="guided-bottom-actions">`;
  actHtml+=`<button class="guided-action-btn secondary" id="guidedAskContext">${t("guidedFinish")}</button>`;
  actHtml+=`<button class="guided-action-btn text" id="guidedRestartBtn">${t("guidedRestart")}</button>`;
  actHtml+=`</div></div>`;
  guidedSetActions(actHtml);

  // Category buttons
  document.querySelectorAll(".guided-cat-btn.suggested").forEach(btn=>{
    btn.addEventListener("click",()=>{
      const cat=btn.dataset.cat;
      const label=btn.querySelector(".guided-cat-name").textContent;
      guidedAddMsg(label,"user");
      guidedSetActions("");
      guidedFetch("select_symptoms",{selected_category:cat});
    });
  });

  // Finish button -> ask context
  const finishBtn=document.getElementById("guidedAskContext");
  if(finishBtn)finishBtn.addEventListener("click",()=>{
    guidedSetActions("");
    guidedFetch("ask_context");
  });

  // Restart
  const restartBtn=document.getElementById("guidedRestartBtn");
  if(restartBtn)restartBtn.addEventListener("click",()=>{
    guidedSetActions("");
    startGuidedConsultation();
  });
}

function guidedRenderContextQuestions(questions){
  if(questions.length===0){
    // No context needed, go straight to finalize
    guidedFetch("finalize");
    return;
  }
  // Breed autocomplete datalist (reuses cachedBreeds populated for current species)
  const breedDatalistId="guidedBreedDatalist";
  const breedOptionsHtml=(cachedBreeds&&cachedBreeds.length>0)
    ? cachedBreeds.map(b=>{
        const label=currentLang==="ja"?(b.name_ja||b.name||""):(b.name||b.name_ja||"");
        return `<option value="${escapeHtml(label)}"></option>`;
      }).join("")
    : "";
  let html='<div class="guided-context-questions">';
  if(breedOptionsHtml)html+=`<datalist id="${breedDatalistId}">${breedOptionsHtml}</datalist>`;
  questions.forEach(q=>{
    const label=currentLang==="ja"?q.question_ja:q.question_en;
    html+=`<div class="guided-context-q"><div class="guided-context-label">${label}</div>`;
    if(q.input_type==="text"){
      // Free-text input (e.g. breed) — wire datalist autocomplete for breed
      const ph=currentLang==="ja"?(q.placeholder_ja||""):(q.placeholder_en||"");
      const initialVal=q.type==="breed"?(guidedState.breed||""):"";
      const listAttr=(q.type==="breed"&&breedOptionsHtml)?` list="${breedDatalistId}"`:"";
      html+=`<div class="guided-context-text-wrap"><input type="text" class="guided-context-text-input" data-type="${q.type}" placeholder="${escapeHtml(ph)}" value="${escapeHtml(initialVal)}" autocomplete="off"${listAttr}></div>`;
    }else if(q.type==="age"){
      // Age: dual-mode — categorical buttons (preferred) + optional numeric override
      // Buttons map directly to age_category for transparency
      const ageCats=[
        {value:"young",      label_ja:"幼若 (1歳未満)",    label_en:"Young (under 1y)"},
        {value:"young_adult",label_ja:"若齢 (1〜3歳)",     label_en:"Young adult (1–3y)"},
        {value:"adult",      label_ja:"成熟 (3〜7歳)",     label_en:"Adult (3–7y)"},
        {value:"senior",     label_ja:"高齢 (7歳以上)",    label_en:"Senior (7y+)"},
      ];
      html+='<div class="guided-context-options">';
      ageCats.forEach(o=>{
        const olabel=currentLang==="ja"?o.label_ja:o.label_en;
        html+=`<button class="guided-context-opt" data-type="age_category" data-value="${o.value}">${olabel}</button>`;
      });
      html+=`<button class="guided-context-opt skip" data-type="age_category" data-value="">${currentLang==="ja"?"スキップ":"Skip"}</button>`;
      html+='</div>';
    }else{
      html+='<div class="guided-context-options">';
      (q.options||[]).forEach(o=>{
        const olabel=currentLang==="ja"?o.label_ja:o.label_en;
        html+=`<button class="guided-context-opt" data-type="${q.type}" data-value="${o.value}">${olabel}</button>`;
      });
      html+=`<button class="guided-context-opt skip" data-type="${q.type}" data-value="">${currentLang==="ja"?"スキップ":"Skip"}</button>`;
      html+='</div>';
    }
    html+='</div>';
  });
  html+=`<div class="guided-bottom-actions"><button class="guided-action-btn primary" id="guidedFinalizeBtn">${t("guidedFinish")}</button></div>`;
  html+='</div>';
  guidedSetActions(html);

  // Map age_category back to representative ageYears for backend compatibility
  const _ageCategoryToYears={young:0.5,young_adult:2.0,adult:5.0,senior:10.0};

  // Context option selection (buttons)
  document.querySelectorAll(".guided-context-opt").forEach(btn=>{
    btn.addEventListener("click",()=>{
      const type=btn.dataset.type;
      const val=btn.dataset.value;
      // Deselect siblings
      btn.parentElement.querySelectorAll(".guided-context-opt").forEach(b=>b.classList.remove("selected"));
      if(val)btn.classList.add("selected");
      if(type==="onset"&&val)guidedState.onset=val;
      if(type==="age"&&val)guidedState.ageYears=parseFloat(val);
      if(type==="age_category"){
        if(val){
          guidedState.ageCategory=val;
          // Also set ageYears so backend's analyze_species_symptoms (which uses age_years)
          // can apply its own age multiplier consistently
          if(_ageCategoryToYears[val]!==undefined)guidedState.ageYears=_ageCategoryToYears[val];
        }else{
          guidedState.ageCategory=null;
          guidedState.ageYears=null;
        }
      }
      if(type==="pain_score"&&val!=="")guidedState.painScore=parseInt(val,10);
    });
  });
  // Text input handlers (e.g. breed)
  document.querySelectorAll(".guided-context-text-input").forEach(inp=>{
    const sync=()=>{
      const type=inp.dataset.type;
      const val=inp.value.trim();
      if(type==="breed")guidedState.breed=val;
    };
    inp.addEventListener("input",sync);
    inp.addEventListener("change",sync);
  });

  // Finalize
  const finalBtn=document.getElementById("guidedFinalizeBtn");
  if(finalBtn)finalBtn.addEventListener("click",()=>{
    guidedSetActions("");
    guidedFetch("finalize");
  });
}

function guidedRenderFinalResults(data){
  const result=data.result||{};
  const diseases=result.suspected_diseases||[];
  const details=data.symptom_details||[];

  // Symptom summary (removable — re-runs finalize on removal)
  if(details.length>0){
    let tagsHtml='<div class="chat-symptoms-tags guided-removable-tags guided-final-tags"><span class="chat-symptoms-label">'+(currentLang==="ja"?"検出症状 (×で解除して再診断): ":"Symptoms (tap × to remove & re-diagnose): ")+'</span>';
    details.forEach(s=>{
      tagsHtml+=`<span class="chat-symptom-tag removable" data-sid="${escapeHtml(s.id)}">${escapeHtml(currentLang==="ja"?s.name_ja:s.name_en)} <button class="guided-tag-remove" type="button" aria-label="${currentLang==="ja"?"解除":"Remove"}">&times;</button></span>`;
    });
    tagsHtml+='</div>';
    guidedAddMsg(tagsHtml,"bot chat-result");
    // Wire up removal handlers
    document.querySelectorAll(".guided-final-tags .guided-tag-remove").forEach(btn=>{
      btn.addEventListener("click",function(){
        const tag=this.closest(".chat-symptom-tag");
        if(!tag)return;
        const sid=tag.dataset.sid;
        guidedState.selectedSymptoms=guidedState.selectedSymptoms.filter(s=>s!==sid);
        tag.remove();
        if(guidedState.selectedSymptoms.length>0){
          // Re-run finalize with updated symptoms
          guidedSetActions("");
          guidedFetch("finalize");
        } else {
          guidedSetActions("");
          guidedFetch("start");
        }
      });
    });
  }

  // Context info
  let ctxParts=[];
  if(data.onset)ctxParts.push((currentLang==="ja"?"発症: ":"Onset: ")+data.onset);
  if(data.age_years)ctxParts.push((currentLang==="ja"?"年齢: ":"Age: ")+data.age_years+(currentLang==="ja"?"歳":"y"));
  if(data.pain_score!=null)ctxParts.push((currentLang==="ja"?"疼痛: ":"Pain: ")+data.pain_score+"/4");
  if(ctxParts.length>0)guidedAddMsg(ctxParts.join(" / "),"bot");

  // Low-confidence warning
  const topPct=diseases.length>0?(diseases[0].match_percent||0):0;
  const symCount=details.length;
  if(symCount<=2||topPct<50){
    const warnMsg=currentLang==="ja"
      ?`症状${symCount}個での診断です（最高信頼度 ${topPct}%）。症状を追加すると精度が大幅に向上します。`
      :`Diagnosis based on ${symCount} symptom(s) (top confidence ${topPct}%). Adding more symptoms will significantly improve accuracy.`;
    guidedAddMsg(`<div class="guided-low-confidence-warn">${escapeHtml(warnMsg)}</div>`,"bot chat-result");
  }

  // Disease results
  if(diseases.length>0){
    let html=`<div class="guided-final-label">${t("guidedFinalTitle")}</div>`;
    html+='<div class="chat-disease-list">';
    html+=commonDxNote(diseases.slice(0,5),5);
    diseases.slice(0,5).forEach((d,i)=>{
      const pct=d.match_percent||0;
      const sevClass=pct>=70?"sev-high":pct>=45?"sev-med":"sev-low";
      const name=escapeHtml(currentLang==="ja"?(d.name_ja||d.name||""):(d.name||d.name_ja||""));
      const nameSecondary=escapeHtml(currentLang==="ja"?(d.name||""):(d.name_ja||""));
      const desc=escapeHtml(currentLang==="ja"?(d.description_ja||d.description||""):(d.description||d.description_ja||""));
      const matched=escapeHtml((d.matching_symptoms||[]).map(sid=>{
        const found=details.find(s=>s.id===sid);
        return found?(currentLang==="ja"?(found.name_ja||found.name_en):(found.name_en||found.name_ja)):sid;
      }).join(", "));
      html+=`<div class="chat-disease-card">
        <div class="chat-disease-head">
          <span class="chat-disease-rank">${i+1}</span>
          <span class="chat-disease-name">${name}</span>
          <span class="chat-disease-name-en">${nameSecondary}</span>
          ${freqChip(d.prevalence_tier)}
          <span class="chat-disease-pct ${sevClass}">${pct}%</span>
        </div>
        <div class="chat-disease-bar-bg"><div class="chat-disease-bar ${sevClass}" style="width:${pct}%"></div></div>
        ${desc?`<div class="chat-disease-desc">${desc}</div>`:""}
        ${matched?`<div class="chat-disease-matched">${currentLang==="ja"?"一致: ":"Matched: "}${matched}</div>`:""}
        <div class="chat-disease-nav"><button type="button" class="chat-disease-open" data-name="${escapeHtml(d.name||d.name_ja||"")}" data-species="${escapeHtml(guidedState.species||currentSpecies||"dog")}">\u{1F50D} ${currentLang==="ja"?"疾患DBで詳細を開く":"Open in disease DB"} →</button><button type="button" class="chat-disease-open chat-disease-treat" data-section="treatment" data-name="${escapeHtml(d.name||d.name_ja||"")}" data-species="${escapeHtml(guidedState.species||currentSpecies||"dog")}">\u{1F48A} ${currentLang==="ja"?"治療を見る":"Treatment"}</button></div>
        ${_chatEmergencyLink(d.name,d.name_ja,guidedState.species||currentSpecies||"dog")}
        ${_chatCalcLink(d.name,d.name_ja,guidedState.species||currentSpecies||"dog")}
        ${_caseFeedbackChip("guided",guidedState.species||currentSpecies||"dog",guidedState.selectedSymptoms||[],d.name,d.name_ja,i+1)}
      </div>`;
    });
    html+='</div>';
    /* n8n×AI: 問診最終結果にもセカンドオピニオン（サーバー構成時のみ可視化） */
    html+=_aiSecondOpinionBlock("guided",guidedState.species||currentSpecies||"dog",guidedState.selectedSymptoms||[],
      diseases.slice(0,5).map(d=>({name:d.name||"",name_ja:d.name_ja||"",confidence:(d.match_percent!=null?d.match_percent:null)})));
    html+=_caseFeedbackOther("guided",guidedState.species||currentSpecies||"dog",guidedState.selectedSymptoms||[],diseases);
    guidedAddMsg(html,"bot chat-result");
    revealAiSecondOpinion(document.getElementById("guidedMessages"));
  } else {
    guidedAddMsg(currentLang==="ja"?"該当する疾患が見つかりませんでした。":"No matching diseases found.","bot");
    guidedAddMsg(_caseFeedbackOther("guided",guidedState.species||currentSpecies||"dog",guidedState.selectedSymptoms||[],[]),"bot chat-result");
  }

  // Disclaimer + recommendations
  const rec=data.recommendations||{};
  const disclaimer=currentLang==="ja"?rec.next_step_ja:rec.next_step_en;
  if(disclaimer)guidedAddMsg(`<div class="chat-disclaimer">${escapeHtml(disclaimer)}</div>`,"bot chat-result");

  // Action buttons: add more symptoms + checker pivot + restart
  const addMoreLabel=currentLang==="ja"?"+ 症状を追加して再診断":"+ Add symptoms & re-diagnose";
  const checkerLabel=currentLang==="ja"?"\u{1F9EA} チェッカーで症状を微調整して再解析":"\u{1F9EA} Refine signs in the checker";
  const checkerBtn=(guidedState.selectedSymptoms||[]).length>0
    ?`<button class="guided-action-btn secondary" id="guidedToChecker">${checkerLabel}</button>`
    :"";
  guidedSetActions(`<div class="guided-bottom-actions"><button class="guided-action-btn primary" id="guidedAddMore">${addMoreLabel}</button>${checkerBtn}<button class="guided-action-btn text" id="guidedRestartFinal">${t("guidedRestart")}</button></div>`);
  const addBtn=document.getElementById("guidedAddMore");
  if(addBtn)addBtn.addEventListener("click",()=>{guidedSetActions("");guidedFetch("next_category");});
  const chkBtn=document.getElementById("guidedToChecker");
  if(chkBtn)chkBtn.addEventListener("click",()=>{runCheckerFromGuided();});
  const rb=document.getElementById("guidedRestartFinal");
  if(rb)rb.addEventListener("click",()=>{guidedSetActions("");startGuidedConsultation();});
}

let drugsLoaded=false,allDrugs=[],drugCategories={};

let _drugLoadInFlight=false;
function loadDrugDictionary(){
  if(_drugLoadInFlight)return;
  _drugLoadInFlight=true;
  const list=document.getElementById("drugList");
  list.innerHTML='<div style="padding:12px"><div class="skeleton skeleton-card"></div><div class="skeleton skeleton-card" style="height:70px"></div><div class="skeleton skeleton-card" style="height:90px"></div><div class="skeleton skeleton-card" style="height:60px"></div></div>';
  /* 45s timeout: Render free-plan cold starts routinely exceed the 10s default,
     and an aborted first load left the drug tab dead ("デポメドロール"等が0件のまま). */
  Promise.all([fetchWithTimeout("/api/drugs",{},45000).then(r=>r.json()),fetchWithTimeout("/api/drug-categories",{},45000).then(r=>r.json())])
  .then(([drugsData,catData])=>{
    allDrugs=drugsData.drugs||[];drugCategories=drugsData.categories||{};
    pendingStats.drugs=allDrugs.length;animateCount(document.getElementById("statDrugs"),allDrugs.length,800);
    const catSelect=document.getElementById("drugCategoryFilter");
    catSelect.innerHTML=`<option value="">${t("allCategories")}</option>`;
    (catData.categories||[]).forEach(c=>{if(c.count>0){const cName=currentLang==="ja"?(c.name_ja||c.name_en):(c.name_en||c.name_ja);catSelect.insertAdjacentHTML("beforeend",`<option value="${escapeHtml(c.id)}">${escapeHtml(cName)} (${c.count})</option>`);}});
    const spSelect=document.getElementById("drugSpeciesFilter");
    spSelect.innerHTML=`<option value="">${t("allSpecies")}</option>`;
    SPECIES.forEach(sp=>{const primary=currentLang==="ja"?sp.name:sp.nameEn;const secondary=currentLang==="ja"?sp.nameEn:sp.name;spSelect.insertAdjacentHTML("beforeend",`<option value="${escapeHtml(sp.id)}">${escapeHtml(primary)} ${escapeHtml(secondary)}</option>`);});
    drugsLoaded=true;_drugLoadInFlight=false;
    /* Auto-select current species in drug filter */
    if(currentSpecies){spSelect.value=currentSpecies;}
    renderDrugList();
  }).catch((err)=>{
    _drugLoadInFlight=false;
    debugError("loadDrugDictionary failed:",err);
    list.innerHTML=`<div role="alert" style="padding:20px;text-align:center;color:var(--gray-500)">${t("loadFailed")}<br><button type="button" class="retry-drug-btn" style="margin-top:10px;padding:8px 20px;background:var(--navy);color:var(--white);border:none;border-radius:6px;cursor:pointer;font-size:.84rem">${t("reload")}</button></div>`;
    const rb=list.querySelector(".retry-drug-btn");
    if(rb)rb.addEventListener("click",()=>{drugsLoaded=false;loadDrugDictionary();});
  });
  if(!list.dataset.drugListenersAttached){
    list.dataset.drugListenersAttached="1";
    document.getElementById("drugSearch").addEventListener("input",debounce(renderDrugList,200));
    document.getElementById("drugCategoryFilter").addEventListener("change",()=>{renderDrugList();_revealFilteredList("drugList");});
    document.getElementById("drugSpeciesFilter").addEventListener("change",()=>{renderDrugList();_revealFilteredList("drugList");});
    const dwInput=document.getElementById("drugWeight");
    if(dwInput){
      const saved=lsGet("vetdict-drug-weight");
      if(saved&&!isNaN(parseFloat(saved)))dwInput.value=saved;
      dwInput.addEventListener("input",debounce(()=>{
        const v=dwInput.value.trim();
        if(v===""){lsRemove("vetdict-drug-weight");}
        else if(!isNaN(parseFloat(v))){lsSet("vetdict-drug-weight",v);}
        renderDrugList();
      },300));
    }
    // Interaction checker
    setupInteractionChecker();
    // 臨床計算機: アコーディオンを開いた時に一度だけ描画（外部導線は
    // openClinicalCalculators() が直接 renderCalculators() を呼ぶ）
    const calcDetails=document.getElementById("clinicalCalculators");
    if(calcDetails)calcDetails.addEventListener("toggle",()=>{if(calcDetails.open)renderCalculators();});
  }
}

// Vetlexicon-style structured clinical reasoning renderer
function renderClinicalReasoning(reasoning){
  if(!reasoning)return null;
  const root=document.createElement("div");
  root.className="clinical-reasoning";
  root.style.cssText="margin:12px 0;padding:14px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px";
  // Emergency banner
  if(reasoning.emergency_alert){
    const eb=document.createElement("div");
    eb.style.cssText="background:#dc2626;color:#fff;padding:8px 12px;border-radius:6px;font-weight:700;font-size:.84rem;margin-bottom:10px";
    eb.textContent=currentLang==="ja"?"🚨 緊急対応が必要な可能性があります":"🚨 Possible emergency presentation";
    root.appendChild(eb);
  }
  // Bottom Line
  if(reasoning.bottom_line){
    const bl=document.createElement("div");
    bl.style.cssText="background:#1e40af;color:#fff;padding:10px 14px;border-radius:6px;margin-bottom:10px;font-size:.86rem;line-height:1.5";
    const blText=currentLang==="ja"?reasoning.bottom_line.ja:reasoning.bottom_line.en;
    const evGrade=reasoning.bottom_line_evidence||"C";
    bl.innerHTML=`<div style="font-weight:700;font-size:.78rem;margin-bottom:4px;letter-spacing:.05em">${currentLang==="ja"?"📋 BOTTOM LINE":"📋 BOTTOM LINE"} ${evidenceBadge(evGrade)}</div><div>${escapeHtml(blText)}</div>`;
    root.appendChild(bl);
  }
  // Confidence warning
  if(reasoning.confidence_warning){
    const cw=document.createElement("div");
    cw.style.cssText="font-size:.76rem;color:#92400e;background:#fef9c3;padding:6px 10px;border-radius:4px;margin-bottom:10px;border-left:3px solid #d97706";
    cw.textContent="ℹ "+reasoning.confidence_warning;
    root.appendChild(cw);
  }
  // Per-disease structured reasoning (top 3)
  const diffs=reasoning.differentials||[];
  if(diffs.length>0){
    const diffHeader=document.createElement("div");
    diffHeader.style.cssText="font-weight:700;font-size:.84rem;color:#334155;margin-bottom:8px;padding-bottom:6px;border-bottom:2px solid #e2e8f0";
    diffHeader.textContent=currentLang==="ja"?"🔬 鑑別疾患の臨床推論":"🔬 Differential clinical reasoning";
    root.appendChild(diffHeader);
    diffs.slice(0,3).forEach(d=>{
      root.appendChild(renderDiseaseReasoning(d));
    });
  }
  // Overall next steps
  if(reasoning.next_steps&&reasoning.next_steps.length>0){
    const ns=document.createElement("div");
    ns.style.cssText="margin-top:12px;padding:10px 12px;background:#ecfdf5;border-left:4px solid #16a34a;border-radius:4px";
    const nsTitle=currentLang==="ja"?"💡 次の診断ステップ":"💡 Next diagnostic steps";
    const nsItems=reasoning.next_steps.map(s=>{const nm=currentLang==="ja"?(s.name_ja||s.name_en||s.id):(s.name_en||s.name_ja||s.id);return `<li style="margin:2px 0">${escapeHtml(nm)}</li>`;}).join("");
    ns.innerHTML=`<div style="font-weight:700;font-size:.82rem;color:#166534;margin-bottom:4px">${nsTitle}</div><ul style="margin:4px 0 0 20px;padding:0;font-size:.82rem;color:#166534">${nsItems}</ul>`;
    root.appendChild(ns);
  }
  return root;
}

function renderDiseaseReasoning(d){
  const card=document.createElement("div");
  card.className="disease-reasoning-card";
  const urgencyColors={emergency:"#dc2626",high:"#ea580c",moderate:"#0891b2",low:"#64748b"};
  const uColor=urgencyColors[d.urgency]||"#64748b";
  card.style.cssText=`margin-bottom:10px;padding:10px 12px;background:#fff;border:1px solid #e2e8f0;border-left:4px solid ${uColor};border-radius:6px`;
  const name=currentLang==="ja"?(d.disease_name_ja||d.disease_name):d.disease_name;
  const conf=Math.round((d.confidence||0)*100);
  let html=`<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px"><strong style="font-size:.88rem;color:#1e293b">${escapeHtml(name)}</strong><span style="font-size:.74rem;font-weight:700;color:${uColor};padding:2px 8px;background:${uColor}1a;border-radius:10px">${conf}%</span></div>`;
  // Matching symptoms
  if(d.matching_symptoms&&d.matching_symptoms.length>0){
    const items=d.matching_symptoms.map(s=>{const nm=currentLang==="ja"?(s.name_ja||s.name_en||s.id):(s.name_en||s.name_ja||s.id);return `<span style="display:inline-block;padding:2px 8px;background:#dcfce7;color:#166534;border-radius:10px;font-size:.72rem;margin:2px 4px 2px 0">✓ ${escapeHtml(nm)}</span>`;}).join("");
    html+=`<div style="font-size:.74rem;color:#475569;margin:4px 0"><strong>${currentLang==="ja"?"支持症状":"Supporting"}:</strong> ${items}</div>`;
  }
  // Missing typical symptoms
  if(d.missing_typical_symptoms&&d.missing_typical_symptoms.length>0){
    const items=d.missing_typical_symptoms.map(s=>{const nm=currentLang==="ja"?(s.name_ja||s.name_en||s.id):(s.name_en||s.name_ja||s.id);return `<span style="display:inline-block;padding:2px 8px;background:#fef3c7;color:#92400e;border-radius:10px;font-size:.72rem;margin:2px 4px 2px 0">? ${escapeHtml(nm)}</span>`;}).join("");
    html+=`<div style="font-size:.74rem;color:#475569;margin:4px 0"><strong>${currentLang==="ja"?"確認推奨":"Check for"}:</strong> ${items}</div>`;
  }
  // Rule-out questions
  if(d.rule_out_questions&&d.rule_out_questions.length>0){
    const qs=d.rule_out_questions.map(q=>`<li style="margin:2px 0">${escapeHtml(q)}</li>`).join("");
    html+=`<div style="font-size:.74rem;color:#475569;margin:6px 0 2px"><strong>${currentLang==="ja"?"鑑別質問":"Rule-out Q"}:</strong><ul style="margin:2px 0 0 18px;padding:0">${qs}</ul></div>`;
  }
  // Red flags — translate IDs using already-humanized symptom maps in the same response
  if(d.red_flags&&d.red_flags.length>0){
    const lookup={};
    [...(d.matching_symptoms||[]),...(d.missing_typical_symptoms||[]),...(d.next_diagnostic_steps||[])].forEach(s=>{if(s&&s.id)lookup[s.id]=s;});
    const labels=d.red_flags.map(rid=>{
      const e=lookup[rid];
      if(!e)return rid.replace(/_/g," ").replace(/\b\w/g,c=>c.toUpperCase());
      return currentLang==="ja"?(e.name_ja||e.name_en||rid):(e.name_en||e.name_ja||rid);
    });
    html+=`<div style="font-size:.74rem;color:#dc2626;margin:6px 0;padding:4px 8px;background:#fee2e2;border-radius:4px"><strong>🚨 ${currentLang==="ja"?"レッドフラグ":"Red flags"}:</strong> ${labels.map(escapeHtml).join(", ")}</div>`;
  }
  card.innerHTML=html;
  return card;
}

// Evidence grading helper - assesses treatment text severity
function evidenceBadge(grade){
  if(!grade)return"";
  const labels={A:{ja:"高エビデンス",en:"Strong"},B:{ja:"中等度",en:"Moderate"},C:{ja:"限定的",en:"Limited"},D:{ja:"不明",en:"Unclear"}};
  const colors={A:"#16a34a",B:"#0891b2",C:"#d97706",D:"#6b7280"};
  const label=(labels[grade]||labels.D)[currentLang]||(labels[grade]||labels.D).en;
  const color=colors[grade]||colors.D;
  return `<span class="evidence-badge" title="${currentLang==="ja"?"エビデンスグレード":"Evidence grade"}: ${grade}" style="display:inline-block;padding:2px 8px;background:${color};color:#fff;border-radius:10px;font-size:.66rem;font-weight:700;letter-spacing:.05em;margin-left:6px;vertical-align:middle">${grade} · ${label}</span>`;
}

// Quick client-side grading without API call (for performance)
function quickAssessGrade(text){
  if(!text||text.length<10)return"D";
  const tl=text.toLowerCase();
  const hasHighRef=/\b(acvim|aaha|aafp|isfm|wsava|recover|iscaid|ecvn|bsava)\b/i.test(text);
  const hasTextbookRef=/\b(plumb|lumb|jones|ettinger|stashak|mader|quesenberry|carpenter|dixon)\b/i.test(text);
  const hasJournalRef=/\b(javma|jvim|jfms|jsap|jaaha)\b/i.test(text);
  const hasYearRef=/\(\d{4}\)|\bRef:|\b(19|20)\d{2}\b/i.test(text);
  const hasDose=/\d+(?:\.\d+)?\s*(?:[-~–]\s*\d+(?:\.\d+)?)?\s*(?:mg|μg|ug|mcg|g|iu|u)\s*\/\s*kg/i.test(text);
  const hasRoute=/\b(IV|IM|SC|PO|IO|IP|topical|inhaled|nebulized)\b/.test(text);
  const hasInterval=/\bq\d+(?:[-~–]\d+)?\s*(?:h|d|wk)\b/i.test(text);
  const hasMonitoring=/(monitor|monitoring|モニタリング|監視|trough|level|BUN|creatinine|PCV|血糖)/i.test(tl);
  let score=0;
  if(hasHighRef)score+=40;else if(hasTextbookRef)score+=30;else if(hasJournalRef)score+=25;else if(hasYearRef)score+=10;
  if(hasDose)score+=20;
  if(hasRoute)score+=15;
  if(hasInterval)score+=10;
  if(hasMonitoring)score+=15;
  if(score>=70&&(hasHighRef||hasTextbookRef))return"A";
  if(score>=50)return"B";
  if(score>=25)return"C";
  return"D";
}

function setupInteractionChecker(){
  const btn=document.getElementById("interactionCheckBtn");
  const speciesSel=document.getElementById("interactionSpecies");
  if(!btn||!speciesSel)return;
  // Populate species options
  if(speciesSel.options.length<=1){
    SPECIES.forEach(sp=>{
      const opt=document.createElement("option");
      opt.value=sp.id;
      opt.textContent=currentLang==="ja"?sp.name:sp.nameEn;
      speciesSel.appendChild(opt);
    });
  }
  btn.addEventListener("click",runInteractionCheck);
  const input=document.getElementById("interactionDrugIds");
  if(input)input.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.isComposing){e.preventDefault();runInteractionCheck();}});
}

/* ===== Clinical Calculators（臨床計算機） =====
   競合パリティ機能: Plumb's（BSA・換算計算機）/ Vetcalculators・Vet Easy
   （救急薬・CRI・輸液・カロリー・チョコ中毒）が中核とする計算機能で、
   VetDict には従来「種フィルタ時の mg/kg×体重」しか無かった。
   数式は VD_CALC（DOM 非依存の純関数）に隔離し、pytest が node で実測検証する
   （tests/test_clinical_calculators.py が VD_CALC ブロックを抽出して実行）。
   エビデンス:
   - RER = 70 × BW^0.75 kcal/日（WSAVA Global Nutrition Guidelines 2011）
   - 輸液維持量: 犬 132×BW^0.75 / 猫 80×BW^0.75 mL/日（AAHA/AAFP Fluid Therapy 2013）、
     脱水欠乏 mL = BW × 脱水% × 10（DiBartola 4th ed）
   - BSA m² = k × (BW g)^(2/3) × 10⁻⁴、k = 犬10.1 / 猫10.0（Withrow & Vail）
   - 輸血量 mL = BW × 血液量（犬90 / 猫60 mL/kg）× (目標PCV−現PCV)/ドナーPCV
     （DiBartola; Silverstein & Hopper 3rd。目安: 全血2 mL/kg で PCV +1%）
   - チョコ: テオブロミン mg/g = ホワイト0.01/ミルク2.1/ダーク5.5/製菓用14/ココア26
     （Merck Vet Manual; ASPCA APCC）。犬の閾値 mg/kg: 20 GI徴候/40 心毒性/60 痙攣/100+ 致死域 */
const VD_CALC={
  rer(bw){return 70*Math.pow(bw,0.75);},
  bsa(bw,species){const k=species==="cat"?10.0:10.1;return k*Math.pow(bw*1000,2/3)*1e-4;},
  fluidMaintenance(species,bw,customPerKg){
    if(species==="dog")return 132*Math.pow(bw,0.75);
    if(species==="cat")return 80*Math.pow(bw,0.75);
    return(customPerKg||0)*bw;
  },
  fluidDeficit(bw,dehydrationPct){return bw*dehydrationPct*10;},
  doseMg(mgPerKg,bw){return mgPerKg*bw;},
  doseVolumeMl(mg,concMgPerMl){return concMgPerMl>0?mg/concMgPerMl:null;},
  criMgPerHr(dose,unit,bw){
    switch(unit){
      case"ug_kg_min":return dose*bw*60/1000;
      case"ug_kg_hr":return dose*bw/1000;
      case"mg_kg_hr":return dose*bw;
      case"mg_kg_day":return dose*bw/24;
      default:return NaN;
    }
  },
  criMlPerHr(mgPerHr,concMgPerMl){return concMgPerMl>0?mgPerHr/concMgPerMl:null;},
  chocoTheobromine:{white:0.01,milk:2.1,dark:5.5,baking:14,cocoa:26},
  chocoDoseMgPerKg(type,grams,bw){const c=this.chocoTheobromine[type];return c&&bw>0?c*grams/bw:NaN;},
  chocoRisk(mgPerKg){
    if(mgPerKg>=100)return"lethal";
    if(mgPerKg>=60)return"seizure";
    if(mgPerKg>=40)return"cardiac";
    if(mgPerKg>=20)return"gi";
    return"low";
  },
  transfusionMl(bw,species,currentPcv,targetPcv,donorPcv){
    const bv=species==="cat"?60:90;
    return donorPcv>0?bw*bv*(targetPcv-currentPcv)/donorPcv:null;
  },
  /* リーン（推定理想）体重: BCS 9段階で5超は1ポイント≈+10%の過体重
     （Laflamme 1997; WSAVA 2011）。削痩側（BCS<5）の理想体重推定式は
     確立していないため現体重をそのまま返す。 */
  idealWeight(bw,bcs9){
    if(!(bw>0)||!(bcs9>=1&&bcs9<=9))return null;
    return bcs9>5?bw/(1+0.10*(bcs9-5)):bw;
  },
  /* 単位換算係数（従来単位 × 係数 = SI）。体温 °F↔°C のみ非線形で convert() が特別扱い */
  convFactors:{glucose:0.0555,creatinine:88.4,bun:0.357,calcium:0.2495,phosphorus:0.3229,bilirubin:17.1,t4:12.87,cortisol:27.59,weight_lb:0.4536},
  convert(key,value,toSI){
    if(key==="temp")return toSI?(value-32)*5/9:value*9/5+32;
    const f=this.convFactors[key];
    return f?(toSI?value*f:value/f):null;
  },
  /* IRIS CKD ステージング（IRIS 2023）— 安定期・適正水和・空腹時の反復測定が前提。
     クレアチニン: 犬 <1.4 / 1.4-2.8 / 2.9-5.0 / >5.0、猫 <1.6 / 1.6-2.8 / 2.9-5.0 / >5.0 mg/dL
     SDMA: 犬 <18 / 18-35 / 36-54 / >54、猫 <18 / 18-25 / 26-38 / >38 µg/dL */
  irisCreatStage(species,creatMgDl){
    const lo=species==="cat"?1.6:1.4;
    if(creatMgDl>5.0)return 4;
    if(creatMgDl>=2.9)return 3;
    if(creatMgDl>=lo)return 2;
    return 1;
  },
  irisSdmaStage(species,sdma){
    if(species==="cat"){if(sdma>38)return 4;if(sdma>=26)return 3;if(sdma>=18)return 2;return 1;}
    if(sdma>54)return 4;if(sdma>=36)return 3;if(sdma>=18)return 2;return 1;
  },
  /* UPC サブステージ: 非蛋白尿 <0.2、境界 0.2-0.5（猫0.2-0.4）、蛋白尿 >0.5（猫>0.4） */
  irisUpcSubstage(species,upc){const p=species==="cat"?0.4:0.5;if(upc>p)return"P";if(upc>=0.2)return"BP";return"NP";},
  /* 血圧サブステージ（IRIS/ACVIM 2023）: <140 / 140-159 / 160-179 / ≥180 mmHg */
  irisBpSubstage(sbp){if(sbp>=180)return"severe";if(sbp>=160)return"hyper";if(sbp>=140)return"pre";return"normo";},
  /* 修正グラスゴー昏睡スケール（MGCS — Platt 2001 JVIM、犬の頭部外傷で検証）。
     運動・脳幹反射・意識レベル 各1-6点の合計 3-18。3-8 予後不良域 / 9-14 慎重 /
     15-18 良好域（スコアは48時間生存確率と直線的に相関） */
  mgcsTotal(motor,brainstem,consciousness){
    const v=x=>Number.isFinite(x)&&x>=1&&x<=6;
    return v(motor)&&v(brainstem)&&v(consciousness)?motor+brainstem+consciousness:null;
  },
  mgcsBand(total){
    if(!(total>=3&&total<=18))return null;
    if(total<=8)return"grave";
    if(total<=14)return"guarded";
    return"good";
  },
  /* 犬年齢→ヒト年齢の試算（2026-10 第63弾）。発達の節目（6か月=永久歯列、1歳・2歳=
     性成熟/骨格成熟 — 発育タイプ別アンカー）と寿命の節目（シニア入り=推定寿命の最後の
     25% — AAHA 2019 — をヒト63歳、平均寿命 — アニコム白書2023 — をヒト84歳 — 厚労省
     簡易生命表）を区分線形で結ぶ。検証済み換算式ではない（Kraus 2013 / Inoue 2018 /
     方向性の裏づけ: Mariner 2026 Science; Wang 2020; Horvath 2022）。
     表示は Math.round（半数切り上げ）で原表（ゴールデン10.7歳・トイプードル15歳）を
     全行再現する — 回帰テストが両表の全行を node 実測で固定している。 */
  dogAgeProfiles:{
    golden:{a6:10,a1:14,a2:22,senior:8,lifespan:10.7},
    toy_poodle:{a6:12,a1:17,a2:25,senior:11,lifespan:15},
  },
  dogAgeProfile(breed,lifespan){
    if(this.dogAgeProfiles[breed])return this.dogAgeProfiles[breed];
    // custom_small / custom_large: 同じ手法（シニア=0.75×寿命を丸め→63歳、寿命→84歳）で
    // 任意の平均寿命から試算。アンカーは発育タイプ（小型=トイプードル型/大型=ゴールデン型）
    if(breed!=="custom_small"&&breed!=="custom_large")return null;
    const L=lifespan;
    if(!(L>=5&&L<=25))return null;
    const base=breed==="custom_large"?this.dogAgeProfiles.golden:this.dogAgeProfiles.toy_poodle;
    const senior=Math.round(0.75*L);
    if(!(senior>2&&senior<L))return null;
    return{a6:base.a6,a1:base.a1,a2:base.a2,senior,lifespan:L};
  },
  dogAgeHuman(age,p){
    if(!p||!(age>=0))return null;
    if(age<0.5)return(p.a6/0.5)*age;
    if(age<1)return p.a6+(p.a1-p.a6)*(age-0.5)/0.5;
    if(age<2)return p.a1+(p.a2-p.a1)*(age-1);
    if(age<p.senior)return p.a2+(63-p.a2)*(age-2)/(p.senior-2);
    return 63+(84-63)*(age-p.senior)/(p.lifespan-p.senior);
  },
  /* ライフステージ境界: <1 子犬期 / <2 若齢成犬 / 成犬期 / 中高齢期（成犬期とシニアの
     中点から — ゴールデン5歳・トイプードル7歳で原表と一致）/ シニア期 / 長寿期（平均寿命
     の切り上げから — 10.7→11歳、15→15歳で原表と一致） */
  dogAgeStage(age,p){
    if(!p||!(age>=0))return null;
    if(age<1)return"puppy";
    if(age<2)return"junior";
    if(age<Math.round((2+p.senior)/2))return"adult";
    if(age<p.senior)return"mature";
    if(age<Math.ceil(p.lifespan-1e-9))return"senior";
    return"geriatric";
  },
};/*VD_CALC_END*/

/* 計算機の入力は全て非負の量（体重・用量・濃度・%・時間）— min="0" でもタイプでは
   負数を入れられるため、負値は未入力（null）として扱い、負の投与量・輸液量を出さない */
function _calcNum(id){const el=document.getElementById(id);const v=el?parseFloat(el.value):NaN;return isNaN(v)||v<0?null:v;}
function _calcFmt(v,dec){return v===null||isNaN(v)?"—":Number(v).toFixed(dec===undefined?1:dec);}
function _calcSharedWeight(){return _calcNum("calcWeight");}

/* パネル定義。ラベルは currentLang 依存のため renderCalculators() は言語切替時に
   再描画される（applyLanguage のフック参照）。 */
function renderCalculators(force){
  const body=document.getElementById("calcBody");
  if(!body)return;
  if(!force&&body.dataset.rendered===currentLang)return;
  const ja=currentLang==="ja";
  const savedW=(()=>{try{return lsGet("vetdict-drug-weight")||"";}catch(_){return"";}})();
  /* 言語切替の再描画（force）で入力途中の値と選択中タブを失わないよう退避する。
     ID は言語非依存なのでそのまま復元できる。 */
  const prevVals={};let prevTab=null;
  if(body.dataset.rendered){
    body.querySelectorAll("input,select").forEach(el=>{if(el.id&&el.value!=="")prevVals[el.id]=el.value;});
    const at=body.querySelector(".calc-tab-btn.active");
    if(at)prevTab=at.dataset.calcTab;
  }
  const TABS=[
    {id:"dose",label:ja?"用量":"Dose"},
    {id:"cri",label:"CRI"},
    {id:"fluid",label:ja?"輸液":"Fluids"},
    {id:"energy",label:ja?"カロリー":"Calories"},
    {id:"choco",label:ja?"チョコ中毒":"Chocolate"},
    {id:"transfusion",label:ja?"輸血":"Transfusion"},
    {id:"bsa",label:"BSA"},
    {id:"iris",label:"IRIS"},
    {id:"mgcs",label:"MGCS"},
    {id:"conv",label:ja?"単位換算":"Convert"},
    {id:"dogage",label:ja?"犬年齢":"Dog age"},
  ];
  const row=(label,inner)=>`<div class="calc-row"><label>${label}</label>${inner}</div>`;
  const num=(id,ph,step)=>`<input type="number" id="${id}" inputmode="decimal" min="0" step="${step||"any"}" placeholder="${ph||""}"/>`;
  body.innerHTML=`
    <div class="calc-row calc-weight-row"><label>${ja?"患者体重":"Body weight"}</label>${num("calcWeight","kg","0.1")}<span class="calc-unit">kg</span></div>
    <div class="calc-tabs" role="tablist">${TABS.map((t,i)=>`<button type="button" role="tab" class="calc-tab-btn${i===0?" active":""}" data-calc-tab="${t.id}" aria-selected="${i===0}">${t.label}</button>`).join("")}</div>
    <div class="calc-panel" data-calc-panel="dose">
      <div id="calcDoseRef" class="calc-ref" hidden></div>
      ${row(ja?"用量（下限）":"Dose (low)",num("calcDoseMin","mg/kg")+`<select id="calcDoseUnit"><option value="mg">mg/kg</option><option value="ug">µg/kg</option></select>`)}
      ${row(ja?"用量（上限・任意）":"Dose (high, optional)",num("calcDoseMax",""))}
      ${row(ja?"薬液濃度（任意）":"Concentration (optional)",num("calcDoseConc","mg/mL")+`<span class="calc-unit">mg/mL</span>`)}
      ${row(ja?"錠剤規格（任意）":"Tablet strength (optional)",num("calcDoseTab","mg/錠")+`<span class="calc-unit">mg/${ja?"錠":"tab"}</span>`)}
      <div class="calc-result" id="calcDoseResult" aria-live="polite"></div>
    </div>
    <div class="calc-panel" data-calc-panel="cri" hidden>
      <div id="calcCriRef" class="calc-ref" hidden></div>
      ${row(ja?"用量":"Dose",num("calcCriDose","")+`<select id="calcCriUnit"><option value="ug_kg_min">µg/kg/min</option><option value="ug_kg_hr">µg/kg/hr</option><option value="mg_kg_hr">mg/kg/hr</option><option value="mg_kg_day">mg/kg/day</option></select>`)}
      ${row(ja?"薬液濃度":"Concentration",num("calcCriConc","mg/mL")+`<span class="calc-unit">mg/mL</span>`)}
      <div class="calc-result" id="calcCriResult" aria-live="polite"></div>
      <div class="calc-note">${ja?"例: ドブタミン250 mg/500 mL＝0.5 mg/mL、5 µg/kg/min・20 kg → 12 mL/hr":"e.g. dobutamine 250 mg/500 mL = 0.5 mg/mL; 5 µg/kg/min at 20 kg → 12 mL/hr"}</div>
    </div>
    <div class="calc-panel" data-calc-panel="fluid" hidden>
      ${row(ja?"動物種":"Species",`<select id="calcFluidSpecies"><option value="dog">${ja?"犬":"Dog"}</option><option value="cat">${ja?"猫":"Cat"}</option><option value="other">${ja?"その他（手入力）":"Other (manual)"}</option></select>`)}
      <div class="calc-row" id="calcFluidCustomRow" hidden><label>${ja?"維持量":"Maintenance"}</label>${num("calcFluidCustom",ja?"60-100":"60-100")}<span class="calc-unit">mL/kg/${ja?"日":"day"}</span></div>
      ${row(ja?"脱水":"Dehydration",num("calcFluidDehy","0-12","0.5")+`<span class="calc-unit">%</span>`)}
      ${row(ja?"欠乏補正時間":"Replace deficit over",num("calcFluidHours","24","1")+`<span class="calc-unit">hr</span>`)}
      ${row(ja?"継続損失（任意）":"Ongoing losses (optional)",num("calcFluidLoss","mL/日")+`<span class="calc-unit">mL/${ja?"日":"day"}</span>`)}
      <div class="calc-result" id="calcFluidResult" aria-live="polite"></div>
      <div class="calc-note">${ja?"⚠ ショック蘇生ボーラスは本計算の対象外 — 救急タブのショックプロトコルを参照。心疾患・乏尿性腎疾患では減量を検討（AAHA/AAFP 2013）。エキゾチックは種差が大きく、各疾患エントリの輸液指示を優先。":"⚠ Shock boluses are out of scope — see the Emergency tab. Consider reduced rates in cardiac/oliguric renal disease (AAHA/AAFP 2013). For exotics, follow the species-specific fluid guidance in each disease entry."}</div>
    </div>
    <div class="calc-panel" data-calc-panel="energy" hidden>
      ${row(ja?"動物種":"Species",`<select id="calcEnergySpecies"><option value="dog">${ja?"犬":"Dog"}</option><option value="cat">${ja?"猫":"Cat"}</option></select>`)}
      ${row(ja?"係数":"Factor",`<select id="calcEnergyFactor"></select>`)}
      ${row(ja?"BCS（9段階・任意）":"BCS (9-pt, optional)",`<select id="calcEnergyBcs"><option value="">—</option>${[4,5,6,7,8,9].map(b=>`<option value="${b}">${b}/9</option>`).join("")}</select>`)}
      <div class="calc-result" id="calcEnergyResult" aria-live="polite"></div>
      <div class="calc-note">${ja?"RER = 70 × 体重^0.75（WSAVA 2011）。入院患者は RER×1.0 から開始し忍容性をみて漸増（過給餌・refeeding回避）。BCS>5では1ポイント≈+10%過体重として推定理想体重を表示し、減量係数の計算は理想体重基準（Laflamme 1997）。":"RER = 70 × BW^0.75 (WSAVA 2011). Start hospitalised patients at 1.0 × RER and titrate up (avoid overfeeding/refeeding). With BCS >5, ideal weight is estimated at ≈10% excess per point (Laflamme 1997) and weight-loss targets use ideal weight."}</div>
    </div>
    <div class="calc-panel" data-calc-panel="choco" hidden>
      ${row(ja?"チョコの種類":"Chocolate type",`<select id="calcChocoType"><option value="milk">${ja?"ミルクチョコ (2.1 mg/g)":"Milk (2.1 mg/g)"}</option><option value="dark">${ja?"ダーク/スイート (5.5 mg/g)":"Dark/semi-sweet (5.5 mg/g)"}</option><option value="baking">${ja?"製菓用/ビター (14 mg/g)":"Baking (14 mg/g)"}</option><option value="cocoa">${ja?"ココアパウダー (26 mg/g)":"Cocoa powder (26 mg/g)"}</option><option value="white">${ja?"ホワイト (0.01 mg/g)":"White (0.01 mg/g)"}</option></select>`)}
      ${row(ja?"摂取量":"Amount ingested",num("calcChocoGrams","g","1")+`<span class="calc-unit">g</span>`)}
      <div class="calc-result" id="calcChocoResult" aria-live="polite"></div>
      <div class="calc-note">${ja?"テオブロミン量のみの推定（カフェイン併含で総メチルキサンチンはさらに増える）。リスク閾値は犬のデータ（猫はより感受性が高い）。催吐は摂取後2-4時間以内が目安。":"Theobromine only (total methylxanthines are higher with caffeine). Risk tiers are canine data (cats are more sensitive). Emesis is most useful within 2-4 h of ingestion."}<button type="button" class="chat-disease-open calc-choco-disease">${ja?"🔍 チョコレート中毒の疾患エントリを開く":"🔍 Open the Chocolate Toxicosis entry"}</button></div>
    </div>
    <div class="calc-panel" data-calc-panel="transfusion" hidden>
      ${row(ja?"動物種":"Species",`<select id="calcTransSpecies"><option value="dog">${ja?"犬（血液量90 mL/kg）":"Dog (90 mL/kg)"}</option><option value="cat">${ja?"猫（血液量60 mL/kg）":"Cat (60 mL/kg)"}</option></select>`)}
      ${row(ja?"現在のPCV":"Current PCV",num("calcTransCur","%","1")+`<span class="calc-unit">%</span>`)}
      ${row(ja?"目標PCV":"Target PCV",num("calcTransTgt","%","1")+`<span class="calc-unit">%</span>`)}
      ${row(ja?"ドナーPCV":"Donor PCV",num("calcTransDonor","40","1")+`<span class="calc-unit">%</span>`)}
      <div class="calc-result" id="calcTransResult" aria-live="polite"></div>
      <div class="calc-note">${ja?"全血。開始15-30分は0.25-0.5 mL/kg/hrで反応観察→問題なければ残りを4時間以内に（Silverstein & Hopper 3rd）。":"Whole blood. Start at 0.25-0.5 mL/kg/hr for 15-30 min, then complete within 4 h if no reaction (Silverstein & Hopper 3rd)."}</div>
    </div>
    <div class="calc-panel" data-calc-panel="bsa" hidden>
      ${row(ja?"動物種":"Species",`<select id="calcBsaSpecies"><option value="dog">${ja?"犬 (k=10.1)":"Dog (k=10.1)"}</option><option value="cat">${ja?"猫 (k=10.0)":"Cat (k=10.0)"}</option></select>`)}
      <div class="calc-result" id="calcBsaResult" aria-live="polite"></div>
      <div class="calc-note">${ja?"化学療法（mg/m²）用の体表面積。":"Body surface area for m²-based chemotherapy dosing."}</div>
    </div>
    <div class="calc-panel" data-calc-panel="iris" hidden>
      ${row(ja?"動物種":"Species",`<select id="calcIrisSpecies"><option value="dog">${ja?"犬":"Dog"}</option><option value="cat">${ja?"猫":"Cat"}</option></select>`)}
      ${row(ja?"クレアチニン":"Creatinine",num("calcIrisCreat","","0.1")+`<select id="calcIrisCreatUnit"><option value="mgdl">mg/dL</option><option value="umol">µmol/L</option></select>`)}
      ${row(ja?"SDMA（任意）":"SDMA (optional)",num("calcIrisSdma","µg/dL","1")+`<span class="calc-unit">µg/dL</span>`)}
      ${row(ja?"UPC（任意）":"UPC (optional)",num("calcIrisUpc","","0.1"))}
      ${row(ja?"収縮期血圧（任意）":"Systolic BP (optional)",num("calcIrisSbp","mmHg","5")+`<span class="calc-unit">mmHg</span>`)}
      <div class="calc-result" id="calcIrisResult" aria-live="polite"></div>
      <div class="calc-note">${ja?"⚠ IRIS 2023。安定した慢性腎臓病のステージング専用 — AKI・脱水・静脈輸液中の値では判定しない。空腹時の反復測定（2回以上）で確定。":"⚠ IRIS 2023. For staging STABLE CKD only — do not stage on values from AKI, dehydration or while on IV fluids. Confirm with repeated fasted measurements."}</div>
    </div>
    <div class="calc-panel" data-calc-panel="mgcs" hidden>
      ${row(ja?"運動機能":"Motor activity",`<select id="calcMgcsMotor"><option value="">—</option>
        <option value="6">${ja?"6: 正常な歩行、正常な脊髄反射":"6: Normal gait, normal spinal reflexes"}</option>
        <option value="5">${ja?"5: 不全麻痺・四肢不全麻痺、または除脳活動":"5: Hemiparesis, tetraparesis, or decerebrate activity"}</option>
        <option value="4">${ja?"4: 横臥、間欠的な伸筋硬直":"4: Recumbent, intermittent extensor rigidity"}</option>
        <option value="3">${ja?"3: 横臥、持続的な伸筋硬直":"3: Recumbent, constant extensor rigidity"}</option>
        <option value="2">${ja?"2: 横臥、持続的な伸筋硬直＋後弓反張":"2: Recumbent, constant extensor rigidity with opisthotonus"}</option>
        <option value="1">${ja?"1: 横臥、筋緊張低下・脊髄反射減弱〜消失":"1: Recumbent, hypotonia, depressed/absent spinal reflexes"}</option></select>`)}
      ${row(ja?"脳幹反射":"Brainstem reflexes",`<select id="calcMgcsBrainstem"><option value="">—</option>
        <option value="6">${ja?"6: 正常な瞳孔対光反射・眼球頭反射":"6: Normal PLR and oculocephalic reflexes"}</option>
        <option value="5">${ja?"5: 対光反射緩慢、眼球頭反射は正常〜低下":"5: Slow PLR, normal to reduced oculocephalic"}</option>
        <option value="4">${ja?"4: 両側縮瞳（対光反応なし）、眼球頭反射は正常〜低下":"4: Bilateral unresponsive miosis, normal to reduced oculocephalic"}</option>
        <option value="3">${ja?"3: ピンポイント瞳孔、眼球頭反射低下〜消失":"3: Pinpoint pupils, reduced to absent oculocephalic"}</option>
        <option value="2">${ja?"2: 片側散瞳（対光反応なし）、眼球頭反射低下〜消失":"2: Unilateral unresponsive mydriasis, reduced to absent oculocephalic"}</option>
        <option value="1">${ja?"1: 両側散瞳（対光反応なし）、眼球頭反射低下〜消失":"1: Bilateral unresponsive mydriasis, reduced to absent oculocephalic"}</option></select>`)}
      ${row(ja?"意識レベル":"Consciousness",`<select id="calcMgcsConsciousness"><option value="">—</option>
        <option value="6">${ja?"6: 時折の覚醒があり、環境に反応する":"6: Occasional periods of alertness, responsive to environment"}</option>
        <option value="5">${ja?"5: 沈鬱またはせん妄（反応はあるが不適切なことがある）":"5: Depression or delirium, responses may be inappropriate"}</option>
        <option value="4">${ja?"4: 半昏睡、視覚刺激に反応":"4: Semicomatose, responsive to visual stimuli"}</option>
        <option value="3">${ja?"3: 半昏睡、聴覚刺激に反応":"3: Semicomatose, responsive to auditory stimuli"}</option>
        <option value="2">${ja?"2: 半昏睡、反復する侵害刺激にのみ反応":"2: Semicomatose, responsive only to repeated noxious stimuli"}</option>
        <option value="1">${ja?"1: 昏睡、反復する侵害刺激にも無反応":"1: Comatose, unresponsive to repeated noxious stimuli"}</option></select>`)}
      <div class="calc-result" id="calcMgcsResult" aria-live="polite"></div>
      <div class="calc-note">${ja?"⚠ 修正グラスゴー昏睡スケール（犬の頭部外傷で検証 — Platt 2001 JVIM）。血圧・酸素化を安定させてから評価し、経時的な再評価（トレンド）で判断してください。低血圧・低酸素・鎮静薬はスコアを見かけ上悪化させます。スコア単独で予後を断定しないでください。":"⚠ Modified Glasgow Coma Scale (validated in canine head trauma — Platt 2001 JVIM). Score after stabilising blood pressure and oxygenation, and reassess serially — hypotension, hypoxia and sedatives artificially lower the score. Never base prognosis on a single score alone."}</div>
    </div>
    <div class="calc-panel" data-calc-panel="conv" hidden>
      ${row(ja?"項目":"Measurement",`<select id="calcConvKey">${_calcConvDefs().map(c=>`<option value="${c[0]}">${c[1]}</option>`).join("")}</select>`)}
      ${row(ja?"変換方向":"Direction",`<select id="calcConvDir"></select>`)}
      ${row(ja?"値":"Value",num("calcConvVal","","any"))}
      <div class="calc-result" id="calcConvResult" aria-live="polite"></div>
      <div class="calc-note">${ja?"海外文献・海外測定機器の単位を日常単位へ相互換算（SI換算係数は標準値）。":"Convert between conventional and SI units used across references and analysers."}</div>
    </div>
    <div class="calc-panel" data-calc-panel="dogage" hidden>
      ${row(ja?"犬種・発育タイプ":"Breed / growth type",`<select id="calcDogAgeBreed">
        <option value="golden">${ja?"ゴールデン・レトリーバー（平均寿命10.7歳）":"Golden Retriever (avg lifespan 10.7 y)"}</option>
        <option value="toy_poodle">${ja?"トイプードル（平均寿命約15歳）":"Toy Poodle (avg lifespan ≈15 y)"}</option>
        <option value="custom_small">${ja?"その他: 小型犬タイプ（寿命を入力）":"Other: small-breed type (enter lifespan)"}</option>
        <option value="custom_large">${ja?"その他: 大型犬タイプ（寿命を入力）":"Other: large-breed type (enter lifespan)"}</option>
      </select>`)}
      <div class="calc-row" id="calcDogAgeLifespanRow" hidden><label>${ja?"平均寿命":"Average lifespan"}</label>${num("calcDogAgeLifespan",ja?"例: 13":"e.g. 13","0.1")}<span class="calc-unit">${ja?"歳":"y"}</span></div>
      ${row(ja?"犬の年齢":"Dog's age",num("calcDogAgeYears",ja?"6か月=0.5":"6 mo = 0.5","0.1")+`<span class="calc-unit">${ja?"歳":"y"}</span>`)}
      <div class="calc-result" id="calcDogAgeResult" aria-live="polite"></div>
      <details class="calc-dogage-details"><summary>${ja?"換算表を表示":"Show full conversion table"}</summary><div id="calcDogAgeTable"></div></details>
      <div class="calc-note">${ja?"発達の節目（永久歯列・性成熟・骨格成熟）と寿命の節目（シニア入り=推定寿命の最後の25%: AAHA 2019、平均寿命=ヒト84歳: 厚労省簡易生命表）を結んだ試算で、検証済みの換算式ではありません。平均寿命はアニコム「家庭どうぶつ白書2023」（ゴールデン10.7歳・トイプードル15.3歳）。小型犬は成長期が早く成犬期以降は緩やか、大型犬はその逆です（Kraus 2013 Am Nat; Inoue 2018 J Vet Med Sci）。エピジェネティック老化研究（Mariner 2026 Science; Wang 2020 Cell Systems; Horvath 2022 PNAS）は方向性の裏づけで、雄は雌よりやや老化が速いと報告されています — 本表は雌雄共通の目安です。1歳時点のヒト年齢には12〜20歳程度の幅があり、個体差（体重・体型・飼育環境）で前後します。":"An estimate linking developmental milestones (permanent dentition, sexual/skeletal maturity) to lifespan milestones (senior onset = last 25% of expected lifespan, AAHA 2019; average lifespan mapped to human 84 y, MHLW life tables) — not a validated conversion formula. Lifespans from the Anicom 2023 white paper (Golden 10.7 y, Toy Poodle 15.3 y). Small breeds mature faster then age more slowly; large breeds the reverse (Kraus 2013 Am Nat; Inoue 2018 J Vet Med Sci). Epigenetic-aging studies (Mariner 2026 Science; Wang 2020 Cell Systems; Horvath 2022 PNAS) support the direction — males age slightly faster; this is a unisex guide. The human equivalent at 1 y spans roughly 12-20 y and varies with weight, build and husbandry."}</div>
    </div>
    <div class="calc-disclaimer">${ja?"⚠ 計算結果は入力値に依存します。投与前に必ず用量・濃度・計算を再確認してください。本ツールは獣医師の臨床判断を代替しません。":"⚠ Results depend on your inputs. Always re-verify dose, concentration and arithmetic before administration. This tool does not replace clinical judgement."}</div>`;
  body.dataset.rendered=currentLang;
  const w=document.getElementById("calcWeight");
  if(w&&savedW&&!isNaN(parseFloat(savedW)))w.value=savedW;
  // 退避した値を復元（係数selectは動物種依存の選択肢を再構築してから復元する）
  Object.entries(prevVals).forEach(([id,v])=>{const el=document.getElementById(id);if(el)el.value=v;});
  _calcPopulateEnergyFactors();
  if(prevVals.calcEnergyFactor){const ef=document.getElementById("calcEnergyFactor");if(ef)ef.value=prevVals.calcEnergyFactor;}
  _calcPopulateConvDir();
  if(prevVals.calcConvDir){const cd=document.getElementById("calcConvDir");if(cd)cd.value=prevVals.calcConvDir;}
  const fsSel=document.getElementById("calcFluidSpecies");
  if(fsSel&&fsSel.value==="other"){const r=document.getElementById("calcFluidCustomRow");if(r)r.hidden=false;}
  const daSel=document.getElementById("calcDogAgeBreed");
  if(daSel&&daSel.value.indexOf("custom")===0){const r=document.getElementById("calcDogAgeLifespanRow");if(r)r.hidden=false;}
  if(prevTab)_calcSwitchTab(prevTab,true);
  if(!body.dataset.wired){
    body.dataset.wired="1";
    body.addEventListener("click",e=>{
      const tab=e.target.closest(".calc-tab-btn");
      if(tab){_calcSwitchTab(tab.dataset.calcTab);return;}
      const choco=e.target.closest(".calc-choco-disease");
      if(choco){trackEvent("disease_from_calculator",{disease:"Chocolate Toxicosis"});openDiseaseAcrossSpecies("Chocolate Toxicosis","dog");return;}
    });
    body.addEventListener("input",e=>{
      if(e.target.id==="calcWeight"){
        try{const v=e.target.value.trim();if(v&&!isNaN(parseFloat(v)))lsSet("vetdict-drug-weight",v);}catch(_){/* private mode */}
      }
      _calcRecomputeAll();
    });
    body.addEventListener("change",e=>{
      if(e.target.id==="calcEnergySpecies")_calcPopulateEnergyFactors();
      if(e.target.id==="calcFluidSpecies"){const r=document.getElementById("calcFluidCustomRow");if(r)r.hidden=e.target.value!=="other";}
      if(e.target.id==="calcDogAgeBreed"){const r=document.getElementById("calcDogAgeLifespanRow");if(r)r.hidden=e.target.value.indexOf("custom")!==0;}
      if(e.target.id==="calcConvKey")_calcPopulateConvDir();
      _calcRecomputeAll();
    });
  }
  _calcRecomputeAll();
}

function _calcSwitchTab(tabId,silent){
  const body=document.getElementById("calcBody");
  if(!body)return;
  body.querySelectorAll(".calc-tab-btn").forEach(b=>{const on=b.dataset.calcTab===tabId;b.classList.toggle("active",on);b.setAttribute("aria-selected",on);});
  body.querySelectorAll(".calc-panel").forEach(p=>{p.hidden=p.dataset.calcPanel!==tabId;});
  if(!silent)trackEvent("calculator_tab",{tab:tabId});
}

function _calcPopulateEnergyFactors(){
  const sel=document.getElementById("calcEnergyFactor");
  const spSel=document.getElementById("calcEnergySpecies");
  if(!sel||!spSel)return;
  const ja=currentLang==="ja";
  /* WSAVA Global Nutrition Guidelines 2011 の代表係数。減量オプションは "_wl" マーカー付き —
     BCS入力があれば減量計算を推定理想体重基準に切り替える（parseFloat は接尾辞を無視する） */
  const F=spSel.value==="cat"
    ?[["1.2",ja?"避妊去勢済み成猫 ×1.2":"Neutered adult ×1.2"],["1.4",ja?"未避妊去勢の成猫 ×1.4":"Intact adult ×1.4"],["0.8_wl",ja?"減量 ×0.8":"Weight loss ×0.8"],["2.5",ja?"成長期 ×2.5":"Growth ×2.5"],["1.0",ja?"入院・重症 ×1.0（RER）":"Hospitalised ×1.0 (RER)"]]
    :[["1.6",ja?"避妊去勢済み成犬 ×1.6":"Neutered adult ×1.6"],["1.8",ja?"未避妊去勢の成犬 ×1.8":"Intact adult ×1.8"],["1.0_wl",ja?"減量 ×1.0（RER）":"Weight loss ×1.0 (RER)"],["2.5",ja?"成長期 ×2.5":"Growth ×2.5"],["1.0_h",ja?"入院・重症 ×1.0（RER）":"Hospitalised ×1.0 (RER)"]];
  sel.innerHTML=F.map(([v,l])=>`<option value="${v}">${l}</option>`).join("");
}

/* 単位換算の定義（key, ラベル, 従来単位, SI単位）。renderCalculators と
   _calcRecomputeAll の両方から参照するためラベルは呼び出し時の currentLang で解決 */
function _calcConvDefs(){
  const ja=currentLang==="ja";
  return[
    ["glucose",ja?"血糖 Glucose":"Glucose","mg/dL","mmol/L"],
    ["creatinine",ja?"クレアチニン":"Creatinine","mg/dL","µmol/L"],
    ["bun",ja?"BUN（尿素窒素）":"BUN (urea)","mg/dL","mmol/L"],
    ["calcium",ja?"カルシウム Ca":"Calcium","mg/dL","mmol/L"],
    ["phosphorus",ja?"リン P":"Phosphorus","mg/dL","mmol/L"],
    ["bilirubin",ja?"総ビリルビン":"Total bilirubin","mg/dL","µmol/L"],
    ["t4","T4","µg/dL","nmol/L"],
    ["cortisol",ja?"コルチゾール":"Cortisol","µg/dL","nmol/L"],
    ["weight_lb",ja?"体重（lb ↔ kg）":"Weight (lb ↔ kg)","lb","kg"],
    ["temp",ja?"体温（°F ↔ °C）":"Temperature (°F ↔ °C)","°F","°C"],
  ];
}

function _calcPopulateConvDir(){
  const dirSel=document.getElementById("calcConvDir");
  const keySel=document.getElementById("calcConvKey");
  if(!dirSel||!keySel)return;
  const def=_calcConvDefs().find(c=>c[0]===keySel.value)||_calcConvDefs()[0];
  dirSel.innerHTML=`<option value="toSI">${def[2]} → ${def[3]}</option><option value="toConv">${def[3]} → ${def[2]}</option>`;
}

function _calcRecomputeAll(){
  const ja=currentLang==="ja";
  const bw=_calcSharedWeight();
  const needW=ja?"体重を入力してください":"Enter body weight";
  // 用量
  const doseRes=document.getElementById("calcDoseResult");
  if(doseRes){
    const lo=_calcNum("calcDoseMin"),hiRaw=_calcNum("calcDoseMax");
    const unit=(document.getElementById("calcDoseUnit")||{}).value||"mg";
    const conc=_calcNum("calcDoseConc"),tab=_calcNum("calcDoseTab");
    if(!bw||lo===null){doseRes.textContent=bw?(ja?"用量を入力してください":"Enter a dose"):needW;}
    else{
      // 上限<下限のタイプ途中入力では逆転レンジ（例 5–2 mg）を表示しない
      const hi=hiRaw===null?lo:Math.max(hiRaw,lo);
      const mgLo=VD_CALC.doseMg(lo,bw);
      const mgHi=VD_CALC.doseMg(hi,bw);
      const u=unit==="ug"?"µg":"mg";
      const rng=(a,b,dec)=>a===b?_calcFmt(a,dec):`${_calcFmt(a,dec)}–${_calcFmt(b,dec)}`;
      let html=`<strong>${rng(mgLo,mgHi,unit==="ug"?0:2)} ${u}</strong> / ${ja?"回":"dose"} (${bw} kg)`;
      if(conc){
        const mgLo2=unit==="ug"?mgLo/1000:mgLo,mgHi2=unit==="ug"?mgHi/1000:mgHi;
        html+=`<br/>${ja?"液剤":"Liquid"}: <strong>${rng(VD_CALC.doseVolumeMl(mgLo2,conc),VD_CALC.doseVolumeMl(mgHi2,conc),2)} mL</strong> (${conc} mg/mL)`;
      }
      if(tab&&unit==="mg")html+=`<br/>${ja?"錠剤":"Tablets"}: <strong>${(mgLo/tab).toFixed(2)}–${(mgHi/tab).toFixed(2)} ${ja?"錠":"tab"}</strong> (${tab} mg/${ja?"錠":"tab"})`;
      doseRes.innerHTML=html;
    }
  }
  // CRI
  const criRes=document.getElementById("calcCriResult");
  if(criRes){
    const dose=_calcNum("calcCriDose"),conc=_calcNum("calcCriConc");
    const unit=(document.getElementById("calcCriUnit")||{}).value||"ug_kg_min";
    if(!bw||dose===null){criRes.textContent=bw?(ja?"用量を入力してください":"Enter a dose"):needW;}
    else{
      const mgHr=VD_CALC.criMgPerHr(dose,unit,bw);
      let html=`${_calcFmt(mgHr,3)} mg/hr`;
      if(conc){const ml=VD_CALC.criMlPerHr(mgHr,conc);html+=` → <strong>${_calcFmt(ml,2)} mL/hr</strong>`;}
      else html+=`<br/><span class="calc-hint">${ja?"濃度を入力すると mL/hr を計算します":"Enter a concentration to get mL/hr"}</span>`;
      criRes.innerHTML=html;
    }
  }
  // 輸液
  const flRes=document.getElementById("calcFluidResult");
  if(flRes){
    const sp=(document.getElementById("calcFluidSpecies")||{}).value||"dog";
    const custom=_calcNum("calcFluidCustom");
    const dehy=_calcNum("calcFluidDehy")||0;
    const hours=_calcNum("calcFluidHours")||24;
    const loss=_calcNum("calcFluidLoss")||0;
    if(!bw){flRes.textContent=needW;}
    else if(sp==="other"&&!custom){flRes.textContent=ja?"維持量(mL/kg/日)を入力してください":"Enter maintenance (mL/kg/day)";}
    else{
      const maint=VD_CALC.fluidMaintenance(sp,bw,custom);
      const deficit=VD_CALC.fluidDeficit(bw,dehy);
      const defRate=hours>0?deficit/hours:0;
      const firstRate=maint/24+defRate+loss/24;
      let html=`${ja?"維持":"Maintenance"}: <strong>${_calcFmt(maint,0)} mL/${ja?"日":"day"}</strong> (${_calcFmt(maint/24,1)} mL/hr)`;
      if(dehy>0)html+=`<br/>${ja?"脱水欠乏":"Deficit"} (${dehy}%): <strong>${_calcFmt(deficit,0)} mL</strong> ÷ ${hours} hr = ${_calcFmt(defRate,1)} mL/hr`;
      if(loss>0)html+=`<br/>${ja?"継続損失":"Ongoing losses"}: ${_calcFmt(loss,0)} mL/${ja?"日":"day"}`;
      html+=`<br/>${ja?"開始レート合計":"Total initial rate"}: <strong>${_calcFmt(firstRate,1)} mL/hr</strong>`;
      flRes.innerHTML=html;
    }
  }
  // カロリー
  const enRes=document.getElementById("calcEnergyResult");
  if(enRes){
    if(!bw){enRes.textContent=needW;}
    else{
      const fv=(document.getElementById("calcEnergyFactor")||{}).value||"";
      const f=parseFloat(fv)||1;
      const bcs=parseFloat((document.getElementById("calcEnergyBcs")||{}).value)||null;
      const ideal=bcs?VD_CALC.idealWeight(bw,bcs):null;
      // 減量係数（_wl）でBCS>5なら推定理想体重基準で計算する（Laflamme 1997; WSAVA 2011）
      const useIdeal=fv.indexOf("_wl")>=0&&ideal!==null&&ideal<bw;
      const rer=VD_CALC.rer(useIdeal?ideal:bw);
      let html=`RER: <strong>${_calcFmt(rer,0)} kcal/${ja?"日":"day"}</strong>`;
      if(useIdeal)html+=` <span class="calc-hint">(${ja?"理想体重":"ideal wt"} ${_calcFmt(ideal,1)} kg ${ja?"基準":"basis"})</span>`;
      html+=`<br/>${ja?"目標(MER)":"Target (MER)"}: <strong>${_calcFmt(rer*f,0)} kcal/${ja?"日":"day"}</strong> (×${f})`;
      if(ideal!==null&&bcs>5)html+=`<br/>${ja?"推定理想体重":"Est. ideal weight"}: <strong>${_calcFmt(ideal,1)} kg</strong> <span class="calc-hint">(BCS ${bcs}/9${ja?"、超過分約"+Math.round((bw/ideal-1)*100)+"%":", ≈"+Math.round((bw/ideal-1)*100)+"% over"})</span>`;
      enRes.innerHTML=html;
    }
  }
  // チョコ中毒
  const chRes=document.getElementById("calcChocoResult");
  if(chRes){
    const type=(document.getElementById("calcChocoType")||{}).value||"milk";
    const g=_calcNum("calcChocoGrams");
    if(!bw||g===null){chRes.textContent=bw?(ja?"摂取量を入力してください":"Enter the amount ingested"):needW;}
    else{
      const mgkg=VD_CALC.chocoDoseMgPerKg(type,g,bw);
      const risk=VD_CALC.chocoRisk(mgkg);
      const LBL={
        low:ja?"低リスク域（<20 mg/kg — 経過観察。ただし個体差あり）":"Low (<20 mg/kg — monitor; individual variation exists)",
        gi:ja?"消化器徴候域（20-40 mg/kg — 嘔吐・下痢・興奮）":"GI signs (20-40 mg/kg — vomiting, diarrhea, agitation)",
        cardiac:ja?"心毒性域（40-60 mg/kg — 頻脈・不整脈。要受診）":"Cardiotoxic (40-60 mg/kg — tachycardia/arrhythmia. Seek care)",
        seizure:ja?"痙攣域（60+ mg/kg — 神経徴候。緊急対応）":"Seizure range (60+ mg/kg — neuro signs. Emergency)",
        lethal:ja?"致死可能域（100+ mg/kg — 直ちに救急対応）":"Potentially lethal (100+ mg/kg — immediate emergency care)",
      };
      chRes.innerHTML=`${ja?"テオブロミン":"Theobromine"}: <strong>${_calcFmt(VD_CALC.chocoTheobromine[type]*g,0)} mg</strong> = <strong>${_calcFmt(mgkg,1)} mg/kg</strong><br/><span class="calc-risk calc-risk-${risk}">${LBL[risk]}</span>`;
    }
  }
  // 輸血
  const trRes=document.getElementById("calcTransResult");
  if(trRes){
    const sp=(document.getElementById("calcTransSpecies")||{}).value||"dog";
    const cur=_calcNum("calcTransCur"),tgt=_calcNum("calcTransTgt");
    const donor=_calcNum("calcTransDonor")||40;
    if(!bw||cur===null||tgt===null){trRes.textContent=bw?(ja?"現在/目標PCVを入力してください":"Enter current/target PCV"):needW;}
    else if(tgt<=cur){trRes.textContent=ja?"目標PCVは現在値より大きくしてください":"Target PCV must exceed current PCV";}
    else{
      const ml=VD_CALC.transfusionMl(bw,sp,cur,tgt,donor);
      const rule=2*bw*(tgt-cur);
      trRes.innerHTML=`<strong>${_calcFmt(ml,0)} mL</strong> ${ja?"全血":"whole blood"} (${ja?"ドナーPCV":"donor PCV"} ${donor}%)<br/><span class="calc-hint">${ja?"目安則（2 mL/kgでPCV+1%）":"Rule of thumb (2 mL/kg per +1% PCV)"}: ${_calcFmt(rule,0)} mL</span>`;
    }
  }
  // BSA
  const bsRes=document.getElementById("calcBsaResult");
  if(bsRes){
    const sp=(document.getElementById("calcBsaSpecies")||{}).value||"dog";
    bsRes.innerHTML=bw?`BSA: <strong>${VD_CALC.bsa(bw,sp).toFixed(3)} m²</strong>`:needW;
  }
  // IRIS CKD ステージング（体重不要）
  const irRes=document.getElementById("calcIrisResult");
  if(irRes){
    const sp=(document.getElementById("calcIrisSpecies")||{}).value||"dog";
    const cu=(document.getElementById("calcIrisCreatUnit")||{}).value||"mgdl";
    let creat=_calcNum("calcIrisCreat");
    if(creat!==null&&cu==="umol")creat=creat/88.4;
    const sdma=_calcNum("calcIrisSdma");
    const upc=_calcNum("calcIrisUpc");
    const sbp=_calcNum("calcIrisSbp");
    if(creat===null&&sdma===null){irRes.textContent=ja?"クレアチニン（またはSDMA）を入力してください":"Enter creatinine (or SDMA)";}
    else{
      const cs=creat!==null?VD_CALC.irisCreatStage(sp,creat):null;
      const ss=sdma!==null?VD_CALC.irisSdmaStage(sp,sdma):null;
      const stage=Math.max(cs||0,ss||0);
      const parts=[];
      if(cs)parts.push(`${ja?"クレアチニン":"creatinine"}: ${cs}${cu==="umol"?` (${_calcFmt(creat,2)} mg/dL)`:""}`);
      if(ss)parts.push(`SDMA: ${ss}`);
      let html=`<strong>IRIS ${ja?"ステージ":"Stage"} ${stage}</strong> <span class="calc-hint">(${parts.join(" / ")})</span>`;
      if(cs&&ss&&cs!==ss)html+=`<br/><span class="calc-hint">${ja?"クレアチニンとSDMAのステージが乖離 — 筋肉量低下例ではSDMA側を考慮（IRIS 2023）":"Creatinine and SDMA stages differ — weight SDMA in patients with muscle loss (IRIS 2023)"}</span>`;
      if(upc!==null){
        const u=VD_CALC.irisUpcSubstage(sp,upc);
        const UL={NP:ja?"非蛋白尿":"non-proteinuric",BP:ja?"境界蛋白尿":"borderline proteinuric",P:ja?"蛋白尿":"proteinuric"};
        html+=`<br/>UPC ${upc}: <strong>${UL[u]}</strong>`;
      }
      if(sbp!==null){
        const b=VD_CALC.irisBpSubstage(sbp);
        const BL={normo:ja?"正常血圧（<140）":"normotensive (<140)",pre:ja?"前高血圧（140-159）":"prehypertensive (140-159)",hyper:ja?"高血圧（160-179）":"hypertensive (160-179)",severe:ja?"重度高血圧（≥180）— 標的臓器障害リスク":"severely hypertensive (≥180) — target-organ damage risk"};
        html+=`<br/>SBP ${sbp} mmHg: <strong>${BL[b]}</strong>`;
      }
      irRes.innerHTML=html;
    }
  }
  // MGCS（体重不要）
  const mgRes=document.getElementById("calcMgcsResult");
  if(mgRes){
    const mo=parseInt((document.getElementById("calcMgcsMotor")||{}).value,10);
    const br=parseInt((document.getElementById("calcMgcsBrainstem")||{}).value,10);
    const co=parseInt((document.getElementById("calcMgcsConsciousness")||{}).value,10);
    const total=VD_CALC.mgcsTotal(mo,br,co);
    if(total===null){mgRes.textContent=ja?"3項目すべてを選択してください":"Select all three categories";}
    else{
      const band=VD_CALC.mgcsBand(total);
      const BL={
        grave:ja?"3-8: 予後不良域（重篤 — 48時間生存確率が低い。集中治療と経時再評価を）":"3-8: grave (low 48-h survival probability — intensive care and serial reassessment)",
        guarded:ja?"9-14: 慎重（guarded — 経時的な再評価でトレンドを確認）":"9-14: guarded — reassess serially and follow the trend",
        good:ja?"15-18: 良好域（good — 継続モニタリング）":"15-18: good — continue monitoring",
      };
      const cls=band==="grave"?"lethal":band==="guarded"?"cardiac":"low";
      mgRes.innerHTML=`MGCS: <strong>${total} / 18</strong><br/><span class="calc-risk calc-risk-${cls}">${BL[band]}</span>`;
    }
  }
  // 単位換算（体重不要）
  const cvRes=document.getElementById("calcConvResult");
  if(cvRes){
    const key=(document.getElementById("calcConvKey")||{}).value||"glucose";
    const dir=(document.getElementById("calcConvDir")||{}).value||"toSI";
    const v=_calcNum("calcConvVal");
    const def=_calcConvDefs().find(c=>c[0]===key);
    if(v===null||!def){cvRes.textContent=ja?"値を入力してください":"Enter a value";}
    else{
      const toSI=dir==="toSI";
      const out=VD_CALC.convert(key,v,toSI);
      const dec=key==="temp"?1:(Math.abs(out)<1?3:(Math.abs(out)<10?2:1));
      cvRes.innerHTML=`${v} ${toSI?def[2]:def[3]} = <strong>${_calcFmt(out,dec)} ${toSI?def[3]:def[2]}</strong>`;
    }
  }
  // 犬年齢換算（体重不要）— 2026-10 第63弾
  const daRes=document.getElementById("calcDogAgeResult");
  if(daRes){
    const breed=(document.getElementById("calcDogAgeBreed")||{}).value||"golden";
    const p=VD_CALC.dogAgeProfile(breed,_calcNum("calcDogAgeLifespan"));
    const age=_calcNum("calcDogAgeYears");
    const tblDiv=document.getElementById("calcDogAgeTable");
    const STG={puppy:ja?"子犬期":"Puppy",junior:ja?"若齢成犬":"Junior adult",adult:ja?"成犬期":"Adult",mature:ja?"中高齢期":"Mature adult",senior:ja?"シニア期":"Senior",geriatric:ja?"長寿期":"Geriatric"};
    const small=breed==="toy_poodle"||breed==="custom_small";
    const geri=p?Math.ceil(p.lifespan-1e-9):0;
    // 原表の「節目」列（永久歯列・性成熟/骨格・シニア入り・平均寿命）
    const milestone=a=>{
      if(!p)return"";
      if(a===0.5)return ja?"永久歯列の完成":"Permanent dentition complete";
      if(a===1)return small?(ja?"性成熟・骨格成熟":"Sexual & skeletal maturity"):(ja?"初回発情前後・骨格は成長中":"Around first estrus; skeleton still growing");
      if(a===2)return small?(ja?"成熟期の入口":"Entering adulthood"):(ja?"骨格・性成熟の完了":"Skeletal & sexual maturation complete");
      if(a===p.senior)return ja?"シニア入り（寿命の残り25%）":"Senior onset (last 25% of lifespan)";
      if(a===geri)return p.lifespan===geri?(ja?"平均寿命":"Average lifespan"):(ja?`平均寿命（${p.lifespan}歳=84歳）`:`Average lifespan (${p.lifespan} y = human 84)`);
      return"";
    };
    if(!p){
      daRes.textContent=ja?"平均寿命（5〜25歳）を入力してください":"Enter an average lifespan (5-25 years)";
      if(tblDiv)tblDiv.innerHTML="";
    }else{
      if(age===null){daRes.textContent=ja?"犬の年齢を入力してください（6か月=0.5）":"Enter the dog's age (6 months = 0.5)";}
      else{
        const h=Math.round(VD_CALC.dogAgeHuman(age,p));
        const st=STG[VD_CALC.dogAgeStage(age,p)]||"";
        let html=`${ja?"ヒト年齢（試算）":"Human age (estimate)"}: <strong>${h}${ja?"歳":" y"}</strong>（${st}）`;
        const ms=milestone(age);
        if(ms)html+=`<br/><span class="calc-hint">${ms}</span>`;
        html+=`<br/><span class="calc-hint">${ja?`シニア入り ${p.senior}歳〜 ・ 平均寿命 ${p.lifespan}歳（ヒト84歳相当）`:`Senior from ${p.senior} y · avg lifespan ${p.lifespan} y (≈ human 84)`}</span>`;
        daRes.innerHTML=html;
      }
      if(tblDiv){
        // 6か月 + 1歳〜（ヒト年齢が100歳に達するまで — 原表と同じ打ち切り。上限25歳）
        const ages=[0.5];
        for(let a=1;a<=25;a++){ages.push(a);if(Math.round(VD_CALC.dogAgeHuman(a,p))>=100)break;}
        tblDiv.innerHTML=`<table class="calc-dogage-table"><thead><tr><th>${ja?"犬の年齢":"Dog age"}</th><th>${ja?"ヒト年齢（試算）":"Human (est.)"}</th><th>${ja?"ライフステージ":"Life stage"}</th><th>${ja?"節目":"Milestone"}</th></tr></thead><tbody>${ages.map(a=>{
          const hh=Math.round(VD_CALC.dogAgeHuman(a,p));
          const ss=STG[VD_CALC.dogAgeStage(a,p)]||"";
          const mm=milestone(a);
          return`<tr${mm?' class="calc-dogage-mark"':""}><td>${a===0.5?(ja?"6か月":"6 mo"):ja?`${a}歳`:`${a} y`}</td><td><strong>${hh}${ja?"歳":""}</strong></td><td>${ss}</td><td>${mm}</td></tr>`;
        }).join("")}</tbody></table>`;
      }
    }
  }
}

/* 薬品カード・救急タブ・外部からの導線。prefill は {doseMin, doseMax, unit,
   drugLabel, doseText} — parseDoseRange が一意に解析できた場合のみ数値が入る。 */
function openClinicalCalculators(prefill){
  _pushNavHistory(currentView,"drugs","");
  switchView("drugs");
  const details=document.getElementById("clinicalCalculators");
  if(details)details.open=true;
  renderCalculators();
  if(prefill&&prefill.tab)_calcSwitchTab(prefill.tab);
  else _calcSwitchTab("dose");
  if(prefill&&prefill.doseMin!==undefined&&prefill.doseMin!==null){
    const lo=document.getElementById("calcDoseMin"),hi=document.getElementById("calcDoseMax");
    const unitSel=document.getElementById("calcDoseUnit");
    if(lo)lo.value=prefill.doseMin;
    if(hi)hi.value=(prefill.doseMax!==undefined&&prefill.doseMax!==prefill.doseMin)?prefill.doseMax:"";
    if(unitSel&&prefill.unit)unitSel.value=prefill.unit==="µg"?"ug":"mg";
  }
  if(prefill&&prefill.criRate!==undefined&&prefill.criRate!==null){
    const cd=document.getElementById("calcCriDose"),cu=document.getElementById("calcCriUnit");
    if(cd)cd.value=prefill.criRate;
    if(cu&&prefill.criUnit)cu.value=prefill.criUnit;
  }
  const isCri=!!(prefill&&prefill.tab==="cri");
  const srcEcho=(el,show)=>{
    if(!el)return;
    if(show&&prefill&&prefill.doseText){
      const ja=currentLang==="ja";
      el.hidden=false;
      el.innerHTML=`${ja?"出典":"Source"}: <strong>${escapeHtml(prefill.drugLabel||"")}</strong> — ${escapeHtml(prefill.doseText)}<br/><span class="calc-hint">${ja?"※必ず原文の用量・経路・頻度を確認してください":"Always verify dose, route and frequency against the source text"}</span>`;
    }else{el.hidden=true;el.innerHTML="";}
  };
  srcEcho(document.getElementById("calcDoseRef"),!isCri);
  srcEcho(document.getElementById("calcCriRef"),isCri);
  _calcRecomputeAll();
  const p=details||document.getElementById("viewDrugs");
  if(p)scrollToAnchor(p);
}

/* One-tap add from a drug detail card into the interaction checker: appends
   the drug's display name to the input (dedup), opens the accordion, lands on
   it, and auto-runs once two or more drugs are queued. The backend resolves
   names (Japanese, brand, English) via resolve_drug_reference, so no ids are
   ever needed. */
function addDrugToInteractionChecker(name){
  if(!name)return;
  const input=document.getElementById("interactionDrugIds");
  const acc=document.querySelector("details.interaction-checker");
  if(!input)return;
  const parts=(input.value||"").split(/[,，、]+/).map(s=>s.trim()).filter(Boolean);
  if(!parts.some(p=>p.toLowerCase()===name.toLowerCase()))parts.push(name);
  input.value=parts.join(", ");
  if(acc)acc.open=true;
  const wrap=acc||input;
  scrollToAnchor(wrap);
  trackEvent("interaction_check_add",{drug:name,count:parts.length});
  if(parts.length>=2){runInteractionCheck();}
  else{
    const results=document.getElementById("interactionResults");
    if(results){
      const msg=currentLang==="ja"
        ?`「${escapeHtml(name)}」を追加しました。もう1剤を薬品リストから「相互作用チェックに追加」するか、入力欄に薬品名を足してください。`
        :`Added "${escapeHtml(name)}". Add one more drug from the list (or type another name) to run the check.`;
      results.innerHTML=`<div role="status" style="padding:10px 12px;background:var(--gray-100);border-radius:6px;color:var(--gray-700);font-size:.82rem">${msg}</div>`;
    }
  }
}

function runInteractionCheck(){
  const input=document.getElementById("interactionDrugIds");
  const speciesSel=document.getElementById("interactionSpecies");
  const results=document.getElementById("interactionResults");
  if(!input||!results)return;
  const raw=(input.value||"").trim();
  if(!raw){results.innerHTML="";return;}
  /* Send raw trimmed tokens — the backend resolves ids, Japanese names,
     brand names and English names (resolve_drug_reference). The old
     client-side lowercase/underscore mangling made every non-id input fail. */
  const drugIds=raw.split(/[,，、]+/).map(s=>s.trim()).filter(Boolean);
  if(drugIds.length<2){
    const msg=currentLang==="ja"?"⚠ 2つ以上の薬品名をカンマ区切りで入力してください。":"⚠ Please enter at least two drug names separated by commas.";
    results.innerHTML=`<div role="alert" style="padding:10px 12px;background:#fef3c7;border-left:4px solid #d97706;border-radius:6px;color:#92400e;font-size:.84rem">${msg}</div>`;
    return;
  }
  results.innerHTML=`<div role="status" aria-live="polite" style="padding:10px;color:var(--gray-500)">${currentLang==="ja"?"確認中...":"Checking..."}</div>`;
  fetchWithTimeout("/api/drugs/check-interactions",{
    method:"POST",
    headers:{"Content-Type":"application/json"},
    body:JSON.stringify({drug_ids:drugIds,species:speciesSel.value||""})
  }).then(r=>r.json()).then(data=>{
    renderInteractionResults(data,drugIds);
  }).catch(err=>{
    debugError("interaction check failed:",err);
    results.innerHTML=`<div role="alert" style="padding:10px;color:var(--red-700,#b91c1c)">${currentLang==="ja"?"通信エラー — 時間をおいて再度お試しください。":"Network error — please retry shortly."}</div>`;
  });
}

function renderInteractionResults(data,drugIds){
  const results=document.getElementById("interactionResults");
  if(!results)return;
  /* One-time delegated handler: #interactionResults sits outside #drugList's
     delegation, so the drug-name links here need their own routing
     (per-container dataset guard — same pattern as the DB list containers). */
  if(!results.dataset.handlersAttached){
    results.dataset.handlersAttached="1";
    results.addEventListener("click",function(e){
      const drugLink=e.target.closest(".drug-nav-link");
      if(drugLink){e.preventDefault();navigateToDrug(drugLink.dataset.drug);}
    });
  }
  const ix=data.interactions||[];
  const sw=data.species_specific_warnings||[];
  const unknown=data.unknown_drug_ids||[];
  const recognized=data.recognized_drug_ids||(drugIds||[]).filter(d=>!unknown.includes(d));
  let html="";
  // Show what each input resolved to (バイトリル→エンロフロキサシン etc.) so
  // brand-name inputs are transparently confirmed.
  const resolved=data.resolved||[];
  /* id→表示名/リンクの解決マップ。相互作用は常に入力薬品同士なので resolved が
     drug_a/drug_b の id を全てカバーする — 生の英語IDのまま表示せず、現在言語の
     名前で表示し、タップで薬品モノグラフへ移動できるようにする（dead-text解消）。 */
  const resolvedById={};
  resolved.forEach(r=>{if(r&&r.id)resolvedById[r.id]=r;});
  const drugRefLink=(id)=>{
    const r=resolvedById[id];
    const disp=r?(currentLang==="ja"?(r.name_ja||r.name||id):(r.name||id)):id;
    const base=String(disp).split(/[（(]/)[0].trim()||disp;
    const navName=r&&r.name?r.name:id;
    return `<a href="#drugs" class="drug-nav-link" data-drug="${escapeHtml(navName)}" style="color:inherit;text-decoration:underline;text-decoration-style:dotted;cursor:pointer" title="${currentLang==="ja"?"薬品詳細を見る":"View drug details"}">${escapeHtml(base)}</a>`;
  };
  if(resolved.length){
    const names=resolved.map(r=>{
      const disp=currentLang==="ja"?(r.name_ja||r.name||r.id):(r.name||r.id);
      const base=String(disp).split(/[（(]/)[0].trim();
      const link=r.id?drugRefLink(r.id):escapeHtml(base||r.input);
      return r.input&&base&&r.input.toLowerCase()!==base.toLowerCase()&&r.input.toLowerCase()!==String(disp).toLowerCase()
        ?`${escapeHtml(r.input)}→${link}`:link;
    });
    html+=`<div style="font-size:.78rem;color:var(--gray-600);margin-bottom:8px">${currentLang==="ja"?"認識":"Recognized"}: ${names.join(" / ")}</div>`;
  }
  // Surface unknown inputs so users know which name didn't match.
  if(unknown.length){
    const msg=currentLang==="ja"
      ?`薬品名が認識できませんでした: <strong>${unknown.map(escapeHtml).join(", ")}</strong><br/><span style="font-size:.78rem;opacity:.85">一般名・商品名・英語名のいずれでも入力できます（例: バイトリル, メロキシカム）。薬品リストの「相互作用チェックに追加」からワンタップでも追加できます。</span>`
      :`Unrecognized drug names: <strong>${unknown.map(escapeHtml).join(", ")}</strong><br/><span style="font-size:.78rem;opacity:.85">Generic, brand, or Japanese names all work (e.g. Baytril, meloxicam) — or tap "Add to interaction checker" on any drug card.</span>`;
    html+=`<div role="alert" style="padding:10px 12px;background:#fef3c7;border-left:4px solid #d97706;border-radius:6px;color:#92400e;font-size:.84rem;margin-bottom:8px">⚠ ${msg}</div>`;
  }
  if(ix.length===0&&sw.length===0){
    if(recognized.length===0&&unknown.length>0){
      // All inputs unknown — don't show the green "no interactions" message.
      results.innerHTML=html;
      return;
    }
    const okMsg=currentLang==="ja"?"既知の相互作用は検出されませんでした":"No known interactions detected";
    const drugLabel=currentLang==="ja"?"薬品":"drugs";
    html+=`<div role="status" style="padding:12px;background:var(--green-50,#f0fdf4);border-left:4px solid var(--green-600,#16a34a);border-radius:6px;color:var(--green-800,#166534);font-size:.86rem">✅ ${okMsg} (${recognized.length} ${drugLabel})</div>`;
    results.innerHTML=html;
    return;
  }
  const sevColor={contraindicated:{bg:"#fee2e2",border:"#dc2626",text:"#991b1b",label:currentLang==="ja"?"禁忌":"CONTRAINDICATED"},major:{bg:"#fef3c7",border:"#d97706",text:"#92400e",label:currentLang==="ja"?"重大":"MAJOR"},moderate:{bg:"#dbeafe",border:"#2563eb",text:"#1e40af",label:currentLang==="ja"?"中等度":"MODERATE"}};
  if(ix.length>0){
    html+=`<div style="font-weight:600;margin:8px 0;font-size:.84rem">${currentLang==="ja"?"薬品-薬品相互作用":"Drug-drug interactions"}: ${ix.length}</div>`;
    ix.forEach(i=>{
      const c=sevColor[i.severity]||sevColor.moderate;
      const effect=currentLang==="ja"?(i.effect_ja||i.effect_en||""):(i.effect_en||i.effect_ja||"");
      const mgmt=currentLang==="ja"?(i.management_ja||i.management_en||""):(i.management_en||i.management_ja||"");
      const mech=i.mechanism||"";
      html+=`<div style="padding:10px 12px;background:${c.bg};border-left:4px solid ${c.border};border-radius:6px;margin-bottom:8px;font-size:.84rem">
        <div style="display:flex;gap:8px;align-items:center;margin-bottom:6px;flex-wrap:wrap"><span style="font-weight:700;color:${c.text};font-size:.74rem;padding:2px 8px;background:${c.border};color:#fff;border-radius:4px">${c.label}</span><strong style="color:${c.text}">${drugRefLink(i.drug_a)} + ${drugRefLink(i.drug_b)}</strong></div>
        ${mech?`<div style="color:${c.text};font-size:.78rem;margin-bottom:4px">${currentLang==="ja"?"機序":"Mechanism"}: ${escapeHtml(mech)}</div>`:""}
        <div style="color:${c.text};margin-bottom:4px">${escapeHtml(effect)}</div>
        ${mgmt?`<div style="color:${c.text};font-size:.82rem"><strong>${currentLang==="ja"?"対応":"Management"}:</strong> ${escapeHtml(mgmt)}</div>`:""}
        ${i.ref?`<div style="color:${c.text};font-size:.74rem;margin-top:4px;opacity:.7">Ref: ${escapeHtml(i.ref)}</div>`:""}
      </div>`;
    });
  }
  if(sw.length>0){
    html+=`<div style="font-weight:600;margin:12px 0 8px;font-size:.84rem">${currentLang==="ja"?"動物種特異的警告":"Species-specific warnings"}: ${sw.length}</div>`;
    sw.forEach(i=>{
      const c=sevColor[i.severity]||sevColor.moderate;
      const effect=currentLang==="ja"?(i.effect_ja||i.effect_en||""):(i.effect_en||i.effect_ja||"");
      const mgmt=currentLang==="ja"?(i.management_ja||i.management_en||""):(i.management_en||i.management_ja||"");
      html+=`<div style="padding:10px 12px;background:${c.bg};border-left:4px solid ${c.border};border-radius:6px;margin-bottom:8px;font-size:.84rem">
        <div style="display:flex;gap:8px;align-items:center;margin-bottom:6px"><span style="font-weight:700;color:#fff;font-size:.74rem;padding:2px 8px;background:${c.border};border-radius:4px">${c.label}</span></div>
        <div style="color:${c.text};margin-bottom:4px">${escapeHtml(effect)}</div>
        ${mgmt?`<div style="color:${c.text};font-size:.82rem"><strong>${currentLang==="ja"?"対応":"Management"}:</strong> ${escapeHtml(mgmt)}</div>`:""}
      </div>`;
    });
  }
  results.innerHTML=html;
}

function parseDoseRange(doseText){
  /* /kg の直後にスラッシュが続く表記（mg/kg/hr・mg/kg/day・mg/kg/min の CRI/日量、
     mg/kg/dose 等）は「1回量」ではないため (?!\s*\/) で除外する — 除外により
     同一テキスト内の後続の真の1回量（例「…CRI; bolus 2 mg/kg」）には引き続き一致する。
     退化パース（桁区切りカンマ等で min=0）や逆転レンジは null（ボタン非表示）。 */
  const pick=(min,max,unit)=>(min>0&&max>=min)?{min,max,unit}:null;
  let m=doseText.match(/([\d.]+)\s*[-–~～]\s*([\d.]+)\s*mg\/kg(?!\s*\/)/i);
  if(m)return pick(parseFloat(m[1]),parseFloat(m[2]),"mg");
  m=doseText.match(/([\d.]+)\s*mg\/kg(?!\s*\/)/i);
  if(m)return pick(parseFloat(m[1]),parseFloat(m[1]),"mg");
  m=doseText.match(/([\d.]+)\s*[-–~～]\s*([\d.]+)\s*[μµu]g\/kg(?!\s*\/)/i);
  if(m)return pick(parseFloat(m[1]),parseFloat(m[2]),"µg");
  m=doseText.match(/([\d.]+)\s*[μµu]g\/kg(?!\s*\/)/i);
  if(m)return pick(parseFloat(m[1]),parseFloat(m[1]),"µg");
  return null;
}

function parseCriRate(doseText){
  /* CRI/持続・日量表記（mg|µg /kg/ min|hr|day）を計算機CRIタブの単位に
     マップする — parseDoseRange が「1回量ではない」として意図的に除外する
     表記の受け皿。範囲は下限をプリフィル（CRIは低用量から滴定開始が原則。
     全文は出典エコーに表示され、上限は術者が確認して調整する）。 */
  const txt=doseText||"";
  /* 経皮パッチ（フェンタニル 2-4 µg/kg/hr 等）はポンプ流量計算の対象外 */
  if(/patch|パッチ|貼付|transdermal/i.test(txt))return null;
  const m=txt.match(/([\d.]+)(?:\s*[-–~～]\s*([\d.]+))?\s*(mg|mcg|[μµu]g)\s*\/\s*kg\s*\/\s*(min|hr|h|day|日|時間|時|分)/i);
  if(!m)return null;
  const lo=parseFloat(m[1]);
  const hi=m[2]?parseFloat(m[2]):lo;
  if(!(lo>0&&hi>=lo))return null;
  const isMg=m[3].toLowerCase()==="mg";
  const per=m[4].toLowerCase();
  const perMin=per==="min"||per==="分";
  const perHr=per==="hr"||per==="h"||per==="時間"||per==="時";
  const perDay=per==="day"||per==="日";
  if(!isMg&&perMin)return{lo,hi,unit:"ug_kg_min"};
  if(!isMg&&perHr)return{lo,hi,unit:"ug_kg_hr"};
  if(isMg&&perHr)return{lo,hi,unit:"mg_kg_hr"};
  /* mg/kg/day は経口分割の日量表記が大半 — CRI 明記時のみポンプ計算を提案 */
  if(isMg&&perDay&&/CRI/i.test(txt))return{lo,hi,unit:"mg_kg_day"};
  return null;
}

function normalizeDrugSearchText(s){
  // NFKC（全角英数・半角カナの正規化）+ 小文字化 + ひらがな→カタカナ。
  // 「ばいとりる」「ﾊﾞｲﾄﾘﾙ」「ＢＡＹＴＲＩＬ」でも「バイトリル」に一致させる。
  return (s||"").normalize("NFKC").toLowerCase().replace(/[ぁ-ゖ]/g,ch=>String.fromCharCode(ch.charCodeAt(0)+0x60));
}
function _drugMatchesSearch(d,q){
  // 一致した場合、どのフィールドで一致したかを返す（brand一致は結果カードに表示する）
  if(normalizeDrugSearchText(d.name).includes(q)||normalizeDrugSearchText(d.name_ja).includes(q)||normalizeDrugSearchText(d.category_ja).includes(q))return{hit:"name"};
  const aliases=(d.search_aliases||[]).concat(d.aliases||[]);
  for(const a of aliases){if(normalizeDrugSearchText(a).includes(q))return{hit:"alias",alias:a};}
  return null;
}
function renderDrugList(){
  const list=document.getElementById("drugList");
  if(!list)return;
  if(!drugsLoaded){
    /* 辞書未着（初回ロード中/ロード失敗後）に検索入力で呼ばれても、スケルトンや
       エラー+再試行UIを「該当する薬品がありません」で上書きしない。ロード失敗後は
       入力そのものが再読込のトリガーになる（in-flight中は loadDrugDictionary が no-op）。 */
    if(!_drugLoadInFlight)loadDrugDictionary();
    return;
  }
  const searchEl=document.getElementById("drugSearch");
  const catEl=document.getElementById("drugCategoryFilter");
  const spEl=document.getElementById("drugSpeciesFilter");
  const search=normalizeDrugSearchText(searchEl&&searchEl.value||"");
  const cat=catEl?catEl.value:"";
  const species=spEl?spEl.value:"";
  const wCalc=document.getElementById("drugWeightCalc");
  if(wCalc)wCalc.style.display=species?"flex":"none";
  let filtered=allDrugs;
  if(cat)filtered=filtered.filter(d=>d.category===cat);
  if(species)filtered=filtered.filter(d=>d.species_info&&d.species_info[species]);
  const aliasHits={};
  if(search)filtered=filtered.filter(d=>{
    const m=_drugMatchesSearch(d,search);
    if(m&&m.hit==="alias")aliasHits[d.id]=m.alias;
    return!!m;
  });
  const countEl=document.getElementById("drugCount");
  if(countEl)countEl.textContent=t("diseaseCount").replace("%filtered%",filtered.length).replace("%total%",allDrugs.length);
  if(filtered.length===0){
    // 0件時: フィルタが原因なら「フィルタ解除で N 件」ボタンを提示し、
    // 本当に0件なら 一般名/商品名/英語名 の検索ヒントを表示する
    let extra=`<div style="margin-top:8px;font-size:.85rem;color:var(--gray-500)">${t("drugNoMatchHint")}</div>`;
    if(search&&(cat||species)){
      const unfiltered=allDrugs.filter(d=>_drugMatchesSearch(d,search)).length;
      if(unfiltered>0)extra=`<div style="margin-top:10px"><button type="button" id="drugClearFiltersBtn" class="guided-action-btn">${t("drugClearFilters").replace("%n%",unfiltered)}</button></div>`;
    }
    list.innerHTML=`<div style="padding:20px;text-align:center;color:var(--gray-500)">${t("noDrugMatch")}${extra}</div>`;
    const clearBtn=document.getElementById("drugClearFiltersBtn");
    if(clearBtn)clearBtn.addEventListener("click",()=>{
      if(catEl)catEl.value="";
      if(spEl)spEl.value="";
      renderDrugList();
    });
    return;
  }
  /* Sponsor (ECVN supplement) entries sort to the BOTTOM: opening the drug
     dictionary must show clinical drugs first — surfacing supplements at the
     top read as ads and undermined trust (clinician feedback 2026-08). They
     remain fully searchable and category-filterable. */
  filtered=[...filtered].sort((a,b)=>(a.sponsor?1:0)-(b.sponsor?1:0));
  list.innerHTML=filtered.map(d=>{
    const speciesFilter=document.getElementById("drugSpeciesFilter").value;
    let dosageHtml="";
    if(speciesFilter&&d.species_info&&d.species_info[speciesFilter]){
      const si=d.species_info[speciesFilter];
      const safeLabel=si.safe?`<span class="drug-safe-label">\u2713 ${t("safe")}</span>`:`<span class="drug-unsafe-label">\u2717 ${t("contraindicated")}</span>`;
      const doseText=currentLang==="ja"?(si.dosage_ja||si.dosage||"N/A"):(si.dosage||si.dosage_ja||"N/A");
      const noteText=currentLang==="ja"?(si.notes_ja||si.notes||""):(si.notes||si.notes_ja||"");
      const wt=parseFloat((document.getElementById("drugWeight")||{}).value)||0;
      const parsed=parseDoseRange(si.dosage||si.dosage_ja||"");
      let calcHtml="";
      if(wt>0&&parsed){
        const lo=(parsed.min*wt).toFixed(parsed.unit==="µg"?0:1);
        const hi=(parsed.max*wt).toFixed(parsed.unit==="µg"?0:1);
        calcHtml=lo===hi
          ?`<div class="drug-calc-dose">${currentLang==="ja"?"計算投与量":"Calculated"}: ${lo} ${parsed.unit} (${wt}kg)</div>`
          :`<div class="drug-calc-dose">${currentLang==="ja"?"計算投与量":"Calculated"}: ${lo}–${hi} ${parsed.unit} (${wt}kg)</div>`;
      }
      /* 用量が一意に解析できた行のみ計算機プリフィルボタンを表示（誤解析ゼロ設計 —
         出典テキストは計算機側にも常時表示され、必ず原文確認を促す） */
      const criParsed=(!parsed&&si.safe)?parseCriRate(si.dosage||si.dosage_ja||""):null;
      const calcBtn=(parsed&&si.safe)?`<button type="button" class="drug-calc-open" data-dose-min="${parsed.min}" data-dose-max="${parsed.max}" data-dose-unit="${parsed.unit}" data-drug-label="${escapeHtml(currentLang==="ja"?(d.name_ja||d.name):(d.name||d.name_ja))}" data-dose-text="${escapeHtml(doseText.slice(0,160))}">\u{1F9EE} ${currentLang==="ja"?"計算機で開く":"Open in calculator"}</button>`
        :(criParsed?`<button type="button" class="drug-cri-open" data-cri-lo="${criParsed.lo}" data-cri-unit="${criParsed.unit}" data-drug-label="${escapeHtml(currentLang==="ja"?(d.name_ja||d.name):(d.name||d.name_ja))}" data-dose-text="${escapeHtml(doseText.slice(0,160))}">\u{1F9EE} ${currentLang==="ja"?"CRI計算機で開く":"Open in CRI calculator"}</button>`:"");
      dosageHtml=`<div class="drug-dosage-box ${si.safe?"drug-safe":"drug-unsafe"}">${safeLabel} | ${t("dosageLabel")}${escapeHtml(doseText)}${calcHtml}${calcBtn}<br/><span class="drug-dosage-note">${escapeHtml(noteText)}</span></div>`;
    }
    const catLabel=drugCategories[d.category]?(currentLang==="ja"?(drugCategories[d.category].ja||drugCategories[d.category].en):(drugCategories[d.category].en||drugCategories[d.category].ja)):(currentLang==="ja"?(d.category_ja||d.category):(d.category||d.category_ja));
    const sponsorBadge=d.sponsor?'<span class="sponsor-badge-tag">Sponsor</span>':"";
    const sponsorLink=d.sponsor?`<div class="drug-sponsor-link"><strong class="drug-sponsor-name">${escapeHtml(d.sponsor_name||"Equine & Canine Vet Nutrition")}</strong><br/><span class="drug-sponsor-vet">${t("sponsorVetLabel")}</span><br/><a href="${sanitizeUrl(d.sponsor_url||d.sponsor_url_dog||'https://www.caninevet.jp/')}" target="_blank" class="drug-sponsor-url">${t("productDetails")}</a></div>`:"";
    const dName=highlightMatch(d.name||"",search);
    const dNameJa=highlightMatch(d.name_ja||"",search);
    const brandHit=aliasHits[d.id]?`<span class="drug-brand-hit">${t("drugBrandHit")}: ${escapeHtml(aliasHits[d.id])}</span>`:"";
    return`<div class="disease-db-item drug-item${d.sponsor?" drug-sponsored":""}" role="button" tabindex="0" aria-expanded="false" data-name="${escapeHtml(d.name||"")}" data-name-ja="${escapeHtml(d.name_ja||"")}">
      <div class="drug-head-row">
        <div class="d-name">${dName} <span class="d-name-ja">${dNameJa}</span>${brandHit}${sponsorBadge}</div>
        <span class="drug-category-tag">${escapeHtml(catLabel)}</span>
      </div>${dosageHtml}
      <div class="disease-detail">${sponsorLink}
        ${d.mechanism_ja||d.mechanism?`<dl><dt>${t("dtMechanism")}</dt><dd>${escapeHtml(currentLang==="ja"?(d.mechanism_ja||d.mechanism||""):(d.mechanism||d.mechanism_ja||""))}</dd></dl>`:""}
        ${(()=>{let se=currentLang==="ja"?(d.side_effects_ja||d.side_effects):(d.side_effects||d.side_effects_ja);se=toList(se);return se.length?`<dl><dt>${t("dtSideEffects")}</dt><dd>${se.map(s=>`<span class="drug-se-tag">${escapeHtml(s)}</span>`).join("")}</dd></dl>`:"";})()}
        <dl><dt data-jump="contra">${t("dtContraindications")}</dt><dd>${escapeHtml(currentLang==="ja"?(d.contraindications_ja||d.contraindications||""):(d.contraindications||d.contraindications_ja||""))}</dd></dl>
        ${d.routes_ja||d.routes?`<dl><dt>${t("dtRoutes")}</dt><dd>${escapeHtml(toList(currentLang==="ja"?(d.routes_ja||d.routes):(d.routes||d.routes_ja)).join(", "))}</dd></dl>`:""}
        ${d.formulations_ja||d.formulations?`<dl><dt>${t("dtFormulations")}</dt><dd>${escapeHtml(toList(currentLang==="ja"?(d.formulations_ja||d.formulations):(d.formulations||d.formulations_ja)).join(", "))}</dd></dl>`:""}
        ${d.drug_interactions&&d.drug_interactions.length?`<dl><dt data-jump="interactions">${t("dtInteractions")} <span style="font-size:.7rem;color:var(--gray-500);font-weight:400">(${d.drug_interactions.length})</span></dt><dd>${renderDrugInteractionsList(d.drug_interactions)}</dd></dl>`:""}
        <div class="drug-species-section"><strong class="drug-species-title" data-jump="dosage">${t("dtSpeciesInfo")}</strong>
          <div class="drug-species-grid">
            ${Object.entries(d.species_info||{}).map(([sp,info])=>{const spName=SPECIES.find(s=>s.id===sp);const label=spName?(currentLang==="ja"?spName.name:spName.nameEn):sp;const dose=currentLang==="ja"?(info.dosage_ja||info.dosage||""):(info.dosage||info.dosage_ja||"");const note=currentLang==="ja"?(info.notes_ja||info.notes||""):(info.notes||info.notes_ja||"");const highlight=currentSpecies===sp?"drug-species-highlight":"";const cardParsed=info.safe?parseDoseRange(info.dosage||info.dosage_ja||""):null;const cardCri=(!cardParsed&&info.safe)?parseCriRate(info.dosage||info.dosage_ja||""):null;const cardCalc=cardParsed?`<button type="button" class="drug-calc-open" data-dose-min="${cardParsed.min}" data-dose-max="${cardParsed.max}" data-dose-unit="${cardParsed.unit}" data-drug-label="${escapeHtml((currentLang==="ja"?(d.name_ja||d.name):(d.name||d.name_ja))+" ("+label+")")}" data-dose-text="${escapeHtml(dose.slice(0,160))}">\u{1F9EE}</button>`:(cardCri?`<button type="button" class="drug-cri-open" data-cri-lo="${cardCri.lo}" data-cri-unit="${cardCri.unit}" data-drug-label="${escapeHtml((currentLang==="ja"?(d.name_ja||d.name):(d.name||d.name_ja))+" ("+label+")")}" data-dose-text="${escapeHtml(dose.slice(0,160))}">\u{1F9EE}CRI</button>`:"");return`<div class="drug-species-card ${info.safe?"drug-safe":"drug-unsafe"} ${highlight}" data-sp="${escapeHtml(sp)}"><strong>${escapeHtml(label)}</strong>: ${info.safe?'\u2713':'\u2717'} ${escapeHtml(dose)} ${cardCalc}${note?'<br/><span class="drug-dosage-note">'+escapeHtml(note)+'</span>':''}</div>`;}).join("")}
          </div>
        </div>
        ${buildDrugDiseasesPlaceholder(d.id||"")}
        ${(()=>{const q=_anesQueryForDrug(d.name||"",d.name_ja||"");return q?`<button type="button" class="drug-anes-protocols-link" data-anes-query="${escapeHtml(q)}">\u{1F489} ${currentLang==="ja"?"この薬品を使う麻酔プロトコルを見る":"View anesthesia protocols using this drug"}</button>`:"";})()}
        <span class="drug-emergency-slot" data-drug-id="${escapeHtml(d.id||"")}" data-drug-name-en="${escapeHtml(d.name||"")}" data-drug-label="${escapeHtml(currentLang==="ja"?(d.name_ja||d.name||d.id):(d.name||d.id))}"></span>
        <button type="button" class="drug-interaction-add" data-drug-name="${escapeHtml(currentLang==="ja"?(d.name_ja||d.name||d.id):(d.name||d.id))}">⚠️ ${currentLang==="ja"?"相互作用チェックに追加":"Add to interaction checker"}</button>
        <button type="button" class="drug-interaction-add share-link-btn" data-kind="drug" data-a="${escapeHtml(d.id||"")}" data-title="${escapeHtml(currentLang==="ja"?(d.name_ja||d.name||d.id):(d.name||d.id))}">\u{1F517} ${currentLang==="ja"?"この薬品へのリンクを共有":"Share link to this drug"}</button>
      </div>
    </div>`;
  }).join("");
}

/* Reverse lookup: does this formulary drug appear in the anesthesia protocol
   tables? Anesthesia→drug navigation has existed since the ANES_AGENTS
   linkifier; this closes the loop drug→anesthesia so a clinician reading e.g.
   midazolam can jump straight to every protocol that uses it (the anesthesia
   search filter matches protocol drug tables). Abbreviation aliases are
   skipped — too short to trust as containment matches. */
function _anesQueryForDrug(name,nameJa){
  if(typeof ANES_AGENTS==="undefined")return "";
  const nl=(name||"").toLowerCase();
  for(const a of ANES_AGENTS){
    for(const en of (a.en||[])){if(en.length>=4&&nl.includes(en.toLowerCase()))return a.q;}
    for(const ja of (a.ja||[])){if(ja.length>=3&&(nameJa||"").includes(ja))return a.q;}
  }
  return "";
}

/* ===== Emergency Protocols (Vetlexicon-style quick reference) ===== */
let emergencyLoaded=false,emergencyData=null,emergencyCategories={},_emergencyDataPromise=null;

/* Memoized data-only fetch (mirrors ensureAnesthesiaContraRules). Used by the
   drug-detail → emergency reverse link so the "protocols using this drug"
   button only ever renders when at least one protocol actually links back
   (key_drugs[].link_name === drug id) — no dead ends. loadEmergencyProtocols
   still owns the tab UI and reuses whatever this cached. */
function ensureEmergencyData(){
  if(emergencyData&&emergencyData.length)return Promise.resolve(emergencyData);
  if(_emergencyDataPromise)return _emergencyDataPromise;
  _emergencyDataPromise=fetchWithTimeout("/api/emergency/protocols",{},30000).then(r=>r.json()).then(d=>{
    if(!emergencyData){emergencyData=d.protocols||[];emergencyCategories=d.categories||{};}
    return emergencyData;
  }).catch(err=>{_emergencyDataPromise=null;debugWarn("emergency prefetch failed:",err);return[];});
  return _emergencyDataPromise;
}

function loadEmergencyProtocols(){
  const list=document.getElementById("emergencyList");
  if(!list)return;
  list.innerHTML='<div style="padding:12px"><div class="skeleton skeleton-card"></div><div class="skeleton skeleton-card" style="height:70px"></div></div>';
  fetchWithTimeout("/api/emergency/protocols",{},30000).then(r=>r.json()).then(data=>{
    emergencyData=data.protocols||[];
    emergencyCategories=data.categories||{};
    emergencyLoaded=true;
    const catSel=document.getElementById("emergencyCategoryFilter");
    if(catSel){
      catSel.innerHTML=`<option value="">${t("allCategories")}</option>`;
      Object.entries(emergencyCategories).forEach(([k,v])=>{
        const name=currentLang==="ja"?(v.ja||v.en):(v.en||v.ja);
        catSel.insertAdjacentHTML("beforeend",`<option value="${escapeHtml(k)}">${escapeHtml(name)}</option>`);
      });
    }
    const spSel=document.getElementById("emergencySpeciesFilter");
    if(spSel&&spSel.options.length<=1){
      SPECIES.forEach(sp=>{
        const opt=document.createElement("option");
        opt.value=sp.id;
        opt.textContent=currentLang==="ja"?sp.name:sp.nameEn;
        spSel.appendChild(opt);
      });
    }
    renderEmergencyList();
    setupEmergencyListeners();
  }).catch(()=>{
    list.innerHTML=`<div style="padding:20px;text-align:center;color:var(--gray-500)">${t("loadFailed")}<br><button class="retry-emergency-btn" type="button" style="margin-top:10px;padding:8px 20px;background:var(--navy);color:var(--white);border:none;border-radius:6px;cursor:pointer;font-size:.84rem">${t("reload")}</button></div>`;
    const rb=list.querySelector(".retry-emergency-btn");
    if(rb)rb.addEventListener("click",()=>{emergencyLoaded=false;loadEmergencyProtocols();});
  });
}

function setupEmergencyListeners(){
  const list=document.getElementById("emergencyList");
  if(!list||list.dataset.emergencyListenersAttached)return;
  list.dataset.emergencyListenersAttached="1";
  /* 救急タブ→臨床計算機（CRI/輸液/チョコ中毒/輸血は救急現場で最頻の計算） */
  const calcLink=document.getElementById("emergencyCalcLink");
  if(calcLink&&!calcLink.dataset.wired){
    calcLink.dataset.wired="1";
    calcLink.addEventListener("click",()=>{trackEvent("calc_from_emergency",{});openClinicalCalculators({tab:"cri"});});
  }
  ["emergencySearch","emergencyCategoryFilter","emergencySpeciesFilter"].forEach(id=>{
    const el=document.getElementById(id);
    if(!el)return;
    if(el.tagName==="INPUT"){
      /* 検索入力: 位置は動かさない（キーボード表示中のページ移動を避ける）。
         手入力が始まったら薬品ピボットのidフィルタは解除（テキスト検索に戻す） */
      el.addEventListener("input",()=>{delete list.dataset.drugFilter;});
      el.addEventListener("input",debounce(renderEmergencyList,200));
    }else{
      /* フィルタ選択: 他タブ（薬品/麻酔/疾患DB）と同様、絞り込み結果の先頭へ再アンカー */
      el.addEventListener("change",()=>{renderEmergencyList();_revealFilteredList("emergencyList");});
    }
  });
}

function renderEmergencyList(){
  const list=document.getElementById("emergencyList");
  if(!list||!emergencyData)return;
  const search=(document.getElementById("emergencySearch")?.value||"").toLowerCase();
  const cat=document.getElementById("emergencyCategoryFilter")?.value||"";
  const species=document.getElementById("emergencySpeciesFilter")?.value||"";
  let filtered=emergencyData;
  if(cat)filtered=filtered.filter(p=>p.category===cat);
  if(species)filtered=filtered.filter(p=>(p.species||[]).includes(species));
  /* Drug pivot filter (drug detail → "emergency protocols using this drug"):
     exact key_drugs link_name match — precise, id-based, no text ambiguity.
     Cleared the moment the user types in the search box (see listener). */
  const drugFilter=list.dataset.drugFilter||"";
  if(drugFilter){
    filtered=filtered.filter(p=>(p.key_drugs||[]).some(kd=>kd.link_name===drugFilter));
  }else if(search){
    filtered=filtered.filter(p=>{
      /* Haystack includes key-drug rows so "アトロピン" / "epinephrine" find
         the protocols that dose them — previously drug-name searches on the
         highest-stakes tab returned zero. */
      const hay=[p.title_ja,p.title_en,...(p.trigger_signs_ja||[]),...(p.trigger_signs_en||[]),
        ...(p.key_drugs||[]).flatMap(kd=>[kd.name||"",kd.name_ja||"",kd.link_name||""])].join(" ").toLowerCase();
      return hay.includes(search);
    });
  }
  document.getElementById("emergencyCount").textContent=`${filtered.length} / ${emergencyData.length}`;
  if(filtered.length===0){list.innerHTML=`<div style="padding:20px;text-align:center;color:var(--gray-500)">${currentLang==="ja"?"該当するプロトコルがありません":"No matching protocols"}</div>`;return;}
  list.innerHTML=filtered.map(p=>renderEmergencyProtocol(p)).join("");
  /* Toggle/expand handlers are attached once at init via _attachDbItemHandlers
     (see the ["diseaseDbList","drugList","anesthesiaList","emergencyList"] loop),
     so an expanded protocol scrolls to a usable position, accordion-collapses
     siblings and gets a close button — identical to the other DB lists. */
}

function renderEmergencyProtocol(p){
  const title=currentLang==="ja"?p.title_ja:p.title_en;
  const triggers=currentLang==="ja"?p.trigger_signs_ja:p.trigger_signs_en;
  const catName=emergencyCategories[p.category]?(currentLang==="ja"?emergencyCategories[p.category].ja:emergencyCategories[p.category].en):p.category;
  const speciesText=(p.species||[]).map(sp=>{const s=SPECIES.find(x=>x.id===sp);return s?(currentLang==="ja"?s.name:s.nameEn):sp;}).join(", ");
  const triggerHtml=`<div style="margin:6px 0"><strong style="font-size:.78rem;color:#7f1d1d">${t("emergencyTriggerSigns")}:</strong> ${(triggers||[]).map(s=>`<span style="display:inline-block;padding:2px 8px;background:#fee2e2;color:#7f1d1d;border-radius:10px;font-size:.74rem;margin:2px 4px 2px 0">${escapeHtml(s)}</span>`).join("")}</div>`;
  const stepsHtml=(p.steps||[]).map(s=>{
    const text=currentLang==="ja"?s.ja:s.en;
    const phase=s.phase||"";
    return `<li style="margin:8px 0;padding:8px 12px;background:#fafafa;border-left:3px solid #0891b2;border-radius:4px"><div style="display:flex;justify-content:space-between;gap:8px;align-items:start;margin-bottom:4px"><strong style="font-size:.78rem;color:#0c4a6e">${s.order}. ${escapeHtml(phase)}</strong>${s.time_target?`<span style="font-size:.7rem;color:#64748b;white-space:nowrap">⏱ ${escapeHtml(currentLang==="ja"?s.time_target:(s.time_target_en||s.time_target))}</span>`:""}</div><div style="font-size:.84rem;color:#1e293b;line-height:1.5">${escapeHtml(text)}</div></li>`;
  }).join("");
  /* Key drugs: rows the server resolved to a formulary entry (link_name) become
     one-tap links to the full drug entry — the emergency view is where reaching
     complete dosing/contraindication detail matters most. Unresolved rows
     (blood products, tPA) stay plain text so no tap ever dead-ends. */
  const drugsHtml=(p.key_drugs||[]).map(d=>{
    const nm=currentLang==="ja"?(d.name_ja||d.name):d.name;
    const label=d.link_name
      ?`<a href="#drugs" class="emergency-drug-link drug-nav-link" data-drug="${escapeHtml(d.link_name)}" title="${currentLang==="ja"?"薬品詳細を見る":"View drug details"}"><strong>${escapeHtml(nm)}</strong></a>`
      :`<strong>${escapeHtml(nm)}</strong>`;
    return `<li style="margin:3px 0;font-size:.82rem">${label} — ${escapeHtml(d.dose)}</li>`;
  }).join("");
  const monitorHtml=(p.monitoring||[]).map(m=>`<span style="display:inline-block;padding:2px 8px;background:#dbeafe;color:#1e40af;border-radius:10px;font-size:.72rem;margin:2px 4px 2px 0">${escapeHtml(m)}</span>`).join("");
  return `<div class="disease-db-item" role="button" tabindex="0" aria-expanded="false" data-proto-id="${escapeHtml(p.id||"")}" style="border-left:5px solid #dc2626">
    <div style="display:flex;justify-content:space-between;gap:8px;align-items:start;flex-wrap:wrap">
      <div class="d-name" style="font-weight:700;color:#1e293b">${escapeHtml(title)}</div>
      <span style="background:#dc2626;color:#fff;padding:2px 10px;border-radius:12px;font-size:.7rem;font-weight:700;letter-spacing:.05em">${escapeHtml(catName)}</span>
    </div>
    <div style="font-size:.74rem;color:#64748b;margin-top:4px">🐾 ${escapeHtml(speciesText)}</div>
    ${triggerHtml}
    <div class="disease-detail">
      <div style="margin:10px 0" data-jump="emsteps"><strong style="font-size:.82rem;color:#0c4a6e">${t("emergencyStepsTitle")}</strong><ol style="margin:6px 0 0 0;padding:0;list-style:none">${stepsHtml}</ol></div>
      ${drugsHtml?`<div style="margin:10px 0" data-jump="emdrugs"><strong style="font-size:.82rem;color:#0c4a6e">💊 ${t("emergencyKeyDrugs")}</strong><ul style="margin:4px 0 0 20px;padding:0">${drugsHtml}</ul></div>`:""}
      ${monitorHtml?`<div style="margin:10px 0" data-jump="emmonitor"><strong style="font-size:.82rem;color:#0c4a6e">📊 ${t("emergencyMonitoring")}:</strong><div style="margin-top:4px">${monitorHtml}</div></div>`:""}
      ${(()=>{const de=_emergencyDiseaseFor(p.id);return de?`<button type="button" class="emergency-disease-link" data-disease="${escapeHtml(de[1])}" data-species="${escapeHtml(de[0])}">🔍 ${currentLang==="ja"?"この疾患の詳細を疾患DBで開く（鑑別チェックへも移動可）":"Open this condition in the disease DB (differential check available there)"}</button>`:"";})()}
      ${p.ref?`<div style="margin-top:10px;padding-top:8px;border-top:1px solid #e2e8f0;font-size:.72rem;color:#64748b"><em>Ref: ${escapeHtml(p.ref)}</em></div>`:""}
    </div>
  </div>`;
}

/* ===== Anesthesia Protocols ===== */
let anesthesiaLoaded=false,anesthesiaData=null,anesthesiaCategories={},anesthesiaAsaData=null,anesthesiaContraRules=null;
/* Contraindication rules power BOTH the anesthesia tab badges and the
   "anesthesia considerations" box in checker results. Historically they were
   fetched only when the anesthesia tab first opened, so checker-first users
   never saw the considerations box. Fetch-once helper usable from both paths. */
let _contraRulesPromise=null;
function ensureAnesthesiaContraRules(){
  if(anesthesiaContraRules&&anesthesiaContraRules.length)return Promise.resolve(anesthesiaContraRules);
  if(_contraRulesPromise)return _contraRulesPromise;
  _contraRulesPromise=fetchWithTimeout("/api/anesthesia/contraindications?all=true").then(r=>r.json()).then(d=>{anesthesiaContraRules=d.rules||[];return anesthesiaContraRules;}).catch(err=>{_contraRulesPromise=null;debugWarn("anesthesia/contraindications fetch failed:",err);return[];});
  return _contraRulesPromise;
}

function loadAnesthesiaProtocols(){
  const list=document.getElementById("anesthesiaList");
  list.innerHTML='<div style="padding:12px"><div class="skeleton skeleton-card"></div><div class="skeleton skeleton-card" style="height:70px"></div></div>';
  const sp=currentSpecies||"";
  const url=sp?"/api/anesthesia/protocols?species="+encodeURIComponent(sp):"/api/anesthesia/protocols";
  fetchWithTimeout(url).then(r=>r.json()).then(data=>{
    anesthesiaData=data;
    anesthesiaCategories=data.categories||{};
    anesthesiaLoaded=true;
    const catSel=document.getElementById("anesthesiaCategoryFilter");
    catSel.innerHTML=`<option value="">${t("allCategories")}</option>`;
    Object.entries(anesthesiaCategories).forEach(([k,v])=>{const name=currentLang==="ja"?(v.ja||v.en):(v.en||v.ja);catSel.insertAdjacentHTML("beforeend",`<option value="${escapeHtml(k)}">${escapeHtml(name)}</option>`);});
    renderAnesthesiaOverview(data);
    renderAnesthesiaList();
  }).catch(err=>{
    debugError("anesthesia/protocols load failed:",err);
    list.innerHTML=`<div role="alert" style="padding:20px;text-align:center;color:var(--gray-500)">${t("loadFailed")}<br><button type="button" class="retry-anesthesia-btn" style="margin-top:10px;padding:8px 20px;background:var(--navy);color:var(--white);border:none;border-radius:6px;cursor:pointer;font-size:.84rem">${t("reload")}</button></div>`;
    const rb=list.querySelector(".retry-anesthesia-btn");
    if(rb)rb.addEventListener("click",()=>{anesthesiaLoaded=false;loadAnesthesiaProtocols();});
  });
  if(!list.dataset.anesthesiaListenersAttached){
    list.dataset.anesthesiaListenersAttached="1";
    /* Fetch ASA classification */
    fetchWithTimeout("/api/anesthesia/categories").then(r=>r.json()).then(d=>{anesthesiaAsaData=d.asa_classification||null;}).catch(err=>{debugWarn("anesthesia/categories fetch failed:",err);});
    /* Fetch contraindication rules */
    ensureAnesthesiaContraRules();
    document.getElementById("anesthesiaSearch").addEventListener("input",debounce(renderAnesthesiaList,200));
    document.getElementById("anesthesiaCategoryFilter").addEventListener("change",()=>{renderAnesthesiaList();_revealFilteredList("anesthesiaList");});
    /* Weight-based dose calculator */
    const weightInput=document.getElementById("anesthesiaWeight");
    if(weightInput){
      weightInput.addEventListener("input",debounce(renderAnesthesiaList,300));
      document.getElementById("anesthesiaWeightClear").addEventListener("click",()=>{weightInput.value="";renderAnesthesiaList();});
    }
    /* Emergency protocol quick-access — toggles the emergency category filter */
    const emergBtn=document.getElementById("anesthesiaEmergencyBtn");
    if(emergBtn){
      emergBtn.setAttribute("aria-pressed","false");
      emergBtn.addEventListener("click",()=>{
        const catSel=document.getElementById("anesthesiaCategoryFilter");
        const isActive=emergBtn.classList.toggle("active");
        emergBtn.setAttribute("aria-pressed",isActive?"true":"false");
        if(isActive){catSel.value="emergency";} else {catSel.value="";}
        renderAnesthesiaList();
      });
    }
    /* ASA filter */
    const asaFilter=document.getElementById("anesthesiaAsaFilter");
    if(asaFilter)asaFilter.addEventListener("change",()=>{renderAnesthesiaList();_revealFilteredList("anesthesiaList");});
    /* Print checklist */
    const printBtn=document.getElementById("anesthesiaPrintBtn");
    if(printBtn)printBtn.addEventListener("click",printAnesthesiaChecklist);
  }
}

function reloadAnesthesiaForSpecies(){
  if(!anesthesiaLoaded)return;
  const sp=currentSpecies||"";
  const url=sp?"/api/anesthesia/protocols?species="+encodeURIComponent(sp):"/api/anesthesia/protocols";
  fetchWithTimeout(url).then(r=>r.json()).then(data=>{
    anesthesiaData=data;
    renderAnesthesiaOverview(data);
    renderAnesthesiaList();
  }).catch(err=>{debugWarn("anesthesia/protocols reload failed:",err);});
}

function renderAnesthesiaOverview(data){
  const ov=document.getElementById("anesthesiaOverview");
  const lb=document.getElementById("anesthesiaSpeciesLabel");
  if(!data||(!data.overview&&!data.species_name)){
    ov.style.display="block";
    ov.innerHTML=renderEmptyState("anesthesia");
    lb.textContent="";
    return;
  }
  if(data.species_name){
    const spName=currentLang==="ja"?(data.species_name.ja||data.species_name.en):(data.species_name.en||data.species_name.ja);
    lb.innerHTML=`<strong>${escapeHtml(spName)}</strong>`;
  }
  if(data.overview||data.fasting){
    const ovText=currentLang==="ja"?(data.overview?.ja||data.overview?.en||""):(data.overview?.en||data.overview?.ja||"");
    const fastText=currentLang==="ja"?(data.fasting?.ja||data.fasting?.en||""):(data.fasting?.en||data.fasting?.ja||"");
    ov.style.display="block";
    ov.innerHTML=`<div class="anesthesia-overview-text"><strong>${t("anesthesiaOverviewLabel")}:</strong> ${escapeHtml(ovText)}</div>`
      +(fastText?`<div class="anesthesia-fasting-text"><strong>${t("anesthesiaFastingLabel")}:</strong> ${escapeHtml(fastText)}</div>`:"");
  } else { ov.style.display="none"; }
}

/* Parse dose string like "0.2-0.4 mg/kg" and calculate for given weight */
function calcDoseForWeight(doseStr,weightKg){
  if(!doseStr||!weightKg||weightKg<=0)return null;
  /* Match patterns: "0.2 mg/kg", "0.2-0.4 mg/kg", "2-4 μg/kg", "0.5 mL/kg", "5-10 mg/kg IV" */
  const m=doseStr.match(/(\d+(?:\.\d+)?)\s*[-–~～]\s*(\d+(?:\.\d+)?)\s*(mg|μg|µg|mcg|mL|ml|IU|U)\s*\/\s*kg/i);
  const s=doseStr.match(/(\d+(?:\.\d+)?)\s*(mg|μg|µg|mcg|mL|ml|IU|U)\s*\/\s*kg/i);
  if(m){
    const lo=parseFloat(m[1])*weightKg;
    const hi=parseFloat(m[2])*weightKg;
    const unit=m[3].replace(/µg|mcg/i,"μg");
    return{lo:roundDose(lo),hi:roundDose(hi),unit:unit,isRange:true};
  }
  if(s){
    const val=parseFloat(s[1])*weightKg;
    const unit=s[2].replace(/µg|mcg/i,"μg");
    return{lo:roundDose(val),hi:null,unit:unit,isRange:false};
  }
  return null;
}
function roundDose(v){return v>=10?Math.round(v*10)/10:v>=1?Math.round(v*100)/100:Math.round(v*1000)/1000;}

/* Check contraindications for a drug against current species/breed */
function checkDrugContra(drugName){
  if(!anesthesiaContraRules||!drugName)return[];
  const dn=drugName.toLowerCase();
  const sp=(currentSpecies||"").toLowerCase();
  const breed=(document.getElementById("breedSelect")||{}).value||"";
  const tags=new Set();
  if(sp)tags.add(sp);
  if(breed)tags.add(breed.toLowerCase());
  /* Add common species aliases */
  const spMap={dog:"canine",cat:"feline",horse:"equine",rabbit:"rabbit",hamster:"hamster",ferret:"ferret"};
  if(spMap[sp])tags.add(spMap[sp]);
  return anesthesiaContraRules.filter(r=>{
    const drugMatch=r.drug_patterns.some(p=>dn.includes(p.toLowerCase()));
    if(!drugMatch)return false;
    return r.conditions.some(c=>tags.has(c.toLowerCase()));
  });
}

/* Anaesthesia drug → drug-dictionary link resolver.
   A protocol row's drug name is often a combination ("Acepromazine + Butorphanol"),
   carries a brand/formulation suffix ("Medetomidine (Domitor)", "Ketamine CRI") or
   is a protocol acronym ("MKM-OS", "Triple Drip"). Passing the whole descriptive
   string to the drug search finds nothing. Instead we wrap each *recognised base
   agent* in its own link whose search term is guaranteed to match a real formulary
   entry, and leave acronyms / fluids / routes as plain text. The base-agent set is
   static (self-contained, no dependency on the drug list being loaded yet) and is
   covered by a test that asserts every canonical term resolves to a real drug. */
const ANES_AGENTS=[
  // dexmedetomidine MUST precede medetomidine (longer alias wins, but keep order clear)
  {q:"デクスメデトミジン",en:["dexmedetomidine"],ja:["デクスメデトミジン","デクスドミトール"],abbr:["dex"]},
  {q:"メデトミジン",en:["medetomidine"],ja:["メデトミジン","ドミトール"],abbr:["med"]},
  {q:"デトミジン",en:["detomidine"],ja:["デトミジン","ドルモセダン"]},
  {q:"ロミフィジン",en:["romifidine"],ja:["ロミフィジン"]},
  {q:"キシラジン",en:["xylazine"],ja:["キシラジン"]},
  {q:"アセプロマジン",en:["acepromazine"],ja:["アセプロマジン"],abbr:["acp"]},
  {q:"ケタミン",en:["ketamine"],ja:["ケタミン"]},
  {q:"アルファキサロン",en:["alfaxalone"],ja:["アルファキサロン","アルファキサン"],abbr:["alf"]},
  {q:"プロポフォール",en:["propofol"],ja:["プロポフォール"]},
  {q:"チオペンタール",en:["thiopental"],ja:["チオペンタール"]},
  {q:"イソフルラン",en:["isoflurane"],ja:["イソフルラン"]},
  {q:"セボフルラン",en:["sevoflurane"],ja:["セボフルラン"]},
  {q:"ブトルファノール",en:["butorphanol"],ja:["ブトルファノール"],abbr:["btr"]},
  {q:"ブプレノルフィン",en:["buprenorphine"],ja:["ブプレノルフィン"]},
  {q:"メサドン",en:["methadone"],ja:["メサドン"]},
  {q:"ヒドロモルフォン",en:["hydromorphone"],ja:["ヒドロモルフォン"]},
  {q:"モルヒネ",en:["morphine"],ja:["モルヒネ"]},
  {q:"レミフェンタニル",en:["remifentanil"],ja:["レミフェンタニル"]},
  {q:"フェンタニル",en:["fentanyl"],ja:["フェンタニル"]},
  {q:"リドカイン",en:["lidocaine"],ja:["リドカイン"]},
  {q:"ブピバカイン",en:["bupivacaine"],ja:["ブピバカイン"]},
  {q:"メピバカイン",en:["mepivacaine"],ja:["メピバカイン"]},
  {q:"ミダゾラム",en:["midazolam"],ja:["ミダゾラム"],abbr:["mdz"]},
  {q:"ジアゼパム",en:["diazepam"],ja:["ジアゼパム"]},
  {q:"アチパメゾール",en:["atipamezole"],ja:["アティパメゾール","アチパメゾール","アンチセダン"]},
  {q:"フルマゼニル",en:["flumazenil"],ja:["フルマゼニル"]},
  {q:"ナロキソン",en:["naloxone"],ja:["ナロキソン"]},
  {q:"ヨヒンビン",en:["yohimbine"],ja:["ヨヒンビン"]},
  {q:"ネオスチグミン",en:["neostigmine"],ja:["ネオスチグミン"]},
  {q:"グリコピロレート",en:["glycopyrrolate"],ja:["グリコピロレート"]},
  {q:"アトロピン",en:["atropine"],ja:["アトロピン"]},
  {q:"グアイフェネシン",en:["guaifenesin","glyceryl guaiacolate"],ja:["グアイフェネシン","グリセリルグアヤコレート"],abbr:["gge"]},
  {q:"ガバペンチン",en:["gabapentin"],ja:["ガバペンチン"]},
  // Emergency/CPR agents (RECOVER protocols): previously rendered as dead text
  // in the emergency category, the highest-stakes place to need a dose fast.
  // NOTE: bare "アドレナリン" is NOT an alias — katakana matching has no word
  // boundary, so it would also linkify the tail of "ノルアドレナリン".
  {q:"エピネフリン",en:["epinephrine","adrenaline"],ja:["エピネフリン"]},
  {q:"ドキサプラム",en:["doxapram"],ja:["ドキサプラム"]},
  {q:"ドブタミン",en:["dobutamine"],ja:["ドブタミン"]},
  {q:"デキストロース",en:["dextrose"],ja:["デキストロース"]},
  {q:"メロキシカム",en:["meloxicam"],ja:["メロキシカム"]},
  {q:"オイゲノール",en:["eugenol"],ja:["オイゲノール"]},
  {q:"EMLAクリーム",en:["emla"],ja:["EMLAクリーム"]},
  {q:"MS-222",en:["ms-222","tricaine"],ja:["ms-222","トリカイン"]},
  {q:"フェノキシエタノール",en:["phenoxyethanol"],ja:["フェノキシエタノール"]},
];
/* Flatten to {alias, q, kind} candidates. kind: 'latin' (letter-boundary match on a
   lowercased copy), 'ja' (katakana substring), 'abbr' (uppercase whole token). */
const _ANES_ALIASES=(()=>{
  const out=[];
  for(const a of ANES_AGENTS){
    (a.en||[]).forEach(x=>out.push({alias:x.toLowerCase(),q:a.q,kind:"latin"}));
    (a.ja||[]).forEach(x=>out.push({alias:x,q:a.q,kind:"ja"}));
    (a.abbr||[]).forEach(x=>out.push({alias:x.toLowerCase(),q:a.q,kind:"abbr"}));
  }
  return out;
})();
function linkifyAnesDrugName(str){
  if(!str)return "";
  const lower=str.toLowerCase();
  const isLetter=ch=>ch&&/[a-z]/i.test(ch);
  const isAlnum=ch=>ch&&/[a-z0-9]/i.test(ch);
  const matches=[];
  for(const a of _ANES_ALIASES){
    const hay=a.kind==="ja"?str:lower;
    let idx=0;
    while((idx=hay.indexOf(a.alias,idx))!==-1){
      const end=idx+a.alias.length;
      let ok=true;
      if(a.kind==="latin"){if(isLetter(str[idx-1])||isLetter(str[end]))ok=false;}
      else if(a.kind==="abbr"){if(isAlnum(str[idx-1])||isAlnum(str[end]))ok=false;}
      if(ok)matches.push({start:idx,end:end,q:a.q,len:a.alias.length});
      idx=end;
    }
  }
  if(!matches.length)return escapeHtml(str);
  // Greedy: prefer the longest match; drop any that overlap an already-chosen span.
  matches.sort((x,y)=>y.len-x.len);
  const chosen=[];
  for(const m of matches){
    if(chosen.some(c=>m.start<c.end&&m.end>c.start))continue;
    chosen.push(m);
  }
  chosen.sort((x,y)=>x.start-y.start);
  let html="",pos=0;
  const title=currentLang==="ja"?"薬品詳細を見る":"View drug details";
  for(const m of chosen){
    if(m.start>pos)html+=escapeHtml(str.slice(pos,m.start));
    html+=`<a class="anesthesia-drug-link drug-nav-link" href="#drugs" data-drug="${escapeHtml(m.q)}" title="${title}">${escapeHtml(str.slice(m.start,m.end))}</a>`;
    pos=m.end;
  }
  if(pos<str.length)html+=escapeHtml(str.slice(pos));
  return html;
}
function renderAnesthesiaList(){
  const list=document.getElementById("anesthesiaList");
  const search=(document.getElementById("anesthesiaSearch").value||"").toLowerCase();
  const cat=document.getElementById("anesthesiaCategoryFilter").value;
  if(!anesthesiaData){list.innerHTML="";return;}

  let protocols=anesthesiaData.protocols||[];
  /* If no species selected, use results array */
  if(!protocols.length&&anesthesiaData.results){
    protocols=anesthesiaData.results.map(r=>({...r.protocol,_species:r.species,_species_name:r.species_name}));
  }
  if(cat)protocols=protocols.filter(p=>p.category===cat);
  const asaVal=(document.getElementById("anesthesiaAsaFilter")||{}).value||"";
  if(asaVal){
    const asaRisk={"I":"low","II":"low","III":"moderate","IV":"high","V":"high","E":"high"};
    const targetRisk=asaRisk[asaVal]||"";
    if(targetRisk)protocols=protocols.filter(p=>p.risk_level===targetRisk);
  }
  if(search){
    protocols=protocols.filter(p=>{
      const s=[p.name?.ja||"",p.name?.en||"",p.notes_ja||"",p.notes||""].concat((p.drugs||[]).map(d=>(d.name||"")+" "+(d.name_ja||""))).join(" ").toLowerCase();
      return s.includes(search);
    });
  }
  const countEl=document.getElementById("anesthesiaCount");
  countEl.textContent=t("diseaseCount").replace("%filtered%",protocols.length).replace("%total%",anesthesiaData.protocols?.length||anesthesiaData.total||protocols.length);

  if(!protocols.length){list.innerHTML=`<div style="padding:20px;text-align:center;color:var(--gray-500)">${t("noAnesthesiaMatch")}</div>`;return;}

  const riskLabels={low:t("anesthesiaRiskLow"),moderate:t("anesthesiaRiskModerate"),high:t("anesthesiaRiskHigh")};
  const riskColors={low:"#16a34a",moderate:"#ea580c",high:"#dc2626"};
  const weightEl=document.getElementById("anesthesiaWeight");
  const patientWeight=weightEl?parseFloat(weightEl.value):0;

  list.innerHTML=protocols.map(p=>{
    const pName=currentLang==="ja"?(p.name?.ja||p.name?.en||""):(p.name?.en||p.name?.ja||"");
    const catKey=p.category||"";
    const catInfo=anesthesiaCategories[catKey]||{};
    const catLabel=currentLang==="ja"?(catInfo.ja||catInfo.en||catKey):(catInfo.en||catInfo.ja||catKey);
    const risk=p.risk_level||"";
    const riskLabel=riskLabels[risk]||"";
    const riskColor=riskColors[risk]||"#6b7280";
    const notes=currentLang==="ja"?(p.notes_ja||p.notes||""):(p.notes||p.notes_ja||"");
    const spLabel=p._species_name?(currentLang==="ja"?(p._species_name.ja||""):(p._species_name.en||"")):"";

    let drugsHtml="";
    if(p.drugs&&p.drugs.length){
      const hasCalc=patientWeight>0;
      const calcHeader=hasCalc?`<th>${t("anesthesiaCalcDose")} (${patientWeight}kg)</th>`:"";
      drugsHtml=`<div class="anesthesia-drugs-table" data-jump="anesdrugs"><table><thead><tr><th>${currentLang==="ja"?"薬品":"Drug"}</th><th>${t("anesthesiaDose")}</th>${calcHeader}<th>${t("anesthesiaRoute")}</th><th>${t("anesthesiaOnset")}</th><th>${t("anesthesiaDuration")}</th></tr></thead><tbody>`
        +p.drugs.map(d=>{
          const dNotes=currentLang==="ja"?(d.notes_ja||d.notes||""):(d.notes||d.notes_ja||"");
          let calcCell="";
          if(hasCalc){
            const calc=calcDoseForWeight(d.dose,patientWeight);
            if(calc){
              calcCell=calc.isRange
                ?`<td><span class="anesthesia-calc-dose">${calc.lo}–${calc.hi} ${escapeHtml(calc.unit)}</span></td>`
                :`<td><span class="anesthesia-calc-dose">${calc.lo} ${escapeHtml(calc.unit)}</span></td>`;
            } else { calcCell=`<td><span style="color:var(--gray-400);font-size:.76rem">—</span></td>`; }
          }
          const cols=hasCalc?6:5;
          /* Check contraindications */
          const contras=checkDrugContra(d.name||"");
          let contraHtml="";
          if(contras.length){
            const sevLabels={contraindicated:t("anesthesiaContraindicated"),caution:t("anesthesiaCaution"),monitor:t("anesthesiaMonitorExtra")};
            const sevColors={contraindicated:"#dc2626",caution:"#ea580c",monitor:"#ca8a04"};
            const sevIcons={contraindicated:"⛔",caution:"⚠️",monitor:"🔍"};
            contraHtml=contras.map(c=>{
              const msg=currentLang==="ja"?(c.message_ja||c.message_en):(c.message_en||c.message_ja);
              const sev=c.severity||"caution";
              return`<tr class="anesthesia-contra-row"><td colspan="${cols}"><span class="anesthesia-contra-badge" style="background:${sevColors[sev]||"#ea580c"}">${sevIcons[sev]||"⚠️"} ${escapeHtml(sevLabels[sev]||sev)}</span> ${escapeHtml(msg)}</td></tr>`;
            }).join("");
          }
          /* Each recognised base agent in the name (English and Japanese lines)
             becomes its own link to the drug dictionary — combinations link every
             component, suffixed single drugs link the base, acronyms stay plain. */
          const drugAnchorEn=linkifyAnesDrugName(d.name||"");
          const drugAnchorJa=d.name_ja?`<br/><span class="d-name-ja">${linkifyAnesDrugName(d.name_ja)}</span>`:"";
          /* CRI-notation rows (µg/kg/min etc.) get a one-tap prefill into the
             clinical calculator's CRI tab — the inline weight column cannot
             convert a rate into a pump mL/hr, the CRI tab can. */
          const criRow=parseCriRate(d.dose||"");
          const criBtn=criRow?` <button type="button" class="drug-cri-open" data-cri-lo="${criRow.lo}" data-cri-unit="${criRow.unit}" data-drug-label="${escapeHtml((currentLang==="ja"?(d.name_ja||d.name):(d.name||d.name_ja))||"")}${spLabel?escapeHtml(" ("+spLabel+")"):""}" data-dose-text="${escapeHtml((d.dose||"").slice(0,160))}" title="${currentLang==="ja"?"CRI計算機で開く":"Open in CRI calculator"}">\u{1F9EE}</button>`:"";
          return`<tr><td><strong>${drugAnchorEn}</strong>${drugAnchorJa}</td><td>${escapeHtml(d.dose||"")}${criBtn}</td>${calcCell}<td>${escapeHtml(d.route||"")}</td><td>${escapeHtml(d.onset||"")}</td><td>${escapeHtml(d.duration||"")}</td></tr>`
          +contraHtml
          +(dNotes?`<tr class="anesthesia-drug-note"><td colspan="${cols}">${escapeHtml(dNotes)}</td></tr>`:"");
        }).join("")
        +`</tbody></table></div>`;
    }

    let monitorHtml="";
    if(p.monitoring_params&&p.monitoring_params.length){
      monitorHtml=`<div class="anesthesia-monitor-section" data-jump="monitor"><strong>${t("anesthesiaMonitoring")}</strong><table><thead><tr><th>Parameter</th><th>${t("anesthesiaTarget")}</th><th>Notes</th></tr></thead><tbody>`
        +p.monitoring_params.map(m=>{
          const mNotes=currentLang==="ja"?(m.notes_ja||m.notes||""):(m.notes||m.notes_ja||"");
          return`<tr><td><strong>${escapeHtml(m.param||"")}</strong></td><td>${escapeHtml(m.target||"")}</td><td>${escapeHtml(mNotes)}</td></tr>`;
        }).join("")
        +`</tbody></table></div>`;
    }

    return`<div class="disease-db-item anesthesia-item" role="button" tabindex="0" aria-expanded="false">
      <div class="drug-head-row">
        <div class="d-name">${escapeHtml(pName)}${spLabel?` <span class="d-name-ja">(${escapeHtml(spLabel)})</span>`:""}</div>
        <span class="drug-category-tag">${escapeHtml(catLabel)}</span>
        ${riskLabel?`<span class="anesthesia-risk-tag" style="background:${riskColor}">${escapeHtml(riskLabel)}</span>`:""}
      </div>
      <div class="disease-detail">
        ${notes?`<div class="anesthesia-notes">${escapeHtml(notes)}</div>`:""}
        ${drugsHtml}${monitorHtml}${p.references&&p.references.length?`<div class="anesthesia-references" data-jump="refs"><strong>${currentLang==="ja"?"参考文献":"References"}</strong><ul>${p.references.map(r=>`<li>${escapeHtml(r)}</li>`).join("")}</ul></div>`:""}
      </div>
    </div>`;
  }).join("");

  /* Breed considerations */
  if(anesthesiaData.breed_considerations&&anesthesiaData.breed_considerations.length&&!cat&&!search){
    const breedHtml=`<div class="anesthesia-breed-section"><h4>${t("anesthesiaBreedConsider")}</h4>`
      +anesthesiaData.breed_considerations.map(b=>{
        const breed=currentLang==="ja"?(b.breed_ja||b.breed):(b.breed||b.breed_ja);
        const notes=currentLang==="ja"?(b.notes_ja||b.notes):(b.notes||b.notes_ja);
        return`<div class="anesthesia-breed-item"><strong>${escapeHtml(breed)}</strong><p>${escapeHtml(notes)}</p></div>`;
      }).join("")
      +`</div>`;
    list.insertAdjacentHTML("beforeend",breedHtml);
  }

  /* ASA Classification reference */
  if(anesthesiaAsaData&&!cat&&!search){
    const riskColors={low:"#16a34a",moderate:"#ea580c",high:"#dc2626"};
    const riskLabels={low:t("anesthesiaRiskLow"),moderate:t("anesthesiaRiskModerate"),high:t("anesthesiaRiskHigh")};
    const asaHtml=`<div class="anesthesia-breed-section"><h4>${t("anesthesiaAsaTitle")}</h4>`
      +["I","II","III","IV","V","E"].map(cls=>{
        const a=anesthesiaAsaData[cls];if(!a)return"";
        const desc=currentLang==="ja"?(a.ja||a.en):(a.en||a.ja);
        const guidance=currentLang==="ja"?(a.guidance_ja||a.guidance_en):(a.guidance_en||a.guidance_ja);
        const rc=riskColors[a.risk]||"#6b7280";
        const rl=riskLabels[a.risk]||"";
        return`<div class="anesthesia-breed-item"><strong>ASA ${cls}</strong> <span class="anesthesia-risk-tag" style="background:${rc};font-size:.72rem">${escapeHtml(rl)}</span><p>${escapeHtml(desc)}</p><p style="font-size:.8rem;color:var(--gray-600)"><strong>${t("anesthesiaAsaGuidance")}:</strong> ${escapeHtml(guidance)}</p></div>`;
      }).join("")
      +`</div>`;
    list.insertAdjacentHTML("beforeend",asaHtml);
  }

  /* Species-level references */
  if(anesthesiaData.references&&anesthesiaData.references.length&&!cat&&!search){
    const refsHtml=`<div class="anesthesia-breed-section"><h4>${currentLang==="ja"?"参考文献":"References"}</h4><ul class="anesthesia-ref-list">${anesthesiaData.references.map(r=>`<li>${escapeHtml(r)}</li>`).join("")}</ul></div>`;
    list.insertAdjacentHTML("beforeend",refsHtml);
  }
}

/* Print anesthesia checklist */
function printAnesthesiaChecklist(){
  const sp=currentSpecies||"";
  const weightEl=document.getElementById("anesthesiaWeight");
  const weight=weightEl?weightEl.value:"";
  const spLabel=document.getElementById("anesthesiaSpeciesLabel");
  const spName=spLabel?spLabel.textContent:"";
  const now=new Date().toLocaleDateString();
  const preopItems=t("anesthesiaPrintPreopItems").split(",");
  const intraopItems=t("anesthesiaPrintIntraopItems").split(",");
  const postopItems=t("anesthesiaPrintPostopItems").split(",");
  const makeChecklist=(items)=>items.map(i=>`<div class="ck-item"><span class="ck-box">☐</span> ${escapeHtml(i.trim())}</div>`).join("");

  /* Collect currently visible protocols with drugs */
  const cat=document.getElementById("anesthesiaCategoryFilter").value;
  let visibleProtocols=[];
  if(anesthesiaData){
    let prots=anesthesiaData.protocols||[];
    if(cat)prots=prots.filter(p=>p.category===cat);
    visibleProtocols=prots.slice(0,10);
  }
  let drugSummary="";
  if(visibleProtocols.length&&weight){
    const wKg=parseFloat(weight);
    drugSummary=visibleProtocols.filter(p=>p.drugs&&p.drugs.length).map(p=>{
      const pN=currentLang==="ja"?(p.name?.ja||p.name?.en||""):(p.name?.en||p.name?.ja||"");
      const rows=p.drugs.map(d=>{
        const calc=calcDoseForWeight(d.dose,wKg);
        const calcStr=calc?(calc.isRange?`${calc.lo}–${calc.hi} ${calc.unit}`:`${calc.lo} ${calc.unit}`):"—";
        return`<tr><td>${escapeHtml(d.name||"")}</td><td>${escapeHtml(d.dose||"")}</td><td><strong>${calcStr}</strong></td><td>${escapeHtml(d.route||"")}</td></tr>`;
      }).join("");
      return`<h4 style="margin:12px 0 4px">${escapeHtml(pN)}</h4><table><thead><tr><th>Drug</th><th>Dose/kg</th><th>Calculated</th><th>Route</th></tr></thead><tbody>${rows}</tbody></table>`;
    }).join("");
  }

  const html=`<!DOCTYPE html><html><head><meta charset="utf-8"><title>${t("anesthesiaPrintTitle")}</title>
<style>body{font-family:sans-serif;padding:20px;font-size:13px;color:#333}
h2{text-align:center;margin-bottom:4px}h3{margin:16px 0 6px;border-bottom:2px solid #333;padding-bottom:4px}h4{font-size:13px;color:#555}
.info-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:16px;border:1px solid #ccc;padding:12px;border-radius:4px}
.info-grid div{font-size:13px}.info-grid strong{display:inline-block;min-width:60px}
.ck-item{padding:4px 0;border-bottom:1px dotted #ddd;font-size:13px}.ck-box{font-size:16px;margin-right:6px}
table{width:100%;border-collapse:collapse;font-size:12px;margin-bottom:8px}th,td{border:1px solid #ccc;padding:4px 8px;text-align:left}
th{background:#f0f0f0;font-weight:600}.notes{margin-top:20px;border-top:2px solid #333;padding-top:8px}
.notes-area{width:100%;height:80px;border:1px solid #ccc;border-radius:4px;margin-top:4px}
@media print{body{padding:10px}}</style></head><body>
<h2>${t("anesthesiaPrintTitle")}</h2>
<div class="info-grid">
<div><strong>${t("anesthesiaPrintSpecies")}:</strong> ${escapeHtml(spName||sp)}</div>
<div><strong>${t("anesthesiaPrintWeight")}:</strong> ${escapeHtml(weight?weight+" kg":"_____ kg")}</div>
<div><strong>${t("anesthesiaPrintDate")}:</strong> ${escapeHtml(now)}</div>
<div><strong>ASA:</strong> ☐I ☐II ☐III ☐IV ☐V ☐E</div>
</div>
${drugSummary?`<h3>Drug Protocol</h3>${drugSummary}`:""}
<h3>${t("anesthesiaPrintPreop")}</h3>${makeChecklist(preopItems)}
<h3>${t("anesthesiaPrintIntraop")}</h3>${makeChecklist(intraopItems)}
<h3>${t("anesthesiaPrintPostop")}</h3>${makeChecklist(postopItems)}
<div class="notes"><h3>Notes</h3><div class="notes-area" contenteditable="true"></div></div>
</body></html>`;
  const win=window.open("","_blank");
  if(win){win.document.write(html);win.document.close();win.focus();setTimeout(()=>win.print(),300);}
  else{showToast(currentLang==="ja"?"ポップアップがブロックされました。ブラウザ設定でこのサイトのポップアップを許可してください":"Pop-up blocked — allow pop-ups for this site to print",true);}
}

/* 飼い主向けホームケア・ポイント（疾患別キュレート、第37弾）。
   標準的な飼い主教育内容（教科書のクライアント指導レベル）のみ — 投与量・薬品名は
   一切含めない（回帰テストでガード）。match は括弧除去後の疾患基底名への部分一致
   （日英どちらか）、sp は動物種ゲート（null=全種）。ref は根拠の短い出典。 */
const OWNER_HANDOUT_TIPS=[
 {match:["椎間板ヘルニア","intervertebral disc","ivdd"],sp:["dog"],ref:"ACVIM consensus (Olby 2022)",
  ja:["安静（ケージレスト）が治療の柱です。獣医師が指示した期間は、ケージやサークル内で厳密に安静を守ってください","抱き上げるときは胸とお尻を両手で支え、体を水平に保ちます","段差・階段・ソファへの飛び乗り降りを避け、滑る床にはマットを敷きます","自力で排尿できているか毎日確認し、できていない場合は当日中にご連絡ください"],
  en:["Strict cage rest is the core of treatment — keep it for the full period your vet advises","Lift with both hands supporting chest and hindquarters, keeping the spine level","Avoid stairs, sofas and jumping; put mats on slippery floors","Check daily that your dog can urinate on their own — call the clinic the same day if not"]},
 {match:["膵炎","pancreatitis"],sp:["dog","cat"],ref:"ACVIM consensus (Xenoulis 2015)",
  ja:["低脂肪食（猫では獣医師指定の食事）を厳守し、人の食べ物や脂っこいおやつは絶対に与えないでください","回復後も食事管理を続けることが再発予防の中心です","嘔吐の再発・食欲廃絶・ぐったりする様子があれば早めに再診してください"],
  en:["Stick strictly to the prescribed diet; never feed table scraps or fatty treats","Continuing dietary management after recovery is the main way to prevent relapse","Return promptly if vomiting recurs, appetite stops, or your pet becomes lethargic"]},
 {match:["僧帽弁","mitral valve","拡張型心筋症","dilated cardiomyopathy","肥大型心筋症","hypertrophic cardiomyopathy","うっ血性心不全","congestive heart failure"],sp:null,ref:"ACVIM consensus (Keene 2019)",
  ja:["眠っているときの呼吸数（1分間の胸の上下）を週に数回数えて記録してください — 30回/分を超える日が続く場合はご連絡ください","激しい運動と暑い時間帯の散歩を避け、塩分の高いおやつは与えないでください","失神・咳の増加・呼吸が苦しそうな様子は早めの再診サインです","お薬は自己判断で中止しないでください（急な中止は危険です）"],
  en:["Count the sleeping respiratory rate (breaths per minute) a few times a week — call if it stays above 30/min","Avoid strenuous exercise and hot-weather walks; avoid salty treats","Fainting, increased coughing or laboured breathing means an early recheck","Never stop heart medication on your own — abrupt withdrawal is dangerous"]},
 {match:["アトピー性皮膚炎","atopic dermatitis"],sp:["dog"],ref:"ICADA guidelines (Olivry 2015)",
  ja:["定期的な薬用シャンプー・保湿は治療の一部です（頻度は獣医師の指示どおり）","散歩後に足先や体を濡れタオルで拭くと花粉などの付着を減らせます","ノミ予防は一年を通して継続してください（ノミアレルギーの合併予防）","悪化する季節や場所をメモしておくと治療計画に役立ちます"],
  en:["Regular medicated bathing/moisturising is part of therapy — follow your vet's schedule","Wiping paws and coat with a damp towel after walks reduces pollen exposure","Keep year-round flea prevention (prevents flea-allergy flares)","Note which seasons or places trigger flares — it helps treatment planning"]},
 {match:["外耳炎","otitis externa"],sp:["dog","cat"],ref:"BSAVA Manual of Dermatology",
  ja:["点耳薬・耳洗浄は途中で良くなったように見えても、指示された期間の最後まで続けてください","頭を振る・耳の臭い・赤みの再発は再診のサインです","水泳やシャンプーの後は耳をよく乾かしてください"],
  en:["Finish the full course of ear medication even if the ear looks better midway","Head shaking, odour or redness returning means a recheck","Dry the ears well after swimming or bathing"]},
 {match:["糖尿病","diabetes mellitus"],sp:["dog","cat"],ref:"AAHA Diabetes Guidelines 2018",
  ja:["食事とインスリン注射は毎日できるだけ同じ時刻に行ってください（獣医師の指示どおり）","低血糖のサイン（ふらつき・虚脱・痙攣・ぼんやりする）が出たら、砂糖水やガムシロップを歯茎に塗り、すぐに受診してください","飲水量と食欲を記録すると治療の調整に非常に役立ちます","食べなかった日のインスリンは自己判断で打たず、クリニックに電話でご相談ください"],
  en:["Give meals and insulin at the same times each day, as your vet directs","If you see hypoglycaemia signs (wobbliness, collapse, seizures, dullness), rub sugar syrup on the gums and seek care immediately","Recording water intake and appetite helps us adjust treatment","If your pet skips a meal, phone the clinic before giving insulin"]},
 {match:["てんかん","epilepsy"],sp:["dog","cat"],ref:"IVETF consensus (Berendt 2015)",
  ja:["発作は可能ならスマートフォンで動画を撮り、日時と長さを記録してください","発作中は口に手を入れず、周囲の家具などから頭を守り、静かに見守ってください","発作が5分以上続く、または短時間に繰り返す場合は救急受診してください","抗てんかん薬の自己中断は絶対にしないでください（重い発作の引き金になります）"],
  en:["Video seizures if you can, and log date, time and duration","During a seizure keep hands away from the mouth, protect the head from furniture, and stay calm","A seizure lasting over 5 minutes, or clusters, is an emergency","Never stop anti-seizure medication on your own — withdrawal can trigger severe seizures"]},
 {match:["クッシング","cushing","副腎皮質機能亢進","hyperadrenocorticism"],sp:["dog"],ref:"ACVIM consensus (Behrend 2013)",
  ja:["多飲多尿は治療開始後も改善までに時間がかかります — 飲水量の記録を続けてください","元気消失・食欲低下・嘔吐が出た場合は薬の効き過ぎの可能性があるため、その日のうちにご連絡ください","定期的なモニタリング検査は安全な治療継続に不可欠です"],
  en:["Excess drinking/urination improves gradually — keep logging water intake","Lethargy, poor appetite or vomiting can mean the medication is working too strongly — call the same day","Regular monitoring tests are essential for safe long-term treatment"]},
 {match:["胃拡張捻転","gastric dilatation","gdv"],sp:["dog"],ref:"Ettinger 8th ed",
  ja:["食事は1日2〜3回に分け、一気食い防止用の食器も有効です","食後1時間ほどは激しい運動を避けてください","お腹の急な膨らみ＋吐きたそうで吐けない様子は分単位の救急です — 夜間でも直ちに受診してください"],
  en:["Split food into 2-3 meals a day; slow-feeder bowls help","Avoid vigorous exercise for about an hour after meals","Sudden abdominal bloating plus unproductive retching is a minute-level emergency — seek care immediately, even at night"]},
 {match:["歯周病","periodontal disease"],sp:["dog","cat"],ref:"AAHA Dental Guidelines 2019",
  ja:["毎日の歯磨きが最も効果的な予防です（動物用歯磨きペーストを使用 — 人用は不可）","デンタルガムやシートは歯磨きの補助であって代わりにはなりません","口臭の悪化・食べにくそうな様子・顔の腫れは再診のサインです"],
  en:["Daily tooth brushing with pet toothpaste is the most effective prevention (never human toothpaste)","Dental chews are an adjunct, not a substitute for brushing","Worsening breath, difficulty eating or facial swelling means a recheck"]},
 {match:["変形性関節症","osteoarthritis","股関節形成不全","hip dysplasia"],sp:["dog","cat"],ref:"AAHA Pain Management Guidelines 2022",
  ja:["体重管理が最も効果の大きい対策です — 理想体重の維持・減量を最優先に","滑る床にマットを敷き、ジャンプや急な方向転換を減らします","散歩は「短く・頻回・一定」が原則で、週末だけの長距離は悪化要因です","寒い時期は症状が強くなりやすいため、寝床を暖かくしてください"],
  en:["Weight control is the single most effective measure — prioritise reaching and keeping ideal weight","Put mats on slippery floors and reduce jumping and sharp turns","Walks should be short, frequent and consistent — long weekend-only walks make things worse","Signs often worsen in cold weather; keep bedding warm"]},
 {match:["慢性腎臓病","chronic kidney disease"],sp:["dog","cat"],ref:"IRIS/ISFM guidelines",
  ja:["新鮮な水をいつでも飲めるよう、家の複数箇所に置いてください","腎臓療法食への切り替えは数週間かけて少しずつ行うと成功しやすいです","食欲と体重を定期的に記録してください（体重減少は重要なサインです）","嘔吐の増加・食欲廃絶・ぐったりは早めの再診サインです"],
  en:["Keep fresh water available in several places around the home","Transition to the renal diet gradually over weeks — it succeeds more often","Track appetite and body weight regularly (weight loss is an important signal)","More vomiting, appetite loss or lethargy means an early recheck"]},
 {match:["特発性膀胱炎","idiopathic cystitis","下部尿路疾患","lower urinary tract disease","尿道閉塞","urethral obstruction"],sp:["cat"],ref:"ISFM consensus (2014)",
  ja:["トイレは「頭数＋1個」を清潔に保ち、静かな場所に分散して置いてください","飲水を増やす工夫（ウェットフード・給水器・器を複数）が再発予防の柱です","環境の変化や同居動物との緊張などストレス要因を減らしてください","雄猫で尿が全く出ない・何度もトイレに行くのに出ない場合は数時間単位の救急です"],
  en:["Provide one more clean litter box than the number of cats, in quiet locations","Increasing water intake (wet food, fountains, multiple bowls) is the core of prevention","Reduce stressors — household changes, tension with other pets","A male cat producing no urine despite straining is an emergency measured in hours"]},
 {match:["甲状腺機能亢進症","hyperthyroidism"],sp:["cat"],ref:"AAFP guidelines (Carney 2016)",
  ja:["お薬は毎日決まった回数を継続し、自己判断で中止しないでください","食欲があっても体重が減り続ける場合はご連絡ください","定期的な血液検査（甲状腺ホルモン・腎機能）が安全な治療に不可欠です"],
  en:["Give medication consistently every day and never stop it on your own","Call if weight keeps dropping despite a good appetite","Regular blood tests (thyroid and kidney values) are essential for safe treatment"]},
 {match:["喘息","asthma"],sp:["cat"],ref:"ISFM asthma guidance",
  ja:["粉の立つ猫砂・タバコの煙・香料スプレー・線香などの空気中の刺激物を減らしてください","口を開けて呼吸する・お腹で息をする様子は救急です","吸入器を使う場合は嫌がらない練習から段階的に慣らします"],
  en:["Reduce airborne irritants — dusty litter, tobacco smoke, aerosol sprays, incense","Open-mouth breathing or abdominal effort is an emergency","If using an inhaler, introduce it gradually with positive training"]},
 {match:["肝リピドーシス","hepatic lipidosis"],sp:["cat"],ref:"Ettinger 8th ed",
  ja:["「食べないこと」自体がこの病気を悪化させます — 24時間以上食べない猫は必ずご連絡ください","強制給餌や食事チューブの管理は獣医師の指示どおりに行ってください","少量ずつでも食べた量を毎日記録してください"],
  en:["Not eating is itself what drives this disease — always call if your cat hasn't eaten for 24 hours","Follow your vet's instructions exactly for assisted or tube feeding","Record how much is eaten each day, even small amounts"]},
 {match:["歯肉口内炎","gingivostomatitis"],sp:["cat"],ref:"AAFP/ISFM",
  ja:["食べにくそうな様子・よだれ・口を触られるのを嫌がる変化を観察してください","柔らかい食事の方が食べやすいことがあります","治療後も定期的な口腔チェックが大切です"],
  en:["Watch for difficulty eating, drooling, or new resentment of mouth handling","Softened food is often easier to eat","Regular oral rechecks matter even after treatment"]},
 {match:["消化管うっ滞","gastrointestinal stasis","gi stasis"],sp:["rabbit","chinchilla","guinea_pig","degu"],ref:"Quesenberry & Carpenter 4th ed",
  ja:["牧草（チモシーなど）中心の食事が最大の予防です — 牧草は常に食べ放題にしてください","糞の数・大きさ・食べる量を毎日観察してください","12時間食べない・糞が出ない場合は救急です — 様子見をしないでください","環境の変化や騒音などのストレスを減らしてください"],
  en:["A hay-based diet is the strongest prevention — offer unlimited grass hay","Check droppings (number and size) and food intake every day","No eating or no droppings for 12 hours is an emergency — do not wait and see","Reduce stress from environmental changes and noise"]},
 {match:["不正咬合","malocclusion","歯牙疾患","dental disease"],sp:["rabbit","chinchilla","guinea_pig","degu"],ref:"Quesenberry & Carpenter 4th ed",
  ja:["常に伸び続ける歯を削るのは牧草を噛むことです — 牧草中心の食事を徹底してください","食べこぼし・よだれ・硬いものを避ける・体重減少は歯のトラブルのサインです","処置後も定期的な歯科チェックが必要です（再発しやすい病気です）"],
  en:["Chewing hay is what wears the continuously growing teeth — keep the diet hay-based","Dropping food, drooling, avoiding hard items and weight loss are dental warning signs","Regular dental rechecks are needed after treatment — this condition tends to recur"]},
 {match:["インスリノーマ","insulinoma"],sp:["ferret"],ref:"Quesenberry & Carpenter 4th ed",
  ja:["低血糖のサイン（後ろ足のふらつき・よだれ・ぼんやり・虚脱）が出たら、蜂蜜やシロップを歯茎に塗って直ちに受診してください","食事は少量頻回にし、長い絶食時間を作らないでください","糖分の高いおやつを日常的に与えるのは逆効果です（緊急時のみ）"],
  en:["If you see hypoglycaemia signs (hind-leg wobbliness, drooling, staring, collapse), rub honey or syrup on the gums and seek care immediately","Feed small frequent meals and avoid long fasting gaps","Sugary treats are counterproductive day-to-day — reserve them for emergencies"]},
 {match:["副腎疾患","adrenal disease","副腎腫瘍","adrenal tumor"],sp:["ferret"],ref:"Quesenberry & Carpenter 4th ed",
  ja:["脱毛の広がりを月1回程度、写真で記録すると治療評価に役立ちます","雌では外陰部の腫れ、雄では排尿しにくい様子に注意してください","雄で尿が出なくなった場合は救急です"],
  en:["Photograph the hair-loss pattern about monthly — it helps track treatment response","Watch for vulvar swelling in females and straining to urinate in males","A male ferret that cannot urinate is an emergency"]},
 {match:["卵詰まり","egg binding","卵塞"],sp:["bird","parakeet","parrot"],ref:"Carpenter Formulary 6th ed",
  ja:["産卵後にうずくまる・力む・膨らんでじっとしている様子は救急です","慢性的な産卵は体力を消耗させます — 日照時間の管理や巣を連想させる物の撤去など、獣医師と発情対策を相談してください","カルシウムを含むバランスの良い食事が予防に重要です"],
  en:["Hunching, straining or fluffed inactivity around egg laying is an emergency","Chronic egg laying is exhausting — discuss light-cycle management and removing nest triggers with your vet","A calcium-adequate balanced diet is key prevention"]},
 {match:["肺炎","呼吸器感染","respiratory infection","pneumonia"],sp:["reptile","tortoise","snake","lizard"],ref:"Mader 3rd ed",
  ja:["適切な温度勾配（その種の至適温度域）と湿度の維持は治療の一部です — 飼育環境の見直しを一緒に行いましょう","口を開けた呼吸・鼻や口の泡は重症のサインです","治療中は保温を優先し、ハンドリングを最小限にしてください"],
  en:["Correcting the temperature gradient (species-appropriate range) and humidity is part of the treatment itself","Open-mouth breathing or bubbles at the nose/mouth are severe signs","Keep the animal warm and minimise handling during treatment"]},
 {match:["代謝性骨疾患","metabolic bone disease","栄養性二次性上皮小体","nutritional secondary hyperparathyroidism"],sp:["reptile","tortoise","snake","lizard"],ref:"Mader 3rd ed",
  ja:["UV-Bライトは点灯していても出力が落ちます — メーカー推奨期間（多くは6〜12ヶ月）で必ず交換してください","バスキングスポットとUV-Bの距離・遮蔽物（ガラス越しは不可）を確認してください","カルシウムやビタミンD3の補給は量を誤ると害になるため、獣医師の指示に従ってください","顎の柔らかさ・震え・食べにくそうな様子は進行のサインです"],
  en:["UV-B bulbs lose output while still lighting — replace on the maker's schedule (often 6-12 months)","Check basking distance and that UV-B is not filtered through glass","Calcium and vitamin D3 supplements can harm if overdosed — follow your vet's directions","A soft jaw, tremors or difficulty eating are signs of progression"]},
 {match:["疝痛","colic"],sp:["horse"],ref:"AAEP owner guidance; Reed & Bayly 4th ed",
  ja:["前掻き・横腹を見る・転がるなどの疝痛サインが出たら、飼料を外して獣医師に連絡してください","指示があるまで鎮痛剤を自己判断で使わないでください（診断の手がかりを隠します）","飼料の急な変更・輸送の後は特に注意して観察してください","新鮮な水と塩へのアクセスを常に確保し、糞の量も日々観察してください"],
  en:["If you see colic signs (pawing, flank watching, rolling), remove feed and call your veterinarian","Do not give pain medication on your own before advice — it can mask diagnostic clues","Watch closely after feed changes or transport","Ensure constant access to fresh water and salt, and monitor manure output daily"]},
 {match:["蹄葉炎","laminitis"],sp:["horse"],ref:"Adams & Stashak 7th ed",
  ja:["春先などの青草（特に短く伸び始めた草）は制限してください — 放牧はグレージングマズルや時間制限も有効です","体重管理と定期的な削蹄・装蹄は再発予防の柱です","蹄の熱感と指動脈の拍動の確認方法を獣医師・装蹄師に教わり、定期的にチェックしてください"],
  en:["Restrict lush pasture (especially spring regrowth) — grazing muzzles or limited turnout help","Weight control and regular farriery are the pillars of prevention","Learn from your vet or farrier how to check hoof heat and digital pulses, and check regularly"]},
 {match:["胃潰瘍","gastric ulcer"],sp:["horse"],ref:"ECEIM consensus (Sykes 2015)",
  ja:["粗飼料（乾草）を少量ずつ長時間食べられるようにし、空腹時間を作らないでください","穀類中心の給餌・長い絶食・輸送や環境変化のストレスが悪化要因です","運動前に少量の乾草を与えると胃酸の跳ね上がりを和らげます"],
  en:["Provide forage little and often so the stomach is rarely empty","High-grain feeding, long fasts and transport/environment stress make ulcers worse","A small hay feed before exercise buffers acid splash"]},
 {match:["下垂体中葉機能障害","ppid","クッシング病"],sp:["horse"],ref:"Equine Endocrinology Group 2021",
  ja:["換毛の遅れ・被毛の変化を季節ごとに写真で記録してください","蹄葉炎の併発が最大のリスクです — 蹄の熱感・跛行に日々注意してください","投薬は長期継続が前提です。定期的なACTH検査（秋は季節変動を考慮）で調整します"],
  en:["Photograph coat changes each season to track shedding","Laminitis is the biggest associated risk — check daily for hoof heat or lameness","Treatment is long-term; regular ACTH testing (interpreting autumn values seasonally) guides dosing"]},
 {match:["壊血病","ビタミンc欠乏","scurvy","vitamin c deficiency"],sp:["guinea_pig"],ref:"Quesenberry & Carpenter 4th ed",
  ja:["モルモットは体内でビタミンCを作れません — 毎日の補給（新鮮な野菜や獣医師推奨のサプリメント）が必須です","ペレット中のビタミンCは古くなると失われます — 開封後は早めに使い切ってください","水に混ぜるタイプは分解が早く飲水量も落ちるため、直接与える方法が確実です"],
  en:["Guinea pigs cannot make vitamin C — daily supplementation (fresh vegetables or a vet-recommended supplement) is essential","Vitamin C in pellets degrades with age — use bags quickly after opening","Water-added vitamin C degrades fast and can reduce drinking — direct dosing is more reliable"]},
 {match:["熱中症","heat stroke"],sp:["chinchilla"],ref:"Quesenberry & Carpenter 4th ed",
  ja:["チンチラは暑さに非常に弱い動物です — 室温はおおむね24°C以下・低湿度を保ってください","耳の充血・ぐったり・呼吸が速い様子は熱中症のサインです。涼しい場所へ移して直ちに受診してください","停電や夏場の外出時の温度対策（保冷材・エアコンタイマー）を準備しておきましょう"],
  en:["Chinchillas tolerate heat poorly — keep the room roughly below 24°C with low humidity","Flushed ears, lethargy and fast breathing signal heat stroke: move to a cool place and seek care immediately","Plan for power cuts and summer absences (cooling packs, air-conditioner timers)"]},
 {match:["羽毛損傷行動","毛引き","feather destructive","feather plucking"],sp:["bird","parakeet","parrot"],ref:"Behavior of Exotic Pets (Tynes)",
  ja:["採餌玩具（フォージング）や新しいおもちゃのローテーションで、日中の「仕事」を増やしてください","規則正しい睡眠（静かな暗所で10〜12時間）が行動の安定に重要です","罰は逆効果です。羽引きを見ても大きく反応しないでください","急に始まった羽引きは体の病気が隠れていることがあり、検査が必要です"],
  en:["Increase daytime 'work' with foraging toys and rotating enrichment","Consistent sleep (10-12 hours in a quiet, dark place) supports behavioural stability","Punishment backfires — avoid big reactions when you see plucking","Sudden-onset plucking can hide medical disease and needs a work-up"]},
];

/* 疾患レコード→ホームケア・ポイントの解決（括弧サフィックス除去後の基底名で部分一致、
   種ゲート付き）。該当なしは null（セクション非表示 — 捏造しない）。 */
function _ownerTipsFor(d){
  const base=s=>(s||"").toLowerCase().replace(/（[^）]*）|\([^)]*\)/g,"").trim();
  const nj=base(d.name_ja),ne=base(d.name);
  for(const tdef of OWNER_HANDOUT_TIPS){
    if(tdef.sp&&tdef.sp.indexOf(currentSpecies)<0)continue;
    if(tdef.match.some(m=>{const ml=m.toLowerCase();return(nj&&nj.indexOf(ml)>=0)||(ne&&ne.indexOf(ml)>=0);}))return tdef;
  }
  return null;
}

/* 飼い主向け説明シート（印刷）— Plumb's/Vetlexicon の owner handout 相当。
   臨床用の薬品名・投与量（treatment_protocol）は意図的に載せない: 一般情報 +
   獣医師が個別指示を手書きするメモ欄という構成にし、飼い主が用量情報を
   自己解釈するリスクを避ける。ECVNスポンサーブロックも同時に非掲載になる。 */
function printOwnerHandout(nameEn,nameJa){
  const d=allDiseases.find(x=>(nameEn&&(x.name||"")===nameEn)||(nameJa&&(x.name_ja||"")===nameJa));
  if(!d){showToast(currentLang==="ja"?"疾患データが見つかりません。リストを再読み込みしてください":"Disease data not found — reload the list",true);return;}
  const ja=currentLang==="ja";
  const pk=(a,b)=>ja?(a||b||""):(b||a||"");
  const title=ja?(d.name_ja||d.name||""):(d.name||d.name_ja||"");
  const sub=ja?(d.name||""):(d.name_ja||"");
  const spDef=(typeof SPECIES!=="undefined"?SPECIES:[]).find(s=>s.id===currentSpecies);
  const spLabel=spDef?(ja?spDef.name:spDef.nameEn):(currentSpecies||"");
  const desc=pk(d.description_ja,d.description);
  const signs=(d.symptoms_display&&d.symptoms_display.length)
    ?d.symptoms_display.map(s=>ja?(s.name_ja||s.id):(s.name_en||s.id)).join(ja?"、":", ")
    :pk(d.clinical_signs_ja,d.clinical_signs);
  const prevention=pk(d.prevention_ja,d.prevention);
  const prognosis=pk(d.prognosis_detailed_ja,d.prognosis_detailed)||pk(d.prognosis_ja,d.prognosis);
  const urgent=d.severity==="emergency"||d.severity==="high";
  const now=new Date().toLocaleDateString();
  const sec=(h,b)=>b?`<h3>${h}</h3><p>${escapeHtml(b)}</p>`:"";
  /* 疾患別ホームケア・ポイント（キュレート済みのみ — 該当なしはセクション非表示） */
  const tips=_ownerTipsFor(d);
  const tipsHtml=tips?`<h3>${ja?"ご家庭でのケアのポイント":"Home care points"}</h3><ul class="tips">${(ja?tips.ja:tips.en).map(x=>`<li>${escapeHtml(x)}</li>`).join("")}</ul><div class="tips-ref">${ja?"参考":"Ref"}: ${escapeHtml(tips.ref)}</div>`:"";
  const html=`<!DOCTYPE html><html><head><meta charset="utf-8"><title>${escapeHtml(title)}</title>
<style>body{font-family:sans-serif;padding:24px;font-size:13px;color:#333;line-height:1.7;max-width:720px;margin:0 auto}
h2{text-align:center;margin:0 0 2px}.sub{text-align:center;color:#777;font-size:12px;margin-bottom:14px}
h3{margin:16px 0 6px;border-bottom:2px solid #2f855a;padding-bottom:3px;font-size:14px;color:#2f855a}
p{margin:4px 0;white-space:pre-wrap}
.info-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:14px;border:1px solid #ccc;padding:12px;border-radius:4px;font-size:13px}
.blank{display:inline-block;min-width:140px;border-bottom:1px solid #999}
.notes-area{border:1px solid #ccc;border-radius:4px;min-height:90px;margin-top:6px}
.notes-area.small{min-height:60px}
.urgent{background:#fef2f2;border:1px solid #fecaca;border-radius:4px;padding:8px 10px;margin-top:6px;color:#b91c1c}
ul.tips{margin:4px 0 2px;padding-left:20px}ul.tips li{margin:3px 0}
.tips-ref{font-size:10px;color:#999;text-align:right}
.footer{margin-top:22px;border-top:1px solid #ccc;padding-top:8px;font-size:11px;color:#777}
@media print{body{padding:8px}}</style></head><body>
<h2>${escapeHtml(title)}</h2>${sub?`<div class="sub">${escapeHtml(sub)}</div>`:""}
<div class="info-grid">
<div><strong>${ja?"動物種":"Species"}:</strong> ${escapeHtml(spLabel)}</div>
<div><strong>${ja?"日付":"Date"}:</strong> ${escapeHtml(now)}</div>
<div><strong>${ja?"患者名":"Patient"}:</strong> <span class="blank">&nbsp;</span></div>
<div><strong>${ja?"担当獣医師":"Veterinarian"}:</strong> <span class="blank">&nbsp;</span></div>
</div>
${sec(ja?"この病気について":"About this condition",desc)}
${sec(ja?"主な症状":"Common signs",signs)}
${sec(ja?"ご家庭での予防・注意":"Prevention & home care",prevention)}
${tipsHtml}
${sec(ja?"経過の見通し":"Outlook",prognosis)}
<h3>${ja?"治療とお薬について":"Treatment & medication"}</h3>
<p>${ja?"治療の内容とお薬の使い方は診察時にご説明します。処方されたお薬は自己判断で中止・増減せず、獣医師の指示どおりに与えてください。":"Your veterinarian will explain the treatment plan and how to give any medication. Do not stop or adjust prescribed medication without veterinary guidance."}</p>
<div class="notes-area"></div>
<h3>${ja?"再診の目安・緊急時":"Recheck & emergencies"}</h3>
${urgent?`<div class="urgent">${ja?"⚠ この病気は緊急性の高い状態を起こすことがあります。急変時はすぐにご連絡ください。":"⚠ This condition can become an emergency. Contact the clinic immediately if your animal deteriorates."}</div>`:""}
<p>${ja?"ぐったりする・食べない・呼吸が苦しそう等の悪化サインや、気になる変化があれば早めにご連絡ください。":"Contact the clinic promptly if you notice deterioration such as lethargy, not eating, or difficulty breathing."}</p>
<div class="notes-area small"></div>
<div class="footer">${ja?"本シートは一般的な情報です。個々の治療については担当獣医師の指示を優先してください。":"This sheet is general information — always follow your veterinarian's individual instructions."} — VetDict (vetdict.info)</div>
</body></html>`;
  const win=window.open("","_blank");
  if(win){win.document.write(html);win.document.close();win.focus();setTimeout(()=>win.print(),300);}
  else{showToast(currentLang==="ja"?"ポップアップがブロックされました。ブラウザ設定でこのサイトのポップアップを許可してください":"Pop-up blocked — allow pop-ups for this site to print",true);}
  trackEvent("owner_handout_print",{disease:d.name||nameJa||""});
}

/* ===== Shared helpers ===== */

/* 2026-10 第73弾: .disease-detail.open は開閉アニメーション用に
   max-height:5000px + overflow-y:auto を持つが、中身が 5000px を超える
   薬品/疾患（例: メロキシカム詳細 ≈6,500px）ではパネル自体が「見えない
   入れ子スクロールコンテナ」になり、スマホのスワイプがページではなく
   パネル内部のスクロールに吸われて「動物種（別用量）から下にスクロールが
   進まない」状態になっていた（Playwright 実タッチで再現: 内部スクロール
   残量 ≈1,500px を使い切るまでの4スワイプがページを1pxも動かさない）。
   開くアニメーション完了後に上限を解除してページスクロール一本に戻す。 */
function _unclampDetailPanel(detail){
  if(!detail)return;
  const done=()=>{
    if(!detail.classList.contains("open"))return;
    detail.style.maxHeight="none";
    detail.style.overflowY="visible";
    /* 片軸だけ visible だと他軸の hidden に引きずられ auto（＝スクロールコンテナ）に
       なり、パネル内の sticky ジャンプバーが効かない。横は clip（はみ出しは切るが
       スクロールコンテナを作らない）にする（2026-10 第80弾） */
    detail.style.overflowX="clip";
  };
  const onEnd=e=>{
    if(e.target!==detail||e.propertyName!=="max-height")return;
    detail.removeEventListener("transitionend",onEnd);
    done();
  };
  detail.addEventListener("transitionend",onEnd);
  /* transitionend は reduced-motion・非表示タブ等で発火しないことがあるため、
     アニメーション時間(0.4s)より長いフォールバックで必ず解除する */
  setTimeout(()=>{detail.removeEventListener("transitionend",onEnd);done();},600);
}

/* 閉じる側: インラインの max-height:none が残っていると .open を外しても
   閉じないため、クラス操作の前に必ずインライン上書きを剥がす */
function _clampDetailPanel(detail){
  if(!detail)return;
  detail.style.maxHeight="";
  detail.style.overflowY="";
  detail.style.overflowX="";
}

/* Toggle detail panel with accessibility */
function toggleDetail(head){
  /* Find detail section: nextElementSibling or querySelector within parent */
  let detail=head.nextElementSibling;
  if(!detail||!detail.classList.contains("disease-detail")){
    const parent=head.closest(".disease-result");
    if(parent)detail=parent.querySelector(".disease-detail");
  }
  if(!detail)return;
  const icon=head.querySelector(".expand-icon");
  if(detail.classList.contains("open"))_clampDetailPanel(detail);
  const isOpen=detail.classList.toggle("open");
  if(isOpen)_unclampDetailPanel(detail);
  /* 2026-10 第76弾: 鑑別診断の結果カードにも疾患DBと同じセクション・ジャンプバー
     （スマホでは治療欄が説明→病態→病因の数画面下にあった）。 */
  if(isOpen)_addDetailJumpBar(detail);
  head.setAttribute("aria-expanded",isOpen);
  if(icon)icon.classList.toggle("rotated",isOpen);
  /* On open, bring the card to a useful reading position — just below the sticky
     chrome — so the expanded content is not left below the fold. Mirrors
     toggleDbItem(); the disease-DB list already does this and the differential
     result cards should feel the same. Only on open, so collapsing never yanks
     the page. rAF lets the panel expand first so the target rect is final. */
  if(isOpen&&typeof scrollToAnchor==="function"){
    const card=head.closest(".disease-result")||head;
    requestAnimationFrame(()=>scrollToAnchor(card));
  }
}

/* Attach click/keyboard handlers to .disease-db-item elements via event delegation */
/* Chat containers (free chat, landing chat, guided consultation): route clicks on
   drug links and "open in disease DB" buttons to the same exact-match landing used
   everywhere else, instead of the previous dead-end #drugs hash jump. Species comes
   from the card itself (data-species) because the chat species can differ from the
   disease DB's currently loaded species — openDiseaseAcrossSpecies handles the
   switch-and-wait, then expands the exact disease at a readable scroll position. */
function _attachChatNavHandlers(container){
  container.addEventListener("click",function(e){
    /* 候補ジャンプ → 同じ回答内の n 位カードへ、チャット欄の中でスクロール着地 */
    const candJump=e.target.closest(".chat-cand-jump-btn");
    if(candJump){
      e.preventDefault();
      const res=candJump.closest(".chat-result")||candJump.closest(".chat-msg");
      const card=res&&res.querySelector('.chat-disease-card[data-rank="'+candJump.dataset.rank+'"]');
      if(card){
        const top=card.getBoundingClientRect().top-container.getBoundingClientRect().top+container.scrollTop-8;
        try{container.scrollTo({top:Math.max(0,top),behavior:"smooth"});}catch(err){container.scrollTop=Math.max(0,top);}
        card.classList.add("chat-card-flash");
        setTimeout(()=>card.classList.remove("chat-card-flash"),1200);
        trackEvent("chat_candidate_jump",{rank:candJump.dataset.rank});
      }
      return;
    }
    const drugLink=e.target.closest(".drug-nav-link");
    /* 2026-10 第82弾: チャット回答の薬品リンクは相談中の動物種の用量カードへ直接着地 */
    if(drugLink){e.preventDefault();const spHost=drugLink.closest("[data-species]");const chatSp=(spHost&&spHost.dataset.species)||(typeof chatSpecies!=="undefined"&&chatSpecies)||currentSpecies;navigateToDrug(drugLink.dataset.drug,{landDose:true,species:chatSp});return;}
    /* Emergency-class candidate → open the matching 緊急対応 protocol. */
    const emLink=e.target.closest(".emergency-nav-link");
    if(emLink){e.preventDefault();trackEvent("emergency_from_chat",{proto:emLink.dataset.proto||""});navigateToEmergencyProtocol(emLink.dataset.proto);return;}
    /* Chat candidate → clinical calculator (chocolate risk band / IRIS). */
    const calcLink=e.target.closest(".calc-nav-link");
    if(calcLink){e.preventDefault();trackEvent("calculator_from_disease",{tab:calcLink.dataset.calctab||""});openClinicalCalculators({tab:calcLink.dataset.calctab||"dose"});return;}
    const openBtn=e.target.closest(".chat-disease-open");
    if(openBtn){
      e.preventDefault();
      const name=openBtn.dataset.name||"";
      if(!name)return;
      trackEvent("chat_open_disease_db",{disease:name.substring(0,80),species:openBtn.dataset.species||""});
      openDiseaseAcrossSpecies(name,openBtn.dataset.species||currentSpecies||"",openBtn.dataset.section?{section:openBtn.dataset.section}:undefined);
      return;
    }
    const refineBtn=e.target.closest(".chat-checker-refine");
    if(refineBtn){
      e.preventDefault();
      const ids=(refineBtn.dataset.ids||"").split(",").filter(Boolean);
      _runCheckerWithSymptoms(refineBtn.dataset.species||currentSpecies||"dog",ids,"checker_from_chat");
      return;
    }
    /* n8n×AI: second-opinion button + case-feedback chip (第84弾). */
    const soBtn=e.target.closest(".ai-so-btn");
    if(soBtn){e.preventDefault();runAiSecondOpinion(soBtn);return;}
    const fbBtn=e.target.closest(".case-fb-btn");
    if(fbBtn){e.preventDefault();handleCaseFeedback(fbBtn);return;}
    /* Low-info warning pivot: switch the chat panel to guided mode so the
       structured interview collects the missing symptoms (works from the
       landing chat too, where the chat view must be opened first). */
    const guidedPivot=e.target.closest(".chat-guided-pivot");
    if(guidedPivot){
      e.preventDefault();
      trackEvent("guided_from_chat_low_info",{species:chatSpecies||currentSpecies||"dog"});
      switchView("chat");
      switchChatMode("guided");
      const p=document.querySelector(".chat-mode-toggle")||document.getElementById("viewChat");
      if(p)scrollToAnchor(p);
      return;
    }
  });
}

function _attachDbItemHandlers(container){
  container.addEventListener("click",function(e){
    const xsp=e.target.closest(".xspecies-result");
    if(xsp){e.preventDefault();openDiseaseAcrossSpecies(xsp.dataset.name,xsp.dataset.species);return;}
    const drugLink=e.target.closest(".drug-nav-link");
    if(drugLink){e.preventDefault();navigateToDrug(drugLink.dataset.drug);return;}
    const relDisease=e.target.closest(".related-disease-chip");
    if(relDisease){e.preventDefault();navigateToDiseaseDb(relDisease.dataset.name);return;}
    /* Related-drug / disease chips are also rendered synchronously from cache
       (buildTreatmentDrugsPlaceholder / buildDrugDiseasesPlaceholder on a second
       open), a path that attaches no per-node listeners — delegation here makes
       every render land on the exact item instead of dead-ending on the href. */
    const tChip=e.target.closest(".treatment-drug-chip");
    if(tChip){e.preventDefault();navigateToDrug(tChip.dataset.drug,{landDose:true});return;}
    /* Treatment-drug set → interaction checker (polypharmacy pivot). */
    const ixSet=e.target.closest(".treatment-drugs-ix-check");
    if(ixSet){e.preventDefault();runInteractionCheckWithDrugs(ixSet.dataset.drugs||"");return;}
    const dChip=e.target.closest(".drug-disease-chip");
    if(dChip){e.preventDefault();openDiseaseAcrossSpecies(dChip.dataset.disease,dChip.dataset.species||currentSpecies||"");return;}
    const anesthLink=e.target.closest(".anesthesia-nav-link");
    if(anesthLink){e.preventDefault();_pushNavHistory(currentView,"anesthesia","");switchView("anesthesia");_showBackNav("anesthesiaBackNav","anesthesiaSearch");const p=document.getElementById("viewAnesthesia");if(p)scrollToAnchor(p);return;}
    /* Disease detail → emergency protocol: open the matching 緊急対応 row. */
    const emLink=e.target.closest(".emergency-nav-link");
    if(emLink){e.preventDefault();navigateToEmergencyProtocol(emLink.dataset.proto);return;}
    /* Disease detail → clinical calculator (chocolate risk band / IRIS). */
    const calcLink=e.target.closest(".calc-nav-link");
    if(calcLink){e.preventDefault();trackEvent("calculator_from_disease",{tab:calcLink.dataset.calctab||""});openClinicalCalculators({tab:calcLink.dataset.calctab||"dose"});return;}
    /* Emergency protocol → disease DB (reverse flow): full entry with the
       differential-check and anesthesia pivots. Species-aware exact landing. */
    const emDisease=e.target.closest(".emergency-disease-link");
    if(emDisease){e.preventDefault();trackEvent("disease_from_emergency",{disease:emDisease.dataset.disease||""});openDiseaseAcrossSpecies(emDisease.dataset.disease,emDisease.dataset.species||currentSpecies||"");return;}
    /* Drug detail → anesthesia protocols using this drug: pre-fill the
       anesthesia search with the agent query and land on the filtered list.
       Setting the input before the (possibly still in-flight) protocol fetch
       is safe — loadAnesthesiaProtocols re-reads it when it renders. */
    const anesProto=e.target.closest(".drug-anes-protocols-link");
    if(anesProto){
      e.preventDefault();
      _pushNavHistory(currentView,"anesthesia","");
      switchView("anesthesia");
      _showBackNav("anesthesiaBackNav","anesthesiaSearch");
      const inp=document.getElementById("anesthesiaSearch");
      if(inp)inp.value=anesProto.dataset.anesQuery||"";
      if(anesthesiaLoaded)renderAnesthesiaList();
      trackEvent("anesthesia_from_drug",{query:anesProto.dataset.anesQuery||""});
      const p=document.getElementById("anesthesiaList");
      if(p)scrollToAnchor(p);
      return;
    }
    /* Drug detail → emergency protocols using this drug: land on the
       emergency tab filtered to the protocols whose key_drugs link back to
       this formulary entry (exact link_name filter — the search box shows the
       drug's display name and typing in it reverts to normal text search). */
    const emProto=e.target.closest(".drug-emergency-protocols-link");
    if(emProto){
      e.preventDefault();
      _pushNavHistory(currentView,"emergency","");
      switchView("emergency");
      _showBackNav("emergencyBackNav","emergencySearch");
      const list=document.getElementById("emergencyList");
      if(list)list.dataset.drugFilter=emProto.dataset.drugNameEn||"";
      const inp=document.getElementById("emergencySearch");
      if(inp)inp.value=emProto.dataset.drugLabel||"";
      const revealWhenReady=attempt=>{
        if(!emergencyData||!emergencyData.length){
          if(attempt<24)setTimeout(()=>revealWhenReady(attempt+1),250);
          return;
        }
        renderEmergencyList();
        _revealFilteredList("emergencyList");
      };
      revealWhenReady(0);
      trackEvent("emergency_from_drug",{drug:emProto.dataset.drugId||""});
      return;
    }
    const diffBtn=e.target.closest(".differential-check-btn");
    if(diffBtn){e.preventDefault();runDifferentialFromDisease(diffBtn.dataset.ids);return;}
    /* Drug detail → interaction checker: one-tap add so combinations are
       built by tapping two drug cards instead of typing lowercase drug ids. */
    const shareBtn=e.target.closest(".share-link-btn");
    if(shareBtn){e.preventDefault();e.stopPropagation();shareDeepLink(_deepLinkFor(shareBtn.dataset.kind,shareBtn.dataset.a,shareBtn.dataset.b),shareBtn.dataset.title||"");trackEvent("share_deep_link",{kind:shareBtn.dataset.kind||""});return;}
    const ixAdd=e.target.closest(".drug-interaction-add");
    if(ixAdd){e.preventDefault();addDrugToInteractionChecker(ixAdd.dataset.drugName||"");return;}
    /* Drug dose row → clinical calculator: prefill mg/kg range parsed from the
       exact row the clinician is reading (source text is echoed for re-check). */
    /* Disease detail → printable owner handout (dosing deliberately omitted) */
    const handoutBtn=e.target.closest(".owner-handout-btn");
    if(handoutBtn){e.preventDefault();e.stopPropagation();printOwnerHandout(handoutBtn.dataset.dn||"",handoutBtn.dataset.dnja||"");return;}
    const calcOpen=e.target.closest(".drug-calc-open");
    if(calcOpen){
      e.preventDefault();e.stopPropagation();
      trackEvent("calc_from_drug",{drug:calcOpen.dataset.drugLabel||""});
      openClinicalCalculators({
        tab:"dose",
        doseMin:parseFloat(calcOpen.dataset.doseMin),
        doseMax:parseFloat(calcOpen.dataset.doseMax),
        unit:calcOpen.dataset.doseUnit||"mg",
        drugLabel:calcOpen.dataset.drugLabel||"",
        doseText:calcOpen.dataset.doseText||"",
      });
      return;
    }
    /* CRI-notation dose row → calculator CRI tab (rate + unit prefilled from
       the exact row; concentration is entered by the clinician) */
    const criOpen=e.target.closest(".drug-cri-open");
    if(criOpen){
      e.preventDefault();e.stopPropagation();
      trackEvent("cri_calc_from_dose",{drug:criOpen.dataset.drugLabel||""});
      openClinicalCalculators({
        tab:"cri",
        criRate:parseFloat(criOpen.dataset.criLo),
        criUnit:criOpen.dataset.criUnit||"",
        drugLabel:criOpen.dataset.drugLabel||"",
        doseText:criOpen.dataset.doseText||"",
      });
      return;
    }
    if(e.target.closest("a"))return;if(e.target.closest(".disease-detail.open"))return;const item=e.target.closest(".disease-db-item");if(item)toggleDbItem(item);
  });
  container.addEventListener("keydown",function(e){
    if(e.key==="Enter"||e.key===" "){const item=e.target.closest(".disease-db-item");if(item&&!e.target.closest("a")&&!e.target.closest(".disease-detail.open")){e.preventDefault();toggleDbItem(item);}return;}
    /* Roving arrow navigation between disease rows so a whole list can be scanned
       from the keyboard. Only act when a collapsed row itself is focused — never
       hijack arrows inside an open detail panel or a form field. */
    if(e.key==="ArrowDown"||e.key==="ArrowUp"||e.key==="Home"||e.key==="End"){
      const item=e.target.closest(".disease-db-item");
      if(!item||e.target!==item)return;
      const items=Array.prototype.slice.call(container.querySelectorAll(".disease-db-item"));
      const idx=items.indexOf(item);
      let next;
      if(e.key==="ArrowDown")next=items[idx+1];
      else if(e.key==="ArrowUp")next=items[idx-1];
      else if(e.key==="Home")next=items[0];
      else next=items[items.length-1];
      if(next){e.preventDefault();next.focus();next.scrollIntoView({block:"nearest"});}
    }
  });
}

/* Toggle disease DB item */
function toggleDbItem(el){
  const detail=el.querySelector(".disease-detail");
  if(detail){
    if(detail.classList.contains("open"))_clampDetailPanel(detail);
    const isOpen=detail.classList.toggle("open");
    if(isOpen)_unclampDetailPanel(detail);
    el.setAttribute("aria-expanded",isOpen);
    const nameEl=el.querySelector(".d-name")||el.querySelector(".disease-name");
    const diseaseName=nameEl?(nameEl.textContent||"").trim().substring(0,80):"";
    el.setAttribute("aria-label",isOpen?(currentLang==="ja"?`${diseaseName}を閉じる`:`Close ${diseaseName}`):(currentLang==="ja"?`${diseaseName}の詳細を見る`:`View ${diseaseName} details`));
    if(isOpen){
      /* Accordion: collapse any other open item in the same list so browsing
         stays compact and oriented — one disease at a time. */
      const listEl=el.closest(".disease-db-list");
      if(listEl){
        listEl.querySelectorAll(".disease-db-item[aria-expanded='true']").forEach(other=>{
          if(other===el)return;
          const od=other.querySelector(".disease-detail.open");
          if(od){_clampDetailPanel(od);od.classList.remove("open");}
          other.setAttribute("aria-expanded","false");
          const on=other.querySelector(".d-name")||other.querySelector(".disease-name");
          const onm=on?(on.textContent||"").trim().substring(0,80):"";
          other.setAttribute("aria-label",currentLang==="ja"?`${onm}の詳細を見る`:`View ${onm} details`);
        });
      }
      trackEvent("view_disease_detail",{species:currentSpecies,disease:diseaseName});
      if(!detail.querySelector(".detail-close-btn")){
        const closeBtn=document.createElement("button");
        closeBtn.type="button";
        closeBtn.className="detail-close-btn";
        closeBtn.setAttribute("aria-label",currentLang==="ja"?"閉じる":"Close");
        closeBtn.textContent="\u2715";
        closeBtn.addEventListener("click",e=>{e.stopPropagation();toggleDbItem(el);});
        detail.prepend(closeBtn);
      }
      _addDetailJumpBar(detail);
      requestAnimationFrame(()=>{
        /* One clean scroll to a reading position — NOT the 12s re-anchoring
           watcher. The detail's own markup renders synchronously (so the initial
           target is reachable immediately); the only later growth is the async
           drug tables, which append *below* the header and so never move it. On
           mobile the page itself scrolls, and letting the settle watcher keep
           re-anchoring as those tables streamed in made the page drift up and
           down while the user was trying to read it. */
        scrollToAnchor(el,{settle:false});
        /* Move focus into the panel for screen readers, but never let focus()
           scroll-into-view — that re-introduced the same vertical lurch. */
        const firstFocusable=detail.querySelector("a,button,[tabindex='0']");
        if(firstFocusable)setTimeout(()=>{try{firstFocusable.focus({preventScroll:true});}catch(_){firstFocusable.focus();}},300);
      });
      if(!detail.dataset.drugsLoaded){
        detail.dataset.drugsLoaded="1";
        _loadDbItemDrugs(detail);
      }
      /* Hydrate any server-API treatment-drug placeholders inside this panel */
      if(typeof hydrateTreatmentDrugs==="function")hydrateTreatmentDrugs(detail);
      /* Hydrate drug→diseases placeholders (drug detail panels) */
      if(typeof hydrateDrugDiseases==="function")hydrateDrugDiseases(detail);
      /* Hydrate related-disease navigation chips (computed from shared symptoms) */
      if(typeof hydrateRelatedDiseases==="function")hydrateRelatedDiseases(detail);
      /* Hydrate the disease-specific anesthesia-considerations box (same box
         the checker results show — contraindicated agents with one-tap drug
         links). Lazily fetched: the rules JSON loads once on first expansion. */
      if(typeof hydrateAnesthesiaConsiderations==="function")hydrateAnesthesiaConsiderations(detail);
      /* Hydrate the drug → emergency-protocols reverse link (only when at
         least one protocol's key_drugs resolve back to this formulary id). */
      if(typeof hydrateEmergencyFromDrug==="function")hydrateEmergencyFromDrug(detail);
    }
  }
}

/* In-panel section jump bar (2026-10 第71弾): on a phone the treatment and
   prognosis sections of an expanded disease sit several screens below the
   header (description → pathophysiology → causes come first). A row of chips
   jumps straight to each labelled section with the same sticky-header-aware
   scroll the tabs use. Built only from sections actually present, once.
   2026-10 第72弾: drug panels too — the species dose cards sit below
   mechanism / side effects / contraindications / routes / interactions, so a
   phone user had to scroll several screens to reach the dose they came for. */
/* スマホでパネル内に貼り付いたジャンプバーが画面上部を覆う高さ（sticky でない
   デスクトップでは0）。セクション着地をバーの下にずらすのに使う。 */
function _jumpBarOverlay(bar){
  try{
    if(!bar||getComputedStyle(bar).position!=="sticky")return 0;
    return Math.round(bar.getBoundingClientRect().height)+4;
  }catch(_){return 0;}
}

function _addDetailJumpBar(detail){
  if(!detail||detail.querySelector(".detail-jump-bar"))return;
  const targets=detail.querySelectorAll("[data-jump]");
  if(targets.length<2)return;
  const labels={treatment:["💊 治療","💊 Treatment"],prognosis:["📈 予後","📈 Prognosis"],prevention:["🛡️ 予防","🛡️ Prevention"],diagnosis:["🔬 診断","🔬 Diagnosis"],signs:["🩺 臨床徴候","🩺 Signs"],dosage:["💊 動物種別用量","💊 Dosage"],contra:["⛔ 禁忌","⛔ Contraindications"],interactions:["🔄 相互作用","🔄 Interactions"],drugs:["💉 関連薬品","💉 Related drugs"],emsteps:["🚨 対応手順","🚨 Steps"],emdrugs:["💊 主要薬剤・用量","💊 Key drug doses"],emmonitor:["📊 モニタリング","📊 Monitoring"],anesdrugs:["💉 薬品・用量","💉 Drugs & doses"],monitor:["📊 モニタリング","📊 Monitoring"],refs:["📚 参考文献","📚 References"]};
  /* 2026-10 第73弾: 長い治療プロトコルの末尾にある「治療に関連する薬品」チップ群
     （→薬品詳細・相互作用チェック）へも1タップで（スマホで治療文を数画面
     スクロールしなくてよい）。チップ群は非同期にハイドレートされるため
     クリック時に再取得する。 */
  /* 2026-10 第74弾: 救急プロトコルも — 手順が長く、分単位で必要な主要薬剤の
     用量が数画面下にあった（スマホ）。 */
  const order=["treatment","drugs","diagnosis","signs","prognosis","prevention","dosage","contra","interactions","emdrugs","emsteps","emmonitor"];
  /* 2026-10 第75弾: 麻酔プロトコル（長い注記の下に薬品表・モニタリング表・参考文献）にも同じジャンプバー。 */
  order.push("anesdrugs","monitor","refs");
  const bar=document.createElement("nav");
  bar.className="detail-jump-bar";
  bar.setAttribute("aria-label",currentLang==="ja"?"セクションへ移動":"Jump to section");
  order.forEach(key=>{
    let dt=key==="drugs"?detail.querySelector(".treatment-drugs-section"):detail.querySelector(`[data-jump="${key}"]`);
    if(!dt)return;
    /* Drug panels: land on the currently selected species' dose card when
       present — that is the one line a vet opened the drug to read. */
    if(key==="dosage"){const hl=detail.querySelector(".drug-species-highlight");if(hl)dt=hl;}
    const b=document.createElement("button");
    b.type="button";
    b.className="detail-jump-chip";
    b.textContent=labels[key][currentLang==="ja"?0:1];
    b.addEventListener("click",e=>{
      e.preventDefault();e.stopPropagation();
      if(key==="drugs")dt=detail.querySelector(".treatment-drugs-section")||dt;
      scrollToAnchor(dt,{settle:false,extraOffset:_jumpBarOverlay(bar)});
      trackEvent("detail_section_jump",{section:key});
    });
    bar.appendChild(b);
  });
  /* 2026-10 第80弾: スマホではバーがパネル内に貼り付く（sticky）ため、深く読み進めた
     後もセクション間を1タップで移動できる。カード先頭（疾患名・閉じるボタン）へ戻る
     チップも末尾に置く — 長い治療文の途中から上へ数画面スクロールしなくてよい。 */
  if(bar.children.length){
    const top=document.createElement("button");
    top.type="button";
    top.className="detail-jump-chip detail-jump-top";
    top.textContent=currentLang==="ja"?"⬆ 先頭":"⬆ Top";
    top.addEventListener("click",e=>{
      e.preventDefault();e.stopPropagation();
      scrollToAnchor(detail.parentElement||detail,{settle:false});
      trackEvent("detail_section_jump",{section:"top"});
    });
    bar.appendChild(top);
  }
  const anchor=detail.querySelector(".detail-close-btn");
  if(anchor&&anchor.nextSibling)detail.insertBefore(bar,anchor.nextSibling);else detail.prepend(bar);
}

/* Fill .drug-emergency-slot placeholders inside an expanded drug detail with
   a one-tap "emergency protocols using this drug" button. The emergency data
   is fetched once (ensureEmergencyData); the button renders ONLY when at
   least one protocol's key_drugs link back to this formulary id, so it can
   never dead-end. Closes the loop opened by the emergency→drug linkifier
   (第26弾) the same way the drug→anesthesia link (第13弾) closed that one. */
function hydrateEmergencyFromDrug(root){
  const slots=(root||document).querySelectorAll(".drug-emergency-slot[data-drug-id]");
  if(!slots.length)return;
  if(typeof ensureEmergencyData!=="function")return;
  ensureEmergencyData().then(protos=>{
    if(!protos||!protos.length)return;
    slots.forEach(slot=>{
      if(slot.dataset.hydrated)return;
      slot.dataset.hydrated="1";
      /* link_name is the formulary's canonical ENGLISH name (see
         emergency_api._resolve_key_drug_links) — match on that, not the id. */
      const nameEn=slot.dataset.drugNameEn||"";
      if(!nameEn)return;
      const n=protos.filter(p=>(p.key_drugs||[]).some(kd=>kd.link_name===nameEn)).length;
      if(!n)return;
      const label=currentLang==="ja"
        ?`\u{1F6A8} この薬品を使う緊急対応プロトコルを見る（${n}件）`
        :`\u{1F6A8} View emergency protocols using this drug (${n})`;
      slot.innerHTML=`<button type="button" class="drug-emergency-protocols-link" data-drug-id="${escapeHtml(slot.dataset.drugId||"")}" data-drug-name-en="${escapeHtml(nameEn)}" data-drug-label="${escapeHtml(slot.dataset.drugLabel||"")}">${label}</button>`;
    });
  });
}

/* Fill .anes-considerations-slot placeholders inside an expanded disease-DB
   detail panel with renderAnesthesiaConsiderations() output. The rules JSON is
   fetched once (ensureAnesthesiaContraRules); if the fetch is still in flight
   on first expansion we poll briefly and fill when it lands. Slots whose
   disease matches no rule stay empty (renderer returns ""). */
function hydrateAnesthesiaConsiderations(root){
  const slots=(root||document).querySelectorAll(".anes-considerations-slot[data-anes='1']");
  if(!slots.length)return;
  if(typeof ensureAnesthesiaContraRules==="function")ensureAnesthesiaContraRules();
  const fill=attempt=>{
    if(!anesthesiaContraRules||!anesthesiaContraRules.length){
      if(attempt<20)setTimeout(()=>fill(attempt+1),250);
      return;
    }
    slots.forEach(slot=>{
      if(slot.dataset.anes!=="1")return;
      slot.dataset.anes="0";
      slot.innerHTML=renderAnesthesiaConsiderations({name:slot.dataset.dn||"",name_ja:slot.dataset.dnja||""});
    });
  };
  fill(0);
}

/* Load and display related drugs for a disease DB item */
function _loadDbItemDrugs(detail){
  const treatmentDd=detail.querySelectorAll("dd");
  let treatmentText="";
  /* Treatment is the 5th <dd> (index 4) in the <dl> */
  const dl=detail.querySelector("dl");
  if(dl){
    const dts=dl.querySelectorAll("dt");
    dts.forEach((dt,i)=>{
      const ddList=dl.querySelectorAll("dd");
      if(dt.textContent.includes(t("dtTreatment"))&&ddList[i])treatmentText=ddList[i].textContent;
    });
  }
  if(!treatmentText)return;
  const lowerText=treatmentText.toLowerCase();

  function doMatch(){
    if(!allDrugs.length)return;
    const matched=[];
    for(const dr of allDrugs){
      const name=dr.name||"";
      const nameJa=dr.name_ja||"";
      if((name&&lowerText.includes(name.toLowerCase()))||(nameJa&&lowerText.includes(nameJa))){
        const entry={name,name_ja:nameJa,id:dr.id||"",category:dr.category||""};
        const si=(dr.species_info||{})[currentSpecies];
        if(si){entry.dosage=si.dosage||"";entry.dosage_ja=si.dosage_ja||"";entry.safe=si.safe;entry.notes=si.notes||"";entry.notes_ja=si.notes_ja||"";}
        matched.push(entry);
        if(matched.length>=10)break;
      }
    }
    if(!matched.length)return;
    const container=document.createElement("div");
    container.style.cssText="margin-top:10px;border-top:1px solid var(--gray-200);padding-top:10px";
    container.innerHTML=renderMentionedDrugs({mentioned_drugs:matched});
    detail.appendChild(container);
  }

  if(allDrugs.length>0){doMatch();return;}
  const skeleton=document.createElement("div");
  skeleton.className="drug-loading-skeleton";
  skeleton.innerHTML='<div class="skeleton skeleton-card" style="height:40px;margin-top:10px"></div>';
  detail.appendChild(skeleton);
  fetchWithTimeout("/api/drugs").then(r=>r.json()).then(data=>{
    skeleton.remove();
    if(!allDrugs.length){allDrugs=data.drugs||[];}
    doMatch();
  }).catch(()=>{skeleton.remove();});
}

/* Debounce utility */
function debounce(fn,ms){let t;return function(...a){clearTimeout(t);t=setTimeout(()=>fn.apply(this,a),ms);};}

/* Search text highlight */
function highlightMatch(text,query){
  if(!query||!text)return escapeHtml(text);
  const safe=escapeHtml(text);
  const escaped=query.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");
  return safe.replace(new RegExp(`(${escaped})`,"gi"),'<mark class="search-highlight">$1</mark>');
}

/* ===== UI/UX Enhancements ===== */

/* --- Header shadow on scroll --- */
(function(){
  let ticking=false;
  const header=document.querySelector(".header");
  if(!header)return;
  window.addEventListener("scroll",()=>{
    if(!ticking){requestAnimationFrame(()=>{header.classList.toggle("scrolled",window.scrollY>10);ticking=false;});ticking=true;}
  },{passive:true});
})();

/* --- Scroll-to-top button with progress ring --- */
(function(){
  const btn=document.createElement("button");
  btn.type="button";
  btn.className="scroll-top";
  btn.setAttribute("aria-label",currentLang==="ja"?"ページの先頭へ":"Scroll to top");
  btn.innerHTML='<svg class="scroll-progress-ring" viewBox="0 0 36 36"><circle cx="18" cy="18" r="16" fill="none" stroke="rgba(255,255,255,.2)" stroke-width="2"/><circle class="scroll-progress-arc" cx="18" cy="18" r="16" fill="none" stroke="var(--green)" stroke-width="2" stroke-linecap="round" stroke-dasharray="100.53" stroke-dashoffset="100.53" transform="rotate(-90 18 18)"/></svg><span class="scroll-arrow">\u2191</span>';
  document.body.appendChild(btn);
  const arc=btn.querySelector(".scroll-progress-arc");
  const circ=2*Math.PI*16;
  let ticking=false;
  window.addEventListener("scroll",()=>{
    if(!ticking){requestAnimationFrame(()=>{
      const scrollH=document.documentElement.scrollHeight-window.innerHeight;
      const pct=scrollH>0?Math.min(window.scrollY/scrollH,1):0;
      btn.classList.toggle("visible",window.scrollY>400);
      /* 長い一覧・結果の途中では「現在タブの検索欄へ」、検索欄より上では「ページ先頭へ」
         （2026-10 第70弾 — スマホで数百件の一覧から検索欄まで戻るのが負担だった） */
      const lt=_scrollTopLandingTarget();
      btn.setAttribute("aria-label",lt?(currentLang==="ja"?"検索欄へ戻る":"Back to search"):(currentLang==="ja"?"ページの先頭へ":"Scroll to top"));
      btn.classList.toggle("to-search",!!lt);
      /* Cookie同意バナー表示中はバナーの上に退避（タップが遮られないように）。
         position:fixed 要素は offsetParent が常に null のため display と rect で判定 */
      const banner=document.getElementById("cookieConsent");
      const bRect=banner&&!banner.hidden&&getComputedStyle(banner).display!=="none"?banner.getBoundingClientRect():null;
      if(bRect&&bRect.height>0&&bRect.top<window.innerHeight)btn.style.setProperty("bottom",Math.round(window.innerHeight-bRect.top+12)+"px","important");
      else btn.style.removeProperty("bottom");
      if(arc)arc.style.strokeDashoffset=circ*(1-pct);
      const rp=document.getElementById("readingProgress");
      if(rp)rp.style.width=(pct*100)+"%";
      ticking=false;
    });ticking=true;}
  },{passive:true});
  btn.addEventListener("click",()=>{
    haptic(10);
    const lt=_scrollTopLandingTarget();
    if(lt){scrollToAnchor(lt);trackEvent("jump_to_search",{view:currentView});}
    else window.scrollTo({top:0,behavior:"smooth"});
  });
})();
/* 現在タブの着地点（検索欄等）が画面上方に十分離れていれば返す（それ以外は null） */
function _scrollTopLandingTarget(){
  const t=_navLandingTarget(currentView);
  if(!t||t.offsetParent===null)return null;
  return t.getBoundingClientRect().top< -60?t:null;
}

/* --- Fade-in sections on scroll --- */
(function(){
  const sections=document.querySelectorAll(".species-section,.main-content,.sponsor-section,.references,.landing-chat");
  sections.forEach(s=>s.classList.add("fade-in-section"));
  const observer=new IntersectionObserver(entries=>{
    entries.forEach(e=>{if(e.isIntersecting){e.target.classList.add("visible");observer.unobserve(e.target);}});
  },{threshold:0.08,rootMargin:"0px 0px -40px 0px"});
  sections.forEach(s=>observer.observe(s));
})();

/* --- Stagger species card animation --- */
const _origRenderSpeciesGrid=renderSpeciesGrid;
renderSpeciesGrid=function(){
  _origRenderSpeciesGrid();
  document.querySelectorAll(".species-card").forEach((c,i)=>{c.style.animationDelay=`${i*40}ms`;});
};

/* --- Dark mode removed for better mobile readability --- */

/* --- Toast utility --- */
/* --- PWA Install prompt (A2HS) --- */
(function(){
  let deferredPrompt=null;
  window.addEventListener("beforeinstallprompt",e=>{
    e.preventDefault();deferredPrompt=e;
    if(lsGet("vetdict-pwa-dismissed"))return;
    setTimeout(()=>{if(!deferredPrompt)return;
      let banner=document.getElementById("pwaInstallBanner");
      if(banner)return;
      banner=document.createElement("div");banner.id="pwaInstallBanner";banner.className="pwa-install-banner";
      const isJa=typeof currentLang!=="undefined"&&currentLang==="ja";
      banner.innerHTML=`<span class="pwa-icon">📲</span><span class="pwa-text">${isJa?"VetDictをアプリとしてインストール":"Install VetDict as an app"}</span><button class="pwa-install-btn">${isJa?"インストール":"Install"}</button><button class="pwa-dismiss-btn" aria-label="Dismiss">✕</button>`;
      document.body.appendChild(banner);
      requestAnimationFrame(()=>banner.classList.add("visible"));
      const removeBanner=()=>{banner.classList.remove("visible");setTimeout(()=>banner.remove(),300);};
      banner.querySelector(".pwa-install-btn").addEventListener("click",()=>{
        removeBanner();deferredPrompt.prompt();
        deferredPrompt.userChoice.then(c=>{if(c.outcome==="accepted"){lsSet("vetdict-pwa-dismissed","1");}deferredPrompt=null;});
      });
      banner.querySelector(".pwa-dismiss-btn").addEventListener("click",()=>{
        removeBanner();lsSet("vetdict-pwa-dismissed","1");
      });
    },5000);
  });
  window.addEventListener("appinstalled",()=>{const b=document.getElementById("pwaInstallBanner");if(b)b.remove();});
})();

const _toastQueue=[];let _toastBusy=false;const _TOAST_MAX_QUEUE=5;
/* showToast(msg, type, duration, action?)
   action: optional {label, onClick} — renders an action button (e.g., "Undo") */
function showToast(msg,type,duration,action){
  type=type||"";duration=duration||(action?5000:2500);
  if(_toastQueue.length>=_TOAST_MAX_QUEUE)_toastQueue.shift();
  _toastQueue.push({msg,type,duration,action});
  if(!_toastBusy)_drainToastQueue();
}
function _drainToastQueue(){
  if(!_toastQueue.length){_toastBusy=false;return;}
  _toastBusy=true;
  const{msg,type,duration,action}=_toastQueue.shift();
  const icons={success:"✓",error:"✕",warning:"⚠",info:"ℹ"};
  let toast=document.getElementById("vetdictToast");
  if(!toast){
    toast=document.createElement("div");
    toast.id="vetdictToast";
    toast.className="toast";
    toast.setAttribute("role","status");
    toast.setAttribute("aria-live","polite");
    toast.setAttribute("aria-atomic","true");
    document.body.appendChild(toast);
  }
  if(type==="error"){toast.setAttribute("role","alert");toast.setAttribute("aria-live","assertive");}
  else{toast.setAttribute("role","status");toast.setAttribute("aria-live","polite");}
  const icon=icons[type]?"<span class=\"toast-icon\" aria-hidden=\"true\">"+icons[type]+"</span>":"";
  const actionHtml=action&&action.label?`<button type="button" class="toast-action">${escapeHtml(action.label)}</button>`:"";
  toast.innerHTML=icon+"<span class=\"toast-msg\">"+escapeHtml(msg)+"</span>"+actionHtml;
  toast.className="toast"+(type?" "+type:"")+(action?" toast-with-action":"");
  if(action&&action.onClick){
    const btn=toast.querySelector(".toast-action");
    if(btn)btn.addEventListener("click",()=>{
      try{action.onClick();}catch(e){debugError("toast action onClick failed",e);}
      clearTimeout(toast._timer);
      toast.classList.remove("show");
      setTimeout(_drainToastQueue,200);
    },{once:true});
  }
  requestAnimationFrame(()=>toast.classList.add("show"));
  clearTimeout(toast._timer);
  toast._timer=setTimeout(()=>{toast.classList.remove("show");setTimeout(_drainToastQueue,300);},duration);
}
// === multidisease-combinations.js ===
/**
 * Disease Combinations Component
 * Renders pairwise/triple disease combination hypotheses with confidence bars.
 */

/**
 * Render disease combinations section
 * @param {Array} combinations - Array of disease combination objects
 * @returns {HTMLElement}
 */
function renderCombinations(combinations) {
  const section = document.createElement('div');
  section.className = 'multidisease-combinations';

  const title = document.createElement('div');
  title.className = 'combinations-title';
  title.textContent = t('mdCombinations');
  section.appendChild(title);

  combinations.forEach((combo, index) => {
    const item = document.createElement('div');
    item.className = 'combination-item';
    if (index === 0) item.classList.add('selected');
    item.setAttribute('data-combo-id', index);
    item.setAttribute('role', 'button');
    item.setAttribute('tabindex', '0');

    // Disease names
    const diseaseDiv = document.createElement('div');
    diseaseDiv.className = 'combination-diseases';

    combo.diseases.forEach((disease, idx) => {
      if (idx > 0) {
        const connector = document.createElement('span');
        connector.className = 'combination-connector';
        connector.textContent = '+';
        diseaseDiv.appendChild(connector);
      }

      const badge = document.createElement('span');
      badge.className = 'disease-badge';
      if (idx === 0) badge.classList.add('primary');
      badge.textContent = disease;
      diseaseDiv.appendChild(badge);
    });

    item.appendChild(diseaseDiv);

    // Confidence
    if (combo.combined_confidence !== undefined) {
      const confidence = document.createElement('div');
      confidence.className = 'combination-confidence';
      const percentage = (combo.combined_confidence * 100).toFixed(1);
      confidence.textContent = `Combined Confidence: ${percentage}%`;

      const bar = document.createElement('div');
      bar.className = 'confidence-bar';

      const fill = document.createElement('div');
      fill.className = 'confidence-fill';
      fill.style.width = `${combo.combined_confidence * 100}%`;
      bar.appendChild(fill);

      item.appendChild(confidence);
      item.appendChild(bar);
    }

    // Metadata
    if (combo.intersection_size !== undefined) {
      const meta = document.createElement('div');
      meta.className = 'combination-meta';
      meta.textContent = `Shared symptoms: ${combo.intersection_size}`;
      item.appendChild(meta);
    }

    section.appendChild(item);
  });

  return section;
}

// === multidisease-ambiguity.js ===
/**
 * Ambiguity Analysis Component
 * Renders ambiguous symptom indicators and resolution recommendations.
 */

/**
 * Render ambiguity analysis section
 * @param {Object} analysis - Ambiguity analysis data from API
 * @returns {HTMLElement}
 */
function renderAmbiguityAnalysis(analysis) {
  const section = document.createElement('div');
  section.className = 'ambiguity-section';

  const title = document.createElement('div');
  title.className = 'ambiguity-title';
  title.textContent = t('mdAmbiguous');
  section.appendChild(title);

  if (
    analysis.high_ambiguity_symptoms &&
    analysis.high_ambiguity_symptoms.length > 0
  ) {
    const itemsDiv = document.createElement('div');
    itemsDiv.className = 'ambiguity-items';

    analysis.high_ambiguity_symptoms.forEach((symptom) => {
      const item = document.createElement('span');
      item.className = 'ambiguous-symptom';
      item.textContent = symptom.symptom_id;

      if (symptom.ambiguity_score !== undefined) {
        const score = document.createElement('span');
        score.className = 'ambiguity-score';
        score.textContent = (symptom.ambiguity_score * 100).toFixed(0);
        item.appendChild(score);
      }

      itemsDiv.appendChild(item);
    });

    section.appendChild(itemsDiv);
  }

  // Recommendations
  if (analysis.recommendations) {
    const recommendations = Object.entries(analysis.recommendations);
    if (recommendations.length > 0) {
      const recDiv = document.createElement('div');
      recDiv.className = 'user-guidance';
      recDiv.innerHTML = `
        <div class="guidance-title">${escapeHtml(t('mdRecommendations'))}</div>
        <ul style="margin-left: 16px; margin-top: 4px;">
          ${recommendations
            .map(([key, value]) => `<li>${escapeHtml(String(value))}</li>`)
            .join('')}
        </ul>
      `;
      section.appendChild(recDiv);
    }
  }

  return section;
}

// === multidisease-confidence.js ===
/**
 * Confidence Breakdown Component
 * Renders per-disease confidence bars and final combined confidence.
 */

/**
 * Render confidence breakdown section
 * @param {Object} breakdown - Confidence breakdown data from API
 * @returns {HTMLElement}
 */
function renderConfidenceBreakdown(breakdown) {
  const section = document.createElement('div');
  section.className = 'confidence-breakdown';

  const title = document.createElement('div');
  title.className = 'breakdown-title';
  title.textContent = t('mdConfidence');
  section.appendChild(title);

  // Individual confidences
  if (breakdown.individual_confidences) {
    Object.entries(breakdown.individual_confidences).forEach(
      ([disease, score]) => {
        const item = document.createElement('div');
        item.className = 'breakdown-item';

        const label = document.createElement('div');
        label.className = 'breakdown-label';
        label.innerHTML = `
          <span>${escapeHtml(String(disease))}</span>
          <span class="breakdown-percentage">${(score * 100).toFixed(1)}%</span>
        `;
        item.appendChild(label);

        const bar = document.createElement('div');
        bar.className = 'breakdown-bar';
        const fill = document.createElement('div');
        fill.className = 'breakdown-fill';
        fill.style.width = `${score * 100}%`;
        bar.appendChild(fill);
        item.appendChild(bar);

        section.appendChild(item);
      }
    );
  }

  // Final confidence
  if (breakdown.final_confidence !== undefined) {
    const finalDiv = document.createElement('div');
    finalDiv.style.marginTop = '10px';
    finalDiv.style.paddingTop = '10px';
    finalDiv.style.borderTop = '1px solid #d1fae5';

    const finalLabel = document.createElement('div');
    finalLabel.className = 'breakdown-label';
    finalLabel.innerHTML = `
      <span style="font-weight: 700;">Final Combined Confidence</span>
      <span class="breakdown-percentage" style="color: #16a34a;">
        ${(breakdown.final_confidence * 100).toFixed(1)}%
      </span>
    `;
    finalDiv.appendChild(finalLabel);

    section.appendChild(finalDiv);
  }

  return section;
}

// === multidisease-questions.js ===
/**
 * Clarifying Questions Component
 * Renders ranked discriminative questions with language support.
 */

/**
 * Render clarifying questions section
 * @param {Array} questions - Array of question objects from API
 * @returns {HTMLElement}
 */
function renderClarifyingQuestions(questions) {
  const section = document.createElement('div');
  section.className = 'clarifying-questions';

  const title = document.createElement('div');
  title.className = 'questions-title';
  title.textContent = t('mdClarifying');
  section.appendChild(title);

  const list = document.createElement('div');
  list.className = 'question-list';

  questions.forEach((q) => {
    const item = document.createElement('button');
    item.type = 'button';
    item.className = 'question-item';
    item.setAttribute('data-question-id', q.question.question_id);
    item.setAttribute('data-ranking-score', q.ranking_score);

    if (q.ranking_score > 0.8) {
      item.classList.add('recommended');
    }

    const questionText = document.createElement('span');
    questionText.className = 'question-text';
    const lang =
      typeof currentLang !== 'undefined' && currentLang === 'ja'
        ? q.question.text_ja
        : q.question.text_en;
    questionText.textContent = lang || q.question.text_en || q.question.text_ja;

    const meta = document.createElement('div');
    meta.className = 'question-meta';
    meta.innerHTML = `
      <span>${q.explanation || ''}</span>
      <span class="question-score">${(q.ranking_score * 100).toFixed(0)}%</span>
    `;

    item.appendChild(questionText);
    item.appendChild(meta);
    list.appendChild(item);
  });

  section.appendChild(list);
  return section;
}

// === multidisease-guidance.js ===
/**
 * User Guidance Component
 * Renders diagnostic guidance text with language support.
 */

/**
 * Render user guidance section
 * @param {Object} analysis - Analysis data containing explanation_en/explanation_ja
 * @returns {HTMLElement}
 */
function renderUserGuidance(analysis) {
  const guidance = document.createElement('div');
  guidance.className = 'user-guidance';

  const title = document.createElement('div');
  title.className = 'guidance-title';
  title.textContent = t('mdGuidance');
  guidance.appendChild(title);

  const text = document.createElement('div');
  text.className = 'guidance-text';

  const icon = document.createElement('span');
  icon.className = 'guidance-icon';
  icon.textContent = '\u2192'; // →

  const content = document.createElement('span');
  const lang =
    typeof currentLang !== 'undefined' && currentLang === 'ja'
      ? analysis.explanation_ja
      : analysis.explanation_en;
  content.textContent =
    lang ||
    'Review the disease combinations and answer clarifying questions to narrow down the diagnosis.';

  text.appendChild(icon);
  text.appendChild(content);
  guidance.appendChild(text);

  return guidance;
}

// === multidisease-ui.js ===
/**
 * Multi-Disease Diagnostic UI Handler (Orchestrator)
 * Phase 6 Stage 9: Frontend Integration
 *
 * Coordinates component modules:
 * - multidisease-combinations.js  (renderCombinations)
 * - multidisease-ambiguity.js     (renderAmbiguityAnalysis)
 * - multidisease-confidence.js    (renderConfidenceBreakdown)
 * - multidisease-questions.js     (renderClarifyingQuestions)
 * - multidisease-guidance.js      (renderUserGuidance)
 */

class MultiDiseaseUIHandler {
  constructor() {
    this.currentAnalysis = null;
    this.apiEndpoint = '/api/multidisease/analyze';
    this.containerSelector = '.multidisease-ui-container';
  }

  /**
   * Initialize multi-disease UI components
   */
  init() {
    this.setupEventListeners();
    this.observeSymptomChanges();
  }

  /**
   * Setup event listeners for interactive elements
   */
  setupEventListeners() {
    document.addEventListener('click', (e) => {
      if (e.target.closest('.combination-item')) {
        this.onCombinationSelected(e.target.closest('.combination-item'));
      }
      if (e.target.closest('.question-item')) {
        this.onQuestionSelected(e.target.closest('.question-item'));
      }
    });
  }

  /**
   * Observe changes to selected symptoms and trigger analysis
   */
  observeSymptomChanges() {
    const selectedSymptoms = document.querySelector('.selected-symptoms');
    if (!selectedSymptoms) return;

    const observer = new MutationObserver(() => {
      clearTimeout(this.analysisTimeout);
      this.analysisTimeout = setTimeout(() => {
        this.performMultiDiseaseAnalysis();
      }, 500);
    });

    observer.observe(selectedSymptoms, {
      childList: true,
      subtree: true,
    });
  }

  /**
   * Perform multi-disease analysis via API
   */
  async performMultiDiseaseAnalysis() {
    const symptoms = this.getSelectedSymptoms();
    const diseases = this.getSuspectedDiseases();

    if (symptoms.length < 2 || diseases.length < 2) {
      this.clearMultiDiseaseUI();
      return;
    }

    this.showLoading();

    try {
      const response = await fetch(this.apiEndpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          symptom_ids: symptoms,
          suspected_diseases: diseases,
        }),
      });

      if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
      }

      const data = await response.json();
      this.currentAnalysis = data;
      this.renderMultiDiseaseUI(data);
    } catch (error) {
      debugError("Multi-disease analysis error:",error);
      this.showError(`Analysis failed: ${error.message}`);
    }
  }

  /**
   * Get list of selected symptoms
   */
  getSelectedSymptoms() {
    const items = document.querySelectorAll(
      '.symptom-item[aria-checked="true"]'
    );
    return Array.from(items).map(
      (item) => item.getAttribute('data-symptom-id') || item.textContent.trim()
    );
  }

  /**
   * Get list of suspected diseases
   */
  getSuspectedDiseases() {
    return [];
  }

  /**
   * Render complete multi-disease UI using component functions
   */
  renderMultiDiseaseUI(analysis) {
    const container = this.getOrCreateContainer();
    container.innerHTML = '';

    if (!analysis.multidisease_mode_enabled) {
      return;
    }

    // Mode badge
    container.appendChild(this.createModeBadge());

    // Disease combinations (from multidisease-combinations.js)
    if (analysis.combinations && analysis.combinations.length > 0) {
      container.appendChild(renderCombinations(analysis.combinations));
    }

    // Ambiguity analysis (from multidisease-ambiguity.js)
    if (analysis.ambiguity_analysis) {
      container.appendChild(renderAmbiguityAnalysis(analysis.ambiguity_analysis));
    }

    // Confidence breakdown (from multidisease-confidence.js)
    if (analysis.confidence_breakdown) {
      container.appendChild(renderConfidenceBreakdown(analysis.confidence_breakdown));
    }

    // Clarifying questions (from multidisease-questions.js)
    if (analysis.next_questions && analysis.next_questions.length > 0) {
      container.appendChild(renderClarifyingQuestions(analysis.next_questions));
    }

    // User guidance (from multidisease-guidance.js)
    if (analysis.explanation_en || analysis.explanation_ja) {
      container.appendChild(renderUserGuidance(analysis));
    }
  }

  /**
   * Create multi-disease mode badge
   */
  createModeBadge() {
    const badge = document.createElement('div');
    badge.className = 'multidisease-badge';
    badge.textContent = t('mdActive');
    return badge;
  }

  /**
   * Get or create UI container
   */
  getOrCreateContainer() {
    let container = document.querySelector(this.containerSelector);
    if (!container) {
      const insertAfter = document.querySelector('.chat-container') ||
        document.querySelector('.diagnosis-section');
      container = document.createElement('div');
      container.className = 'multidisease-ui-container';
      if (insertAfter) {
        insertAfter.parentNode.insertBefore(container, insertAfter.nextSibling);
      } else {
        document.body.appendChild(container);
      }
    }
    return container;
  }

  /**
   * Show loading state
   */
  showLoading() {
    const container = this.getOrCreateContainer();
    container.innerHTML = `
      <div class="multidisease-loading">
        <span class="spinner"></span>
        <span>${escapeHtml(t('mdAnalyzing'))}</span>
      </div>
    `;
  }

  /**
   * Show error state
   */
  showError(message) {
    const container = this.getOrCreateContainer();
    container.innerHTML = `
      <div class="multidisease-error">
        <div class="error-title">Analysis Error</div>
        <p>${message}</p>
      </div>
    `;
  }

  /**
   * Clear multi-disease UI
   */
  clearMultiDiseaseUI() {
    const container = document.querySelector(this.containerSelector);
    if (container) {
      container.innerHTML = '';
    }
  }

  /**
   * Handle combination selection
   */
  onCombinationSelected(element) {
    document.querySelectorAll('.combination-item').forEach((item) => {
      item.classList.remove('selected');
    });
    element.classList.add('selected');
    const comboId = element.getAttribute('data-combo-id');
    // combo selection handled via data attribute
  }

  /**
   * Handle question selection
   */
  onQuestionSelected(element) {
    const questionId = element.getAttribute('data-question-id');
    const questionText = element.querySelector('.question-text').textContent;

    const chatInput = document.getElementById('chatInput');
    if (chatInput) {
      chatInput.value = questionText;
    }
    // question selection handled via input injection
  }
}

/**
 * Initialize multi-disease UI when DOM is ready
 */
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => {
    window.multiDiseaseUI = new MultiDiseaseUIHandler();
    window.multiDiseaseUI.init();
  });
} else {
  window.multiDiseaseUI = new MultiDiseaseUIHandler();
  window.multiDiseaseUI.init();
}

/**
 * Expose API for manual triggering
 */
function triggerMultiDiseaseAnalysis() {
  if (window.multiDiseaseUI) {
    window.multiDiseaseUI.performMultiDiseaseAnalysis();
  }
}

