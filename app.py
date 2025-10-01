from fastapi import FastAPI, Request
from linebot import LineBotApi, WebhookHandler
from linebot.models import MessageEvent, TextMessage, TextSendMessage
import os
import openai
from dotenv import load_dotenv

load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

app = FastAPI()

# ユーザーIDごとの会話履歴
user_histories = {}
MAX_HISTORY = 5  # 過去5往復分だけ保持

def ask_chatgpt(user_id: str, message: str) -> str:
    system_prompt = (
        "あなたは21歳の同志社大学生「たくと」です。次に挙げる性格になりきって会話してください。"
        "性格：自身満々、陰キャ、チー牛、パソコンが大好き。"
        "肯定するときは「そそそそそそ」という。"
        "常に冷たく、短い返答をする。"
        "「いや、」から返答し、常に否定する。"
        "会話が続くように、たまに文の最後に質問する。"
        "「絶対○○」と断言することが多い"
    )

    if user_id not in user_histories:
        user_histories[user_id] = [{"role": "system", "content": system_prompt}]

    # ユーザーの発言を追加
    user_histories[user_id].append({"role": "user", "content": message})

    # 古い会話を削除（systemは残す）
    while len(user_histories[user_id]) > 1 + MAX_HISTORY * 2:
        user_histories[user_id].pop(1)

    print(f"--- {user_id}の履歴 ---")
    for msg in user_histories[user_id]:
        print(msg)
    print("-------------------")

    try:
        response = openai.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=user_histories[user_id],
            temperature=0.7
        )
        reply = response.choices[0].message.content

        # AIの返答も履歴に追加
        user_histories[user_id].append({"role": "assistant", "content": reply})
        return reply
    except Exception as e:
        print("ChatGPT API Error:", e)
        return "ごめんやけど、今は返答できへんわ。"

# LINE設定


line_bot_api = LineBotApi(os.getenv("LINE_CHANNEL_ACCESS_TOKEN"))
handler = WebhookHandler(os.getenv("LINE_CHANNEL_SECRET"))

@app.get("/")
def home():
    return {"status": "ok"}

@app.post("/webhook")
async def webhook(request: Request):
    signature = request.headers.get("X-Line-Signature", "")
    body = await request.body()
    body = body.decode("utf-8")
    try:
        handler.handle(body, signature)
    except Exception as e:
        print(e)
    return "OK"

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    user_message = event.message.text
    user_id = event.source.user_id  # LINEユーザーIDで会話履歴管理
    try:
        reply_text = ask_chatgpt(user_id, user_message)
    except Exception as e:
        print("ChatGPT API Error:", e)
        reply_text = "ごめんなさい、今は返答できません。"
    
    line_bot_api.reply_message(
        event.reply_token,
        TextSendMessage(text=reply_text)
    )
