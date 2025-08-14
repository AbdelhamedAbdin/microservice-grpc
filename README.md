## Microservices Demo: REST → gRPC with Django

A minimal two-service example showing how an __external API__ (REST) can call an internal service via __gRPC__.

Design highlights:

__Product Service__ (Django + SQLite)
Exposes REST; fetches product data; forwards order creation to Order Service via gRPC.

__Order Service__ (Django + SQLite + gRPC server)
Receives gRPC calls; stores orders; returns success/failure.

------------------------

## Table of Contents

- Architecture
- Project Structure
- Tech Stack
- Quick Start
- Proto Definition
- Generate gRPC Stubs
- Service Implementation Notes
- Run the Demo
- Try It
- Troubleshooting
- Extending the Demo
- FAQ
- License

------------------------

## Architecture

__External client → Product Service (REST) → Order Service (gRPC)__
```
Client (curl/HTTP) ──REST──▶ Product Service ──gRPC──▶ Order Service
                                   │                     │
                                   ▼                     ▼
                               Product DB             Orders DB
```

- The __external API protocol__ (REST) can differ from the internal protocol (gRPC).
- This mirrors common real-world systems where an edge/entry service translates requests for internal services.

------------------------

## Project Structure
```
demo/							# root
│
├── product_service/
│   ├── product_service/        # Django project
│   ├── products/               # Django app (REST endpoints & gRPC client)
│   ├── grpc/                   # generated order_pb2*.py live here (client stubs)
│   └── manage.py
│
├── order_service/
│   ├── order_service/          # Django project
│   ├── orders/                 # Django app (models & gRPC server)
│   ├── grpc/                   # generated order_pb2*.py live here (server stubs)
│   └── manage.py
│
└── protos/
    └── order.proto
```

------------------------

## Tech Stack

- Python 3.10
- Django
- SQLite (default dev DB)
- gRPC for Python (grpcio, grpcio-tools)
- Optional: virtualenv or uv

------------------------

## Quick Start
```
# 1) Clone and create a virtual environment
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2) Install dependencies (example requirements)
pip install Django==5.0.6 grpcio==1.64.1 grpcio-tools==1.64.1

# 3) Generate gRPC code for both services
python -m grpc_tools.protoc -I=protos \
  --python_out=order_service/grpc \
  --grpc_python_out=order_service/grpc \
  protos/order.proto

python -m grpc_tools.protoc -I=protos \
  --python_out=product_service/grpc \
  --grpc_python_out=product_service/grpc \
  protos/order.proto
```

Tip: Ensure ```product_service/grpc``` and ```order_service/grpc``` are importable 
(e.g., by adding ```__init__.py``` files or adjusting ```PYTHONPATH```).

------------------------

## Proto Definition

```protos/order.proto```

```
syntax = "proto3";

package order;

service OrderService {
  rpc CreateOrder (OrderRequest) returns (OrderResponse);
}

message OrderRequest {
  int32 product_id = 1;
  int32 quantity   = 2;
}

message OrderResponse {
  bool success = 1;
  string message = 2;
}
```

----------

## Generate gRPC Stubs

Run from repo root (already shown in Quick Start):

```
python -m grpc_tools.protoc -I=protos \
  --python_out=order_service/grpc \
  --grpc_python_out=order_service/grpc \
  protos/order.proto

python -m grpc_tools.protoc -I=protos \
  --python_out=product_service/grpc \
  --grpc_python_out=product_service/grpc \
  protos/order.proto
```

This produces:
- order_service/grpc/order_pb2.py
- order_service/grpc/order_pb2_grpc.py
- product_service/grpc/order_pb2.py
- product_service/grpc/order_pb2_grpc.py

-----------------

## Service Implementation Notes

### Order Service (gRPC server)

- Example server (inside order_service/orders/grpc_server.py):

```
import grpc
from concurrent import futures
import time

from order_service.grpc import order_pb2, order_pb2_grpc

from .models import Order


class OrderServiceServicer(order_pb2_grpc.OrderServiceServicer):
    def CreateOrder(self, request, context):
        Order.objects.create(product_id=request.product_id, quantity=request.quantity)
        return order_pb2.OrderResponse(success=True, message="Order created successfully!")


# Open the gRPC server on port 50051
def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    order_pb2_grpc.add_OrderServiceServicer_to_server(OrderServiceServicer(), server)
    server.start()
    print("Order gRPC server started on port 50051")

    try:
        while True:
            time.sleep(86400)
    except KeyboardInterrupt:
        server.stop(0)
```

## Product Service (gRPC client)

- Example client (inside product_service/products/grpc_client.py):

```
import grpc
from product_service.grpc import order_pb2, order_pb2_grpc

def send_order(product_id, quantity):
    with grpc.insecure_channel('localhost:50051') as channel:
        stub = order_pb2_grpc.OrderServiceStub(channel)
        response = stub.CreateOrder(order_pb2.OrderRequest(
            product_id=product_id,
            quantity=quantity
        ))
        return response
```

## Product Service (REST view)

- Example REST endpoint (inside product_service/products/views.py):

```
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
```
