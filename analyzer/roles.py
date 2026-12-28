"""Role-based permissions: two admin groups, created automatically on migrate."""

ROLES = {
    "Analytics Viewer": ["view_analytics", "view_weaknessstat", "view_platform"],
    "Site Manager": [
        "view_analytics", "view_weaknessstat",
        "view_platform", "add_platform", "change_platform",
        "view_applicationsettings", "add_applicationsettings", "change_applicationsettings",
    ],
}


def create_roles(sender, **kwargs):
    from django.contrib.auth.models import Group, Permission

    for name, codenames in ROLES.items():
        group, _ = Group.objects.get_or_create(name=name)
        group.permissions.set(
            Permission.objects.filter(content_type__app_label="analyzer", codename__in=codenames)
        )


def ensure_superuser(sender, **kwargs):
    """Create an initial superuser from DJANGO_SUPERUSER_* env vars if absent."""
    import os
    from django.contrib.auth import get_user_model

    username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
    password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
    email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
    if not username or not password:
        return
    User = get_user_model()
    if not User.objects.filter(username=username).exists():
        User.objects.create_superuser(username=username, email=email, password=password)
