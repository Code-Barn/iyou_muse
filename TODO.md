# TODO: iyou_muse

**Status:** Scaffolding Complete · Production Ready for Mesh Integration  
**Spec Reference:** `OMNI-CREATOR-SPEC-V1` (Priority 3, §2.2, §3, §4, §5.3) & `STANDARD_UI_SPECIFICATION.md`  

---

## Phase 1: Satellite Foundations (Complete)
- [x] Flat repository layout (`uv init`, `pyproject.toml`, `.env.example`, `config/`, `apps/core/`).
- [x] Cookie isolation (`muse_sessionid`, `muse_csrftoken`), Port `8030`, Domain `muse.iyou.me`, `indigo` palette.
- [x] Secretless PKCE OIDC authentication engine (`apps/core/auth_pkce.py`).
- [x] Zero-custody data models (`ExhibitionPiece`, `ExhibitionCollection`) with strictly zero file uploads stored in DB.
- [x] Blossom Kind 1063 metadata parser with SHA-256 hash validation (`apps/core/attribution.py`).
- [x] iyou_clar cross-satellite artist manifest resolver (`fetch_clar_artist_manifest`).
- [x] Environment-aware `CLAR_BASE_URL` defaulting to `http://127.0.0.1:8004` in DEBUG and `https://clar.iyou.me` in production.
- [x] Interactive `[ ⚡ + Exhibit Artifact ]` workflow with Blossom BUD-01 metadata, Kind 1063 JSON parsing, and iyou_clar handle auto-fill lookup API.
- [x] Anti-Algorithm & Anti-Noise Invariant (chronological ordering, zero like counters, zero comment forms).
- [x] Piece detail view with Studio Gallery Lighting modes (dark, neutral studio, white cube) and vanilla JS pan-and-zoom lightbox.
- [x] Inherited `dep.bracket` youth ring-fencing (`U14`, `U14_U18`, `ADULT`) with external link interstitial guard.
- [x] Standard 4-Layer UI chassis (Layer 0, Layer 1 Header with MUSE badge, Layer 2 Nav, Layer 3 Polly Pattern Footer).
- [x] Static Tailwind CSS compilation (Rule 7) and complete PWA suite (`manifest.json`, `sw.js`, icons).

---

## Phase 2: Mesh Integrations & Advanced Curation (Next Steps)
- [ ] Connect inbound export webhooks from `iyou_draw` (visual canvas studio) and `iyou_toon` (motion graphic studio).
- [ ] Implement Nostr relay listener subscription for live Kind 1063 broadcast events.
- [ ] Multi-Blossom mirror health checker and fallback blob resolution.
- [ ] Geographic locality curator sequence filtering leveraging `iyou_clar` locality rankings.
