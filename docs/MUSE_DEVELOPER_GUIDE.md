# iyou_muse Developer Guide

**Satellite Identifier:** `iyou_muse`  
**Public Subdomain:** `muse.iyou.me`  
**Dev Port:** `8030`  
**Accent Color:** `indigo` (`#6366F1`) / `purple`  
**Specification:** `OMNI-CREATOR-SPEC-V1` (§2.2, §3, §4, §5.3) & `STANDARD_UI_SPECIFICATION.md`  

---

## 1. System Architecture Overview

`iyou_muse` is an attribution-first digital museum and public archival exhibition gallery for completed visual art, photography, animation, and choreographic motion showcases within the Omni-Social creator ecosystem.

```
┌─────────────────────────────────────────────────────────────┐
│ iyou_clar (clar.iyou.me)                                    │
│ Creator Directory · Identity Authority · Consensus Tags    │
└──────────────────────────┬──────────────────────────────────┘
                           │ Cross-reference & Manifest (GET)
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ iyou_muse (muse.iyou.me :8030)                              │
│ • Zero-Custody Exhibition Models (ExhibitionPiece, Coll)    │
│ • Nostr Kind 1063 (NIP-94) File Metadata Parsing            │
│ • Blossom BUD-01 SHA-256 Content-Addressed Retrieval        │
│ • Anti-Algorithm & Anti-Noise Invariant Engine              │
│ • Studio Gallery Lighting (Dark, Neutral Studio, White Cube)│
│ • Vanilla JS Pan & Zoom High-Resolution Inspection Canvas   │
│ • dep.bracket Youth Ring-Fencing (U14, U14_U18, ADULT)      │
└──────────────────────────┬──────────────────────────────────┘
                           │ Content Addressable Blobs
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ Blossom BUD-01 Hubs (cdn.iyou.me / blossom.iyou.me)         │
│ Immutable SHA-256 Content-Addressed Media Blobs             │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Invariants & Implementation Details

### 2.1 Zero-Custody Media Rule (§4.2)
- Neither the application server filesystem nor the relational database (`db.sqlite3` / PostgreSQL) stores binary image, audio, or video files.
- The `ExhibitionPiece` model stores strictly metadata:
  - `blossom_sha256`: 64-hex SHA-256 hash
  - `blossom_url`: Direct Blossom retrieval URL
  - `mime_type`, `dimensions`, `medium`, `license_label`, `artist_did`
- Media assets are fetched client-side directly from peer Blossom hubs.

### 2.2 Anti-Algorithm & Anti-Noise Invariant (§2.2 & §5.3)
- All gallery views (`/`, `/collections/`, `/@<handle>/`) load strictly chronologically (`-created_at`) or filtered by explicit curated collection or medium.
- Templates contain **zero recommendation feeds**, **zero trending algorithms**, **zero like counters/buttons**, and **zero comment sections or reply forms**.
- Feedback between viewers and creators occurs via direct sovereign channels (`iyou_chat`) or curated monographs.

### 2.3 Studio Gallery Lighting & Lightbox Inspection Mode
- The piece detail view (`/piece/<uuid>/`) includes a 3-way studio lighting switcher:
  - `Dark Gallery`: Pitch black (#000000) gallery space.
  - `Neutral Studio`: Neutral dark studio (#18181B) optimized for color fidelity.
  - `White Cube`: Minimalist modern white exhibition wall (#FFFFFF).
- The viewer includes a lightweight zero-dependency vanilla JS pan-and-zoom inspection modal supporting smooth zooming (0.5x to 4x) and click-and-drag panning.

### 2.4 Inherited `dep.bracket` Youth Ring-Fencing (§4.1 & §6.4)
- **`U14` (Child)**:
  - Queryset filter: `ExhibitionPiece.objects.filter(is_child_safe=True)`.
  - Uncurated search is strictly disabled.
- **`U14_U18` (Teen)**:
  - Queryset filter: `ExhibitionPiece.objects.exclude(has_content_warning=True)`.
  - External non-mesh outbound links render with `class="dep-interstitial-guard"` triggering the youth ring-fence modal.
- **`ADULT`**:
  - Full catalog access.

---

## 3. Development Commands

### Running Locally with uv
```bash
# Sync python dependencies
uv sync

# Run database migrations
uv run python manage.py migrate

# Compile Tailwind CSS
npm run build:css

# Run development server on port 8030
uv run python manage.py runserver 8030
```

### Static Tailwind (Rule 7)
Runtime CSS compilers (like Tailwind CDN `<script>`) are strictly forbidden. All CSS is pre-compiled:
```bash
npm run build:css   # Compile once with minification
npm run watch:css   # Watch static/css/input.css for changes
```

### Running Verification Tests
```bash
uv run python manage.py test apps.core
uv run ruff check .
```
