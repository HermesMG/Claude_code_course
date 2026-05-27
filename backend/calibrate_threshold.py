"""One-shot script to measure L2 distances for real vs fake course names.
Run from the backend directory:  uv run python calibrate_threshold.py
"""
import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

client = chromadb.PersistentClient(
    path="./chroma_db",
    settings=Settings(anonymized_telemetry=False)
)
ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2",
    normalize_embeddings=True
)
catalog = client.get_collection("course_catalog", embedding_function=ef)

queries = [
    ("MCP",                                           "REAL"),
    ("MCP Anthropic",                                 "REAL"),
    ("MCP Build Rich Context",                        "REAL"),
    ("MCP: Build Rich-Context AI Apps with Anthropic","REAL"),
    ("Advanced Retrieval",                            "REAL"),
    ("Advanced Retrieval for AI with Chroma",         "REAL"),
    ("Computer Use",                                  "REAL"),
    ("Claude Code",                                   "REAL"),
    ("Prompt Compression",                            "REAL"),
    ("Claude Skills",                                 "REAL"),
    ("Claude Projects",                               "REAL"),
    ("Cocina Italiana",                               "FAKE"),
    ("Deep Learning avanzado",                        "FAKE"),
    ("Recetas de cocina",                             "FAKE"),
    ("Historia medieval",                             "FAKE"),
    ("machine learning basics",                       "FAKE"),
]

print(f"{'Dist':>6}  {'Tipo':<6}  {'Query':<50}  Best match")
print("-" * 120)
for q, kind in queries:
    r = catalog.query(query_texts=[q], n_results=1)
    dist = r["distances"][0][0]
    match = r["metadatas"][0][0]["title"] if r["metadatas"][0] else "N/A"
    print(f"{dist:>6.3f}  [{kind}]  {q:<50}  {match[:50]}")
