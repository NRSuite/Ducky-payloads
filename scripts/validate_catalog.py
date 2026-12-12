#!/usr/bin/env python3
"""Validate the generated catalog and contribution source metadata."""

from __future__ import annotations

import hashlib
import sys
from collections import Counter

from build_catalog import (
    ALLOWED_LICENSE,
    METADATA_FILE,
    ROOT,
    CatalogBuildError,
    build_catalog,
    render_catalog,
)


def main() -> int:
    try:
        expected = build_catalog()
        rendered = render_catalog(expected)
    except CatalogBuildError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    if not METADATA_FILE.is_file():
        print("ERROR: metadata.json is missing", file=sys.stderr)
        return 1
    current = METADATA_FILE.read_text(encoding="utf-8")
    if current != rendered:
        print(
            "ERROR: metadata.json does not match the generated catalog.\n"
            "Do not edit metadata.json manually. Run:\n"
            "  python3 scripts/build_catalog.py\n"
            "and commit the generated result.",
            file=sys.stderr,
        )
        return 1

    if expected.get("license") != ALLOWED_LICENSE:
        print(f"ERROR: catalog license must be {ALLOWED_LICENSE}", file=sys.stderr)
        return 1

    content_hashes: Counter[str] = Counter()
    for payload in expected["payloads"]:
        path = ROOT / payload["path"]
        if not path.is_file():
            print(f"ERROR: missing payload file: {payload['path']}", file=sys.stderr)
            return 1
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != payload["sha256"]:
            print(f"ERROR: checksum mismatch: {payload['path']}", file=sys.stderr)
            return 1
        content_hashes[payload["sha256"]] += 1

    for digest, count in content_hashes.items():
        if count > 1:
            print(f"WARNING: duplicate payload content hash {digest} ({count} files)")

    platform_counts = Counter()
    category_to_platform = {
        category["id"]: category["platformId"] for category in expected["categories"]
    }
    for payload in expected["payloads"]:
        platform_counts[category_to_platform[payload["categoryId"]]] += 1

    print(
        f"OK: {len(expected['payloads'])} payload(s), "
        f"{len(expected['categories'])} category(s), "
        f"{len(expected['platforms'])} platform(s)"
    )
    for platform in sorted(platform_counts):
        print(f"  {platform}: {platform_counts[platform]} payload(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
