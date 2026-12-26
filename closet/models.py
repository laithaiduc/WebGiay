from uuid import uuid4

from django.conf import settings
from django.db import models
from django.utils import timezone


class Closet(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="closet")
    key = models.UUIDField(default=uuid4, unique=True, editable=False)
    name = models.CharField(max_length=60, default="Tủ giày của tôi")
    public = models.BooleanField(default=False)
    decor = models.JSONField(default=dict, blank=True)
    likes = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="liked_closets", blank=True)
    followers = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="following_closets", blank=True)

    def __str__(self):
        return self.name


class Pair(models.Model):
    closet = models.ForeignKey(Closet, related_name="pairs", on_delete=models.CASCADE)
    dream = models.BooleanField(default=False)
    product = models.ForeignKey("cart.Product", on_delete=models.PROTECT, null=True)
    line = models.ForeignKey("cart.OrderItem", on_delete=models.SET_NULL, null=True)
    unit = models.PositiveIntegerField(default=0)
    position = models.PositiveIntegerField(default=0)
    lighting = models.JSONField(default=dict, blank=True)
    name = models.CharField(max_length=255)
    brand = models.CharField(max_length=80)
    color = models.CharField(max_length=80)
    size = models.PositiveSmallIntegerField()
    category = models.CharField(max_length=16)
    photo = models.BinaryField(null=True)
    mime = models.CharField(max_length=16, blank=True)
    purchased = models.DateField(default=timezone.localdate)
    price = models.DecimalField(max_digits=12, decimal_places=0, null=True)
    warranty = models.DateField(null=True)
    condition = models.CharField(max_length=22, default="Mới")
    rating = models.PositiveSmallIntegerField(default=0)
    notes = models.TextField(blank=True)
    review = models.TextField(blank=True)
    watch = models.BooleanField(default=True)
    notification = models.CharField(max_length=180, blank=True)
    arrival = models.CharField(max_length=12, blank=True)

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            models.UniqueConstraint(fields=["line", "unit"], name="closet_once_per_unit"),
            models.UniqueConstraint(fields=["closet", "product", "size"], condition=models.Q(dream=True),
                                    name="closet_unique_dream"),
        ]


class Wear(models.Model):
    pair = models.ForeignKey(Pair, related_name="wears", on_delete=models.CASCADE)
    day = models.DateField(default=timezone.localdate)
    count = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["pair", "day"], name="closet_daily_wear")]


class Outfit(models.Model):
    pair = models.ForeignKey(Pair, on_delete=models.CASCADE, related_name="outfits")
    name = models.CharField(max_length=60)
    look = models.JSONField()
    shared = models.BooleanField(default=False)
    key = models.UUIDField(default=uuid4, unique=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created", "-pk"]
