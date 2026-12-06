# Conformance export

These files say what the Python SDK does, in a form another SDK can test itself against. The
TypeScript SDK (`evalshift-sdk-ts`) copies this directory and runs every case against its own
implementation.

Everything here except this README is generated from the real implementation. Do not edit it.

```bash
uv run python -m tests.conformance.export           # rewrite the files
uv run python -m tests.conformance.export --check   # exit 1 if they are stale
```

`tests/conformance/test_ts_export.py` runs the same check, so CI fails when behaviour changes
and the export is not regenerated.

## Files

| File | What it holds |
|---|---|
| `manifest.json` | The SDK version, the capture and sidecar schema versions, the encoding, the family names, the number of Python tests. |
| `fixtures/<family>.json` | The cases of one family. |
| `python-tests.json` | The id of every test function under `tests/`, as `path::[Class::]function`. |

## A fixture file

```json
{
  "family": "store_uri",
  "sdk_version": "0.7.1",
  "encoding": "js_json/1",
  "messages": "exact",
  "ordered": false,
  "functions": {"parse": "evalshift.stores.uri.parse_store_uri(uri): ..."},
  "cases": [
    {"id": "parse_0", "fn": "parse", "args": {"uri": "s3://bucket/prefix"}, "expect": {"...": "..."}},
    {"id": "parse_38", "fn": "parse", "args": {"uri": "bucket"}, "raises": "ValueError", "message": "..."}
  ]
}
```

- `functions` names each function a case may call and says what it is in the Python SDK. The
  other SDK writes one adapter per name: it takes `args` and returns its own result.
- A case has `expect` (the call returned this) or `raises` and `message` (it raised).
- `messages` is `exact` when the other SDK must raise the same message text. It is `reference`
  when the text only explains the case; the other SDK must still raise.
- `ordered` is `true` when the key order of every object in `expect` is part of the contract.
- `portable: false` marks a case whose input or result a JavaScript runtime cannot reproduce.
  It always has a `note` that says why. The other SDK does not run it against `expect`; its
  ledger names the behaviour it chose instead and the test that pins it.

## The encoding: `js_json/1`

`args` and `expect` are encoded so that `JSON.parse` loses nothing. Decode them before use.

| Encoded | Meaning |
|---|---|
| `null`, `true`, `"text"`, `[...]` | Themselves. |
| a JSON number | A Python `int` no larger than 2**53 - 1 in magnitude. |
| `{"$int": "<digits>"}` | A larger `int`. |
| `{"$float": "<repr>"}` | A Python `float`. The text is `repr()`, so it can be `nan`, `inf`, `-inf` or `-0.0`. |
| `{"$tuple": [...]}` | A `tuple`. |
| `{"$bytes": "<hex>"}` | `bytes`. |
| a JSON object | A `dict` whose keys are all plain, in insertion order. |
| `{"$dict": [[key, value], ...]}` | Any other `dict`, in insertion order. |
| `{"$opaque": "<text>"}` | An object the SDK can only turn into text; `<text>` is what `str()` returns. |

A key is plain when it is a string, does not start with `$`, and is not integer-like (`"0"`,
`"12"`). A JavaScript object lists integer-like keys first, in numeric order, whatever order
they were added in, so a dict with such a key is written as `$dict` to keep its order.

Compare a `$float` with a number by value. `JSON.stringify` writes the float `2.0` as `2`, and
that is the same value to every reader of a capture.

## Changing behaviour

The order is fixed, so the two SDKs never disagree on `main`:

1. Change the Python SDK and its tests.
2. Run the exporter and commit `conformance/` in the same pull request.
3. Copy `conformance/` into the TypeScript SDK and make its tests pass there.

A new family is a new module under `tests/conformance/export/families/`, imported in that
package's `__init__.py` and named in `EXPECTED_FAMILIES` in the test.
