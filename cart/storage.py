from uuid import uuid4

from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_safe

from .models import Product, ProductAsset
from .validators import validate_glb


class ProductStorage(Storage):
    def _save(self, name, content):
        validate_glb(content)
        key = f"models/{uuid4()}.glb"
        ProductAsset.objects.create(name=key, data=content.read())
        return key

    def _open(self, name, mode="rb"):
        try:
            return ContentFile(bytes(ProductAsset.objects.get(pk=name).data), name=name)
        except ProductAsset.DoesNotExist as exc:
            raise FileNotFoundError(name) from exc

    def exists(self, name):
        return ProductAsset.objects.filter(pk=name).exists()

    def size(self, name):
        return self._open(name).size

    def delete(self, name):
        ProductAsset.objects.filter(pk=name).delete()

    def url(self, name):
        return reverse("product_model", kwargs={"name": name})


@require_safe
def product_model(request, name):
    if not Product.objects.filter(model_3d=name).exists():
        raise Http404
    asset = get_object_or_404(ProductAsset, pk=name)
    return HttpResponse(bytes(asset.data), content_type="model/gltf-binary")
