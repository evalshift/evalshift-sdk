"""Family ``gc``: which captures eviction removes from a suite directory.

Each case lists the files and folders of one suite directory with their modification times;
the exporter creates them in a temporary directory and runs the real ``evict``.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

from evalshift.hygiene.gc import evict
from tests.conformance.export.core import Case, family, run

A = "conv_aaaaaaaaaaaaaaaa"
B = "conv_bbbbbbbbbbbbbbbb"


def evict_tree(
    entries: list[dict[str, Any]],
    max_captures: int | None,
    capture_ttl_seconds: int | None,
    now_ts: int,
) -> dict[str, list[str]]:
    with tempfile.TemporaryDirectory() as tmp:
        suite = Path(tmp).resolve() / "suite"
        suite.mkdir()
        for entry in entries:
            if "folder" in entry:
                (suite / entry["folder"]).mkdir(parents=True, exist_ok=True)
                continue
            path = suite / entry["file"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("{}", encoding="utf-8")
            os.utime(path, (entry["mtime"], entry["mtime"]))
        removed = evict(
            suite,
            max_captures=max_captures,
            capture_ttl_seconds=capture_ttl_seconds,
            now_ts=now_ts,
        )
        left = sorted(suite.rglob("*"))
        return {
            "removed": [path.relative_to(suite).as_posix() for path in removed],
            "files": [path.relative_to(suite).as_posix() for path in left if path.is_file()],
            "folders": [path.relative_to(suite).as_posix() for path in left if path.is_dir()],
        }


def _file(name: str, mtime: int) -> dict[str, Any]:
    return {"file": name, "mtime": mtime}


_FLAT = [_file(f"cap_{index}.json", index * 100) for index in range(1, 6)]

#: ``(case id, entries, max_captures, capture_ttl_seconds, now_ts)``.
_CASES: list[tuple[str, list[dict[str, Any]], int | None, int | None, int]] = [
    ("no_thresholds", _FLAT, None, None, 1000),
    ("empty_directory", [], 2, 60, 1000),
    ("count_keeps_the_newest", _FLAT, 2, None, 1000),
    ("count_equal_to_the_files", _FLAT, 5, None, 1000),
    ("count_above_the_files", _FLAT, 9, None, 1000),
    ("count_zero_removes_all", _FLAT, 0, None, 1000),
    ("ttl_removes_the_old", _FLAT, None, 600, 1000),
    ("ttl_age_equal_to_ttl_is_kept", _FLAT, None, 500, 1000),
    ("ttl_zero_keeps_only_the_present", [*_FLAT, _file("cap_now.json", 1000)], None, 0, 1000),
    ("ttl_then_count", _FLAT, 1, 350, 600),
    (
        "same_mtime_ordered_by_path",
        [_file("cap_c.json", 100), _file("cap_a.json", 100), _file("cap_b.json", 100)],
        1,
        None,
        1000,
    ),
    (
        "conversations_kept_whole_while_they_fit",
        [
            _file(f"{A}/cap_1.json", 100),
            _file(f"{A}/cap_2.json", 110),
            _file(f"{B}/cap_1.json", 200),
            _file(f"{B}/cap_2.json", 210),
            _file("cap_flat.json", 300),
        ],
        3,
        None,
        1000,
    ),
    (
        "boundary_conversation_keeps_its_newest_turns",
        [
            _file(f"{A}/cap_1.json", 100),
            _file(f"{A}/cap_2.json", 200),
            _file(f"{A}/cap_3.json", 300),
            _file("cap_flat.json", 250),
        ],
        2,
        None,
        1000,
    ),
    (
        "newest_conversation_larger_than_the_cap",
        [_file(f"{A}/cap_{index}.json", index * 10) for index in range(1, 6)],
        3,
        None,
        1000,
    ),
    (
        "conversation_at_the_cap_plus_one_newer_flat",
        [
            _file(f"{A}/cap_1.json", 100),
            _file(f"{A}/cap_2.json", 200),
            _file(f"{A}/cap_3.json", 300),
            _file("cap_flat.json", 400),
        ],
        3,
        None,
        1000,
    ),
    (
        "ttl_takes_an_idle_conversation_whole_and_old_turns_of_a_live_one",
        [
            _file(f"{A}/cap_1.json", 100),
            _file(f"{A}/cap_2.json", 150),
            _file(f"{B}/cap_1.json", 200),
            _file(f"{B}/cap_2.json", 900),
        ],
        None,
        500,
        1000,
    ),
    (
        "ttl_then_count_orders_by_surviving_turns",
        [
            _file(f"{A}/cap_1.json", 100),
            _file(f"{A}/cap_2.json", 950),
            _file(f"{B}/cap_1.json", 800),
            _file(f"{B}/cap_2.json", 900),
            _file("cap_flat.json", 700),
        ],
        2,
        500,
        1000,
    ),
    (
        "other_files_are_left_alone",
        [
            _file("cap_1.json", 100),
            _file("cap_2.json", 200),
            _file("notes.txt", 1),
            _file("cap_3.json.tmp", 1),
            _file(".hidden", 1),
        ],
        1,
        None,
        1000,
    ),
    (
        "other_folders_are_never_entered",
        [
            _file("cap_1.json", 100),
            _file("nested/cap_2.json", 1),
            _file("conv_short/cap_3.json", 1),
            _file("conv_CCCCCCCCCCCCCCCC/cap_4.json", 1),
            _file(f"{A}/deeper/cap_5.json", 1),
            _file(f"{A}/cap_6.json", 50),
        ],
        1,
        None,
        1000,
    ),
    (
        "conversation_folder_without_captures_is_left_alone",
        [{"folder": A}, _file(f"{B}/notes.txt", 1), _file("cap_1.json", 100)],
        0,
        None,
        1000,
    ),
]


@family(
    "gc",
    functions={
        "evict_tree": (
            "create entries under a suite directory ({file, mtime} or {folder}), then "
            "evalshift.hygiene.gc.evict(directory, max_captures=, capture_ttl_seconds=, now_ts=). "
            "removed: the files removed, in removal order. files and folders: what is left, "
            "sorted. "
            "Paths are relative to the suite directory."
        ),
    },
    ordered=True,
)
def build() -> list[Case]:
    return [
        run(
            case_id,
            "evict_tree",
            evict_tree,
            entries=entries,
            max_captures=max_captures,
            capture_ttl_seconds=ttl,
            now_ts=now,
        )
        for case_id, entries, max_captures, ttl, now in _CASES
    ]
