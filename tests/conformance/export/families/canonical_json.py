"""Family ``canonical_json``: the JSON text the SDK hashes, and the hash.

Every input is JSON *text*, spelled the way JavaScript's ``JSON.stringify`` writes it. That is
the contract that matters: the CLI re-reads a capture or a sidecar with Python's ``json.loads``
and hashes what it read, so the TypeScript SDK must hash a value exactly as Python hashes the
JSON that value is written as. ``1e-7`` is the standing example: JavaScript writes ``1e-7``,
Python reads a float and canonicalises it as ``1e-07``.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from evalshift.trace.serialize import canonical_hash
from tests.conformance.export.core import Case, family, run


def canonical_json_text(json_text: str) -> str:
    """The exact text :func:`canonical_hash` hashes for ``json.loads(json_text)``.

    ``canonical_hash`` builds this text inline, so the ``json.dumps`` arguments are repeated
    here; :func:`canonical_hash_text` proves on every case that the two agree.
    """
    value: Any = json.loads(json_text)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str, ensure_ascii=False)


def canonical_hash_text(json_text: str) -> str:
    digest = canonical_hash(json.loads(json_text))
    expected = hashlib.sha256(canonical_json_text(json_text).encode("utf-8")).hexdigest()
    if digest != expected:
        raise AssertionError("canonical_json_text no longer mirrors canonical_hash")
    return digest


#: ``(case id, JSON text as JSON.stringify writes it)``.
_TEXTS: list[tuple[str, str]] = [
    ("null", "null"),
    ("true", "true"),
    ("false", "false"),
    ("empty_string", '""'),
    ("empty_object", "{}"),
    ("empty_array", "[]"),
    ("int_zero", "0"),
    ("int_negative", "-1"),
    ("int_max_safe", "9007199254740991"),
    ("number_one_point_five", "1.5"),
    ("number_tenth", "0.1"),
    ("number_1e_minus_4", "0.0001"),
    ("number_1e_minus_5", "0.00001"),
    ("number_1_5e_minus_5", "0.000015"),
    ("number_1e_minus_6", "0.000001"),
    ("number_1e_minus_7", "1e-7"),
    ("number_1_5e_minus_10", "1.5e-10"),
    ("number_min_subnormal", "5e-324"),
    ("number_1e15", "1000000000000000"),
    ("number_1e16_integer_digits", "10000000000000000"),
    ("number_above_safe_integer_digits", "123456789012345680"),
    ("number_1e20_integer_digits", "100000000000000000000"),
    ("number_1e21", "1e+21"),
    ("number_1_5e300", "1.5e+300"),
    ("number_max_double", "1.7976931348623157e+308"),
    ("number_negative_fraction", "-2.5"),
    ("keys_sorted", '{"b":1,"a":2,"c":3}'),
    ("keys_sorted_nested", '{"z":{"b":1,"a":2},"a":[{"d":1,"c":2}]}'),
    ("keys_integer_like_sort_as_text", '{"10":1,"2":2,"1":3}'),
    ("keys_uppercase_before_lowercase", '{"a":1,"B":2,"A":3,"b":4}'),
    ("keys_prefix_order", '{"ab":1,"a":2,"":3}'),
    ("keys_astral_after_bmp", '{"\U0001f600":1,"\uffff":2,"\ue000":3}'),
    ("array_order_kept", "[3,1,2]"),
    ("string_unicode_raw", '"héllo 世界 \U0001f600"'),
    ("string_escapes", r'"quote\" backslash\\ slash/ tab\t newline\n return\r"'),
    ("string_control_chars", r'"\u0000\u0001\u001f\b\f"'),
    ("string_del_and_separators", '"\x7f\u2028\u2029"'),
    ("nested_mixed", '{"messages":[{"role":"user","content":"hi"}],"n":2,"ok":true,"x":null}'),
]


@family(
    "canonical_json",
    functions={
        "canonical_json_text": (
            "json.dumps(json.loads(json_text), sort_keys=True, separators=(',', ':'), "
            "default=str, ensure_ascii=False): the text evalshift.trace.serialize.canonical_hash "
            "hashes. TypeScript: canonicalJson(JSON.parse(json_text))."
        ),
        "canonical_hash_text": (
            "evalshift.trace.serialize.canonical_hash(json.loads(json_text)): lowercase hex "
            "SHA-256 of the UTF-8 bytes of canonical_json_text."
        ),
    },
)
def build() -> list[Case]:
    cases: list[Case] = []
    for case_id, text in _TEXTS:
        cases.append(
            run(f"text_{case_id}", "canonical_json_text", canonical_json_text, json_text=text)
        )
        cases.append(
            run(f"hash_{case_id}", "canonical_hash_text", canonical_hash_text, json_text=text)
        )
    return cases
