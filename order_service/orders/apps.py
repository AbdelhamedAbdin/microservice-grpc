from django.apps import AppConfig

import threading


class OrdersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'orders'

    def ready(self):
        from .grpc_server import serve
        # Run gRPC server in a separate thread so Django can continue
        threading.Thread(target=serve, daemon=True).start()