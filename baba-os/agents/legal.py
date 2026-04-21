from .base import BaseAgent

class LegalAgent(BaseAgent):
    async def process(self, text: str, user_id: str) -> dict:
        prompt = f"Analyze legal matter: {text}. Provide concise legal assessment."
        answer = await self.call_llm(prompt, system="You are a legal assistant.")
        self.memory.store_short(f"legal_{user_id}", {"query": text, "answer": answer})
        return {"answer": answer, "agent": "legal"}
