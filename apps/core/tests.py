from __future__ import annotations

import hashlib
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse

from apps.core.attribution import (
    fetch_clar_artist_manifest,
    parse_kind_1063_metadata,
    verify_blossom_payload,
)
from apps.core.guard import (
    filter_pieces_for_bracket,
    is_search_permitted_for_bracket,
)
from apps.core.models import ExhibitionCollection, ExhibitionPiece, MediumChoices
from apps.core.views import piece_detail_view


class BlossomKind1063IntegrityTestCase(TestCase):
    """
    Test Vector 3 & Kind 1063 Ingestion Tests (OMNI-CREATOR-SPEC-V1 §3.3 & §6.3).
    """

    def setUp(self):
        self.valid_sha256 = "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
        self.valid_event = {
            "kind": 1063,
            "id": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "pubkey": "3bf0c63fcb93463407af97b5e0903dcc3cedb50a4d429cb7381d30528f374f3c",
            "created_at": 1774185600,
            "tags": [
                ["url", f"https://blossom.iyou.me/download/{self.valid_sha256}"],
                ["m", "image/png"],
                ["x", self.valid_sha256],
                ["ox", self.valid_sha256],
                ["size", "148392019"],
                ["dim", "1920x1080"],
                ["summary", "Winter Solstice - Choreography in DeKalb"],
                ["t", "dance"],
                ["t", "performance"],
                ["i", "clar:550e8400-e29b-41d4-a716-446655440000"],
            ],
            "content": "Solo contemporary piece filmed at the Ellwood House Studio.",
        }

    def test_parse_valid_kind_1063(self):
        result = parse_kind_1063_metadata(self.valid_event)
        self.assertEqual(result["blossom_sha256"], self.valid_sha256)
        self.assertEqual(result["mime_type"], "image/png")
        self.assertEqual(result["dimensions"], "1920x1080")
        self.assertEqual(result["summary"], "Winter Solstice - Choreography in DeKalb")
        self.assertIn("dance", result["tags"])
        self.assertIn("performance", result["tags"])
        self.assertEqual(result["clar_creator_id"], "550e8400-e29b-41d4-a716-446655440000")
        self.assertEqual(
            result["content"],
            "Solo contemporary piece filmed at the Ellwood House Studio.",
        )

    def test_missing_x_tag_raises_integrity_mismatch(self):
        bad_event = {
            "kind": 1063,
            "tags": [
                ["url", "https://blossom.iyou.me/download/abc"],
                ["m", "image/png"],
            ],
        }
        with self.assertRaises(ValueError) as ctx:
            parse_kind_1063_metadata(bad_event)
        self.assertEqual(str(ctx.exception), "BLOSSOM_INTEGRITY_MISMATCH")

    def test_invalid_hex_x_tag_raises_integrity_mismatch(self):
        bad_event = {
            "kind": 1063,
            "tags": [
                ["url", "https://blossom.iyou.me/download/not-a-hash"],
                ["x", "not-a-valid-sha256-hash"],
            ],
        }
        with self.assertRaises(ValueError) as ctx:
            parse_kind_1063_metadata(bad_event)
        self.assertEqual(str(ctx.exception), "BLOSSOM_INTEGRITY_MISMATCH")

    def test_url_hash_mismatch_raises_integrity_mismatch(self):
        bad_event = {
            "kind": 1063,
            "tags": [
                ["url", "https://blossom.iyou.me/download/0000000000000000000000000000000000000000000000000000000000000000"],
                ["x", self.valid_sha256],
            ],
        }
        with self.assertRaises(ValueError) as ctx:
            parse_kind_1063_metadata(bad_event)
        self.assertEqual(str(ctx.exception), "BLOSSOM_INTEGRITY_MISMATCH")

    def test_verify_blossom_payload_pass_and_fail(self):
        payload = b"Archival high resolution brush strokes"
        sha = hashlib.sha256(payload).hexdigest()

        self.assertTrue(verify_blossom_payload(payload, sha))

        zero_hash = "0" * 64
        with self.assertRaises(ValueError) as ctx:
            verify_blossom_payload(payload, zero_hash)
        self.assertEqual(str(ctx.exception), "BLOSSOM_INTEGRITY_MISMATCH")

    @patch("apps.core.attribution.requests.get")
    def test_fetch_clar_artist_manifest(self, mock_get):
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "version": "1.0.0",
            "creator": {"handle": "elena_dance", "canonical_name": "Elena Rostova"},
        }
        manifest = fetch_clar_artist_manifest("@elena_dance")
        self.assertIsNotNone(manifest)
        self.assertEqual(manifest["creator"]["handle"], "elena_dance")


class YouthRingFencingTestCase(TestCase):
    """
    Test Vector 4: dep.bracket Discovery Ring-Fencing (OMNI-CREATOR-SPEC-V1 §4.1, §6.4).
    """

    def setUp(self):
        self.piece_child_safe = ExhibitionPiece.objects.create(
            title="Children's Botanical Study",
            artist_handle="botanist",
            artist_name="Linnaeus",
            medium=MediumChoices.ILLUSTRATION,
            blossom_sha256="1111111111111111111111111111111111111111111111111111111111111111",
            blossom_url="https://blossom.iyou.me/download/1111111111111111111111111111111111111111111111111111111111111111",
            mime_type="image/png",
            is_child_safe=True,
            has_content_warning=False,
        )
        self.piece_standard = ExhibitionPiece.objects.create(
            title="Urban Twilight",
            artist_handle="city_eye",
            artist_name="Camille",
            medium=MediumChoices.PHOTOGRAPHY,
            blossom_sha256="2222222222222222222222222222222222222222222222222222222222222222",
            blossom_url="https://blossom.iyou.me/download/2222222222222222222222222222222222222222222222222222222222222222",
            mime_type="image/jpeg",
            is_child_safe=False,
            has_content_warning=False,
        )
        self.piece_warning = ExhibitionPiece.objects.create(
            title="Gothic Shadows",
            artist_handle="dark_muse",
            artist_name="Edgar",
            medium=MediumChoices.COLLAGE,
            blossom_sha256="3333333333333333333333333333333333333333333333333333333333333333",
            blossom_url="https://blossom.iyou.me/download/3333333333333333333333333333333333333333333333333333333333333333",
            mime_type="image/png",
            is_child_safe=False,
            has_content_warning=True,
            content_warning_text="Disturbing macabre imagery",
        )

    def test_u14_ring_fencing_filters_strictly_child_safe(self):
        qs = filter_pieces_for_bracket(ExhibitionPiece.objects.all(), "U14")
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), self.piece_child_safe)
        self.assertFalse(is_search_permitted_for_bracket("U14"))

    def test_u14_u18_ring_fencing_excludes_content_warnings(self):
        qs = filter_pieces_for_bracket(ExhibitionPiece.objects.all(), "U14_U18")
        self.assertEqual(qs.count(), 2)
        self.assertIn(self.piece_child_safe, qs)
        self.assertIn(self.piece_standard, qs)
        self.assertNotIn(self.piece_warning, qs)
        self.assertTrue(is_search_permitted_for_bracket("U14_U18"))

    def test_adult_ring_fencing_allows_all(self):
        qs = filter_pieces_for_bracket(ExhibitionPiece.objects.all(), "ADULT")
        self.assertEqual(qs.count(), 3)
        self.assertIn(self.piece_warning, qs)
        self.assertTrue(is_search_permitted_for_bracket("ADULT"))


class AntiAlgorithmAndAntiNoiseInvariantTestCase(TestCase):
    """
    Asserts zero algorithmic recommendations, zero like buttons, and zero comments.
    Conforms to OMNI-CREATOR-SPEC-V1 §2.2 & §5.3.
    """

    def setUp(self):
        self.client = Client()
        self.piece = ExhibitionPiece.objects.create(
            title="Sovereign Solstice",
            artist_handle="elena_dance",
            artist_name="Elena Rostova",
            medium=MediumChoices.DANCE_REEL,
            blossom_sha256="4444444444444444444444444444444444444444444444444444444444444444",
            blossom_url="https://blossom.iyou.me/download/4444444444444444444444444444444444444444444444444444444444444444",
            mime_type="video/mp4",
            dimensions="1920x1080",
            description="Pure motion choreography recorded in Illinois studio.",
            is_child_safe=True,
        )
        self.collection = ExhibitionCollection.objects.create(
            title="Contemporary Movement",
            slug="contemporary-movement",
            curator_did="did:key:z6MkhaXgBZDvotDkL5257faiztiGiC2QtKLGpbnnEGta2doK",
            description="Curated retrospective on contemporary movement arts.",
        )
        self.collection.pieces.add(self.piece)

    def test_gallery_view_anti_noise_invariants(self):
        response = self.client.get(reverse("gallery"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8").lower()

        # Zero comment forms or inputs
        self.assertNotIn("comment", content)
        self.assertNotIn("leave a reply", content)
        self.assertNotIn("reply form", content)

        # Zero likes / reaction counters
        self.assertNotIn("like count", content)
        self.assertNotIn("thumbs-up", content)
        self.assertNotIn("heart-btn", content)

        # Zero algorithmic feeds / trending widgets
        self.assertNotIn("trending", content)
        self.assertNotIn("for you", content)
        self.assertNotIn("recommended for you", content)
        self.assertNotIn("algorithmic recommendation", content)
        self.assertNotIn("algorithm feed", content)

    @patch("apps.core.views.fetch_clar_artist_manifest")
    def test_piece_detail_view_studio_lighting_and_lightbox(self, mock_clar):
        mock_clar.return_value = {
            "version": "1.0.0",
            "creator": {
                "handle": "elena_dance",
                "canonical_name": "Elena Rostova",
                "is_verified": True,
                "taxonomy": {"consensus_tags": ["contemporary", "choreography"]},
            },
        }
        response = self.client.get(reverse("piece_detail", kwargs={"pk": self.piece.id}))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")

        # Studio lighting modes
        self.assertIn("Dark Gallery", content)
        self.assertIn("Neutral Studio", content)
        self.assertIn("White Cube", content)
        self.assertIn("setGalleryLighting", content)

        # Pan-and-zoom lightbox inspection
        self.assertIn("openLightbox", content)
        self.assertIn("zoomIn", content)
        self.assertIn("zoomOut", content)
        self.assertIn("lightbox-modal", content)

        # Archival Provenance card with clar link
        self.assertIn("clar.iyou.me/@elena_dance", content)
        self.assertIn("4444444444444444444444444444444444444444444444444444444444444444", content)

        # Zero comments or discussion forms
        lower_content = content.lower()
        self.assertNotIn("post a comment", lower_content)
        self.assertNotIn("comment section", lower_content)
        self.assertNotIn("add a comment", lower_content)

    @patch("apps.core.views.fetch_clar_artist_manifest")
    def test_exhibit_artifact_view_form_and_submission(self, mock_clar):
        mock_clar.return_value = None
        # GET exhibit page
        res = self.client.get(reverse("exhibit_artifact"))
        self.assertEqual(res.status_code, 200)

        # POST manual exhibit metadata
        post_data = {
            "title": "Abstract Prism",
            "artist_handle": "prism_maker",
            "artist_name": "Ada Lovelace",
            "medium": MediumChoices.ILLUSTRATION,
            "blossom_sha256": "5555555555555555555555555555555555555555555555555555555555555555",
            "blossom_url": "https://blossom.iyou.me/download/5555555555555555555555555555555555555555555555555555555555555555",
            "mime_type": "image/png",
            "dimensions": "3840x2160",
            "license_label": "CC-BY-4.0",
            "description": "Algorithmic geometry in vector space.",
            "is_child_safe": "on",
        }
        res_post = self.client.post(reverse("exhibit_artifact"), post_data)
        self.assertEqual(res_post.status_code, 302)

        test_sha = "5" * 64
        created = ExhibitionPiece.objects.filter(blossom_sha256=test_sha).first()
        self.assertIsNotNone(created)
        self.assertEqual(created.title, "Abstract Prism")
        self.assertTrue(created.is_child_safe)

    @patch("apps.core.views.fetch_clar_artist_manifest")
    def test_artist_gallery_view(self, mock_clar):
        mock_clar.return_value = {
            "creator": {"canonical_name": "Elena Rostova", "taxonomy": {"pillar": "Arts"}}
        }
        res = self.client.get(reverse("artist_gallery", kwargs={"handle": "elena_dance"}))
        self.assertEqual(res.status_code, 200)
        content = res.content.decode("utf-8")
        self.assertIn("@elena_dance", content)
        self.assertIn("Sovereign Solstice", content)

    def test_collection_views(self):
        # List
        res = self.client.get(reverse("collection_list"))
        self.assertEqual(res.status_code, 200)
        self.assertIn("Contemporary Movement", res.content.decode("utf-8"))

        # Detail
        res = self.client.get(reverse("collection_detail", kwargs={"slug": self.collection.slug}))
        self.assertEqual(res.status_code, 200)
        self.assertIn("Contemporary Movement", res.content.decode("utf-8"))
        self.assertIn("Sovereign Solstice", res.content.decode("utf-8"))

    def test_pwa_endpoints(self):
        manifest_res = self.client.get(reverse("pwa_manifest"))
        self.assertEqual(manifest_res.status_code, 200)
        self.assertIn("iyou_muse", manifest_res.content.decode("utf-8"))

        sw_res = self.client.get(reverse("pwa_sw"))
        self.assertEqual(sw_res.status_code, 200)
        self.assertIn("iyou-muse-cache", sw_res.content.decode("utf-8"))

    def test_youth_ring_fence_blocks_piece_detail_for_u14(self):
        unsafe_piece = ExhibitionPiece.objects.create(
            title="Adult Art Exhibition",
            artist_handle="avant_garde",
            artist_name="Avant",
            medium=MediumChoices.ILLUSTRATION,
            blossom_sha256="6666666666666666666666666666666666666666666666666666666666666666",
            blossom_url="https://blossom.iyou.me/download/6666666666666666666666666666666666666666666666666666666666666666",
            mime_type="image/png",
            is_child_safe=False,
            has_content_warning=True,
            content_warning_text="Mature themes",
        )

        rf = RequestFactory()
        req = rf.get(reverse("piece_detail", kwargs={"pk": unsafe_piece.id}))
        user = get_user_model().objects.create_user(username="u14_minor")
        user.claims = {"dep.bracket": "U14"}
        req.user = user

        res = piece_detail_view(req, pk=unsafe_piece.id)
        self.assertEqual(res.status_code, 403)
        self.assertIn("Restricted by Youth Ring-Fence", res.content.decode("utf-8"))

    @patch("apps.core.views.fetch_clar_artist_manifest")
    def test_exhibit_option_a_with_clar_handle_autofill(self, mock_clar):
        mock_clar.return_value = {
            "creator": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "handle": "elena_dance",
                "canonical_name": "Elena Rostova",
                "did": "did:key:z6MkhaXgBZDvotDkL5257faiztiGiC2QtKLGpbnnEGta2doK",
                "is_verified": True,
            }
        }
        sha = "7" * 64
        post_data = {
            "title": "Choreographic Sketch",
            "artist_handle": "elena_dance",
            # artist_name left empty to test server auto-fill
            "artist_name": "",
            "medium": MediumChoices.DANCE_REEL,
            # blossom_sha256 left empty to test URL hash extraction
            "blossom_sha256": "",
            "blossom_url": f"https://blossom.iyou.me/download/{sha}",
            "dimensions": "1920x1080",
            "license_label": "CC0-1.0",
            "description": "Studio movement captured at 60fps.",
            "is_child_safe": "on",
        }
        res = self.client.post(reverse("exhibit_artifact"), post_data)
        self.assertEqual(res.status_code, 302)

        created = ExhibitionPiece.objects.filter(blossom_sha256=sha).first()
        self.assertIsNotNone(created)
        self.assertEqual(created.title, "Choreographic Sketch")
        self.assertEqual(created.artist_handle, "elena_dance")
        self.assertEqual(created.artist_name, "Elena Rostova")
        self.assertEqual(
            created.artist_did,
            "did:key:z6MkhaXgBZDvotDkL5257faiztiGiC2QtKLGpbnnEGta2doK",
        )
        self.assertEqual(str(created.clar_creator_id), "550e8400-e29b-41d4-a716-446655440000")
        self.assertEqual(created.medium, MediumChoices.DANCE_REEL)
        self.assertEqual(created.mime_type, "video/mp4")

    @patch("apps.core.views.fetch_clar_artist_manifest")
    def test_exhibit_option_b_kind_1063_json(self, mock_clar):
        mock_clar.return_value = {
            "creator": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "handle": "elena_dance",
                "canonical_name": "Elena Rostova",
                "did": "did:key:z6MkhaXgBZDvotDkL5257faiztiGiC2QtKLGpbnnEGta2doK",
            }
        }
        sha = "8" * 64
        import json

        kind_1063_payload = {
            "kind": 1063,
            "pubkey": "3bf0c63fcb93463407af97b5e0903dcc3cedb50a4d429cb7381d30528f374f3c",
            "created_at": 1774185600,
            "tags": [
                ["url", f"https://blossom.iyou.me/download/{sha}"],
                ["m", "image/png"],
                ["x", sha],
                ["dim", "3840x2160"],
                ["summary", "Kind 1063 Masterwork"],
                ["t", "illustration"],
                ["i", "clar:550e8400-e29b-41d4-a716-446655440000"],
            ],
            "content": "Artwork description from Nostr Kind 1063.",
        }

        post_data = {
            "kind_1063_json": json.dumps(kind_1063_payload),
            "artist_handle": "elena_dance",
            "is_child_safe": "on",
        }
        res = self.client.post(reverse("exhibit_artifact"), post_data)
        self.assertEqual(res.status_code, 302)

        created = ExhibitionPiece.objects.filter(blossom_sha256=sha).first()
        self.assertIsNotNone(created)
        self.assertEqual(created.title, "Kind 1063 Masterwork")
        self.assertEqual(created.artist_name, "Elena Rostova")
        self.assertEqual(created.dimensions, "3840x2160")
        self.assertEqual(created.description, "Artwork description from Nostr Kind 1063.")

    @patch("apps.core.views.fetch_clar_artist_manifest")
    def test_clar_creator_lookup_api_endpoint(self, mock_clar):
        # Found
        mock_clar.return_value = {
            "creator": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "handle": "elena_dance",
                "canonical_name": "Elena Rostova",
                "did": "did:key:test1234",
                "is_verified": True,
            }
        }
        res = self.client.get(reverse("clar_creator_lookup", kwargs={"handle": "elena_dance"}))
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["found"])
        self.assertEqual(data["canonical_name"], "Elena Rostova")

        # Not found
        mock_clar.return_value = None
        res_404 = self.client.get(
            reverse("clar_creator_lookup", kwargs={"handle": "nonexistent"})
        )
        self.assertEqual(res_404.status_code, 404)
        data_404 = res_404.json()
        self.assertFalse(data_404["found"])

    def test_environment_aware_clar_base_url_setting(self):
        from django.conf import settings

        # In testing/debug mode without override, it defaults to port 8004
        self.assertIn("8004", settings.CLAR_BASE_URL)


class BrandAssetSuiteTestCase(TestCase):
    """
    Validates dual light/dark Libra+Eye branding, multi-res favicons, and PWA suite.
    Conforms to BRAND_ASSET_STANDARDIZATION_SPEC.md and STANDARD_UI_SPECIFICATION.md.
    """

    def setUp(self):
        from django.conf import settings

        self.static_img = settings.BASE_DIR / "static" / "img"
        self.docs_assets = settings.BASE_DIR / "docs" / "assets"
        self.client = Client()

    def test_archived_source_files_exist(self):
        self.assertTrue((self.docs_assets / "muse_logo_light_source.jpeg").exists())
        self.assertTrue((self.docs_assets / "muse_logo_dark_source.jpeg").exists())

    def test_generated_brand_assets_dimensions(self):
        from PIL import Image

        assets = {
            "logo_square_light.png": (512, 512),
            "logo_square_dark.png": (512, 512),
            "logo_square.png": (512, 512),
            "logo_square_sm.png": (128, 128),
            "icon-192.png": (192, 192),
            "icon-512.png": (512, 512),
        }
        for name, expected_size in assets.items():
            path = self.static_img / name
            self.assertTrue(path.exists(), f"Missing brand asset {name}")
            with Image.open(path) as img:
                self.assertEqual(
                    img.size,
                    expected_size,
                    f"Wrong size for {name}: {img.size} != {expected_size}",
                )

        favicon_path = self.static_img / "favicon.ico"
        self.assertTrue(favicon_path.exists())

    def test_dual_theme_reactive_logos_rendered_in_header_and_footer(self):
        response = self.client.get(reverse("gallery"))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")

        # Layer 1 Header theme-reactive images
        self.assertIn('src="/static/img/logo_square_light.png"', content)
        self.assertIn('src="/static/img/logo_square_dark.png"', content)
        self.assertIn("block dark:hidden", content)
        self.assertIn("hidden dark:block", content)

        # Layer 3 Footer mascot presentation
        self.assertIn("rounded-2xl object-cover shadow-md", content)
        self.assertIn("rounded-2xl object-cover shadow-lg", content)

    def test_logo_square_light_mode_master_fallback(self):
        """Verifies logo_square.png is generated from crisp light-mode emblem."""
        light_path = self.static_img / "logo_square_light.png"
        master_path = self.static_img / "logo_square.png"
        self.assertEqual(light_path.read_bytes(), master_path.read_bytes())

    def test_root_favicon_manifest_and_sw_endpoints(self):
        """Verifies root routes for favicon.ico, manifest.json, and sw.js."""
        fav_res = self.client.get("/favicon.ico")
        self.assertEqual(fav_res.status_code, 200)
        self.assertEqual(fav_res["Content-Type"], "image/x-icon")

        manifest_res = self.client.get("/manifest.json")
        self.assertEqual(manifest_res.status_code, 200)
        self.assertIn("application/manifest+json", manifest_res["Content-Type"])
        self.assertIn("iyou_muse", manifest_res.content.decode("utf-8"))

        sw_res = self.client.get("/sw.js")
        self.assertEqual(sw_res.status_code, 200)
        self.assertIn("application/javascript", sw_res["Content-Type"])
        self.assertEqual(sw_res.get("Service-Worker-Allowed"), "/")
        self.assertIn("iyou-muse-cache-v1", sw_res.content.decode("utf-8"))

    def test_zero_flash_theme_and_pwa_head_tags(self):
        """Verifies zero-flash theme script, head links, and service worker registration."""
        response = self.client.get(reverse("gallery"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")

        self.assertIn("localStorage.getItem('iyou_theme')", html)
        self.assertIn('<link rel="icon" type="image/x-icon" href="/static/img/favicon.ico">', html)
        self.assertIn(
            '<link rel="apple-touch-icon" sizes="192x192" href="/static/img/icon-192.png">',
            html,
        )
        self.assertIn('<link rel="manifest" href="/manifest.json">', html)
        self.assertIn('<meta name="theme-color" content="#6366F1">', html)
        self.assertIn('src="/static/js/theme.js"', html)
        self.assertIn("navigator.serviceWorker.register('/sw.js'", html)



class HealthProbeTestCase(TestCase):
    """Cluster liveness and readiness probe verification."""

    def test_healthz_endpoint(self):
        response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["app"], "muse")
        self.assertEqual(data["database"], "connected")

        alias_resp = self.client.get("/health/")
        self.assertEqual(alias_resp.status_code, 200)
        self.assertEqual(alias_resp.json()["status"], "ok")


