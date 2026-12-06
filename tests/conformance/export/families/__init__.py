"""One module per fixture family. Importing this package registers all of them."""

from __future__ import annotations

from tests.conformance.export.families import (  # noqa: F401
    canonical_json,
    fingerprints,
    normalize_tools,
)
