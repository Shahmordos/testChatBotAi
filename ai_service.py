import aiohttp
import json
import os
from typing import List, Dict

async def get_ai_response(messages: List[Dict], model: str, session: aiohttp.ClientSession) -> str:
    api_key = os.getenv("OPENROUTER_API_KEY")
    url = "https://openrouter.ai/api/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://telegram.bot", 
        "X-Title": "Telegram AI Bot"
    }
    
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.7
    }

    try:
        async with session.post(url, headers=headers, json=payload) as response:
            if response.status == 200:
                data = await response.json()
                return data["choices"][0]["message"]["content"]
            else:
                text = await response.text()
                return f"Ошибка API OpenRouter ({model}): {response.status}. {text[:100]}"
    except Exception as e:
        return f"Произошла сетевая ошибка при запросе к ИИ: {e}"