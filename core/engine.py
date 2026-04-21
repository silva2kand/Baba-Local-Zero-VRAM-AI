from __future__ import annotations

import psutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .config_manager import ConfigManager


class ZeroVramEngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            instance = super(ZeroVramEngine, cls).__new__(cls)
            try:
                instance._initialize()
            except Exception:
                cls._instance = None
                raise
            cls._instance = instance
        return cls._instance

    def _initialize(self):
        try:
            from llama_cpp import Llama
        except ModuleNotFoundError as e:
            raise ModuleNotFoundError(
                "llama-cpp-python is not installed. Install dependencies from the root requirements.txt."
            ) from e

        self._llama_cls = Llama
        self.config = ConfigManager()
        self._models: Dict[str, object] = {}
        self._model_paths: Dict[str, Optional[Path]] = {}

        total_threads = psutil.cpu_count(logical=True)
        requested_threads = int(self.config.get("threads", 0) or 0)
        if requested_threads == 0 or requested_threads >= total_threads:
            self.threads = max(1, total_threads - 2)
        else:
            self.threads = requested_threads

        self.ctx_size = int(self.config.get("ctx_size", 8192) or 8192)
        self.n_gpu_layers = int(self.config.get("n_gpu_layers", 0) or 0)

        primary_path = self.config.get_path("model_path")
        tiny_path = self.config.get_path("tiny_model_path")
        self._model_paths["primary"] = primary_path
        self._model_paths["tiny"] = tiny_path if tiny_path and tiny_path.exists() else None
        self._active_model_key = "primary"

        self._models["primary"] = self._load_model(primary_path)

    def _load_model(self, model_path: Optional[Path]):
        if not model_path:
            model_str = ""
        else:
            model_str = str(model_path)
        return self._llama_cls(
            model_path=model_str,
            n_ctx=self.ctx_size,
            n_threads=self.threads,
            n_gpu_layers=self.n_gpu_layers,
            use_mlock=True,
            use_mmap=True,
            verbose=False,
            n_batch=512,
        )

    def _get_model(self, key: str):
        if key in self._models:
            return self._models[key]
        path = self._model_paths.get(key)
        if not path:
            self._models[key] = self._models["primary"]
        else:
            self._models[key] = self._load_model(path)
        return self._models[key]

    def _last_user_text(self, messages: List[Dict[str, str]]) -> str:
        for msg in reversed(messages):
            if msg.get("role") == "user":
                return str(msg.get("content", "") or "")
        return str(messages[-1].get("content", "") if messages else "")

    def classify_intent(self, messages: List[Dict[str, str]]) -> str:
        text = self._last_user_text(messages).lower()
        if not text:
            return "simple"
        complex_markers = [
            "analyze",
            "debug",
            "diagnose",
            "why",
            "refactor",
            "design",
            "architecture",
            "plan",
            "implement",
            "compare",
            "step by step",
            "code",
            "error",
            "traceback",
        ]
        if len(text) > int(self.config.get("simple_intent_max_chars", 220) or 220):
            return "complex"
        if any(marker in text for marker in complex_markers):
            return "complex"
        return "simple"

    def get_system_load(self) -> Dict[str, float]:
        return {
            "cpu_percent": float(psutil.cpu_percent(interval=0)),
            "ram_percent": float(psutil.virtual_memory().percent),
        }

    def select_model_for_messages(self, messages: List[Dict[str, str]]) -> Dict[str, object]:
        routing_enabled = bool(self.config.get("routing_enabled", True))
        intent = self.classify_intent(messages)
        load = self.get_system_load()
        high_cpu = float(self.config.get("high_cpu_threshold_pct", 90) or 90)
        high_ram = float(self.config.get("high_ram_threshold_pct", 85) or 85)
        high_load = load["cpu_percent"] >= high_cpu or load["ram_percent"] >= high_ram
        has_tiny = self._model_paths.get("tiny") is not None

        key = "primary"
        reason = "default_primary"
        if routing_enabled and has_tiny and intent == "simple":
            key = "tiny"
            reason = "simple_intent"
        if routing_enabled and has_tiny and high_load and bool(
            self.config.get("force_tiny_on_high_load", True)
        ):
            key = "tiny"
            reason = "high_load"

        return {
            "intent": intent,
            "selected_model_key": key,
            "reason": reason,
            "load": load,
            "tiny_available": has_tiny,
        }

    def generate(self, prompt, max_tokens=512, stop=None):
        model = self._get_model("primary")
        return model.create_completion(
            prompt=prompt, max_tokens=max_tokens, stop=stop, temperature=0.7, top_p=0.95
        )

    def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 512,
        temperature: float = 0.7,
        top_p: float = 0.95,
        model_key: str = "primary",
    ):
        self._active_model_key = model_key
        model = self._get_model(model_key)
        return model.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
        )

    def chat_routed(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 512,
        temperature: float = 0.7,
        top_p: float = 0.95,
    ) -> Tuple[Dict[str, object], Dict[str, object]]:
        route = self.select_model_for_messages(messages)
        result = self.chat(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            model_key=str(route["selected_model_key"]),
        )
        return result, route

    def get_thread_count(self):
        return self.threads

    def model_id_for_key(self, key: str) -> str:
        path = self._model_paths.get(key)
        if not path:
            return "local"
        return Path(str(path)).stem or "local"

    def get_model_id(self):
        return self.model_id_for_key(self._active_model_key)

    @classmethod
    def is_loaded(cls):
        inst = cls._instance
        return inst is not None and bool(getattr(inst, "_models", None))

    @classmethod
    def reset(cls):
        if cls._instance is not None:
            try:
                models = getattr(cls._instance, "_models", {})
                if isinstance(models, dict):
                    models.clear()
            finally:
                cls._instance = None

