from __future__ import annotations

from typing import Union

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings, get_settings
from app.embeddings import HashEmbeddingModel
from app.ingestion import DocumentIngestionPipeline
from app.llm import AnswerGenerator
from app.schemas import IngestResponse, IngestedDocument, QueryRequest, QueryResponse
from app.vector_store import VectorStore


def build_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.state.settings = settings
    app.state.embedding_model = HashEmbeddingModel(settings.embedding_dimensions)
    app.state.vector_store = VectorStore(settings, app.state.embedding_model)
    app.state.ingestion = DocumentIngestionPipeline(settings)
    app.state.answer_generator = AnswerGenerator(settings)

    app.mount("/static", StaticFiles(directory="static"), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse("static/index.html")

    @app.get("/health")
    def health() -> dict[str, Union[str, int]]:
        return {
            "status": "ok",
            "indexed_chunks": app.state.vector_store.count(),
        }

    @app.post("/ingest", response_model=IngestResponse)
    async def ingest(files: list[UploadFile] = File(...)):
        ingested: list[IngestedDocument] = []
        total_chunks = 0

        for file in files:
            content = await file.read()
            try:
                source_type, chunks = await app.state.ingestion.load_file(file.filename, content)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

            app.state.ingestion.persist_upload(file.filename, content)
            app.state.vector_store.add_chunks(chunks)
            ingested.append(
                IngestedDocument(
                    file_name=file.filename,
                    source_type=source_type,
                    chunks=len(chunks),
                )
            )
            total_chunks += len(chunks)

        return IngestResponse(documents=ingested, total_chunks=total_chunks)

    @app.post("/query", response_model=QueryResponse)
    def query(payload: QueryRequest, settings: Settings = Depends(get_settings)):
        top_k = payload.top_k or settings.top_k
        contexts, sources = app.state.vector_store.search(payload.question, top_k)
        answer = app.state.answer_generator.generate(payload.question, contexts)
        return QueryResponse(question=payload.question, answer=answer, sources=sources)

    @app.get("/documents")
    def documents():
        return {"documents": app.state.vector_store.list_documents()}

    return app


app = build_app()
