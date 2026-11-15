from django.urls import path

from apps.core.auth_pkce import (
    PKCEOIDCAuthenticationCallbackView,
    PKCEOIDCAuthenticationRequestView,
    PKCEOIDCLogoutView,
)
from apps.core.views import (
    artist_gallery_view,
    clar_creator_lookup_api,
    collection_detail_view,
    collection_list_view,
    exhibit_artifact_view,
    favicon_view,
    gallery_view,
    healthz_view,
    piece_detail_view,
    pwa_manifest,
    pwa_sw,
)

urlpatterns = [
    # Cluster Health Probes
    path("healthz/", healthz_view, name="core_healthz"),
    path("health/", healthz_view, name="core_health_alias"),

    # Archival Gallery Invariant (OMNI-CREATOR-SPEC-V1 §2.2)
    path("", gallery_view, name="gallery"),
    path("gallery/", gallery_view, name="gallery_alias"),
    path("collections/", collection_list_view, name="collection_list"),
    path("collection/<slug:slug>/", collection_detail_view, name="collection_detail"),
    path("piece/<uuid:pk>/", piece_detail_view, name="piece_detail"),
    path("@<slug:handle>/", artist_gallery_view, name="artist_gallery"),
    path("exhibit/", exhibit_artifact_view, name="exhibit_artifact"),

    # Cross-Satellite Clar Creator Lookup API
    path(
        "api/v1/clar-lookup/@<slug:handle>/",
        clar_creator_lookup_api,
        name="clar_creator_lookup",
    ),
    path(
        "api/v1/clar-lookup/<slug:handle>/",
        clar_creator_lookup_api,
        name="clar_creator_lookup_plain",
    ),

    # PWA Endpoints
    path("favicon.ico", favicon_view, name="pwa_favicon"),
    path("manifest.json", pwa_manifest, name="pwa_manifest"),
    path("sw.js", pwa_sw, name="pwa_sw"),

    # Secretless PKCE OIDC Auth Routes
    path(
        "oidc/authenticate/",
        PKCEOIDCAuthenticationRequestView.as_view(),
        name="oidc_authentication_init",
    ),
    path(
        "oidc/callback/",
        PKCEOIDCAuthenticationCallbackView.as_view(),
        name="oidc_authentication_callback",
    ),
    path("oidc/logout/", PKCEOIDCLogoutView.as_view(), name="oidc_logout"),
]
