from .base import BaseAgent

class SystemAgent(BaseAgent):
    async def process(self, text: str, user_id: str) -> dict:
        prompt = f"General system request: {text}. Provide helpful response."
        answer = await self.call_llm(prompt, system="You are a helpful system assistant.")
        self.memory.store_short(f"system_{user_id}", {"query": text, "answer": answer})
        return {"answer": answer, "agent": "system"}
