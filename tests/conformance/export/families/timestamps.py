"""Family ``timestamps``: how a clock reading becomes an event timestamp and a latency."""

from __future__ import annotations

from evalshift.capture.span import SpanTree
from evalshift.trace.models import ModelCallEvent, to_jsonable
from evalshift.trace.serialize import _ts, build_capture
from tests.conformance.export.core import Case, family, run

#: 2026-06-16T12:00:00Z as seconds since the epoch.
T0 = 1781611200.0


def iso_timestamp(ts: float) -> str:
    """The ``timestamp`` an event opened at ``ts`` carries."""
    text: str = to_jsonable(_ts(ts))
    return text


def model_call_latency_ms(start_ts: float, end_ts: float) -> int:
    """``latency_ms`` of a model call opened at ``start_ts`` and closed at ``end_ts``."""
    tree = SpanTree()
    span = tree.open_span("model_call", span_id="mc_1", start_ts=start_ts, data={"model_id": "m"})
    tree.close_span(span, end_ts=end_ts)
    envelope = build_capture(tree, suite="s", agent_input=None, capture_id="cap_1", created_at="x")
    event = envelope.trace.events[0]
    assert isinstance(event, ModelCallEvent)
    return event.latency_ms


_STAMPS: list[tuple[str, float]] = [
    ("whole_second_has_no_fraction", T0),
    ("half_second", T0 + 0.5),
    ("milliseconds", T0 + 0.125),
    ("one_microsecond", T0 + 0.000001),
    ("below_a_microsecond_rounds_away", T0 + 0.0000002),
    ("rounds_to_the_microsecond", T0 + 0.123456789),
    ("rounds_up_to_the_next_second", T0 + 0.9999998),
    ("epoch", 0.0),
    ("one_and_a_half", 1.5),
    ("year_2001", 1e9),
    ("far_future", 4102444800.25),
]

#: ``(case id, duration in seconds)``; each is exact in binary, so the halves are true halves.
_DURATIONS: list[tuple[str, float]] = [
    ("zero", 0.0),
    ("one_second", 1.0),
    ("half_rounds_to_even_down", 0.0625),  # 62.5 ms -> 62
    ("half_rounds_to_even_up", 0.1875),  # 187.5 ms -> 188
    ("half_millisecond_rounds_to_zero", 0.0005),
    ("just_under_a_millisecond", 0.00099),
    ("quarter_second", 0.25),
    ("long_call", 93.75),
]


@family(
    "timestamps",
    functions={
        "iso_timestamp": (
            "datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(), as trace/serialize.py "
            "stamps every event: microseconds, half-to-even, no fraction on a whole second, "
            "'+00:00' and never 'Z'."
        ),
        "model_call_latency_ms": (
            "the latency_ms build_capture derives for a model_call span: "
            "round((end_ts - start_ts) * 1000), halves to the even integer."
        ),
    },
)
def build() -> list[Case]:
    cases = [
        run(f"iso_{case_id}", "iso_timestamp", iso_timestamp, ts=ts) for case_id, ts in _STAMPS
    ]
    cases.extend(
        run(
            f"latency_{case_id}",
            "model_call_latency_ms",
            model_call_latency_ms,
            start_ts=0.0,
            end_ts=duration,
        )
        for case_id, duration in _DURATIONS
    )
    return cases
