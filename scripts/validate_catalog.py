#!/usr/bin/env python3
"""Validate the NRSuite DuckyScript payload catalog using only the standard library."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
METADATA = ROOT / "metadata.json"
ALLOWED_LICENSE = "GPL-3.0-or-later"
ALLOWED_EXTENSIONS = {".txt", ".duck"}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9.-]*$")
VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:[+-][A-Za-z0-9.-]+)?$")
SHA_RE = re.compile(r"^[a-f0-9]{64}$")
RISKS = {"low", "medium", "high"}


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def main() -> int:
    errors: list[str] = []
    if not METADATA.is_file():
        print("ERROR: metadata.json is missing", file=sys.stderr)
        return 1
    try:
        data = json.loads(METADATA.read_text(encoding="utf-8"))
    except Exception as error:
        print(f"ERROR: metadata.json is not valid JSON: {error}", file=sys.stderr)
        return 1

    required = [
        "schemaVersion", "catalogId", "catalogVersion", "generatedAt",
        "repository", "ref", "license", "attribution", "platforms",
        "categories", "payloads",
    ]
    for key in required:
        if key not in data:
            fail(errors, f"missing top-level field: {key}")

    if data.get("schemaVersion") != 1:
        fail(errors, "schemaVersion must be 1")
    if not ID_RE.fullmatch(str(data.get("catalogId", ""))):
        fail(errors, "catalogId is not a valid stable id")
    if not VERSION_RE.fullmatch(str(data.get("catalogVersion", ""))):
        fail(errors, "catalogVersion must be semantic versioning")
    if data.get("license") != ALLOWED_LICENSE:
        fail(errors, f"catalog license must be {ALLOWED_LICENSE}")
    if not isinstance(data.get("repository"), str) or "/" not in data.get("repository", ""):
        fail(errors, "repository must be owner/name")
    if not isinstance(data.get("ref"), str) or not data.get("ref"):
        fail(errors, "ref must be a non-empty branch, tag, or commit")

    platforms = data.get("platforms")
    categories = data.get("categories")
    payloads = data.get("payloads")
    for name, value in (("platforms", platforms), ("categories", categories), ("payloads", payloads)):
        if not isinstance(value, list) or not value:
            fail(errors, f"{name} must be a non-empty array")
    if errors:
        print_errors(errors)
        return 1

    platform_ids: set[str] = set()
    for index, platform in enumerate(platforms):
        where = f"platforms[{index}]"
        if not isinstance(platform, dict):
            fail(errors, f"{where} must be an object")
            continue
        pid = platform.get("id")
        if not isinstance(pid, str) or not ID_RE.fullmatch(pid):
            fail(errors, f"{where}.id is invalid")
            continue
        if pid in platform_ids:
            fail(errors, f"duplicate platform id: {pid}")
        platform_ids.add(pid)
        for field in ("name",):
            if not isinstance(platform.get(field), str) or not platform[field].strip():
                fail(errors, f"{where}.{field} must be non-empty")
        if not isinstance(platform.get("order"), int):
            fail(errors, f"{where}.order must be an integer")

    category_by_id: dict[str, dict] = {}
    for index, category in enumerate(categories):
        where = f"categories[{index}]"
        if not isinstance(category, dict):
            fail(errors, f"{where} must be an object")
            continue
        cid = category.get("id")
        if not isinstance(cid, str) or not ID_RE.fullmatch(cid):
            fail(errors, f"{where}.id is invalid")
            continue
        if cid in category_by_id:
            fail(errors, f"duplicate category id: {cid}")
        category_by_id[cid] = category
        if category.get("platformId") not in platform_ids:
            fail(errors, f"{where}.platformId references an unknown platform")
        if not cid.startswith(str(category.get("platformId", "")) + "."):
            fail(errors, f"{where}.id should start with its platform id")
        for field in ("name", "description"):
            if not isinstance(category.get(field), str) or not category[field].strip():
                fail(errors, f"{where}.{field} must be non-empty")
        if not isinstance(category.get("order"), int):
            fail(errors, f"{where}.order must be an integer")

    payload_ids: set[str] = set()
    paths: set[str] = set()
    content_hashes: Counter[str] = Counter()
    platform_counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()

    for index, payload in enumerate(payloads):
        where = f"payloads[{index}]"
        if not isinstance(payload, dict):
            fail(errors, f"{where} must be an object")
            continue
        pid = payload.get("id")
        if not isinstance(pid, str) or not ID_RE.fullmatch(pid):
            fail(errors, f"{where}.id is invalid")
        elif pid in payload_ids:
            fail(errors, f"duplicate payload id: {pid}")
        else:
            payload_ids.add(pid)

        for field in ("name", "description", "author"):
            if not isinstance(payload.get(field), str) or not payload[field].strip():
                fail(errors, f"{where}.{field} must be non-empty")

        category = category_by_id.get(str(payload.get("categoryId", "")))
        if category is None:
            fail(errors, f"{where}.categoryId references an unknown category")
        else:
            category_counts[str(payload["categoryId"])] += 1
            platform_counts[str(category["platformId"])] += 1

        relative = payload.get("path")
        if not isinstance(relative, str):
            fail(errors, f"{where}.path must be a string")
            continue
        if not relative.startswith("payloads/") or ".." in Path(relative).parts:
            fail(errors, f"{where}.path must be a safe relative path under payloads/")
            continue
        if relative in paths:
            fail(errors, f"duplicate payload path: {relative}")
        paths.add(relative)
        payload_path = (ROOT / relative).resolve()
        try:
            payload_path.relative_to(ROOT.resolve())
        except ValueError:
            fail(errors, f"{where}.path escapes the repository")
            continue
        if payload_path.suffix.lower() not in ALLOWED_EXTENSIONS:
            fail(errors, f"{where}.path has an unsupported extension")
        if not payload_path.is_file():
            fail(errors, f"{where}.path does not exist: {relative}")
            continue

        content = payload_path.read_bytes()
        expected_size = payload.get("sizeBytes")
        if not isinstance(expected_size, int) or expected_size < 1:
            fail(errors, f"{where}.sizeBytes must be a positive integer")
        elif expected_size != len(content):
            fail(errors, f"{where}.sizeBytes does not match {relative}")

        expected_sha = payload.get("sha256")
        if not isinstance(expected_sha, str) or not SHA_RE.fullmatch(expected_sha):
            fail(errors, f"{where}.sha256 is invalid")
        elif hashlib.sha256(content).hexdigest() != expected_sha:
            fail(errors, f"{where}.sha256 does not match {relative}")

        if payload.get("license") != ALLOWED_LICENSE:
            fail(errors, f"{where}.license must be {ALLOWED_LICENSE}")
        if payload.get("risk") not in RISKS:
            fail(errors, f"{where}.risk must be one of {sorted(RISKS)}")
        if not isinstance(payload.get("requiresAdmin"), bool):
            fail(errors, f"{where}.requiresAdmin must be boolean")
        tags = payload.get("tags")
        if not isinstance(tags, list) or any(
            not isinstance(tag, str) or not ID_RE.fullmatch(tag) for tag in tags
        ):
            fail(errors, f"{where}.tags must be valid stable tag strings")
        elif len(tags) != len(set(tags)):
            fail(errors, f"{where}.tags contains duplicates")

        content_hashes[hashlib.sha256(content).hexdigest()] += 1

    if data.get("ref") == "main":
        print("NOTE: catalog ref is 'main'; production releases should pin a tag or commit.")
    for digest, count in content_hashes.items():
        if count > 1:
            print(f"WARNING: duplicate payload content hash: {digest} ({count} files)")

    if errors:
        print_errors(errors)
        return 1

    print(
        f"OK: {len(payloads)} payload(s), {len(categories)} category(s), "
        f"{len(platforms)} platform(s)"
    )
    for platform in sorted(platform_counts):
        print(f"  {platform}: {platform_counts[platform]} payload(s)")
    for category in sorted(category_counts):
        print(f"  {category}: {category_counts[category]} payload(s)")
    return 0


def print_errors(errors: list[str]) -> None:
    print(f"Validation failed with {len(errors)} error(s):", file=sys.stderr)
    for error in errors:
        print(f"- {error}", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
