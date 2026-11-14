import uuid

from django.db import models
from django.utils import timezone


class MediumChoices(models.TextChoices):
    ILLUSTRATION = "illustration", "Illustration"
    COLLAGE = "collage", "Collage"
    ANIMATION = "animation", "Animation"
    PHOTOGRAPHY = "photography", "Photography"
    DANCE_REEL = "dance_reel", "Dance Reel"
    MIXED_MEDIA = "mixed_media", "Mixed Media"


class ExhibitionPiece(models.Model):
    """
    Zero-Custody Archival Exhibition Piece (OMNI-CREATOR-SPEC-V1 §2.2, §4.2).
    Stores strictly cryptographic hashes, Blossom BUD-01 URLs, and provenance metadata.
    Strictly zero binary files stored in database or application disk.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clar_creator_id = models.UUIDField(null=True, blank=True, db_index=True)
    artist_handle = models.SlugField(max_length=100, db_index=True)
    artist_name = models.CharField(max_length=255)
    artist_did = models.CharField(max_length=255, blank=True)
    nostr_event_id = models.CharField(max_length=64, blank=True)
    title = models.CharField(max_length=255)
    medium = models.CharField(
        max_length=50,
        choices=MediumChoices.choices,
        default=MediumChoices.ILLUSTRATION,
        db_index=True,
    )
    blossom_sha256 = models.CharField(max_length=64, db_index=True)
    blossom_url = models.URLField(max_length=1024)
    mime_type = models.CharField(max_length=100)
    dimensions = models.CharField(max_length=50, blank=True, default="1920x1080")
    license_label = models.CharField(max_length=100, default="All Rights Reserved")
    description = models.TextField(blank=True)
    is_child_safe = models.BooleanField(default=False, db_index=True)
    has_content_warning = models.BooleanField(default=False, db_index=True)
    content_warning_text = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Exhibition Piece"
        verbose_name_plural = "Exhibition Pieces"

    def __str__(self) -> str:
        return f"{self.title} by @{self.artist_handle} ({self.get_medium_display()})"


class ExhibitionCollection(models.Model):
    """
    Curated Exhibition Collection grouping archival pieces (OMNI-CREATOR-SPEC-V1 §2.2).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.SlugField(max_length=120, unique=True)
    title = models.CharField(max_length=255)
    curator_did = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    pieces = models.ManyToManyField(ExhibitionPiece, related_name="collections", blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Exhibition Collection"
        verbose_name_plural = "Exhibition Collections"

    def __str__(self) -> str:
        return f"{self.title} ({self.slug})"
