from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class IngestedDocument(BaseModel):
    file_name: str
    chunks: int
    source_type: str


class IngestResponse(BaseModel):
    documents: list[IngestedDocument]
    total_chunks: int


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3)
    top_k: Optional[int] = Field(default=None, ge=1, le=20)


class Source(BaseModel):
    file_name: str
    source_type: str
    chunk_id: str
    score: float
    preview: str


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[Source]


class DocumentSummary(BaseModel):
    file_name: str
    source_type: str
    chunks: int
