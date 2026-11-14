from django.contrib import admin

from apps.core.models import ExhibitionCollection, ExhibitionPiece


@admin.register(ExhibitionPiece)
class ExhibitionPieceAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "artist_handle",
        "artist_name",
        "medium",
        "blossom_sha256",
        "is_child_safe",
        "has_content_warning",
        "created_at",
    )
    list_filter = ("medium", "is_child_safe", "has_content_warning", "created_at")
    search_fields = ("title", "artist_handle", "artist_name", "blossom_sha256", "artist_did")
    readonly_fields = ("id", "created_at")


@admin.register(ExhibitionCollection)
class ExhibitionCollectionAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "curator_did", "created_at")
    search_fields = ("title", "slug", "curator_did")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("pieces",)
    readonly_fields = ("id", "created_at")
