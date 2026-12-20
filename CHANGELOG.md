# IRIS-Speech-engine 改修履歴 / Changelog

## Ver. 0.1.0

- ベース: [AivisSpeech Engine v1.3.1](https://github.com/Aivis-Project/AivisSpeech-Engine/tree/1.3.1)
- 用途: I.R.I.S. Ver.0.1.0 Technical Preview 向け音声合成エンジン
- 改修ソース公開日: 2026-12-20
- [原本登録コミット](https://github.com/claymorejojo-cyber/IRIS-Speech-engine-Ver.0.1.0/commit/4574b6e381aaf61b9eaf66ea85dc92358a8e4401)
- [改修コミット](https://github.com/claymorejojo-cyber/IRIS-Speech-engine-Ver.0.1.0/commit/2ebd375c020bd57c96b324e66d27d6d23a1cf624)
- [全差分](https://github.com/claymorejojo-cyber/IRIS-Speech-engine-Ver.0.1.0/compare/4574b6e381aaf61b9eaf66ea85dc92358a8e4401...2ebd375c020bd57c96b324e66d27d6d23a1cf624)

IRIS-Speech-engine は AivisSpeech Engine をベースに改修した派生エンジンです。元プロジェクトとは別に開発しています。ライセンスおよび元の著作権表示については [LICENSE](LICENSE) とソースコード内の表示を参照してください。

### 2026-12-13 — スリープ・復帰機構の実装

- 音声合成エンジンの状態管理を追加（`ready`, `suspending`, `sleeping`, `waking`, `error`）。
- スリープ時にロード済み音声モデルの ID を保持し、音声モデル、日本語 BERT、トークナイザー、tsqyomi モデルをアンロードする。ガベージコレクションを実行する。
- 復帰時に BERT、トークナイザー、tsqyomi およびスリープ前にロード済みだった音声モデルを再ロードする。
- ローカル制御 API を追加。
  - `GET /iris/status` — 状態およびモデルのロード状況を取得。
  - `POST /iris/sleep` — スリープへ移行。
  - `POST /iris/wake` — 復帰。
- HTTP リクエストをロックで直列化し、準備完了状態以外では許可パスを除き HTTP 503 を返す。新設の制御 API はループバック接続に限定し、変更系 API の既存制限を適用する。
- 対象: `run.py`、`voicevox_engine/app/application.py`、`voicevox_engine/tts_pipeline/style_bert_vits2_tts_engine.py`。

### 2026-12-15 — 名称変更・独自バージョン管理

- エンジン名を IRIS-Speech-engine、ブランド名を IRIS に変更。
- 独自バージョン定数 `IRIS_ENGINE_VERSION = "0.1.0"` を追加し、マニフェスト、起動時ログ、API スキーマ、`/version` の表示を変更。
- データ保存先のアプリ名を `IRIS-Speech-engine`（開発時は `IRIS-Speech-engine-Dev`）に変更。
- エンジンログ・アクセスログのファイル名、CLI の説明、API ドキュメントのタイトルを変更。

### Ver. 0.1.0 — 外部送信関連の変更（個別の実施日未記録）

- Sentry SDK の初期化処理を `run.py` から削除。
- `IRIS_AIVISHUB_EVENTS_ENABLED = False` を追加し、AivisHub への利用状況イベント送信とイベント用バックグラウンドスレッドの開始を無効化。
- User-Agent の生成内容を `IRIS-Speech-engine/0.1.0` に簡素化し、OS、CPU、GPU、メモリなどの詳細環境情報を含めないよう変更。
- AivisHub とのモデル取得・バージョン確認などの通信機能自体は廃止していない。

### 改修対象ファイル一覧

| ファイル | 主な変更 | 追加 | 削除 |
| --- | --- | ---: | ---: |
| `engine_manifest.json` | 名称・ブランド・バージョン | 3 | 3 |
| `run.py` | 起動ログ、CLI、Sentry 初期化削除、制御 API へのエンジン引き渡し | 6 | 19 |
| `tools/make_docs.py` | API ドキュメントのタイトル | 1 | 1 |
| `voicevox_engine/__init__.py` | 独自バージョン定数、名称 | 3 | 1 |
| `voicevox_engine/app/application.py` | 制御 API、アクセス制御、API バージョン | 88 | 3 |
| `voicevox_engine/app/routers/engine_info.py` | バージョン API | 2 | 2 |
| `voicevox_engine/logging.py` | ログファイル名 | 4 | 4 |
| `voicevox_engine/tts_pipeline/style_bert_vits2_tts_engine.py` | スリープ・復帰・状態取得 | 84 | 0 |
| `voicevox_engine/utility/aivishub_client.py` | 利用状況イベント送信の無効化 | 9 | 0 |
| `voicevox_engine/utility/path_utility.py` | データ保存先の分離 | 2 | 2 |
| `voicevox_engine/utility/user_agent_utility.py` | User-Agent の簡素化 | 4 | 73 |
| **合計（11 ファイル）** | | **206** | **108** |

### 技術上の補足

- スリープはモデルのアンロードによるものであり、OS のスリープやエンジンプロセスの停止ではない。
- 実際のメモリ削減量・復帰速度は実行環境に依存する。遷移中はリクエストロックのため状態取得も待機する場合がある。
- この履歴は公開コミットの差分と開発記録に基づく。日付は機能単位の開発記録であり、全変更行の個別編集日を示すものではない。
- 基本動作は開発者の Windows 環境で確認済み。全環境での動作および配布バイナリとの同一性を保証するものではない。
