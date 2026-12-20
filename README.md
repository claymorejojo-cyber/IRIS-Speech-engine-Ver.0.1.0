# IRIS-Speech-engine

**Version 0.1.0 — Technical Preview**

[![License: LGPL-3.0](https://img.shields.io/badge/License-LGPL--3.0-blue.svg)](LICENSE)

IRIS-Speech-engine は、個人向けローカル AI アシスタント **I.R.I.S.** のために [AivisSpeech Engine v1.3.1](https://github.com/Aivis-Project/AivisSpeech-Engine/tree/1.3.1) を改修した日本語音声合成エンジンです。

長時間の常駐運用を想定し、音声合成を使用しない間のモデルのアンロードと、必要に応じた再ロードを可能にすることを主な開発目的としています。既存の音声合成基盤を尊重し、必要な改修を加えた独立した派生プロジェクトです。Aivis Project や VOICEVOX の公式製品ではありません。

> [!NOTE]
> 本リポジトリでは音声合成エンジンのソースコードを公開しています。I.R.I.S. 本体、LLM、音声認識システム、セットアッププログラムのソースコードは含まれません。

## 主な改修内容

- **スリープ・復帰制御**: 使用中の音声モデルと日本語テキスト処理用モデルをアンロードし、復帰時に再ロードする機構を追加。
- **ローカル制御 API**: スリープ、復帰、状態取得のエンドポイントを追加。エンジンの状態に応じてリクエストを制御。
- **独自バージョン表示**: エンジン名、ブランド名、API バージョン、起動時ログなどを IRIS 向けに変更。
- **保存先の分離**: オリジナルの AivisSpeech Engine と異なるユーザーデータ保存先およびログファイル名を使用。
- **外部送信の見直し**: Sentry の初期化を削除し、AivisHub への利用状況イベント送信を無効化。User-Agent から詳細な PC 環境情報を除外。

変更したファイル、開発日、差分の詳細は [改修履歴（CHANGELOG.md）](CHANGELOG.md) を参照してください。

## 動作環境

| 項目 | 内容 |
| --- | --- |
| 開発・基本動作確認環境 | Windows 11 / x64 |
| 開発用 Python | 3.13.18（pyproject.toml・uv.lock による指定） |
| 依存関係管理 | uv |
| パッケージ化 | PyInstaller |
| 音声合成 | Style-Bert-VITS2 / ONNX Runtime（AivisSpeech Engine 由来） |
| 音声モデル形式 | AIVMX（.aivmx） |
| HTTP API | 既定ポート 10101 |

IRIS 改修版は Technical Preview 段階です。macOS、Linux、Windows ARM64 での動作は未検証です。必要メモリや復帰時間は音声モデルと実行環境に依存します。初回起動時には音声モデルや BERT の取得・初期化が行われる場合があり、インターネット接続が必要になることがあります。

## ソースコードからの起動・ビルド

### 1. 開発環境

Git、Python 3.13.18、uv を用意してください。依存ライブラリの構築が必要な場合は C/C++ ビルドツールと CMake も使用します。

- [uv の導入方法](https://docs.astral.sh/uv/getting-started/installation/)
- [Python](https://www.python.org/)

### 2. ソースコード取得・依存関係の準備

以下は Windows の PowerShell での実行例です。

```powershell
git clone https://github.com/claymorejojo-cyber/IRIS-Speech-engine-Ver.0.1.0.git
cd IRIS-Speech-engine-Ver.0.1.0
git checkout 2ebd375c020bd57c96b324e66d27d6d23a1cf624
uv sync --locked --group dev --group build
```

上記コミットは Ver.0.1.0 のエンジン改修ソースに対応します。依存関係は既存の `uv.lock` を使用し、意図しない更新を避けてください。

### 3. 開発版の起動

```powershell
uv run task serve
```

起動後、別の PowerShell でバージョンと状態を確認できます。

```powershell
Invoke-RestMethod "http://127.0.0.1:10101/version"
Invoke-RestMethod "http://127.0.0.1:10101/iris/status"
```

バージョンの期待値は `0.1.0` です。音声合成を開始する前に状態が `ready` であることを確認してください。

### 4. 実行ファイルへのパッケージ化

```powershell
uv run task build
```

このタスクは `uv run pyinstaller --noconfirm run.spec` を実行します。Windows での通常の出力先は `dist/run/` です。

```powershell
.\dist\run\run.exe
```

`run.exe` だけでなく、`engine_internal`、`resources`、マニフェストなどの同梱ファイルを含む出力フォルダ一式を保持してください。

> [!NOTE]
> 上記は公開ソースの `pyproject.toml`、`uv.lock`、`run.spec` および原本の開発手順に基づくローカルビルド手順です。この説明の作成時点ではクリーン環境での再ビルドおよび配布バイナリとの同一性は未検証です。原本のリリース用 CI は Windows 向け PyInstaller の追加調整や依存ライセンス情報の生成などを含みます。詳細は [原本 README](README.upstream.md)、[ビルドワークフロー](.github/workflows/build-engine.yml)、[関連ツール](tools/) を参照してください。依存ライセンス情報の再生成タスクは `uv run task update-licenses` です（Bash が必要）。

## API

エンジン起動中に [http://127.0.0.1:10101/docs](http://127.0.0.1:10101/docs) を開くと API ドキュメントを参照できます。

| メソッド | パス | 用途 |
| --- | --- | --- |
| GET | /version | エンジンバージョン |
| GET | /iris/status | エンジンおよびモデルの状態 |
| POST | /iris/sleep | モデルのアンロード |
| POST | /iris/wake | モデルの再ロード |

制御 API の実行例：

```powershell
Invoke-RestMethod -Method Post "http://127.0.0.1:10101/iris/sleep"
Invoke-RestMethod -Method Post "http://127.0.0.1:10101/iris/wake"
```

状態は `ready`、`suspending`、`sleeping`、`waking`、`error` で管理されます。ここでのスリープは OS の停止ではなく、プロセスを維持したままモデルをアンロードする処理です。状態移行中はリクエストが待機することがあります。

開発版ではローカル接続で使用してください。新設の制御 API はループバック接続に制限されていますが、外部公開用の認証機構を提供するものではありません。

従来の合成 API とモデル形式は AivisSpeech Engine を継承します。VOICEVOX API との互換性には既存の制約があり、歌声合成等の未対応機能もあります。詳細は [原本の仕様説明](README.upstream.md#voicevox-api-との互換性について) を確認してください。

## データ保存先（Windows）

| 実行方式 | データフォルダ |
| --- | --- |
| パッケージ版 | `%APPDATA%\IRIS-Speech-engine` |
| ソースからの開発版 | `%APPDATA%\IRIS-Speech-engine-Dev` |

音声モデルは各データフォルダの `Models` に配置します。実際のパスは起動ログで確認できます。オリジナル版のデータが自動的に移行されるわけではありません。

## 外部通信について

本改修では Sentry の起動時初期化と AivisHub の利用状況イベント送信を無効化しています。ただし、モデル取得、バージョン情報確認、その他の既存ネットワーク通信まで無効化したわけではありません。完全オフライン動作を保証するものではありません。

## ライセンス

音声合成エンジンのソースコードは、原本の **GNU Lesser General Public License v3.0（LGPL-3.0）** を継承します。ライセンス全文は [LICENSE](LICENSE) を参照してください。

同梱リソース、依存ライブラリおよび音声合成モデルにはそれぞれ個別のライセンス・利用条件が適用される場合があります。該当資料および [依存ライセンス情報](resources/engine_manifest_assets/dependency_licenses.json) を参照してください。I.R.I.S. 本体のライセンスとは区別してください。

## 原開発元・クレジット

このプロジェクトは次のプロジェクトとその貢献者の成果に基づいています。

- [Aivis Project / AivisSpeech Engine v1.3.1](https://github.com/Aivis-Project/AivisSpeech-Engine/tree/1.3.1) — 直接の改修元
- [VOICEVOX ENGINE](https://github.com/VOICEVOX/voicevox_engine) — AivisSpeech Engine の基盤
- [Style-Bert-VITS2](https://github.com/tsukumijima/Style-Bert-VITS2) — 音声合成基盤

原開発元およびすべてのオープンソース貢献者に深く感謝いたします。

原本の README は [README.upstream.md](README.upstream.md) に無改変で保存しています。原本の技術情報・クレジット・謝辞も同ファイルから参照できます。

---

IRIS-Speech-engine / I.R.I.S. Project — Ver.0.1.0 Technical Preview
