import os
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

@dataclass
class Config:
    """Configuration settings for the RAG system"""
    # Anthropic API settings
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"
    
    # Embedding model settings
    EMBEDDING_MODEL: str = "paraphrase-multilingual-MiniLM-L12-v2"
    
    # Document processing settings
    CHUNK_SIZE: int = 800       # Size of text chunks for vector storage
    CHUNK_OVERLAP: int = 100     # Characters to overlap between chunks
    MAX_RESULTS: int = 5         # Maximum search results to return
    MAX_HISTORY: int = 2         # Number of conversation messages to remember
    RELEVANCE_THRESHOLD: float = 1.2  # Max L2 distance to accept a chunk as relevant (0–2.0 range for normalized vectors); raised from 1.0 to handle cross-language queries
    COURSE_NAME_THRESHOLD: float = 1.14  # Max L2 distance to accept a course-name match.
    # Calibrated against paraphrase-multilingual-MiniLM-L12-v2 with normalize_embeddings=True
    # (L2 range 0–2, same scale as all-MiniLM-L6-v2):
    #   real partial names incl. bare acronyms ("MCP"): 0–1.126 → accepted
    #   clearly unrelated strings:                      1.162–1.685 → rejected
    # Gap ~0.036 units. Re-run calibrate_threshold.py if the course catalog changes
    # significantly or the embedding model is replaced.
    
    # Database paths
    CHROMA_PATH: str = "./chroma_db"  # ChromaDB storage location

config = Config()


