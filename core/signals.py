from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Order, Delivery, Rider

@receiver(post_save, sender=Order)
def handle_order_status(sender, instance, created, **kwargs):
    # Auto-set delivered_at timestamp
    if instance.status == 'delivered' and instance.delivered_at is None:
        instance.delivered_at = instance.delivered_at or instance.created_at
        instance.save()

    # Auto-create Delivery record if rider is assigned and no delivery exists
    if instance.rider and not Delivery.objects.filter(order=instance).exists():
        rider_profile = Rider.objects.filter(user=instance.rider).first()
        if rider_profile:
            Delivery.objects.create(order=instance, rider=rider_profile, status=instance.status)