#!/usr/bin/env python3
"""Incrementally translate Orca plugin descriptions to Simplified Chinese (zh-CN).

Reads `orca-catalog.json`, checks `.sync-cache/translations-zh.json` keyed by
plugin ID + SHA-256 hash of the source description, and translates only new or
changed non-Chinese descriptions using free keyless endpoints with automatic
batching, retry/backoff, and multi-provider fallback:

  1. clients5.google.com/translate_a/t (batch POST)
  2. translate.googleapis.com/translate_a/single (single GET fallback)
  3. api.mymemory.translated.net/get (single GET fallback)

Failures on individual items are logged and skipped without aborting the run so
CI syncs and site builds never break; missing entries are retried on the next run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CACHE_VERSION = 1
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

RE_CJK = re.compile(r"[\u4e00-\u9fff]")
RE_KANA = re.compile(r"[\u3040-\u30ff]")
RE_HANGUL = re.compile(r"[\uac00-\ud7af]")
RE_LATIN = re.compile(r"[A-Za-z]")


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def is_predominantly_chinese(text: str) -> bool:
    """Return True if text is already written in (or includes full) Chinese."""
    if not text or not text.strip():
        return True
    kana = len(RE_KANA.findall(text))
    hangul = len(RE_HANGUL.findall(text))
    if kana >= 3 or hangul >= 3:
        return False
    cjk = len(RE_CJK.findall(text))
    latin = len(RE_LATIN.findall(text))
    if cjk >= 15:
        return True
    if cjk >= 6 and cjk * 2 >= latin:
        return True
    return False


def normalize_translation(text: str) -> str:
    cleaned = re.sub(r"[ \t]+", " ", text).strip()
    return cleaned


def _http_request(
    url: str,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 15.0,
) -> str:
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def translate_batch_clients5(texts: list[str], timeout: float = 18.0) -> list[tuple[str, str]]:
    """Batch translate via clients5.google.com. Returns list of (translated, src_lang)."""
    url = "https://clients5.google.com/translate_a/t?client=dict-chrome-ex&sl=auto&tl=zh-CN"
    body = urllib.parse.urlencode([("q", t) for t in texts]).encode("utf-8")
    raw = _http_request(
        url,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded;charset=utf-8"},
        timeout=timeout,
    )
    parsed = json.loads(raw)
    if not isinstance(parsed, list):
        raise ValueError(f"Unexpected clients5 response type: {type(parsed).__name__}")

    # Single-item query sometimes returns ["translated", "en"] or [["translated", "en"]]
    if len(texts) == 1:
        if len(parsed) >= 1 and isinstance(parsed[0], str):
            src = parsed[1] if len(parsed) > 1 and isinstance(parsed[1], str) else "auto"
            return [(normalize_translation(parsed[0]), src)]
        if len(parsed) == 1 and isinstance(parsed[0], list) and parsed[0]:
            tr = parsed[0][0]
            src = parsed[0][1] if len(parsed[0]) > 1 and isinstance(parsed[0][1], str) else "auto"
            if isinstance(tr, str):
                return [(normalize_translation(tr), src)]
        raise ValueError(f"Unexpected clients5 single response: {parsed!r}")

    if len(parsed) != len(texts):
        raise ValueError(f"clients5 batch length mismatch: sent {len(texts)}, got {len(parsed)}")

    results: list[tuple[str, str]] = []
    for item in parsed:
        if isinstance(item, list) and item and isinstance(item[0], str):
            src = item[1] if len(item) > 1 and isinstance(item[1], str) else "auto"
            results.append((normalize_translation(item[0]), src))
        elif isinstance(item, str):
            results.append((normalize_translation(item), "auto"))
        else:
            raise ValueError(f"Unexpected clients5 item: {item!r}")
    return results


def translate_single_gtx(text: str, timeout: float = 15.0) -> tuple[str, str]:
    """Single translation via translate.googleapis.com gtx endpoint."""
    url = (
        "https://translate.googleapis.com/translate_a/single"
        "?client=gtx&sl=auto&tl=zh-CN&dt=t&q=" + urllib.parse.quote(text)
    )
    raw = _http_request(url, timeout=timeout)
    parsed = json.loads(raw)
    if not isinstance(parsed, list) or not parsed or not isinstance(parsed[0], list):
        raise ValueError("Unexpected gtx response")
    parts = [seg[0] for seg in parsed[0] if isinstance(seg, list) and seg and isinstance(seg[0], str)]
    src = parsed[2] if len(parsed) > 2 and isinstance(parsed[2], str) else "auto"
    translated = normalize_translation("".join(parts))
    if not translated:
        raise ValueError("Empty gtx translation")
    return translated, src


def translate_single_mymemory(text: str, timeout: float = 15.0) -> tuple[str, str]:
    """Single translation fallback via MyMemory free API."""
    if len(text) > 490:
        raise ValueError("Text exceeds MyMemory 500-char limit")
    url = (
        "https://api.mymemory.translated.net/get?q="
        + urllib.parse.quote(text)
        + "&langpair=en|zh-CN"
    )
    raw = _http_request(url, timeout=timeout)
    parsed = json.loads(raw)
    status = parsed.get("responseStatus")
    if status != 200:
        raise ValueError(f"MyMemory status={status}: {parsed.get('responseDetails')}")
    translated = normalize_translation((parsed.get("responseData") or {}).get("translatedText") or "")
    if not translated or "MYMEMORY WARNING" in translated.upper():
        raise ValueError("MyMemory returned warning or empty text")
    return translated, "en"


def translate_single_with_fallbacks(text: str, retries: int = 2) -> tuple[str, str, str] | None:
    """Try single-item translation across providers with backoff. Returns (zh, src, provider) or None."""
    providers = [
        ("google-clients5", lambda t: translate_batch_clients5([t])[0]),
        ("google-gtx", translate_single_gtx),
        ("mymemory", translate_single_mymemory),
    ]
    for pname, fn in providers:
        for attempt in range(retries):
            try:
                zh, src = fn(text)
                if zh:
                    return zh, src, pname
            except urllib.error.HTTPError as exc:
                if exc.code in (429, 403):
                    time.sleep(1.5 * (attempt + 1) + random.uniform(0.1, 0.5))
                    if attempt == retries - 1:
                        break
                else:
                    time.sleep(0.5 * (attempt + 1))
            except Exception:
                time.sleep(0.5 * (attempt + 1))
    return None


def load_cache(cache_path: Path) -> dict[str, Any]:
    if not cache_path.is_file():
        return {"version": CACHE_VERSION, "targetLang": "zh-CN", "updatedAt": "", "entries": {}}
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("entries"), dict):
            return data
    except Exception as exc:
        print(f"[warn] Failed to read cache {cache_path}: {exc}", file=sys.stderr)
    return {"version": CACHE_VERSION, "targetLang": "zh-CN", "updatedAt": "", "entries": {}}


def save_cache(cache_path: Path, cache: dict[str, Any]) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    updated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cache["version"] = CACHE_VERSION
    cache["targetLang"] = "zh-CN"
    cache["updatedAt"] = updated_at
    payload = {
        "version": CACHE_VERSION,
        "targetLang": "zh-CN",
        "updatedAt": updated_at,
        "entries": dict(sorted(cache["entries"].items())),
    }
    tmp_path = cache_path.with_suffix(".json.tmp")
    tmp_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp_path, cache_path)


def run_translation(
    repo_root: Path,
    batch_size: int = 15,
    delay: float = 0.25,
    force: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    t0 = time.monotonic()
    catalog_path = repo_root / "orca-catalog.json"
    cache_path = repo_root / ".sync-cache" / "translations-zh.json"

    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    plugins = catalog.get("plugins", [])

    cache = load_cache(cache_path)
    entries: dict[str, dict[str, Any]] = cache.get("entries", {})

    active_ids: set[str] = set()
    to_translate: list[tuple[str, str, str]] = []  # (plugin_id, desc, hash)
    cache_hits = 0
    native_zh_count = 0
    dirty = False

    for plugin in plugins:
        pid = plugin.get("id")
        if not pid:
            continue
        active_ids.add(pid)
        desc = (plugin.get("description") or "").strip()
        h = text_hash(desc)

        existing = entries.get(pid)
        if (
            not force
            and isinstance(existing, dict)
            and existing.get("hash") == h
            and isinstance(existing.get("descZh"), str)
            and existing.get("descZh").strip()
        ):
            cache_hits += 1
            if existing.get("nativeZh"):
                native_zh_count += 1
            continue

        if is_predominantly_chinese(desc):
            entries[pid] = {
                "hash": h,
                "descZh": desc,
                "srcLang": "zh",
                "nativeZh": True,
            }
            native_zh_count += 1
            dirty = True
            continue

        to_translate.append((pid, desc, h))

    # Prune entries for plugins removed from catalog
    stale_ids = [pid for pid in list(entries.keys()) if pid not in active_ids]
    for pid in stale_ids:
        del entries[pid]
        dirty = True

    translated_now = 0
    failed_ids: list[str] = []

    if to_translate and not dry_run:
        print(
            f"[translate] Translating {len(to_translate)} descriptions "
            f"(cache hits: {cache_hits}, native zh: {native_zh_count}, batch={batch_size})..."
        )
        batches = [
            to_translate[i : i + batch_size] for i in range(0, len(to_translate), batch_size)
        ]

        for b_idx, batch in enumerate(batches, start=1):
            batch_texts = [item[1] for item in batch]
            batch_ok = False

            for attempt in range(3):
                try:
                    results = translate_batch_clients5(batch_texts)
                    for (pid, _desc, h), (zh, src_lang) in zip(batch, results):
                        if zh:
                            entries[pid] = {
                                "hash": h,
                                "descZh": zh,
                                "srcLang": src_lang,
                                "provider": "google-clients5",
                                "nativeZh": False,
                            }
                            translated_now += 1
                            dirty = True
                        else:
                            failed_ids.append(pid)
                    batch_ok = True
                    break
                except urllib.error.HTTPError as exc:
                    wait = (2.0 ** attempt) + random.uniform(0.2, 0.8)
                    print(
                        f"[warn] Batch {b_idx}/{len(batches)} HTTP {exc.code}; "
                        f"retrying in {wait:.1f}s...",
                        file=sys.stderr,
                    )
                    time.sleep(wait)
                except Exception as exc:
                    wait = (1.5 ** attempt) + random.uniform(0.1, 0.4)
                    print(
                        f"[warn] Batch {b_idx}/{len(batches)} error ({exc}); "
                        f"retrying in {wait:.1f}s...",
                        file=sys.stderr,
                    )
                    time.sleep(wait)

            if not batch_ok:
                print(
                    f"[warn] Batch {b_idx}/{len(batches)} failed; falling back to per-item translation...",
                    file=sys.stderr,
                )
                for pid, desc, h in batch:
                    res = translate_single_with_fallbacks(desc)
                    if res is not None:
                        zh, src_lang, provider = res
                        entries[pid] = {
                            "hash": h,
                            "descZh": zh,
                            "srcLang": src_lang,
                            "provider": provider,
                            "nativeZh": False,
                        }
                        translated_now += 1
                        dirty = True
                    else:
                        print(f"[warn] Failed to translate {pid}", file=sys.stderr)
                        failed_ids.append(pid)
                    time.sleep(0.15)

            if b_idx % 10 == 0 or b_idx == len(batches):
                save_cache(cache_path, cache)
                print(
                    f"[translate] Progress: {b_idx}/{len(batches)} batches "
                    f"({translated_now}/{len(to_translate)} translated, {len(failed_ids)} failed)"
                )

            if b_idx < len(batches) and delay > 0:
                time.sleep(delay + random.uniform(0.0, 0.15))

    if dirty and not dry_run:
        save_cache(cache_path, cache)

    # Coverage summary
    total_plugins = len(active_ids)
    covered = sum(
        1
        for pid in active_ids
        if isinstance(entries.get(pid), dict) and bool((entries[pid].get("descZh") or "").strip())
    )
    elapsed = time.monotonic() - t0
    coverage_pct = (covered / total_plugins * 100.0) if total_plugins else 100.0
    cache_bytes = cache_path.stat().st_size if cache_path.is_file() else 0

    stats = {
        "totalPlugins": total_plugins,
        "covered": covered,
        "coveragePct": round(coverage_pct, 2),
        "cacheHits": cache_hits,
        "nativeZh": native_zh_count,
        "translatedNow": translated_now,
        "failed": len(failed_ids),
        "stalePruned": len(stale_ids),
        "cacheBytes": cache_bytes,
        "elapsedSec": round(elapsed, 2),
    }
    print(
        f"[translate] Done in {stats['elapsedSec']:.2f}s | "
        f"Coverage: {covered}/{total_plugins} ({coverage_pct:.1f}%) | "
        f"Cache hits: {cache_hits} | Newly translated: {translated_now} | "
        f"Failed: {len(failed_ids)} | Cache size: {cache_bytes / 1024:.1f} KiB"
    )
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Incrementally translate Orca catalog plugin descriptions to Chinese."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=15,
        help="Number of descriptions per batch translation request (default: 15)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.25,
        help="Base delay in seconds between batches (default: 0.25)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Ignore existing cache and re-translate all non-Chinese descriptions",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Check cache hits without calling translation APIs or writing cache",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero if any descriptions failed to translate",
    )
    args = parser.parse_args()

    stats = run_translation(
        repo_root=args.repo_root,
        batch_size=max(1, args.batch_size),
        delay=max(0.0, args.delay),
        force=args.force,
        dry_run=args.dry_run,
    )
    if args.strict and stats["failed"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
