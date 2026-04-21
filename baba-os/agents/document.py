from .base import BaseAgent

class DocumentAgent(BaseAgent):
    async def process(self, text: str, user_id: str) -> dict:
        prompt = f"Process document request: {text}. Extract key information."
        answer = await self.call_llm(prompt, system="You are a document processing assistant.")
        self.memory.store_short(f"document_{user_id}", {"query": text, "answer": answer})
        return {"answer": answer, "agent": "document"}
