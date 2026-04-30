from __future__ import annotations

import hashlib
import math
import re

import numpy as np


TOKEN_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_\-]+")


class HashEmbeddingModel:
    """Small local embedding model for deterministic, offline RAG demos.

    Production deployments can replace this class with a hosted or transformer
    embedding provider without changing the vector store contract.
    """

    def __init__(self, dimensions: int = 384):
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        vector = np.zeros(self.dimensions, dtype=np.float32)
        tokens = TOKEN_PATTERN.findall(text.lower())

        for token in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "little") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign

        norm = math.sqrt(float(np.dot(vector, vector)))
        if norm == 0:
            return vector.tolist()

        return (vector / norm).tolist()
