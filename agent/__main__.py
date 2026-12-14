"""Ask a syllabus question:  python -m src.agent "What is CS 101's late policy?" """
import argparse
import os
from dotenv import load_dotenv
from src.agent.qa import answer_question, gemini_llm
from src.ingestion import load_all
from src.retrieval import build_index, default_embedder, make_client

def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Answer a syllabus question with a verified citation.")
    parser.add_argument("question")
    parser.add_argument("--rebuild", action="store_true", help="re-read the PDFs and rebuild the index")
    parser.add_argument("--debug", action="store_true", help="show retrieved chunks and rejected quotes")
    args = parser.parse_args()

    persist = os.getenv("CHROMA_DIR", "data/chroma")
    embed = default_embedder()
    client = make_client(persist)
    try:
        collection = client.get_collection("syllabi")
        missing = False
    except Exception:
        missing = True
    if args.rebuild or missing:
        print("Indexing syllabi...")
        collection = build_index(load_all(os.getenv("SYLLABI_DIR", "data/syllabi")), embed, client)

    try:
        result = answer_question(args.question, collection, embed, gemini_llm())
    except Exception as error:
        raise SystemExit(f"Gemini request failed: {error}")
    print(f"\nAnswer: {result.answer}")
    if args.debug:
        print("\nRetrieved:", *result.retrieved, sep="\n  ")
        print("Rejected quotes:", *result.rejected, sep="\n  ")
    if result.verified:
        print(f'Proof:  "{result.cited_quote}"')
        print(f"Source: {result.course_code}, {result.source_file}, page {result.page_number}")
    else:
        print("(No verified citation.)")

if __name__ == "__main__":
    main()
