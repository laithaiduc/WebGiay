from collections import Counter
from datetime import date

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from cart.models import Order
from .models import Closet, Outfit, Pair

LEVELS = [
    (0, "Rookie", "Tủ mặc định"),
    (50, "Explorer", "Màu đèn RGB"),
    (120, "Sneaker Lover", "Sticker"),
    (240, "Collector", "Chủ đề cao cấp"),
    (420, "Sneakerhead", "Hào quang hologram"),
    (700, "Legend", "Tủ Futuristic"),
]


def next_slot(closet, dream=False):
    return (closet.pairs.filter(dream=dream).aggregate(end=Max("position"))["end"] or 0) + 1


def snapshot(product):
    return dict(name=product.name, color=product.colorway or product.get_color_display() or "Khác",
                brand="Jordan" if product.name.startswith("Air Jordan") else product.name.split()[0],
                category=product.category)


@transaction.atomic
def receive(order_id, user=None):
    orders = Order.objects.select_for_update()
    if user:
        orders = orders.filter(owner=f"user:{user.pk}")
    order = orders.get(pk=order_id)
    if order.received_at:
        return False
    if order.owner and order.owner.startswith("user:"):
        uid = int(order.owner.split(":")[1])
        closet = Closet.objects.select_for_update().filter(user_id=uid).first()
        if closet:
            position = next_slot(closet)
            pending = []
            for line in order.items.select_related("product").order_by("pk"):
                wish = closet.pairs.filter(dream=True, product=line.product, size=line.size).first()
                for unit in range(line.quantity):
                    fields = dict(**snapshot(line.product), line=line, unit=unit, size=line.size, price=line.price,
                                  purchased=timezone.localdate(order.created_at), position=position)
                    if unit == 0 and wish:
                        for key, value in fields.items():
                            setattr(wish, key, value)
                        wish.dream = False
                        wish.notification = ""
                        wish.arrival = "unlock"
                        wish.save()
                    else:
                        pending.append(Pair(closet=closet, product=line.product, arrival="box", **fields))
                    position += 1
            Pair.objects.bulk_create(pending, batch_size=200)
    order.received_at = timezone.now()
    order.save(update_fields=["received_at"])
    return True


def achievements(pairs, user):
    info = getattr(user, "store_profile", None)
    complete = bool(info and info.phone and info.address and user.first_name and user.last_name and user.email)
    count = len(pairs)
    reviews = sum(bool(p.rating) for p in pairs)
    purchases = sum(bool(p.line_id) for p in pairs)
    # Preserve previously earned points without fetching or exposing saved looks.
    legacy_xp = 20 * Outfit.objects.filter(pair__closet__user=user).count()
    xp = 50*purchases + 20*(count-purchases) + 15*reviews + legacy_xp + 50*complete
    level = sum(xp >= threshold for threshold, *_ in LEVELS)
    colors = {p.product.color if p.product and p.product.color else p.color.casefold().strip() for p in pairs}
    rare = any(p.product and p.product.limited for p in pairs)
    return dict(level=level, xp=xp, levels=LEVELS, badges=[
        ("First Step", "Sở hữu đôi đầu tiên", count >= 1),
        ("Sneaker Lover", "Sưu tầm 5 đôi", count >= 5),
        ("Color Hunter", "Sở hữu 5 màu", len(colors) >= 5),
        ("Collector", "Sưu tầm 20 đôi", count >= 20),
        ("Rare Hunter", "Sở hữu bản giới hạn", rare),
    ])


def annual(pairs, year):
    present = [p for p in pairs if p.purchased <= date(year, 12, 31)]
    wears = [(sum(w.count for w in p.wears.all() if w.day.year == year), p.name) for p in present]
    best = max(wears, default=(0, ""))

    def favorite(values):
        return Counter(values).most_common(1)[0][0] if present else "—"

    styles = {"basketball": "Basketball", "lifestyle": "Minimal Streetwear", "running": "Running",
              "skate": "Skate", "training": "Training", "trail": "Outdoor", "tennis": "Tennis",
              "football": "Football"}
    return dict(year=year, count=len(present), added=sum(p.purchased.year == year for p in present),
                value=sum(int(p.price or 0) for p in present), unknown=sum(p.price is None for p in present),
                brand=favorite(p.brand for p in present), color=favorite(
                    p.product.get_color_display() if p.product and p.product.color else p.color for p in present),
                best=best[1] if best[0] else "—", wears=best[0],
                style=favorite(styles.get(p.category, "Khác") for p in present))
