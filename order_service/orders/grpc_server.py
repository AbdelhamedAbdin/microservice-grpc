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