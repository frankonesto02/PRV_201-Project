"""Guardrail: a cited quote must appear word-for-word in a retrieved syllabus chunk."""
import re
from typing import List, Optional
from src.models import SyllabusChunk

def normalize(text: str) -> str:
    """Make spacing, case, and fancy punctuation match so formatting can't hide a real quote."""
    text = (text.replace("’", "'").replace("‘", "'")
                .replace("“", '"').replace("”", '"')
                .replace("–", "-").replace("—", "-"))
    return re.sub(r"\s+", " ", text).strip().lower()

def verify_citation(quote: str, chunks: List[SyllabusChunk]) -> Optional[SyllabusChunk]:
    """Return the chunk that contains the quote, or None if the quote is not real."""
    needle = normalize(quote)
    if len(needle) < 5:        
        return None
    for chunk in chunks:
        if needle in normalize(chunk.text):
            return chunk
    return None
