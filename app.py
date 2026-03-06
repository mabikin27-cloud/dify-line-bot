"""
Dify × LINE 連携ボット
LINEで受け取ったメッセージをDifyのチャットボットに送り、返答をLINEで返します。
"""

import os
import threading
import logging

# .env ファイルがある場合は環境変数に読み込む（開発時用）
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
import requests
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage

# ========== 設定（環境変数から読み込み） ==========
# DifyのAPI設定（Difyのアプリ「APIアクセス」で確認）
DIFY_API_KEY = os.environ.get("DIFY_API_KEY", "")
DIFY_API_BASE = os.environ.get(
    "DIFY_API_BASE",
    "https://api.dify.ai/v1"
).rstrip("/")

# LINEの設定（LINE Developersで発行）
LINE_CHANNEL_ACCESS_TOKEN = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "")
LINE_CHANNEL_SECRET = os.environ.get("LINE_CHANNEL_SECRET", "")

# ログ（エラー確認用）
logger = logging.getLogger(__name__)

# 会話を続けるために、ユーザーごとの conversation_id を保持（本番ではDB推奨）
user_conversations = {}

app = Flask(__name__)
line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)


def call_dify_chat(user_id: str, query: str) -> str:
    """
    DifyのチャットAPIを呼び出し、返答テキストを取得する。
    user_id ごとに会話履歴（conversation_id）を維持します。
    """
    url = f"{DIFY_API_BASE}/chat-messages"
    headers = {
        "Authorization": f"Bearer {DIFY_API_KEY}",
        "Content-Type": "application/json",
    }
    conversation_id = user_conversations.get(user_id, "")
    payload = {
        "query": query,
        "user": user_id,
        "response_mode": "blocking",  # 完了まで待ってから返す
        "conversation_id": conversation_id,
        "inputs": {},
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        answer = data.get("answer", "")
        new_conv_id = data.get("conversation_id", "")
        if new_conv_id:
            user_conversations[user_id] = new_conv_id
        return answer.strip() or "（返答がありませんでした）"
    except requests.exceptions.RequestException as e:
        return f"申し訳ありません。AIの応答取得中にエラーが発生しました: {str(e)}"
    except Exception as e:
        return f"申し訳ありません。エラーが発生しました: {str(e)}"


@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    """LINEのテキストメッセージを受け取り、Difyに送って返答を返す"""
    user_id = event.source.user_id
    text = event.message.text.strip()

    if not text:
        line_bot_api.reply_message(event.reply_token, TextSendMessage(text="メッセージを入力してください。"))
        return

    # 入力中表示（オプション）
    # line_bot_api.reply_message(event.reply_token, TextSendMessage(text="考え中..."))

    answer = call_dify_chat(user_id, text)

    # LINEのメッセージは5000文字まで。長い場合は分割して送る
    max_len = 4500
    if len(answer) <= max_len:
        line_bot_api.reply_message(event.reply_token, TextSendMessage(text=answer))
    else:
        for i in range(0, len(answer), max_len):
            chunk = answer[i : i + max_len]
            if i == 0:
                line_bot_api.reply_message(event.reply_token, TextSendMessage(text=chunk))
            else:
                line_bot_api.push_message(user_id, TextSendMessage(text=chunk))


@app.route("/callback", methods=["GET", "POST"])
def callback():
    """LINE Platform からの Webhook を受け取るエンドポイント"""
    # LINEのWebhook検証はGETで来るため、GETのときは200を返す
    if request.method == "GET":
        return "OK", 200

    signature = request.headers.get("X-Line-Signature", "")
    body = request.get_data(as_text=True)

    # 署名検証だけ先に実行（不正なリクエストには400を返す）
    try:
        handler.parser.parse(body, signature)
    except InvalidSignatureError:
        abort(400)

    # Dify呼び出しは時間がかかるため、バックグラウンドで処理してすぐ200を返す（530防止）
    def process_webhook():
        try:
            handler.handle(body, signature)
        except InvalidSignatureError:
            logger.warning("Invalid signature in webhook body")
        except Exception as e:
            logger.exception("Webhook処理でエラー: %s", e)

    threading.Thread(target=process_webhook, daemon=True).start()
    return "OK", 200


@app.route("/", methods=["GET"])
def health():
    """動作確認用（GETでアクセスするとOKを返す）"""
    return "Dify-LINE Bot is running."


def main():
    # 必須設定のチェック
    if not DIFY_API_KEY:
        print("エラー: 環境変数 DIFY_API_KEY を設定してください。")
        return
    if not LINE_CHANNEL_ACCESS_TOKEN or not LINE_CHANNEL_SECRET:
        print("エラー: LINE_CHANNEL_ACCESS_TOKEN と LINE_CHANNEL_SECRET を設定してください。")
        return

    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)


if __name__ == "__main__":
    main()
