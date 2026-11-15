from __future__ import annotations

import json
import logging
import uuid
from typing import Any

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import connection
from django.db.models import Q
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from apps.core.attribution import fetch_clar_artist_manifest, parse_kind_1063_metadata
from apps.core.guard import (
    filter_pieces_for_bracket,
    get_user_dep_bracket,
    is_search_permitted_for_bracket,
)
from apps.core.models import ExhibitionCollection, ExhibitionPiece, MediumChoices

logger = logging.getLogger(__name__)


def gallery_view(request: HttpRequest) -> HttpResponse:
    """
    Main Archival Exhibition Gallery (OMNI-CREATOR-SPEC-V1 §2.2 & §5.3).
    Loads strictly chronologically or by curated medium filter.
    Zero algorithmic feeds, zero trending heatmaps, zero like counters.
    """
    dep_bracket = get_user_dep_bracket(request)
    queryset = ExhibitionPiece.objects.all().order_by("-created_at")
    queryset = filter_pieces_for_bracket(queryset, dep_bracket)

    selected_medium = request.GET.get("medium", "").strip()
    if selected_medium and selected_medium in MediumChoices.values:
        queryset = queryset.filter(medium=selected_medium)

    search_query = request.GET.get("q", "").strip()
    search_error = None
    if search_query:
        if not is_search_permitted_for_bracket(dep_bracket):
            search_error = (
                "Uncurated search is strictly disabled for U14 accounts per "
                "OMNI-CREATOR-SPEC-V1 §4.1."
            )
            queryset = queryset.none()
        else:
            queryset = queryset.filter(
                Q(title__icontains=search_query)
                | Q(artist_name__icontains=search_query)
                | Q(artist_handle__icontains=search_query)
                | Q(description__icontains=search_query)
            )

    paginator = Paginator(queryset, 24)
    page_number = request.GET.get("page")
    pieces = paginator.get_page(page_number)

    context: dict[str, Any] = {
        "pieces": pieces,
        "selected_medium": selected_medium,
        "media_choices": MediumChoices.choices,
        "search_query": search_query,
        "search_error": search_error,
        "total_pieces_count": paginator.count,
    }
    return render(request, "core/gallery.html", context)


def collection_list_view(request: HttpRequest) -> HttpResponse:
    """
    Lists Curated Exhibition Collections (OMNI-CREATOR-SPEC-V1 §2.2).
    """
    collections = ExhibitionCollection.objects.all().order_by("-created_at")
    return render(request, "core/collection_list.html", {"collections": collections})


def collection_detail_view(request: HttpRequest, slug: str) -> HttpResponse:
    """
    Curated Collection Detail View displaying curated pieces in chronological sequence.
    """
    collection = get_object_or_404(ExhibitionCollection, slug=slug)
    dep_bracket = get_user_dep_bracket(request)

    pieces_qs = collection.pieces.all().order_by("-created_at")
    pieces = filter_pieces_for_bracket(pieces_qs, dep_bracket)

    return render(
        request,
        "core/collection_detail.html",
        {
            "collection": collection,
            "pieces": pieces,
        },
    )


def piece_detail_view(request: HttpRequest, pk: uuid.UUID) -> HttpResponse:
    """
    Piece Detail View with Archival Provenance Card & Pan-and-Zoom Lightbox.
    Conforms strictly to OMNI-CREATOR-SPEC-V1 §2.2 & §5.3:
    Zero comments, zero recommendation rabbit-holes, studio gallery lighting toggle.
    """
    dep_bracket = get_user_dep_bracket(request)
    base_qs = ExhibitionPiece.objects.filter(pk=pk)
    filtered_qs = filter_pieces_for_bracket(base_qs, dep_bracket)

    piece = filtered_qs.first()
    if not piece:
        if base_qs.exists():
            # Exists in database but blocked by dep.bracket youth ring-fence
            return render(
                request,
                "core/blocked_piece.html",
                {"dep_bracket": dep_bracket},
                status=403,
            )
        raise Http404("Exhibition piece not found.")

    # Query clar manifest for artist attribution card
    clar_manifest = None
    try:
        clar_manifest = fetch_clar_artist_manifest(piece.artist_handle)
    except Exception as exc:
        logger.warning("Could not load clar manifest for %s: %s", piece.artist_handle, exc)

    return render(
        request,
        "core/piece_detail.html",
        {
            "piece": piece,
            "clar_manifest": clar_manifest,
        },
    )


def artist_gallery_view(request: HttpRequest, handle: str) -> HttpResponse:
    """
    Artist Chronological Gallery (/@<handle>/).
    Displays sovereign creator's exhibitions and clar link authority card.
    """
    clean_handle = handle.lstrip("@").strip()
    dep_bracket = get_user_dep_bracket(request)

    pieces_qs = ExhibitionPiece.objects.filter(artist_handle=clean_handle).order_by("-created_at")
    pieces = filter_pieces_for_bracket(pieces_qs, dep_bracket)

    clar_manifest = None
    try:
        clar_manifest = fetch_clar_artist_manifest(clean_handle)
    except Exception as exc:
        logger.warning("Could not load clar manifest for %s: %s", clean_handle, exc)

    artist_name = clean_handle
    if pieces.exists():
        artist_name = pieces.first().artist_name
    elif clar_manifest and "creator" in clar_manifest:
        artist_name = clar_manifest["creator"].get("canonical_name", clean_handle)

    return render(
        request,
        "core/artist_gallery.html",
        {
            "artist_handle": clean_handle,
            "artist_name": artist_name,
            "pieces": pieces,
            "clar_manifest": clar_manifest,
        },
    )


@require_http_methods(["GET", "POST"])
def exhibit_artifact_view(request: HttpRequest) -> HttpResponse:
    """
    Exhibit Artifact (Zero-Custody Metadata Ingestion) [ + Exhibit Artifact ].
    Option A: Blossom BUD-01 Artifact with iyou_clar handle auto-fill.
    Option B: Raw Nostr Kind 1063 JSON paste.
    Zero binary image/video file uploads permitted.
    """
    if request.method == "POST":
        kind_1063_json = request.POST.get("kind_1063_json", "").strip()

        if kind_1063_json:
            try:
                event_data = json.loads(kind_1063_json)
                parsed = parse_kind_1063_metadata(event_data)

                # Determine medium from mime_type, tags, or manual override
                mime = parsed.get("mime_type", "")
                tags = parsed.get("tags", [])
                medium = request.POST.get("medium")
                if not medium or medium not in MediumChoices.values:
                    if "video" in mime or "dance" in tags:
                        medium = (
                            MediumChoices.DANCE_REEL
                            if "dance" in tags
                            else MediumChoices.ANIMATION
                        )
                    elif "image" in mime:
                        is_photo = "photo" in tags or "photography" in tags
                        medium = (
                            MediumChoices.PHOTOGRAPHY
                            if is_photo
                            else MediumChoices.ILLUSTRATION
                        )
                    else:
                        medium = MediumChoices.MIXED_MEDIA

                title = (
                    parsed.get("summary")
                    or request.POST.get("title", "").strip()
                    or "Untitled Artifact"
                )
                artist_handle = request.POST.get("artist_handle", "").strip().lstrip("@")
                artist_name = request.POST.get("artist_name", "").strip()
                artist_did = (
                    parsed.get("pubkey")
                    or request.POST.get("artist_did", "").strip()
                )
                clar_creator_id = None
                raw_clar_id = (
                    parsed.get("clar_creator_id")
                    or request.POST.get("clar_creator_id", "").strip()
                )
                if raw_clar_id:
                    try:
                        clar_creator_id = uuid.UUID(str(raw_clar_id))
                    except (ValueError, TypeError):
                        clar_creator_id = None

                # Enrich from iyou_clar manifest if handle provided
                if artist_handle:
                    manifest = fetch_clar_artist_manifest(artist_handle)
                    if manifest and isinstance(manifest, dict) and "creator" in manifest:
                        creator = manifest["creator"]
                        if not artist_name:
                            artist_name = creator.get("canonical_name") or artist_handle
                        if not artist_did:
                            artist_did = creator.get("did") or artist_did
                        if not clar_creator_id and creator.get("id"):
                            try:
                                clar_creator_id = uuid.UUID(str(creator["id"]))
                            except (ValueError, TypeError):
                                pass

                if not artist_handle:
                    artist_handle = "sovereign_artist"
                if not artist_name:
                    artist_name = artist_handle

                piece = ExhibitionPiece.objects.create(
                    clar_creator_id=clar_creator_id,
                    artist_handle=artist_handle,
                    artist_name=artist_name,
                    artist_did=artist_did,
                    nostr_event_id=parsed.get("nostr_event_id") or "",
                    title=title,
                    medium=medium,
                    blossom_sha256=parsed["blossom_sha256"],
                    blossom_url=parsed["blossom_url"],
                    mime_type=mime or "image/png",
                    dimensions=parsed.get("dimensions") or "1920x1080",
                    license_label=(
                        request.POST.get("license_label", "").strip()
                        or "All Rights Reserved"
                    ),
                    description=(
                        parsed.get("content")
                        or request.POST.get("description", "").strip()
                    ),
                    is_child_safe=request.POST.get("is_child_safe") == "on",
                    has_content_warning=request.POST.get("has_content_warning") == "on",
                    content_warning_text=request.POST.get("content_warning_text", "").strip(),
                )
                messages.success(request, f"Artifact '{piece.title}' exhibited successfully!")
                return redirect("piece_detail", pk=piece.id)
            except ValueError as ve:
                messages.error(request, f"Blossom metadata error: {ve}")
            except Exception as exc:
                messages.error(request, f"Failed to ingest Kind 1063 event: {exc}")
        else:
            # Option A: Manual Blossom Metadata with iyou_clar auto-fill
            title = request.POST.get("title", "").strip()
            artist_handle = request.POST.get("artist_handle", "").strip().lstrip("@")
            artist_name = request.POST.get("artist_name", "").strip()
            medium = request.POST.get("medium", MediumChoices.ILLUSTRATION)
            blossom_sha256 = request.POST.get("blossom_sha256", "").strip().lower()
            blossom_url = request.POST.get("blossom_url", "").strip()
            mime_type = request.POST.get("mime_type", "").strip()
            dimensions = request.POST.get("dimensions", "").strip() or "1920x1080"
            license_label = (
                request.POST.get("license_label", "").strip() or "All Rights Reserved"
            )
            description = request.POST.get("description", "").strip()
            is_child_safe = request.POST.get("is_child_safe") == "on"
            has_content_warning = request.POST.get("has_content_warning") == "on"
            content_warning_text = request.POST.get("content_warning_text", "").strip()

            # Auto-extract 64-hex SHA-256 from Blossom URL if hash field is empty
            if not blossom_sha256 and blossom_url:
                for seg in blossom_url.rstrip("/").split("/"):
                    clean_seg = seg.strip().lower()
                    if len(clean_seg) == 64 and all(c in "0123456789abcdef" for c in clean_seg):
                        blossom_sha256 = clean_seg
                        break

            # Auto-construct Blossom URL if hash is provided but URL is empty
            if blossom_sha256 and not blossom_url:
                blossom_url = f"https://blossom.iyou.me/download/{blossom_sha256}"

            # Default mime_type based on medium
            if not mime_type:
                if medium in (MediumChoices.ANIMATION, MediumChoices.DANCE_REEL):
                    mime_type = "video/mp4"
                else:
                    mime_type = "image/png"

            artist_did = request.POST.get("artist_did", "").strip()
            clar_creator_id = None
            raw_clar_id = request.POST.get("clar_creator_id", "").strip()
            if raw_clar_id:
                try:
                    clar_creator_id = uuid.UUID(raw_clar_id)
                except (ValueError, TypeError):
                    clar_creator_id = None

            # Auto-enrich artist details from iyou_clar manifest
            if artist_handle:
                manifest = fetch_clar_artist_manifest(artist_handle)
                if manifest and isinstance(manifest, dict) and "creator" in manifest:
                    creator = manifest["creator"]
                    if not artist_name:
                        artist_name = creator.get("canonical_name") or artist_handle
                    if not artist_did:
                        artist_did = creator.get("did") or ""
                    if not clar_creator_id and creator.get("id"):
                        try:
                            clar_creator_id = uuid.UUID(str(creator["id"]))
                        except (ValueError, TypeError):
                            pass

            if not artist_name and artist_handle:
                artist_name = artist_handle

            if not (title and artist_handle and artist_name and blossom_sha256 and blossom_url):
                messages.error(
                    request,
                    "Please fill in all required fields "
                    "(Title, Artist Handle, Blossom SHA-256, URL).",
                )
            elif (
                len(blossom_sha256) != 64
                or not all(c in "0123456789abcdef" for c in blossom_sha256)
            ):
                messages.error(
                    request,
                    "Blossom SHA-256 hash must be exactly 64 hexadecimal characters.",
                )
            else:
                piece = ExhibitionPiece.objects.create(
                    clar_creator_id=clar_creator_id,
                    artist_handle=artist_handle,
                    artist_name=artist_name,
                    artist_did=artist_did,
                    title=title,
                    medium=medium,
                    blossom_sha256=blossom_sha256,
                    blossom_url=blossom_url,
                    mime_type=mime_type,
                    dimensions=dimensions,
                    license_label=license_label,
                    description=description,
                    is_child_safe=is_child_safe,
                    has_content_warning=has_content_warning,
                    content_warning_text=content_warning_text,
                )
                messages.success(request, f"Artifact '{piece.title}' exhibited successfully!")
                return redirect("piece_detail", pk=piece.id)

    return render(
        request,
        "core/exhibit.html",
        {
            "media_choices": MediumChoices.choices,
        },
    )


@require_GET
def clar_creator_lookup_api(request: HttpRequest, handle: str) -> JsonResponse:
    """
    Asynchronously queries iyou_clar manifest for artist handle
    to auto-populate artist_name, artist_did, and clar_creator_id in exhibit form.
    """
    clean_handle = handle.lstrip("@").strip()
    manifest = fetch_clar_artist_manifest(clean_handle)
    if not manifest or not isinstance(manifest, dict) or "creator" not in manifest:
        return JsonResponse({"found": False, "handle": clean_handle}, status=404)

    creator = manifest["creator"]
    return JsonResponse(
        {
            "found": True,
            "handle": creator.get("handle", clean_handle),
            "canonical_name": creator.get("canonical_name", clean_handle),
            "did": creator.get("did", ""),
            "id": creator.get("id"),
            "is_verified": creator.get("is_verified", False),
            "avatar_url": creator.get("avatar", {}).get("fallback_url", ""),
            "taxonomy": creator.get("taxonomy", {}),
        }
    )


@require_GET
def pwa_manifest(request: HttpRequest) -> HttpResponse:
    """Returns dynamic PWA web app manifest."""
    manifest_data = {
        "name": "iyou_muse — Archival Exhibition Gallery",
        "short_name": "iyou_muse",
        "description": "Attribution-First Archival Exhibition Gallery for visual art & multimedia.",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0B0F19",
        "theme_color": "#6366F1",
        "icons": [
            {
                "src": "/static/img/icon-192.png",
                "sizes": "192x192",
                "type": "image/png",
            },
            {
                "src": "/static/img/icon-512.png",
                "sizes": "512x512",
                "type": "image/png",
            },
        ],
    }
    return HttpResponse(
        json.dumps(manifest_data, indent=2),
        content_type="application/manifest+json",
    )


@require_GET
def pwa_sw(request: HttpRequest) -> HttpResponse:
    """Returns PWA Service Worker."""
    sw_code = """
const CACHE_NAME = 'iyou-muse-cache-v1';
const ASSETS_TO_CACHE = [
  '/',
  '/static/css/output.css',
  '/static/img/logo_square_sm.png',
  '/static/img/icon-192.png'
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS_TO_CACHE))
  );
  self.skipWaiting();
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))
    ))
  );
  self.clients.claim();
});

self.addEventListener('fetch', (e) => {
  e.respondWith(
    caches.match(e.request).then((res) => res || fetch(e.request))
  );
});
"""
    return HttpResponse(sw_code.strip(), content_type="application/javascript")


@require_GET
def healthz_view(request: HttpRequest) -> JsonResponse:
    """
    Cluster liveness and readiness probe for Kubernetes / K3s.
    Returns HTTP 200 JSON {"status": "ok", "app": "<slug>", "database": "connected"}.
    Degrades to HTTP 503 if database connection fails.
    """
    repo_name = settings.BASE_DIR.name.lower()
    app_slug = (
        repo_name.replace("iyou_", "")
        if repo_name.startswith("iyou_")
        else getattr(settings, "SATELLITE_SLUG", "muse")
    )

    try:
        connection.ensure_connection()
        return JsonResponse(
            {
                "status": "ok",
                "app": app_slug,
                "database": "connected",
            },
            status=200,
        )
    except Exception as exc:
        logger.error("Health probe database failure: %s", exc)
        return JsonResponse(
            {
                "status": "error",
                "app": app_slug,
                "database": "disconnected",
                "error": str(exc),
            },
            status=503,
        )

