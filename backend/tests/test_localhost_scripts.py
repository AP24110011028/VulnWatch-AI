"""Startup configuration and process ownership guards; no subprocesses or servers."""

import importlib.util
from pathlib import Path
from unittest.mock import MagicMock


def manager():
    spec = importlib.util.spec_from_file_location("localhost_manager", Path(__file__).resolve().parents[2] / "scripts/localhost.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_local_environment_forces_disabled_and_offline(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("HF_HUB_OFFLINE", "0")
    module = manager()
    env = module.environment()
    assert env["LLM_PROVIDER"] == "disabled"
    assert env["EMBEDDING_LOCAL_FILES_ONLY"] == "true"
    assert env["HF_HUB_OFFLINE"] == env["TRANSFORMERS_OFFLINE"] == "1"
    assert env["VITE_API_BASE_URL"] == "http://127.0.0.1:8000"


def test_stop_refuses_foreign_or_reused_pid(monkeypatch):
    module = manager()
    identity = "Wednesday /usr/bin/python unrelated_project"
    monkeypatch.setattr(module, "process_identity", lambda _pid: identity)
    assert not module.owned({"role": "backend", "pid": 123, "identity": identity})
    own_identity = "Wednesday " + str(module.ROOT / "backend/.venv/bin/python") + " -m uvicorn app.main:app"
    monkeypatch.setattr(module, "process_identity", lambda _pid: own_identity)
    assert module.owned({"role": "backend", "pid": 123, "identity": own_identity})
    assert not module.owned({"role": "backend", "pid": 123, "identity": "different launch time"})
    assert not module.owned({"role": "postgres", "pid": 123, "identity": own_identity})


def test_port_probe_handles_time_wait_and_live_listener(monkeypatch):
    module = manager()
    context = MagicMock()
    sock = context.__enter__.return_value
    monkeypatch.setattr(module.socket, "socket", lambda: context)
    assert module.port_free(8000)
    sock.setsockopt.assert_called_with(module.socket.SOL_SOCKET, module.socket.SO_REUSEADDR, 1)
    sock.bind.side_effect = OSError("An actual listener still owns this port")
    assert not module.port_free(8000)


def test_assistant_uses_only_local_provider(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OLLAMA_BASE_URL", "https://example.com")
    env = manager().server_environment(True)
    assert env["LLM_PROVIDER"] == "ollama"
    assert env["VITE_ENABLE_AI_ASSISTANT"] == "true"
    assert env["OLLAMA_BASE_URL"] == "http://127.0.0.1:11434"
    assert env["OLLAMA_NO_CLOUD"] == "1"
    assert env["OLLAMA_MODELS"].endswith(".work/ollama/models")
    assert manager().environment()["VITE_ENABLE_AI_ASSISTANT"] == "false"
