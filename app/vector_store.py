from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from app.config import Settings
from app.embeddings import HashEmbeddingModel
from app.ingestion import DocumentChunk
from app.schemas import DocumentSummary, Source


class VectorStore:
    def __init__(self, settings: Settings, embedding_model: HashEmbeddingModel):
        self.settings = settings
        self.embedding_model = embedding_model
        self.path = Path(settings.data_dir) / "vector_store.json"
        self.records = self._load()

    def add_chunks(self, chunks: list[DocumentChunk]) -> None:
        if not chunks:
            return

        texts = [chunk.text for chunk in chunks]
        embeddings = self.embedding_model.embed(texts)
        for chunk, embedding in zip(chunks, embeddings):
            self.records.append(
                {
                    "id": chunk.id,
                    "document": chunk.text,
                    "metadata": chunk.metadata,
                    "embedding": embedding,
                }
            )
        self._save()

    def search(self, query: str, top_k: int) -> tuple[list[str], list[Source]]:
        if not self.records:
            return [], []

        query_embedding = np.array(self.embedding_model.embed([query])[0], dtype=np.float32)
        scored = []
        for record in self.records:
            embedding = np.array(record["embedding"], dtype=np.float32)
            score = float(np.dot(query_embedding, embedding))
            scored.append((score, record))

        scored.sort(key=lambda item: item[0], reverse=True)
        matches = scored[:top_k]

        sources: list[Source] = []
        documents: list[str] = []
        for score, record in matches:
            text = record["document"]
            metadata = record["metadata"]
            documents.append(text)
            sources.append(
                Source(
                    file_name=str(metadata.get("file_name", "unknown")),
                    source_type=str(metadata.get("source_type", "unknown")),
                    chunk_id=record["id"],
                    score=max(0.0, score),
                    preview=self._preview(text),
                )
            )

        return documents, sources

    def list_documents(self) -> list[DocumentSummary]:
        grouped: dict[tuple[str, str], int] = defaultdict(int)

        for record in self.records:
            metadata = record["metadata"]
            key = (
                str(metadata.get("file_name", "unknown")),
                str(metadata.get("source_type", "unknown")),
            )
            grouped[key] += 1

        return [
            DocumentSummary(file_name=file_name, source_type=source_type, chunks=chunks)
            for (file_name, source_type), chunks in sorted(grouped.items())
        ]

    def count(self) -> int:
        return len(self.records)

    def _preview(self, text: str, limit: int = 260) -> str:
        normalized = " ".join(text.split())
        if len(normalized) <= limit:
            return normalized
        return normalized[: limit - 3].rstrip() + "..."

    def _load(self) -> list[dict]:
        if not self.path.exists():
            return []
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.records, indent=2), encoding="utf-8")
