import os

from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from playwright.sync_api import sync_playwright, expect

from cart.models import Product
from .models import Pair
from .services import snapshot


class VirtualCloset(StaticLiveServerTestCase):
    def setUp(self):
        call_command("seed_store")
        user = User.objects.create_user(username="tester", password="Safe-Example!710")
        closet = user.closet
        closet.name = "Duc’s Sneaker Room"
        closet.save()
        products = list(Product.objects.order_by("pk"))
        self.unavailable = products[3]
        self.terrace = products[4]
        self.unavailable.unavailable_sizes = [42]
        self.unavailable.save()
        owned = [3, 4, 5, 1, 7, 6]
        for i in owned:
            Pair.objects.create(closet=closet, product=products[i], size=42, price=products[i].price,
                                **snapshot(products[i]))
        for i in [0, 2, 8]:
            Pair.objects.create(closet=closet, dream=True, product=products[i], size=41,
                                **snapshot(products[i]))
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        self.browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
        self.addCleanup(self.browser.close)
        self.p = self.browser.new_page(viewport={"width":1366,"height":960})
        p = self.p
        p.set_default_timeout(5000)
        self.errors = []
        p.on("pageerror", lambda e: self.errors.append(str(e)))
        p.on("console", lambda m: print(m.text[:240]) if m.type=="error" else None)
        p.goto(self.live_server_url+"/closet/")
        p.fill("#id_username","tester")
        p.fill("#id_password","Safe-Example!710")
        p.click(".account-form button[type=submit]")
        p.wait_for_selector(".rack")

    def shot(self, name):
        if os.getenv("CLOSET_SCREENSHOTS"):
            self.p.wait_for_timeout(1300)
            self.p.screenshot(path=".qa/"+name+".jpg", quality=86)

    def test_legacy_studio_link_opens_shoes(self):
        p = self.p
        p.goto(self.live_server_url+"/closet/#studio")
        expect(p.locator('.inspect')).to_have_count(6)
        expect(p).to_have_url(self.live_server_url+"/closet/#owned")
        expect(p.locator('a[href="#studio"], #editor, #open-photo, .try-on')).to_have_count(0)
        p.click('[data-cmd="badges"]')
        expect(p.locator('#sheet')).not_to_contain_text("outfit")
        self.assertEqual(self.errors, [])

    def test_room(self):
        p = self.p
        self.shot("shelf")
        p.click('[data-cmd="settings"]')
        p.select_option('#sheet [name=theme]',"Industrial")
        p.fill('#sheet [name=light]',"#8aadff")
        p.click("#sheet button[type=submit]")
        p.wait_for_selector('[data-theme="Industrial"]')
        p.click('.slot .inspect')
        p.click('.lamp summary')
        p.fill('.lamp [name=light]', '#ffae55')
        p.click('.lamp button[type=submit]')
        p.wait_for_selector('.slot[style*="ffae55"]')
        self.shot("industrial")
        p.click('.slot .inspect')
        p.select_option('#sheet [name=rating]',"5")
        p.fill('#sheet [name=notes]',"Test")
        p.click('#sheet [data-action="edit"] button[type=submit]')
        p.wait_for_selector('#sheet:not([open])', state="attached")
        p.click('[data-cmd="today"]')
        p.click('#sheet button[type=submit]')
        p.wait_for_selector('[data-cmd="wear"]')
        p.keyboard.press('Escape')
        p.click('a[href="#dream"]')
        expect(p.locator(".holo")).to_have_count(3)
        self.shot("dreams")
        expect(p.locator('[data-cmd="privacy"]')).to_contain_text("Riêng tư")
        p.click('a[href="#wrapped"]')
        p.wait_for_selector("#report")
        with p.expect_download() as download:
            p.click('[data-cmd="export"]')
        self.assertTrue(download.value.suggested_filename.endswith(".png"))
        p.set_viewport_size({"width":390,"height":844})
        p.click('a[href="#owned"]')
        p.wait_for_selector(".rack")
        self.shot("shelf-phone")
        self.assertLessEqual(p.evaluate("document.body.scrollWidth"),390)
        p.click('.shelf-toolbar [data-cmd="add"]')
        p.fill('#manual [name=name]',"Retro Test")
        p.fill('#manual [name=brand]',"TA")
        p.fill('#manual [name=color]',"Trắng")
        p.click('#sheet button[type=submit]')
        expect(p.locator(".inspect")).to_have_count(7)
        expect(p.locator(".rack")).to_contain_text("Retro Test")
        self.assertEqual(self.errors,[])

    def test_dream_from_product_and_model(self):
        p = self.p
        item = self.unavailable
        p.goto(f"{self.live_server_url}/products/{item.pk}/")
        p.select_option("#size", "42")
        expect(p.locator("#buy-pair")).to_be_disabled()
        p.get_by_role("button", name="Thêm vào tủ mơ ước").click()
        expect(p.locator(".holo")).to_have_count(4)
        target = p.locator(".holo").filter(has_text=item.name)
        expect(target).to_contain_text("EU 42")
        expect(target).to_contain_text("Hết cỡ")
        target.locator(".inspect").click()
        p.click("[data-closet-model]")
        p.wait_for_selector("#stage canvas")
        expect(p.locator("#model-name")).to_have_text(item.name)
        p.keyboard.press("Escape")
        expect(p.locator("#stage canvas")).to_have_count(0)
        expect(p.locator("#sheet")).to_be_visible()
        p.keyboard.press("Escape")
        p.click('a[href="#owned"]')
        p.click(".inspect")
        p.fill('[name=notes]', 'Keep while viewing')
        p.click("[data-closet-model]")
        p.wait_for_selector("#stage canvas")
        p.keyboard.press("Escape")
        expect(p.locator("[name=notes]")).to_have_value("Keep while viewing")
        self.assertEqual(self.errors, [])

    def test_reorder_public_and_receive(self):
        p = self.p
        handles = p.locator(".handle")
        first = handles.first.bounding_box()
        second = handles.nth(1).bounding_box()
        with p.expect_response("**/closet/action/reorder/") as result:
            p.mouse.move(first["x"]+15, first["y"]+15)
            p.mouse.down()
            p.mouse.move(second["x"]-90,second["y"]+65,steps=14)
            p.mouse.up()
        self.assertEqual(result.value.status,200)
        p.reload()
        expect(p.locator(".tag b").first).to_have_text("TA Terrace 82")
        p.click('[data-cmd="privacy"]')
        p.click('[data-cmd="visibility"]')
        expect(p.locator('[data-cmd="privacy"]')).to_contain_text("Công khai")
        p.click('[data-cmd="privacy"]')
        public_url = p.locator("#sheet a").get_attribute("href")
        other = self.browser.new_page()
        other.goto(self.live_server_url+public_url)
        expect(other.locator(".inspect")).to_have_count(6)
        expect(other.locator('#shared-looks, .looks')).to_have_count(0)
        other.locator(".inspect").first.click()
        expect(other.locator(".pair-facts")).to_have_count(0)
        other.click("[data-closet-model]")
        other.wait_for_selector("#stage canvas", timeout=8000)
        expect(other.locator("#model-name")).to_have_text("TA Terrace 82")
        other.keyboard.press("Escape")
        expect(other.locator("#sheet")).to_be_visible()
        expect(other.locator("#sheet a")).to_have_attribute("href", f"/products/{self.terrace.pk}/?size=42")
        other.close()
        p.goto(self.live_server_url)
        p.click(".slide:visible .button")
        p.select_option("#size","41")
        p.click("#buy-pair")
        p.click(".summary button")
        p.get_by_role("link", name="Xem đơn hàng").click()
        p.click(".delivery button")
        expect(p.locator(".inspect")).to_have_count(7)
        p.click('a[href="#dream"]')
        expect(p.locator(".holo")).to_have_count(2)
        self.assertEqual(self.errors,[])
