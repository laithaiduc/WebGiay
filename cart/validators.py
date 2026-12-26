import json
import struct
from django.conf import settings
from django.core.exceptions import ValidationError


def validate_glb(file):
    """Accept binary glTF with embedded resources only."""
    if file.size > settings.PRODUCT_GLB_MB * 1024 * 1024 or not file.name.lower().endswith(".glb"):
        raise ValidationError(f"Chọn tệp .glb tối đa {settings.PRODUCT_GLB_MB} MB.")
    try:
        file.seek(0)
        magic, version, size, length, kind = struct.unpack("<4sIII4s", file.read(20))
        if (magic, version, size, kind) != (b"glTF", 2, file.size, b"JSON") or length > size - 20:
            raise ValueError
        scene = json.loads(file.read(length))
        if scene["asset"]["version"] != "2.0" or not scene["meshes"]:
            raise ValueError
        for resource in scene.get("buffers", []) + scene.get("images", []):
            if "uri" in resource:
                raise ValueError
    except (ValueError, TypeError, KeyError, struct.error, RecursionError):
        raise ValidationError("Cần tệp GLB 2.0 có hình học và tài nguyên nhúng.") from None
    finally:
        file.seek(0)


def validate_missing_sizes(value):
    if not isinstance(value, list) or any(type(n) is not int or not 30 <= n <= 50 for n in value):
        raise ValidationError("Nhập danh sách cỡ EU, ví dụ [39, 42].")
