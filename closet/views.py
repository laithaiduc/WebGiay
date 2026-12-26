from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from cart.catalog import CATEGORIES
from cart.models import Order, Product
from cart.views import store_page
from .forms import AddPair, CONDITIONS, Decor, Details, Lighting, LOOKS, Look, THEMES
from .models import Closet, Outfit, Pair, Wear
from .services import achievements, annual, next_slot, receive, snapshot


def product_link(product):
    return dict(id=product.pk, profile=product.profile, model=product.model_3d.url if product.model_3d else "",
                url=reverse("product_detail", args=[product.pk]))


def product_info(product):
    return dict(**product_link(product), name=product.name, color=product.colorway, image=static(product.image),
                category=product.category, low=product.min_size, high=product.max_size,
                unavailable=product.unavailable_sizes, price=int(product.price), sale=product.on_sale,
                limited=product.limited)


def pair_info(pair, private):
    item = pair.product
    data = dict(id=pair.pk, name=pair.name, size=pair.size, brand=pair.brand, color=pair.color,
                category=pair.category, product=pair.product_id, dream=pair.dream, lighting=pair.lighting,
                image=static(item.image) if item else reverse("closet_photo", args=[pair.pk]) if pair.mime
                else static("closet/silhouette.svg"))
    if private:
        wears = list(pair.wears.all())
        data.update(notes=pair.notes, review=pair.review, rating=pair.rating, condition=pair.condition,
                    purchased=pair.purchased, price=pair.price, warranty=pair.warranty,
                    uses=sum(w.count for w in wears), last=max((w.day for w in wears), default=None),
                    delivered=bool(pair.line_id), watch=pair.watch, notice=pair.notification,
                    arrival=pair.arrival)
    return data


def inventory(closet):
    return closet.pairs.select_related("product").defer("photo").prefetch_related("wears")


def community(request):
    exhibits = (Closet.objects.filter(public=True, user__is_active=True)
                .annotate(total=Count("pairs", filter=Q(pairs__dream=False), distinct=True),
                          hearts=Count("likes", distinct=True)).order_by("-hearts", "pk"))
    if not request.user.is_authenticated:
        return exhibits
    if request.GET.get("following") == "1":
        exhibits = exhibits.filter(followers=request.user)
    return exhibits


@never_cache
def explore(request):
    page = Paginator(community(request), 24).get_page(request.GET.get("page"))
    return store_page(request, "explore", galleries=page)


@never_cache
def room(request, key=None, look=None):
    private = key is None
    if private:
        closet, _ = Closet.objects.get_or_create(user=request.user)
    else:
        closet = get_object_or_404(Closet, key=key, public=True, user__is_active=True)
    pairs = inventory(closet) if private else closet.pairs.filter(dream=False).only(
        "name", "brand", "size", "color", "category", "product_id", "dream", "lighting", "mime",
        "product__image", "product__model_3d"
    ).select_related("product")
    outfits = Outfit.objects.filter(pair__closet=closet)
    if not private:
        outfits = outfits.filter(shared=True)
    if look:
        outfits = [get_object_or_404(outfits, key=look)]
        pairs = pairs.filter(pk=outfits[0].pair_id)
    pairs, outfits = list(pairs), list(outfits)
    owned = [p for p in pairs if not p.dream]
    signed = request.user.is_authenticated
    data = dict(
        private=private, public=closet.public, name=closet.name, decor=closet.decor,
        url=reverse("showroom", args=[closet.key]), single=bool(look),
        likes=closet.likes.count(), followers=closet.followers.count(),
        liked=signed and closet.likes.filter(pk=request.user.pk).exists(),
        following=signed and closet.followers.filter(pk=request.user.pk).exists(),
        self=closet.user_id == request.user.pk, signed=signed,
        pairs=[pair_info(p, private) for p in pairs],
        outfits=[dict(id=o.pk, name=o.name, pair=o.pair_id, **o.look,
                      shared=o.shared, url=reverse("shared_look", args=[closet.key, o.key]))
                 for o in outfits],
        labels=LOOKS, categories=CATEGORIES, today=timezone.localdate(),
    )
    if private:
        data.update(achievements(owned, outfits, request.user), themes=THEMES, conditions=CONDITIONS,
                    catalog=[product_info(p) for p in Product.objects.order_by("pk")],
                    wrapped=annual(owned, timezone.localdate().year))
    else:
        products = {p.product_id: p.product for p in pairs if p.product_id}
        data["catalog"] = [product_link(product) for product in products.values()]
    return store_page(request, "closet", state=data, title=closet.name)


@never_cache
def photo(request, pk):
    pair = get_object_or_404(Pair.objects.select_related("closet"), pk=pk)
    if not pair.mime or (request.user.pk != pair.closet.user_id and
                         (not pair.closet.public or pair.dream or not pair.closet.user.is_active)):
        raise Http404
    return HttpResponse(bytes(pair.photo), content_type=pair.mime)


def checked(form):
    if not form.is_valid():
        raise ValidationError(next(iter(form.errors.values()))[0])
    return form.cleaned_data


def number(value):
    text = str(value)
    if not (len(text) <= 19 and text.isascii() and text.isdigit() and 0 < int(text) < 2**63):
        raise ValidationError("Mã không hợp lệ.")
    return int(value)


def add(closet, data, files, dream):
    fields = checked(AddPair(data, files))
    product_id = fields.pop("product")
    upload = fields.pop("photo")
    uses = fields.pop("uses")
    if product_id:
        product = get_object_or_404(Product, pk=product_id)
        if fields["size"] not in product.sizes:
            raise ValidationError("Chọn cỡ thuộc dòng giày này.")
        fields.update(snapshot(product))
    elif dream:
        raise ValidationError("Hãy chọn sản phẩm trong cửa hàng.")
    elif upload:
        fields.update(photo=upload, mime="image/webp")
    if dream and closet.pairs.filter(product_id=product_id, dream=True, size=fields["size"]).exists():
        raise ValidationError("Mẫu và cỡ này đã nằm trong tủ mơ ước.")
    pair = closet.pairs.create(dream=dream, product_id=product_id, position=next_slot(closet, dream),
                               arrival="" if dream else "box", **fields)
    if uses and not dream:
        Wear.objects.create(pair=pair, count=uses, day=pair.purchased)
    return {"id": pair.pk}


def closet_level(closet, user):
    owned = closet.pairs.filter(dream=False).select_related("product").defer("photo")
    looks = Outfit.objects.filter(pair__closet=closet)
    return achievements(owned, looks, user)["level"]


def update(closet, request, action):
    data = request.POST
    if action in ("add", "dream"):
        return add(closet, data, request.FILES, action == "dream")
    if action == "reorder":
        order = [number(x) for x in data.getlist("ids")]
        pairs = list(closet.pairs.filter(dream=data.get("dream") == "1").only("position"))
        if sorted(order) != sorted(p.pk for p in pairs):
            raise ValidationError("Tủ vừa thay đổi, hãy tải lại trang.")
        positions = {pk: i for i, pk in enumerate(order, 1)}
        for pair in pairs:
            pair.position = positions[pair.pk]
        Pair.objects.bulk_update(pairs, ["position"])
    elif action == "decor":
        fields = checked(Decor(data))
        level = closet_level(closet, request.user)
        if (THEMES[fields["theme"]] > level or (level < 3 and fields["sticker"] != "none")
                or (fields["aura"] and level < 5)):
            raise ValidationError("Bạn chưa mở khóa lựa chọn này.")
        if level < 2:
            fields.pop("light")
        closet.name = fields.pop("name")
        closet.decor = fields
        closet.save(update_fields=["name", "decor"])
    elif action == "privacy":
        closet.public = data.get("public") == "1"
        closet.save(update_fields=["public"])
        if not closet.public:
            Outfit.objects.filter(pair__closet=closet, shared=True).update(shared=False)
    elif action == "seen":
        closet.pairs.filter(pk__in=[number(x) for x in data.getlist("ids")]).update(arrival="")
    elif action in ("share-look", "remove-look"):
        look = get_object_or_404(Outfit, pk=number(data.get("id")), pair__closet=closet)
        if action == "remove-look":
            look.delete()
        else:
            look.shared = data.get("shared") == "1"
            if look.shared and not closet.public:
                raise ValidationError("Hãy bật tủ công khai trước khi chia sẻ outfit.")
            look.save(update_fields=["shared"])
    else:
        pair = get_object_or_404(closet.pairs, pk=number(data.get("id")))
        if action == "delete":
            if pair.line_id:
                raise ValidationError("Không thể xóa đôi giày từ đơn đã nhận.")
            if pair.outfits.exists():
                raise ValidationError("Hãy xóa các outfit dùng đôi giày này trước.")
            pair.delete()
        elif action == "lighting":
            lighting = {}
            if data.get("custom") == "1":
                lighting = checked(Lighting(data))
                if closet_level(closet, request.user) < 2:
                    lighting.pop("light")
            pair.lighting = lighting
            pair.save(update_fields=["lighting"])
        elif action == "watch" and pair.dream:
            pair.watch = data.get("watch") == "1"
            pair.notification = ""
            pair.save(update_fields=["watch", "notification"])
        elif pair.dream:
            raise ValidationError("Đôi giày chưa thuộc bộ sưu tập.")
        elif action == "edit":
            fields = checked(Details(data))
            if fields["warranty"] and fields["warranty"] < pair.purchased:
                raise ValidationError("Ngày hết bảo hành phải sau ngày mua.")
            for key, value in fields.items():
                setattr(pair, key, value)
            pair.save(update_fields=list(fields))
        elif action == "wear":
            wear, created = Wear.objects.get_or_create(pair=pair, day=timezone.localdate())
            if not created:
                Wear.objects.filter(pk=wear.pk).update(count=F("count") + 1)
        elif action == "outfit":
            look = checked(Look(data))
            name = look.pop("name")
            Outfit.objects.create(pair=pair, name=name, look=look)
        else:
            raise Http404
    return {}


@login_required
@require_POST
def mutate(request, action):
    try:
        with transaction.atomic():
            closet, _ = Closet.objects.select_for_update().get_or_create(user=request.user)
            result = update(closet, request, action)
    except ValidationError as error:
        if action == "dream" and request.POST.get("from_product"):
            messages.info(request, error.messages[0])
            return redirect("/closet/#dream")
        return JsonResponse({"error": error.messages[0]}, status=400)
    if action == "dream" and request.POST.get("from_product"):
        return redirect("/closet/#dream")
    return JsonResponse(result)


@login_required
@require_POST
def confirm(request, pk):
    try:
        receive(pk, request.user)
    except Order.DoesNotExist:
        raise Http404
    return redirect("closet")


@login_required
@never_cache
def wrapped(request, year):
    if year < 1900 or year > timezone.localdate().year:
        raise Http404
    return JsonResponse(annual(inventory(request.user.closet).filter(dream=False), year))


@login_required
@require_POST
@transaction.atomic
def social(request, key, action):
    closet = get_object_or_404(Closet.objects.select_for_update(), key=key, public=True, user__is_active=True)
    if request.user == closet.user or action not in ("like", "follow"):
        raise Http404
    group = closet.likes if action == "like" else closet.followers
    if request.POST.get("enabled") == "1":
        group.add(request.user)
    else:
        group.remove(request.user)
    return JsonResponse({"total": group.count()})
