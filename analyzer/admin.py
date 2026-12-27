from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.db.models import Sum

from .models import Analytics, ApplicationSettings, Platform, WeaknessStat


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Platform)
class PlatformAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "created_at")
    list_editable = ("is_active",)

    def get_readonly_fields(self, request, obj=None):
        return ("slug",) if obj else ()  # slugs are referenced by the front end

    def has_delete_permission(self, request, obj=None):
        return False  # deactivate instead, so statistics stay intact


class TotalMixin:
    """Shows the aggregate total of the filtered rows above the list."""

    change_list_template = "admin/analyzer/totals_change_list.html"

    def changelist_view(self, request, extra_context=None):
        response = super().changelist_view(request, extra_context)
        context = getattr(response, "context_data", None)
        if context and "cl" in context:
            context["total"] = context["cl"].queryset.aggregate(t=Sum("count"))["t"] or 0
        return response


@admin.register(Analytics)
class AnalyticsAdmin(TotalMixin, ReadOnlyAdmin):
    list_display = ("analysis_date", "platform", "strength_category", "count")
    list_filter = ("platform", "strength_category", "analysis_date")
    date_hierarchy = "analysis_date"


@admin.register(WeaknessStat)
class WeaknessStatAdmin(TotalMixin, ReadOnlyAdmin):
    list_display = ("analysis_date", "weakness", "count")
    list_filter = ("weakness", "analysis_date")


@admin.register(ApplicationSettings)
class ApplicationSettingsAdmin(admin.ModelAdmin):
    list_display = ("setting_name", "setting_value", "updated_at")


@admin.register(LogEntry)
class ActivityLogAdmin(ReadOnlyAdmin):
    """Application activity: who changed what in the admin."""

    list_display = ("action_time", "user", "content_type", "object_repr", "action_flag")
    list_filter = ("action_flag", "content_type")

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_module_permission(self, request):
        return request.user.is_superuser
