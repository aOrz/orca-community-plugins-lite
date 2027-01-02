# Orca Community Plugins (Lite)

Lightweight, 100% Orca Catalog v2–compatible mirror of [`stablyai/orca-community-plugins`](https://github.com/stablyai/orca-community-plugins), with an auto-updated bilingual web directory hosted on GitHub Pages.

- **Online Plugin Directory (GitHub Pages)**: **https://aorz.github.io/orca-community-plugins-lite/**
  - **中文 / English Bilingual UI & Descriptions**: Offline incremental Chinese translations cached in `.sync-cache/translations-zh.json`, with one-click language switching and "Show Original" toggle in plugin details.
  - **Multi-Dimensional Sorting**: Newest Added (`firstSeen`), Oldest Added, Recently Updated (`updatedAt`), Most Stars, Most Releases, and Name A → Z.
  - **Rich Filtering & Instant Search**: All 11 categories with live counts, execution permission tier filter (`data`, `declarative`, `sandboxed-ui`, `trusted-worker`) with security notes, "With Preview Only" toggle, full-text search, shareable URL query state, detail modal, and fullscreen screenshot lightbox.
  - **Zero Repo Bloat**: Pure vanilla HTML/CSS/JS source under `site/` (< 80 KB); built `_site/` is excluded from Git and deployed exclusively via GitHub Actions Pages workflow.

Upstream ships ~434 MiB of uncompressed PNG preview assets (~520 MiB full repository), which often slows down or times out marketplace fetches (`stablyai/orca#55046`) and exceeds Orca's built-in 64 MiB `CATALOG_IMAGES_MAX_BYTES` cover-loading budget (`stablyai/orca#43074`). This mirror incrementally transcodes preview images to static **WebP** (`method=6`, per-kind sizing & adaptive quality) while strictly enforcing every Orca Catalog v2 schema constraint (dimensions, icon aspect ratio, file size limits, SHA-256 digests, and zero orphan files), and publishes single-commit snapshots so Git history never bloats.

## Use in Orca

Open Orca:

**Settings → Plugins → Add marketplace**

- **URL**: `https://github.com/aOrz/orca-community-plugins-lite.git`
- **Ref**: `main`

All plugin source URLs, commits, content hashes, and metadata (`releases.lock.json`, `status.json`, `identities.json`, `directory.json`, `kill-list.json`) remain identical to upstream; only preview assets under `assets/` and their corresponding `path` / `sha256` / `width` / `height` entries in `orca-catalog.json` are optimized.

## Compression Summary

| Metric | Upstream (`stablyai/orca-community-plugins`) | Lite Mirror (`aOrz/orca-community-plugins-lite`) |
| --- | --- | --- |
| Plugins / Releases | 631 / 1,379 | 631 / 1,379 (100% parity) |
| Image references / Unique files | 4,095 / 2,089 | 4,095 / 2,086 (2,085 WebP + 1 PNG) |
| `assets/` payload size (unique files) | 433.95 MiB (455,027,625 bytes) | **52.58 MiB** (55,135,690 bytes, **-87.9%**, fits under Orca's 64 MiB image budget) |
| Latest release unique assets (631 plugins) | — | **40.16 MiB** (42,109,454 bytes across 1,641 files) |
| All `orca-catalog.json` refs (summed) | — | **101.94 MiB** (106,891,416 bytes across 4,095 refs) |
| Largest single asset | >1 MiB | **215.5 KiB** |
| `git clone --depth=1` transfer / time | ~520 MiB | **52.77 MiB** (~2.5s) |
| Catalog v2 verification | — | **0 errors**, 0 orphan files |

## How Incremental Sync Works

1. **Metadata-only upstream fetch**: Runs `git clone --depth=1 --filter=blob:none --sparse` excluding `/assets/`, downloading only ~4 MiB of JSON metadata.
2. **Constraint aggregation**: Computes the strictest combined requirements across all references to each asset (`icon`, `cover`, `screenshots`, including assets shared between `cover` and `screenshots`).
3. **Versioned cache-first reuse (`.sync-cache/image-map.json`)**: Stores a compression profile version & `presetHash` fingerprint alongside every asset entry. Unchanged assets hit the cache in ~2 seconds; whenever compression settings change, originals are automatically re-fetched from upstream raw URLs so local WebP files are never double-compressed.
4. **Concurrent fetch & WebP transcode**: Downloads only new/changed images from GitHub raw CDN and transcodes them in parallel with Pillow (`LANCZOS` resampling, WebP `method=6`, target max widths `192` / `1024` / `1280` for `icon` / `cover` / `screenshots`, per-kind quality `70` / `65` / `62` with adaptive soft-cap step-down).
5. **Catalog rewrite, cleanup & verification**: Updates `orca-catalog.json`, syncs root metadata JSON files, deletes orphan files from `assets/`, and verifies every image against Orca Catalog v2 rules.

## Local Usage

Requirements: Python 3.10+ and `Pillow`.

```bash
pip install Pillow

# Incremental sync + full Catalog v2 verification
python3 scripts/sync.py --verify

# Verification only (no network)
python3 scripts/verify.py

# Incremental Chinese translation update
python3 scripts/translate_catalog.py

# Build local GitHub Pages showcase site into _site/
python3 scripts/build_site.py

# Force full re-download & re-transcode
python3 scripts/sync.py --force --verify
```

## Automatic Sync & Pages Deployment (GitHub Actions)

Automatic syncing and GitHub Pages publishing are configured in [`.github/workflows/sync.yml`](.github/workflows/sync.yml):

- **Schedule**: Runs every 6 hours (`0 */6 * * *`).
- **Manual trigger**: Supports `workflow_dispatch` (with an optional `force` input to force a full re-download and re-transcode).
- **Clean history**: Runs `scripts/sync.py --verify`, `scripts/translate_catalog.py`, and `scripts/verify.py`; only when upstream, translations, or assets change does it publish a clean single-commit orphan snapshot to `main` via `git push --force` (`permissions: contents: write`), keeping repository size permanently small.
- **GitHub Pages**: After `sync` succeeds (or directly on `push` to `main`), the `deploy-pages` job builds `_site/` via `scripts/build_site.py` and publishes it to `https://aorz.github.io/orca-community-plugins-lite/`.
