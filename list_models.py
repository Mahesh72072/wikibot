import os

import httpx
from dotenv import load_dotenv

load_dotenv()   # reads .env and puts its values into the environment

API_KEY = os.getenv("LLM_API_KEY")
BASE_URL = os.getenv("LLM_BASE_URL")

response = httpx.get(
    f"{BASE_URL}/models",
    headers={"Authorization": f"Bearer {API_KEY}"},   # this is how we show our key
    timeout=15,
)
response.raise_for_status()

for model in response.json()["data"]:
    print(model["id"])