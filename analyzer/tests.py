import json
import logging

from django.contrib.auth.models import Group, User
from django.core.cache import cache
from django.db import connection
from django.test import Client, TestCase, override_settings

from .models import Analytics, ApplicationSettings, Platform, WeaknessStat

SECRET = "Sup3r-Secret-Value!"


def payload(**extra):
    return {"platform": "instagram", "strength_category": "weak", "weaknesses": ["too_short"], **extra}


class Base(TestCase):
    def setUp(self):
        cache.clear()

    def post(self, data, client=None, **headers):
        body = data if isinstance(data, str) else json.dumps(data)
        return (client or self.client).post("/api/analytics/", body, content_type="application/json", **headers)


class ApiTests(Base):
    def test_health_and_platforms(self):
        self.assertEqual(self.client.get("/api/health/").json(), {"status": "ok"})
        slugs = [p["slug"] for p in self.client.get("/api/platforms/").json()["platforms"]]
        self.assertEqual(slugs, ["instagram", "tiktok", "facebook"])

    def test_all_three_platforms_are_counted_and_aggregated(self):
        for slug in ("instagram", "tiktok", "facebook", "facebook"):
            self.assertEqual(self.post(payload(platform=slug)).status_code, 201)
        self.assertEqual(Analytics.objects.count(), 3)
        self.assertEqual(Analytics.objects.get(platform__slug="facebook").count, 2)
        self.assertEqual(WeaknessStat.objects.get(weakness="too_short").count, 4)
        data = self.client.get("/api/stats/").json()
        self.assertEqual(data["total"], 4)
        self.assertEqual(len(data["daily"]), 14)
        self.assertEqual(data["daily"][-1]["value"], 4)

    def test_credential_fields_are_rejected_and_never_logged_or_stored(self):
        records = []
        handler = logging.Handler()
        handler.emit = lambda r: records.append(r.getMessage())
        logging.getLogger().addHandler(handler)
        try:
            for field in ("password", "username", "email", "notes"):
                response = self.post(payload(**{field: SECRET}))
                self.assertEqual(response.status_code, 400)
                self.assertNotIn(SECRET, response.content.decode())
            for bad in (payload(platform=SECRET), payload(weaknesses=[SECRET]), payload(strength_category=SECRET)):
                response = self.post(bad)
                self.assertEqual(response.status_code, 400)
                self.assertNotIn(SECRET, response.content.decode())
        finally:
            logging.getLogger().removeHandler(handler)
        self.assertNotIn(SECRET, " ".join(records))
        self.assertEqual(Analytics.objects.count(), 0)

    def test_no_table_has_a_credential_column(self):
        with connection.cursor() as cursor:
            for table in connection.introspection.table_names(cursor):
                if table.startswith("analyzer_"):
                    for column in connection.introspection.get_table_description(cursor, table):
                        for word in ("password", "username", "email", "credential"):
                            self.assertNotIn(word, column.name)

    def test_bad_requests(self):
        self.assertEqual(self.post("not json").status_code, 400)
        self.assertEqual(self.post("[1]").status_code, 400)
        self.assertEqual(self.post(payload(platform=["x"])).status_code, 400)
        self.assertEqual(self.post("x" * 2000).status_code, 413)
        self.assertEqual(self.client.post("/api/analytics/", {"password": SECRET}).status_code, 415)
        self.assertEqual(self.client.get("/api/analytics/").status_code, 405)

    def test_csrf_is_enforced(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(self.post(payload(), client=client).status_code, 403)
        client.get("/analyzer/")
        token = client.cookies["csrftoken"].value
        self.assertEqual(self.post(payload(), client=client, HTTP_X_CSRFTOKEN=token).status_code, 201)

    def test_security_headers(self):
        response = self.client.get("/analyzer/")
        self.assertIn("script-src 'self'", response["Content-Security-Policy"])
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")

    @override_settings(RATE_LIMITS={"/api/": (3, 60)})
    def test_rate_limit(self):
        codes = [self.client.get("/api/health/").status_code for _ in range(4)]
        self.assertEqual(codes, [200, 200, 200, 429])

    @override_settings(RATE_LIMITS={"/admin/login/": (2, 60)})
    def test_admin_login_attempts_are_limited(self):
        codes = [self.client.post("/admin/login/", {}).status_code for _ in range(3)]
        self.assertEqual(codes[-1], 429)

    def test_settings_control_the_site(self):
        ApplicationSettings.objects.filter(setting_name="analytics_enabled").update(setting_value="false")
        ApplicationSettings.objects.filter(setting_name="site_announcement").update(setting_value="Maintenance")
        self.assertEqual(self.post(payload()).json(), {"recorded": False})
        self.assertEqual(Analytics.objects.count(), 0)
        self.assertContains(self.client.get("/"), "Maintenance")

    def test_inactive_platform(self):
        Platform.objects.filter(slug="tiktok").update(is_active=False)
        self.assertEqual(self.post(payload(platform="tiktok")).status_code, 400)
        self.assertNotContains(self.client.get("/analyzer/"), 'value="tiktok"')

    def test_pages_load(self):
        for url in ("/", "/analyzer/", "/analyzer/?platform=tiktok", "/dashboard/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)


class AdminPermissionTests(Base):
    def staff(self, group):
        user = User.objects.create_user(group.replace(" ", "_"), password="a-long-admin-passphrase", is_staff=True)
        user.groups.add(Group.objects.get(name=group))
        self.client.force_login(user)

    def test_anonymous_is_sent_to_login(self):
        response = self.client.get("/admin/analyzer/analytics/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response.url)

    def test_viewer_can_only_view(self):
        self.staff("Analytics Viewer")
        self.assertEqual(self.client.get("/admin/analyzer/analytics/").status_code, 200)
        self.assertEqual(self.client.get("/admin/analyzer/analytics/add/").status_code, 403)
        self.assertEqual(self.client.get("/admin/analyzer/applicationsettings/").status_code, 403)
        self.assertEqual(self.client.get("/admin/auth/user/").status_code, 403)

    def test_site_manager(self):
        self.staff("Site Manager")
        self.assertEqual(self.client.get("/admin/analyzer/applicationsettings/").status_code, 200)
        self.assertEqual(self.client.get("/admin/analyzer/platform/add/").status_code, 200)
        self.assertEqual(self.client.get("/admin/auth/user/").status_code, 403)
        self.assertEqual(self.client.get("/admin/admin/logentry/").status_code, 403)

    def test_superuser_pages(self):
        self.client.force_login(User.objects.create_superuser("root", password="a-long-admin-passphrase"))
        self.post(payload())
        for path in ("analyzer/analytics/", "analyzer/weaknessstat/", "analyzer/platform/",
                     "analyzer/applicationsettings/", "admin/logentry/"):
            self.assertEqual(self.client.get(f"/admin/{path}").status_code, 200, path)
        self.assertContains(self.client.get("/admin/analyzer/analytics/"), "Total analyses in this view: 1")
