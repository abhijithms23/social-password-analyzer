"""No model here holds a password, username or credential."""
from django.db import models

from .constants import STRENGTH_CHOICES, WEAKNESS_CHOICES


class Platform(models.Model):
    name = models.CharField(max_length=50)
    slug = models.SlugField(unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class Analytics(models.Model):
    """One row per (platform, strength, day) with a running total."""

    platform = models.ForeignKey(Platform, on_delete=models.PROTECT, related_name="analytics")
    strength_category = models.CharField(max_length=12, choices=STRENGTH_CHOICES)
    analysis_date = models.DateField()
    count = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name_plural = "analytics"
        ordering = ["-analysis_date", "platform_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["platform", "strength_category", "analysis_date"], name="unique_daily_bucket"
            )
        ]

    def __str__(self):
        return f"{self.platform} / {self.get_strength_category_display()} / {self.analysis_date}"


class WeaknessStat(models.Model):
    """Daily totals per weakness, deliberately not linked to platform or strength."""

    weakness = models.CharField(max_length=20, choices=WEAKNESS_CHOICES)
    analysis_date = models.DateField()
    count = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "weakness statistic"
        ordering = ["-analysis_date"]
        constraints = [
            models.UniqueConstraint(fields=["weakness", "analysis_date"], name="unique_daily_weakness")
        ]

    def __str__(self):
        return f"{self.get_weakness_display()} / {self.analysis_date}"


class ApplicationSettings(models.Model):
    SETTING_CHOICES = [
        ("site_announcement", "Site announcement (banner text, blank to hide)"),
        ("analytics_enabled", "Anonymous analytics enabled (true / false)"),
    ]

    setting_name = models.CharField(max_length=50, unique=True, choices=SETTING_CHOICES)
    setting_value = models.CharField(max_length=300, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "application setting"

    def __str__(self):
        return self.get_setting_name_display()

    @classmethod
    def get(cls, name, default=""):
        row = cls.objects.filter(setting_name=name).first()
        return row.setting_value if row else default
