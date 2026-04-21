import json, os, numpy as np
from pathlib import Path

class MemoryManager:
    def __init__(self, base_dir="memory"):
        self.base = Path(base_dir)
        self.short = self.base / "short"
        self.long = self.base / "long"
        self.patterns = self.base / "patterns"
        for p in [self.short, self.long, self.patterns, self.base/"cases", self.base/"property", self.base/"retail"]:
            p.mkdir(parents=True, exist_ok=True)

    def store_short(self, key: str, data: dict):
        with open(self.short / f"{key}.json", "w") as f:
            json.dump({"timestamp": __import__("time").time(), "data": data}, f)

    def get_short(self, key: str):
        f = self.short / f"{key}.json"
        if f.exists():
            return json.load(open(f))["data"]
        return None

    def store_long(self, key: str, data: dict):
        # Append to long-term file
        with open(self.long / f"{key}.jsonl", "a") as f:
            f.write(json.dumps(data) + "\n")

    def recall_long(self, key_prefix: str, limit=10):
        # Simple retrieval: return last N entries
        f = self.long / f"{key_prefix}.jsonl"
        if not f.exists():
            return []
        lines = open(f).readlines()
        return [json.loads(l) for l in lines[-limit:]]

    def vector_search(self, query: str, top_k=3):
        # Stub: use simple keyword matching for RAG
        # In production, add sentence-transformers or FAISS
        return []
