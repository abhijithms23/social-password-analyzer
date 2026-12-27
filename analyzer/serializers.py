"""Strict input validation. Plain Python: Django REST Framework is not needed."""
from .constants import PLATFORM_SLUGS, STRENGTH_CHOICES, WEAKNESS_CHOICES

ALLOWED_FIELDS = {"platform", "strength_category", "weaknesses"}
STRENGTHS = {key for key, _ in STRENGTH_CHOICES}
WEAKNESSES = {key for key, _ in WEAKNESS_CHOICES}


class ValidationError(Exception):
    pass


def validate_analysis(data):
    # Error messages are fixed strings so submitted content is never echoed or logged.
    if not isinstance(data, dict):
        raise ValidationError("Body must be a JSON object.")
    if set(data) - ALLOWED_FIELDS:
        # Rejects password, username and anything else not on the list.
        raise ValidationError("Unexpected field in request.")

    platform = data.get("platform")
    strength = data.get("strength_category")
    weaknesses = data.get("weaknesses", [])

    if not isinstance(platform, str) or platform not in PLATFORM_SLUGS:
        raise ValidationError("Invalid platform.")
    if not isinstance(strength, str) or strength not in STRENGTHS:
        raise ValidationError("Invalid strength category.")
    if not isinstance(weaknesses, list) or not all(
        isinstance(w, str) and w in WEAKNESSES for w in weaknesses
    ):
        raise ValidationError("Invalid weaknesses.")

    return {"platform": platform, "strength_category": strength, "weaknesses": sorted(set(weaknesses))}
