from .base import BaseAgent

class PropertyAgent(BaseAgent):
    async def process(self, text: str, user_id: str) -> dict:
        prompt = f"Handle property/rental inquiry: {text}. Provide clear response."
        answer = await self.call_llm(prompt, system="You are a property management assistant.")
        self.memory.store_short(f"property_{user_id}", {"query": text, "answer": answer})
        return {"answer": answer, "agent": "property"}
