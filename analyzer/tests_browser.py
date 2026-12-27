"""Real-browser tests. Skipped unless Playwright is installed:
    pip install playwright && playwright install chromium
"""
import json
import os
import unittest

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache

from .models import Analytics, Platform

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:
    sync_playwright = None

SECRET = "Tq9#vLm2$xRw7!pZk4"


@unittest.skipUnless(sync_playwright, "Playwright is not installed")
class BrowserTests(StaticLiveServerTestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
        super().setUpClass()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        super().tearDownClass()

    def setUp(self):
        cache.clear()
        for name in ("Instagram", "TikTok", "Facebook"):
            Platform.objects.get_or_create(slug=name.lower(), defaults={"name": name})
        self.page = self.browser.new_page()
        self.requests, self.errors = [], []
        self.page.on("request", lambda r: self.requests.append((r.url, r.post_data or "", json.dumps(r.headers))))
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))

    def tearDown(self):
        self.page.close()

    def open(self, path):
        self.page.goto(self.live_server_url + path)

    def test_empty_toggle_clear_and_levels(self):
        p = self.page
        self.open("/analyzer/")
        expect(p.locator("#empty")).to_be_visible()
        expect(p.locator("#finish")).to_be_disabled()
        for password, label in [("password", "Very Weak"), ("qwerty123", "Very Weak|Weak"),
                                (SECRET, "Very Strong")]:
            p.fill("#pw", password)
            self.assertRegex(p.inner_text("#category"), f"^({label})$")
        p.fill("#pw", "Summer2024")
        self.assertRegex(p.inner_text("#category"), "^(Very Weak|Weak)$")
        self.assertIn("dates or years", p.inner_text("#checks"))
        p.fill("#pw", SECRET)
        self.assertEqual(p.get_attribute("#pw", "type"), "password")
        p.click("#toggle")
        self.assertEqual(p.get_attribute("#pw", "type"), "text")
        p.click("#toggle")
        self.assertEqual(p.get_attribute("#pw", "type"), "password")
        p.click("#clear")
        self.assertEqual(p.input_value("#pw"), "")
        expect(p.locator("#empty")).to_be_visible()
        self.assertEqual(self.errors, [])

    def test_report_for_each_platform_without_leaking_password(self):
        p = self.page
        self.open("/analyzer/")
        for slug, name in [("instagram", "Instagram"), ("tiktok", "TikTok"), ("facebook", "Facebook")]:
            p.click(f"label:has(input[value={slug}])")
            p.fill("#pw", SECRET)
            p.click("#toggle")
            with p.expect_response("**/api/analytics/") as response:
                p.click("#finish")
            self.assertEqual(response.value.status, 201)
            self.assertEqual(p.inner_text("#r-platform"), name)
            self.assertEqual(p.input_value("#pw"), "")
            self.assertEqual(p.get_attribute("#pw", "type"), "password")
            self.assertNotIn(SECRET, p.inner_text("#r-password"))
            p.click("#r-password-toggle")
            self.assertEqual(p.inner_text("#r-password"), SECRET)
            p.click("#r-password-toggle")
            self.assertNotIn(SECRET, p.inner_text("#r-password"))
        self.assertNotIn(SECRET, json.dumps(self.requests))
        self.assertNotIn(SECRET, json.dumps(p.context.cookies()))
        self.assertEqual(p.evaluate("localStorage.length + sessionStorage.length"), 0)
        self.assertEqual(Analytics.objects.count(), 3)
        self.assertTrue(all(url.startswith(self.live_server_url) for url, _, _ in self.requests))
        self.assertEqual(self.errors, [])

    def test_opt_out_sends_nothing(self):
        p = self.page
        self.open("/analyzer/?platform=tiktok")
        p.uncheck("#share")
        p.fill("#pw", SECRET)
        p.click("#finish")
        expect(p.locator("#results")).to_be_visible()
        p.wait_for_timeout(300)
        self.assertFalse([r for r in self.requests if "/api/" in r[0]])

    def test_mobile_layout_menu_and_dashboard(self):
        p = self.page
        p.set_viewport_size({"width": 360, "height": 740})
        for path in ("/", "/analyzer/", "/dashboard/"):
            self.open(path)
            self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), 360, path)
        expect(p.locator("#empty")).to_be_visible()
        expect(p.locator("#nav-menu")).to_be_hidden()
        p.click("#nav-toggle")
        expect(p.locator("#nav-menu")).to_be_visible()
        self.open("/analyzer/")
        p.fill("#pw", "password123")
        self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), 360)
        p.click("#finish")
        self.open("/dashboard/")
        expect(p.locator("#total")).to_have_text("1")
        self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), 360)
        self.assertEqual(self.errors, [])
