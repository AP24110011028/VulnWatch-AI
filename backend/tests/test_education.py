import json
from unittest.mock import Mock

import httpx2 as httpx
import pytest

from app.assistant.education import glossary_answer, is_general_question, valid_general
from app.assistant.ollama import OllamaProvider
from app.assistant.service import chat
from app.core.config import Settings
from app.schemas.assistant import ChatRequest, GeneralExplanation


@pytest.mark.parametrize("question,form", [
    ("what is csv?", "Comma-Separated Values"),
    ("What does CVSS stand for?", "Common Vulnerability Scoring System"),
    ("Explain RAG", "Retrieval-Augmented Generation"),
    ("What is the full form of CVE?", "Common Vulnerabilities and Exposures"),
])
def test_glossary_is_grounded_in_curated_terms_without_retrieval(question, form):
    provider = Mock(spec=[])
    response = chat(None, None, provider, ChatRequest(message=question), Settings(_env_file=None))
    assert response.answer_type == "general"
    assert form in response.answer and "Uses and key points" in response.answer and "Example" in response.answer
    assert response.generation == "not_requested"
    assert response.retrieval.evidence_count == 0
    assert not response.sources and not response.claims


@pytest.mark.parametrize("question", [
    "Explain CVE-2026-121621", "What is the severity of CVE-2026-121621?",
    "What vulnerabilities affect our installed software?", "Explain the stored advisories",
])
def test_specific_questions_remain_on_advisory_path(question):
    assert not is_general_question(question)


def test_general_generation_uses_separate_contract():
    value = {"topic": "Phishing", "full_form": "", "explanation": "A deceptive message that tries to steal information.",
             "uses": ["Security training helps people recognize it."], "example": "A fake delivery email asks you to sign in."}
    def handle(request):
        payload = json.loads(request.content)
        assert "topic" in payload["format"]["properties"]
        return httpx.Response(200, json={"done": True, "message": {"role": "assistant", "content": json.dumps(value)}})
    settings = Settings(_env_file=None, llm_provider="ollama")
    provider = OllamaProvider(settings, client_factory=lambda **kw: httpx.AsyncClient(transport=httpx.MockTransport(handle), **kw))
    result = chat(None, None, provider, ChatRequest(message="What is phishing?"), settings)
    assert result.answer_type == "general" and result.generation == "llm"
    assert "fake delivery" in result.answer and not result.sources


def test_general_rejects_fabricated_cve_and_links():
    base = dict(topic="CSV", full_form="", explanation="A text format for tabular data.", uses=["Export data."], example="A spreadsheet export.")
    assert valid_general(GeneralExplanation(**base))
    assert not valid_general(GeneralExplanation(**{**base, "example": "See CVE-2026-121621."}))
    assert not valid_general(GeneralExplanation(**{**base, "example": "See https://example.com"}))
