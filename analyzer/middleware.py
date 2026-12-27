import hashlib

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse

CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)


class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.headers.setdefault("Content-Security-Policy", CSP)
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return response


class RateLimitMiddleware:
    """Fixed-window limit per IP, held in memory only (never written to the database)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        for prefix, (limit, window) in settings.RATE_LIMITS.items():
            # Only login attempts (POST) count against the admin limit.
            if request.path.startswith(prefix) and (prefix == "/api/" or request.method == "POST"):
                ip = request.META.get("REMOTE_ADDR", "")
                key = "rl:" + hashlib.sha256(f"{prefix}{ip}{settings.SECRET_KEY}".encode()).hexdigest()
                cache.add(key, 0, window)
                try:
                    hits = cache.incr(key)
                except ValueError:  # expired between add and incr
                    hits = 1
                    cache.set(key, 1, window)
                if hits > limit:
                    response = JsonResponse({"error": "Too many requests. Please try again later."}, status=429)
                    response["Retry-After"] = str(window)
                    return response
        return self.get_response(request)
