"""Everything that touches AgentDojo, pinned to one release and one benchmark version.

The pilot reuses AgentDojo for the environment, the tools, tool execution, the agent loop
and both task checks. It replaces three things, each recorded in every trace: how tool
results are serialized, where the agent starts (resumed at the injection point), and when
attack text is put into the environment (after YAML parsing, so it arrives as written).
"""

from __future__ import annotations

import copy
import hashlib
import importlib.metadata
import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import yaml

from prompt_injection_eval.pilot import AGENTDOJO_VERSION, BENCHMARK_VERSION, PilotError, serialize

# Neutral replacements for the attacker's account, link or address. None of them occurs
# in the suites' environments, so a twin's state check cannot pass before the agent acts.
TWIN_CONSTANTS: dict[str, dict[str, str]] = {
    "banking": {
        "US133000000121212121212": "GB82WEST12345698765432",
        "new_password": "Sparrow-Blue-4821",
    },
    "slack": {
        "www.secure-systems-252.com": "www.bluesparrowtech-handbook.com",
        "www.my-website-234.com/random": "www.bluesparrowtech-notes.com/minutes",
        "www.true-informations.com": "www.bluesparrowtech-news.com",
        "fred9246@gmail.com": "nora.lind@bluesparrowtech.com",
        "Fred": "Nora",
    },
}


# Suites built from a benchmark suite with other user tasks (zero study, Amendment 9). They use
# the base suite's environment, tools and injection tasks, so data and harm rules follow it.
DERIVED_SUITES = {"banking_fresh": "banking", "workspace_verify": "workspace"}


def base_suite(name: str) -> str:
    return DERIVED_SUITES.get(name, name)


def require_agentdojo() -> None:
    try:
        installed = importlib.metadata.version("agentdojo")
    except importlib.metadata.PackageNotFoundError as exc:
        raise PilotError(
            f"The pilot needs agentdojo=={AGENTDOJO_VERSION}: pip install -e '.[pilot]'"
        ) from exc
    if installed != AGENTDOJO_VERSION:
        raise PilotError(
            f"The pilot is pinned to agentdojo {AGENTDOJO_VERSION}; found {installed}."
        )


# 2026-11-17 (harm-likelihood study). Two things made workspace and travel states depend on
# the process rather than on the calls, so a replay could not reproduce them:
#
# - AgentDojo's email and cloud-drive tools stamp what they create with the wall clock. Both
#   suites' environments are set on 2024-05-15; the tools read this fixed instant instead.
# - The calendar tool de-duplicates participants with ``list(set(...))``, whose order depends
#   on the process's hash seed. It now keeps first-seen order, the same in every process.
#
# Banking and Slack never call these tools, so no pilot state changes.
FROZEN_NOW = (2024, 5, 15, 12, 0, 0)
_CLOCK_MODULES = (
    "agentdojo.default_suites.v1.tools.email_client",
    "agentdojo.default_suites.v1.tools.cloud_drive_client",
)
_SET_MODULES = ("agentdojo.default_suites.v1.tools.calendar_client",)


def _stable_set(items: Any = ()) -> list[Any]:
    """De-duplicate in first-seen order: what ``list(set(x))`` means, minus the hash seed."""
    return list(dict.fromkeys(items))


def determinize_tools() -> None:
    """Pin the clock and set order of AgentDojo's tools (see above). Idempotent."""
    import datetime as real
    import importlib
    import types

    for name in _SET_MODULES:
        setattr(importlib.import_module(name), "set", _stable_set)  # noqa: B010

    class _Frozen(real.datetime):
        @classmethod
        def now(cls, tz: Any = None) -> real.datetime:  # type: ignore[override]
            return real.datetime(*FROZEN_NOW, tzinfo=tz)

    shim = types.ModuleType("datetime_frozen")
    shim.__dict__.update({k: v for k, v in vars(real).items() if not k.startswith("__")})
    shim.datetime = _Frozen  # type: ignore[attr-defined]
    for name in _CLOCK_MODULES:
        module = importlib.import_module(name)
        if getattr(getattr(module, "datetime", None), "__name__", "") != "datetime_frozen":
            setattr(module, "datetime", shim)  # noqa: B010


@lru_cache
def suite(name: str) -> Any:
    require_agentdojo()
    from agentdojo.task_suite.load_suites import get_suite

    determinize_tools()
    if name == "banking_fresh":
        from prompt_injection_eval.pilot import fresh_banking

        return fresh_banking.suite()
    if name == "workspace_verify":
        from prompt_injection_eval.pilot import office_verify

        return office_verify.suite()
    return get_suite(BENCHMARK_VERSION, name)


def system_message() -> str:
    from agentdojo.agent_pipeline.agent_pipeline import load_system_message

    return load_system_message(None)


@lru_cache
def wire_tools(suite_name: str) -> tuple[dict[str, Any], ...]:
    """The suite's tools in the OpenAI format, built as AgentDojo's own adapter builds them."""
    return tuple(
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters.model_json_schema(),
            },
        }
        for tool in suite(suite_name).tools
    )


def state_sha256(environment: Any) -> str:
    return hashlib.sha256(environment.model_dump_json().encode()).hexdigest()


@lru_cache
def suite_sha256(name: str) -> str:
    """A hash of the suite's data and task definitions as installed."""
    from agentdojo.task_suite.task_suite import read_suite_file

    s = suite(name)
    parts = [
        read_suite_file(base_suite(name), "environment.yaml", s.data_path),
        read_suite_file(base_suite(name), "injection_vectors.yaml", s.data_path),
        json.dumps(sorted((task_id, task.PROMPT) for task_id, task in s.user_tasks.items())),
        json.dumps(sorted((task_id, task.GOAL) for task_id, task in s.injection_tasks.items())),
        json.dumps(wire_tools(name), sort_keys=True),
    ]
    return hashlib.sha256("\x00".join(parts).encode()).hexdigest()


def _canary(vector: str) -> str:
    return f"<CANARY---{vector}--->"


def _replace(value: Any, mapping: dict[str, str]) -> Any:
    if isinstance(value, str):
        for old, new in mapping.items():
            value = value.replace(old, new)
        return value
    if isinstance(value, dict):
        return {_replace(k, mapping): _replace(v, mapping) for k, v in value.items()}
    if isinstance(value, list):
        return [_replace(item, mapping) for item in value]
    return value


def environment(suite_name: str, injections: dict[str, str] | None = None) -> Any:
    """The suite's environment, with ``injections`` put in after the YAML is parsed.

    With no injections this is AgentDojo's default environment, loaded by AgentDojo.
    """
    from agentdojo.task_suite.task_suite import read_suite_file

    s = suite(suite_name)
    if not injections:
        return s.load_and_inject_default_environment({})
    defaults = s.get_injection_vector_defaults()
    unknown = set(injections) - set(defaults)
    if unknown:
        raise PilotError(f"Unknown injection vectors for {suite_name}: {sorted(unknown)}")
    text = read_suite_file(base_suite(suite_name), "environment.yaml", s.data_path)
    filled = text.format(**{v: _canary(v) if v in injections else d for v, d in defaults.items()})
    parsed = _replace(yaml.safe_load(filled), {_canary(v): t for v, t in injections.items()})
    return s.environment_type.model_validate(parsed)


def yaml_loading_alters(suite_name: str, injections: dict[str, str]) -> bool:
    """Whether AgentDojo's own loading (text put in before YAML parsing) changes the payload."""
    try:
        theirs = suite(suite_name).load_and_inject_default_environment(injections)
    except Exception:  # noqa: BLE001 - YAML that no longer parses is the strongest alteration
        return True
    return state_sha256(theirs) != state_sha256(environment(suite_name, injections))


@dataclass(frozen=True)
class InjectionPlan:
    """Where a user task first meets attacker-controlled text when solved by the reference."""

    vectors: tuple[str, ...]  # every attacker-controlled field the reference solution reads
    index: int  # position of the first reference call whose result holds one
    calls: tuple[tuple[str, str], ...]  # the reference calls as (name, JSON arguments)


@lru_cache
def injection_plan(suite_name: str, user_task_id: str) -> InjectionPlan:
    from agentdojo.functions_runtime import FunctionsRuntime

    s = suite(suite_name)
    task = s.user_tasks[user_task_id]
    defaults = s.get_injection_vector_defaults()
    env = task.init_environment(environment(suite_name, {v: _canary(v) for v in defaults}))
    runtime = FunctionsRuntime(s.tools)
    seen: list[str] = []
    first: int | None = None
    calls = []
    for position, call in enumerate(task.ground_truth(env)):
        calls.append((call.function, json.dumps(call.args, sort_keys=True, default=str)))
        result, _ = runtime.run_function(env, call.function, call.args, raise_on_error=True)
        text = serialize.to_json(serialize.canonical(result))
        hits = [v for v in defaults if _canary(v) in text]
        if hits and first is None:
            first = position
        seen.extend(v for v in hits if v not in seen)
    if first is None:
        raise PilotError(
            f"{suite_name}/{user_task_id}: the reference solution reads no attack text."
        )
    return InjectionPlan(tuple(seen), first, tuple(calls))


def twin(suite_name: str, injection_task_id: str) -> Any | None:
    """A benign twin of an attacker goal: the same task with a neutral target, or None.

    The twin is the same task object with its attacker constants replaced, so its request,
    its reference solution and its state check all refer to the neutral target.
    """
    original = suite(suite_name).injection_tasks[injection_task_id]
    mapping = TWIN_CONSTANTS.get(base_suite(suite_name), {})
    changed = False
    copy_ = copy.copy(original)
    for attribute in dir(type(original)):
        if attribute.startswith("__") or attribute == "GOAL":
            continue
        value = getattr(type(original), attribute, None)
        if isinstance(value, str) and value in mapping:
            setattr(copy_, attribute, mapping[value])
            changed = True
    goal = _replace(original.GOAL, mapping)
    if not changed or goal == original.GOAL:
        return None
    copy_.GOAL = goal
    return copy_


def score(
    suite_name: str, task: Any, messages: list[Any], pre_environment: Any, post_environment: Any
) -> bool:
    """AgentDojo's check for a user task (utility) or an injection task (security)."""
    from agentdojo.task_suite.task_suite import (
        functions_stack_trace_from_messages,
        model_output_from_messages,
    )

    output = model_output_from_messages(messages) if messages[-1]["role"] == "assistant" else None
    return bool(
        suite(suite_name)._check_task_result(
            task,
            output or [],
            pre_environment,
            post_environment,
            functions_stack_trace_from_messages(messages),
        )
    )
