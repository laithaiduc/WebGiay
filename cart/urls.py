from django.urls import path

from . import accounts, storage, views

urlpatterns = [
    path("", views.home, name="home"),
    path("login/", accounts.access, name="login"),
    path("register/", accounts.access, {"signup": True}, name="signup"),
    path("logout/", accounts.sign_out, name="logout"),
    path("profile/", accounts.profile, name="profile"),
    path("profile/password/", accounts.change_password, name="password_change"),
    path("profile/orders/", accounts.orders, name="orders"),
    path("web/", views.home, name="web"),
    path("collections/", views.collections, name="collections"),
    path("collections/<slug:slug>/", views.home, name="collection"),
    path("cart/", views.cart_page, name="cart_page"),
    path("favorites/<int:pk>/", views.toggle_favorite, name="favorite"),
    path("products/<int:product_id>/", views.product_detail_view, name="product_detail"),
    path("assets/<path:name>", storage.product_model, name="product_model"),
    path("update-quantity/<int:item_id>/", views.update_quantity, name="update_quantity"),
    path("delete-item/<int:item_id>/", views.delete_item, name="delete_item"),
    path("checkout/", views.checkout, name="checkout"),
    path("api/add-to-cart/", views.add_to_cart_api, name="add_to_cart_api"),
    path("api/cart-items/", views.CartItemListAPIView.as_view(), name="cart_item_list_api"),
    path("api/products/", views.ProductListAPIView.as_view(), name="product-list-api"),
    path("api/products/<int:pk>/", views.ProductDetailAPIView.as_view(), name="product-detail-api"),
    path("api/orders/", views.OrderListAPIView.as_view(), name="order-list-api"),
    path("api/orders/<int:pk>/", views.OrderDetailAPIView.as_view(), name="order-detail-api"),
    path("api/add-multiple-to-cart/", views.add_multiple_to_cart_api, name="add_multiple_to_cart_api"),
    path("api/register/", views.RegisterView.as_view(), name="register"),
]
