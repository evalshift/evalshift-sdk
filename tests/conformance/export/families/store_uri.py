"""Family ``store_uri``: the ``EVALSHIFT_CAPTURE_STORE`` grammar, shared with the CLI.

``messages`` is ``exact``: the CLI raises the same text for the same URI, and no message may
quote the URI, which can hold a pasted secret.
"""

from __future__ import annotations

from evalshift.stores.uri import STORE_URI_FORMS, has_unsafe_segment, parse_store_uri
from tests.conformance.export.core import Case, family, run


def parse(uri: str) -> dict[str, str | None]:
    parsed = parse_store_uri(uri)
    return {
        "scheme": parsed.scheme,
        "bucket": parsed.bucket,
        "container": parsed.container,
        "prefix": parsed.prefix,
    }


def store_uri_forms() -> str:
    return STORE_URI_FORMS


_URIS = [
    "s3://bucket/prefix",
    "s3://bucket",
    "s3://bucket/",
    "s3://bucket/a/b/",
    "s3://bucket//a",
    "s3://bucket/a//b",
    "s3://bucket/a/../b",
    "s3://bucket/./a",
    "s3://bucket/%2e%2e/a",
    "s3://bucket/pre fix",
    "s3://bucket.with.dots/p",
    "s3://bucket:9000/p",
    "s3://Bucket/Prefix",
    "S3://bucket/p",
    "  s3://bucket/p  ",
    "s3://bucket/p#fragment",
    "s3://bucket/p\tq",
    "s3://b\u00fccket/pr\u00e4fix",
    "gs://bucket/prefix",
    "gs://bucket",
    "az://account/container/prefix",
    "az://account/container/a/b/",
    "az://account/container",
    "az://account/container/",
    "az://account//container",
    "az://account",
    "az://account/",
    "az://account/container/../other",
    "az://account/container//a",
    "az://account/container/./a",
    "az://account/container/a/..",
    "az://account/../container",
    "az://account/.container/..a",
    "s3://user@bucket/p",
    "s3://key:secret@bucket/p",
    "az://account/container/p@x",
    "s3://bucket/p?versionId=1",
    "az://account/container?sv=2026&sig=abc",
    "bucket/prefix",
    "/local/path",
    "",
    "   ",
    "s3:bucket/p",
    "s3:/bucket/p",
    "s3:///p",
    "ftp://host/p",
    "file:///tmp/x",
    "s3a://bucket/p",
    "https://bucket.s3.amazonaws.com/p",
    "DefaultEndpointsProtocol=https;AccountName=a;AccountKey=k==",
    "s3://[bucket/p",
    "s3://[::1]/p",
]

_PATHS = [
    "",
    "a",
    "a/b",
    "a/b/c",
    "a//b",
    "/a",
    "a/",
    "./a",
    "a/.",
    "a/..",
    "../a",
    "a/.b",
    "a/..b",
    "a/b.",
    "...",
    ". ",
]


@family(
    "store_uri",
    functions={
        "parse": (
            "evalshift.stores.uri.parse_store_uri(uri): {scheme, bucket, container, prefix}, or "
            "ValueError."
        ),
        "has_unsafe_segment": (
            "evalshift.stores.uri.has_unsafe_segment(path): an empty, '.' or '..' segment (Azure "
            "only)."
        ),
        "store_uri_forms": (
            "evalshift.stores.uri.STORE_URI_FORMS: the accepted forms, quoted in the errors."
        ),
    },
    messages="exact",
)
def build() -> list[Case]:
    cases = [run("store_uri_forms", "store_uri_forms", store_uri_forms)]
    cases.extend(
        run(f"parse_{index:02d}", "parse", parse, uri=uri) for index, uri in enumerate(_URIS)
    )
    cases.extend(
        run(f"unsafe_{index:02d}", "has_unsafe_segment", has_unsafe_segment, path=path)
        for index, path in enumerate(_PATHS)
    )
    return cases
