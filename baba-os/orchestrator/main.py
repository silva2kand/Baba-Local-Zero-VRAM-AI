import os, sys, asyncio, uvicorn, logging
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, Dict, Any
import threading
from orchestrator.events import emit_event, register_handler
from orchestrator.router import AgentRouter
from orchestrator.memory import MemoryManager
from services.approval_gate import approval_gate
from core.config_manager import ConfigManager

app = FastAPI(title="Baba OS v1")
CM = ConfigManager()
config = CM.as_dict()
log_dir = CM.get_log_dir()
os.makedirs(log_dir, exist_ok=True)
logging.basicConfig(filename=str(log_dir / "agent.log"), level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
memory = MemoryManager()
router = AgentRouter(memory)

# Serve web UI
app.mount("/ui", StaticFiles(directory="ui", html=True), name="ui")


@app.get("/", response_class=HTMLResponse)
async def root():
    with open("ui/index.html", encoding="utf-8") as f:
        return f.read()


# OpenAI-compatible endpoint
class ChatCompletionRequest(BaseModel):
    model: str
    messages: list
    stream: Optional[bool] = False
    temperature: Optional[float] = 0.7


@app.post("/v1/chat/completions")
async def chat_completion(req: ChatCompletionRequest):
    last_msg = req.messages[-1]["content"]
    result = await router.route(last_msg, user_id="web")
    return {
        "id": "baba-1",
        "object": "chat.completion",
        "choices": [{"message": {"role": "assistant", "content": result["answer"]}}],
    }


# Internal endpoint for Telegram
class TelegramMessage(BaseModel):
    user_id: str
    text: str
    thread_id: Optional[str] = None


@app.post("/internal/chat")
async def internal_chat(msg: TelegramMessage):
    result = await router.route(msg.text, user_id=msg.user_id)
    emit_event(
        "telegram.response", {"user_id": msg.user_id, "answer": result["answer"]}
    )
    return {"answer": result["answer"]}


@app.post("/internal/approve/{approval_id}")
async def approve_action(approval_id: str, request: Request):
    data = await request.json()
    approved = data.get("approved", False)
    success = approval_gate.resolve(approval_id, approved)
    return {"status": "ok" if success else "not_found"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(config.get("orchestrator_port", 8000)))
