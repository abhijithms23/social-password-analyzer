from django.apps import AppConfig
from django.db.models.signals import post_migrate


class AnalyzerConfig(AppConfig):
    name = "analyzer"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from .roles import create_roles, ensure_superuser

        post_migrate.connect(create_roles, sender=self)
        post_migrate.connect(ensure_superuser, sender=self)
