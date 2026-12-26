from django.db.models import Q

from .models import Product


CATEGORIES = dict(Product._meta.get_field("category").choices)
COLORS = dict(Product._meta.get_field("color").choices)
PRICES = {
    "under-1": ("Dưới 1 triệu", Q(price__lt=1_000_000)),
    "1-2": ("1 đến dưới 2 triệu", Q(price__gte=1_000_000, price__lt=2_000_000)),
    "2-3": ("2 đến dưới 3 triệu", Q(price__gte=2_000_000, price__lt=3_000_000)),
    "over-3": ("Từ 3 triệu", Q(price__gte=3_000_000)),
}
SIZES = {str(n): f"EU {n}" for n in range(30, 51)}


def filter_products(products, params):
    query = params.get("q", "").strip()[:100]
    if query:
        products = products.filter(Q(name__icontains=query) | Q(colorway__icontains=query))
    for key, choices in [("category", CATEGORIES), ("color", COLORS)]:
        if params.getlist(key):
            products = products.filter(**{f"{key}__in": [k for k in choices if k in params.getlist(key)]})
    price = params.get("price")
    if price in PRICES:
        products = products.filter(PRICES[price][1])
    size = params.get("size")
    if size in SIZES:
        products = products.filter(min_size__lte=int(size), max_size__gte=int(size))
        # JSON arrays use different membership operations on SQLite and PostgreSQL.
        from django.db import connection
        if connection.vendor == "sqlite":
            from django.db.models.expressions import RawSQL
            products = products.exclude(pk__in=RawSQL(
                "SELECT p.id FROM cart_product p, json_each(p.unavailable_sizes) s WHERE s.value = %s",
                [int(size)],
            ))
        else:
            products = products.exclude(unavailable_sizes__contains=[int(size)])
    sort = params.get("sort")
    if sort in ("asc", "desc"):
        return products.order_by("price" if sort == "asc" else "-price", "pk")
    return products.order_by("pk")


def filter_context(request):
    params = request.GET.copy()
    params.pop("page", None)
    chips = []
    for key, labels in [("category", CATEGORIES), ("color", COLORS), ("size", SIZES),
                        ("price", {k: v[0] for k, v in PRICES.items()})]:
        values = params.getlist(key)
        for value, label in labels.items():
            if value not in values:
                continue
            rest = params.copy()
            rest.pop(key)
            for other in values:
                if other != value:
                    rest.appendlist(key, other)
            chips.append((label, f"?{rest.urlencode()}#products"))
    retained = [(key, value) for key, values in params.lists() if key != "sort"
                for value in values if value]
    return {
        "categories": CATEGORIES, "colors": COLORS, "size_options": SIZES,
        "prices": PRICES, "selected_categories": params.getlist("category"),
        "selected_colors": params.getlist("color"), "chips": chips, "retained": retained,
        "query": params.get("q", "").strip()[:100], "sort": params.get("sort"),
        "selected_size": params.get("size"), "selected_price": params.get("price"),
        "category": params.get("category") if len(params.getlist("category")) == 1 else None,
        "saved": params.get("saved") == "1",
    }
