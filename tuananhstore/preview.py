"""Read-only catalog preview while a store database is being provisioned."""

from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils.deprecation import MiddlewareMixin


class CatalogOnly(MiddlewareMixin):
    allowed = {"home", "web", "collections", "collection", "product_detail",
               "product-list-api", "product-detail-api"}

    def process_view(self, request, view_func, view_args, view_kwargs):
        if request.method not in ("GET", "HEAD"):
            return JsonResponse({"error": "Bản xem thử chỉ cho phép xem sản phẩm."}, status=405)
        name = request.resolver_match.url_name
        if name not in self.allowed:
            return redirect("home")
        request.catalog_preview = True
