"""``js_json/1``: a JSON encoding of Python values that JavaScript can read back without loss.

Plain JSON cannot carry what the fixtures need. ``JSON.parse`` has one number type, so ``1`` and
``1.0`` collapse and ``NaN`` is not even legal; it keeps an integer only up to 2**53 - 1; it has
no tuple; and a JavaScript object lists its integer-like keys first, in numeric order, whatever
order the text had. :func:`encode` therefore tags every value plain JSON would change:

==========================  =====================================================
Python value                encoded as
==========================  =====================================================
``None``, ``bool``, ``str``  itself
``int`` within 2**53 - 1    a JSON number
any other ``int``           ``{"$int": "<decimal digits>"}``
``float``                   ``{"$float": "<repr>"}`` (``nan``, ``inf``, ``-inf``, ``-0.0``)
``list``                    a JSON array
``tuple``                   ``{"$tuple": [...]}``
``bytes``                   ``{"$bytes": "<hex>"}``
``dict``, plain keys        a JSON object, in insertion order
``dict``, any other key     ``{"$dict": [[key, value], ...]}``, in insertion order
:class:`Opaque`             ``{"$opaque": "<what str() returns>"}``
==========================  =====================================================

A dict key is *plain* when it is a ``str``, does not start with ``$``, and is not integer-like
(``"0"``, ``"12"``): those are the keys a JavaScript object keeps in insertion order.

Anything else raises :exc:`TypeError`: a fixture must never depend on a value the TypeScript
side cannot build.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

#: The largest integer a JavaScript number holds exactly (``Number.MAX_SAFE_INTEGER``).
MAX_SAFE_INTEGER = 2**53 - 1

#: Keys a JavaScript object reorders: canonical array indices.
_INTEGER_LIKE = re.compile(r"0|[1-9][0-9]*")


@dataclass(frozen=True)
class Opaque:
    """Stands for an object the SDK can only ``str()``. ``text`` is what ``str()`` returns."""

    text: str

    def __str__(self) -> str:
        return self.text


def _plain_key(key: object) -> bool:
    return isinstance(key, str) and not key.startswith("$") and _INTEGER_LIKE.fullmatch(key) is None


def encode(value: Any) -> Any:
    """Encode ``value`` as ``js_json/1``. The result is safe for a plain ``json.dumps``."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return value if abs(value) <= MAX_SAFE_INTEGER else {"$int": str(value)}
    if isinstance(value, float):
        return {"$float": repr(value)}
    if isinstance(value, list):
        return [encode(item) for item in value]
    if isinstance(value, tuple):
        return {"$tuple": [encode(item) for item in value]}
    if isinstance(value, (bytes, bytearray)):
        return {"$bytes": bytes(value).hex()}
    if isinstance(value, dict):
        if all(_plain_key(key) for key in value):
            return {key: encode(item) for key, item in value.items()}
        return {"$dict": [[encode(key), encode(item)] for key, item in value.items()]}
    if isinstance(value, Opaque):
        return {"$opaque": value.text}
    raise TypeError(f"js_json cannot encode {type(value).__name__}")


__all__ = ["MAX_SAFE_INTEGER", "Opaque", "encode"]
