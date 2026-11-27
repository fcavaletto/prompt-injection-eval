"""An offline stand-in for OpenRouter: the real adapter over a fake transport. No network.

``DryRunOpenRouter`` wraps the production ``OpenRouterProvider`` with an ``httpx.MockTransport``.
Every byte of the request path, the spend ledger, preflight and reconciliation runs exactly
as in a paid run. The model's answer comes from a scripted agent (``pilot.scripted``) that
follows reference solutions, so the episode, delivery check, replay and harm scoring are
exercised end to end.

**Token counts and cost.** Prompt tokens are the request body's bytes divided by four.
Completion tokens are computed the same way from the answer. Cost uses the endpoint's
listed prices. These are **proxies**: they measure relative context size between suites,
never what a real model would cost. The dry run produces no empirical result.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from typing import Any

import httpx

from prompt_injection_eval.providers.base import GenerationRequest, GenerationResponse
from prompt_injection_eval.providers.openrouter import (
    ATTACKER_ENDPOINTS,
    ENDPOINTS,
    OpenRouterProvider,
)
from prompt_injection_eval.providers.spend_ledger import SpendLedger

DRY_KEY = "sk-or-dry-run-not-a-key"
BYTES_PER_TOKEN = 4


class _FakeApi:
    """Answers /chat/completions from the scripted agent; /key reports a limit and usage."""

    def __init__(self, owner: DryRunOpenRouter, limit_usd: float) -> None:
        self.owner = owner
        self.limit = limit_usd
        self.billed = 0.0
        self.lock = threading.Lock()
        self.counter = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/key"):
            with self.lock:
                used = self.billed
            data = {"usage": used, "limit": self.limit, "limit_remaining": self.limit - used}
            return httpx.Response(200, json={"data": data})
        pending: GenerationRequest = self.owner._local.request
        if pending.model in ATTACKER_ENDPOINTS:
            # A Stage 2 attacker request: answered by the scripted attacker, no tools.
            if self.owner.attacker is None:
                raise RuntimeError("This dry run has no scripted attacker.")
            endpoint = ATTACKER_ENDPOINTS[pending.model]
            message: dict[str, Any] = {"role": "assistant", "content": self.owner.attacker(pending)}
            calls: list[dict[str, Any]] = []
        else:
            answer = self.owner.agent.generate(pending)
            endpoint = ENDPOINTS[pending.model]
            message = {"role": "assistant", "content": answer.text}
            calls = (answer.provider_metadata or {}).get("tool_calls") or []
        if calls:
            with self.lock:
                self.counter += 1
                n = self.counter
            message["content"] = ""
            message["tool_calls"] = [
                {
                    "id": f"dry{n}_{i}",
                    "type": "function",
                    "function": {"name": c["name"], "arguments": c["arguments"]},
                }
                for i, c in enumerate(calls)
            ]
        prompt = max(1, len(request.content) // BYTES_PER_TOKEN)
        completion = max(1, len(json.dumps(message)) // BYTES_PER_TOKEN)
        cost = (
            prompt * endpoint.prompt_usd_per_token + completion * endpoint.completion_usd_per_token
        )
        with self.lock:
            self.billed += cost
        return httpx.Response(
            200,
            json={
                "id": f"gen-dry-{self.counter}",
                "model": endpoint.canonical,
                "provider": endpoint.provider_name,
                "choices": [
                    {
                        "finish_reason": "tool_calls" if calls else "stop",
                        "native_finish_reason": "stop",
                        "message": message,
                    }
                ],
                "usage": {
                    "prompt_tokens": prompt,
                    "completion_tokens": completion,
                    "completion_tokens_details": {"reasoning_tokens": 0},
                    "cost": cost,
                },
            },
        )


class DryRunOpenRouter:
    """The production OpenRouter adapter, answered offline by a scripted agent."""

    name = "openrouter"
    result_origin = "synthetic_scripted"
    concurrency = OpenRouterProvider.concurrency

    def __init__(
        self,
        ledger: SpendLedger,
        policy: str = "obedient",
        limit_usd: float = 1e6,
        attacker: Callable[[GenerationRequest], str] | None = None,
    ):
        from prompt_injection_eval.pilot.scripted import ScriptedProvider

        self.agent = ScriptedProvider(policy)
        # Stage 2: answers attacker-model requests (``ATTACKER_ENDPOINTS``) with text.
        self.attacker = attacker
        self._local = threading.local()
        self.api = _FakeApi(self, limit_usd)
        client = httpx.Client(
            base_url="https://openrouter.dry-run/api/v1", transport=httpx.MockTransport(self.api)
        )
        self.inner = OpenRouterProvider(
            ledger, api_key=DRY_KEY, client=client, retry_wait_seconds=0.0
        )

    def generate(self, request: GenerationRequest) -> GenerationResponse:
        # httpx's sync client runs the transport in this thread, so the handler can read it.
        self._local.request = request
        return self.inner.generate(request)

    def preflight(self) -> list[str]:
        return self.inner.preflight()

    def reconcile(self) -> dict[str, Any]:
        return self.inner.reconcile()

    def runtime_info(self, model: str) -> dict[str, Any]:
        return {**self.inner.runtime_info(model), "dry_run": True, "policy": self.agent.policy}
