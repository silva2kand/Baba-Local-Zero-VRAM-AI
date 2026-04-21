import abc, requests, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.config_manager import ConfigManager

CM = ConfigManager()
config = CM.as_dict()
LLM_URL = f"http://127.0.0.1:{int(config.get('proxy_port', 8081))}/v1/chat/completions"

class BaseAgent(abc.ABC):
    def __init__(self, memory):
        self.memory = memory

    async def call_llm(self, prompt: str, system: str = None) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        headers = {}
        api_key = CM.get("api_key")
        if api_key:
            headers["X-API-Key"] = api_key
        resp = requests.post(LLM_URL, json={
            "model": "local",
            "messages": messages,
            "max_tokens": 512,
            "temperature": 0.4
        }, timeout=120, headers=headers)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    @abc.abstractmethod
    async def process(self, text: str, user_id: str) -> dict:
        pass
