from django.conf import settings

from apps.core.guard import get_user_dep_bracket, is_search_permitted_for_bracket


def muse_context(request):
    """Ecosystem context processor for iyou_muse."""
    dep_bracket = get_user_dep_bracket(request)
    is_u14 = dep_bracket == "U14"
    is_u14_u18 = dep_bracket == "U14_U18"
    is_dependent_youth = is_u14 or is_u14_u18
    can_search = is_search_permitted_for_bracket(dep_bracket)

    return {
        "satellite_slug": getattr(settings, "SATELLITE_SLUG", "muse"),
        "satellite_name": getattr(settings, "SATELLITE_NAME", "iyou_muse"),
        "satellite_color": getattr(settings, "MUSE_ACCENT_COLOR", "indigo"),
        "accent_hex": getattr(settings, "MUSE_ACCENT_HEX", "#6366F1"),
        "clar_base_url": getattr(settings, "CLAR_BASE_URL", "https://clar.iyou.me"),
        "dep_bracket": dep_bracket,
        "is_u14": is_u14,
        "is_u14_u18": is_u14_u18,
        "is_dependent_youth": is_dependent_youth,
        "can_search": can_search,
    }
