#!/usr/bin/env python3
"""Incremental sync & WebP transcoding pipeline for orca-community-plugins-lite.

Fetches only metadata from stablyai/orca-community-plugins (git sparse checkout
excluding assets/), reuses cached WebP assets when upstream path + sha256 +
kind constraints have not changed, downloads & transcodes new/changed images
concurrently to Orca Catalog v2 compliant WebP, rewrites orca-catalog.json,
cleans orphan assets, and optionally runs full verification.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import io
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from verify import ALLOWED_FORMATS, KIND_RULES, iter_catalog_image_refs, sha256_file, verify_repo

DEFAULT_UPSTREAM_REPO = "https://github.com/stablyai/orca-community-plugins.git"
DEFAULT_UPSTREAM_RAW_BASE = "https://raw.githubusercontent.com/stablyai/orca-community-plugins"
DEFAULT_UPSTREAM_BRANCH = "main"

METADATA_FILES = (
    "releases.lock.json",
    "status.json",
    "identities.json",
    "directory.json",
    "kill-list.json",
)

KIND_TARGET_MAX_W = {
    "icon": 192,
    "cover": 1024,
    "screenshots": 1280,
}

KIND_QUALITY = {
    "icon": 70,
    "cover": 65,
    "screenshots": 62,
}

KIND_SOFT_MAX_BYTES = {
    "icon": 24 * 1024,
    "cover": 96 * 1024,
    "screenshots": 128 * 1024,
}

KIND_SOFT_MIN_QUALITY = {
    "icon": 50,
    "cover": 44,
    "screenshots": 42,
}

PROFILE_VERSION = 2
WEBP_METHOD = 6
SOFT_QUALITY_STEP = 7
CACHE_SCHEMA_VERSION = 2
QUALITY_LADDER = (75, 65, 55, 45, 35, 25, 18, 12)
EXT_BY_FORMAT = {"WEBP": "webp", "PNG": "png", "JPEG": "jpg"}


def build_compression_profile(quality_override: int | None = None) -> dict[str, Any]:
    """Return canonical compression configuration dict used for cache fingerprinting."""
    return {
        "profileVersion": PROFILE_VERSION,
        "webpMethod": WEBP_METHOD,
        "targetMaxW": dict(KIND_TARGET_MAX_W),
        "quality": (
            {k: quality_override for k in KIND_QUALITY}
            if quality_override is not None
            else dict(KIND_QUALITY)
        ),
        "softMaxBytes": dict(KIND_SOFT_MAX_BYTES),
        "softMinQuality": dict(KIND_SOFT_MIN_QUALITY),
        "softQualityStep": SOFT_QUALITY_STEP,
    }


def compute_preset_hash(profile: dict[str, Any]) -> str:
    canonical = json.dumps(profile, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()[:16]


@dataclass(frozen=True)
class ImageConstraint:
    kinds: tuple[str, ...]
    min_w: int
    min_h: int
    max_bytes: int
    target_max_w: int
    initial_quality: int
    soft_max_bytes: int
    soft_min_quality: int
    webp_method: int
    square: bool

    @property
    def signature(self) -> str:
        return (
            f"pv{PROFILE_VERSION}:"
            f"sq={int(self.square)}:"
            f"min={self.min_w}x{self.min_h}:"
            f"maxb={self.max_bytes}:"
            f"tw={self.target_max_w}:"
            f"q={self.initial_quality}:"
            f"sb={self.soft_max_bytes}:"
            f"sqmin={self.soft_min_quality}:"
            f"m={self.webp_method}"
        )


def compute_constraint(kinds: set[str], quality_override: int | None = None) -> ImageConstraint:
    sorted_kinds = tuple(sorted(kinds))
    square = any(KIND_RULES[k]["square"] for k in sorted_kinds)
    min_w = max(KIND_RULES[k]["min_w"] for k in sorted_kinds)
    min_h = max(KIND_RULES[k]["min_h"] for k in sorted_kinds)
    if square:
        side = max(min_w, min_h)
        min_w = side
        min_h = side
    max_bytes = min(KIND_RULES[k]["max_bytes"] for k in sorted_kinds)
    target_max_w = max(KIND_TARGET_MAX_W[k] for k in sorted_kinds)
    initial_quality = (
        quality_override
        if quality_override is not None
        else min(KIND_QUALITY[k] for k in sorted_kinds)
    )
    soft_max_bytes = min(max_bytes, max(KIND_SOFT_MAX_BYTES[k] for k in sorted_kinds))
    soft_min_quality = min(initial_quality, min(KIND_SOFT_MIN_QUALITY[k] for k in sorted_kinds))
    return ImageConstraint(
        kinds=sorted_kinds,
        min_w=min_w,
        min_h=min_h,
        max_bytes=max_bytes,
        target_max_w=target_max_w,
        initial_quality=initial_quality,
        soft_max_bytes=soft_max_bytes,
        soft_min_quality=soft_min_quality,
        webp_method=WEBP_METHOD,
        square=square,
    )


def run_cmd(cmd: list[str], cwd: Path | None = None) -> str:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return proc.stdout.strip()


def sparse_clone_upstream(repo_url: str, branch: str, dest: Path) -> str:
    """Clone upstream metadata only (excluding assets/) and return HEAD commit SHA."""
    run_cmd(
        [
            "git",
            "clone",
            "--depth=1",
            "--filter=blob:none",
            "--sparse",
            "--branch",
            branch,
            repo_url,
            str(dest),
        ]
    )
    run_cmd(["git", "sparse-checkout", "set", "--no-cone", "/*", "!/assets/"], cwd=dest)
    return run_cmd(["git", "rev-parse", "HEAD"], cwd=dest)


def download_bytes(
    raw_base: str,
    commit: str,
    upstream_path: str,
    expected_sha256: str,
    max_retries: int = 5,
    timeout: int = 30,
) -> tuple[bytes, bool]:
    """Download raw image bytes from GitHub raw CDN with retry & SHA-256 check.

    Returns (data, sha_matched).
    """
    encoded_path = urllib.parse.quote(upstream_path, safe="/")
    url = f"{raw_base.rstrip('/')}/{commit}/{encoded_path}"
    last_err: Exception | None = None
    sha_mismatch_retried = False

    for attempt in range(1, max_retries + 1):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "orca-community-plugins-lite-sync/1.0"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            actual_sha = hashlib.sha256(data).hexdigest()
            if actual_sha == expected_sha256:
                return data, True
            if not sha_mismatch_retried and attempt < max_retries:
                sha_mismatch_retried = True
                time.sleep(0.5 * attempt)
                continue
            return data, False
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code in (429, 500, 502, 503, 504) and attempt < max_retries:
                delay = min(30.0, (2 ** (attempt - 1)) + random.uniform(0.1, 0.8))
                time.sleep(delay)
                continue
            raise RuntimeError(f"HTTP {exc.code} downloading {url}") from exc
        except Exception as exc:
            last_err = exc
            if attempt < max_retries:
                delay = min(20.0, (1.5 ** attempt) + random.uniform(0.1, 0.6))
                time.sleep(delay)
                continue
            raise RuntimeError(f"Failed downloading {url}: {exc}") from exc

    raise RuntimeError(f"Exhausted retries for {url}: {last_err}")


def normalize_mode(im: Image.Image) -> Image.Image:
    """Return RGBA only if transparency is actually used; otherwise RGB."""
    if im.mode in ("RGBA", "LA", "PA"):
        rgba = im.convert("RGBA")
        min_alpha, _max_alpha = rgba.getchannel("A").getextrema()
        if min_alpha == 255:
            return rgba.convert("RGB")
        return rgba
    if im.mode == "P" and "transparency" in im.info:
        rgba = im.convert("RGBA")
        min_alpha, _max_alpha = rgba.getchannel("A").getextrema()
        if min_alpha == 255:
            return rgba.convert("RGB")
        return rgba
    if im.mode != "RGB":
        return im.convert("RGB")
    return im


def compute_target_size(
    orig_w: int,
    orig_h: int,
    constraint: ImageConstraint,
) -> tuple[int, int]:
    """Compute target (w, h) respecting aspect ratio and all catalog v2 bounds."""
    if constraint.square:
        target_side = max(constraint.min_w, min(max(orig_w, orig_h), max(constraint.target_max_w, constraint.min_w)))
        return target_side, target_side

    # Defensively upscale only if an upstream image were ever below minimums.
    if orig_w < constraint.min_w or orig_h < constraint.min_h:
        scale = max(constraint.min_w / orig_w, constraint.min_h / orig_h)
        return (
            max(constraint.min_w, math.ceil(orig_w * scale)),
            max(constraint.min_h, math.ceil(orig_h * scale)),
        )

    if orig_w <= constraint.target_max_w:
        return orig_w, orig_h

    desired_scale = constraint.target_max_w / orig_w
    min_scale = max(constraint.min_w / orig_w, constraint.min_h / orig_h)
    if min_scale >= 1.0:
        return orig_w, orig_h

    if desired_scale >= min_scale:
        new_w = max(constraint.min_w, min(orig_w, constraint.target_max_w))
        new_h = min(orig_h, max(constraint.min_h, round(orig_h * new_w / orig_w)))
        return new_w, new_h

    scale = min_scale
    new_w = min(orig_w, max(constraint.min_w, math.ceil(orig_w * scale)))
    new_h = min(orig_h, max(constraint.min_h, math.ceil(orig_h * scale)))
    return new_w, new_h


def resize_to_constraint(im: Image.Image, target_w: int, target_h: int, square: bool) -> Image.Image:
    orig_w, orig_h = im.size
    if (orig_w, orig_h) == (target_w, target_h):
        return im
    if square and orig_w != orig_h:
        # Fit inside square canvas without distorting aspect ratio
        scale = min(target_w / orig_w, target_h / orig_h)
        fit_w = max(1, round(orig_w * scale))
        fit_h = max(1, round(orig_h * scale))
        resized = im.resize((fit_w, fit_h), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
        canvas.paste(resized, ((target_w - fit_w) // 2, (target_h - fit_h) // 2))
        return normalize_mode(canvas)
    return im.resize((target_w, target_h), Image.Resampling.LANCZOS)


def encode_webp(
    im: Image.Image,
    quality: int,
    lossless: bool = False,
    method: int = WEBP_METHOD,
) -> bytes:
    buf = io.BytesIO()
    if lossless:
        im.save(buf, format="WEBP", lossless=True, quality=75, method=method)
    else:
        im.save(buf, format="WEBP", quality=quality, method=method)
    return buf.getvalue()


def transcode_image(
    raw_bytes: bytes,
    constraint: ImageConstraint,
    initial_quality: int | None = None,
) -> tuple[bytes, str, int, int]:
    """Transcode raw image bytes to a compliant static WebP (or optimal fallback).

    Returns (out_bytes, ext, width, height).
    """
    with Image.open(io.BytesIO(raw_bytes)) as src:
        orig_fmt = (src.format or "").upper()
        n_frames = getattr(src, "n_frames", 1)
        orig_animated = bool(getattr(src, "is_animated", False)) or n_frames > 1
        if n_frames > 1:
            src.seek(0)
        im = src.copy()

    # Apply EXIF orientation only if it keeps image valid under constraints
    try:
        transposed = ImageOps.exif_transpose(im)
        if transposed is not None and transposed.size != im.size:
            tw, th = transposed.size
            if tw >= constraint.min_w and th >= constraint.min_h and (not constraint.square or tw == th):
                im = transposed
    except Exception:
        pass

    orig_w, orig_h = im.size
    orig_compliant = (
        orig_fmt in ALLOWED_FORMATS
        and not orig_animated
        and len(raw_bytes) <= constraint.max_bytes
        and orig_w >= constraint.min_w
        and orig_h >= constraint.min_h
        and (not constraint.square or orig_w == orig_h)
    )

    im = normalize_mode(im)
    target_w, target_h = compute_target_size(orig_w, orig_h, constraint)
    im = resize_to_constraint(im, target_w, target_h, constraint.square)

    start_q = constraint.initial_quality if initial_quality is None else initial_quality
    soft_min_q = min(start_q, constraint.soft_min_quality)
    method = constraint.webp_method

    # Build adaptive quality ladder:
    # 1. Start at per-kind initial quality; if above soft_max_bytes, step down gently to soft_min_q.
    # 2. If still above hard max_bytes, continue down QUALITY_LADDER.
    soft_qualities = [start_q]
    q_cur = start_q - SOFT_QUALITY_STEP
    while q_cur > soft_min_q:
        soft_qualities.append(q_cur)
        q_cur -= SOFT_QUALITY_STEP
    if soft_min_q < soft_qualities[-1]:
        soft_qualities.append(soft_min_q)

    hard_qualities = [q for q in QUALITY_LADDER if q < soft_qualities[-1]]

    best_bytes: bytes | None = None
    best_w, best_h = im.size

    for q in soft_qualities:
        candidate = encode_webp(im, quality=q, method=method)
        if best_bytes is None or len(candidate) < len(best_bytes):
            best_bytes = candidate
        if len(best_bytes) <= constraint.soft_max_bytes:
            break

    if best_bytes is None or len(best_bytes) > constraint.max_bytes:
        for q in hard_qualities:
            candidate = encode_webp(im, quality=q, method=method)
            if best_bytes is None or len(candidate) < len(best_bytes):
                best_bytes = candidate
            if len(best_bytes) <= constraint.max_bytes:
                break

    # Extreme fallback: if even lowest quality exceeds max_bytes, downscale further while staying >= min_w/min_h
    if best_bytes is None or len(best_bytes) > constraint.max_bytes:
        cur_w, cur_h = im.size
        for factor in (0.9, 0.8, 0.7, 0.6, 0.5):
            if constraint.square:
                nw = nh = max(constraint.min_w, int(cur_w * factor))
            else:
                min_s = max(constraint.min_w / cur_w, constraint.min_h / cur_h)
                s = max(factor, min_s)
                nw = max(constraint.min_w, math.ceil(cur_w * s))
                nh = max(constraint.min_h, math.ceil(cur_h * s))
            if (nw, nh) == (best_w, best_h):
                continue
            shrunk = im.resize((nw, nh), Image.Resampling.LANCZOS)
            for q in (55, 40, 25, 15, 10):
                candidate = encode_webp(shrunk, quality=q, method=method)
                if len(candidate) <= constraint.max_bytes:
                    best_bytes = candidate
                    best_w, best_h = nw, nh
                    break
            if len(best_bytes) <= constraint.max_bytes:
                break

    assert best_bytes is not None

    # If the encoded WebP ended up larger than a compliant original at the same target dimensions
    # (common when upstream already shipped a tightly compressed WebP or tiny crisp icon),
    # prefer reusing the compliant original static WebP, or try lossless WebP for
    # small graphics, and only fall back to non-WebP original if strictly smaller.
    same_dims = (orig_w, orig_h) == (best_w, best_h)
    if orig_compliant and orig_fmt == "WEBP" and same_dims and len(raw_bytes) <= len(best_bytes):
        return raw_bytes, "webp", orig_w, orig_h

    if len(best_bytes) > len(raw_bytes) and constraint.square:
        lossless_bytes = encode_webp(im, quality=75, lossless=True, method=method)
        if len(lossless_bytes) < len(best_bytes) and len(lossless_bytes) <= constraint.max_bytes:
            best_bytes = lossless_bytes

    if orig_compliant and same_dims and len(raw_bytes) < int(len(best_bytes) * 0.90):
        return raw_bytes, EXT_BY_FORMAT[orig_fmt], orig_w, orig_h

    if len(best_bytes) > constraint.max_bytes:
        raise RuntimeError(
            f"Encoded image {best_w}x{best_h} still {len(best_bytes)} bytes > max {constraint.max_bytes}"
        )

    return best_bytes, "webp", best_w, best_h


def _transcode_worker(args: tuple[str, bytes, ImageConstraint]) -> tuple[str, bytes, str, int, int]:
    upstream_path, raw_bytes, constraint = args
    out_bytes, ext, w, h = transcode_image(raw_bytes, constraint)
    return upstream_path, out_bytes, ext, w, h


def load_cache(cache_path: Path) -> dict[str, Any]:
    if not cache_path.is_file():
        return {"version": CACHE_SCHEMA_VERSION, "images": {}}
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("images"), dict):
            return data
    except Exception as exc:
        print(f"[warn] Could not read cache {cache_path}: {exc}", file=sys.stderr)
    return {"version": CACHE_SCHEMA_VERSION, "images": {}}


def atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def is_cache_hit(
    repo_root: Path,
    entry: dict[str, Any] | None,
    upstream_sha256: str,
    constraint: ImageConstraint,
    profile_version: int,
    preset_hash: str,
) -> bool:
    if not isinstance(entry, dict):
        return False
    if entry.get("upstreamSha256") != upstream_sha256:
        return False
    if entry.get("profileVersion") != profile_version:
        return False
    if entry.get("presetHash") != preset_hash:
        return False
    if entry.get("constraintSig") != constraint.signature:
        return False
    rel_path = entry.get("path")
    expected_sha = entry.get("sha256")
    w = entry.get("width")
    h = entry.get("height")
    if not (isinstance(rel_path, str) and isinstance(expected_sha, str) and isinstance(w, int) and isinstance(h, int)):
        return False
    if w < constraint.min_w or h < constraint.min_h:
        return False
    if constraint.square and w != h:
        return False
    full_path = repo_root / rel_path
    if not full_path.is_file():
        return False
    fsize = full_path.stat().st_size
    if fsize > constraint.max_bytes:
        return False
    if sha256_file(full_path) != expected_sha:
        return False
    return True


def write_output_asset(
    repo_root: Path,
    upstream_path: str,
    out_bytes: bytes,
    ext: str,
) -> tuple[str, str]:
    """Write output asset under assets/<plugin-id>/<sha256[:16]>.<ext>.

    Returns (rel_path, full_sha256).
    """
    full_sha = hashlib.sha256(out_bytes).hexdigest()
    plugin_dir = Path(upstream_path).parent.as_posix()  # e.g. assets/<plugin-id>
    rel_path = f"{plugin_dir}/{full_sha[:16]}.{ext}"
    abs_path = repo_root / rel_path
    abs_path.parent.mkdir(parents=True, exist_ok=True)

    # Guard against hypothetical 64-bit prefix collision with different content
    if abs_path.is_file() and sha256_file(abs_path) != full_sha:
        rel_path = f"{plugin_dir}/{full_sha}.{ext}"
        abs_path = repo_root / rel_path

    if not abs_path.is_file():
        tmp_path = abs_path.with_suffix(abs_path.suffix + f".{os.getpid()}.tmp")
        tmp_path.write_bytes(out_bytes)
        os.replace(tmp_path, abs_path)

    return rel_path, full_sha


def cleanup_orphans(repo_root: Path, active_paths: set[str]) -> int:
    assets_dir = repo_root / "assets"
    removed = 0
    if not assets_dir.is_dir():
        return 0

    for root, _dirs, files in os.walk(assets_dir, topdown=False):
        root_path = Path(root)
        for fname in files:
            full = root_path / fname
            rel = full.relative_to(repo_root).as_posix()
            if rel not in active_paths:
                full.unlink()
                removed += 1
        # Remove empty directories (except assets/ itself)
        if root_path != assets_dir:
            try:
                if not any(root_path.iterdir()):
                    root_path.rmdir()
            except OSError:
                pass
    return removed


def sync_repository(args: argparse.Namespace) -> int:
    repo_root = args.repo_root.resolve()
    cache_path = repo_root / ".sync-cache" / "image-map.json"
    t_start = time.time()

    tmp_ctx = None
    if args.upstream_dir:
        upstream_dir = args.upstream_dir.resolve()
        upstream_commit = run_cmd(["git", "rev-parse", "HEAD"], cwd=upstream_dir)
    else:
        tmp_ctx = tempfile.TemporaryDirectory(prefix="orca-upstream-")
        upstream_dir = Path(tmp_ctx.name)
        print(f"[sync] Sparse-cloning metadata from {args.upstream_repo} ({args.upstream_branch})...")
        upstream_commit = sparse_clone_upstream(args.upstream_repo, args.upstream_branch, upstream_dir)

    try:
        print(f"[sync] Upstream HEAD: {upstream_commit}")
        upstream_catalog_path = upstream_dir / "orca-catalog.json"
        catalog = json.loads(upstream_catalog_path.read_text(encoding="utf-8"))

        # Collect unique upstream images & aggregate constraints across all kinds
        upstream_kinds: dict[str, set[str]] = defaultdict(set)
        upstream_shas: dict[str, str] = {}
        total_refs = 0

        for ctx, kind, img in iter_catalog_image_refs(catalog):
            total_refs += 1
            up_path = img["path"]
            up_sha = img["sha256"]
            upstream_kinds[up_path].add(kind)
            if up_path in upstream_shas and upstream_shas[up_path] != up_sha:
                print(
                    f"[warn] Conflicting upstream sha256 for {up_path} at {ctx}: "
                    f"{upstream_shas[up_path]} vs {up_sha}",
                    file=sys.stderr,
                )
            upstream_shas[up_path] = up_sha

        unique_paths = sorted(upstream_kinds.keys())
        profile = build_compression_profile(quality_override=args.quality)
        preset_hash = compute_preset_hash(profile)
        constraints = {
            p: compute_constraint(upstream_kinds[p], quality_override=args.quality)
            for p in unique_paths
        }
        print(
            f"[sync] Catalog: {len(catalog.get('plugins', []))} plugins, "
            f"{total_refs} image refs, {len(unique_paths)} unique images"
        )
        print(
            f"[sync] Compression profile: version={PROFILE_VERSION}, presetHash={preset_hash}, "
            f"method={WEBP_METHOD}, targetMaxW={profile['targetMaxW']}, quality={profile['quality']}"
        )

        # Load cache & partition into hits vs misses
        cache_data = load_cache(cache_path)
        prev_preset_hash = cache_data.get("presetHash")
        if prev_preset_hash != preset_hash and cache_data.get("images"):
            print(
                f"[sync] Profile changed ({prev_preset_hash} -> {preset_hash}): "
                f"re-fetching originals from upstream to avoid double lossy compression."
            )
        cached_images: dict[str, dict[str, Any]] = cache_data.get("images", {})
        new_cache_images: dict[str, dict[str, Any]] = {}
        to_process: list[str] = []

        for up_path in unique_paths:
            entry = cached_images.get(up_path)
            if not args.force and is_cache_hit(
                repo_root,
                entry,
                upstream_shas[up_path],
                constraints[up_path],
                PROFILE_VERSION,
                preset_hash,
            ):
                # Refresh kinds list in case of metadata formatting
                updated = dict(entry)
                updated["kinds"] = list(constraints[up_path].kinds)
                new_cache_images[up_path] = updated
            else:
                to_process.append(up_path)

        print(
            f"[sync] Incremental check: {len(new_cache_images)} cached hits, "
            f"{len(to_process)} images to fetch & transcode"
        )

        # Download & transcode misses concurrently (bounded in-flight pipeline)
        if to_process:
            total_in_bytes = 0
            total_out_bytes = 0
            sha_mismatches = 0
            processed = 0
            lock = threading.Lock()
            t_proc = time.time()

            dl_workers = max(1, args.download_workers)
            cpu_workers = max(1, args.workers)
            batch_size = max(dl_workers * 4, 64)

            with (
                concurrent.futures.ThreadPoolExecutor(max_workers=dl_workers) as dl_pool,
                concurrent.futures.ProcessPoolExecutor(max_workers=cpu_workers) as cpu_pool,
            ):
                for start_idx in range(0, len(to_process), batch_size):
                    batch = to_process[start_idx : start_idx + batch_size]

                    # Download batch in parallel
                    dl_futures = {
                        dl_pool.submit(
                            download_bytes,
                            args.upstream_raw_base,
                            upstream_commit,
                            up_path,
                            upstream_shas[up_path],
                        ): up_path
                        for up_path in batch
                    }

                    # As downloads finish, immediately enqueue transcoding onto CPU pool
                    cpu_futures: dict[concurrent.futures.Future, tuple[str, int]] = {}
                    for dl_fut in concurrent.futures.as_completed(dl_futures):
                        up_path = dl_futures[dl_fut]
                        raw_bytes, sha_ok = dl_fut.result()
                        if not sha_ok:
                            sha_mismatches += 1
                            print(
                                f"[warn] Upstream SHA-256 mismatch on download for {up_path} "
                                f"(expected {upstream_shas[up_path]}, got {hashlib.sha256(raw_bytes).hexdigest()})",
                                file=sys.stderr,
                            )
                        cf = cpu_pool.submit(
                            _transcode_worker,
                            (up_path, raw_bytes, constraints[up_path]),
                        )
                        cpu_futures[cf] = (up_path, len(raw_bytes))

                    for cf in concurrent.futures.as_completed(cpu_futures):
                        up_path, raw_len = cpu_futures[cf]
                        _p, out_bytes, ext, w, h = cf.result()
                        rel_path, out_sha = write_output_asset(repo_root, up_path, out_bytes, ext)

                        with lock:
                            total_in_bytes += raw_len
                            total_out_bytes += len(out_bytes)
                            processed += 1
                            new_cache_images[up_path] = {
                                "upstreamSha256": upstream_shas[up_path],
                                "upstreamBytes": raw_len,
                                "path": rel_path,
                                "sha256": out_sha,
                                "width": w,
                                "height": h,
                                "bytes": len(out_bytes),
                                "kinds": list(constraints[up_path].kinds),
                                "profileVersion": PROFILE_VERSION,
                                "presetHash": preset_hash,
                                "constraintSig": constraints[up_path].signature,
                            }

                    # Periodic checkpoint & progress log after each batch
                    elapsed = time.time() - t_proc
                    rate = processed / elapsed if elapsed > 0 else 0.0
                    eta = (len(to_process) - processed) / rate if rate > 0 else 0.0
                    ratio_pct = (100.0 * total_out_bytes / total_in_bytes) if total_in_bytes else 0.0
                    print(
                        f"[sync] Progress: {processed}/{len(to_process)} "
                        f"({total_in_bytes / (1024*1024):.1f} MiB -> {total_out_bytes / (1024*1024):.1f} MiB, "
                        f"{ratio_pct:.1f}%) | {rate:.1f} img/s | ETA {eta:.0f}s",
                        flush=True,
                    )
                    # Checkpoint cache so interrupted runs resume incrementally
                    checkpoint_payload = {
                        "version": CACHE_SCHEMA_VERSION,
                        "profileVersion": PROFILE_VERSION,
                        "presetHash": preset_hash,
                        "compressionProfile": profile,
                        "upstreamRepo": args.upstream_repo,
                        "upstreamCommit": upstream_commit,
                        "syncedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "images": dict(sorted(new_cache_images.items())),
                    }
                    atomic_write_json(cache_path, checkpoint_payload)

            if sha_mismatches:
                print(f"[warn] Total upstream SHA mismatches encountered: {sha_mismatches}", file=sys.stderr)

        # Rewrite orca-catalog.json with compressed image metadata
        for _ctx, _kind, img in iter_catalog_image_refs(catalog):
            up_path = img["path"]
            mapped = new_cache_images[up_path]
            img["path"] = mapped["path"]
            img["sha256"] = mapped["sha256"]
            img["width"] = mapped["width"]
            img["height"] = mapped["height"]

        catalog_changed = False
        new_catalog_text = json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
        local_catalog_path = repo_root / "orca-catalog.json"
        if not local_catalog_path.is_file() or local_catalog_path.read_text(encoding="utf-8") != new_catalog_text:
            catalog_changed = True
            atomic_write_json(local_catalog_path, catalog)

        # Sync non-image upstream root JSON files verbatim
        meta_changed = False
        for fname in METADATA_FILES:
            src_file = upstream_dir / fname
            dst_file = repo_root / fname
            if src_file.is_file():
                src_bytes = src_file.read_bytes()
                if not dst_file.is_file() or dst_file.read_bytes() != src_bytes:
                    meta_changed = True
                    shutil.copy2(src_file, dst_file)

        # Clean up orphaned files & empty dirs under assets/
        active_output_paths = {v["path"] for v in new_cache_images.values()}
        removed_orphans = cleanup_orphans(repo_root, active_output_paths)

        # Save final pruned image-map cache (only bump syncedAt if anything changed)
        sorted_images = dict(sorted(new_cache_images.items()))
        anything_changed = (
            bool(to_process)
            or removed_orphans > 0
            or catalog_changed
            or meta_changed
            or cache_data.get("version") != CACHE_SCHEMA_VERSION
            or cache_data.get("profileVersion") != PROFILE_VERSION
            or cache_data.get("presetHash") != preset_hash
            or cache_data.get("upstreamCommit") != upstream_commit
            or cache_data.get("images") != sorted_images
        )
        synced_at = (
            datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if anything_changed or not cache_data.get("syncedAt")
            else cache_data["syncedAt"]
        )
        final_cache = {
            "version": CACHE_SCHEMA_VERSION,
            "profileVersion": PROFILE_VERSION,
            "presetHash": preset_hash,
            "compressionProfile": profile,
            "upstreamRepo": args.upstream_repo,
            "upstreamCommit": upstream_commit,
            "syncedAt": synced_at,
            "images": sorted_images,
        }
        if anything_changed or not cache_path.is_file():
            atomic_write_json(cache_path, final_cache)

        print(
            f"[sync] Finished sync in {time.time() - t_start:.1f}s "
            f"(changed={anything_changed}, removed {removed_orphans} orphan asset files)."
        )

        if args.verify:
            ok, _stats = verify_repo(repo_root, upstream_catalog_path=upstream_catalog_path)
            return 0 if ok else 1
        return 0
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Incremental sync & WebP compressor for orca-community-plugins-lite."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=SCRIPT_DIR.parent,
        help="Path to the lite mirror repository root",
    )
    parser.add_argument(
        "--upstream-repo",
        default=DEFAULT_UPSTREAM_REPO,
        help="Upstream git repository URL",
    )
    parser.add_argument(
        "--upstream-raw-base",
        default=DEFAULT_UPSTREAM_RAW_BASE,
        help="Base URL for raw file downloads",
    )
    parser.add_argument(
        "--upstream-branch",
        default=DEFAULT_UPSTREAM_BRANCH,
        help="Upstream branch to track",
    )
    parser.add_argument(
        "--upstream-dir",
        type=Path,
        default=None,
        help="Use an existing sparse-cloned upstream directory instead of cloning",
    )
    parser.add_argument(
        "--quality",
        type=int,
        default=None,
        help="Optional initial WebP quality override for all kinds (default: per-kind profile)",
    )
    parser.add_argument(
        "--download-workers",
        type=int,
        default=16,
        help="Concurrent image download threads (default: 16)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=min(8, os.cpu_count() or 4),
        help="Concurrent CPU transcoding processes",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Ignore cache and re-download/re-transcode all images",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Run full Orca Catalog v2 verification after syncing",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Skip syncing and only run verification on the local repository",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.verify_only:
        ok, _stats = verify_repo(args.repo_root.resolve())
        return 0 if ok else 1
    return sync_repository(args)


if __name__ == "__main__":
    sys.exit(main())
