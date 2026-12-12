#!/usr/bin/env python3
"""Build the generated metadata.json from catalog config and per-payload metadata."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG_CONFIG = ROOT / "catalog/catalog.json"
CATEGORIES_CONFIG = ROOT / "catalog/categories.json"
PAYLOADS_DIR = ROOT / "payloads"
METADATA_FILE = ROOT / "metadata.json"
ALLOWED_LICENSE = "GPL-3.0-or-later"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9.-]*$")
SHA_RE = re.compile(r"^[a-f0-9]{64}$")
RISKS = {"low", "medium", "high"}


class CatalogBuildError(ValueError):
    pass


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as error:
        raise CatalogBuildError(f"{path.relative_to(ROOT)} is not valid JSON: {error}") from error


def build_catalog() -> dict:
    catalog = read_json(CATALOG_CONFIG)
    categories = read_json(CATEGORIES_CONFIG)
    if catalog.get("schemaVersion") != 1:
        raise CatalogBuildError("catalog/catalog.json schemaVersion must be 1")
    if catalog.get("license") != ALLOWED_LICENSE:
        raise CatalogBuildError(f"catalog license must be {ALLOWED_LICENSE}")
    if not ID_RE.fullmatch(str(catalog.get("catalogId", ""))):
        raise CatalogBuildError("catalogId is invalid")
    if not isinstance(catalog.get("repository"), str) or "/" not in catalog["repository"]:
        raise CatalogBuildError("repository must be owner/name")
    if not isinstance(catalog.get("ref"), str) or not catalog["ref"].strip():
        raise CatalogBuildError("ref must be a non-empty branch, tag, or commit")

    platforms = catalog.get("platforms")
    if not isinstance(platforms, list) or not platforms:
        raise CatalogBuildError("platforms must be a non-empty array")
    platform_by_id = {}
    for platform in platforms:
        pid = platform.get("id")
        if not isinstance(pid, str) or not ID_RE.fullmatch(pid):
            raise CatalogBuildError(f"invalid platform id: {pid!r}")
        if pid in platform_by_id:
            raise CatalogBuildError(f"duplicate platform id: {pid}")
        platform_by_id[pid] = platform

    if not isinstance(categories, list) or not categories:
        raise CatalogBuildError("categories must be a non-empty array")
    category_by_id = {}
    for category in categories:
        cid = category.get("id")
        if not isinstance(cid, str) or not ID_RE.fullmatch(cid):
            raise CatalogBuildError(f"invalid category id: {cid!r}")
        if cid in category_by_id:
            raise CatalogBuildError(f"duplicate category id: {cid}")
        platform_id = category.get("platformId")
        if platform_id not in platform_by_id:
            raise CatalogBuildError(f"category {cid} references unknown platform {platform_id}")
        if not cid.startswith(str(platform_id) + "."):
            raise CatalogBuildError(f"category {cid} must start with its platform id")
        for field in ("name", "description"):
            if not isinstance(category.get(field), str) or not category[field].strip():
                raise CatalogBuildError(f"category {cid} is missing {field}")
        if not isinstance(category.get("order"), int):
            raise CatalogBuildError(f"category {cid} order must be an integer")
        category_by_id[cid] = category

    raw_payloads = []
    for payload_json in sorted(PAYLOADS_DIR.glob("*/*/*/payload.json")):
        relative_dir = payload_json.parent.relative_to(PAYLOADS_DIR)
        if len(relative_dir.parts) != 3:
            raise CatalogBuildError(f"payload metadata path is not platform/category/slug: {relative_dir}")
        platform_dir, category_dir, slug = relative_dir.parts
        source = read_json(payload_json)
        pid = source.get("id")
        expected_id = f"{platform_dir}.{category_dir}.{slug}"
        if not isinstance(pid, str) or not ID_RE.fullmatch(pid):
            raise CatalogBuildError(f"{payload_json} has an invalid id")
        if pid != expected_id:
            raise CatalogBuildError(
                f"{payload_json}: id {pid!r} must match directory id {expected_id!r}"
            )
        category_id = source.get("categoryId")
        category = category_by_id.get(category_id)
        if category is None:
            raise CatalogBuildError(f"{payload_json}: unknown categoryId {category_id!r}")
        if category.get("platformId") != platform_dir:
            raise CatalogBuildError(
                f"{payload_json}: category {category_id} does not belong to platform {platform_dir}"
            )
        if not pid.startswith(str(category_id) + "."):
            raise CatalogBuildError(f"{payload_json}: id must start with its category id")
        script_name = source.get("script")
        if not isinstance(script_name, str) or "/" in script_name or "\\" in script_name:
            raise CatalogBuildError(f"{payload_json}: script must be a filename in the same directory")
        if not re.fullmatch(r"[A-Za-z0-9._-]+\.(txt|duck)", script_name):
            raise CatalogBuildError(f"{payload_json}: script must be a .txt or .duck filename")
        script_path = payload_json.parent / script_name
        if not script_path.is_file():
            raise CatalogBuildError(f"{payload_json}: script file does not exist: {script_name}")
        if source.get("license") != ALLOWED_LICENSE:
            raise CatalogBuildError(f"{payload_json}: license must be {ALLOWED_LICENSE}")
        if source.get("risk") not in RISKS:
            raise CatalogBuildError(f"{payload_json}: risk must be one of {sorted(RISKS)}")
        if not isinstance(source.get("requiresAdmin"), bool):
            raise CatalogBuildError(f"{payload_json}: requiresAdmin must be boolean")
        for field in ("name", "description", "author"):
            if not isinstance(source.get(field), str) or not source[field].strip():
                raise CatalogBuildError(f"{payload_json}: missing {field}")
        tags = source.get("tags")
        if not isinstance(tags, list) or any(
            not isinstance(tag, str) or not ID_RE.fullmatch(tag) for tag in tags
        ):
            raise CatalogBuildError(f"{payload_json}: tags must be stable lowercase strings")
        if len(tags) != len(set(tags)):
            raise CatalogBuildError(f"{payload_json}: tags contains duplicates")

        content = script_path.read_bytes()
        if not content:
            raise CatalogBuildError(f"{payload_json}: script is empty")
        raw_payloads.append({
            "id": pid,
            "name": source["name"].strip(),
            "description": source["description"].strip(),
            "categoryId": category_id,
            "path": script_path.relative_to(ROOT).as_posix(),
            "sha256": hashlib.sha256(content).hexdigest(),
            "sizeBytes": len(content),
            "tags": tags,
            "risk": source["risk"],
            "requiresAdmin": source["requiresAdmin"],
            "author": source["author"].strip(),
            "license": source["license"],
        })

    if not raw_payloads:
        raise CatalogBuildError("no payloads found")
    if len({p["id"] for p in raw_payloads}) != len(raw_payloads):
        raise CatalogBuildError("duplicate payload ids")
    if len({p["path"] for p in raw_payloads}) != len(raw_payloads):
        raise CatalogBuildError("duplicate payload paths")

    platform_order = {p["id"]: p.get("order", 0) for p in platforms}
    category_order = {c["id"]: c.get("order", 0) for c in categories}
    raw_payloads.sort(key=lambda p: (
        platform_order.get(category_by_id[p["categoryId"]]["platformId"], 0),
        category_order.get(p["categoryId"], 0),
        p["name"].lower(),
        p["id"],
    ))

    metadata = dict(catalog)
    metadata["categories"] = categories
    metadata["payloads"] = raw_payloads
    return metadata


def render_catalog(metadata: dict) -> str:
    return json.dumps(metadata, indent=2) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail if metadata.json is stale")
    args = parser.parse_args()
    try:
        metadata = build_catalog()
        rendered = render_catalog(metadata)
    except CatalogBuildError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    if args.check:
        current = METADATA_FILE.read_text(encoding="utf-8") if METADATA_FILE.is_file() else ""
        if current != rendered:
            print(
                "ERROR: metadata.json is out of date. "
                "Run python3 scripts/build_catalog.py and commit the generated file.",
                file=sys.stderr,
            )
            return 1
        print("OK: metadata.json is generated and up to date")
    else:
        METADATA_FILE.write_text(rendered, encoding="utf-8")
        print(f"Wrote metadata.json with {len(metadata['payloads'])} payload(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
