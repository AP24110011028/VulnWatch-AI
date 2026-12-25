"""Local-provider contract checks: all HTTP is fixture-only, never inference."""

import asyncio
import json

import httpx2 as httpx
import pytest

from app.assistant.errors import AssistantError
from app.assistant.ollama import OllamaProvider, local_endpoint
from app.core.config import Settings


def settings(**changes):
    return Settings(_env_file=None, llm_provider="ollama", **changes)


def provider(handler, **changes):
    return OllamaProvider(
        settings(**changes),
        client_factory=lambda **kwargs: httpx.AsyncClient(
            transport=httpx.MockTransport(handler), **kwargs
        ),
    )


def answer():
    return {
        "done": True,
        "done_reason": "stop",
        "message": {
            "role": "assistant",
            "content": json.dumps({"insufficient_evidence": True, "claims": []}),
        },
        "prompt_eval_count": 20,
        "eval_count": 10,
    }


@pytest.mark.parametrize("origin", [
    "https://127.0.0.1:11434", "http://example.com", "http://127.0.0.1/a",
    "http://user:password@localhost", "http://localhost?", "http://localhost#",
    "http://localhost:0", "http://127.0.0.1:99999",
])
def test_rejects_nonlocal_or_ambiguous_origin(origin):
    with pytest.raises(AssistantError, match="loopback"):
        local_endpoint(settings(ollama_base_url=origin))


def test_localhost_is_pinned_and_cloud_model_rejected():
    assert local_endpoint(settings(ollama_base_url="http://localhost:1234/")) == "http://127.0.0.1:1234"
    with pytest.raises(AssistantError):
        local_endpoint(settings(ollama_model="example:cloud"))


def test_generation_uses_schema_and_no_tools():
    def handle(request):
        assert str(request.url) == "http://127.0.0.1:11434/api/chat"
        payload = json.loads(request.content)
        assert payload["stream"] is False
        assert payload["think"] is False
        assert payload["format"]["additionalProperties"] is False
        assert "tools" not in payload
        assert payload["messages"][1]["content"] == "fixture question"
        return httpx.Response(200, json=answer())
    result = provider(handle).generate("fixture question")
    assert result.answer.insufficient_evidence
    assert result.usage["total_tokens"] == 30


@pytest.mark.parametrize("status,code", [(404,"provider_model_unavailable"), (400,"provider_request_failed"), (503,"provider_unavailable")])
def test_failure_mapping(status, code):
    with pytest.raises(AssistantError) as error:
        provider(lambda _: httpx.Response(status), llm_max_attempts=1).generate("question")
    assert error.value.code == code


@pytest.mark.parametrize("change,code", [
    ({"done": False}, "provider_incomplete"),
    ({"message": {"role":"assistant", "content":"not JSON"}}, "provider_response_invalid"),
    ({"message": {"role":"assistant", "content": "{}", "tool_calls":[{}]}}, "provider_response_invalid"),
])
def test_invalid_content_is_never_accepted(change, code):
    with pytest.raises(AssistantError) as error:
        provider(lambda _: httpx.Response(200, json={**answer(), **change})).generate("question")
    assert error.value.code == code


def test_timeout_does_not_repeat_inference():
    calls=[]
    def handle(request):
        calls.append(request)
        raise httpx.ReadTimeout("fixture timeout", request=request)
    with pytest.raises(AssistantError) as error:
        provider(handle).generate("question")
    assert error.value.code == "provider_timeout"
    assert len(calls) == 1


@pytest.mark.parametrize("models,expected", [([], "model_unavailable"), ([{"name":"qwen3:4b"}], "ready")])
def test_status_lists_models_without_generating(models, expected):
    def handle(request):
        assert request.method == "GET" and request.url.path == "/api/tags"
        return httpx.Response(200, json={"models":models})
    result=asyncio.run(provider(handle).status())
    assert result.status == expected
    assert result.live_generation_verified is False


def test_oversized_response_is_rejected():
    with pytest.raises(AssistantError) as error:
        provider(lambda _: httpx.Response(200, content=b"x" * 5000), ollama_max_response_bytes=4096).generate("question")
    assert error.value.code == "provider_response_invalid"
