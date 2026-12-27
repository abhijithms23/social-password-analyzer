# The only values the API will accept or the database will store.
PLATFORM_SLUGS = ("instagram", "tiktok", "facebook")

STRENGTH_CHOICES = [
    ("very_weak", "Very Weak"),
    ("weak", "Weak"),
    ("medium", "Medium"),
    ("strong", "Strong"),
    ("very_strong", "Very Strong"),
]

WEAKNESS_CHOICES = [
    ("too_short", "Shorter than 12 characters"),
    ("low_variety", "Little character variety"),
    ("common", "Common password or word"),
    ("repeated", "Repeated characters"),
    ("sequence", "Sequences or keyboard patterns"),
    ("date", "Dates or years"),
]
