from django.urls import reverse

def get_qr_image_url(token):
    """
    Returns a direct QR code image URL for embedding in templates.
    """
    return f"https://api.qrserver.com/v1/create-qr-code/?data={token}&size=150x150"


def get_qr_scan_url(user):
    """
    Returns a reverse() URL for the rider to scan and confirm delivery stages.
    """
    if user.role == 'rider':
        delivery = getattr(user, 'riderprofile', None)
        if delivery and delivery.active_delivery():
            order = delivery.active_delivery().order
            if order.status == 'accepted':
                return reverse('scan_shop_qr', args=[order.shop_token])
            elif order.status == 'in_transit':
                return reverse('scan_customer_qr', args=[order.payment_token])

    elif user.role == 'shop_owner':
        shop = getattr(user, 'shopprofile', None)
        if shop:
            return reverse('shop_qr', args=[shop.token])

    elif user.role == 'customer':
        customer = getattr(user, 'customerprofile', None)
        if customer and customer.latest_order():
            return reverse('customer_qr', args=[customer.latest_order().payment_token])

    return None