# DataSage RAG Assistant

DataSage is a Retrieval-Augmented Generation (RAG) AI assistant that answers questions using your own PDFs, CSV files, text files, and Markdown documents. It demonstrates the complete RAG lifecycle: document ingestion, parsing, preprocessing, embedding generation, vector storage, semantic retrieval, and response generation through a clean API and a simple browser UI.

## Why This Was Built

General-purpose LLMs are powerful, but they do not automatically know the private documents, reports, exports, policies, and datasets inside a project or organization. DataSage solves that gap by grounding answers in custom uploaded data sources instead of relying only on a model's training data.

This project is useful for prototypes such as internal knowledge assistants, document Q&A tools, analyst copilots, and support systems that need answers backed by specific source material.

## What It Solves

- Parses PDF, CSV, TXT, and Markdown files into clean text.
- Splits large documents into searchable chunks.
- Generates local deterministic embeddings for each chunk.
- Stores vectors in a persistent local vector database.
- Retrieves the most relevant context for each question.
- Generates context-aware answers with an LLM when configured.
- Falls back to a local grounded answer when no LLM API key is available.
- Exposes API endpoints for ingestion, querying, health checks, and document listing.
- Includes a small web interface for uploading documents and asking questions.

## Architecture

```text
User files
   |
   v
Ingestion pipeline
   |-- PDF parsing with pypdf
   |-- CSV row normalization
   |-- text cleaning and chunking
   v
Embedding model
   |
   v
Local vector database
   |
   v
Semantic retrieval
   |
   v
LLM answer generation
   |
   v
API / UI response with sources
```

## Project Structure

```text
app/
  config.py        Environment and runtime settings
  embeddings.py    Local embedding model
  ingestion.py     File parsing, cleaning, and chunking
  llm.py           OpenAI-backed or local answer generation
  main.py          FastAPI app and API routes
  schemas.py       Request and response models
  vector_store.py  Local vector persistence and retrieval
static/
  index.html       Simple browser UI
  styles.css       UI styling
  app.js           Upload and chat interactions
sample_data/
  company_metrics.csv
requirements.txt
.env.example
```

## Setup

Create and activate a virtual environment:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a local environment file:

```bash
cp .env.example .env
```

On Windows PowerShell, use:

```powershell
Copy-Item .env.example .env
```

## Optional LLM Configuration

The app works without an API key by returning retrieved context as a grounded local answer. To enable generated LLM responses, set these values in `.env`:

```text
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

## Run the Application

Start the API and UI:

```bash
uvicorn app.main:app --reload
```

Open the UI:

```text
http://127.0.0.1:8000
```

Interactive API docs are available at:

```text
http://127.0.0.1:8000/docs
```

## Try the End-to-End Flow

1. Start the server.
2. Open `http://127.0.0.1:8000`.
3. Upload `sample_data/company_metrics.csv`.
4. Ask: `Which quarter had the highest revenue?`
5. Review the answer and cited source snippets.

## API Endpoints

### Health

```http
GET /health
```

Returns service status and the number of indexed chunks.

### Ingest Documents

```http
POST /ingest
```

Multipart form field:

```text
files: one or more .pdf, .csv, .txt, or .md files
```

Example:

```bash
curl -X POST "http://127.0.0.1:8000/ingest" \
  -F "files=@sample_data/company_metrics.csv"
```

### Ask a Question

```http
POST /query
```

Request body:

```json
{
  "question": "Which quarter had the highest revenue?",
  "top_k": 5
}
```

Example:

```bash
curl -X POST "http://127.0.0.1:8000/query" \
  -H "Content-Type: application/json" \
  -d "{\"question\":\"Which quarter had the highest revenue?\"}"
```

### List Indexed Documents

```http
GET /documents
```

Returns document names, file types, and chunk counts.

## Configuration

Settings can be changed in `.env`:

| Variable | Description | Default |
| --- | --- | --- |
| `DATA_DIR` | Local storage directory | `./data` |
| `CHROMA_DIR` | Reserved for Chroma or other vector DB integrations | `./data/chroma` |
| `COLLECTION_NAME` | Vector collection name | `datasage_documents` |
| `EMBEDDING_DIMENSIONS` | Local embedding vector size | `384` |
| `CHUNK_SIZE` | Characters per chunk | `900` |
| `CHUNK_OVERLAP` | Overlap between chunks | `150` |
| `TOP_K` | Default retrieved chunks per query | `5` |
| `OPENAI_API_KEY` | Optional key for generated answers | empty |
| `OPENAI_MODEL` | Chat model for answer generation | `gpt-4o-mini` |

## Future Enhancements

- Improve retrieval accuracy with transformer embeddings, hybrid keyword and vector search, reranking, and metadata filters.
- Add support for DOCX, HTML, JSON, email archives, databases, and cloud storage connectors.
- Implement user authentication, per-user document collections, role-based access, and audit logs.
- Add citations that include page numbers, row numbers, and direct document links.
- Stream LLM responses for a smoother chat experience.
- Add background ingestion jobs for large documents.
- Optimize performance with batched embeddings, async workers, caching, and horizontal scaling.
- Add automated tests for ingestion, retrieval quality, API behavior, and UI workflows.
- Add observability for latency, retrieval scores, token usage, and failed ingestions.

## Notes

The default embedding model and vector store are deterministic and local so the project can run without downloading model weights or requiring a separate database service. For production-quality semantic search, replace `HashEmbeddingModel` with a stronger embedding provider and use a managed vector database such as Chroma, Qdrant, Weaviate, Pinecone, or pgvector.
