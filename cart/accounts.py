from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from .forms import LoginForm, ProfileForm, SignupForm, account_labels
from .models import CartItem, CustomerProfile, Order, Product
from .views import owner, store_page


def return_path(request):
    path = request.POST.get("next") or request.GET.get("next", "")
    if path.startswith("/") and url_has_allowed_host_and_scheme(path, allowed_hosts=set()):
        return path
    return ""


@transaction.atomic
def sign_in(request, user):
    """Move only this session's unpurchased items and favorites to the signed-in account."""
    guest = request.session.pop("basket", None)
    saved = request.session.pop("favorites", [])
    login(request, user)
    if saved:
        profile, _ = CustomerProfile.objects.get_or_create(user=user)
        profile.favorites.add(*Product.objects.filter(pk__in=saved))
    if not guest:
        return
    # Use the same lock order as add_items to serialize merges of the same product.
    ids = CartItem.objects.filter(owner=guest).values("product_id")
    products = list(Product.objects.select_for_update(no_key=True).filter(pk__in=ids)
                    .order_by("pk").values_list("pk", flat=True))
    account = owner(request)
    rows = list(CartItem.objects.select_for_update().filter(
        owner__in=[account, guest], product_id__in=products
    ).order_by("pk"))
    current = {(i.product_id, i.size): i for i in rows if i.owner == account}
    limited = False
    for item in rows:
        if item.owner != guest:
            continue
        match = current.get((item.product_id, item.size))
        if match:
            total = match.quantity + item.quantity
            limited = limited or total > 99
            match.quantity = min(99, total)
            match.save(update_fields=["quantity"])
            item.delete()
        else:
            item.owner = account
            item.save(update_fields=["owner"])
    if limited:
        messages.warning(request, "Đã gộp giỏ hàng. Mỗi cỡ được giữ tối đa 99 đôi.")


@sensitive_post_parameters()
@never_cache
@require_http_methods(["GET", "POST"])
def access(request, signup=False):
    target = return_path(request)
    if request.user.is_authenticated:
        return redirect(target or "profile")
    data = request.POST if request.method == "POST" else None
    form = SignupForm(data) if signup else LoginForm(request, data=data)
    if data is not None and form.is_valid():
        with transaction.atomic():
            user = form.save() if signup else form.get_user()
            sign_in(request, user)
        if signup:
            messages.success(request, "Đã tạo tài khoản. Bạn có thể bổ sung thông tin cá nhân bên dưới.")
        return redirect(target or "profile")
    return store_page(request, "access", form=account_labels(form), signup=signup, next=target)


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def sign_out(request):
    if request.method == "POST":
        logout(request)
        messages.success(request, "Bạn đã đăng xuất.")
        return redirect("login")
    return store_page(request, "sign_out")


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def profile(request):
    details = CustomerProfile.objects.filter(user=request.user).values("phone", "address").first()
    form = ProfileForm(request.POST if request.method == "POST" else None,
                       instance=request.user, initial=details)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Đã lưu thông tin cá nhân.")
        return redirect("profile")
    return store_page(request, "account", section="profile", heading="Thông tin cá nhân", form=form)


@sensitive_post_parameters()
@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def change_password(request):
    form = PasswordChangeForm(request.user, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Đã đổi mật khẩu. Bạn vẫn đăng nhập trên thiết bị này.")
        return redirect("profile")
    return store_page(request, "account", section="password", heading="Đổi mật khẩu",
                      form=account_labels(form))


@never_cache
@login_required
def orders(request):
    orders = (Order.objects.filter(owner=owner(request)).order_by("-created_at", "-pk")
              .prefetch_related("items__product"))
    page = Paginator(orders, 8).get_page(request.GET.get("page"))
    return store_page(request, "account", section="orders", heading="Đơn hàng của tôi", orders=page)
