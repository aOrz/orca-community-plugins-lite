#!/usr/bin/env python3
"""Verify Orca Catalog v2 compliance for this lite mirror repository.

Checks:
  1. orca-catalog.json is valid JSON with catalogVersion == 2 and non-empty plugins list.
  2. Every image reference in every plugin release:
     - has path, alt, sha256, width, height
     - exists on disk under assets/
     - is a valid static single-frame PNG, JPEG, or WEBP image
     - actual SHA-256 matches JSON sha256
     - actual pixel width & height match JSON width & height
     - satisfies per-kind minimum dimensions, square constraint (icon), and max file size
  3. No orphan image files exist under assets/ that are unreferenced by orca-catalog.json.
  4. Optionally compares plugin & release counts against an upstream orca-catalog.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from PIL import Image

ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}

KIND_RULES: dict[str, dict[str, Any]] = {
    "icon": {
        "min_w": 128,
        "min_h": 128,
        "max_bytes": 256 * 1024,
        "square": True,
    },
    "cover": {
        "min_w": 800,
        "min_h": 500,
        "max_bytes": 1024 * 1024,
        "square": False,
    },
    "screenshots": {
        "min_w": 1280,
        "min_h": 800,
        "max_bytes": 1536 * 1024,
        "square": False,
    },
}


def iter_catalog_image_refs(catalog: dict[str, Any]):
    """Yield (ctx, kind, img_dict) for every image entry in catalog."""
    for plugin in catalog.get("plugins", []):
        pid = plugin.get("id", "<unknown>")
        for rel in plugin.get("releases", []):
            ver = rel.get("version", "<unknown>")
            images = rel.get("images")
            if not isinstance(images, dict):
                continue
            for kind in ("icon", "cover"):
                val = images.get(kind)
                if val is not None:
                    yield f"{pid}@{ver}.{kind}", kind, val
            screenshots = images.get("screenshots")
            if isinstance(screenshots, list):
                for idx, item in enumerate(screenshots):
                    yield f"{pid}@{ver}.screenshots[{idx}]", "screenshots", item


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_repo(
    repo_root: Path,
    upstream_catalog_path: Path | None = None,
    verbose: bool = False,
) -> tuple[bool, dict[str, Any]]:
    errors: list[str] = []
    catalog_path = repo_root / "orca-catalog.json"

    if not catalog_path.is_file():
        return False, {"errors": [f"Missing {catalog_path}"]}

    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, {"errors": [f"Invalid JSON in orca-catalog.json: {exc}"]}

    if catalog.get("catalogVersion") != 2:
        errors.append(f"Expected catalogVersion == 2, got {catalog.get('catalogVersion')!r}")

    plugins = catalog.get("plugins")
    if not isinstance(plugins, list) or len(plugins) == 0:
        errors.append("catalog.plugins must be a non-empty list")
        plugins = []

    release_count = sum(len(p.get("releases", [])) for p in plugins)

    if upstream_catalog_path is not None:
        try:
            up_cat = json.loads(upstream_catalog_path.read_text(encoding="utf-8"))
            up_plugins = up_cat.get("plugins", [])
            up_releases = sum(len(p.get("releases", [])) for p in up_plugins)
            if len(plugins) != len(up_plugins):
                errors.append(
                    f"Plugin count mismatch vs upstream: local={len(plugins)} upstream={len(up_plugins)}"
                )
            if release_count != up_releases:
                errors.append(
                    f"Release count mismatch vs upstream: local={release_count} upstream={up_releases}"
                )
        except Exception as exc:
            errors.append(f"Failed to read upstream catalog {upstream_catalog_path}: {exc}")

    # Group refs by relative path so we only inspect each file on disk once.
    refs_by_path: dict[str, list[tuple[str, str, dict[str, Any]]]] = defaultdict(list)
    total_refs = 0

    for ctx, kind, img in iter_catalog_image_refs(catalog):
        total_refs += 1
        if not isinstance(img, dict):
            errors.append(f"{ctx}: image entry is not an object")
            continue
        for req_key in ("path", "alt", "sha256", "width", "height"):
            if req_key not in img:
                errors.append(f"{ctx}: missing required field '{req_key}'")
        rel_path = img.get("path")
        if not isinstance(rel_path, str) or not rel_path.startswith("assets/"):
            errors.append(f"{ctx}: invalid image path {rel_path!r}")
            continue
        if ".." in Path(rel_path).parts or rel_path.startswith("/"):
            errors.append(f"{ctx}: unsafe image path {rel_path!r}")
            continue
        refs_by_path[rel_path].append((ctx, kind, img))

    total_bytes = 0
    total_ref_bytes = 0
    size_by_path: dict[str, int] = {}
    max_file_bytes = 0
    max_file_path = ""
    format_counts: dict[str, int] = defaultdict(int)
    kind_unique_counts: dict[str, int] = defaultdict(int)

    for rel_path, ref_list in sorted(refs_by_path.items()):
        abs_path = repo_root / rel_path
        if not abs_path.is_file():
            errors.append(f"Missing image file on disk: {rel_path} (referenced by {ref_list[0][0]})")
            continue

        file_size = abs_path.stat().st_size
        size_by_path[rel_path] = file_size
        total_bytes += file_size
        total_ref_bytes += file_size * len(ref_list)
        if file_size > max_file_bytes:
            max_file_bytes = file_size
            max_file_path = rel_path

        actual_sha = sha256_file(abs_path)

        try:
            with Image.open(abs_path) as im:
                im.load()
                fmt = (im.format or "").upper()
                actual_w, actual_h = im.size
                n_frames = getattr(im, "n_frames", 1)
                is_animated = bool(getattr(im, "is_animated", False)) or n_frames > 1
        except Exception as exc:
            errors.append(f"Corrupt or unreadable image {rel_path}: {exc}")
            continue

        format_counts[fmt] += 1

        if fmt not in ALLOWED_FORMATS:
            errors.append(f"{rel_path}: unsupported image format {fmt!r}")
        if is_animated:
            errors.append(f"{rel_path}: animated image not allowed (n_frames={n_frames})")

        seen_kinds = set()
        for ctx, kind, img in ref_list:
            seen_kinds.add(kind)
            rule = KIND_RULES[kind]
            if img.get("sha256") != actual_sha:
                errors.append(
                    f"{ctx} ({rel_path}): sha256 mismatch json={img.get('sha256')} actual={actual_sha}"
                )
            if img.get("width") != actual_w or img.get("height") != actual_h:
                errors.append(
                    f"{ctx} ({rel_path}): dimensions mismatch json={img.get('width')}x{img.get('height')} actual={actual_w}x{actual_h}"
                )
            if actual_w < rule["min_w"] or actual_h < rule["min_h"]:
                errors.append(
                    f"{ctx} ({rel_path}): {actual_w}x{actual_h} below {kind} min {rule['min_w']}x{rule['min_h']}"
                )
            if rule["square"] and actual_w != actual_h:
                errors.append(f"{ctx} ({rel_path}): icon must be square, got {actual_w}x{actual_h}")
            if file_size > rule["max_bytes"]:
                errors.append(
                    f"{ctx} ({rel_path}): size {file_size} bytes exceeds {kind} limit {rule['max_bytes']}"
                )

        for k in seen_kinds:
            kind_unique_counts[k] += 1

    # Check for orphan files under assets/
    assets_dir = repo_root / "assets"
    orphan_files: list[str] = []
    if assets_dir.is_dir():
        for root, _dirs, files in os.walk(assets_dir):
            for fname in files:
                full = Path(root) / fname
                rel = full.relative_to(repo_root).as_posix()
                if rel not in refs_by_path:
                    orphan_files.append(rel)
    if orphan_files:
        for of in orphan_files[:20]:
            errors.append(f"Orphan file in assets/: {of}")
        if len(orphan_files) > 20:
            errors.append(f"... and {len(orphan_files) - 20} more orphan files in assets/")

    # Compute latest-release-only image footprint (releases[0] per plugin)
    latest_unique_paths: set[str] = set()
    latest_ref_bytes = 0
    for plugin in plugins:
        rels = plugin.get("releases")
        if not isinstance(rels, list) or not rels:
            continue
        latest_rel = rels[0]
        images = latest_rel.get("images")
        if not isinstance(images, dict):
            continue
        latest_items: list[dict[str, Any]] = []
        for kind in ("icon", "cover"):
            val = images.get(kind)
            if isinstance(val, dict):
                latest_items.append(val)
        screenshots = images.get("screenshots")
        if isinstance(screenshots, list):
            for item in screenshots:
                if isinstance(item, dict):
                    latest_items.append(item)
        for item in latest_items:
            p = item.get("path")
            if isinstance(p, str) and p in size_by_path:
                latest_unique_paths.add(p)
                latest_ref_bytes += size_by_path[p]
    latest_unique_bytes = sum(size_by_path[p] for p in latest_unique_paths)

    # Compute compression stats from .sync-cache/image-map.json if available
    upstream_total_bytes = None
    cache_path = repo_root / ".sync-cache" / "image-map.json"
    if cache_path.is_file():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
            imgs = cache.get("images", {})
            vals = [v.get("upstreamBytes") for v in imgs.values() if isinstance(v.get("upstreamBytes"), int)]
            if vals:
                upstream_total_bytes = sum(vals)
        except Exception:
            pass

    stats: dict[str, Any] = {
        "plugins": len(plugins),
        "releases": release_count,
        "totalImageRefs": total_refs,
        "uniqueImages": len(refs_by_path),
        "orphanFiles": len(orphan_files),
        "totalAssetsBytes": total_bytes,
        "totalReferencedBytes": total_ref_bytes,
        "latestReleaseUniqueImages": len(latest_unique_paths),
        "latestReleaseUniqueBytes": latest_unique_bytes,
        "latestReleaseReferencedBytes": latest_ref_bytes,
        "upstreamTotalBytes": upstream_total_bytes,
        "maxFileBytes": max_file_bytes,
        "maxFilePath": max_file_path,
        "formats": dict(format_counts),
        "uniqueByKind": dict(kind_unique_counts),
        "errorCount": len(errors),
        "errors": errors,
    }

    if verbose or True:
        print("=== Orca Catalog v2 Verification Report ===")
        print(f"Plugins:             {stats['plugins']}")
        print(f"Releases:            {stats['releases']}")
        print(f"Image references:    {stats['totalImageRefs']}")
        print(f"Unique image files:  {stats['uniqueImages']}")
        print(f"Formats:             {stats['formats']}")
        print(f"Assets total size:   {total_bytes / (1024 * 1024):.2f} MiB ({total_bytes:,} bytes)")
        print(f"All refs total size: {total_ref_bytes / (1024 * 1024):.2f} MiB ({total_ref_bytes:,} bytes)")
        print(
            f"Latest release uniq: {latest_unique_bytes / (1024 * 1024):.2f} MiB "
            f"({latest_unique_bytes:,} bytes across {len(latest_unique_paths)} files; "
            f"all latest refs: {latest_ref_bytes / (1024 * 1024):.2f} MiB)"
        )
        if upstream_total_bytes:
            ratio = (1.0 - total_bytes / upstream_total_bytes) * 100.0
            print(
                f"Upstream total size: {upstream_total_bytes / (1024 * 1024):.2f} MiB "
                f"({upstream_total_bytes:,} bytes) -> reduced by {ratio:.1f}%"
            )
        print(
            f"Largest single file: {max_file_bytes / 1024:.1f} KiB ({max_file_path})"
        )
        print(f"Orphan files:        {stats['orphanFiles']}")
        print(f"Errors:              {len(errors)}")
        if errors:
            print("\nFirst errors:")
            for err in errors[:30]:
                print(f"  - {err}")
            if len(errors) > 30:
                print(f"  ... ({len(errors) - 30} more errors)")

    return len(errors) == 0, stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Orca Catalog v2 lite mirror.")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Path to the lite mirror repository root",
    )
    parser.add_argument(
        "--upstream-catalog",
        type=Path,
        default=None,
        help="Optional path to upstream orca-catalog.json to verify plugin/release counts",
    )
    args = parser.parse_args()

    ok, _stats = verify_repo(args.repo_root, upstream_catalog_path=args.upstream_catalog)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
