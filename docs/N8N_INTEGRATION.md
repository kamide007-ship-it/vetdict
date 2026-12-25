# VetDict × n8n × AI 連携ガイド

VetDict と Claude API を **n8n**（ワークフロー自動化ツール）経由で接続するためのセットアップガイドです。

## なぜ n8n を挟むのか

VetDict には既にアプリ内の AI 症状抽出（`VETDICT_USE_AI_SYMPTOM_EXTRACTION`）がありますが、
n8n 層には別の役割があります:

- **プロンプト・モデルをデプロイなしで編集できる** — セカンドオピニオンの文面調整・モデル変更は
  n8n の画面上で完結し、Render への再デプロイが不要
- **Anthropic API キーが VetDict / Render に存在しない** — キーは n8n のクレデンシャルストアにのみ保存
- **後続ノードを自由に追加できる** — Google Sheets への症例ログ、Slack/メール通知、
  複数モデルの比較など、ワークフローとして拡張可能
- **定期実行** — 週次の診断精度ダイジェスト（フィードバック集計 → Claude 分析 → メール）

## 全体像

```
┌─ 機能1: AIセカンドオピニオン（同期） ─────────────────────────────┐
│ ブラウザ(🤖ボタン) → VetDict /api/n8n/second-opinion                │
│   → n8n Webhook（X-VetDict-Token 検証）                             │
│   → Claude Messages API（claude-opus-5-6）                          │
│   → 参考意見を返却 → 結果画面に表示                                 │
└──────────────────────────────────────────────────────────────┘
┌─ 機能2: 症例フィードバックループ（精度改善） ─────────────────────┐
│ ブラウザ(✓この疾患で確定した) → /api/n8n/case-feedback              │
│   → SQLite (instance/case_feedback.db) に記録（PIIなし）            │
│   → （任意）N8N_FEEDBACK_URL へも転送                               │
│ n8n 定期ワークフロー（週次）                                        │
│   → GET /api/n8n/feedback-export（X-VetDict-Token 必須）            │
│   → Claude が取りこぼし疾患を分析 → 改善候補をメールで受け取る      │
└──────────────────────────────────────────────────────────────┘
```

## セットアップ手順

### 1. n8n を用意する

- [n8n Cloud](https://n8n.io)（最も簡単）または自己ホスト（Docker 等）
- どちらでも可。Webhook の公開 URL が得られればよい

### 2. ワークフローをインポートする

`docs/n8n/` の 2 ファイルを n8n の「Import from File」で取り込みます:

| ファイル | 機能 |
|---|---|
| `vetdict_second_opinion.json` | 鑑別結果への AI セカンドオピニオン（Webhook 同期応答） |
| `vetdict_weekly_accuracy_digest.json` | 週次の診断精度ダイジェスト（Schedule → export → Claude → メール） |

### 3. n8n 側でクレデンシャルを作成する（キーをソースに書かない）

1. **VetDict shared secret**（Header Auth）
   - Header 名: `X-VetDict-Token`
   - 値: 長いランダム文字列を生成（例: `openssl rand -hex 32`）
2. **Anthropic API key**（Header Auth）
   - Header 名: `x-api-key`
   - 値: [platform.claude.com](https://platform.claude.com) で発行した API キー
3. 週次ダイジェスト用に **SMTP**（またはお好みの通知ノードに差し替え）

各ノードの `REPLACE_ME` クレデンシャルを上記に差し替え、ワークフローを **Active** にします。

### 4. Render（VetDict 側）の環境変数を設定する

Render ダッシュボード → Environment で設定（**ソースコードには書かない**）:

| 環境変数 | 必須 | 値 |
|---|---|---|
| `N8N_SECOND_OPINION_URL` | セカンドオピニオンに必須 | n8n Webhook の Production URL（例: `https://xxx.app.n8n.cloud/webhook/vetdict-second-opinion`） |
| `N8N_SHARED_SECRET` | 必須 | 手順3-1 で生成した文字列と同一 |
| `N8N_FEEDBACK_URL` | 任意 | フィードバックをリアルタイム転送したい場合のみ（Sheets 記録等） |
| `N8N_SECOND_OPINION_TIMEOUT` | 任意 | 既定 90（秒） |
| `VETDICT_DATA_DIR` | 任意 | 症例記録の保存先フォルダ（永続ディスクを `/var/data` 以外に付けた時だけ） |

設定後にデプロイすると `/api/n8n/status` が `second_opinion: true` を返し、
鑑別チェッカー・相談チャット・問診モードの結果画面に
「🤖 AIセカンドオピニオンを求める（β）」ボタンが現れます。
**未設定のデプロイではボタンは一切表示されません**（fail-closed）。

「✓ この疾患で確定した」フィードバックは n8n 構成に関係なく常時有効で、
ローカル SQLite に蓄積されます。候補に無い病気は、結果の下の
「候補に無い病気で確定した」から記録できます。

### 5. 症例の記録を残す場所

Render の通常の保存場所は、デプロイのたびに消えます。記録を残すには、
Render ダッシュボード → Disks で永続ディスクを `/var/data` に付けます
（有料。付けたサービスは複数台にできず、デプロイ時に短い停止が入ります）。
付ければ自動でそこに保存します。今どちらかは `GET /api/n8n/status` の
`case_feedback_persistent`（true = 残る）で確かめられます。

## API リファレンス（VetDict 側）

| エンドポイント | 認証 | 用途 |
|---|---|---|
| `GET /api/n8n/status` | なし | 機能フラグ（秘密は返さない） |
| `POST /api/n8n/second-opinion` | レート制限 10/分/IP | n8n へ転送し意見を返す |
| `POST /api/n8n/case-feedback` | レート制限 30/分/IP | 確定診断の記録 |
| `GET /api/n8n/feedback-export?days=7&limit=1000` | `X-VetDict-Token` 必須 | n8n 定期ワークフロー用の集計エクスポート |

`feedback-export` の `summary.top_missed` は「確定診断が候補の上位3位に入らなかった症例」=
診断エンジンの改善対象で、CLAUDE.md の「診断精度を改善する手順」
（SYMPTOM_ALIASES / _SYN / 有病率 tier）に直接つながる形で集計されます。

## モデル・プロンプトの調整

- 既定モデルは `claude-opus-5-6`（Anthropic の現行 Opus）。n8n の Code ノード内で変更可能
- セカンドオピニオンは応答速度優先で `output_config.effort: "medium"`。
  精度最優先なら `"high"` に（待ち時間は伸びます）
- 安全性分類による拒否時は `fallbacks: "default"`（`anthropic-beta:
  server-side-fallback-2026-07-01` ヘッダ）でサーバー側フォールバックが同一リクエストを継続します

## セキュリティ上の注意

- `N8N_SHARED_SECRET` と Anthropic API キーは**絶対にリポジトリにコミットしない**
- ワークフロー JSON の `REPLACE_ME` はクレデンシャル参照のプレースホルダで、
  値そのものは n8n 内にのみ保存される
- フィードバックは症状ID・疾患名・動物種のみを記録し、飼い主・患者の個人情報は持たない
- AI の出力は常に「参考意見」であり、画面上でも免責を明示（臨床判断を代替しない）
