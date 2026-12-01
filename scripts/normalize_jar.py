#!/usr/bin/env python3
"""Normalize ZIP metadata in a JAR and recursively normalize embedded JARs."""

import argparse
import io
import os
import tempfile
import zipfile
from pathlib import Path

FIXED_TIME = (1980, 1, 1, 0, 0, 0)
MAX_NESTING = 8


def normalize_bytes(data: bytes, depth: int = 0) -> bytes:
    if depth > MAX_NESTING:
        raise ValueError("nested archive limit exceeded")
    source = io.BytesIO(data)
    destination = io.BytesIO()
    with zipfile.ZipFile(source) as zin, zipfile.ZipFile(destination, "w") as zout:
        zout.comment = zin.comment
        for original in zin.infolist():
            payload = zin.read(original.filename)
            if original.filename.lower().endswith(".jar"):
                payload = normalize_bytes(payload, depth + 1)
            entry = zipfile.ZipInfo(original.filename, date_time=FIXED_TIME)
            entry.compress_type = original.compress_type
            entry.create_system = original.create_system
            entry.external_attr = original.external_attr
            entry.internal_attr = original.internal_attr
            entry.comment = original.comment
            entry.extra = b""
            zout.writestr(entry, payload, compress_type=entry.compress_type, compresslevel=9)
    normalized = destination.getvalue()
    with zipfile.ZipFile(io.BytesIO(normalized)) as check:
        bad = check.testzip()
        if bad:
            raise ValueError(f"corrupt ZIP entry after normalization: {bad}")
    return normalized


def normalize_file(path: Path) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"JAR not found: {path}")
    normalized = normalize_bytes(path.read_bytes())
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(normalized)
        os.replace(temporary, path)
    except Exception:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jar", type=Path)
    args = parser.parse_args()
    normalize_file(args.jar)
    print(f"Normalized archive metadata: {args.jar}")


if __name__ == "__main__":
    main()
