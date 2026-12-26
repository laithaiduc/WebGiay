from django.contrib.auth.models import User
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from cart.models import Product
from .models import Closet, Pair


@receiver(post_save, sender=User)
def create_closet(sender, instance, created, raw, **kwargs):
    if created and not raw:
        Closet.objects.get_or_create(user=instance)


@receiver(pre_save, sender=Product)
def before_update(sender, instance, raw, **kwargs):
    if instance.pk and not raw:
        instance._previous = Product.objects.filter(pk=instance.pk).first()


@receiver(post_save, sender=Product)
def notify(sender, instance, raw, created, **kwargs):
    old = getattr(instance, "_previous", None)
    if raw or created or not old:
        return
    current = Product.objects.get(pk=instance.pk)
    watches = Pair.objects.filter(product=current, dream=True, watch=True)
    cheaper = current.price < old.price
    returned = [s for s in current.sizes if current.available(s) and not old.available(s)]
    if cheaper:
        watches.update(notification="Giá mới thấp hơn lần trước.")
    if returned:
        watches.filter(size__in=returned).update(
            notification="Đúng cỡ đã về hàng." + (" Giá cũng vừa giảm." if cheaper else "")
        )
