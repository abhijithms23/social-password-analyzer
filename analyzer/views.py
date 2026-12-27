import json
from datetime import timedelta

from django.db import transaction
from django.db.models import F, Sum
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .constants import STRENGTH_CHOICES, WEAKNESS_CHOICES
from .models import Analytics, ApplicationSettings, Platform, WeaknessStat
from .serializers import ValidationError, validate_analysis


def analytics_enabled():
    return ApplicationSettings.get("analytics_enabled", "true").strip().lower() != "false"


def site_context(request):
    return {
        "announcement": ApplicationSettings.get("site_announcement"),
        "analytics_enabled": analytics_enabled(),
    }


# ---------- Pages ----------
def index(request):
    return render(request, "index.html", {"platforms": Platform.objects.filter(is_active=True)})


@ensure_csrf_cookie
def analyzer(request):
    platforms = list(Platform.objects.filter(is_active=True))
    slugs = [p.slug for p in platforms]
    selected = request.GET.get("platform")
    if selected not in slugs:
        selected = slugs[0] if slugs else ""
    return render(request, "analyzer.html", {"platforms": platforms, "selected": selected})


def dashboard(request):
    return render(request, "dashboard.html")


# ---------- API ----------
@require_GET
@never_cache
def health(request):
    try:
        Platform.objects.exists()
    except Exception:
        return JsonResponse({"status": "error"}, status=503)
    return JsonResponse({"status": "ok"})


@require_GET
def platforms(request):
    data = list(Platform.objects.filter(is_active=True).values("name", "slug"))
    return JsonResponse({"platforms": data})


def bump(model, **bucket):
    row, _ = model.objects.get_or_create(**bucket)
    model.objects.filter(pk=row.pk).update(count=F("count") + 1)


@require_POST
def record_analysis(request):
    if request.content_type != "application/json":
        return JsonResponse({"error": "Content-Type must be application/json."}, status=415)
    if len(request.body) > 1024:
        return JsonResponse({"error": "Request too large."}, status=413)
    try:
        data = validate_analysis(json.loads(request.body))
    except (ValueError, RecursionError):
        return JsonResponse({"error": "Invalid JSON."}, status=400)
    except ValidationError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    platform = Platform.objects.filter(slug=data["platform"], is_active=True).first()
    if platform is None:
        return JsonResponse({"error": "Invalid platform."}, status=400)
    if not analytics_enabled():
        return JsonResponse({"recorded": False})

    today = timezone.localdate()
    with transaction.atomic():
        bump(Analytics, platform=platform, strength_category=data["strength_category"], analysis_date=today)
        for weakness in data["weaknesses"]:
            bump(WeaknessStat, weakness=weakness, analysis_date=today)
    return JsonResponse({"recorded": True}, status=201)


def totals(queryset, field):
    return {r[field]: r["total"] for r in queryset.values(field).annotate(total=Sum("count")).order_by()}


@require_GET
@never_cache
def stats(request):
    rows = Analytics.objects.all()
    by_platform = totals(rows, "platform__slug")
    by_strength = totals(rows, "strength_category")
    by_weakness = totals(WeaknessStat.objects.all(), "weakness")

    today = timezone.localdate()
    days = [today - timedelta(days=n) for n in range(13, -1, -1)]
    daily = totals(rows.filter(analysis_date__gte=days[0]), "analysis_date")

    return JsonResponse({
        "total": sum(by_strength.values()),
        "platforms": [{"label": p.name, "value": by_platform.get(p.slug, 0)} for p in Platform.objects.all()],
        "strengths": [{"key": k, "label": v, "value": by_strength.get(k, 0)} for k, v in STRENGTH_CHOICES],
        "daily": [{"date": d.isoformat(), "value": daily.get(d, 0)} for d in days],
        "weaknesses": sorted(
            ({"label": v, "value": by_weakness.get(k, 0)} for k, v in WEAKNESS_CHOICES),
            key=lambda item: -item["value"],
        ),
    })
