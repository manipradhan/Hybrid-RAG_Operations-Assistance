
from dotenv import load_dotenv
from openai import OpenAI
import os

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

response = client.chat.completions.create(
    model=os.getenv("OPENROUTER_MODEL", "openrouter/free"),
    messages=[
        {
            "role": "system",
            "content": "You are a banking operations assistant."
        },
        {
            "role": "user",
            "content": "Explain ACH payment re-presentment."
        }
    ],
    max_tokens=300
)

print(response.choices[0].message.content)
