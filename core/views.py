from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST
from django.contrib.auth import authenticate, login, logout

from io import BytesIO
import qrcode

from .models import Order, Delivery, Rider
from .forms import (
    CustomUserCreationForm,
    CustomAuthenticationForm,
    ProductForm,
    OrderForm
)
from core.utils.qr import get_qr_image_url


# QR views
@login_required
def scan_shop_qr(request, token):
    try:
        order = Order.objects.get(shop_token=token, rider=request.user)
        order.status = 'in_transit'
        order.save()
        messages.success(request, "Shop QR verified. Order is now in transit.")
    except Order.DoesNotExist:
        messages.error(request, "Invalid shop QR or unauthorized rider.")
    return redirect('rider_dashboard')

@login_required
def scan_customer_qr(request, token):
    try:
        order = Order.objects.get(payment_token=token, rider=request.user)
        order.status = 'delivered'
        order.delivered_at = timezone.now()
        order.save()
        rider_profile = Rider.objects.get(user=request.user)
        rider_profile.process_payment(order)
        messages.success(request, "Customer QR verified. Order marked as delivered.")
    except Order.DoesNotExist:
        messages.error(request, "Invalid customer QR or unauthorized rider.")
    return redirect('rider_dashboard')

@login_required
def shop_qr_view(request, token):
    order = get_object_or_404(Order, shop_token=token)
    if request.user.role != 'shop_owner' or order.product.owner != request.user:
        return HttpResponseForbidden("Not authorized.")
    buffer = BytesIO()
    qrcode.make(order.shop_token).save(buffer, format='PNG')
    buffer.seek(0)
    return HttpResponse(buffer.getvalue(), content_type='image/png')

@login_required
def customer_qr_view(request, token):
    order = get_object_or_404(Order, payment_token=token)
    if request.user != order.customer:
        return HttpResponseForbidden("Not authorized.")
    buffer = BytesIO()
    qrcode.make(order.payment_token).save(buffer, format='PNG')
    buffer.seek(0)
    return HttpResponse(buffer.getvalue(), content_type='image/png')

# Tracking and metrics
@login_required
def customer_order_tracking(request):
    orders = Order.objects.filter(customer=request.user).select_related('delivery')
    return render(request, 'customer/tracking.html', {'orders': orders})

@login_required
def shop_order_tracking(request):
    orders = Order.objects.filter(product__owner=request.user).prefetch_related('delivery_set')
    return render(request, 'shop/tracking.html', {'orders': orders})

@login_required
def rider_metrics_view(request):
    if request.user.role != 'rider':
        return HttpResponseForbidden("Not authorized.")
    orders = Order.objects.filter(rider=request.user)
    metrics = {
        'total': orders.count(),
        'accepted': orders.filter(status='accepted').count(),
        'in_transit': orders.filter(status='in_transit').count(),
        'delivered': orders.filter(status='delivered').count(),
    }
    return render(request, 'rider/metrics.html', {'metrics': metrics})

@login_required
def rider_history_view(request):
    if request.user.role != 'rider':
        return HttpResponseForbidden("Not authorized.")
    completed_orders = Order.objects.filter(rider=request.user, status='delivered').order_by('-delivered_at')
    return render(request, 'rider/history.html', {'completed_orders': completed_orders})

@login_required
def shop_order_approval_view(request):
    if request.user.role != 'shop_owner':
        return HttpResponseForbidden("Not authorized.")

    pending_orders = Order.objects.filter(product__owner=request.user, status='pending')

    if request.method == 'POST':
        order_id = request.POST.get('order_id')
        action = request.POST.get('action')
        order = get_object_or_404(Order, id=order_id, product__owner=request.user)

        if action == 'accept':
            order.status = 'accepted'
        elif action == 'reject':
            order.status = 'rejected'
        order.save()

        return redirect('shop_order_approval')

    return render(request, 'shop/orders.html', {
        'user': request.user,
        'pending_orders': pending_orders
    })

@login_required
def rider_assign_view(request):
    if request.user.role != 'rider':
        return HttpResponse("Unauthorized", status=403)

    available_orders = Order.objects.filter(status='accepted', rider__isnull=True)

    if request.method == 'POST':
        order_id = request.POST.get('order_id')
        order = get_object_or_404(Order, id=order_id)
        if order.rider is None:
            order.rider = request.user
            order.save()

            rider_profile = Rider.objects.get(user=request.user)
            if not Delivery.objects.filter(order=order).exists():
                Delivery.objects.create(order=order, rider=rider_profile, status='in_transit')

        return redirect('rider_dashboard')

    return render(request, 'rider/assign.html', {'orders': available_orders})

@login_required
def shop_dashboard(request):
    if request.user.role != 'shop_owner':
        return HttpResponseForbidden("Not authorized.")

    orders = Order.objects.filter(product__owner=request.user)
    recent_orders = orders.select_related('customer', 'product').prefetch_related('delivery_set').order_by('-id')[:5]

    shop_qr_url = None
    customer_qr_url = None

    if recent_orders.exists():
        first_order = recent_orders[0]
        if first_order.shop_token and first_order.payment_token:
            shop_qr_url = get_qr_image_url(first_order.shop_token)
            customer_qr_url = get_qr_image_url(first_order.payment_token)

    context = {
        'pending_count': orders.filter(status='pending').count(),
        'accepted_count': orders.filter(status='accepted').count(),
        'rejected_count': orders.filter(status='rejected').count(),
        'recent_orders': recent_orders,
        'shop_qr_url': shop_qr_url,
        'customer_qr_url': customer_qr_url,
        'qr_code_url': shop_qr_url,  # for floating button
    }
    return render(request, 'shop/dashboard.html', context)

@login_required
def customer_dashboard(request):
    if request.user.role != 'customer':
        return HttpResponseForbidden("Not authorized.")

    recent_orders = Order.objects.filter(customer=request.user).order_by('-created_at')[:5]

    qr_code_url = None
    if recent_orders.exists():
        first_order = recent_orders[0]
        if first_order.status == 'accepted' and first_order.payment_token:
            qr_code_url = get_qr_image_url(first_order.payment_token)

    context = {
        'recent_orders': recent_orders,
        'qr_code_url': qr_code_url,
    }
    return render(request, 'dashboard/customer.html', context)

@login_required
def rider_dashboard(request):
    if request.user.role != 'rider':
        return HttpResponseForbidden("Not authorized.")

    rider_profile = get_object_or_404(Rider, user=request.user)
    deliveries = Delivery.objects.filter(rider=rider_profile)
    deliveries_today = deliveries.filter(updated_at__date=timezone.now().date()).count()

    context = {
        'deliveries': deliveries,
        'available_orders': Order.objects.filter(status='accepted', rider__isnull=True),
        'deliveries_today': deliveries_today,
        'completed_deliveries': deliveries.filter(status='delivered').count(),
        'pending_deliveries': deliveries.exclude(status='delivered').count(),
        'qr_code_url': None,
    }
    return render(request, 'rider/rider_dashboard.html', context)



@csrf_protect
def signup_view(request):
    form = CustomUserCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome to SwiftDrop, {user.username}!")
        return redirect('dashboard')
    return render(request, 'registration/signup.html', {'form': form})



def login_view(request):
    form = CustomAuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password']
        )
        if user:
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect('dashboard')
        messages.error(request, "Invalid credentials.")
    return render(request, 'registration/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, "You’ve been logged out.")
    return redirect('login')


@login_required
def dashboard_view(request):
    role = request.user.role
    if role == 'customer':
        return redirect('customer_dashboard')
    elif role == 'shop_owner':
        return redirect('shop_dashboard')
    elif role == 'rider':
        return redirect('rider_dashboard')
    return render(request, 'dashboard/default.html', {'user': request.user})

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import render, redirect
from .forms import ProductForm

@login_required
def add_product_view(request):
    if request.user.role != 'shop_owner':
        return HttpResponseForbidden("Not authorized.")

    form = ProductForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        product = form.save(commit=False)
        product.owner = request.user
        product.save()
        return redirect('shop_dashboard')

    return render(request, 'products/add.html', {'form': form})

@login_required
def place_order_view(request):
    if request.user.role != 'customer':
        return HttpResponseForbidden("Not authorized.")

    form = OrderForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        order = form.save(commit=False)
        order.customer = request.user
        order.save()
        order.generate_tokens()  # Make sure this method exists on your Order model
        return redirect('customer_dashboard')

    return render(request, 'orders/place.html', {'form': form})


@login_required
@require_POST
def update_order_status(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    new_status = request.POST.get('status')

    if request.user.role == 'shop_owner' and order.product.owner == request.user:
        if new_status in ['accepted', 'rejected']:
            order.status = new_status
            order.save()

    elif request.user.role == 'rider' and order.rider == request.user:
        if new_status in ['in_transit', 'delivered']:
            order.status = new_status
            if new_status == 'delivered':
                order.delivered_at = timezone.now()
            order.save()

    return redirect('dashboard')

def home_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'home.html')