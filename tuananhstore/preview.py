"""Public catalog and try-on preview while a store database is being provisioned."""

from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils.deprecation import MiddlewareMixin


class CatalogOnly(MiddlewareMixin):
    allowed = {"home", "web", "collections", "collection", "product_detail",
               "product-list-api", "product-detail-api", "closet"}

    def process_view(self, request, view_func, view_args, view_kwargs):
        if request.method not in ("GET", "HEAD"):
            return JsonResponse({"error": "Bản xem thử chỉ cho phép xem sản phẩm và phối đồ."}, status=405)
        name = request.resolver_match.url_name
        if name not in self.allowed:
            return redirect("home")
        request.catalog_preview = True
        if name == "closet":
            from cart.models import Product
            from cart.views import store_page
            from closet.views import LOOKS, product_info
            state = dict(preview=True, private=True, decor={}, pairs=[], outfits=[], labels=LOOKS,
                         catalog=[product_info(p) for p in Product.objects.order_by("pk")])
            return store_page(request, "closet", state=state, title="Phòng phối đồ 3D")
