from io import BytesIO

from PIL import Image
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.utils import timezone
from django.contrib.staticfiles import finders

from cart.models import Product, Order, OrderItem, CustomerProfile
from .models import Pair, Outfit
from .services import receive


class ClosetTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="owner")
        cls.neighbor = User.objects.create_user(username="neighbor")
        cls.shoe = Product.objects.create(name="TA Test", price=2200000, image="images/gtcut.jpg",
                                          limited=True, color="black", colorway="Đen")

    def setUp(self):
        self.client.force_login(self.user)
        self.other = Client()
        self.other.force_login(self.neighbor)
        self.c = self.user.closet
        self.public = f"/closet/room/{self.c.key}/"
        self.entry = {"product": self.shoe.pk, "size": 42}

    def action(self, verb, **values):
        response = self.client.post(f"/closet/action/{verb}/", values)
        self.assertEqual(response.status_code, 200, response.content[:200])
        return response.json()

    def test_provision_and_access(self):
        self.assertFalse(self.c.public)
        self.assertNotEqual(self.c.pk, self.neighbor.closet.pk)
        self.assertRedirects(Client().get("/closet/"), "/login/?next=/closet/")
        self.assertEqual(self.other.get(self.public).status_code, 404)
        self.assertEqual(self.client.get("/closet/action/add/").status_code, 405)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        self.assertEqual(csrf.post("/closet/action/add/", self.entry).status_code, 403)

    def test_delivery_only_once_per_unit(self):
        wish = self.action("dream", **self.entry)["id"]
        self.action("dream", product=self.shoe.pk, size=40)
        order = Order.objects.create(total_price=444444, owner=f"user:{self.user.pk}")
        OrderItem.objects.create(order=order, product=self.shoe, size=42, price=222222, quantity=2)
        url = f"/closet/receive/{order.pk}/"
        self.assertEqual(self.other.post(url).status_code, 404)
        self.assertEqual(self.c.pairs.filter(dream=False).count(), 0)
        self.assertRedirects(self.client.post(url), "/closet/")
        self.assertFalse(receive(order.pk))
        self.client.post(url)
        self.assertEqual(self.c.pairs.filter(dream=False).count(), 2)
        self.assertEqual(self.c.pairs.filter(dream=True).count(), 1)
        actual = self.c.pairs.get(pk=wish)
        self.assertEqual(actual.price, 222222)
        self.assertEqual(actual.arrival, "unlock")
        self.assertEqual(self.client.post("/closet/action/delete/", {"id": wish}).status_code, 400)
        state = self.client.get("/closet/").context["state"]
        self.assertEqual(state["xp"], 100)
        self.assertTrue(state["badges"][-1][2])

    def test_reorder_and_other_user(self):
        one = self.action("add", **self.entry)["id"]
        two = self.action("add", **self.entry)["id"]
        self.action("reorder", ids=[two, one])
        self.assertEqual(list(self.c.pairs.values_list("id", flat=True)), [two,one])
        self.assertEqual(self.other.post("/closet/action/wear/", {"id": one}).status_code, 404)
        self.assertEqual(self.other.post("/closet/action/reorder/", {"ids": [one]}).status_code, 400)
        self.assertEqual(self.client.post("/closet/action/reorder/", {"ids": [one,one]}).status_code, 400)

    def test_private_fields_and_sharing(self):
        key = self.action("add", price=1234567, **self.entry)["id"]
        self.action("edit", id=key, condition="Tốt", rating=4, notes="PRIVATE MEMO", review="SECRET REVIEW")
        self.action("dream", product=self.shoe.pk, size=40)
        look = Outfit.objects.create(pair_id=key, name="Seaside", look={}, shared=True)
        link = self.public + f"look/{look.key}/"
        self.action("privacy", public=1)
        visitor = self.other.get(self.public)
        self.assertEqual(len(visitor.context["state"]["pairs"]), 1)
        self.assertNotIn("price", visitor.context["state"]["pairs"][0])
        for value in ["PRIVATE MEMO", "SECRET REVIEW","1234567","Seaside"]:
            self.assertNotContains(visitor, value)
        self.assertEqual(self.other.get(link).status_code, 404)
        self.assertNotIn("outfits", visitor.context["state"])
        state = self.client.get("/closet/").context["state"]
        self.assertNotIn("outfits", state)
        self.assertEqual(state["xp"], 55)
        for verb in ("outfit", "share-look", "remove-look"):
            self.assertEqual(self.client.post(f"/closet/action/{verb}/", {"id": key}).status_code, 404)
        self.assertTrue(Outfit.objects.filter(pk=look.pk).exists())
        for action in ("like", "follow"):
            self.assertEqual(self.other.post(self.public+action+"/",{"enabled":1}).json()["total"], 1)
        self.assertContains(self.other.get("/closet/community/?following=1"), self.public)
        self.action("privacy", public=0)
        self.assertEqual(self.other.get(link).status_code, 404)
        self.assertEqual(self.other.get(self.public).status_code, 404)

    def test_manual_photo_wear_and_year(self):
        year = timezone.localdate().year
        with open(finders.find("images/gtcut.jpg"), "rb") as f:
            photo = SimpleUploadedFile("test.jpg", f.read(), content_type="image/jpeg")
        pk = self.action("add", name="Personal", brand="Demo", color="Blue", category="trail",
                         size=40, price=123456, uses=4, photo=photo, purchased=f"{year-1}-05-01")["id"]
        path = f"/closet/photo/{pk}/"
        self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.other.get(path).status_code, 404)
        self.action("wear", id=pk)
        self.assertEqual(self.client.get(f"/closet/wrapped/{year-1}/").json()["wears"], 4)
        data = self.client.get("/closet/").context["state"]["wrapped"]
        self.assertEqual((data["value"], data["wears"], data["added"]), (123456,1,0))
        self.assertEqual(self.other.get(f"/closet/wrapped/{year}/").json()["count"],0)

    def test_shared_photo_has_no_original_metadata(self):
        original = BytesIO()
        exif = Image.Exif()
        exif[270] = "GPS-PRIVATE-MARKER"
        Image.new("RGB", (24, 32)).save(original, "JPEG", exif=exif)
        self.assertIn(b"GPS-PRIVATE-MARKER", original.getvalue())
        pk = self.action("add", name="External", brand="Demo", color="Red", category="trail", size=39,
                         photo=SimpleUploadedFile("shoe.jpg", original.getvalue(), "image/jpeg"))["id"]
        self.action("privacy", public=1)
        path = f"/closet/photo/{pk}/"
        response = Client().get(path)
        self.assertEqual(response["Content-Type"], "image/webp")
        self.assertNotIn(b"GPS-PRIVATE-MARKER", response.content)
        with Image.open(BytesIO(response.content)) as image:
            self.assertFalse(image.getexif())
        self.action("privacy", public=0)
        self.assertEqual(Client().get(path).status_code, 404)

    def test_size_stock_and_notification(self):
        self.action("dream", **self.entry)
        self.shoe.unavailable_sizes = [42]
        self.shoe.save()
        self.assertFalse(self.client.get("/?size=42").context["products"])
        response = self.client.post("/api/add-to-cart/", {"product_id":self.shoe.pk,"size":42},
                                    content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.shoe.original_price, self.shoe.price = self.shoe.price, 1000000
        self.shoe.unavailable_sizes = []
        self.shoe.save()
        self.assertTrue(self.shoe.on_sale)
        self.assertIn("giảm", self.c.pairs.get().notification)
        self.assertTrue(self.client.get("/?size=42").context["products"])

    def test_slot_lighting_is_independent_and_belongs_to_owner(self):
        key = self.action("dream", **self.entry)["id"]
        values = dict(id=key, custom=1, light="#2040ff", intensity=0)
        self.action("lighting", **values)
        self.assertEqual(self.c.pairs.get().lighting, {"intensity": 0})
        self.assertEqual(self.other.post("/closet/action/lighting/", values).status_code, 404)
        for _ in range(3):
            self.action("add", **self.entry)
        self.action("lighting", **values)
        self.assertEqual(self.c.pairs.get(pk=key).lighting["light"], "#2040ff")
        self.assertFalse(self.c.pairs.filter(dream=False).first().lighting)
        values["light"] = "bad"
        self.assertEqual(self.client.post("/closet/action/lighting/", values).status_code, 400)
        self.action("lighting", id=key)
        self.assertEqual(self.c.pairs.get(pk=key).lighting, {})

    def test_theme_unlocks_and_progress(self):
        data = dict(name="Custom",theme="Luxury",light="#805cee",angle=-10,columns=4,material="wood",
                    intensity=70,wall="track",sticker="star")
        self.assertEqual(self.client.post("/closet/action/decor/", data).status_code,400)
        self.user.first_name="Test"
        self.user.last_name="Demo"
        self.user.email="a@example.org"
        self.user.save()
        CustomerProfile.objects.create(user=self.user, address="Test", phone="12345678")
        for i in range(10):
            self.action("add", **self.entry)
        self.action("decor", **data)
        state = self.client.get("/closet/").context["state"]
        self.assertEqual((state["xp"],state["level"]), (250,4))
        self.assertEqual(state["decor"]["theme"],"Luxury")
        self.assertEqual(self.client.post("/closet/action/decor/", dict(data, theme="Futuristic")).status_code,400)
