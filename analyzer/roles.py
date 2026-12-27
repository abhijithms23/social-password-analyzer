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
