import asyncio
from agents import (
    EmailAgent, LegalAgent, PropertyAgent, RetailAgent,
    FraudAgent, DocumentAgent, RagLiteAgent, SystemAgent
)
from .events import emit_event

class AgentRouter:
    def __init__(self, memory):
        self.memory = memory
        self.agents = {
            "email": EmailAgent(memory),
            "legal": LegalAgent(memory),
            "property": PropertyAgent(memory),
            "retail": RetailAgent(memory),
            "fraud": FraudAgent(memory),
            "document": DocumentAgent(memory),
            "rag": RagLiteAgent(memory),
            "system": SystemAgent(memory)
        }

    async def route(self, text: str, user_id: str):
        emit_event("user.input", {"user_id": user_id, "text": text})
        # Simple keyword routing (can be LLM-based later)
        lower = text.lower()
        if "email" in lower or "inbox" in lower:
            agent = self.agents["email"]
        elif "legal" in lower or "contract" in lower:
            agent = self.agents["legal"]
        elif "property" in lower or "rent" in lower:
            agent = self.agents["property"]
        elif "retail" in lower or "shop" in lower or "inventory" in lower:
            agent = self.agents["retail"]
        elif "fraud" in lower or "scam" in lower:
            agent = self.agents["fraud"]
        elif "document" in lower or "pdf" in lower:
            agent = self.agents["document"]
        elif "search" in lower or "remember" in lower:
            agent = self.agents["rag"]
        else:
            agent = self.agents["system"]
        result = await agent.process(text, user_id)
        emit_event("agent.response", {"agent": agent.__class__.__name__, "result": result})
        return result
