"""Family ``conversation_dirs``: where a capture is written under ``captures/``."""

from __future__ import annotations

import importlib.metadata
from typing import Any
from unittest import mock

from evalshift.sinks import _layout
from evalshift.sinks._layout import (
    LAYOUT_ENV,
    conversation_dir,
    is_conversation_dir,
    resolve_layout,
    writing_flat,
)
from evalshift.sinks.file import capture_relpath
from evalshift.trace.models import AgentTrace, CaptureEnvelope
from tests.conformance.export.core import Case, environ, family, run


def _no_cli() -> str:
    raise importlib.metadata.PackageNotFoundError("evalshift")


def _resolve(explicit: Any, env: str | None, *, flat: bool) -> str:
    """``resolve_layout`` with ``EVALSHIFT_CAPTURE_LAYOUT`` set to ``env`` and no CLI installed.

    The co-install guard is Python-only (the TypeScript SDK never looks for an installed CLI),
    so it is switched off here exactly as ``tests/conftest.py`` switches it off.
    """
    with environ({LAYOUT_ENV: env}), mock.patch.object(_layout, "_cli_version", _no_cli):
        _layout._guard_layout.cache_clear()
        try:
            if flat:
                with writing_flat():
                    return resolve_layout(explicit)
            return resolve_layout(explicit)
        finally:
            _layout._guard_layout.cache_clear()


def resolve_layout_env(explicit: Any, env: str | None) -> str:
    return _resolve(explicit, env, flat=False)


def resolve_layout_in_decorator(explicit: Any, env: str | None) -> str:
    return _resolve(explicit, env, flat=True)


def relpath(suite: str, capture_id: str, conversation_id: Any, layout: Any) -> str:
    envelope = CaptureEnvelope(
        schema_version="2.1.0",
        capture_id=capture_id,
        suite=suite,
        input_hash="",
        code_version="",
        created_at="2026-06-16T12:00:00+00:00",
        trace=AgentTrace(run_id=capture_id, prompt_id=suite, example_id=capture_id, role="source"),
        conversation_id=conversation_id,
    )
    return capture_relpath(envelope, layout=layout)


_IDS: list[tuple[str, Any]] = [
    ("simple", "abc"),
    ("empty", ""),
    ("with_colon", "planner:dee6c8bd-1f0a-4c5e-9d2b-000000000001"),
    ("unicode", "会话-é-\U0001f600"),
    ("with_separators", "../../etc/passwd"),
    ("number", 42),
]

_NAMES: list[tuple[str, str]] = [
    ("valid", "conv_0123456789abcdef"),
    ("uppercase_hex", "conv_0123456789ABCDEF"),
    ("fifteen_digits", "conv_0123456789abcde"),
    ("seventeen_digits", "conv_0123456789abcdef0"),
    ("not_hex", "conv_0123456789abcdeg"),
    ("trailing_newline", "conv_0123456789abcdef\n"),
    ("prefix_only", "conv_"),
    ("other_prefix", "cap_0123456789abcdef"),
    ("leading_space", " conv_0123456789abcdef"),
    ("empty", ""),
]

_LAYOUTS: list[tuple[str, Any, str | None]] = [
    ("default", None, None),
    ("env_flat", None, "flat"),
    ("env_flat_any_case_stripped", None, "  FLAT\n"),
    ("env_conversation", None, "conversation"),
    ("env_conversation_any_case", None, "Conversation"),
    ("env_empty", None, ""),
    ("env_typo", None, "flatt"),
    ("explicit_flat", "flat", None),
    ("explicit_flat_beats_env", "flat", "conversation"),
    ("explicit_conversation_beats_env", "conversation", "flat"),
]


@family(
    "conversation_dirs",
    functions={
        "conversation_dir": (
            "evalshift.sinks._layout.conversation_dir(conversation_id): 'conv_' + the first 16 "
            "hex digits of sha256(str(id))."
        ),
        "is_conversation_dir": (
            "evalshift.sinks._layout.is_conversation_dir(name): whether name is such a folder name."
        ),
        "resolve_layout_env": (
            "evalshift.sinks._layout.resolve_layout(explicit) with EVALSHIFT_CAPTURE_LAYOUT set "
            "to env (null: unset) and no evalshift CLI installed."
        ),
        "resolve_layout_in_decorator": (
            "the same, inside writing_flat(): what a capture.agent wrapper write resolves."
        ),
        "relpath": (
            "evalshift.sinks.file.capture_relpath(envelope, layout=layout) for an envelope with "
            "this suite, capture_id and conversation_id: the path under captures/, on disk and "
            "in a store."
        ),
    },
)
def build() -> list[Case]:
    cases = [
        run(f"dir_{case_id}", "conversation_dir", conversation_dir, conversation_id=value)
        for case_id, value in _IDS
    ]
    cases.append(
        run(
            "dir_true",
            "conversation_dir",
            conversation_dir,
            conversation_id=True,
            portable=False,
            note="str(True) is 'True' in Python; String(true) is 'true' in JavaScript.",
        )
    )
    cases.extend(
        run(f"is_dir_{case_id}", "is_conversation_dir", is_conversation_dir, name=name)
        for case_id, name in _NAMES
    )
    for case_id, explicit, env in _LAYOUTS:
        cases.append(
            run(
                f"layout_{case_id}",
                "resolve_layout_env",
                resolve_layout_env,
                explicit=explicit,
                env=env,
            )
        )
        cases.append(
            run(
                f"decorator_layout_{case_id}",
                "resolve_layout_in_decorator",
                resolve_layout_in_decorator,
                explicit=explicit,
                env=env,
            )
        )
    for case_id, suite, conversation_id, layout in [
        ("flat_capture", "support", None, "conversation"),
        ("conversation_turn", "support", "conv-1", "conversation"),
        ("conversation_turn_written_flat", "support", "conv-1", "flat"),
        ("flat_layout_without_conversation", "support", None, "flat"),
        ("suite_is_made_safe", "../team/support", "conv-1", "conversation"),
        ("empty_conversation_id_is_a_conversation", "support", "", "conversation"),
    ]:
        cases.append(
            run(
                f"relpath_{case_id}",
                "relpath",
                relpath,
                suite=suite,
                capture_id="cap_00000000000000000000000000000001",
                conversation_id=conversation_id,
                layout=layout,
            )
        )
    return cases
