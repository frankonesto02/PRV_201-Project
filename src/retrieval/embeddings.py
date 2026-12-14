"""Turn text into vectors. The real model is loaded lazily so tests don't need it."""
import os
from typing import Callable, List

Embedder = Callable[[List[str]], List[List[float]]]

def default_embedder(model_name: str = "") -> Embedder:
    """Return a function that embeds a list of strings with sentence-transformers."""
    from sentence_transformers import SentenceTransformer 
    model_name = model_name or os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    model = SentenceTransformer(model_name)

    def embed(texts: List[str]) -> List[List[float]]:
        return model.encode(texts, normalize_embeddings=True).tolist()
    return embed
