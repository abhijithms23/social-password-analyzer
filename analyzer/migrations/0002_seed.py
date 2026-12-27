from django.db import migrations


def seed(apps, schema_editor):
    Platform = apps.get_model("analyzer", "Platform")
    for name, slug in [("Instagram", "instagram"), ("TikTok", "tiktok"), ("Facebook", "facebook")]:
        Platform.objects.get_or_create(slug=slug, defaults={"name": name})
    Settings = apps.get_model("analyzer", "ApplicationSettings")
    Settings.objects.get_or_create(setting_name="analytics_enabled", defaults={"setting_value": "true"})
    Settings.objects.get_or_create(setting_name="site_announcement", defaults={"setting_value": ""})


class Migration(migrations.Migration):
    dependencies = [("analyzer", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
