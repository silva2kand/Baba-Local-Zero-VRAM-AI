from .base import BaseAgent

class RagLiteAgent(BaseAgent):
    async def process(self, text: str, user_id: str) -> dict:
        context = self.memory.hybrid_search(text, top_k=4)
        if context:
            ctx_lines = []
            for idx, item in enumerate(context, 1):
                snippet = (item.get("text") or "")[:600]
                ctx_lines.append(f"[{idx}] {item.get('path')} :: {snippet}")
            prompt = (
                "Use the retrieved local context when relevant.\n"
                f"Context:\n{chr(10).join(ctx_lines)}\n\n"
                f"Question: {text}"
            )
        else:
            prompt = text
        answer = await self.call_llm(
            prompt, system="You answer based on recalled memory and cite file paths when possible."
        )
        return {"answer": answer, "agent": "rag"}
