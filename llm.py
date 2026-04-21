import os

from dotenv import load_dotenv  # 这个用来读 .env
import requests

load_dotenv()

# ===================== 【配置项】你只需要改这里 =====================

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"
MODEL_NAME = "deepseek-chat"


def deepseek(system_prompt, user_prompt, model_name=MODEL_NAME, temperature=0.3):
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model_name,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    }

    try:
        print('calling deepseek...')
        resp = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload)
        resp.raise_for_status()
        res_text = resp.json()["choices"][0]["message"]["content"].strip()
        return res_text

    except Exception as e:
        print("调用失败", e)
        return False
