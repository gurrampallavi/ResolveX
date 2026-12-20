from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction
from django.contrib import messages
from .models import Product, Order
from uuid import uuid4, UUID
def shop_home(request):
    products = Product.objects.all().order_by('-id')

    for product in products:
        product.order_token = uuid4()

    return render(request, 'shop/home.html', {
        'products': products
    })

@login_required(login_url='login')
@require_POST
@transaction.atomic
def place_order(request, pk):
    try:
        token = UUID(request.POST.get('order_token', ''))
    except ValueError:
        messages.error(request, 'Invalid order request.')
        return redirect('shop_home')

    product = get_object_or_404(
        Product.objects.select_for_update(), pk=pk
    )

    if Order.objects.filter(order_token=token).exists():
        messages.warning(request, 'Order already placed.')
        return redirect('my_orders')

    if product.stock < 1:
        messages.error(request, 'Product is out of stock.')
        return redirect('shop_home')

    order, created = Order.objects.get_or_create(
        order_token=token,
        defaults={
            'customer': request.user,
            'product': product,
            'quantity': 1,
            'total_price': product.price
        }
    )

    if not created:
        messages.warning(request, 'Order already placed.')
        return redirect('my_orders')

    product.stock -= 1
    product.save(update_fields=['stock'])

    messages.success(request, 'Order placed successfully!')
    return redirect('shop_home')

@login_required(login_url='login')
def my_orders(request):
    orders = Order.objects.filter(
        customer=request.user
    ).select_related('product').order_by('-id')

    stages = [
        'Placed',
        'Packed',
        'Shipped',
        'Out for Delivery',
        'Delivered'
    ]

    for order in orders:
        order.progress = (
            stages.index(order.status) + 1
            if order.status in stages else 0
        )

    return render(request, 'shop/my_orders.html', {
        'orders': orders,
        'stages': stages
    })