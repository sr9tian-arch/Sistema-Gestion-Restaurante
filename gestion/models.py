from django.db import models


from decimal import Decimal
from django.core.validators import MinValueValidator


from django.conf import settings


class Mesa(models.Model):
    numero = models.PositiveIntegerField(unique=True)
    estado = models.CharField(
        max_length=10,
        choices=[
            ("libre", "Libre"),
            ("ocupada", "Ocupada")
        ],
        default="libre"
    )

    def __str__(self):
        return f"Mesa {self.numero}"



class Producto(models.Model):
    nombre = models.CharField(max_length=100)
    categoria = models.CharField(max_length=50)
    descripcion = models.TextField(blank=True)
    precio = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    disponible = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class Ingrediente(models.Model):
    nombre = models.CharField(max_length=100)
    unidad = models.CharField(
        max_length=20,
        choices=[
            ("gramos", "Gramos"),
            ("mililitros", "Mililitros"),
            ("unidades", "Unidades")
        ]
    )
    existencia = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    minimo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    def __str__(self):
        return self.nombre



class Receta(models.Model):
    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE
    )
    ingrediente = models.ForeignKey(
        Ingrediente,
        on_delete=models.PROTECT
    )
    cantidad = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    def __str__(self):
        return f"{self.producto.nombre} - {self.ingrediente.nombre}"



class Pedido(models.Model):
    ESTADOS = [
        ("borrador", "Borrador"),
        ("pendiente", "Pendiente"),
        ("en_preparacion", "En preparación"),
        ("listo", "Listo"),
        ("entregado", "Entregado"),
        ("pagado", "Pagado"),
        ("cancelado", "Cancelado"),
    ]

    mesa = models.ForeignKey(
        Mesa,
        on_delete=models.PROTECT
    )
    mesero = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )
    fecha = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default="borrador"
    )
    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    observaciones = models.TextField(blank=True)


    motivo_cancelacion = models.CharField(
        max_length=250,
        blank=True
    )

    autorizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="cancelaciones_autorizadas"
    )

    fecha_cancelacion = models.DateTimeField(
        null=True,
        blank=True
    )


    def __str__(self):
        return f"Pedido {self.id} - Mesa {self.mesa.numero}"



class DetallePedido(models.Model):
    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT
    )
    cantidad = models.PositiveIntegerField()
    precio_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    observacion = models.TextField(blank=True)


    confirmado = models.BooleanField(default=False)
    cancelado = models.BooleanField(default=False)



    ESTADOS_COCINA = [
        ("pendiente", "Pendiente"),
        ("en_preparacion", "En preparación"),
        ("listo", "Listo"),
    ]

    estado_cocina = models.CharField(
        max_length=20,
        choices=ESTADOS_COCINA,
        default="pendiente"
    )






    


    def __str__(self):
        return f"{self.cantidad} x {self.producto.nombre}"



class Pago(models.Model):
    METODOS = [
        ("efectivo", "Efectivo"),
        ("tarjeta", "Tarjeta"),
    ]

    pedido = models.OneToOneField(
        Pedido,
        on_delete=models.PROTECT
    )
    cajero = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )
    metodo = models.CharField(
        max_length=20,
        choices=METODOS
    )
    importe = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    cambio = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Pago {self.id} - Pedido {self.pedido.id}"



class MovimientoInventario(models.Model):
    TIPOS = [
        ("entrada", "Entrada"),
        ("consumo", "Consumo"),
        ("ajuste", "Ajuste"),
        ("merma", "Merma"),
    ]

    ingrediente = models.ForeignKey(
        Ingrediente,
        on_delete=models.PROTECT
    )

    detalle = models.ForeignKey(
        DetallePedido,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movimientos_inventario"
    )

    responsable = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )
    tipo = models.CharField(
        max_length=20,
        choices=TIPOS
    )
    cantidad = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    motivo = models.TextField()
    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.tipo} - {self.ingrediente.nombre}"




class AvisoFaltante(models.Model):

    ingrediente = models.ForeignKey(
        Ingrediente,
        on_delete=models.PROTECT
    )

    cantidad_estimada = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.01"))
        ]
    )

    observacion = models.TextField()

    responsable = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )

    fecha = models.DateTimeField(
        auto_now_add=True
    )





    ESTADOS_AVISO = [
        ("pendiente", "Pendiente"),
        ("atendido", "Atendido"),
    ]

    estado = models.CharField(
        max_length=20,
        choices=ESTADOS_AVISO,
        default="pendiente"
    )

    atendido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="avisos_atendidos"
    )

    fecha_atencion = models.DateTimeField(
        null=True,
        blank=True
    )






    def __str__(self):
        return f"Faltante de {self.ingrediente.nombre}"






class SolicitudCancelacion(models.Model):

    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("autorizada", "Autorizada"),
        ("rechazada", "Rechazada"),
    ]

    detalle = models.ForeignKey(
        DetallePedido,
        on_delete=models.PROTECT,
        related_name="solicitudes_cancelacion"
    )

    solicitado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="solicitudes_cancelacion"
    )

    motivo = models.CharField(
        max_length=250
    )

    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default="pendiente"
    )

    fecha_solicitud = models.DateTimeField(
        auto_now_add=True
    )

    resuelto_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="solicitudes_resueltas"
    )

    fecha_resolucion = models.DateTimeField(
        null=True,
        blank=True
    )

    motivo_resolucion = models.CharField(
        max_length=250,
        blank=True
    )

    def __str__(self):
        return f"Cancelación {self.id} - Pedido {self.detalle.pedido_id}"
