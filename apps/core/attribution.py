"""
Blossom Kind 1063 & iyou_clar Attribution Bridge.
Conforms strictly to OMNI-CREATOR-SPEC-V1 (§3.2, §3.3, §5.3, §6.3).
"""

from __future__ import annotations

import hashlib
import logging
import re
import uuid
from typing import Any
from urllib.parse import urlparse

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

HEX_64_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")


def verify_blossom_payload(payload_bytes: bytes, expected_sha256: str) -> bool:
    """
    Asserts that the SHA-256 hash of payload_bytes strictly matches expected_sha256
    per OMNI-CREATOR-SPEC-V1 §6.3 Test Vector 3.
    Raises ValueError("BLOSSOM_INTEGRITY_MISMATCH") if mismatched.
    """
    if not payload_bytes or not expected_sha256:
        raise ValueError("BLOSSOM_INTEGRITY_MISMATCH")

    computed = hashlib.sha256(payload_bytes).hexdigest().lower()
    expected = expected_sha256.strip().lower()
    if computed != expected:
        raise ValueError("BLOSSOM_INTEGRITY_MISMATCH")
    return True


def parse_kind_1063_metadata(event_dict: dict[str, Any]) -> dict[str, Any]:
    """
    Parses and validates a Nostr Kind 1063 (NIP-94 File Metadata Event) dictionary.
    Extracts 'url', 'm', 'x' SHA-256 hash, 'dim', 'summary', 't' tags, and 'i' 'clar:<uuid>'.

    Conforms to OMNI-CREATOR-SPEC-V1 §3.3 & §6.3.
    Raises ValueError("BLOSSOM_INTEGRITY_MISMATCH") if 'x' tag is missing or invalid.
    """
    if not isinstance(event_dict, dict):
        raise ValueError("BLOSSOM_INTEGRITY_MISMATCH")

    # In Kind 1063 events, kind should be 1063 if present
    if "kind" in event_dict and event_dict["kind"] != 1063:
        raise ValueError("BLOSSOM_INTEGRITY_MISMATCH")

    tags = event_dict.get("tags")
    if not isinstance(tags, list):
        raise ValueError("BLOSSOM_INTEGRITY_MISMATCH")

    x_hash = None
    ox_hash = None
    url = None
    mime_type = ""
    dimensions = ""
    summary = ""
    tag_list: list[str] = []
    clar_creator_id = None
    file_size = None

    for item in tags:
        if not isinstance(item, (list, tuple)) or len(item) < 2:
            continue
        key = str(item[0]).strip()
        val = str(item[1]).strip()

        if key == "x":
            x_hash = val
        elif key == "ox":
            ox_hash = val
        elif key == "url":
            url = val
        elif key == "m":
            mime_type = val
        elif key == "dim":
            dimensions = val
        elif key == "summary":
            summary = val
        elif key == "size":
            try:
                file_size = int(val)
            except (ValueError, TypeError):
                pass
        elif key == "t":
            tag_list.append(val)
        elif key == "i":
            # clar:<uuid> reference
            if val.startswith("clar:"):
                uuid_str = val.split("clar:", 1)[1].strip()
                try:
                    clar_creator_id = str(uuid.UUID(uuid_str))
                except (ValueError, TypeError):
                    clar_creator_id = None

    # Assertion: tag 'x' must be present and a 64-character hex SHA-256
    if not x_hash or not HEX_64_PATTERN.match(x_hash):
        raise ValueError("BLOSSOM_INTEGRITY_MISMATCH")

    # URL is required for Blossom download
    if not url:
        raise ValueError("BLOSSOM_INTEGRITY_MISMATCH")

    # Verify if URL path embeds a 64-hex hash, it must match tag 'x'
    parsed_url = urlparse(url)
    path_segments = [seg for seg in parsed_url.path.split("/") if seg]
    for seg in path_segments:
        if HEX_64_PATTERN.match(seg) and seg.lower() != x_hash.lower():
            raise ValueError("BLOSSOM_INTEGRITY_MISMATCH")

    normalized_x = x_hash.lower()

    return {
        "nostr_event_id": str(event_dict.get("id", "")).strip(),
        "pubkey": str(event_dict.get("pubkey", "")).strip(),
        "created_at": event_dict.get("created_at"),
        "blossom_sha256": normalized_x,
        "blossom_original_sha256": ox_hash.lower() if ox_hash else None,
        "blossom_url": url,
        "mime_type": mime_type or "image/png",
        "dimensions": dimensions or "1920x1080",
        "summary": summary,
        "tags": tag_list,
        "clar_creator_id": clar_creator_id,
        "file_size": file_size,
        "content": str(event_dict.get("content", "")).strip(),
    }


def fetch_clar_artist_manifest(handle: str, base_url: str | None = None) -> dict[str, Any] | None:
    """
    Queries GET <CLAR_BASE_URL>/api/v1/creators/by-handle/@<handle>/manifest.json
    per OMNI-CREATOR-SPEC-V1 §3.1 & §5.1.
    CLAR_BASE_URL defaults to settings.CLAR_BASE_URL (https://clar.iyou.me),
    overridable to local/cluster endpoints.
    """
    clean_handle = handle.lstrip("@").strip()
    if not clean_handle:
        return None

    root = (
        base_url.rstrip("/")
        if base_url
        else getattr(settings, "CLAR_BASE_URL", "https://clar.iyou.me").rstrip("/")
    )
    endpoint = f"{root}/api/v1/creators/by-handle/@{clean_handle}/manifest.json"

    try:
        response = requests.get(
            endpoint,
            headers={"Accept": "application/json"},
            timeout=5,
        )
        if response.status_code == 200:
            return response.json()
        logger.warning(
            "Clar manifest returned HTTP %s for @%s: %s",
            response.status_code,
            clean_handle,
            response.text[:200],
        )
    except Exception as exc:
        logger.warning(
            "Error fetching Clar manifest for @%s from %s: %s",
            clean_handle,
            endpoint,
            exc,
        )

    return None
