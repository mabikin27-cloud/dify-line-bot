# Dify × LINE 連携ボット

Difyで作成したチャットボットを、LINE上でやりとりできるようにするPythonアプリです。  
LINEで送ったメッセージがDifyに渡され、AIの返答がLINEに返ってきます。

---

## 必要なもの（事前準備）

- **Python 3.9 以上**（ターミナルで `python3 --version` で確認）
- **Dify** で作成した**チャットタイプ**のアプリ（APIキーが発行できること）
- **LINE公式アカウント**（LINE Developersでチャネル作成）

---

## 1. Difyの設定（APIキーを取得する）

1. [Dify](https://cloud.dify.ai/) にログインし、使いたい**チャット**アプリを開く。
2. 左メニューまたはアプリ設定から **「API アクセス」**（または「API Access」）を開く。
3. **「API Key」** をコピーする（`app-` で始まる長い文字列）。
4. **「API Base URL」** を確認する。  
   - 多くの場合は `https://api.dify.ai/v1` のままでOK。  
   - 自前でDifyを立てている場合は、その環境のURLをメモする。

この **API Key** と **API Base URL** はあとで環境変数に設定します。

---

## 2. LINEの設定（チャネルとトークンを取得する）

### 2-1. プロバイダーとチャネルを作成

1. [LINE Developers](https://developers.line.biz/ja/) にログインする。
2. **「Create」** または **「作成」** から **「Create a new provider」** でプロバイダー名を入力して作成（既にあればスキップ）。
3. そのプロバイダー内で **「Create a Messaging API channel」** を選び、チャネルを作成する。
4. チャネル名・説明・カテゴリなどを入力し、利用規約に同意して作成。

### 2-2. チャネルアクセストークンとチャネルシークレットを取得

1. 作成したチャネルの **「Messaging API」** タブを開く。
2. **「Channel access token」** の **「Issue」** を押してトークンを発行し、**コピー**する。  
   → これが **LINE_CHANNEL_ACCESS_TOKEN** です。
3. **「Basic settings」** タブで **「Channel secret」** をコピーする。  
   → これが **LINE_CHANNEL_SECRET** です。

### 2-3. Webhookを有効にする

1. **「Messaging API」** タブの **「Webhook URL」** に、あとで用意するURLを入れます。  
   - ローカルで試す場合の例: `https://xxxx.ngrok.io/callback`（ngrokのURL＋`/callback`）
   - 本番サーバーの例: `https://your-domain.com/callback`
2. **「Webhookの利用」** を **オン** にする。
3. **「応答メッセージ」** は **オフ** にしておく（ボット側で返信するため）。

---

## 3. このリポジトリのセットアップ

### 3-1. フォルダに移動

```bash
cd /Users/masumi/Desktop/Dify連携
```

### 3-2. 仮想環境を作成（推奨）

```bash
python3 -m venv venv
source venv/bin/activate   # Windowsの場合は: venv\Scripts\activate
```

### 3-3. パッケージをインストール

```bash
pip install -r requirements.txt
```

### 3-4. 環境変数を設定

`.env.example` をコピーして `.env` を作成し、取得した値を入れます。

```bash
cp .env.example .env
```

`.env` を開いて、次の4つを埋めてください。

| 変数名 | 説明 | 例 |
|--------|------|-----|
| `DIFY_API_KEY` | DifyのAPIキー | `app-xxxxxxxx...` |
| `DIFY_API_BASE` | DifyのAPIのベースURL | `https://api.dify.ai/v1` |
| `LINE_CHANNEL_ACCESS_TOKEN` | LINEのチャネルアクセストークン | 長い英数字 |
| `LINE_CHANNEL_SECRET` | LINEのチャネルシークレット | 英数字 |

保存したら、**.env は絶対にGitにコミットしないでください**（秘密情報が含まれます）。

---

## 4. 動かし方

### ローカルで試す場合（トンネルを使う）

LINEはインターネットから届くWebhookでしかメッセージを送れないため、ローカルPCを一時的に公開する**トンネル**を使います。

#### 方法A: Cloudflare Tunnel（おすすめ・アカウント不要）

**Mac（ARM64）で手動インストールする場合:**

1. ブラウザで次のURLを開き、ファイルをダウンロードする。  
   **Apple Silicon (M1/M2/M3):**  
   https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-darwin-arm64.tgz  

2. ターミナルで解凍して実行できるようにする。

   ```bash
   cd ~/Downloads
   tar -xzf cloudflared-darwin-arm64.tgz
   chmod +x cloudflared
   mkdir -p ~/bin
   mv cloudflared ~/bin/
   echo 'export PATH="$HOME/bin:$PATH"' >> ~/.zshrc
   source ~/.zshrc
   ```

3. **1つ目のターミナル**でこのアプリを起動する。

   ```bash
   cd /Users/masumi/Desktop/Dify連携
   source venv/bin/activate
   python app.py
   ```

4. **2つ目のターミナル**でトンネルを起動する。

   ```bash
   cloudflared tunnel --url http://localhost:5000
   ```

5. 表示された **https://xxxxx.trycloudflare.com** のようなURLをコピーする。
6. LINE Developers の **Webhook URL** に  
   `https://xxxxx.trycloudflare.com/callback`  
   を設定し、保存する。
7. LINEで公式アカウントを友だち追加し、メッセージを送ってみる。

※ トンネルは起動するたびにURLが変わります。その都度、LINEのWebhook URLを更新してください。

#### 方法B: ngrok を使う場合

1. [ngrok](https://ngrok.com/) に登録し、公式ページから**手動で**Mac用バイナリをダウンロードしてインストールする（`brew` は使わない）。
2. 上と同様に、1つ目のターミナルで `python app.py`、2つ目で `ngrok http 5000` を実行する。
3. 表示された **HTTPSのURL** に `/callback` を付けたものを、LINE の Webhook URL に設定する。

### 本番サーバーで動かす場合

- サーバー上でも `DIFY_API_KEY` など同じ環境変数を設定する。
- Webhook URL に `https://あなたのドメイン/callback` を設定する。
- `python app.py` の代わりに、gunicorn などで `app:app` を起動するとよいです。

  ```bash
  pip install gunicorn
  gunicorn -w 1 -b 0.0.0.0:5000 app:app
  ```

---

## 5. 動作の流れ

1. ユーザーがLINEでメッセージを送る  
   → LINE があなたのサーバーの `/callback` に POST する。
2. このアプリがメッセージを受け取り、**DifyのチャットAPI**（`/chat-messages`）に転送する。
3. Difyが返した **answer** を、LINEの **返信** としてユーザーに送る。

同じLINEユーザーには、`conversation_id` を保持しており、**会話の続き**がDify上で維持されます。

---

## 6. トラブルシューティング

| 現象 | 確認すること |
|------|----------------|
| LINEで返信がこない | Webhook URL が `https://〜/callback` になっているか。トンネル（cloudflared や ngrok）が起動しているか。`python app.py` が動いているか。 |
| 「Invalid signature」 | `LINE_CHANNEL_SECRET` が正しいか。.env を変更したらアプリを再起動したか。 |
| Difyからエラー | `DIFY_API_KEY` と `DIFY_API_BASE` が正しいか。Dify側のアプリが「チャット」タイプか。 |
| 長い返答が切れる | 4500文字ごとに分割して送る処理を入れています。それでも足りない場合は `app.py` の `max_len` を調整してください。 |

---

## ファイル構成

```
Dify連携/
├── app.py           # メインのFlaskアプリ（LINE Webhook + Dify API呼び出し）
├── requirements.txt # Pythonパッケージ一覧
├── .env.example     # 環境変数のサンプル（.env は自分で作成）
└── README.md        # この説明
```

---

## ライセンス・注意

- Dify・LINEの利用規約に従って利用してください。
- 本番運用では、`user_conversations` をメモリではなくデータベースなどに保存することを推奨します。
# dify-line-bot
