# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

**Install dependencies:**
```bash
uv sync
```

**Run the server (from repo root):**
```bash
cd backend && uv run uvicorn app:app --reload --port 8000
```

Or use the convenience script (Git Bash / Linux/Mac):
```bash
./run.sh
```

**Windows GUI launcher** (starts server + opens browser):
```bash
uv run python launcher.py
```

The app is served at `http://localhost:8000` (web UI + API). Interactive API docs at `http://localhost:8000/docs`.

There is no test suite. `main.py` in the repo root is an unused placeholder.

## Architecture

Full-stack RAG chatbot: FastAPI backend + plain HTML/JS/CSS frontend served as static files by the same server. The frontend is mounted at `/` via FastAPI's `StaticFiles`; the API lives at `/api/*`.

### Request flow

1. User submits a question via `frontend/` → `POST /api/query`
2. `backend/app.py` passes the query to `RAGSystem.query()`
3. `RAGSystem` calls `AIGenerator.generate_response()` with the `search_course_content` tool available
4. **First Anthropic API call** — `tool_choice: "auto"`: Claude decides whether to search
   - `stop_reason == "end_turn"` → returns answer directly (general knowledge questions)
   - `stop_reason == "tool_use"` → `ToolManager` dispatches to `CourseSearchTool`
5. `CourseSearchTool` queries `VectorStore` (ChromaDB) for relevant chunks, filtered by `RELEVANCE_THRESHOLD`
6. **Second Anthropic API call** — tools omitted, tool results injected as a `user` message; Claude synthesizes the final answer
7. Sources are tracked via `CourseSearchTool.last_sources`; `SessionManager` stores the exchange

### Key components

| File | Responsibility |
|---|---|
| `backend/app.py` | FastAPI app; mounts frontend; auto-loads `../docs/` on startup |
| `backend/rag_system.py` | Orchestrator — wires all components; `add_course_folder(clear_existing=True)` performs a full rebuild |
| `backend/ai_generator.py` | Two-turn Anthropic API loop; `SYSTEM_PROMPT` controls tool-use policy and response style |
| `backend/vector_store.py` | ChromaDB wrapper; `SearchResults.filter_by_threshold()` discards low-relevance chunks |
| `backend/document_processor.py` | Parses `.txt` course files into `Course` + `CourseChunk`; sentence-aware chunking |
| `backend/search_tools.py` | `Tool` ABC → `CourseSearchTool`; `ToolManager` registry |
| `backend/session_manager.py` | In-memory conversation history keyed by session ID; lost on restart |
| `backend/models.py` | Pydantic models: `Course`, `Lesson`, `CourseChunk` |
| `backend/config.py` | Central config dataclass; reads `ANTHROPIC_API_KEY` from `.env` |

### Course document format

Files in `docs/` must follow this structure for `DocumentProcessor` to parse them correctly:

```
Course Title: <title>
Course Link: <url>
Course Instructor: <name>

Lesson 0: <lesson title>
Lesson Link: <url>   ← optional, must immediately follow the Lesson line
<lesson content...>

Lesson 1: <lesson title>
<lesson content...>
```

On startup, `app.py` auto-loads all `.txt`, `.pdf`, and `.docx` files from `../docs/`. Re-running skips already-indexed courses (matched by title via `get_existing_course_titles()`).

### Vector store design

- **`course_catalog` collection**: one document per course (the title), used for fuzzy course-name resolution via semantic search
- **`course_content` collection**: chunked lesson text; metadata includes `course_title`, `lesson_number`, `chunk_index`
- Chunk IDs are `{course_title_with_underscores}_{chunk_index}` where `chunk_index` is global per course — re-ingesting the same course collides IDs (idempotent adds)
- Embedding model: `all-MiniLM-L6-v2` (via `sentence-transformers`) — produces 384-dimensional vectors
- ChromaDB persisted at `backend/chroma_db/`
- **Changing `EMBEDDING_MODEL` requires a full rebuild** (`add_course_folder(clear_existing=True)`) — mixing vector dimensions or semantic spaces across models corrupts search silently or raises a dimension mismatch error at query time

### Configuration

All tuneable values live in `backend/config.py`:

| Parameter | Default | Effect |
|---|---|---|
| `CHUNK_SIZE` | 800 | Max characters per chunk (sentence-boundary aware) |
| `CHUNK_OVERLAP` | 100 | Characters of overlap between consecutive chunks |
| `MAX_RESULTS` | 5 | Number of chunks returned per ChromaDB search |
| `RELEVANCE_THRESHOLD` | 1.0 | Max L2 distance to accept a chunk (0–2.0 range for normalized vectors; lower = stricter; meta-queries like "lesson 4 contents" reach ~1.7+) |
| `MAX_HISTORY` | 2 | Conversation exchanges kept per session (stored in system prompt, not messages array) |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-20250514` | Model used for both API calls per query |

### Session history

Conversation history is injected into the **system prompt** as plain text, not as entries in the `messages` array. This means history counts against the system prompt token budget, not the conversation context window.

### API endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/query` | Main RAG query; accepts `{query, session_id?}`; returns `{answer, sources, session_id}` |
| `GET` | `/api/courses` | Returns total course count and list of indexed course titles |
