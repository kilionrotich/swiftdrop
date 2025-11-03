import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.contrib.auth import get_user_model
from django.utils import timezone

# Custom User model
class User(AbstractUser):
    ROLE_CHOICES = (
        ('customer', 'Customer'),
        ('shop_owner', 'Shop Owner'),
        ('rider', 'Rider'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    phone_number = models.CharField(max_length=15, unique=True, null=True, blank=True)

    def _str_(self):
        return f"{self.username} ({self.role})"

User = get_user_model()

# Product model (assumed to exist elsewhere)
# class Product(models.Model): ...

# Rider model
class Rider(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    location = models.CharField(max_length=100, blank=True, null=True)
    is_available = models.BooleanField(default=True)

    def process_payment(self, order):
        if order.status == 'delivered' and not order.is_paid:
            self.balance += order.delivery_fee
            self.save()
            order.is_paid = True
            order.save()

    def _str_(self):
        return f"{self.user.username} (Rider)"
    
class Product(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def _str_(self):
        return f"{self.name} - {self.owner.username}"   

# Order model
class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('in_transit', 'In Transit'),
        ('delivered', 'Delivered'),
        ('rejected', 'Rejected'),
    ]

    product = models.ForeignKey('Product', on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    rider = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='deliveries')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    shop_token = models.CharField(max_length=100, unique=True, blank=True, null=True)
    payment_token = models.CharField(max_length=100, unique=True, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    is_paid = models.BooleanField(default=False)

    def generate_tokens(self):
        self.shop_token = uuid.uuid4().hex
        self.payment_token = uuid.uuid4().hex
        self.save()

    def _str_(self):
        return f"Order #{self.id} - {self.product.name} x{self.quantity}"

# Delivery model
class Delivery(models.Model):
    STATUS_CHOICES = [
        ('in_transit', 'In Transit'),
        ('delivered', 'Delivered'),
    ]

    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    rider = models.ForeignKey(Rider, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_transit')
    updated_at = models.DateTimeField(auto_now=True)

    def _str_(self):
        return f"Delivery for Order #{self.order.id} - {self.status}"