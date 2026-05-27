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
2. `backend/app.py` passes the query **directly** to `RAGSystem.query()` (no English wrapper added)
3. `RAGSystem` calls `AIGenerator.generate_response()` with both tools available
4. **First Anthropic API call** — `tool_choice: "auto"`: Claude decides whether to search
   - `stop_reason == "end_turn"` → returns answer directly (general knowledge questions)
   - `stop_reason == "tool_use"` → `ToolManager` dispatches to `CourseSearchTool` or `CourseOutlineTool`
5. Tool executes; result is injected as a `user` message
6. **Second Anthropic API call** — tools omitted; Claude synthesizes the final answer
   - If the API returns empty `content[]` (edge case after "no results" tool responses), the tool result text is surfaced directly as the answer
7. Sources are tracked via `CourseSearchTool.last_sources`; `SessionManager` stores the exchange

### Key components

| File | Responsibility |
|---|---|
| `backend/app.py` | FastAPI app; mounts frontend; auto-loads `../docs/` on startup |
| `backend/rag_system.py` | Orchestrator — wires all components; `add_course_folder(clear_existing=True)` performs a full rebuild |
| `backend/ai_generator.py` | Two-turn Anthropic API loop; `SYSTEM_PROMPT` controls tool-use policy and response style |
| `backend/vector_store.py` | ChromaDB wrapper; `SearchResults.filter_by_threshold()` discards low-relevance chunks; `_resolve_course_name()` applies `COURSE_NAME_THRESHOLD` to reject unrelated names |
| `backend/document_processor.py` | Parses `.txt` course files into `Course` + `CourseChunk`; sentence-aware chunking |
| `backend/search_tools.py` | `Tool` ABC → `CourseSearchTool` + `CourseOutlineTool`; `ToolManager` registry |
| `backend/session_manager.py` | In-memory conversation history keyed by session ID; lost on restart |
| `backend/models.py` | Pydantic models: `Course`, `Lesson`, `CourseChunk` |
| `backend/config.py` | Central config dataclass; reads `ANTHROPIC_API_KEY` from `.env` |
| `backend/calibrate_threshold.py` | One-shot script to measure L2 distances and calibrate thresholds after a model change |

### Tools available to the LLM

| Tool | When Claude uses it | Key behaviour |
|---|---|---|
| `search_course_content` | Specific questions about course content | Resolves `course_name` semantically; filters chunks by `RELEVANCE_THRESHOLD` |
| `get_course_outline` | User asks for outline / syllabus / lesson list; also for global course descriptions/overviews (Claude synthesizes a paragraph from lesson titles without listing them) | Returns full lesson structure from `course_catalog` metadata |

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
- Embedding model: `paraphrase-multilingual-MiniLM-L12-v2` (via `sentence-transformers`) — produces 384-dimensional **normalized** vectors; supports 50+ languages so queries in any language retrieve English course content without translation
- `normalize_embeddings=True` is passed to `SentenceTransformerEmbeddingFunction` to guarantee L2 distances are always in the 0–2 range regardless of which model is used
- ChromaDB persisted at `backend/chroma_db/`
- **Changing `EMBEDDING_MODEL` requires a full rebuild** (`POST /api/rebuild` or `add_course_folder(clear_existing=True)`) — mixing vector spaces corrupts search silently. After switching models, re-run `calibrate_threshold.py` to recalibrate `COURSE_NAME_THRESHOLD` and verify `RELEVANCE_THRESHOLD` is still appropriate.

### Course-name resolution

`VectorStore._resolve_course_name()` resolves partial or abbreviated course names (e.g. `"MCP"`, `"Advanced Retrieval"`) to exact titles via semantic search. It rejects matches whose L2 distance exceeds `COURSE_NAME_THRESHOLD` so that completely unrelated strings (e.g. `"Cocina Italiana"`) never silently return wrong course data. The threshold was calibrated using `backend/calibrate_threshold.py`.

### Error handling

- Both Anthropic API calls in `ai_generator.py` are wrapped in `try/except`; errors are returned as readable strings rather than HTTP 500.
- `response.content[0].text` is accessed only after checking that `content` is non-empty and the first block has a `text` attribute, guarding against unexpected API response shapes.
- `ToolManager.execute_tool()` catches `TypeError` (missing/invalid LLM-supplied parameters) and any other exception, returning an error string as the tool result instead of propagating an unhandled exception.

### Configuration

All tuneable values live in `backend/config.py`:

| Parameter | Default | Effect |
|---|---|---|
| `CHUNK_SIZE` | 800 | Max characters per chunk (sentence-boundary aware) |
| `CHUNK_OVERLAP` | 100 | Characters of overlap between consecutive chunks |
| `MAX_RESULTS` | 5 | Number of chunks returned per ChromaDB search |
| `RELEVANCE_THRESHOLD` | 1.2 | Max L2 distance to accept a content chunk (0–2 range for normalized vectors; lower = stricter) |
| `COURSE_NAME_THRESHOLD` | 1.14 | Max L2 distance to accept a course-name match; rejects unrelated strings while passing partial names and acronyms. Recalibrate with `calibrate_threshold.py` after adding courses or changing the embedding model. |
| `MAX_HISTORY` | 2 | Conversation exchanges kept per session (stored in system prompt, not messages array) |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-20250514` | Model used for both API calls per query |

### Session history

Conversation history is injected into the **system prompt** as plain text, not as entries in the `messages` array. This means history counts against the system prompt token budget, not the conversation context window.

### API endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/query` | Main RAG query; accepts `{query, session_id?}`; returns `{answer, sources, session_id}` |
| `GET` | `/api/courses` | Returns total course count and list of indexed course titles |
| `POST` | `/api/rebuild` | Clears and rebuilds the entire vector store index from `../docs/` |
