"""Family ``env``: how the SDK reads its environment variables.

``EVALSHIFT_SINK`` (the 0.5.0 name of ``EVALSHIFT_CAPTURE_STORE``) is left out on purpose: the
TypeScript SDK does not read it.
"""

from __future__ import annotations

from evalshift import config
from evalshift.sinks._layout import LAYOUT_ENV
from evalshift.sinks._paths import DEFAULT_BASE, resolve_base
from tests.conformance.export.core import Case, environ, family, run

_PROBE = "EVALSHIFT_CONFORMANCE_PROBE"


def env_names() -> dict[str, str]:
    return {
        "capture": config.CAPTURE_ENV,
        "dir": "EVALSHIFT_DIR",
        "max_captures": config.MAX_CAPTURES_ENV,
        "capture_ttl": config.CAPTURE_TTL_ENV,
        "dedup": config.DEDUP_ENV,
        "sample_rate": config.SAMPLE_RATE_ENV,
        "capture_layout": LAYOUT_ENV,
        "capture_store": config.CAPTURE_STORE_ENV,
    }


def config_defaults() -> dict[str, object]:
    """The hygiene options of a process that sets none of the variables."""
    cleared: dict[str, str | None] = {name: None for name in env_names().values()}
    cleared[config.LEGACY_SINK_ENV] = None
    with environ(cleared):
        fresh = config._Config()
    return {
        "sample_rate": fresh.sample_rate,
        "dedup": fresh.dedup,
        "max_captures": fresh.max_captures,
        "capture_ttl": fresh.capture_ttl,
        "require_model_call": fresh.require_model_call,
        "base": DEFAULT_BASE,
    }


def capture_gate(raw: str | None) -> bool:
    with environ({config.CAPTURE_ENV: raw}):
        return config._gate_on()


def env_bool(raw: str | None, default: bool) -> bool:
    with environ({_PROBE: raw}):
        return config._env_bool(_PROBE, default)


def env_optional_int(raw: str | None, default: int | None) -> int | None:
    with environ({_PROBE: raw}):
        return config._env_optional_int(_PROBE, default)


def env_optional_float(raw: str | None, default: float | None) -> float | None:
    with environ({_PROBE: raw}):
        return config._env_optional_float(_PROBE, default)


def capture_ttl(raw: str | None) -> float | None:
    with environ({config.CAPTURE_TTL_ENV: raw}):
        return config._env_capture_ttl()


def base_dir(base: str | None, env_dir: str | None) -> str:
    with environ({"EVALSHIFT_DIR": env_dir}):
        return resolve_base(base).as_posix()


_GATE = [
    None,
    "1",
    "true",
    "TRUE",
    "True",
    "yes",
    "on",
    "On",
    " 1 ",
    "\t1\n",
    "0",
    "false",
    "no",
    "off",
    "",
    " ",
    "2",
    "y",
    "t",
    "enabled",
    "1.0",
]
_BOOL = [
    None,
    "on",
    "1",
    "true",
    "yes",
    " ON ",
    "off",
    "0",
    "none",
    "unlimited",
    " Off\n",
    " FaLsE ",
    "false",
    "no",
    "",
    "maybe",
]
_INT = [
    None,
    "50",
    " 12 ",
    "+7",
    "007",
    "1",
    "0",
    "none",
    "unlimited",
    "off",
    "",
    " ",
    "NONE",
    "-5",
    "-0",
    "abc",
    "1.5",
    "1e3",
    "0x10",
    "1_000",
    "\u0663",
    "12abc",
]
_FLOAT = [
    None,
    "0.25",
    " 0.5 ",
    "1",
    "0",
    "0.0",
    "-0.0",
    "none",
    "unlimited",
    "off",
    "",
    "1e-2",
    ".5",
    "5.",
    "+.5e1",
    "abc",
    "0,5",
    "1_0.5",
    "nan",
    "inf",
    "-inf",
    "Infinity",
    "0x1p-2",
    "2",
]


def _label(raw: str | None) -> str:
    return "unset" if raw is None else repr(raw)


@family(
    "env",
    functions={
        "env_names": (
            "the environment variables the TypeScript SDK reads, from the Python constants. The "
            "deprecated sink variable is left out: the TypeScript SDK does not port it."
        ),
        "config_defaults": (
            "the options of a process that sets no variable, read from a fresh "
            "evalshift.config._Config()."
        ),
        "capture_gate": (
            "evalshift.config._gate_on() with EVALSHIFT_CAPTURE set to raw (null: unset)."
        ),
        "env_bool": (
            "evalshift.config._env_bool(name, default) with the variable set to raw: "
            "EVALSHIFT_DEDUP."
        ),
        "env_optional_int": (
            "evalshift.config._env_optional_int(name, default): EVALSHIFT_MAX_CAPTURES; null "
            "means no cap."
        ),
        "env_optional_float": (
            "evalshift.config._env_optional_float(name, default): EVALSHIFT_SAMPLE_RATE; "
            "zero samples no runs, null samples all runs."
        ),
        "capture_ttl": (
            "evalshift.config._env_capture_ttl() with EVALSHIFT_CAPTURE_TTL set to raw; "
            "zero disables age-based eviction."
        ),
        "base_dir": (
            "evalshift.sinks._paths.resolve_base(base) with EVALSHIFT_DIR set to env_dir, as a "
            "POSIX path (it may be relative)."
        ),
    },
)
def build() -> list[Case]:
    cases = [
        run("env_names", "env_names", env_names),
        run("config_defaults", "config_defaults", config_defaults),
    ]
    cases.extend(run(f"gate_{_label(raw)}", "capture_gate", capture_gate, raw=raw) for raw in _GATE)
    for default in (True, False):
        cases.extend(
            run(
                f"bool_default_{str(default).lower()}_{_label(raw)}",
                "env_bool",
                env_bool,
                raw=raw,
                default=default,
            )
            for raw in _BOOL
        )
    cases.extend(
        run(f"int_{_label(raw)}", "env_optional_int", env_optional_int, raw=raw, default=200)
        for raw in _INT
    )
    cases.append(
        run("int_unset_default_none", "env_optional_int", env_optional_int, raw=None, default=None)
    )
    cases.append(
        run(
            "int_malformed_default_none",
            "env_optional_int",
            env_optional_int,
            raw="abc",
            default=None,
        )
    )
    cases.append(
        run(
            "int_above_the_safe_range",
            "env_optional_int",
            env_optional_int,
            raw="99999999999999999999",
            default=200,
            portable=False,
            note="Python keeps the exact integer; a JavaScript number cannot.",
        )
    )
    cases.extend(
        run(f"float_{_label(raw)}", "env_optional_float", env_optional_float, raw=raw, default=None)
        for raw in _FLOAT
    )
    cases.append(
        run(
            "float_malformed_default_kept",
            "env_optional_float",
            env_optional_float,
            raw="abc",
            default=0.5,
        )
    )
    cases.extend(
        run(f"ttl_{_label(raw)}", "capture_ttl", capture_ttl, raw=raw)
        for raw in [None, "0", "0.0", " -0.0 ", "3600", "0.5", "off", "abc"]
    )
    for case_id, base, env_dir in [
        ("default", None, None),
        ("env", None, "/data/evalshift"),
        ("env_relative", None, "var/es"),
        ("explicit_beats_env", "custom", "/data/evalshift"),
        ("explicit_absolute", "/srv/captures", None),
        ("env_empty_is_the_working_directory", None, ""),
    ]:
        cases.append(run(f"base_{case_id}", "base_dir", base_dir, base=base, env_dir=env_dir))
    return cases
