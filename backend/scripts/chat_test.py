"""One chat call to Sarvam, to check the key and SDK work. Uses credits.

Run from the project root:
    uv run --project backend --env-file .env backend/scripts/chat_test.py
"""

import os

from sarvamai import SarvamAI

client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])
response = client.chat.completions_v2(
    model="sarvam-105b-conversations",
    messages=[{"role": "user", "content": "Say hello in Hinglish, in one short sentence."}],
)
print(response.choices[0].message.content)
