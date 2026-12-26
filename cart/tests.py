import json
import struct

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from rest_framework_simplejwt.tokens import AccessToken

from .models import CartItem, Order, Product
from .validators import validate_glb


class StoreTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = Product.objects.create(name="Nike GT Cut 2", price=2800000, image="images/gtcut.jpg")
        cls.b = Product.objects.create(name="Jordan", price=2200000, image="images/jd1.jpg",
                                       category="lifestyle")
        cls.row = {"product_id": cls.a.pk, "size": 40}
        cls.add = "/api/add-to-cart/"
        cls.batch = "/api/add-multiple-to-cart/"

    def test_catalog(self):
        home = self.client.get("/")
        self.assertContains(home, "2.800.000")
        self.assertContains(home, 'data-profile="gt"')
        self.assertContains(self.client.get(f"/products/{self.b.pk}/"), 'data-profile="jd"')
        self.assertNotContains(self.client.get("/?category=lifestyle"), self.a.name)
        self.assertNotContains(self.client.get("/?q=jordan"), self.a.name)
        self.assertEqual(self.client.get("/?sort=asc").context["products"][0], self.b)
        self.assertEqual(self.client.get("/api/products/").json()[0]["profile"], "gt")
        self.assertContains(self.client.get("/web/"), self.a.name)

    def test_favorites_are_session_local(self):
        url = f"/favorites/{self.a.pk}/"
        self.assertTrue(self.client.post(url).json()["saved"])
        self.assertContains(self.client.get("/?saved=1"), self.a.name)
        self.assertNotContains(Client().get("/?saved=1"), self.a.name)
        self.assertFalse(self.client.post(url).json()["saved"])

    def test_guest_csrf_and_methods(self):
        browser = Client(enforce_csrf_checks=True)
        self.assertEqual(browser.post(self.add, self.row, content_type="application/json").status_code, 403)
        browser.get("/")
        token = browser.cookies["csrftoken"].value
        self.assertEqual(browser.post(self.add, self.row, content_type="application/json",
                                      HTTP_X_CSRFTOKEN=token).status_code, 200)
        self.assertEqual(browser.post("/checkout/").status_code, 403)
        self.assertEqual(browser.get("/delete-item/1/").status_code, 405)
        self.assertEqual(browser.get("/checkout/").status_code, 405)

    def test_form_and_guest_isolation(self):
        self.assertRedirects(self.client.post(
            self.add, f"product_id={self.a.pk}&size=40&quantity=2",
            content_type="application/x-www-form-urlencoded"), "/cart/")
        item = CartItem.objects.get()
        other = Client()
        self.assertEqual(other.get("/api/cart-items/").json(), [])
        other.post(f"/update-quantity/{item.pk}/", {"quantity": 4})
        other.post(f"/delete-item/{item.pk}/")
        other.post("/checkout/")
        self.assertFalse(Order.objects.exists())
        item.refresh_from_db()
        self.assertEqual(item.quantity, 2)
        self.client.post(f"/update-quantity/{item.pk}/", {"quantity": 3})
        self.assertContains(self.client.get("/cart/"), "8.400.000")
        self.client.post(f"/delete-item/{item.pk}/")
        self.assertFalse(CartItem.objects.exists())

    def test_batch_is_atomic(self):
        for bad in (None, {}, {"size": 51}, {"quantity": 0}, {"quantity": -1},
                    {"quantity": 99}, {"product_id": 999999}):
            rows = [self.row, dict(self.row, **bad) if bad else bad]
            res = self.client.post(self.batch, rows, content_type="application/json")
            self.assertEqual(res.status_code, 400)
            self.assertFalse(CartItem.objects.exists())
        self.client.post(self.batch, [self.row, self.row], content_type="application/json")
        self.assertEqual(CartItem.objects.get().quantity, 2)
        self.client.post(self.add, dict(self.row, quantity=98), content_type="application/json")
        self.assertEqual(CartItem.objects.get().quantity, 2)

    def test_checkout_keeps_other_baskets_and_historical_prices(self):
        other = Client()
        other.post(self.add, self.row, content_type="application/json")
        self.client.post(self.batch, [self.row,dict(self.row,size=41)], content_type="application/json")
        self.assertContains(self.client.post("/checkout/"), "5.600.000")
        self.client.post("/checkout/")
        order = Order.objects.get()
        Product.objects.filter(pk=self.a.pk).update(price=1)
        self.assertEqual(order.items.count(), 2)
        self.assertEqual(order.items.first().price, 2800000)
        self.assertEqual(len(other.get("/api/cart-items/").json()), 1)

    def test_permissions_and_jwt_cart(self):
        user = User.objects.create_user(username="buyer")
        buyer = Client(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")
        self.assertEqual(buyer.delete(f"/api/products/{self.a.pk}/").status_code, 403)
        self.assertEqual(buyer.post(self.add, self.row, content_type="application/json").status_code, 200)
        self.assertEqual(len(buyer.get("/api/cart-items/").json()), 1)
        self.assertEqual(self.client.get("/api/cart-items/").json(), [])
        order = Order.objects.create(owner="another", total_price=1)
        self.assertEqual(buyer.get("/api/orders/").json(), [])
        self.assertEqual(buyer.get(f"/api/orders/{order.pk}/").status_code, 404)

        pk = buyer.get("/api/cart-items/").json()[0]["id"]
        buyer.post(f"/update-quantity/{pk}/", {"quantity": 2}, content_type="application/json")
        result = buyer.post("/checkout/")
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.json()["items"][0]["quantity"], 2)
        self.assertEqual(len(buyer.get("/api/orders/").json()), 1)

    def test_no_basket_created_on_catalog_visit(self):
        with self.assertNumQueries(3):
            self.client.get("/")
        self.assertNotIn("sessionid", self.client.cookies)

    def test_glb_external_resources_rejected(self):
        def upload(buffers):
            body = json.dumps({"asset":{"version":"2.0"}, "meshes":[{}], "buffers":buffers}).encode()
            return SimpleUploadedFile("test.glb", struct.pack("<4sIII4s", b"glTF", 2,
                                      20+len(body), len(body), b"JSON") + body)
        with self.assertRaises(ValidationError):
            validate_glb(upload([{"uri":"https://example.com/model.bin"}]))
        with self.assertRaises(ValidationError):
            validate_glb(SimpleUploadedFile("broken.glb", b"wrong"))
        glb = upload([])
        validate_glb(glb)
        self.assertEqual(glb.tell(), 0)

    @override_settings(STORAGES={"default": {"BACKEND": "cart.storage.ProductStorage"},
                                 "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}},
                       PRODUCT_GLB_MB=4)
    def test_cloud_model_is_only_served_when_used(self):
        from django.core.files.storage import default_storage
        body = json.dumps({"asset":{"version":"2.0"}, "meshes":[{}]}).encode()
        data = struct.pack("<4sIII4s", b"glTF", 2, 20+len(body), len(body), b"JSON") + body
        key = default_storage.save("models/test.glb", SimpleUploadedFile("test.glb", data))
        url = default_storage.url(key)
        self.assertEqual(self.client.get(url).status_code, 404)
        Product.objects.filter(pk=self.a.pk).update(model_3d=key)
        response = self.client.get(url)
        self.assertEqual(response.content, data)
        self.assertEqual(response["Content-Type"], "model/gltf-binary")
        self.assertEqual(default_storage.open(key).read(), data)

    def test_deploy_keeps_existing_catalog(self):
        from django.core.management import call_command
        call_command("seed_store", if_empty=True)
        self.assertEqual(Product.objects.count(), 2)


class ExpandedCatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        call_command("seed_store")
        cls.runner = Product.objects.get(name="TA Aero Pulse")

    def test_seed_stable_and_all_illustrated(self):
        from django.contrib.staticfiles import finders
        from django.core.management import call_command
        from .models import Collection

        Product.objects.filter(pk=self.runner.pk).update(price=101)
        call_command("seed_store")
        self.runner.refresh_from_db()
        self.assertEqual(self.runner.price, 101)
        self.assertEqual(Product.objects.count(), 27)
        self.assertEqual(Collection.objects.count(), 6)
        self.assertEqual(Product.objects.values("category").distinct().count(), 8)
        self.assertFalse(Product.objects.filter(collections__isnull=True).exists())
        for item in Product.objects.all():
            self.assertTrue(finders.find(item.image))
        for group in Collection.objects.all():
            self.assertTrue(finders.find(group.cover))

    def test_multi_filter_and_price_boundaries(self):
        params = {"category": ["tennis", "running"], "color": ["blue", "orange"],
                  "size": "42", "price": "2-3", "sort": "asc"}
        filtered = self.client.get("/", params)
        self.assertEqual([p.name for p in filtered.context["products"]],
                         ["TA Baseline Ace", "TA Aero Pulse"])
        api = self.client.get("/api/products/", dict(params, collection="duong-chay")).json()
        self.assertEqual([item["id"] for item in api], [self.runner.pk])
        Product.objects.filter(pk=self.runner.pk).update(price=3000000)
        self.assertNotContains(self.client.get("/", params), self.runner.name)
        self.assertContains(self.client.get("/", dict(params, price="over-3")), self.runner.name)

    def test_collection_and_pagination(self):
        self.assertContains(self.client.get("/collections/"), "Nhịp phố")
        result = self.client.get("/collections/duong-chay/?size=45")
        self.assertEqual(result.context["products"].paginator.count, 3)
        self.assertContains(result, f"/products/{self.runner.pk}/?size=45")
        self.assertEqual(self.client.get("/collections/missing/").status_code, 404)
        result = self.client.get("/?size=40&sort=desc&page=2")
        self.assertEqual(len(result.context["products"]), 12)
        self.assertContains(result, "size=40&amp;sort=desc&amp;page=3")

    def test_invalid_size_cannot_be_ordered(self):
        row = {"product_id": self.runner.pk, "size": 37}
        self.assertEqual(self.client.post("/api/add-to-cart/", row, content_type="application/json").status_code, 400)
        self.assertFalse(CartItem.objects.exists())
        row["size"] = 38
        self.assertEqual(self.client.post("/api/add-to-cart/", row, content_type="application/json").status_code, 200)


class AccountTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.credentials = {"username": "customer", "password": "Plum-Cedar_9185"}
        cls.user = User.objects.create_user(**cls.credentials)
        cls.product = Product.objects.create(name="Sky", price=1000000, image="images/gtcut.jpg")
        cls.row = {"product_id": cls.product.pk, "size": 40}

    def test_auth_required_and_local_return(self):
        for path in ["/profile/", "/profile/orders/", "/profile/password/"]:
            self.assertRedirects(self.client.get(path), f"/login/?next={path}")
        self.assertRedirects(self.client.post("/login/", dict(self.credentials, next="//other.example/")),
                             "/profile/")
        self.assertRedirects(self.client.get("/register/"), "/profile/")

    def test_registration_password_validation(self):
        weak = {"username": "another", "email": "buyer@example.org",
                "password1": "123", "password2": "123"}
        self.assertEqual(self.client.post("/register/", weak).status_code, 200)
        self.assertFalse(User.objects.filter(username="another").exists())
        credentials = dict(weak, password1="Blue-Sky_24172", password2="Blue-Sky_24172")
        self.assertRedirects(self.client.post("/register/", credentials), "/profile/")
        user = User.objects.get(username="another")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertTrue(user.check_password(credentials["password1"]))

    def test_csrf_and_post_logout(self):
        browser = Client(enforce_csrf_checks=True)
        self.assertEqual(browser.post("/login/", self.credentials).status_code, 403)
        browser.get("/login/")
        credentials = dict(self.credentials, next="/cart/", csrfmiddlewaretoken=browser.cookies["csrftoken"].value)
        self.assertRedirects(browser.post("/login/", credentials), "/cart/")
        self.assertEqual(browser.get("/logout/").status_code, 200)
        self.assertEqual(browser.post("/logout/").status_code, 403)
        self.assertEqual(browser.get("/profile/").status_code, 200)
        self.assertRedirects(browser.post("/logout/", HTTP_X_CSRFTOKEN=browser.cookies["csrftoken"].value),
                             "/login/")
        self.assertRedirects(browser.get("/profile/"), "/login/?next=/profile/")

    def test_profile_is_private_and_only_whitelisted_fields_change(self):
        self.client.force_login(self.user)
        details = {"first_name": "An", "last_name": "Nguyễn", "phone": "not a number",
                   "address": "Hà Nội", "email": "an@example.org", "is_staff": "true", "username": "admin"}
        self.assertContains(self.client.post("/profile/", details), "Nhập số điện thoại")
        details["phone"] = "090 123 4567"
        self.assertRedirects(self.client.post("/profile/", details), "/profile/")
        self.user.refresh_from_db()
        self.assertEqual(self.user.store_profile.phone, "0901234567")
        self.assertEqual(self.user.username, "customer")
        self.assertFalse(self.user.is_staff)
        self.assertContains(self.client.get("/profile/"), "Hà Nội")
        other = User.objects.create_user(username="other")
        self.client.force_login(other)
        self.assertNotContains(self.client.get("/profile/"), "Hà Nội")

    def test_merge_favorites_cart_and_logout(self):
        cart_owner = f"user:{self.user.pk}"
        CartItem.objects.create(owner=cart_owner, product=self.product, size=40, quantity=2)
        self.client.post("/api/add-to-cart/", self.row, content_type="application/json")
        self.client.post("/favorites/%s/" % self.product.pk)
        self.client.post("/login/", self.credentials)
        item = CartItem.objects.get()
        self.assertEqual((item.owner, item.quantity), (cart_owner, 3))
        self.assertContains(self.client.get("/?saved=1"), "Sky")
        self.client.post("/logout/")
        self.assertNotContains(self.client.get("/?saved=1"), "Sky")
        self.assertEqual(self.client.get("/api/cart-items/").json(), [])
        self.client.post("/login/", self.credentials)
        self.assertContains(self.client.get("/?saved=1"), "Sky")
        self.assertFalse(self.client.post(f"/favorites/{self.product.pk}/").json()["saved"])
        self.assertEqual(CartItem.objects.get().quantity, 3)

    def test_order_history_excludes_guest_and_other_accounts(self):
        Order.objects.create(owner="other", total_price=222333)
        self.client.post("/api/add-to-cart/", self.row, content_type="application/json")
        self.client.post("/checkout/")
        self.client.post("/login/", self.credentials)
        self.assertContains(self.client.get("/profile/orders/"), "chưa đặt đơn hàng")
        self.client.post("/api/add-to-cart/", self.row, content_type="application/json")
        self.client.post("/checkout/")
        history = self.client.get("/profile/orders/")
        self.assertEqual(history.context["orders"].paginator.count, 1)
        self.assertNotContains(history, "222.333")
        self.assertContains(history, "Sky")

    def test_password_change(self):
        self.client.force_login(self.user)
        new = "Another_PlUm71991!"
        change = {"old_password": "wrong", "new_password1": new, "new_password2": new}
        self.assertEqual(self.client.post("/profile/password/", change).status_code, 200)
        change["old_password"] = self.credentials["password"]
        self.assertRedirects(self.client.post("/profile/password/", change), "/profile/")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(new))
        self.assertFalse(self.user.check_password(self.credentials["password"]))
