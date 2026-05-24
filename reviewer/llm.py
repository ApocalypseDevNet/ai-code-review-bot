import os
import httpx
from typing import Optional


class LLMClient:
    def __init__(self, provider: str = "mimo"):
        providers = {
            "mimo": {"base": "https://api.xiaomimimo.com/v1", "key": "MIMO_API_KEY"},
            "deepseek": {"base": "https://api.deepseek.com/v1", "key": "DEEPSEEK_API_KEY"},
        }
        cfg = providers.get(provider, providers["mimo"])
        self.base_url = cfg["base"]
        self.api_key = os.getenv(cfg["key"], "demo-key")
        self.model = os.getenv("LLM_MODEL", "mimo-v2.5-pro")
        self.client = httpx.AsyncClient(timeout=120.0)

    async def analyze(self, prompt: str, system: str, temperature: float = 0.1) -> tuple[str, int]:
        resp = await self.client.post(
            f"{self.base_url}/chat/completions",
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                "temperature": temperature,
                "max_tokens": 4096,
            },
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"], data.get("usage", {}).get("total_tokens", 0)

    async def close(self):
        await self.client.aclose()
