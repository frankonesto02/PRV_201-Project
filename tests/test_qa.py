"""Tests for retrieval, citation checking, and the agent. No API key or model download needed."""
import hashlib
import json
import re
from pathlib import Path
import pytest
from src.agent import answer_question, verify_citation
from src.agent.qa import NOT_FOUND
from src.ingestion import load_all
from src.models import SyllabusChunk
from src.retrieval import build_index, find_course_code, search

def fake_embed(texts):
    """Bag-of-words hashed into 256 buckets: crude, but similar words give similar vectors."""
    out = []
    for text in texts:
        vec = [0.0] * 256
        for word in re.findall(r"[a-z0-9%]+", text.lower()):
            vec[int(hashlib.md5(word.encode()).hexdigest(), 16) % 256] += 1.0
        norm = sum(v * v for v in vec) ** 0.5 or 1.0
        out.append([v / norm for v in vec])
    return out

@pytest.fixture(scope="module")
def collection():
    return build_index(load_all(Path("data/syllabi")), fake_embed)

def chunk(text, page=1):
    return SyllabusChunk(text=text, course_code="CS 101", section_title="S", page_number=page, source_file="a.pdf")

def llm_returning(*replies):
    calls = iter(replies)
    def llm(prompt):
        return next(calls)
    return llm

def reply(answer, quote, page=1):
    return json.dumps({"answer": answer, "cited_quote": quote, "page_number": page})

def test_exact_quote_is_verified():
    c = chunk("Late work loses 10% per day.")
    assert verify_citation("late work loses 10% per day", [c]) is c

def test_whitespace_and_smart_quotes_are_ignored():
    c = chunk("Don’t   miss\nthe exam.")
    assert verify_citation("Don't miss the exam.", [c]) is c

def test_made_up_quote_fails():
    assert verify_citation("Late work is never accepted", [chunk("Late work loses 10% per day.")]) is None

def test_empty_or_tiny_quote_fails():
    assert verify_citation("", [chunk("anything")]) is None
    assert verify_citation("a", [chunk("a")]) is None

def test_course_code_detection():
    assert find_course_code("What is the CS101 late policy?") == "CS 101"
    assert find_course_code("when is the cs 101 final") == "CS 101"
    assert find_course_code("what is the late policy") is None

def test_search_filters_to_named_course(collection):
    results = search(collection, "What is the CS 101 late work policy?", fake_embed, k=4)
    assert results and all(c.course_code == "CS 101" for c in results)

def test_search_finds_late_policy_chunk(collection):
    results = search(collection, "CS 101 late work policy", fake_embed, k=4)
    assert any("10% per day" in c.text for c in results)

def test_good_answer_is_returned_with_real_page(collection):
    llm = llm_returning(reply("10% per day.", "10% per day", page=99))
    result = answer_question("What is the CS 101 late work policy?", collection, fake_embed, llm)
    assert result.verified and result.attempts == 1
    assert result.course_code == "CS 101"
    assert result.page_number == 2        

def test_fabricated_quote_is_retried_then_accepted(collection):
    llm = llm_returning(reply("x", "totally invented sentence"), reply("10% per day.", "10% per day"))
    result = answer_question("CS 101 late work policy?", collection, fake_embed, llm)
    assert result.verified and result.attempts == 2

def test_fabricated_quote_twice_gives_not_found(collection):
    llm = llm_returning(reply("x", "invented one"), reply("x", "invented two"))
    result = answer_question("CS 101 late work policy?", collection, fake_embed, llm)
    assert not result.verified and result.answer == NOT_FOUND

def test_invalid_json_is_retried(collection):
    llm = llm_returning("not json at all", reply("10% per day.", "10% per day"))
    assert answer_question("CS 101 late work policy?", collection, fake_embed, llm).verified

def test_llm_not_found_is_passed_through(collection):
    llm = llm_returning(reply("NOT FOUND", ""))
    result = answer_question("Who won the 1998 World Cup?", collection, fake_embed, llm)
    assert not result.verified and result.answer == NOT_FOUND

def test_empty_index_gives_not_found():
    result = answer_question("anything?", build_index([], fake_embed, name="empty_test"), fake_embed, llm_returning())
    assert result.answer == NOT_FOUND

def test_rejected_quotes_and_retrieved_chunks_are_reported(collection):
    llm = llm_returning(reply("x", "invented one"), reply("x", "invented two"))
    result = answer_question("CS 101 late work policy?", collection, fake_embed, llm)
    assert result.rejected == ["invented one", "invented two"]
    assert result.retrieved
