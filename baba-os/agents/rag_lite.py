from .base import BaseAgent

class RagLiteAgent(BaseAgent):
    async def process(self, text: str, user_id: str) -> dict:
        # Simple vector search stub
        context = self.memory.vector_search(text)
        if context:
            prompt = f"Context: {context}\nQuestion: {text}"
        else:
            prompt = text
        answer = await self.call_llm(prompt, system="You answer based on recalled memory.")
        return {"answer": answer, "agent": "rag"}
