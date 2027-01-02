#!/usr/bin/env python3
"""Build the static GitHub Pages showcase site into `_site/`.

Merges `orca-catalog.json`, `identities.json`, `directory.json`,
`.sync-cache/translations-zh.json`, and `.sync-cache/image-map.json` into a
compact `_site/data/catalog.json`, copies `site/` static assets and `assets/`
preview images into `_site/`, and writes `_site/.nojekyll`.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MIRROR_REPO_URL = "https://github.com/aOrz/orca-community-plugins-lite"
MIRROR_GIT_URL = "https://github.com/aOrz/orca-community-plugins-lite.git"
UPSTREAM_REPO_URL = "https://github.com/stablyai/orca-community-plugins"


def _compact_image(img: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(img, dict):
        return None
    path = img.get("path")
    if not isinstance(path, str) or not path:
        return None
    out: dict[str, Any] = {"path": path}
    if img.get("alt"):
        out["alt"] = img["alt"]
    if isinstance(img.get("width"), int):
        out["w"] = img["width"]
    if isinstance(img.get("height"), int):
        out["h"] = img["height"]
    return out


def _dir_size_bytes(path: Path) -> int:
    total = 0
    if not path.is_dir():
        return 0
    for root, _dirs, files in os.walk(path):
        for fname in files:
            try:
                total += (Path(root) / fname).stat().st_size
            except OSError:
                pass
    return total


def _copy_tree_fast(src: Path, dst: Path, hardlink: bool = False) -> int:
    """Copy directory tree src -> dst. Returns number of files copied."""
    count = 0
    for root, dirs, files in os.walk(src):
        rel = Path(root).relative_to(src)
        target_dir = dst / rel
        target_dir.mkdir(parents=True, exist_ok=True)
        for fname in files:
            src_file = Path(root) / fname
            dst_file = target_dir / fname
            if hardlink:
                try:
                    os.link(src_file, dst_file)
                except OSError:
                    shutil.copy2(src_file, dst_file)
            else:
                shutil.copy2(src_file, dst_file)
            count += 1
    return count


def build_site(repo_root: Path, out_dir: Path, hardlink_assets: bool = False) -> dict[str, Any]:
    t0 = time.monotonic()

    catalog_path = repo_root / "orca-catalog.json"
    identities_path = repo_root / "identities.json"
    directory_path = repo_root / "directory.json"
    translations_path = repo_root / ".sync-cache" / "translations-zh.json"
    image_map_path = repo_root / ".sync-cache" / "image-map.json"
    site_src_dir = repo_root / "site"
    assets_src_dir = repo_root / "assets"

    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    identities = (
        json.loads(identities_path.read_text(encoding="utf-8"))
        if identities_path.is_file()
        else {}
    )
    directory = (
        json.loads(directory_path.read_text(encoding="utf-8"))
        if directory_path.is_file()
        else {}
    )
    translations_raw = (
        json.loads(translations_path.read_text(encoding="utf-8"))
        if translations_path.is_file()
        else {}
    )
    translations_entries: dict[str, Any] = translations_raw.get("entries", {})

    image_map = (
        json.loads(image_map_path.read_text(encoding="utf-8"))
        if image_map_path.is_file()
        else {}
    )

    stars_by_id: dict[str, int] = {}
    for entry in directory.get("plugins", []):
        if isinstance(entry, dict) and entry.get("id"):
            stars = entry.get("stars")
            stars_by_id[entry["id"]] = int(stars) if isinstance(stars, (int, float)) else 0

    category_counts: Counter[str] = Counter()
    execution_counts: Counter[str] = Counter()
    total_releases = 0
    translated_count = 0
    plugins_out: list[dict[str, Any]] = []

    for plugin in catalog.get("plugins", []):
        pid = plugin.get("id")
        if not pid:
            continue
        releases = plugin.get("releases") or []
        if not releases:
            continue
        total_releases += len(releases)
        latest = releases[0]

        ident = identities.get(pid) if isinstance(identities, dict) else None
        ident = ident if isinstance(ident, dict) else {}

        repo_slug = ident.get("repository") or ""
        repo_url = latest.get("repository") or (f"https://github.com/{repo_slug}" if repo_slug else "")
        if not repo_slug and repo_url.startswith("https://github.com/"):
            repo_slug = repo_url.removeprefix("https://github.com/").rstrip("/")

        author = repo_slug.split("/")[0] if "/" in repo_slug else pid.split(".")[0]
        categories = list(plugin.get("categories") or [])
        for c in categories:
            category_counts[c] += 1

        execution = latest.get("execution") or "data"
        execution_counts[execution] += 1

        desc = (plugin.get("description") or "").strip()
        tr_entry = translations_entries.get(pid)
        desc_zh = ""
        native_zh = False
        if isinstance(tr_entry, dict) and isinstance(tr_entry.get("descZh"), str):
            desc_zh = tr_entry["descZh"].strip()
            native_zh = bool(tr_entry.get("nativeZh", False))
        if desc_zh:
            translated_count += 1

        raw_images = latest.get("images") if isinstance(latest.get("images"), dict) else {}
        images_out: dict[str, Any] = {}
        icon_obj = _compact_image(raw_images.get("icon"))
        if icon_obj:
            images_out["icon"] = icon_obj
        cover_obj = _compact_image(raw_images.get("cover"))
        if cover_obj:
            images_out["cover"] = cover_obj
        shots_raw = raw_images.get("screenshots")
        if isinstance(shots_raw, list):
            shots_out = [s for s in (_compact_image(item) for item in shots_raw) if s]
            if shots_out:
                images_out["screenshots"] = shots_out

        contributes_out: list[dict[str, str]] = []
        for item in latest.get("contributes") or []:
            if isinstance(item, dict) and item.get("kind"):
                c_item: dict[str, str] = {"kind": str(item["kind"])}
                if item.get("name"):
                    c_item["name"] = str(item["name"])
                contributes_out.append(c_item)

        releases_summary = [
            {
                "version": str(r.get("version") or ""),
                "updatedAt": str(r.get("updatedAt") or ""),
                "minimumOrca": str(r.get("minimumOrca") or ""),
                "execution": str(r.get("execution") or ""),
            }
            for r in releases
            if isinstance(r, dict)
        ]

        plugin_record: dict[str, Any] = {
            "id": pid,
            "name": str(latest.get("name") or pid),
            "author": author,
            "repo": repo_url,
            "repoSlug": repo_slug,
            "version": str(latest.get("version") or ""),
            "description": desc,
            "descZh": desc_zh,
            "nativeZh": native_zh,
            "categories": categories,
            "execution": execution,
            "minimumOrca": str(latest.get("minimumOrca") or ""),
            "license": str(latest.get("license") or ""),
            "stars": stars_by_id.get(pid, 0),
            "firstSeen": str(ident.get("firstSeen") or latest.get("updatedAt") or ""),
            "updatedAt": str(latest.get("updatedAt") or ""),
            "releaseCount": len(releases_summary),
            "releases": releases_summary,
            "contributes": contributes_out,
            "images": images_out,
        }
        plugins_out.append(plugin_record)

    assets_bytes = _dir_size_bytes(assets_src_dir)
    upstream_assets_bytes = None
    imgs_map = image_map.get("images")
    if isinstance(imgs_map, dict):
        vals = [
            v.get("upstreamBytes")
            for v in imgs_map.values()
            if isinstance(v, dict) and isinstance(v.get("upstreamBytes"), int)
        ]
        if vals:
            upstream_assets_bytes = sum(vals)

    savings_pct = (
        round((1.0 - assets_bytes / upstream_assets_bytes) * 100.0, 1)
        if upstream_assets_bytes
        else None
    )

    built_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = {
        "meta": {
            "pluginCount": len(plugins_out),
            "releaseCount": total_releases,
            "translatedCount": translated_count,
            "assetsBytes": assets_bytes,
            "upstreamAssetsBytes": upstream_assets_bytes,
            "savingsPct": savings_pct,
            "syncedAt": str(image_map.get("syncedAt") or built_at),
            "upstreamCommit": str(image_map.get("upstreamCommit") or ""),
            "builtAt": built_at,
            "mirrorRepoUrl": MIRROR_REPO_URL,
            "mirrorGitUrl": MIRROR_GIT_URL,
            "upstreamRepoUrl": UPSTREAM_REPO_URL,
            "categories": dict(sorted(category_counts.items())),
            "executions": dict(sorted(execution_counts.items())),
        },
        "plugins": plugins_out,
    }

    # Recreate _site cleanly
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Copy static site files
    site_files_copied = 0
    if site_src_dir.is_dir():
        site_files_copied = _copy_tree_fast(site_src_dir, out_dir, hardlink=False)

    # Write compact catalog JSON
    data_dir = out_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    catalog_json_path = data_dir / "catalog.json"
    catalog_json_text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    catalog_json_path.write_text(catalog_json_text, encoding="utf-8")

    # Copy preview assets
    assets_copied = 0
    if assets_src_dir.is_dir():
        assets_copied = _copy_tree_fast(
            assets_src_dir, out_dir / "assets", hardlink=hardlink_assets
        )

    # Disable Jekyll processing on GitHub Pages
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    elapsed = time.monotonic() - t0
    json_bytes = catalog_json_path.stat().st_size
    stats = {
        "plugins": len(plugins_out),
        "releases": total_releases,
        "translated": translated_count,
        "siteFiles": site_files_copied,
        "assetFiles": assets_copied,
        "catalogJsonBytes": json_bytes,
        "assetsBytes": assets_bytes,
        "elapsedSec": round(elapsed, 2),
    }
    print(
        f"[build_site] Built {out_dir} in {stats['elapsedSec']:.2f}s | "
        f"{stats['plugins']} plugins ({stats['translated']} zh) | "
        f"data/catalog.json: {json_bytes / 1024:.1f} KiB | "
        f"site files: {site_files_copied} | assets: {assets_copied}"
    )
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Build static GitHub Pages showcase site.")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root path",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Output directory (default: <repo-root>/_site)",
    )
    parser.add_argument(
        "--hardlink-assets",
        action="store_true",
        help="Hardlink assets instead of copying (faster on same filesystem)",
    )
    args = parser.parse_args()
    out_dir = args.out_dir if args.out_dir is not None else (args.repo_root / "_site")
    build_site(args.repo_root, out_dir, hardlink_assets=args.hardlink_assets)
    return 0


if __name__ == "__main__":
    sys.exit(main())
