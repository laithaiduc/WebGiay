from io import BytesIO

from PIL import Image, ImageOps
from django import forms
from django.utils import timezone

from cart.catalog import CATEGORIES

CONDITIONS = ["Mới", "Như mới", "Tốt", "Đã cũ", "Cần sửa"]
THEMES = {"Minimalist": 1, "Industrial": 1, "Japanese": 1, "Luxury": 4,
          "Cyberpunk": 4, "Streetwear": 4, "Futuristic": 6}
STICKERS = ["none", "bolt", "crown", "star", "love"]
LOOKS = {
    "top": {"tee": "Áo thun", "hood": "Hoodie", "jersey": "Áo bóng rổ"},
    "pants": {"jeans": "Jeans", "jogger": "Jogger", "short": "Quần short"},
    "accessory": {"cap": "Mũ lưỡi trai", "bag": "Túi đeo chéo", "none": "Không dùng"},
}


def choice(values):
    return forms.ChoiceField(choices=[(key, key) for key in values])


def rgb():
    return forms.RegexField(regex=r"^#[a-fA-F0-9]{6}$", max_length=7)


class AddPair(forms.Form):
    product = forms.IntegerField(min_value=1, max_value=2**63-1, required=False)
    size = forms.IntegerField(min_value=15, max_value=60)
    name = forms.CharField(max_length=120, required=False)
    brand = forms.CharField(max_length=80, required=False)
    color = forms.CharField(max_length=80, required=False)
    category = forms.ChoiceField(choices=CATEGORIES, required=False)
    price = forms.IntegerField(min_value=0, max_value=999999999999, required=False)
    purchased = forms.DateField(required=False)
    warranty = forms.DateField(required=False)
    uses = forms.IntegerField(min_value=0, max_value=100000, required=False)
    photo = forms.ImageField(required=False)

    def clean_photo(self):
        f = self.cleaned_data["photo"]
        if f and (f.size > 2*1024*1024 or f.image.format not in ("JPEG", "PNG", "WEBP")
                  or f.image.width*f.image.height > 16000000):
            raise forms.ValidationError("Ảnh JPG, PNG hoặc WebP tối đa 2 MB, 16 megapixel.")
        if not f:
            return None
        # Only keep display pixels. Never expose the uploaded file or its GPS metadata.
        try:
            f.seek(0)
            with Image.open(f) as source:
                source.thumbnail((1200, 1200))
                picture = ImageOps.exif_transpose(source).convert("RGBA")
                picture.info.clear()
                encoded = BytesIO()
                picture.save(encoded, format="WEBP", quality=90)
                return encoded.getvalue()
        except (OSError, ValueError, SyntaxError):
            raise forms.ValidationError("Không đọc được ảnh giày. Hãy chọn ảnh khác.") from None

    def clean(self):
        data = super().clean()
        if not data.get("product") and not all(data.get(k) for k in ["name", "color", "brand", "category"]):
            raise forms.ValidationError("Điền tên, thương hiệu, loại giày và màu sắc.")
        data["purchased"] = data.get("purchased") or timezone.localdate()
        if data["purchased"] > timezone.localdate():
            raise forms.ValidationError("Ngày mua không được ở tương lai.")
        if data.get("warranty") and data["warranty"] < data["purchased"]:
            raise forms.ValidationError("Ngày hết bảo hành phải sau ngày mua.")
        return data


class Details(forms.Form):
    condition = choice(CONDITIONS)
    rating = forms.IntegerField(min_value=0, max_value=5)
    notes = forms.CharField(required=False, max_length=1500)
    review = forms.CharField(required=False, max_length=800)
    warranty = forms.DateField(required=False)


class Lighting(forms.Form):
    light = rgb()
    intensity = forms.IntegerField(min_value=0, max_value=100)


class Decor(Lighting):
    name = forms.CharField(max_length=60)
    theme = choice(THEMES)
    material = choice(["auto", "wood", "glass", "steel", "stone"])
    wall = choice(["auto", "grid", "track", "city", "mountain"])
    columns = forms.IntegerField(min_value=2, max_value=5)
    angle = forms.IntegerField(min_value=-25, max_value=25)
    sticker = choice(STICKERS)
    aura = forms.BooleanField(required=False)


class Look(forms.Form):
    name = forms.CharField(max_length=60)
    top = choice(LOOKS["top"])
    pants = choice(LOOKS["pants"])
    accessory = choice(LOOKS["accessory"])
    shirtColor = rgb()
    pantsColor = rgb()
    accent = rgb()
