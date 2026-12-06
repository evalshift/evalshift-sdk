"""Family ``sampling``: the per-conversation draw and the capture decision."""

from __future__ import annotations

from evalshift.hygiene.sample import conversation_draw, should_capture
from tests.conformance.export.core import Case, family, run


def should_capture_key(rate: float | None, key: str) -> bool:
    return should_capture(rate, key=key)


def should_capture_draw(rate: float | None, draw: float) -> bool:
    return should_capture(rate, rng=lambda: draw)


_KEYS = ["", "a", "conv-1", "conv-2", "user:42", "会话-\U0001f600", "x" * 200]


@family(
    "sampling",
    functions={
        "conversation_draw": (
            "evalshift.hygiene.sample.conversation_draw(key): the first 64 bits of "
            "sha256('evalshift-sample:' + key) divided by 2**64, as a double."
        ),
        "should_capture_key": (
            "evalshift.hygiene.sample.should_capture(rate, key=key): the decision for a "
            "conversation."
        ),
        "should_capture_draw": (
            "evalshift.hygiene.sample.should_capture(rate, rng=lambda: draw): the decision for "
            "one random draw."
        ),
    },
)
def build() -> list[Case]:
    cases = [
        run(f"draw_{index}", "conversation_draw", conversation_draw, key=key)
        for index, key in enumerate(_KEYS)
    ]
    for rate_id, rate in [("quarter", 0.25), ("half", 0.5), ("three_quarters", 0.75)]:
        cases.extend(
            run(
                f"key_{rate_id}_{index}",
                "should_capture_key",
                should_capture_key,
                rate=rate,
                key=key,
            )
            for index, key in enumerate(_KEYS)
        )
    for case_id, edge_rate in [
        ("none", None),
        ("one", 1.0),
        ("above_one", 1.5),
        ("zero", 0.0),
        ("negative", -0.5),
        ("nan", float("nan")),
        ("integer_one", 1),
        ("integer_zero", 0),
    ]:
        cases.append(
            run(
                f"key_rate_{case_id}",
                "should_capture_key",
                should_capture_key,
                rate=edge_rate,
                key="conv-1",
            )
        )
    for case_id, draw_rate, draw in [
        ("below", 0.5, 0.49),
        ("equal_drops", 0.5, 0.5),
        ("above", 0.5, 0.51),
        ("zero_draw", 0.01, 0.0),
        ("rate_none", None, 0.99),
        ("rate_one", 1.0, 0.99),
        ("rate_zero", 0.0, 0.0),
    ]:
        cases.append(
            run(
                f"draw_rate_{case_id}",
                "should_capture_draw",
                should_capture_draw,
                rate=draw_rate,
                draw=draw,
            )
        )
    return cases
