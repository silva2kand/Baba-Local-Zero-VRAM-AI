from .base import BaseAgent

class RetailAgent(BaseAgent):
    async def process(self, text: str, user_id: str) -> dict:
        prompt = f"Handle retail/inventory request: {text}. Provide actionable response."
        answer = await self.call_llm(prompt, system="You are a retail operations assistant.")
        self.memory.store_short(f"retail_{user_id}", {"query": text, "answer": answer})
        return {"answer": answer, "agent": "retail"}
