"""Family ``serialize``: a recorded span tree becomes a capture envelope.

Each case replays a list of ``open`` / ``close`` operations on a real ``SpanTree`` and exports
what ``build_capture`` makes of it. ``ordered`` is true: the key order of the envelope and of
every event is part of the contract, so a capture reads the same whichever SDK wrote it.
"""

from __future__ import annotations

import json
from typing import Any

from evalshift.capture.span import Span, SpanTree
from evalshift.redaction import default_redactor
from evalshift.trace.serialize import build_capture, envelope_to_dict
from tests.conformance.export.core import Case, family, run

T0 = 1781611200.0
CAPTURE_ID = "cap_00000000000000000000000000000001"
CREATED_AT = "2026-06-16T12:00:05+00:00"
TOOLSET_REF = "sha256:8128183b3b2871d3887b7a21b3ac2e1928d939180e9ea12ec583e93bb1ccebde"


def build_envelope(
    ops: list[dict[str, Any]],
    agent_input_json: str,
    suite: str = "support",
    code_version: str = "",
    redact: bool = False,
    conversation_id: str | None = None,
    turn_index: int | None = None,
    parent_capture_id: str | None = None,
) -> dict[str, Any]:
    tree = SpanTree()
    spans: dict[str, Span] = {}
    for op in ops:
        if op["op"] == "open":
            spans[op["span"]] = tree.open_span(
                op["kind"],
                span_id=op["span"],
                start_ts=op["ts"],
                parent_call_id=op.get("parent"),
                data=op.get("data"),
                metadata=op.get("metadata"),
            )
        else:
            tree.close_span(spans[op["span"]], end_ts=op["ts"], **op.get("update", {}))
    envelope = build_capture(
        tree,
        suite=suite,
        agent_input=json.loads(agent_input_json),
        capture_id=CAPTURE_ID,
        code_version=code_version,
        created_at=CREATED_AT,
        redact=default_redactor if redact else None,
        conversation_id=conversation_id,
        turn_index=turn_index,
        parent_capture_id=parent_capture_id,
    )
    return envelope_to_dict(envelope)


def _open(span: str, kind: str, ts: float, **extra: Any) -> dict[str, Any]:
    return {"op": "open", "span": span, "kind": kind, "ts": ts, **extra}


def _close(span: str, ts: float, **update: Any) -> dict[str, Any]:
    return (
        {"op": "close", "span": span, "ts": ts, "update": update}
        if update
        else {"op": "close", "span": span, "ts": ts}
    )


_MODEL = {
    "model_id": "claude-sonnet-5",
    "input": [{"role": "user", "content": "hi"}],
    "output": "hello",
}

_CASES: list[tuple[str, dict[str, Any]]] = [
    ("no_spans", {"ops": [], "agent_input_json": '{"query":"hi"}'}),
    (
        "one_model_call",
        {
            "ops": [
                _open(
                    "mc_1",
                    "model_call",
                    T0 + 0.25,
                    data={**_MODEL, "input_tokens": 12, "output_tokens": 3, "cost_usd": 0.0},
                ),
                _close("mc_1", T0 + 0.25),
            ],
            "agent_input_json": '{"query":"hi"}',
            "code_version": "abc1234",
        },
    ),
    (
        "model_call_defaults",
        {
            "ops": [_open("mc_1", "model_call", T0, data={"model_id": "m"}), _close("mc_1", T0)],
            "agent_input_json": "null",
        },
    ),
    (
        "model_call_streamed_latency_derived",
        {
            "ops": [
                _open("mc_1", "model_call", T0, data={"model_id": "m", "input": "q"}),
                _close("mc_1", T0 + 0.1875, output="answer", input_tokens=5, output_tokens=7),
            ],
            "agent_input_json": "null",
        },
    ),
    (
        "model_call_explicit_latency_wins",
        {
            "ops": [
                _open("mc_1", "model_call", T0, data={"model_id": "m", "latency_ms": 42}),
                _close("mc_1", T0 + 3.0),
            ],
            "agent_input_json": "null",
        },
    ),
    (
        "model_call_with_toolset_and_requests",
        {
            "ops": [
                _open(
                    "mc_1",
                    "model_call",
                    T0,
                    data={
                        **_MODEL,
                        "tools_offered": ["search", "add_task"],
                        "toolset_ref": (
                            "sha256:8128183b3b2871d3887b7a21b3ac2e1928d939180e9ea12ec583e93bb1ccebde"
                        ),
                        "requested_tool_calls": [
                            {"name": "search", "arguments": {"q": "x"}, "call_id": "c1"}
                        ],
                    },
                    metadata={"generation_config": {"temperature": 0, "max_tokens": 256}},
                ),
                _close("mc_1", T0),
            ],
            "agent_input_json": '{"query":"hi"}',
        },
    ),
    (
        "model_call_requested_nothing",
        {
            "ops": [
                _open(
                    "mc_1",
                    "model_call",
                    T0,
                    data={**_MODEL, "tools_offered": [], "requested_tool_calls": []},
                ),
                _close("mc_1", T0),
            ],
            "agent_input_json": "null",
        },
    ),
    (
        "tool_call_and_result",
        {
            "ops": [
                _open(
                    "call_1",
                    "tool",
                    T0 + 1.0,
                    data={"name": "search", "arguments": {"q": "refund", "limit": 5}},
                ),
                _close("call_1", T0 + 1.5, result={"hits": 2}),
            ],
            "agent_input_json": '{"query":"hi"}',
        },
    ),
    (
        "tool_error",
        {
            "ops": [
                _open("call_1", "tool", T0, data={"name": "search", "arguments": {}}),
                _close("call_1", T0 + 0.5, result=None, error="boom"),
            ],
            "agent_input_json": "null",
        },
    ),
    (
        "tool_never_closed",
        {
            "ops": [_open("call_1", "tool", T0, data={"name": "search", "arguments": {"q": "x"}})],
            "agent_input_json": "null",
        },
    ),
    (
        "nested_tools",
        {
            "ops": [
                _open("call_outer", "tool", T0, data={"name": "plan", "arguments": {}}),
                _open(
                    "call_inner",
                    "tool",
                    T0 + 0.1,
                    parent="call_outer",
                    data={"name": "search", "arguments": {"q": "x"}},
                ),
                _close("call_inner", T0 + 0.2, result="r"),
                _close("call_outer", T0 + 0.3, result="done"),
            ],
            "agent_input_json": "null",
        },
    ),
    (
        "concurrent_tools_same_clock_reading",
        {
            "ops": [
                _open("call_a", "tool", T0, data={"name": "a", "arguments": {}}),
                _open("call_b", "tool", T0, data={"name": "b", "arguments": {}}),
                _close("call_b", T0, result=2),
                _close("call_a", T0, result=1),
            ],
            "agent_input_json": "null",
        },
    ),
    (
        "clock_going_backwards_orders_by_time",
        {
            "ops": [
                _open("mc_late", "model_call", T0 + 5.0, data={"model_id": "late"}),
                _close("mc_late", T0 + 5.0),
                _open("mc_early", "model_call", T0 + 1.0, data={"model_id": "early"}),
                _close("mc_early", T0 + 1.0),
            ],
            "agent_input_json": "null",
        },
    ),
    (
        "full_turn",
        {
            "ops": [
                _open(
                    "mc_1",
                    "model_call",
                    T0,
                    data={
                        **_MODEL,
                        "output": "",
                        "tools_offered": ["search"],
                        "requested_tool_calls": [
                            {"name": "search", "arguments": {"q": "refund"}, "call_id": "c1"}
                        ],
                    },
                ),
                _close("mc_1", T0),
                _open(
                    "call_1",
                    "tool",
                    T0 + 0.5,
                    data={"name": "search", "arguments": {"q": "refund"}},
                ),
                _close("call_1", T0 + 0.75, result=[{"id": "d1"}]),
                _open(
                    "mc_2",
                    "model_call",
                    T0 + 1.0,
                    data={
                        **_MODEL,
                        "output": "Refunds take 5 days.",
                        "tools_offered": ["search"],
                        "requested_tool_calls": [],
                    },
                ),
                _close("mc_2", T0 + 1.0),
            ],
            "agent_input_json": '{"query":"refund?"}',
            "conversation_id": "conv-1",
            "turn_index": 2,
            "parent_capture_id": "cap_00000000000000000000000000000000",
        },
    ),
    (
        "other_event_kinds",
        {
            "ops": [
                _open(
                    "r_1",
                    "retrieval",
                    T0,
                    data={"source": "kb", "query": "refund", "documents": [{"id": "d1"}]},
                ),
                _close("r_1", T0 + 0.1),
                _open(
                    "g_1",
                    "guardrail",
                    T0 + 0.2,
                    data={"name": "pii", "verdict": "pass", "reason": None},
                ),
                _close("g_1", T0 + 0.2),
                _open("f_1", "final_output", T0 + 0.3, data={"text": "done"}),
                _close("f_1", T0 + 0.3),
                _open(
                    "err_1", "error", T0 + 0.4, data={"message": "boom", "category": "ValueError"}
                ),
                _close("err_1", T0 + 0.4),
            ],
            "agent_input_json": "null",
        },
    ),
    (
        "user_metadata_is_kept_beside_the_sdk_block",
        {
            "ops": [
                _open(
                    "mc_1",
                    "model_call",
                    T0,
                    data={"model_id": "m"},
                    metadata={"team": "support", "evalshift": "overwritten"},
                ),
                _close("mc_1", T0),
            ],
            "agent_input_json": "null",
        },
    ),
    (
        "redacted",
        {
            "ops": [
                _open(
                    "mc_1",
                    "model_call",
                    T0,
                    data={
                        "model_id": "m",
                        "input": "mail jane@example.com",
                        "output": "ok",
                        "tools_offered": ["jane@example.com"],
                        "requested_tool_calls": [
                            {
                                "name": "send",
                                "arguments": {"to": "jane@example.com"},
                                "call_id": None,
                            }
                        ],
                    },
                ),
                _close("mc_1", T0),
                _open(
                    "call_1",
                    "tool",
                    T0 + 1.0,
                    data={"name": "send", "arguments": {"to": "jane@example.com"}},
                ),
                _close("call_1", T0 + 2.0, result="sent to jane@example.com"),
            ],
            "agent_input_json": '{"query":"mail jane@example.com"}',
            "redact": True,
        },
    ),
    ("input_hash_without_conversation", {"ops": [], "agent_input_json": '{"query":"yes"}'}),
    (
        "input_hash_folds_in_the_turn",
        {
            "ops": [],
            "agent_input_json": '{"query":"yes"}',
            "conversation_id": "conv-1",
            "turn_index": 3,
        },
    ),
    (
        "input_hash_conversation_without_turn_index",
        {"ops": [], "agent_input_json": '{"query":"yes"}', "conversation_id": "conv-1"},
    ),
    (
        "suite_is_stored_as_given",
        {"ops": [], "agent_input_json": "null", "suite": "../team/support"},
    ),
    (
        "unknown_span_kind",
        {
            "ops": [_open("x_1", "mystery", T0, data={}), _close("x_1", T0)],
            "agent_input_json": "null",
        },
    ),
]


@family(
    "serialize",
    functions={
        "build_envelope": (
            "replay ops on an evalshift.capture.span.SpanTree (open: open_span; close: "
            "close_span with update merged into data), then "
            "envelope_to_dict(build_capture(tree, agent_input=json.loads(agent_input_json), "
            f"capture_id={CAPTURE_ID!r}, created_at={CREATED_AT!r}, redact=default_redactor "
            "when redact is true, ...)). Arguments not given take build_envelope's defaults: "
            "suite 'support', code_version '', redact false, no conversation identity."
        ),
    },
    ordered=True,
)
def build() -> list[Case]:
    return [run(case_id, "build_envelope", build_envelope, **args) for case_id, args in _CASES]
