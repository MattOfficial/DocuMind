"""
Lightweight persistent vector store using NumPy.

No native compilation required — pure Python + NumPy.
Demonstrates vector similarity search under the hood.
"""

import json
import os
import numpy as np
from pathlib import Path
from threading import Lock
from typing import Any


class VectorStore:
    """
    A simple, file-persisted vector store using cosine similarity.

    Each collection stores:
    - embeddings as a NumPy matrix (n × dim)
    - documents (text) and metadata as parallel lists
    - IDs for deduplication / deletion

    Persisted as .npz (embeddings) + .json (metadata) files.
    """

    def __init__(self, persist_dir: str):
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self._collections: dict[str, _Collection] = {}
        self._lock = Lock()

    def get_or_create_collection(self, name: str) -> "_Collection":
        with self._lock:
            if name not in self._collections:
                self._collections[name] = _Collection(name, self.persist_dir)
            return self._collections[name]

    def delete_collection(self, name: str) -> None:
        with self._lock:
            if name in self._collections:
                self._collections[name].clear()
                del self._collections[name]


class _Collection:
    """A single named collection of vectors with metadata."""

    def __init__(self, name: str, base_dir: Path):
        self.name = name
        self._emb_path = base_dir / f"{name}_embeddings.npz"
        self._meta_path = base_dir / f"{name}_metadata.json"
        self._lock = Lock()

        # In-memory state
        self._ids: list[str] = []
        self._documents: list[str] = []
        self._metadatas: list[dict] = []
        self._embeddings: np.ndarray | None = None  # shape: (n, dim)

        self._load()

    # ── Public API ──────────────────────────────────────────────────

    def count(self) -> int:
        return len(self._ids)

    def add(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict] | None = None,
    ) -> None:
        """Add vectors to the collection (skip duplicates)."""
        with self._lock:
            new_embs = []
            for i, vid in enumerate(ids):
                if vid in self._ids:
                    continue
                self._ids.append(vid)
                self._documents.append(documents[i])
                self._metadatas.append(metadatas[i] if metadatas else {})
                new_embs.append(embeddings[i])

            if new_embs:
                new_matrix = np.array(new_embs, dtype=np.float32)
                if self._embeddings is not None and len(self._embeddings) > 0:
                    self._embeddings = np.vstack([self._embeddings, new_matrix])
                else:
                    self._embeddings = new_matrix
                self._save()

    def query(
        self,
        query_embedding: list[float],
        n_results: int = 5,
        where: dict[str, Any] | None = None,
    ) -> dict:
        """
        Find the top-k most similar vectors using cosine similarity.

        Returns: {ids, documents, metadatas, distances} matching ChromaDB's shape.
        """
        if self._embeddings is None or len(self._embeddings) == 0:
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

        # Apply metadata filter
        mask = self._build_filter_mask(where)
        indices = np.where(mask)[0]

        if len(indices) == 0:
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

        # Cosine similarity
        query_vec = np.array(query_embedding, dtype=np.float32)
        query_norm = query_vec / (np.linalg.norm(query_vec) + 1e-10)

        filtered_embs = self._embeddings[indices]
        norms = np.linalg.norm(filtered_embs, axis=1, keepdims=True) + 1e-10
        normalized = filtered_embs / norms

        similarities = normalized @ query_norm  # cosine similarity

        # Top-k
        k = min(n_results, len(similarities))
        top_k_local = np.argsort(similarities)[::-1][:k]
        top_k_global = indices[top_k_local]

        # Convert similarity to distance (ChromaDB convention: distance = 1 - similarity for cosine)
        # But we actually want to keep it simple: distance where 0 = identical
        distances = 1.0 - similarities[top_k_local]

        return {
            "ids": [[self._ids[i] for i in top_k_global]],
            "documents": [[self._documents[i] for i in top_k_global]],
            "metadatas": [[self._metadatas[i] for i in top_k_global]],
            "distances": [[float(d) for d in distances]],
        }

    def get(self, where: dict[str, Any] | None = None) -> dict:
        """Get items matching a filter. Returns {ids}."""
        mask = self._build_filter_mask(where)
        indices = np.where(mask)[0]
        return {"ids": [self._ids[i] for i in indices]}

    def delete(self, ids: list[str]) -> None:
        """Delete items by ID."""
        with self._lock:
            keep = [i for i, vid in enumerate(self._ids) if vid not in set(ids)]
            self._ids = [self._ids[i] for i in keep]
            self._documents = [self._documents[i] for i in keep]
            self._metadatas = [self._metadatas[i] for i in keep]
            if self._embeddings is not None and len(keep) > 0:
                self._embeddings = self._embeddings[keep]
            else:
                self._embeddings = None
            self._save()

    def clear(self) -> None:
        """Remove all data and delete files."""
        with self._lock:
            self._ids.clear()
            self._documents.clear()
            self._metadatas.clear()
            self._embeddings = None
            if self._emb_path.exists():
                os.remove(self._emb_path)
            if self._meta_path.exists():
                os.remove(self._meta_path)

    # ── Private helpers ─────────────────────────────────────────────

    def _build_filter_mask(self, where: dict[str, Any] | None) -> np.ndarray:
        """Build a boolean mask from a metadata filter."""
        n = len(self._ids)
        if not where or n == 0:
            return np.ones(n, dtype=bool)

        mask = np.ones(n, dtype=bool)
        for key, value in where.items():
            if isinstance(value, dict) and "$in" in value:
                # {"field": {"$in": [v1, v2, ...]}}
                allowed = set(value["$in"])
                for i in range(n):
                    if self._metadatas[i].get(key) not in allowed:
                        mask[i] = False
            else:
                # {"field": exact_value}
                for i in range(n):
                    if self._metadatas[i].get(key) != value:
                        mask[i] = False
        return mask

    def _save(self) -> None:
        """Persist to disk."""
        if self._embeddings is not None and len(self._embeddings) > 0:
            np.savez_compressed(self._emb_path, embeddings=self._embeddings)
        meta = {
            "ids": self._ids,
            "documents": self._documents,
            "metadatas": self._metadatas,
        }
        with open(self._meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f)

    def _load(self) -> None:
        """Load from disk if files exist."""
        if self._meta_path.exists():
            with open(self._meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            self._ids = meta.get("ids", [])
            self._documents = meta.get("documents", [])
            self._metadatas = meta.get("metadatas", [])

        if self._emb_path.exists():
            data = np.load(self._emb_path)
            self._embeddings = data["embeddings"]
        else:
            self._embeddings = None
