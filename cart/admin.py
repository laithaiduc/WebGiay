from django.contrib import admin
from django.conf import settings
from .models import Collection, Product, CartItem, Order, OrderItem

# Hiển thị các OrderItem ngay bên trong trang chi tiết của Order
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    readonly_fields = ('product', 'price', 'quantity', 'size')
    can_delete = False
    extra = 0 # Không hiển thị ô để thêm mới

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'created_at', 'total_price', 'received_at')
    actions = ["mark_received"]

    @admin.action(description="Xác nhận đã giao và chuyển giày vào tủ")
    def mark_received(self, request, queryset):
        from closet.services import receive
        count = sum(receive(pk) for pk in queryset.values_list("pk", flat=True))
        self.message_user(request, f"Đã xác nhận {count} đơn.")
    inlines = [OrderItemInline]

@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}



@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "model_3d":
            kwargs["help_text"] = f"GLB 2.0 tự chứa, tối đa {settings.PRODUCT_GLB_MB} MB"
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    list_display = ('name', 'price', 'category', 'colorway', 'model_3d')
    search_fields = ('name', 'colorway')
    list_filter = ('category', 'color', 'collections')
    filter_horizontal = ('collections',)

admin.site.register(CartItem)
