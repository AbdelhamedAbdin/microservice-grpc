from django.core.management.base import BaseCommand

from order_service.orders.grpc_server import serve


class Command(BaseCommand):
    help = "Run the gRPC server"

    def handle(self, *args, **kwargs):
        serve()
