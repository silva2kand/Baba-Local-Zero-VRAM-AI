from .base import BaseAgent

class EmailAgent(BaseAgent):
    async def process(self, text: str, user_id: str) -> dict:
        prompt = f"Summarize or analyze email request: {text}. Return concise actionable info."
        answer = await self.call_llm(prompt, system="You are an email assistant.")
        self.memory.store_short(f"email_{user_id}", {"query": text, "answer": answer})
        return {"answer": answer, "agent": "email"}
