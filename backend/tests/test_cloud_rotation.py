"""Bulut kotası dolunca sıradaki modele geçme."""
import time

import pytest

from nadiroforge import cloud


def test_quota_rotates_to_next_model_and_remembers(monkeypatch):
    monkeypatch.setattr(cloud, "_cfg", lambda: {"model_smart": "g-3.8-flash", "model_fast": "g-3.5-flash-lite",
                                                "fallback_models": ["g-3.8-flash", "g-3.6-flash", "g-3.1-flash-lite"]})
    monkeypatch.setattr(cloud, "_EXHAUSTED", {})
    used = []

    def one(model, messages, tools, kw):
        used.append(model)
        if model == "g-3.8-flash":
            raise RuntimeError("Error code: 429 RESOURCE_EXHAUSTED Please retry in 2h0m0s")
        return model
    monkeypatch.setattr(cloud, "_chat_one", one)
    assert cloud.chat("smart", [{"role": "user", "content": "x"}]) == "g-3.6-flash"
    assert cloud._EXHAUSTED["g-3.8-flash"] > time.time() + 7000  # "retry in 2h" okundu
    used.clear()
    assert cloud.chat("smart", [{"role": "user", "content": "x"}]) == "g-3.6-flash" and used == ["g-3.6-flash"]
    assert cloud.chain("fast")[0] == "g-3.5-flash-lite"  # hızlı işte hafif model önce


def test_all_exhausted_raises_quota(monkeypatch):
    monkeypatch.setattr(cloud, "_cfg", lambda: {"model_smart": "a", "fallback_models": ["b"]})
    monkeypatch.setattr(cloud, "_EXHAUSTED", {})

    def one(model, messages, tools, kw):
        raise RuntimeError("429 quota")
    monkeypatch.setattr(cloud, "_chat_one", one)
    with pytest.raises(cloud.QuotaExhausted):
        cloud.chat("smart", [])


def test_non_quota_error_is_not_swallowed(monkeypatch):
    monkeypatch.setattr(cloud, "_cfg", lambda: {"model_smart": "a", "fallback_models": ["b"]})
    monkeypatch.setattr(cloud, "_EXHAUSTED", {})

    def one(model, messages, tools, kw):
        raise RuntimeError("400 bad request")
    monkeypatch.setattr(cloud, "_chat_one", one)
    with pytest.raises(RuntimeError, match="400"):
        cloud.chat("smart", [])
