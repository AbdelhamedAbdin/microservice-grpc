__doc__ = """
    This is a consumer client where it will consume the payloads when it occurs via the port 50051
"""

import grpc
from product_service.grpc import order_pb2, order_pb2_grpc


def send_order(product_id, quantity):
    with grpc.insecure_channel("localhost:50051") as channel:
        stub = order_pb2_grpc.OrderServiceStub(channel)  # establish the connection
        order_request = order_pb2.OrderRequest(product_id=product_id, quantity=quantity)
        response = stub.CreatorOrder(order_request)
        return response
