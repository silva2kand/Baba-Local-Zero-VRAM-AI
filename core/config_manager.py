import yaml
import os
from pathlib import Path


class ConfigManager:
    _instance = None
    _project_root = Path(__file__).resolve().parents[1]
    _config_path = _project_root / "config" / "config.yaml"
    _env_overrides = {
        "api_key": "BABA_API_KEY",
        "telegram_bot_token": "BABA_TELEGRAM_BOT_TOKEN",
        "telegram_chat_id": "BABA_TELEGRAM_CHAT_ID",
        "model_path": "BABA_MODEL_PATH",
        "tiny_model_path": "BABA_TINY_MODEL_PATH",
        "log_dir": "BABA_LOG_DIR",
    }

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ConfigManager, cls).__new__(cls)
            if cls._config_path.exists():
                with open(cls._config_path, "r", encoding="utf-8") as f:
                    cls._instance.data = yaml.safe_load(f) or {}
            else:
                cls._instance.data = {}
        return cls._instance

    def get(self, key, default=None):
        env_key = self._env_overrides.get(key)
        if env_key:
            env_value = os.environ.get(env_key)
            if env_value is not None and env_value != "":
                return env_value
        return self.data.get(key, default)

    def get_path(self, key, default=None):
        value = self.get(key, default)
        if value is None:
            return None
        path = Path(str(value))
        if path.is_absolute():
            return path
        return (self._project_root / path).resolve()

    def get_log_dir(self):
        value = self.get("log_dir", "logs")
        path = Path(str(value))
        if path.is_absolute():
            return path
        return (self._project_root / path).resolve()

    def as_dict(self):
        merged = dict(self.data)
        for key, env_key in self._env_overrides.items():
            env_value = os.environ.get(env_key)
            if env_value is not None and env_value != "":
                merged[key] = env_value
        return merged

    def set(self, key, value):
        self.data[key] = value

    def save(self):
        with open(self._config_path, "w", encoding="utf-8") as f:
            yaml.dump(self.data, f, default_flow_style=False)
