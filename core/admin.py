from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Product, Order, Rider, Delivery

# Custom User admin
class UserAdmin(BaseUserAdmin):
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email', 'phone_number')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Role info', {'fields': ('role',)}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'role', 'phone_number', 'password1', 'password2'),
        }),
    )

    list_display = ('username', 'email', 'role', 'is_staff')
    search_fields = ('username', 'email', 'phone_number')
    ordering = ('username',)

# Rider admin
class RiderAdmin(admin.ModelAdmin):
    list_display = ('user', 'location', 'is_available')
    search_fields = ('user__username', 'location')
    list_filter = ('is_available',)

# Delivery admin
class DeliveryAdmin(admin.ModelAdmin):
    list_display = ('order', 'rider', 'status', 'updated_at')
    search_fields = ('order_id', 'rideruser_username')
    list_filter = ('status',)

# Register all models
admin.site.register(User, UserAdmin)
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(Rider, RiderAdmin)
admin.site.register(Delivery, DeliveryAdmin)