import os
import time
import logging
from pathlib import Path
from fastapi import FastAPI, HTTPException, Security
from fastapi.security import APIKeyHeader
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import requests
from .engine import ZeroVramEngine
from .config_manager import ConfigManager

app = FastAPI(title="Baba Local Zero VRAM AI API")

CM = ConfigManager()
CONFIG = CM.as_dict()
log_dir = CM.get_log_dir()
os.makedirs(log_dir, exist_ok=True)
logging.basicConfig(
    filename=str(log_dir / "engine.log"),
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = "local"
    messages: List[ChatMessage]
    max_tokens: Optional[int] = 512
    temperature: Optional[float] = 0.7
    top_p: Optional[float] = 0.95
    stream: Optional[bool] = False


@app.get("/health")
async def health_check():
    llama_cpp_installed = True
    llama_cpp_error = None
    try:
        import llama_cpp
        _ = llama_cpp
    except ModuleNotFoundError as e:
        llama_cpp_installed = False
        llama_cpp_error = str(e)

    model_path = str(CM.get_path("model_path") or "")
    engine_port = int(CONFIG.get("llamafile_port", 8080))
    external_engine_reachable = False
    try:
        r = requests.get(f"http://127.0.0.1:{engine_port}/health", timeout=0.5)
        external_engine_reachable = r.status_code == 200
    except Exception:
        external_engine_reachable = False
    return {
        "status": "ok" if llama_cpp_installed else "degraded",
        "llama_cpp_installed": llama_cpp_installed,
        "engine_loaded": ZeroVramEngine.is_loaded(),
        "model_path": model_path,
        "external_engine_reachable": external_engine_reachable,
        "detail": llama_cpp_error,
    }


@app.get("/v1/models")
async def list_models():
    model_path = CM.get_path("model_path")
    model_id = Path(str(model_path)).stem if model_path else "local"
    created = int(time.time())
    return {
        "object": "list",
        "data": [{"id": model_id, "object": "model", "created": created, "owned_by": "local"}],
    }


@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest, api_key: str = Security(API_KEY_HEADER)):
    try:
        expected_api_key = CM.get("api_key") or None
        if expected_api_key and api_key != expected_api_key:
            raise HTTPException(status_code=401, detail="Invalid API key")
        if request.stream:
            raise HTTPException(status_code=400, detail="Streaming not supported")

        engine = ZeroVramEngine()
        messages: List[Dict[str, str]] = [{"role": m.role, "content": m.content} for m in request.messages]
        result, route_meta = engine.chat_routed(
            messages=messages,
            max_tokens=int(request.max_tokens or 512),
            temperature=float(request.temperature or 0.7),
            top_p=float(request.top_p or 0.95),
        )

        created = int(time.time())
        model_id = request.model or engine.model_id_for_key(str(route_meta["selected_model_key"]))
        return {
            "id": f"chatcmpl-{created}",
            "object": "chat.completion",
            "created": created,
            "model": model_id,
            "choices": result.get("choices", []),
            "usage": result.get("usage", {}),
            "baba_routing": route_meta,
        }
    except HTTPException:
        raise
    except ModuleNotFoundError as e:
        engine_port = int(CONFIG.get("llamafile_port", 8080))
        try:
            payload = request.model_dump()
            resp = requests.post(
                f"http://127.0.0.1:{engine_port}/v1/chat/completions",
                json=payload,
                timeout=300,
            )
            return JSONResponse(content=resp.json(), status_code=resp.status_code)
        except requests.exceptions.ConnectionError:
            raise HTTPException(status_code=503, detail=str(e))
        except requests.exceptions.Timeout:
            raise HTTPException(status_code=504, detail="Engine timeout")
        except Exception:
            raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.exception("chat_completions failed")
        raise HTTPException(status_code=500, detail=str(e))
