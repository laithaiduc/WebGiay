import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction

from .models import CustomerProfile


class QuantityForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, max_value=99)


class AddToCartForm(QuantityForm):
    product_id = forms.IntegerField(min_value=1, max_value=2**63 - 1)
    size = forms.IntegerField(min_value=30, max_value=50)


class LoginForm(AuthenticationForm):
    error_messages = {
        "invalid_login": "Tên đăng nhập hoặc mật khẩu chưa đúng.",
        "inactive": "Tài khoản chưa được kích hoạt.",
    }


class SignupForm(UserCreationForm):
    email = forms.EmailField(max_length=254, widget=forms.EmailInput(attrs={"autocomplete": "email"}))

    class Meta(UserCreationForm.Meta):
        fields = ("username", "email")


class ProfileForm(forms.ModelForm):
    phone = forms.CharField(label="Số điện thoại", max_length=24, required=False,
                            widget=forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel"}))
    address = forms.CharField(label="Địa chỉ", max_length=255, required=False,
                              widget=forms.Textarea(attrs={"autocomplete": "street-address", "rows": 3}))

    class Meta:
        model = User
        fields = ("last_name", "first_name", "email")
        labels = {"last_name": "Họ và tên đệm", "first_name": "Tên", "email": "Email"}
        widgets = {
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }

    def clean_phone(self):
        number = re.sub(r"[ ().-]", "", self.cleaned_data["phone"])
        if self.cleaned_data["phone"] and not re.fullmatch(r"\+?[0-9]{8,15}", number):
            raise forms.ValidationError("Nhập số điện thoại từ 8 đến 15 chữ số.")
        return number

    @transaction.atomic
    def save(self):
        user = super().save()
        CustomerProfile.objects.update_or_create(user=user, defaults={
            "phone": self.cleaned_data["phone"], "address": self.cleaned_data["address"],
        })
        return user


def account_labels(form):
    labels = {
        "username": "Tên đăng nhập", "password": "Mật khẩu", "email": "Email",
        "password1": "Mật khẩu", "password2": "Nhập lại mật khẩu",
        "old_password": "Mật khẩu hiện tại", "new_password1": "Mật khẩu mới",
        "new_password2": "Nhập lại mật khẩu mới",
    }
    for name, field in form.fields.items():
        if name in labels:
            field.label = labels[name]
        field.help_text = ""
        if name == "username":
            field.widget.attrs["autocomplete"] = "username"
        if name in ("password1", "new_password1"):
            field.help_text = "Dùng ít nhất 8 ký tự, tránh mật khẩu phổ biến hoặc chỉ gồm chữ số."
    return form
