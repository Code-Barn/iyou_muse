"""
Youth Ring-Fencing and dep.bracket access guards.
Conforms strictly to OMNI-CREATOR-SPEC-V1 (§4.1, §6.4) and OMNI-DEP-GRAD-SPEC-V1.
"""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet


def get_user_dep_bracket(user_or_request: Any) -> str:
    """
    Extract dep.bracket claim from request, user, or session.
    Conforms to OMNI-CREATOR-SPEC-V1 §4.1 and OMNI-DEP-GRAD-SPEC-V1.
    Values: 'U14', 'U14_U18', 'ADULT'.
    """
    claims = {}
    if hasattr(user_or_request, "user"):
        request = user_or_request
        user = getattr(request, "user", None)
        if user and getattr(user, "is_authenticated", False):
            if hasattr(user, "claims") and isinstance(user.claims, dict):
                claims = user.claims
            elif hasattr(request, "session"):
                claims = request.session.get("oidc_claims", {}) or {}
        elif hasattr(request, "session"):
            claims = request.session.get("oidc_claims", {}) or {}
        if not claims and hasattr(user, "claims") and isinstance(user.claims, dict):
            claims = user.claims
    elif hasattr(user_or_request, "claims") and isinstance(user_or_request.claims, dict):
        claims = user_or_request.claims
    elif hasattr(user_or_request, "session"):
        claims = user_or_request.session.get("oidc_claims", {}) or {}

    bracket = claims.get("dep.bracket")
    if not bracket and hasattr(user_or_request, "session"):
        session = user_or_request.session
        bracket = session.get("dep.bracket") or session.get("dep_bracket")
    if not bracket:
        bracket = "ADULT"
    if bracket in ("U14_U18", "U14-U18"):
        return "U14_U18"
    if bracket == "U14":
        return "U14"
    return "ADULT"


def filter_pieces_for_bracket(queryset: QuerySet, bracket_or_request: Any) -> QuerySet:
    """
    Filter ExhibitionPiece QuerySet according to youth ring-fencing rules
    (OMNI-CREATOR-SPEC-V1 §4.1, §6.4 Test Vector 4):
    - U14: strictly is_child_safe=True
    - U14_U18: excludes has_content_warning=True
    - ADULT: unfiltered catalog
    """
    if isinstance(bracket_or_request, str):
        bracket = bracket_or_request
        if bracket in ("U14_U18", "U14-U18"):
            bracket = "U14_U18"
    else:
        bracket = get_user_dep_bracket(bracket_or_request)

    if bracket == "U14":
        return queryset.filter(is_child_safe=True)
    elif bracket == "U14_U18":
        return queryset.exclude(has_content_warning=True)
    return queryset


def is_search_permitted_for_bracket(bracket_or_request: Any) -> bool:
    """
    Uncurated search is strictly disabled for U14 accounts per OMNI-CREATOR-SPEC-V1 §4.1.
    """
    if isinstance(bracket_or_request, str):
        bracket = bracket_or_request
        if bracket in ("U14_U18", "U14-U18"):
            bracket = "U14_U18"
    else:
        bracket = get_user_dep_bracket(bracket_or_request)
    return bracket != "U14"
