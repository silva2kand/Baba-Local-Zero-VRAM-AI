from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Dict, Iterable, List

import numpy as np


class MemoryManager:
    def __init__(self, base_dir: str = "memory"):
        self.base = Path(base_dir)
        self.short = self.base / "short"
        self.long = self.base / "long"
        self.patterns = self.base / "patterns"
        self.semantic = self.base / "semantic"
        self.semantic_index = self.semantic / "index.jsonl"
        for p in [
            self.short,
            self.long,
            self.patterns,
            self.semantic,
            self.base / "cases",
            self.base / "property",
            self.base / "retail",
        ]:
            p.mkdir(parents=True, exist_ok=True)

    def store_short(self, key: str, data: dict):
        with open(self.short / f"{key}.json", "w", encoding="utf-8") as f:
            json.dump({"timestamp": time.time(), "data": data}, f, ensure_ascii=True)

    def get_short(self, key: str):
        f = self.short / f"{key}.json"
        if f.exists():
            with open(f, "r", encoding="utf-8") as handle:
                return json.load(handle)["data"]
        return None

    def store_long(self, key: str, data: dict):
        with open(self.long / f"{key}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(data, ensure_ascii=True) + "\n")

    def recall_long(self, key_prefix: str, limit: int = 10):
        f = self.long / f"{key_prefix}.jsonl"
        if not f.exists():
            return []
        with open(f, "r", encoding="utf-8") as handle:
            lines = handle.readlines()
        return [json.loads(l) for l in lines[-limit:]]

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r"[a-zA-Z0-9_]+", (text or "").lower())

    @staticmethod
    def _embed_tokens(tokens: List[str], dims: int = 96) -> List[float]:
        vec = np.zeros(dims, dtype=np.float32)
        for tok in tokens:
            vec[hash(tok) % dims] += 1.0
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    @staticmethod
    def _cosine(a: List[float], b: List[float]) -> float:
        if not a or not b:
            return 0.0
        aa = np.array(a, dtype=np.float32)
        bb = np.array(b, dtype=np.float32)
        denom = (np.linalg.norm(aa) * np.linalg.norm(bb))
        if float(denom) == 0.0:
            return 0.0
        return float(np.dot(aa, bb) / denom)

    def _load_semantic_index(self) -> List[dict]:
        if not self.semantic_index.exists():
            return []
        records: List[dict] = []
        with open(self.semantic_index, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except Exception:
                    continue
        return records

    def _write_semantic_index(self, records: List[dict]) -> None:
        with open(self.semantic_index, "w", encoding="utf-8") as handle:
            for rec in records:
                handle.write(json.dumps(rec, ensure_ascii=True) + "\n")

    @staticmethod
    def _chunk_text(text: str, chunk_size: int = 1200, overlap: int = 200) -> List[str]:
        if len(text) <= chunk_size:
            return [text]
        chunks = []
        step = max(100, chunk_size - overlap)
        for start in range(0, len(text), step):
            chunk = text[start : start + chunk_size]
            if chunk:
                chunks.append(chunk)
            if start + chunk_size >= len(text):
                break
        return chunks

    def index_files(self, files: Iterable[Path], source: str = "workspace") -> int:
        existing = self._load_semantic_index()
        by_id = {rec.get("id"): rec for rec in existing if rec.get("id")}
        new_count = 0
        now = int(time.time())
        for path in files:
            try:
                if not path.exists() or not path.is_file():
                    continue
                text = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            chunks = self._chunk_text(text)
            for idx, chunk in enumerate(chunks):
                tokens = self._tokenize(chunk)
                if not tokens:
                    continue
                rec_id = f"{path.resolve()}::{idx}"
                by_id[rec_id] = {
                    "id": rec_id,
                    "path": str(path.resolve()),
                    "chunk_index": idx,
                    "source": source,
                    "text": chunk[:2000],
                    "tokens": tokens[:256],
                    "vector": self._embed_tokens(tokens),
                    "updated_at": now,
                }
                new_count += 1
        self._write_semantic_index(list(by_id.values()))
        return new_count

    def index_workspace(
        self,
        root_dir: str = ".",
        max_files: int = 200,
        include_suffixes: List[str] | None = None,
    ) -> int:
        include_suffixes = include_suffixes or [".py", ".md", ".txt", ".yaml", ".yml", ".json"]
        root = Path(root_dir).resolve()
        ignore_dirs = {".git", ".venv", "venv", "__pycache__", "node_modules", "logs"}
        candidates: List[Path] = []
        for p in root.rglob("*"):
            if len(candidates) >= max_files:
                break
            if p.is_dir():
                continue
            if any(part in ignore_dirs for part in p.parts):
                continue
            if p.suffix.lower() not in include_suffixes:
                continue
            if p.stat().st_size > 300_000:
                continue
            candidates.append(p)
        return self.index_files(candidates, source="workspace")

    def hybrid_search(self, query: str, top_k: int = 3) -> List[dict]:
        docs = self._load_semantic_index()
        if not docs:
            return []
        query_tokens = self._tokenize(query)
        query_set = set(query_tokens)
        query_vec = self._embed_tokens(query_tokens)
        scored: List[dict] = []
        for doc in docs:
            doc_tokens = doc.get("tokens", [])
            doc_set = set(doc_tokens)
            overlap = len(query_set.intersection(doc_set))
            keyword_score = overlap / max(1, len(query_set))
            vector_score = self._cosine(query_vec, doc.get("vector", []))
            score = (0.6 * keyword_score) + (0.4 * vector_score)
            if score <= 0.0:
                continue
            scored.append(
                {
                    "path": doc.get("path", ""),
                    "chunk_index": doc.get("chunk_index", 0),
                    "text": doc.get("text", ""),
                    "score": score,
                    "keyword_score": keyword_score,
                    "vector_score": vector_score,
                }
            )
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]

    def vector_search(self, query: str, top_k: int = 3):
        return self.hybrid_search(query, top_k=top_k)

