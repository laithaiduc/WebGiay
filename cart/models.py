# cart/models.py
from pathlib import PurePosixPath
from django.core.validators import MinValueValidator
from django.db import models
from .validators import validate_glb, validate_missing_sizes


class ProductAsset(models.Model):
    """Small product GLBs stored off the ephemeral function filesystem."""
    name = models.CharField(max_length=100, primary_key=True)
    data = models.BinaryField()


class Collection(models.Model):
    name = models.CharField(max_length=90)
    slug = models.SlugField(unique=True)
    summary = models.CharField(max_length=200)
    cover = models.CharField(max_length=255)

    class Meta:
        ordering = ["pk"]

    def __str__(self):
        return self.name



class Product(models.Model):
    name = models.CharField(max_length=255)
    price = models.DecimalField(max_digits=12, decimal_places=0, validators=[MinValueValidator(0)])
    image = models.CharField(max_length=255)
    category = models.CharField(max_length=16, choices=[
        ("basketball", "Bóng rổ"), ("lifestyle", "Thời trang"),
        ("running", "Chạy bộ"), ("football", "Bóng đá"),
        ("trail", "Địa hình"), ("tennis", "Tennis"),
        ("training", "Tập luyện"), ("skate", "Trượt ván"),
    ], default="basketball")
    color = models.CharField("Màu chính", max_length=16, blank=True, choices=[
        ("black", "Đen"), ("white", "Trắng"), ("grey", "Xám"), ("blue", "Xanh dương"),
        ("green", "Xanh lá"), ("red", "Đỏ"), ("pink", "Hồng"), ("purple", "Tím"),
        ("orange", "Cam"), ("yellow", "Vàng"), ("beige", "Be"), ("brown", "Nâu"),
    ])
    original_price = models.DecimalField("Giá trước giảm", max_digits=12, decimal_places=0,
                                         blank=True, null=True, validators=[MinValueValidator(0)])
    unavailable_sizes = models.JSONField("Cỡ tạm hết", default=list, blank=True,
                                         validators=[validate_missing_sizes], help_text="Ví dụ [39, 42]")
    limited = models.BooleanField("Phiên bản giới hạn", default=False)
    min_size = models.PositiveSmallIntegerField("Cỡ nhỏ nhất", default=30)
    max_size = models.PositiveSmallIntegerField("Cỡ lớn nhất", default=50)
    collections = models.ManyToManyField(Collection, related_name="products", blank=True)
    colorway = models.CharField(max_length=80, blank=True)
    model_3d = models.FileField(upload_to="models/", blank=True, validators=[validate_glb],
                                help_text="GLB 2.0 tự chứa, tối đa 20 MB")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(min_size__gte=30, max_size__lte=50, min_size__lte=models.F("max_size")),
                name="valid_product_sizes",
                violation_error_message="Cỡ giày phải tăng dần trong khoảng 30–50.",
            )
        ]

    @property
    def sizes(self):
        return range(self.min_size, self.max_size + 1)

    def available(self, size):
        return size in self.sizes and size not in self.unavailable_sizes

    @property
    def on_sale(self):
        return bool(self.original_price and self.price < self.original_price)

    @property
    def profile(self):
        return {"gtcut.jpg": "gt", "kd17tb.jpg": "kd", "jd1.jpg": "jd"}.get(
            PurePosixPath(self.image).name.lower(), "generic"
        )


    def __str__(self):
        return self.name

# Model giỏ hàng bây giờ sẽ gọn hơn rất nhiều
class CartItem(models.Model):
    owner = models.CharField(max_length=64, null=True, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["owner", "product", "size"], name="unique_cart_size")
        ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    
    # Thông tin do người dùng chọn
    size = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField(default=1)
    
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.quantity} x {self.product.name} (Size: {self.size})"

    # Hàm để tính tổng giá của mục này
    def get_total_price(self):
        return self.product.price * self.quantity
    
class Order(models.Model):
    received_at = models.DateTimeField("Đã nhận lúc", null=True, blank=True, editable=False)
    owner = models.CharField(max_length=64, null=True, db_index=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    total_price = models.DecimalField(max_digits=20, decimal_places=0)
    def __str__(self):
        return f"Order #{self.id} - {self.created_at.strftime('%d/%m/%Y')}"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    price = models.DecimalField(max_digits=12, decimal_places=0) # <-- Quan trọng
    quantity = models.PositiveIntegerField()
    size = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.quantity} x {self.product.name} (Size: {self.size})"

class CustomerProfile(models.Model):
    user = models.OneToOneField("auth.User", on_delete=models.CASCADE, related_name="store_profile")
    phone = models.CharField(max_length=24, blank=True)
    address = models.CharField(max_length=255, blank=True)
    favorites = models.ManyToManyField(Product, blank=True, related_name="saved_by")

    def __str__(self):
        return self.user.get_username()
