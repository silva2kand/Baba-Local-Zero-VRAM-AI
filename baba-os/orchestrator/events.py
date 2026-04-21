import asyncio, json
from datetime import datetime
from typing import Dict, List, Callable
import os, sys
from pathlib import Path

_event_queue = asyncio.Queue()
_handlers: Dict[str, List[Callable]] = {}
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.config_manager import ConfigManager

CM = ConfigManager()
log_dir = CM.get_log_dir()
os.makedirs(log_dir, exist_ok=True)
_event_log = open(log_dir / "events.jsonl", "a", encoding="utf-8")

def emit_event(event_type: str, payload: dict):
    event = {
        "id": f"{datetime.now().timestamp()}",
        "timestamp": datetime.now().isoformat(),
        "type": event_type,
        "payload": payload
    }
    _event_log.write(json.dumps(event) + "\n")
    _event_log.flush()
    asyncio.create_task(_process_event(event))

async def _process_event(event):
    # Also push to queue for any consumer (backward compat)
    await _event_queue.put(event)
    for handler in _handlers.get(event["type"], []):
        await handler(event)

def register_handler(event_type: str, handler):
    if event_type not in _handlers:
        _handlers[event_type] = []
    _handlers[event_type].append(handler)

async def event_consumer():
    """Consume from queue (if anything ever uses it)."""
    while True:
        event = await _event_queue.get()
        # already processed in _process_event, so just pass
        pass
