# DocuMind — Document Intelligence System

An AI-powered Retrieval-Augmented Generation (RAG) system that lets you upload documents and ask natural-language questions about their content. Combines semantic search, keyword search, and LLM generation to deliver grounded, accurate answers.

## Demo

<!-- Replace the link below with your demo video -->

> 🎥 **Demo video coming soon** — A walkthrough of the full upload → query → answer workflow.

<!--
To embed a video, replace this section with one of the following:

GitHub-hosted video (drag & drop into the README editor):
https://github.com/user-attachments/assets/your-video-id

YouTube link:
[![Demo Video](https://img.youtube.com/vi/YOUR_VIDEO_ID/maxresdefault.jpg)](https://www.youtube.com/watch?v=YOUR_VIDEO_ID)

Direct MP4 link:
https://github.com/syedaAnusha/Document-Intelligence-System/assets/your-video.mp4
-->

## Features

- **Document Upload** — PDF, TXT, and DOCX files (up to 10 MB) with drag-and-drop support
- **Hybrid Retrieval** — Vector similarity search (pgvector) + full-text keyword search (PostgreSQL tsvector)
- **Multi-Query Expansion** — LLM generates query variations to improve recall
- **Context-Aware Chunking** — Overlapping sentence-boundary chunks with NLTK tokenization
- **Negation Awareness** — Detects negation patterns and adjusts retrieval and prompting
- **Cross-Document Comparison** — Labels passages by source for multi-document queries
- **Streaming Responses** — Real-time token streaming via Server-Sent Events
- **Markdown Rendering** — Rich formatting with tables, code blocks, and GitHub-flavored markdown

## Tech Stack

### Backend

| Component             | Technology                                               |
| --------------------- | -------------------------------------------------------- |
| Framework             | FastAPI                                                  |
| Vector Database       | PostgreSQL 16 + pgvector (HNSW index, cosine similarity) |
| Full-Text Search      | PostgreSQL tsvector + GIN index                          |
| Embeddings            | sentence-transformers `all-mpnet-base-v2` (768-dim)      |
| PDF Extraction        | pypdf (layout mode)                                      |
| Sentence Tokenization | NLTK Punkt                                               |
| LLM                   | Groq API — Llama 3.1 8B Instant                          |

### Frontend

| Component    | Technology                  |
| ------------ | --------------------------- |
| UI Framework | React 19 + TypeScript       |
| Build Tool   | Vite                        |
| Styling      | Tailwind CSS                |
| Markdown     | React Markdown + remark-gfm |
| Icons        | Lucide React                |

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app, CORS, lifespan, routers
│   │   ├── routes/
│   │   │   ├── upload.py              # POST /upload, GET /chunks, POST /debug/upload
│   │   │   └── query.py              # POST /query, POST /query/stream
│   │   └── services/
│   │       ├── embeddings.py          # SentenceTransformer wrapper (768-dim)
│   │       ├── retrieval.py           # PostgreSQL + pgvector + full-text search
│   │       └── rag_pipeline.py        # RAG pipeline (chunk → retrieve → generate)
│   ├── tests/
│   │   └── test_pipeline_failures.py  # 59 tests covering edge cases
│   ├── requirements.txt
│   └── docs/
│       └── API.md
│
└── frontend/
    ├── src/
    │   ├── api/client.ts              # Axios HTTP client
    │   ├── components/
    │   │   ├── Chat.tsx               # Conversation interface
    │   │   ├── Sidebar.tsx            # File upload with drag-and-drop
    │   │   ├── MarkdownMessage.tsx    # Styled markdown renderer
    │   │   ├── Upload.tsx             # Upload component
    │   │   └── WelcomeContent.tsx     # Onboarding screen
    │   ├── hooks/
    │   │   ├── useChat.ts             # Chat state management
    │   │   └── useUpload.ts           # Upload state management
    │   └── pages/
    │       └── Home.tsx               # Main page layout
    ├── package.json
    └── vite.config.ts
```

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js / Bun
- PostgreSQL 16 with pgvector extension
- Groq API key ([console.groq.com](https://console.groq.com))

### Database Setup

```bash
# Run PostgreSQL with pgvector via Docker
docker run -d \
  --name pgvector \
  -e POSTGRES_PASSWORD=postgres \
  -p 5433:5432 \
  pgvector/pgvector:pg16

# Create the database
docker exec -it pgvector psql -U postgres -c "CREATE DATABASE doc_intelligence;"
```

### Backend

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate        # macOS/Linux
.\venv\Scripts\Activate.ps1     # Windows

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL="postgresql://postgres:postgres@localhost:5433/doc_intelligence"
export GROQ_API_KEY="your-groq-api-key"

# Run the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API runs at **http://localhost:8000** with interactive docs at **http://localhost:8000/docs**.

### Frontend

```bash
cd frontend

# Install dependencies
bun install

# Start dev server
bun run dev
```

The frontend runs at **http://localhost:5173**.

## Environment Variables

### Backend

| Variable       | Required | Default                                                          | Description                  |
| -------------- | -------- | ---------------------------------------------------------------- | ---------------------------- |
| `DATABASE_URL` | Yes      | `postgresql://postgres:postgres@localhost:5432/doc_intelligence` | PostgreSQL connection string |
| `GROQ_API_KEY` | Yes      | —                                                                | Groq API key                 |
| `GROQ_MODEL`   | No       | `llama-3.1-8b-instant`                                           | Groq model name              |

### Frontend

| Variable       | Default                 | Description          |
| -------------- | ----------------------- | -------------------- |
| `VITE_API_URL` | `http://localhost:8000` | Backend API base URL |

## API Endpoints

| Method | Endpoint        | Description                         |
| ------ | --------------- | ----------------------------------- |
| `GET`  | `/`             | Health check                        |
| `GET`  | `/health`       | Health status                       |
| `POST` | `/upload`       | Upload a document (PDF/TXT)         |
| `GET`  | `/chunks`       | List stored chunks (debug)          |
| `POST` | `/query`        | Query documents                     |
| `POST` | `/query/stream` | Query with streaming response (SSE) |

See [backend/docs/API.md](backend/docs/API.md) for full API documentation.

## How It Works

### Ingestion Pipeline

1. **Extract** — Text extracted from PDF (layout mode) or plain text
2. **Clean** — Normalize whitespace, remove null bytes, preserve paragraph structure
3. **Chunk** — Split into ~200-word overlapping chunks using NLTK sentence tokenization
4. **Embed** — Generate 768-dimensional vectors via `all-mpnet-base-v2`
5. **Store** — Insert into PostgreSQL with pgvector HNSW index

### Query Pipeline

1. **Multi-Query Generation** — LLM generates 3 query variations to improve recall
2. **Hybrid Retrieval** — Vector similarity search + full-text keyword search
3. **Context Expansion** — Fetch neighboring chunks (±1) for surrounding context
4. **Metadata Filtering** — Optional filtering by source document or document ID
5. **Generation** — Groq Llama 3.1 synthesizes a grounded answer from retrieved passages

## Testing

```bash
cd backend

# Run all tests
python -m pytest tests/ -v --tb=short

# Skip integration tests (no DB required)
python -m pytest tests/ -v --tb=short -m "not integration"
```

The test suite includes 59 tests covering text cleaning, sentence splitting, chunking edge cases, and pipeline failure modes.

## License

This project is for educational and personal use.
