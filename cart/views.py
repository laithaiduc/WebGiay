from collections import Counter
from uuid import uuid4

from django.contrib import messages
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from rest_framework import generics
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser, SAFE_METHODS
from rest_framework_simplejwt.authentication import JWTAuthentication

from .forms import AddToCartForm, QuantityForm
from .catalog import CATEGORIES, filter_context, filter_products
from .models import Collection, CartItem, CustomerProfile, Order, OrderItem, Product
from .serializers import CartItemSerializer, OrderSerializer, ProductSerializer, RegisterSerializer


def owner(request):
    if request.user.is_authenticated:
        return f"user:{request.user.pk}"
    if "basket" not in request.session:
        request.session["basket"] = uuid4().hex
    return request.session["basket"]


def basket(request):
    if not request.user.is_authenticated and "basket" not in request.session:
        return CartItem.objects.none()
    return CartItem.objects.filter(owner=owner(request))


def favorite_ids(request):
    if request.user.is_authenticated:
        return Product.objects.filter(saved_by__user=request.user).values_list("pk", flat=True)
    return request.session.get("favorites", [])


def store_page(request, template, **context):
    if "count" not in context:
        context["count"] = basket(request).aggregate(total=Sum("quantity", default=0))["total"]
    context["favorites"] = set(favorite_ids(request))
    return render(request, f"cart/{template}.html", context)


def collections(request):
    groups = Collection.objects.annotate(total=Count("products")).filter(total__gt=0).order_by("pk")
    return store_page(request, "collections", groups=groups, collection_index=True)


def home(request, slug=None):
    context = filter_context(request)
    collection = get_object_or_404(Collection, slug=slug) if slug else None
    products = collection.products.all() if collection else Product.objects.all()
    if context["saved"]:
        products = products.filter(pk__in=favorite_ids(request))
    page = Paginator(filter_products(products, request.GET), 12).get_page(request.GET.get("page"))
    landing = not (collection or context["chips"] or context["query"] or context["saved"])
    featured = []
    groups = []
    if landing and page.number == 1:
        featured = list(Product.objects.order_by("pk")[:3]) if context["sort"] else list(page)[:3]
        groups = Collection.objects.annotate(total=Count("products")).filter(total__gt=0).order_by("pk")[:3]
    heading = "Tất cả sản phẩm"
    if collection:
        heading = collection.name
    elif context["saved"]:
        heading = "Yêu thích"
    elif context["query"]:
        heading = f'Kết quả cho “{context["query"]}”'
    elif context["category"] in CATEGORIES:
        heading = "Giày " + CATEGORIES[context["category"]].lower()
    elif context["chips"]:
        heading = "Sản phẩm phù hợp"
    return store_page(request, "home", products=page, featured=featured, groups=groups, landing=landing,
                      collection=collection, heading=heading, **context)


@require_POST
@transaction.atomic
def toggle_favorite(request, pk):
    get_object_or_404(Product, pk=pk)
    if request.user.is_authenticated:
        profile, _ = CustomerProfile.objects.select_for_update().get_or_create(user=request.user)
        saved = profile.favorites.filter(pk=pk).exists()
        if saved:
            profile.favorites.remove(pk)
        else:
            profile.favorites.add(pk)
        return JsonResponse({"saved": not saved})
    favorites = set(request.session.get("favorites", []))
    favorites.symmetric_difference_update([pk])
    request.session["favorites"] = sorted(favorites)
    return JsonResponse({"saved": pk in favorites})


def cart_page(request):
    items = list(basket(request).select_related("product").order_by("-added_at"))
    return store_page(request, "cart", items=items, total=sum(i.get_total_price() for i in items),
                      count=sum(i.quantity for i in items))


def product_detail_view(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    return store_page(request, "product_detail", product=product, sizes=product.sizes,
                      selected_size=request.GET.get("size", "40"), groups=product.collections.all())


class GuestSessionAuthentication(SessionAuthentication):
    def authenticate(self, request):
        # DRF normally skips CSRF checks on anonymous sessions.
        result = super().authenticate(request)
        if result is None:
            self.enforce_csrf(request)
        return result


def basket_action(view):
    view = authentication_classes([JWTAuthentication, GuestSessionAuthentication])(view)
    view = permission_classes([AllowAny])(view)
    return api_view(["POST"])(view)


@basket_action
def update_quantity(request, item_id):
    form = QuantityForm(request.data if isinstance(request.data, dict) else {})
    if not form.is_valid():
        if request.auth:
            return JsonResponse({"error": "Số lượng phải từ 1 đến 99."}, status=400)
        messages.error(request, "Số lượng phải từ 1 đến 99.")
    else:
        basket(request).filter(pk=item_id).update(quantity=form.cleaned_data["quantity"])
    return JsonResponse({"ok": True}) if request.auth else redirect("cart_page")


@basket_action
def delete_item(request, item_id):
    basket(request).filter(pk=item_id).delete()
    return JsonResponse({"ok": True}) if request.auth else redirect("cart_page")


@basket_action
@transaction.atomic
def checkout(request):
    items = list(basket(request).select_related("product").select_for_update(of=("self",)).order_by("pk"))
    if not items:
        if request.auth:
            return JsonResponse({"error": "Giỏ hàng trống."}, status=400)
        return redirect("cart_page")
    if any(not i.product.available(i.size) for i in items):
        error = "Có cỡ vừa hết hàng. Hãy xóa đôi hết hàng trước khi đặt."
        if request.auth:
            return JsonResponse({"error": error}, status=400)
        messages.error(request, error)
        return redirect("cart_page")
    order = Order.objects.create(owner=owner(request), total_price=sum(i.get_total_price() for i in items))
    OrderItem.objects.bulk_create([
        OrderItem(order=order, product=i.product, price=i.product.price, quantity=i.quantity, size=i.size)
        for i in items
    ])
    basket(request).filter(pk__in=[i.pk for i in items]).delete()
    if request.auth:
        return JsonResponse(OrderSerializer(order).data, status=201)
    return store_page(request._request, "thank_you", order=order)


def add_items(request, rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        return JsonResponse({"error": "Cần từ 1 đến 100 mục."}, status=400)
    amounts = Counter()
    for row in rows:
        if not isinstance(row, dict):
            return JsonResponse({"error": "Mục không hợp lệ."}, status=400)
        form = AddToCartForm({"quantity": 1, **row})
        if not form.is_valid():
            return JsonResponse({"error": "Kiểm tra mã sản phẩm, cỡ (30–50) và số lượng (1–99)."}, status=400)
        data = form.cleaned_data
        amounts[data["product_id"], data["size"]] += data["quantity"]

    with transaction.atomic():
        ids = {pk for pk, _ in amounts}
        products = {p.pk: p for p in Product.objects.select_for_update(no_key=True)
                    .filter(pk__in=ids).only("min_size", "max_size", "unavailable_sizes").order_by("pk")}
        if len(products) != len(ids):
            return JsonResponse({"error": "Không tìm thấy sản phẩm."}, status=400)
        if any(not products[pk].available(size) for pk, size in amounts):
            return JsonResponse({"error": "Cỡ đã chọn không có cho mẫu giày này."}, status=400)
        current = {(i.product_id, i.size): i for i in
                   basket(request).select_for_update().filter(product_id__in=ids).order_by("pk")}
        new, changed = [], []
        for key, amount in amounts.items():
            item = current.get(key)
            if item:
                item.quantity += amount
                changed.append(item)
            else:
                item = CartItem(owner=owner(request), product_id=key[0], size=key[1], quantity=amount)
                new.append(item)
            if item.quantity > 99:
                return JsonResponse({"error": "Tối đa 99 đôi mỗi cỡ."}, status=400)
        CartItem.objects.bulk_create(new)
        CartItem.objects.bulk_update(changed, ["quantity"])
    return JsonResponse({"message": "Đã thêm vào giỏ hàng."})


@basket_action
def add_to_cart_api(request):
    data = request.data
    if request.content_type.split(";")[0] == "application/x-www-form-urlencoded":
        response = add_items(request, [data.dict()])
        if response.status_code != 200:
            messages.error(request, "Kiểm tra cỡ và số lượng. Tối đa 99 đôi mỗi cỡ.")
        return redirect("cart_page")
    return add_items(request, [data])


@basket_action
def add_multiple_to_cart_api(request):
    return add_items(request, request.data)


class CatalogPermission(IsAdminUser):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or super().has_permission(request, view)


class ProductListAPIView(generics.ListCreateAPIView):
    def get_queryset(self):
        params = self.request.query_params
        products = Product.objects.prefetch_related("collections")
        if slug := params.get("collection"):
            products = products.filter(collections__slug=slug)
        return filter_products(products, params)

    serializer_class = ProductSerializer
    permission_classes = [CatalogPermission]


class ProductDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [CatalogPermission]


class CartItemListAPIView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CartItemSerializer

    def get_queryset(self):
        return basket(self.request).order_by("-added_at")


class OrderAccess:
    serializer_class = OrderSerializer

    def get_queryset(self):
        orders = Order.objects.prefetch_related("items").order_by("-created_at")
        return orders if self.request.user.is_staff else orders.filter(owner=owner(self.request))


class OrderListAPIView(OrderAccess, generics.ListAPIView):
    pass


class OrderDetailAPIView(OrderAccess, generics.RetrieveAPIView):
    pass


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [AllowAny]
    serializer_class = RegisterSerializer
