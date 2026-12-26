from django.core.management.base import BaseCommand
from django.db import transaction
from cart.models import Collection, Product


# Demo prices in thousands of VND. The image number is stable across seed runs.
SHOES = [
    ("Aero Pulse", "running", "blue", "Xanh điện / Chanh", 2290, 38, 45),
    ("Terrace 82", "lifestyle", "beige", "Kem / Xanh rêu", 1490, 36, 44),
    ("Blaze High", "basketball", "red", "Đỏ / Đen", 2590, 39, 46),
    ("Cloud Bloom", "running", "pink", "Hồng phấn / Kem", 1390, 35, 41),
    ("Ridge Trek", "trail", "green", "Xanh rêu / Cam", 2190, 38, 45),
    ("Striker FG", "football", "white", "Trắng / Xanh dương", 1690, 37, 44),
    ("Deck Low", "skate", "blue", "Xanh navy / Trắng", 890, 36, 44),
    ("Rally Court", "tennis", "beige", "Kem / Đỏ rượu", 1790, 36, 43),
    ("Pace Carbon", "running", "orange", "Cam / Kem", 3190, 38, 46),
    ("Metro 2000", "lifestyle", "grey", "Bạc / Xanh navy", 1890, 36, 45),
    ("Gravity Mid", "basketball", "purple", "Tím / Đen", 2990, 39, 47),
    ("Pure One", "lifestyle", "white", "Trắng", 1190, 35, 45),
    ("Volt Speed FG", "football", "black", "Đen / Vàng neon", 2390, 38, 45),
    ("Baseline Ace", "tennis", "blue", "Xanh trời / Trắng", 2090, 35, 42),
    ("Summit Boot", "trail", "brown", "Nâu cát / Cam", 3290, 39, 46),
    ("Core Lift", "training", "black", "Đen / Trắng", 1590, 37, 45),
    ("Breeze Run", "running", "green", "Bạc hà / San hô", 1690, 35, 42),
    ("Deck High", "skate", "red", "Đỏ rượu / Kem", 1290, 37, 45),
    ("Sky Jump", "basketball", "blue", "Xanh dương / Cam", 2690, 38, 46),
    ("Retro Gum", "lifestyle", "brown", "Nâu caramel", 1390, 36, 44),
    ("Playmaker FG", "football", "green", "Xanh lá / Trắng", 1990, 37, 44),
    ("Canyon Trail", "trail", "beige", "Be / Đỏ đất", 2490, 36, 44),
    ("Flex Studio", "training", "purple", "Tím lavender", 990, 35, 41),
    ("Flash Pro", "running", "yellow", "Vàng / Đen", 3590, 39, 46),
]

COLLECTIONS = [
    ("duong-chay", "Trên đường chạy", "Từ buổi chạy đầu ngày đến vạch đích marathon.",
     [1, 4, 9, 17, 24]),
    ("xuong-pho", "Nhịp phố", "Giày cổ thấp, đế gum và những phối màu dễ mặc mỗi ngày.",
     ["jd1", 2, 7, 10, 12, 18, 20]),
    ("bong-ro", "Sân bóng rổ", "Những đôi giày nổi bật từ vạch ba điểm đến dưới vành rổ.",
     ["gtcut", "kd17tb", 3, 11, 19]),
    ("dia-hinh", "Vượt địa hình", "Giày đế gai cho đường mòn và những chuyến leo núi cuối tuần.",
     [5, 15, 22]),
    ("san-co", "Ra sân cỏ", "Ba phối màu giày đinh cho ngày thi đấu.",
     [6, 13, 21]),
    ("tap-luyen", "Giờ tập luyện", "Giày cho sân tennis và phòng tập, từ bước ngang đến bài tập tạ.",
     [8, 14, 16, 23]),
]


class Command(BaseCommand):
    help = "Bổ sung danh mục mẫu và bộ sưu tập, giữ các sản phẩm đã có."

    def add_arguments(self, parser):
        parser.add_argument("--if-empty", action="store_true", help="Chỉ tạo mẫu trên danh mục trống.")

    @transaction.atomic
    def handle(self, **options):
        if options["if_empty"] and (Product.objects.exists() or Collection.objects.exists()):
            return
        products = {}
        created = 0
        for key, name, price, category, color, colorway in [
            ("gtcut", "Nike GT Cut 2", 2800000, "basketball", "black", "Black / White"),
            ("kd17tb", "Nike KD 17 TB", 3499000, "basketball", "grey", "Wolf Grey / Black"),
            ("jd1", "Air Jordan 1 Low", 2650000, "lifestyle", "white", "White / Black"),
        ]:
            image = f"images/{key}.jpg"
            product = Product.objects.filter(image=image).first()
            if not product:
                product = Product.objects.create(image=image, name=name, price=price, category=category,
                                                 colorway=colorway, color=color)
                created += 1
            elif not product.color:
                product.color = color
                product.save(update_fields=["color"])
            products[key] = product

        for i, (name, category, color, colorway, price, low, high) in enumerate(SHOES, 1):
            image = f"images/catalog/ta{i:02}.webp"
            product = Product.objects.filter(image=image).first()
            if not product:
                product = Product.objects.create(
                    image=image, name=f"TA {name}", price=price * 1000, category=category,
                    color=color, colorway=colorway, min_size=low, max_size=high,
                )
                created += 1
            products[i] = product

        for i, (slug, name, summary, members) in enumerate(COLLECTIONS):
            collection, new = Collection.objects.get_or_create(slug=slug, defaults={
                "name": name, "summary": summary, "cover": f"images/catalog/cover{i}.webp",
            })
            if new:
                collection.products.add(*(products[key] for key in members))
        self.stdout.write(f"Added {created} products.")
