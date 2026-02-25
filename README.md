# wakuna-bot

Discordイベント調整Bot（OCI Always Free想定）の実装です。

## この状態でできること

- @Bot メンションの自然言語intent判定
- DMのNEW_GAME 5ステップ登録フロー（状態永続化）
- Reconcilerの10分周期実行（ADB keep-alive / 月次イベント作成ロジック）
- Oracle ADB向けスキーマSQL

## ここまで来ると「残りはインフラ作成のみ」

以下を準備すれば起動できます。

1. OCI Compute（E2.1.Micro）
2. ADBインスタンス（Always Free）
3. Discord Bot作成（Token取得、Bot招待）
4. `.env` の設定

## ADBワークロードタイプの推奨

本Botは以下の特徴です。

- 小〜中規模のOLTP（INSERT/UPDATE/SELECT中心）
- 正規化テーブルを使った状態管理（events, responses, votes, dm_states 等）
- 分析基盤（Lakehouse）やAPEXアプリ、JSONドキュメント専用DBが主目的ではない

そのため、**最適なのは「トランザクション処理（ATP）」**です。

### 各タイプの適合性

- **トランザクション処理（ATP）: 採用推奨**
  - このBotのSQL特性（短いCRUD、頻繁な更新、整合性重視）に一致。
  - Always Freeでの常時運用にも向く。
- レイクハウス: 非推奨
  - 分析データレイク連携向けで、BotのOLTP用途には過剰。
- JSON: 基本非推奨
  - ドキュメント中心アプリ向け。今回のスキーマ設計はRDB前提。
- APEX: 非推奨（今回用途）
  - APEXアプリ開発向けワークロード。Botバックエンド単体では不要。

> 結論: **ADBは「トランザクション処理（ATP）」を選択**してください。

## Discord Bot権限（最小構成）

本Botはスラッシュコマンドを使わず、`@Botメンション` と `DM` で動作します。

### 1) Developer Portal での設定

#### Bot Token

- Bot作成後にTokenを発行し、`.env` の `DISCORD_TOKEN` に設定。

#### Privileged Gateway Intents

- **MESSAGE CONTENT INTENT: OFF（推奨）**
  - 本実装は `message_content=False` 前提。
  - DMとBotメンション文の処理に寄せる設計。
- **SERVER MEMBERS INTENT: OFF**（現状不要）
- **PRESENCE INTENT: OFF**（不要）

### 2) OAuth2 URL生成

- Scopeは基本 **`bot` のみ**。
- `applications.commands` はスラッシュコマンド未使用のため不要。

### 3) Bot Permissions（招待時）

最低限、対象チャンネルで以下を付与してください。

- **View Channels**
- **Send Messages**
- **Embed Links**
- **Read Message History**

運用上あると安全な追加（任意）:

- **Attach Files**（将来のログ添付など）
- **Add Reactions**（絵文字UIを併用する場合）

不要（原則付与しない）:

- Administrator
- Manage Roles
- Kick/Ban
- Manage Channels
- Mention @everyone, @here, All Roles

> 実運用では「Bot専用ロール」を作り、対象チャンネルのみに最小権限で割り当てるのが安全です。

## セットアップ

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
cp .env.example .env
```

## `.env` 設定

`.env.example` をコピーし、以下を埋めてください。

- `DISCORD_TOKEN`: Discord Botトークン
- `DISCORD_EVENT_CHANNEL_ID`: 投稿先チャンネルID
- `DB_USER` / `DB_PASSWORD` / `DB_DSN`: ADB接続情報
- `RECONCILE_INTERVAL_SEC`: Reconciler周期（デフォルト600秒）
- `DEFAULT_SLOT_COUNT`: 自動候補枠数（デフォルト3）


## `DB_USER` と `DB_DSN` はどこで設定する？

### まず「コード上でどこで読まれているか」を確認する手順

1. `src/wakuna_bot/config.py` を開く
2. `Settings.from_env()` を見る
3. 以下の行で環境変数を読み込んでいます
   - `DB_USER = os.environ["DB_USER"]`
   - `DB_DSN = os.environ["DB_DSN"]`
4. 次に `src/wakuna_bot/main.py` を開く
5. `Repository(DBConfig(...))` に `settings.db_user` / `settings.db_dsn` が渡されていることを確認する

つまり、**設定元は `.env`（実行環境の環境変数）** です。

### 実際の設定値はどこで書く？

1. プロジェクト直下の `.env.example` を確認
2. `cp .env.example .env` でコピー
3. `.env` を開いて `DB_USER` と `DB_DSN` を実値に変更

例:

```env
DB_USER=ADMIN
DB_PASSWORD=YourStrongPassword
DB_DSN=yourdb_tp.adb.ap-osaka-1.oraclecloud.com:1522/xxxxxx_high.adb.oraclecloud.com
```

> `DB_DSN` は ADB の接続文字列です。OCIコンソールのAutonomous Database詳細画面（接続情報）から取得できます。

### もし未設定だった場合の手順（初回セットアップ）

1. **ADBを作成（ATP推奨）**
   - OCI Console → Autonomous Database → Create
   - Workload Type: Transaction Processing
2. **接続情報を取得**
   - DB名/サービス名、ユーザー名（通常 `ADMIN`）、パスワード
   - 必要に応じてWalletをダウンロード
3. **`.env` に反映**
   - `DB_USER`, `DB_PASSWORD`, `DB_DSN` を記入
4. **疎通確認**
   - Bot起動時に接続失敗しないこと
   - あるいはSQL Worksheetでログイン確認

### トラブル時の確認ポイント

- `.env` がプロジェクト直下にあるか
- 変数名が完全一致しているか（`DB_USER`, `DB_DSN`）
- `DB_DSN` のホスト名/ポート/サービス名に誤字がないか
- ADBのネットワークアクセス設定（ACL/Private Endpoint利用時）

## ADBスキーマ作成

`src/wakuna_bot/db/sql.py` の `SCHEMA_SQL` をSQL Worksheet等で実行してください。

## 起動

```bash
python -m wakuna_bot.main
```

## テスト

```bash
PYTHONPATH=src python -m pytest -q
```
