import psutil
from pathlib import Path
from typing import Dict, List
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

        config = ConfigManager()

        total_threads = psutil.cpu_count(logical=True)
        requested_threads = config.get("threads", 0)

        if requested_threads == 0 or requested_threads >= total_threads:
            self.threads = max(1, total_threads - 2)
        else:
            self.threads = requested_threads

        model_path = config.get_path("model_path")
        ctx_size = config.get("ctx_size", 8192)
        n_gpu_layers = config.get("n_gpu_layers", 0)

        self.llm = Llama(
            model_path=str(model_path) if model_path else "",
            n_ctx=ctx_size,
            n_threads=self.threads,
            n_gpu_layers=n_gpu_layers,
            use_mlock=True,
            use_mmap=True,
            verbose=False,
            n_batch=512,
        )

    def generate(self, prompt, max_tokens=512, stop=None):
        return self.llm.create_completion(
            prompt=prompt, max_tokens=max_tokens, stop=stop, temperature=0.7, top_p=0.95
        )

    def chat(self, messages: List[Dict[str, str]], max_tokens: int = 512, temperature: float = 0.7, top_p: float = 0.95):
        return self.llm.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
        )

    def get_thread_count(self):
        return self.threads

    def get_model_id(self):
        config = ConfigManager()
        model_path = config.get_path("model_path")
        if not model_path:
            return "local"
        return Path(str(model_path)).stem or "local"

    @classmethod
    def is_loaded(cls):
        inst = cls._instance
        return inst is not None and hasattr(inst, "llm")

    @classmethod
    def reset(cls):
        if cls._instance is not None:
            try:
                llm = getattr(cls._instance, "llm", None)
                if llm is not None:
                    del llm
            finally:
                cls._instance = None
