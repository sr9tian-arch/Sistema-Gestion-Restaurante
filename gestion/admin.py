
from django.contrib import admin
from .models import (
    Mesa,
    Producto,
    Ingrediente,
    Receta,
    Pedido,
    DetallePedido,
    Pago,
    MovimientoInventario
)

admin.site.register(Mesa)
admin.site.register(Producto)
admin.site.register(Ingrediente)
admin.site.register(Receta)
admin.site.register(Pedido)
admin.site.register(DetallePedido)
admin.site.register(Pago)
admin.site.register(MovimientoInventario)

