"""Store syllabus chunks in ChromaDB and search them."""
import re
from typing import List, Optional
import chromadb
from src.models import SyllabusChunk
from src.retrieval.embeddings import Embedder

COLLECTION = "syllabi"

def make_client(persist_dir: Optional[str] = None):
    """Persistent client if a folder is given, otherwise an in-memory one."""
    return chromadb.PersistentClient(path=persist_dir) if persist_dir else chromadb.EphemeralClient()

def _embed_text(chunk: SyllabusChunk) -> str:
  
    return f"{chunk.course_code} - {chunk.section_title}\n{chunk.text}"

def build_index(chunks: List[SyllabusChunk], embed: Embedder, client=None, name: str = COLLECTION):
    """(Re)build the collection from scratch and return it."""
    client = client or make_client()
    try:
        client.delete_collection(name)
    except Exception:
        pass  
    collection = client.create_collection(name, metadata={"hnsw:space": "cosine"})
    if chunks:
        collection.add(
            ids=[f"{c.source_file}:{i}" for i, c in enumerate(chunks)],
            documents=[c.text for c in chunks],
            embeddings=embed([_embed_text(c) for c in chunks]),
            metadatas=[c.model_dump() for c in chunks])
    return collection

def find_course_code(question: str) -> Optional[str]:
    """Pull a course code like 'CS 101' or 'cs101' out of a question, if there is one."""
    match = re.search(r"\b([A-Za-z]{2,4})[ -]?(\d{3})\b", question)
    return f"{match.group(1).upper()} {match.group(2)}" if match else None

def search(collection, question: str, embed: Embedder, k: int = 4,
           course_code: Optional[str] = None) -> List[SyllabusChunk]:
    """Return the k most similar chunks. A course in the question narrows the search."""
    course_code = course_code or find_course_code(question)
    where = {"course_code": course_code} if course_code else None
    result = collection.query(query_embeddings=embed([question]), n_results=k, where=where)
    if where and not result["metadatas"][0]:   
        result = collection.query(query_embeddings=embed([question]), n_results=k)
    return [SyllabusChunk(**m) for m in result["metadatas"][0]]
