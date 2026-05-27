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
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    
    # Document processing settings
    CHUNK_SIZE: int = 800       # Size of text chunks for vector storage
    CHUNK_OVERLAP: int = 100     # Characters to overlap between chunks
    MAX_RESULTS: int = 5         # Maximum search results to return
    MAX_HISTORY: int = 2         # Number of conversation messages to remember
    RELEVANCE_THRESHOLD: float = 1.2  # Max L2 distance to accept a chunk as relevant (0–2.0 range for normalized vectors); raised from 1.0 to handle cross-language queries
    COURSE_NAME_THRESHOLD: float = 1.1  # Max L2 distance to accept a course-name match.
    # Calibrated against all-MiniLM-L6-v2 on the current course catalog:
    #   real partial names (≥2 words): 0.43–0.90  → accepted
    #   clearly unrelated strings:     1.32–1.55  → rejected
    # Gap between groups is ~0.4 units, giving comfortable margin.
    # Pure 2-3 letter acronyms ("MCP") score ~1.55 and are rejected;
    # instruct Claude to include ≥2 descriptive words in course_name.
    
    # Database paths
    CHROMA_PATH: str = "./chroma_db"  # ChromaDB storage location

config = Config()


