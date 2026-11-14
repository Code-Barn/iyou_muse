# iyou_muse (`muse.iyou.me`)

**Attribution-First Archival Exhibition Gallery Satellite**  
**Ecosystem Identifier:** `OMNI-CREATOR-SPEC-V1` (Priority 3, §2.2, §3, §4, §5.3)  
**Port:** `8030` | **Accent:** `indigo` (`#6366F1`) / `purple`  
**License:** AGPL-3.0  

---

## Overview

`iyou_muse` is a museum-grade digital exhibition gallery and permanent repository for completed visual art, vector illustrations, mixed-media collages, 2D/3D character animations, fine-art photography, and recorded dance/movement showcases across the sovereign Omni-Social mesh.

## Core Architectural Invariants

1. **Zero-Custody Binary Storage (§4.2):**
   Neither the relational database nor the local filesystem stores binary media files. All exhibition pieces are content-addressed across peer Blossom `BUD-01` servers via SHA-256 hashes and Nostr Kind `1063` events.
2. **Anti-Algorithm & Anti-Noise Invariant (§2.2 & §5.3):**
   - Strictly chronological (`-created_at`) or curated collection/medium filtering.
   - Zero algorithmic recommendation engines, zero trending heatmaps, zero like counters, and zero public comment threads or reply forms.
3. **Inherited `dep.bracket` Youth Ring-Fencing (§4.1 & §6.4):**
   - `U14`: Whitelist strictly (`is_child_safe=True`), uncurated search disabled.
   - `U14_U18`: Content warnings excluded (`has_content_warning=False`), external links guarded with `.dep-interstitial-guard`.
   - `ADULT`: Full archival catalog access.
4. **Secretless PKCE OIDC Authentication:**
   - Targets `IDP_BASE_PUBLIC_URL` (`https://iyou.me`) with client ID `iyou-muse-satellite-client`.
   - Isolated cookies: `muse_sessionid` and `muse_csrftoken`.
5. **Archival Lightbox & Studio Lighting Modes:**
   - 3-Way Studio Lighting switcher: `Dark Gallery`, `Neutral Studio`, `White Cube`.
   - Zero-dependency vanilla JS pan-and-zoom inspection canvas (0.5x to 4x magnification with drag-to-pan).
6. **Cross-Satellite Identity Bridge:**
   - Archival provenance cards link directly to verified creator directory entries in `iyou_clar` (`clar.iyou.me/@handle`).

---

## Quickstart

```bash
# Install and synchronize dependencies
uv sync
npm install

# Apply database migrations
uv run python manage.py migrate

# Compile static Tailwind CSS (Rule 7)
npm run build:css

# Run development server on port 8030
uv run python manage.py runserver 8030
```

## Testing & Quality

```bash
uv run python manage.py check
uv run python manage.py test apps.core
uv run ruff check .
```
