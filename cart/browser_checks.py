"""Optional checks: python manage.py test cart.browser_checks (Chrome + Playwright)."""
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from django.conf import settings
from django.test import override_settings
from playwright.sync_api import sync_playwright, expect
import os

from .models import Product


class StoreBrowserCase(StaticLiveServerTestCase):
    def setUp(self):
        call_command("seed_store")

    def start_browser(self):
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        self.browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
        self.addCleanup(self.browser.close)
        self.page = self.browser.new_page()
        self.page.set_default_timeout(7000)
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))


# Install the preview middleware before the live server builds its handler.
@override_settings(MIDDLEWARE=[*settings.MIDDLEWARE, "tuananhstore.preview.CatalogOnly"])
class CatalogPreview(StoreBrowserCase):
    def test_catalog_preview(self):
        base = os.environ.get("STORE_PREVIEW_URL", self.live_server_url)
        product_id = 3 if "STORE_PREVIEW_URL" in os.environ else Product.objects.get(image="images/jd1.jpg").pk
        self.start_browser()
        page = self.page
        page.goto(f"{base}/products/{product_id}/")
        page.get_by_text("Thử phối đồ 3D", exact=True).click()
        page.wait_for_selector('.try-on[data-avatar="human"][data-status="estimate"] canvas', timeout=30000)
        expect(page.locator('#editor [name="id"]')).to_have_value(str(product_id))
        expect(page.locator('#editor [name="id"] option')).to_have_count(27)
        page.click('[data-turn="reset"]')
        page.click('[data-turn="right"]')
        expect(page.locator(".try-angle")).to_have_text("45°")
        page.select_option('#editor [name="top"]', 'hood')
        page.click('[data-turn="portrait"]')
        expect(page.locator('#editor [type="submit"]')).to_have_count(0)
        self.assertFalse(self.errors)


class ShoppingFlow(StoreBrowserCase):
    def test_in_store(self):
        self.start_browser()
        page = self.page
        downloads = []
        page.on("request", lambda req: downloads.append(req.url))
        page.goto(self.live_server_url)
        self.assertFalse(any("/viewer.js" in url for url in downloads))
        for w in [320, 390, 768, 1024, 1440]:
            page.set_viewport_size({"width": w, "height": 850})
            self.assertLessEqual(page.evaluate("document.body.scrollWidth"), w)
        for i in range(3):
            page.locator(".mini").nth(i).click()
            page.wait_for_selector("canvas")
            page.wait_for_selector(".controls:visible")
            page.wait_for_timeout(250)
            stage = page.locator("#stage")
            before = stage.screenshot()
            stage.press("ArrowRight")
            page.click('[data-view="in"]')
            page.wait_for_timeout(250)
            self.assertNotEqual(stage.screenshot(), before)
            page.click('[data-view="reset"]')
            page.keyboard.press("Escape")
            page.wait_for_selector("canvas", state="detached")
        page.set_viewport_size({"width": 390, "height": 844})
        page.click(".next")
        page.click(".slide:visible .button")
        page.click(".description .favorite button")
        page.wait_for_selector('[aria-pressed="true"]')
        page.click(".detail .view")
        page.wait_for_selector("canvas")
        page.keyboard.press("Escape")
        page.select_option("#size", "42")
        page.fill("#quantity", "2")
        page.click(".description .button")
        page.wait_for_selector(".line")
        self.assertIn("6.998.000", page.text_content(".summary"))
        self.assertLessEqual(page.evaluate("document.body.scrollWidth"), 390)
        page.fill(".line input[type=number]", "3")
        page.click(".line form:first-of-type button")
        page.wait_for_selector(".summary")
        self.assertIn("10.497.000", page.text_content(".summary"))
        page.click(".summary button")
        page.wait_for_selector(".empty h1")
        self.assertIn("10.497.000", page.text_content(".empty p"))
        page.click(".tools .icon:first-of-type")
        self.assertEqual(page.locator(".card").count(), 1)
        self.assertEqual(self.errors, [])

    def test_missing_model_and_no_webgl(self):
        product = Product.objects.first()
        product.model_3d = "models/missing.glb"
        product.save()
        self.start_browser()
        page = self.page
        page.goto(self.live_server_url)
        page.click(".slide:visible .view")
        page.wait_for_selector("canvas")
        self.assertIn("minh họa", page.text_content("#status"))
        page.keyboard.press("Escape")
        page.add_init_script("""const original=HTMLCanvasElement.prototype.getContext;
            HTMLCanvasElement.prototype.getContext=function(type,...args){
              return type==='webgl2'?null:original.call(this,type,...args);
            }""")
        page.reload()
        page.click(".slide:visible .view")
        page.wait_for_selector('#stage canvas[data-renderer="cpu"]')
        self.assertIn("Kéo để xoay", page.text_content("#status"))
        before = page.locator("#stage").screenshot()
        page.click('[data-view="right"]')
        self.assertNotEqual(page.locator("#stage").screenshot(), before)
        self.assertEqual(self.errors, [])


    def test_embedded_glb(self):
        import json
        import struct
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .validators import validate_glb

        # A single triangle exercises the GLB path without an external model fixture.
        scene = {
            "asset": {"version": "2.0"},
            "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
            "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
            "buffers": [{"byteLength": 36}],
            "bufferViews": [{"buffer": 0, "byteLength": 36}],
            "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3,
                           "type": "VEC3", "min": [0,0,0], "max": [1,1,0]}]
        }
        data = json.dumps(scene).encode()
        data += b" " * (-len(data) % 4)
        payload = (struct.pack("<4sIII4s", b"glTF", 2, 64+len(data), len(data), b"JSON") +
                   data + struct.pack("<I4s9f", 36, b"BIN\0", 0,0,0, 1,0,0, 0,1,0))
        validate_glb(SimpleUploadedFile("triangle.glb", payload))
        Product.objects.filter(pk=Product.objects.first().pk).update(model_3d="models/triangle.glb")
        self.start_browser()
        self.page.route("**/models/triangle.glb", lambda route: route.fulfill(
            body=payload, content_type="model/gltf-binary"))
        self.page.goto(self.live_server_url)
        self.page.click(".slide:visible .view")
        self.page.wait_for_selector(".controls:visible")
        self.assertNotIn("minh họa", self.page.text_content("#status"))
        self.assertEqual(self.errors, [])

    def test_collection_filter_and_size(self):
        self.start_browser()
        page = self.page
        page.set_viewport_size({"width":390, "height":844})
        page.goto(self.live_server_url + "/collections/")
        self.assertEqual(page.locator(".collection-card").count(), 6)
        page.locator(".collection-card").first.click()
        page.click(".open-filters")
        page.check('[name=size][value="42"]')
        page.check('[name=color][value=blue]')
        page.check('[name=color][value=orange]')
        page.click(".filter-actions button")
        page.wait_for_selector(".chosen")
        self.assertEqual(page.locator(".card").count(), 2)
        page.select_option(".sort select", "desc")
        page.wait_for_url("**/collections/duong-chay/**sort=desc*")
        self.assertIn("Pace Carbon", page.locator(".card h3").first.text_content())
        page.locator(".card a").first.click()
        self.assertEqual(page.input_value("#size"), "42")
        self.assertEqual(self.errors, [])

    def test_new_models(self):
        self.start_browser()
        page = self.page
        for number in range(1, 4):
            page.goto(f"{self.live_server_url}/?page={number}")
            items = page.locator(".card.generic .view")
            for index in range(items.count()):
                items.nth(index).click()
                page.wait_for_selector("#stage canvas")
                page.wait_for_selector(".controls:visible")
                page.keyboard.press("Escape")
                page.wait_for_selector("#stage canvas", state="detached")
        self.assertEqual(self.errors, [])

    def test_account_flow(self):
        self.start_browser()
        page = self.page
        page.goto(self.live_server_url)
        page.click(".signin-link")
        page.wait_for_selector("#id_password")
        page.click(".auth-sub a")
        page.fill("#id_username", "minhanh")
        page.fill("#id_email", "test@example.org")
        page.fill("#id_password1", "Blue-Cedar!7894")
        page.fill("#id_password2", "Blue-Cedar!7894")
        page.click(".field-password1 .reveal")
        self.assertEqual(page.get_attribute("#id_password1", "type"), "text")
        page.click(".account-form button[type=submit]")
        page.wait_for_selector("#id_phone")
        page.fill("#id_last_name", "Nguyễn Minh")
        page.fill("#id_first_name", "Anh")
        page.fill("#id_phone", "0901234567")
        page.fill("#id_address", "Hà Nội")
        page.click(".account-form button[type=submit]")
        page.wait_for_selector(".notice.success")
        page.click(".user-menu summary")
        page.click(".user-menu a[href='/logout/']")
        page.click(".signout-panel button")
        page.wait_for_selector("#id_password")
        for width in [320, 390, 768, 960, 1100, 1440]:
            page.set_viewport_size({"width":width, "height":844})
            self.assertLessEqual(page.evaluate("document.body.scrollWidth"), width)
        page.set_viewport_size({"width":390, "height":844})
        page.fill("#id_username", "minhanh")
        page.fill("#id_password", "Blue-Cedar!7894")
        page.click(".account-form button[type=submit]")
        page.wait_for_selector("#id_phone")
        self.assertEqual(page.input_value("#id_address"), "Hà Nội")
        page.click(".account-links a[href='/profile/orders/']")
        page.wait_for_selector(".account-body a.button")
        self.assertEqual(self.errors, [])
