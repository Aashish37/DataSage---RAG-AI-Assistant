from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Union
from uuid import uuid4

from pypdf import PdfReader

from app.config import Settings


@dataclass
class DocumentChunk:
    id: str
    text: str
    metadata: dict[str, Union[str, int]]


class DocumentIngestionPipeline:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def load_file(self, file_name: str, content: bytes) -> tuple[str, list[DocumentChunk]]:
        source_type = Path(file_name).suffix.lower().lstrip(".")
        if source_type == "pdf":
            text = self._read_pdf(content)
        elif source_type == "csv":
            text = self._read_csv(content)
        elif source_type in {"txt", "md"}:
            text = content.decode("utf-8", errors="ignore")
        else:
            raise ValueError(f"Unsupported file type: .{source_type or 'unknown'}")

        text = self._clean_text(text)
        chunks = self._chunk_text(text, file_name=file_name, source_type=source_type)
        return source_type, chunks

    def persist_upload(self, file_name: str, content: bytes) -> Path:
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", file_name)
        target = self.settings.uploads_dir / safe_name
        target.write_bytes(content)
        return target

    def _read_pdf(self, content: bytes) -> str:
        reader = PdfReader(io.BytesIO(content))
        pages = []
        for page_number, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""
            pages.append(f"[Page {page_number}]\n{page_text}")
        return "\n\n".join(pages)

    def _read_csv(self, content: bytes) -> str:
        decoded = content.decode("utf-8-sig", errors="ignore")
        rows = csv.DictReader(io.StringIO(decoded))
        if rows.fieldnames:
            lines = []
            for row_number, row in enumerate(rows, start=1):
                values = [f"{key}: {value}" for key, value in row.items()]
                lines.append(f"Row {row_number}. " + "; ".join(values))
            return "\n".join(lines)

        fallback_rows = csv.reader(io.StringIO(decoded))
        return "\n".join(", ".join(row) for row in fallback_rows)

    def _clean_text(self, text: str) -> str:
        text = text.replace("\x00", " ")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _chunk_text(self, text: str, file_name: str, source_type: str) -> list[DocumentChunk]:
        if not text:
            return []

        chunk_size = self.settings.chunk_size
        overlap = min(self.settings.chunk_overlap, chunk_size // 2)
        chunks: list[DocumentChunk] = []
        start = 0
        sequence = 1

        while start < len(text):
            end = min(start + chunk_size, len(text))
            window = text[start:end]
            if end < len(text):
                split_at = max(window.rfind("\n\n"), window.rfind(". "), window.rfind("\n"))
                if split_at > chunk_size * 0.55:
                    end = start + split_at + 1
                    window = text[start:end]

            chunks.append(
                DocumentChunk(
                    id=f"{uuid4()}",
                    text=window.strip(),
                    metadata={
                        "file_name": file_name,
                        "source_type": source_type,
                        "chunk_index": sequence,
                    },
                )
            )

            sequence += 1
            if end >= len(text):
                break
            start = max(0, end - overlap)

        return chunks
