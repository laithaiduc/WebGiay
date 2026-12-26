import os

from PIL import Image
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
        owned = [] if self._testMethodName == "test_empty_studio" else [3, 4, 5, 1, 7, 6]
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
            if name.startswith("try-"):
                self.p.locator(".studio").screenshot(path=".qa/"+name+".jpg", quality=94)
            else:
                self.p.screenshot(path=".qa/"+name+".jpg", quality=86)

    def test_empty_studio(self):
        p = self.p
        p.goto(self.live_server_url+"/closet/#studio")
        p.wait_for_selector('.try-on[data-status="estimate"] canvas', timeout=12000)
        expect(p.locator(".try-demo")).to_be_visible()
        expect(p.locator('#editor [type="submit"]')).to_have_count(0)
        expect(p.locator('#editor [name="id"] option')).to_have_count(27)
        p.click("#editor a")
        expect(p.locator('.inspect')).to_have_count(0)

    def test_studio_missing_character(self):
        p = self.p
        p.route("**/closet/model/studio.glb*", lambda route: route.abort())
        p.click('a[href="#studio"]')
        p.wait_for_selector('#preview [data-avatar="simple"][data-status="estimate"] canvas', timeout=12000)
        p.click('[data-turn="reset"]')
        p.click('[data-turn="left"]')
        expect(p.locator(".try-angle")).to_have_text("315°")
        self.assertEqual(self.errors, [])

    def test_studio_without_webgl(self):
        p = self.p
        p.add_init_script("""const context = HTMLCanvasElement.prototype.getContext;
            HTMLCanvasElement.prototype.getContext=function(type,...args){
              return type==='webgl2'?null:context.call(this,type,...args);
            }""")
        p.reload()
        p.click('a[href="#studio"]')
        p.wait_for_selector('#preview [data-avatar="human"][data-status="estimate"] canvas[data-renderer="cpu"]', timeout=12000)
        stage = p.locator("#preview .try-screen")
        p.click('[data-turn="reset"]')
        expect(p.locator(".try-angle")).to_have_text("0°")
        self.shot("try-cpu")
        p.click('[data-turn="portrait"]')
        self.shot("try-cpu-face")
        p.click('[data-turn="reset"]')
        before = stage.screenshot()
        p.click('[data-turn="right"]')
        expect(p.locator(".try-angle")).to_have_text("45°")
        self.assertNotEqual(before, stage.screenshot())
        p.select_option('#editor [name=top]', 'hood')
        p.fill('#editor [name=shirtColor]', '#d65232')
        self.shot("try-cpu-side")
        with p.expect_download(timeout=10000) as photo:
            p.click('[data-turn="snapshot"]')
        with Image.open(photo.value.path()) as png:
            self.assertEqual(png.size, (1080, 1350))
            red, green, blue = png.getpixel((540, 550))[:3]
            self.assertGreater(red, green + 50)
        p.click('[data-turn="feet"]')
        self.shot("try-cpu-feet")
        p.select_option('#editor [name=accessory]', 'none')
        p.fill('#editor [name=name]', 'Offline')
        p.click('#editor button[type=submit]')
        expect(p.locator('.looks h3')).to_have_text("Offline")
        self.assertEqual(self.errors, [])

    def test_turntable(self):
        p = self.p
        p.click('a[href="#studio"]')
        stage = p.locator("#preview .try-screen")
        p.wait_for_selector('.try-on[data-status="estimate"] canvas', timeout=12000)
        expect(p.locator('#preview .try-on')).to_have_attribute("data-avatar","human")
        self.shot("try-default")
        p.click('[data-turn="portrait"]')
        self.shot("try-face")
        p.click('[data-turn="reset"]')
        expect(p.locator(".try-angle")).to_have_text("0°")
        self.shot("try-front")
        before = stage.screenshot()
        stage.press("ArrowRight")
        expect(p.locator(".try-angle")).to_have_text("45°")
        self.assertNotEqual(before, stage.screenshot())
        p.select_option("#editor [name=top]", "hood")
        p.select_option("#editor [name=pants]", "jogger")
        p.fill('#editor [name=shirtColor]', '#d65232')
        self.shot("try-hood")
        with p.expect_download(timeout=10000) as photo:
            p.click('[data-turn="snapshot"]')
        with Image.open(photo.value.path()) as png:
            self.assertEqual(png.size, (1080, 1350))
            self.assertLess(png.getpixel((540, 550))[1], 190)
            # A portrait export must reproject the same garment without squeezing it.
            self.assertLess(png.getpixel((420, 550))[1], 190)
        if os.getenv("CLOSET_SCREENSHOTS"):
            photo.value.save_as(".qa/try-3d.png")
        for _ in range(3):
            p.click('[data-turn="right"]')
        expect(p.locator(".try-angle")).to_have_text("180°")
        self.shot("try-back")
        p.select_option("#editor [name=top]", "jersey")
        p.select_option("#editor [name=pants]", "short")
        p.select_option("#editor [name=accessory]", "bag")
        p.select_option("#editor [name=id]", index=2)
        p.click('[data-turn="reset"]')
        self.shot("try-bag")
        box = stage.bounding_box()
        x = box["x"]+box["width"]*.5
        y = box["y"]+box["height"]*.5
        p.mouse.move(x,y)
        p.mouse.down()
        p.mouse.move(x+105,y,steps=6)
        p.mouse.up()
        expect(p.locator(".try-angle")).to_have_text("90°")
        self.shot("try-side")
        p.click('[data-turn="portrait"]')
        self.shot("try-profile")
        p.click('[data-turn="feet"]')
        self.shot("try-feet")
        p.click('[data-turn="play"]')
        expect(p.locator(".try-angle")).not_to_have_text("0°")
        p.click('[data-turn="play"]')
        expect(p.locator('[data-turn="play"]')).to_have_attribute("aria-pressed", "false")
        p.set_viewport_size({"width":390,"height":844})
        p.click('[data-turn="reset"]')
        self.shot("try-phone")
        self.assertLessEqual(p.evaluate("document.body.scrollWidth"),390)
        p.set_viewport_size({"width":320,"height":740})
        p.click('[data-turn="play"]')
        bar = p.locator(".try-buttons").bounding_box()
        panel = p.locator(".try-on").bounding_box()
        self.assertGreaterEqual(bar["x"],panel["x"])
        self.assertLessEqual(bar["x"]+bar["width"],panel["x"]+panel["width"])
        p.click('[data-turn="play"]')
        p.click('a[href="#owned"]')
        expect(p.locator(".try-screen")).to_have_count(0)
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
        p.click('a[href="#studio"]')
        p.fill('#editor [name="name"]',"Day 1")
        p.select_option('#editor [name=top]',"hood")
        self.shot("studio")
        p.click('#editor button[type=submit]')
        p.wait_for_selector(".looks article")
        p.click('[data-cmd="showLook"]')
        p.wait_for_selector('#sheet .try-on[data-status="estimate"] canvas', timeout=12000)
        p.click('#sheet [data-turn="left"]')
        p.keyboard.press('Escape')
        expect(p.locator('#sheet canvas')).to_have_count(0)
        expect(p.locator('#preview canvas')).to_be_visible()
        with p.expect_download(timeout=6000) as outfit:
            p.click('[data-cmd="downloadLook"]')
        with Image.open(outfit.value.path()) as png:
            self.assertEqual(png.size, (1080, 1350))
            self.assertEqual(png.format, "PNG")
        if os.getenv("CLOSET_SCREENSHOTS"):
            outfit.value.save_as(".qa/outfit.png")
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
        p.click('a[href="#studio"]')
        p.select_option('#editor [name=id]',label='Retro Test · EU 40')
        p.wait_for_selector('#preview [data-status="estimate"] canvas', timeout=9000)
        expect(p.locator('#preview .try-hint')).to_contain_text('Giày minh họa')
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
        p.click('a[href="#studio"]')
        p.fill('#editor [name="name"]', 'Visitor look')
        p.click('#editor button[type=submit]')
        p.click('[data-cmd="publish"]')
        expect(p.locator('[data-cmd="send"]')).to_be_visible()
        p.click('[data-cmd="privacy"]')
        public_url = p.locator("#sheet a").get_attribute("href")
        other = self.browser.new_page()
        other.goto(self.live_server_url+public_url)
        expect(other.locator(".inspect")).to_have_count(6)
        other.click('[data-cmd="showLook"]')
        other.wait_for_selector('#sheet .try-on[data-status="estimate"] canvas', timeout=12000)
        expect(other.locator('#sheet-title')).to_have_text("Visitor look")
        other.keyboard.press("Escape")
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
