from rest_framework import serializers
from .models import Product, CartItem, Order, OrderItem
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['id', 'name', 'price', 'image', 'category', 'colorway', 'model_3d', 'profile',
                  'color', 'min_size', 'max_size', 'collections', 'unavailable_sizes', 'limited', 'original_price']

    def validate(self, attrs):
        low = attrs.get("min_size", getattr(self.instance, "min_size", 30))
        high = attrs.get("max_size", getattr(self.instance, "max_size", 50))
        if not 30 <= low <= high <= 50:
            raise serializers.ValidationError("Cỡ giày phải tăng dần trong khoảng 30–50.")
        return attrs

class CartItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = CartItem
        fields = ['id', 'product', 'size', 'quantity', 'added_at']

class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ['product', 'price', 'quantity', 'size']

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True) # Đây là phần lồng nhau

    class Meta:
        model = Order
        fields = ['id', 'created_at', 'received_at', 'total_price', 'items']

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('username', 'password', 'email', 'first_name', 'last_name')

    def validate(self, attrs):
        validate_password(attrs['password'], User(username=attrs['username'], email=attrs.get('email', '')))
        return attrs

    def create(self, validated_data):
        # Lệnh này cực quan trọng: Nó giúp băm (hash) mật khẩu trước khi lưu vào Postgres
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        return user
