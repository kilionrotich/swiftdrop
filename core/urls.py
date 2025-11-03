from django.urls import path
from core.views import customer_dashboard
from .views import (
    home_view,
    rider_dashboard,
    shop_dashboard,
    signup_view,
    login_view,
    logout_view,
    dashboard_view,
    add_product_view,
    place_order_view,
    shop_order_approval_view,
    update_order_status,
    rider_assign_view,
    scan_shop_qr,
    scan_customer_qr,
    shop_qr_view,
    customer_qr_view,
    rider_metrics_view,
    rider_history_view,
    customer_order_tracking,
    shop_order_tracking,
    customer_dashboard
)

urlpatterns = [
    path('', home_view, name='home'),
    path('signup/', signup_view, name='signup'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('dashboard/', dashboard_view, name='dashboard'),
    path('products/add/', add_product_view, name='add_product'),
    path('orders/place/', place_order_view, name='place_order'),
    path('orders/<int:order_id>/update/', update_order_status, name='update_order_status'),
    path('rider/assign/', rider_assign_view, name='rider_assign'),
    path('rider/metrics/', rider_metrics_view, name='rider_metrics'),
    path('rider/history/', rider_history_view, name='rider_history'),
    path('rider/dashboard/', rider_dashboard, name='rider_dashboard'),
    path('customer/place-order/', place_order_view, name='place_order'),
    path('shop/orders/', shop_order_approval_view, name='shop_order_approval'),
    path('customer/tracking/', customer_order_tracking, name='customer_tracking'),
    path('shop/tracking/', shop_order_tracking, name='shop_tracking'),
    path('shop/dashboard/', shop_dashboard, name='shop_dashboard'),
    path('dashboard/customer/', customer_dashboard, name='customer_dashboard'),
    path('dashboard/shop/', shop_dashboard, name='dashboard_shop'),

    # QR scan endpoints for rider status updates
    path('scan/shop/<str:token>/', scan_shop_qr, name='scan_shop_qr'),
    path('scan/customer/<str:token>/', scan_customer_qr, name='scan_customer_qr'),

    # QR image generation endpoints
    path('qr/shop/<str:token>/', shop_qr_view, name='shop_qr'),
    path('qr/customer/<str:token>/', customer_qr_view, name='customer_qr'),
]