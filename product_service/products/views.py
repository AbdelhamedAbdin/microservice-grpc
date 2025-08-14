from django.http import JsonResponse
from django.db import transaction

from .models import Product
from .grpc_client import send_order

STOCK_AMOUNT = 1  # any argument just for testing


def order_product(request, product_id):
    # find the product id
    try:
        product = Product.objects.get(id=product_id)
    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)

    quantity = int(request.GET.get('quantity', STOCK_AMOUNT))
    if product.quantity < STOCK_AMOUNT:
        return JsonResponse({'error': "There's no enough available amount in stock"}, status=400)

    if product.quantity - quantity < 0:
        return JsonResponse({'error': "Invalid amount"}, status=400)

    with transaction.atomic():
        product.quantity = product.quantity - quantity
        product.save()
        grpc_response = send_order(product_id, quantity)

        return JsonResponse({
            "product": product.name,
            "grpc_message": grpc_response.message,
            "success": grpc_response.success
        })
