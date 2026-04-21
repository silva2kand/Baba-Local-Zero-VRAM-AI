from .base import BaseAgent

class FraudAgent(BaseAgent):
    async def process(self, text: str, user_id: str) -> dict:
        prompt = f"Analyze potential fraud: {text}. Assess risk level and recommend action."
        answer = await self.call_llm(prompt, system="You are a fraud detection specialist.")
        self.memory.store_short(f"fraud_{user_id}", {"query": text, "answer": answer})
        return {"answer": answer, "agent": "fraud"}
