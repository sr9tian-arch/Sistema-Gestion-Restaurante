from .forms import EditarRecetaForm
from .forms import ProductoForm
from .models import SolicitudCancelacion
from django.db.models import Exists, OuterRef, Prefetch, Subquery

from django.contrib.auth.models import User, Group
from .forms import CrearEmpleadoForm, EditarEmpleadoForm




from .models import AvisoFaltante
from .forms import AvisoFaltanteForm

from .forms import MovimientoInventarioForm

from .forms import RecetaForm

from .models import Pago
from .forms import RegistrarPagoForm

from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.http import HttpResponseForbidden
from django.views.decorators.http import require_http_methods, require_POST

from datetime import date, datetime, time, timedelta
from django.db.models import Sum, F, DecimalField
from django.utils import timezone


from .models import (
    Mesa,
    Pedido,
    DetallePedido,
    Receta,
    Ingrediente,
    Producto,
    MovimientoInventario
)

from .forms import AgregarProductoForm




@login_required(login_url="/ingresar/")
def lista_mesas(request):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Mesero"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para consultar las mesas."
        )

    mesas = Mesa.objects.all().order_by("numero")


    return render(request, "gestion/mesas.html", {
        "mesas": mesas
    })


@login_required(login_url="/ingresar/")
@require_http_methods(["GET", "POST"])
def detalle_mesa(request, mesa_id):


    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Mesero"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para acceder a esta mesa."
        )


    if request.method == "POST":

        with transaction.atomic():
            mesa = get_object_or_404(
                Mesa.objects.select_for_update(),
                id=mesa_id
            )

            pedido = Pedido.objects.filter(
                mesa=mesa
            ).exclude(
                estado__in=["pagado", "cancelado"]
            ).first()

            if pedido is None:
                pedido = Pedido.objects.create(
                    mesa=mesa,
                    mesero=request.user
                )

                mesa.estado = "ocupada"
                mesa.save(update_fields=["estado"])

                messages.success(
                    request,
                    "Pedido creado correctamente."
                )
            else:
                messages.info(
                    request,
                    "Esta mesa ya tiene un pedido abierto."
                )

        return redirect("detalle_mesa", mesa_id=mesa_id)

    mesa = get_object_or_404(Mesa, id=mesa_id)

    pedido = Pedido.objects.filter(
        mesa=mesa
    ).exclude(
        estado__in=["pagado", "cancelado"]
    ).first()

    
   
   
    hay_adiciones = False

    if pedido and pedido.estado in [
        "pendiente",
        "en_preparacion"
    ]:


        
        hay_adiciones = DetallePedido.objects.filter(
            pedido=pedido,
            confirmado=False,
            cancelado=False
        ).exists()

   
   
   
   
    return render(request, "gestion/detalle_mesa.html", {


    "mesa": mesa,
    "pedido": pedido,
    "form_producto": AgregarProductoForm(),
    
    "detalles": (
        pedido.detallepedido_set.select_related(
            "producto"
        ).annotate(
            cancelacion_pendiente=Exists(
                SolicitudCancelacion.objects.filter(
                    detalle_id=OuterRef("pk"),
                    estado="pendiente"
                )
            ),
            ultima_cancelacion_estado=Subquery(
                SolicitudCancelacion.objects.filter(
                    detalle_id=OuterRef("pk")
                ).order_by("-fecha_solicitud", "-id").values("estado")[:1]
            ),
            ultima_cancelacion_motivo=Subquery(
                SolicitudCancelacion.objects.filter(
                    detalle_id=OuterRef("pk")
                ).order_by("-fecha_solicitud", "-id").values("motivo_resolucion")[:1]
            ),
            tiene_consumo=Exists(
                MovimientoInventario.objects.filter(
                    detalle_id=OuterRef("pk"),
                    tipo="consumo"
                )
            )
        )
        if pedido else []
    ),

    "hay_adiciones": hay_adiciones,
})




@login_required(login_url="/admin/login/")
@require_POST
def agregar_producto(request, mesa_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Mesero"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para agregar productos."
        )

   
    formulario = AgregarProductoForm(request.POST)

    if not formulario.is_valid():
        messages.error(
            request,
            "La cantidad debe estar entre 1 y 100."
        )

        return redirect(
            "detalle_mesa",
            mesa_id=mesa_id
        )

   
    producto = formulario.cleaned_data["producto"]
    cantidad = formulario.cleaned_data["cantidad"]

    with transaction.atomic():

       
        pedido = get_object_or_404(
            Pedido.objects.select_for_update(),
            mesa_id=mesa_id,
            estado__in=[
                "borrador",
                "pendiente",
                "en_preparacion",
                "listo"
            ]
        )


        DetallePedido.objects.create(
            pedido=pedido,
            producto=producto,
            cantidad=cantidad,
            precio_unitario=producto.precio,
            confirmado=False
        )

        total = sum(
            (
                detalle.cantidad * detalle.precio_unitario
                for detalle in pedido.detallepedido_set.filter(cancelado=False)
            ),
            Decimal("0.00")
        )

        
        pedido.total = total

        if pedido.estado == "listo":
            pedido.estado = "en_preparacion"

        pedido.save(
            update_fields=["total", "estado"]
        )


    messages.success(
        request,
        "Producto agregado correctamente."
    )

    return redirect(
        "detalle_mesa",
        mesa_id=mesa_id
    )





@login_required(login_url="/admin/login/")
@require_POST
def eliminar_producto(request, mesa_id, detalle_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Mesero"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para eliminar productos."
        )

    with transaction.atomic():

        pedido = get_object_or_404(
            Pedido.objects.select_for_update(),
            mesa_id=mesa_id,
            estado="borrador"
        )

        detalle = get_object_or_404(
            DetallePedido,
            id=detalle_id,
            pedido=pedido,
            confirmado=False,
            cancelado=False
        )

        detalle.delete()

        total = sum(
            (
                d.cantidad * d.precio_unitario
                for d in pedido.detallepedido_set.filter(cancelado=False)
            ),
            Decimal("0.00")
        )

        pedido.total = total
        pedido.save(update_fields=["total"])

    messages.success(
        request,
        "Producto eliminado correctamente."
    )

    return redirect(
        "detalle_mesa",
        mesa_id=mesa_id
    )






@login_required(login_url="/admin/login/")
@require_POST
def modificar_cantidad(request, mesa_id, detalle_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Mesero"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para modificar productos."
        )

    try:
        nueva_cantidad = int(request.POST.get("cantidad", ""))
    except (ValueError, TypeError):
        nueva_cantidad = 0

   
    if nueva_cantidad < 1 or nueva_cantidad > 100:

        messages.error(
            request,
            "La cantidad debe estar entre 1 y 100."
        )

        return redirect(
            "detalle_mesa",
            mesa_id=mesa_id
        )


   
    with transaction.atomic():

        pedido = get_object_or_404(
            Pedido.objects.select_for_update(),
            mesa_id=mesa_id,
            estado="borrador"
        )

        detalle = get_object_or_404(
            DetallePedido,
            id=detalle_id,
            pedido=pedido,
            confirmado=False,
            cancelado=False
        )

        detalle.cantidad = nueva_cantidad
        detalle.save(update_fields=["cantidad"])

        total = sum(
            (
                d.cantidad * d.precio_unitario
                for d in pedido.detallepedido_set.filter(cancelado=False)
            ),
            Decimal("0.00")
        )

        pedido.total = total
        pedido.save(update_fields=["total"])

    messages.success(
        request,
        "Cantidad actualizada correctamente."
    )

    return redirect(
        "detalle_mesa",
        mesa_id=mesa_id
    )









def retirar_productos_sin_existencias(
    request,
    pedido,
    detalles,
    ingredientes,
    consumos_por_detalle
):

    # Comprobar que existan todos los ingredientes

    for detalle_id, ingrediente_id in consumos_por_detalle:

        if ingrediente_id not in ingredientes:
            return False


    # Simular las existencias sin modificar el inventario

    disponibles = {
        ingrediente_id: ingrediente.existencia
        for ingrediente_id, ingrediente
        in ingredientes.items()
    }

    eliminados = []


    # Revisar cada producto en orden de registro

    for detalle in sorted(detalles, key=lambda d: d.id):

        # Proteger los productos confirmados y cancelados

        if detalle.confirmado or detalle.cancelado:
            continue


        # Ingredientes necesarios para este producto

        consumo = {
            ingrediente_id: cantidad
            for (detalle_id, ingrediente_id), cantidad
            in consumos_por_detalle.items()
            if detalle_id == detalle.id
        }

        faltantes = []


        # Comprobar las existencias disponibles

        for ingrediente_id, cantidad in consumo.items():

            if disponibles[ingrediente_id] < cantidad:

                ingrediente = ingredientes[ingrediente_id]

                faltante = (
                    cantidad - disponibles[ingrediente_id]
                )

                faltantes.append(
                    f"{ingrediente.nombre}: "
                    f"faltan {faltante:.2f} "
                    f"{ingrediente.get_unidad_display()}"
                )


        # Si no hay ingredientes suficientes,
        # marcar el producto para eliminarlo

        if faltantes:

            eliminados.append({
                "id": detalle.id,
                "producto": detalle.producto.nombre,
                "cantidad": detalle.cantidad,
                "motivo": ", ".join(faltantes)
            })

        else:

            # Reservar cantidades únicamente en la simulación

            for ingrediente_id, cantidad in consumo.items():

                disponibles[ingrediente_id] -= cantidad


    # Si todos los productos pueden prepararse,
    # continuar con la confirmación normal

    if not eliminados:
        return False


    # Eliminar solamente productos no confirmados

    ids_eliminados = [
        producto["id"]
        for producto in eliminados
    ]

    DetallePedido.objects.filter(
        pedido=pedido,
        id__in=ids_eliminados,
        confirmado=False,
        cancelado=False
    ).delete()


    # Consultar los productos que permanecen en el pedido

    lineas = list(
        DetallePedido.objects.filter(
            pedido=pedido,
            cancelado=False
        ).values(
            "cantidad",
            "precio_unitario",
            "confirmado",
            "estado_cocina"
        )
    )


    # Recalcular el total del pedido

    pedido.total = sum(
        (
            linea["cantidad"] * linea["precio_unitario"]
            for linea in lineas
        ),
        Decimal("0.00")
    )


    # Recuperar el estado correcto cuando se trata
    # de un pedido que ya fue enviado a cocina

    if pedido.estado != "borrador":

        confirmadas = [
            linea for linea in lineas
            if linea["confirmado"]
        ]

        hay_pendientes = any(
            not linea["confirmado"]
            for linea in lineas
        )

        if (
            confirmadas
            and not hay_pendientes
            and all(
                linea["estado_cocina"] == "listo"
                for linea in confirmadas
            )
        ):

            pedido.estado = "listo"

        elif any(
            linea["estado_cocina"] in [
                "en_preparacion",
                "listo"
            ]
            for linea in confirmadas
        ):

            pedido.estado = "en_preparacion"

        else:

            pedido.estado = "pendiente"


    pedido.save(
        update_fields=["total", "estado"]
    )


    # Informar al mesero sobre los productos eliminados

    for producto in eliminados:

        messages.warning(
            request,
            (
                f"Se eliminaron automáticamente "
                f"{producto['cantidad']} unidades de "
                f"{producto['producto']} "
                f"por inventario insuficiente. "
                f"{producto['motivo']}."
            )
        )


    messages.info(
        request,
        (
            "El total del pedido fue actualizado. "
            "Revisa los productos restantes "
            "antes de continuar."
        )
    )

    return True









@login_required(login_url="/admin/login/")
@require_POST
def confirmar_pedido(request, mesa_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Mesero"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para confirmar pedidos."
        )

    with transaction.atomic():

        pedido = Pedido.objects.select_for_update().filter(
            mesa_id=mesa_id,
            estado="borrador"
        ).first()

        if pedido is None:
            messages.error(
                request,
                "No existe un pedido en borrador."
            )
            return redirect("detalle_mesa", mesa_id=mesa_id)

        detalles = list(
            DetallePedido.objects.filter(
                pedido=pedido,
                confirmado=False,
                cancelado=False
            ).select_related("producto")
        )

        if not detalles:
            messages.error(
                request,
                "Agrega productos antes de confirmar."
            )
            return redirect("detalle_mesa", mesa_id=mesa_id)

        necesidades = {}
        consumos_por_detalle = {}

        for detalle in detalles:

            if not detalle.producto.disponible:
                messages.error(
                    request,
                    f"{detalle.producto.nombre} no está disponible."
                )
                return redirect("detalle_mesa", mesa_id=mesa_id)

            recetas = Receta.objects.filter(
                producto=detalle.producto
            )

            if not recetas.exists():
                messages.error(
                    request,
                    f"{detalle.producto.nombre} no tiene receta."
                )
                return redirect("detalle_mesa", mesa_id=mesa_id)

            for receta in recetas:

                if receta.cantidad <= 0:
                    messages.error(
                        request,
                        "La receta contiene una cantidad inválida."
                    )
                    return redirect("detalle_mesa", mesa_id=mesa_id)

                ingrediente_id = receta.ingrediente_id

                cantidad = (
                    receta.cantidad * detalle.cantidad
                )

                if ingrediente_id not in necesidades:
                    necesidades[ingrediente_id] = Decimal("0")

                necesidades[ingrediente_id] += cantidad

                clave = (detalle.id, ingrediente_id)

                if clave not in consumos_por_detalle:
                    consumos_por_detalle[clave] = Decimal("0.00")

                consumos_por_detalle[clave] += cantidad


        ingredientes = {
            ingrediente.id: ingrediente
            for ingrediente in Ingrediente.objects
                .select_for_update()
                .filter(id__in=necesidades.keys())
                .order_by("id")
        }






        # Eliminar productos con inventario insuficiente

        if retirar_productos_sin_existencias(
            request,
            pedido,
            detalles,
            ingredientes,
            consumos_por_detalle
        ):

            return redirect(
                "detalle_mesa",
                mesa_id=mesa_id
            )





        for ingrediente_id, cantidad in necesidades.items():

            ingrediente = ingredientes.get(ingrediente_id)

            if ingrediente is None:
                messages.error(
                    request,
                    "No se encontró un ingrediente de la receta."
                )
                return redirect("detalle_mesa", mesa_id=mesa_id)

            
            if ingrediente.existencia < cantidad:

                faltante = cantidad - ingrediente.existencia
                unidad = ingrediente.get_unidad_display()

                messages.error(
                    request,
                    (
                        f"Inventario insuficiente: {ingrediente.nombre}. "
                        f"Necesitas {cantidad:.2f} {unidad}, "
                        f"pero solamente tienes "
                        f"{ingrediente.existencia:.2f} {unidad}. "
                        f"Faltan {faltante:.2f} {unidad}. "
                        "El pedido no fue confirmado."
                    )
                )

                return redirect(
                    "detalle_mesa",
                    mesa_id=mesa_id
                )


       
        for ingrediente_id, cantidad in necesidades.items():

            ingrediente = ingredientes[ingrediente_id]

            ingrediente.existencia -= cantidad

            ingrediente.save(
                update_fields=["existencia"]
            )

        for (detalle_id, ingrediente_id), cantidad in consumos_por_detalle.items():

            MovimientoInventario.objects.create(
                ingrediente=ingredientes[ingrediente_id],
                detalle_id=detalle_id,
                responsable=request.user,
                tipo="consumo",
                cantidad=cantidad,
                motivo=f"Consumo del pedido {pedido.id}"
            )




        DetallePedido.objects.filter(
            pedido=pedido,
            id__in=[detalle.id for detalle in detalles],
            confirmado=False,
            cancelado=False
        ).update(confirmado=True)




        pedido.estado = "pendiente"
        pedido.save(update_fields=["estado"])

    messages.success(
        request,
        "Pedido confirmado y enviado a cocina."
    )

    return redirect(
        "detalle_mesa",
        mesa_id=mesa_id
    )


@login_required(login_url="/admin/login/")
def panel_cocina(request):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Cocina"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para acceder a cocina."
        )

    pedidos = Pedido.objects.filter(
        estado__in=[
            "pendiente",
            "en_preparacion",
            "listo"
        ]
    ).select_related("mesa").prefetch_related(
        Prefetch(
            "detallepedido_set",
            queryset=DetallePedido.objects.filter(
                cancelado=False,
                confirmado=True
            ).select_related("producto").annotate(
                cancelacion_pendiente=Exists(
                    SolicitudCancelacion.objects.filter(
                        detalle_id=OuterRef("pk"),
                        estado="pendiente"
                    )
                )
            )
        )
    ).order_by("fecha")

   
    return render(request, "gestion/cocina.html", {
    "pedidos": pedidos,
    "form_faltante": AvisoFaltanteForm()
})




@login_required(login_url="/ingresar/")
@require_POST
def cambiar_estado_cocina(request, detalle_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Cocina"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para modificar cocina."
        )

    with transaction.atomic():

        detalle_inicial = get_object_or_404(
            DetallePedido,
            id=detalle_id
        )

        pedido = get_object_or_404(
            Pedido.objects.select_for_update(),
            id=detalle_inicial.pedido_id
        )

        detalle = get_object_or_404(
            DetallePedido.objects.select_for_update(),
            id=detalle_id,
            pedido=pedido
        )

        if pedido.estado not in [
            "pendiente",
            "en_preparacion",
            "listo"
        ]:
            messages.error(
                request,
                "Este pedido ya no está disponible en cocina."
            )
            return redirect("panel_cocina")

        if not detalle.confirmado:
            messages.error(
                request,
                "El producto todavía no está confirmado."
            )
            return redirect("panel_cocina")






        if detalle.cancelado:
            messages.error(
                request,
                "Este producto ha sido cancelado."
            )
            return redirect("panel_cocina")

        if SolicitudCancelacion.objects.filter(
            detalle=detalle,
            estado="pendiente"
        ).exists():

            messages.error(
                request,
                "Este producto tiene una solicitud de "
                "cancelación pendiente de autorización."
            )
            return redirect("panel_cocina")




        

        # Cambiar solamente el producto seleccionado
        if detalle.estado_cocina == "pendiente":
            detalle.estado_cocina = "en_preparacion"

        elif detalle.estado_cocina == "en_preparacion":
            detalle.estado_cocina = "listo"

        else:
            messages.error(
                request,
                "Este producto ya está listo."
            )
            return redirect("panel_cocina")

        detalle.save(
            update_fields=["estado_cocina"]
        )

        # Revisar todos los productos del pedido
       
        lineas = list(
            DetallePedido.objects.filter(
                pedido=pedido,
                cancelado=False
            ).values(
                "confirmado",
                "estado_cocina"
            )
        )


        confirmadas = [
            linea for linea in lineas
            if linea["confirmado"]
        ]

        hay_sin_confirmar = any(
            not linea["confirmado"]
            for linea in lineas
        )

        # Actualizar el estado general del pedido
        if (
            confirmadas
            and not hay_sin_confirmar
            and all(
                linea["estado_cocina"] == "listo"
                for linea in confirmadas
            )
        ):
            nuevo_estado = "listo"

        elif any(
            linea["estado_cocina"] in [
                "en_preparacion",
                "listo"
            ]
            for linea in confirmadas
        ):
            nuevo_estado = "en_preparacion"

        else:
            nuevo_estado = "pendiente"

        pedido.estado = nuevo_estado
        pedido.save(update_fields=["estado"])

   
    if pedido.estado == "listo":
        messages.success(
            request,
            "Todos los productos del pedido están preparados.",
            extra_tags="pedido_listo"
        )

    elif detalle.estado_cocina == "en_preparacion":
        messages.success(
            request,
            "El producto se encuentra en preparación.",
            extra_tags="preparacion_iniciada"
        )

    elif detalle.estado_cocina == "listo":
        messages.success(
            request,
            "El producto ha sido preparado correctamente.",
            extra_tags="producto_listo"
        )

    else:
        messages.success(
            request,
            "Estado del producto actualizado correctamente."
        )


    return redirect("panel_cocina")





@login_required(login_url="/ingresar/")
@require_POST
def registrar_entrega(request, mesa_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Mesero"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para entregar pedidos."
        )

    with transaction.atomic():

        pedido = Pedido.objects.select_for_update().filter(
            mesa_id=mesa_id
        ).exclude(
            estado__in=["pagado", "cancelado"]
        ).first()

        if pedido is None:
            messages.error(
                request,
                "Esta mesa no tiene un pedido abierto."
            )

        elif pedido.estado != "listo":
            messages.error(
                request,
                "El pedido todavía no está listo para entregar."
            )

        elif SolicitudCancelacion.objects.filter(
            detalle__pedido=pedido,
            estado="pendiente"
        ).exists():
            messages.error(
                request,
                "Hay solicitudes de cancelación pendientes."
            )

        else:
            pedido.estado = "entregado"
            pedido.save(update_fields=["estado"])

            messages.success(
                request,
                "Pedido entregado correctamente."
            )

    return redirect(
        "detalle_mesa",
        mesa_id=mesa_id
    )









@login_required(login_url="/admin/login/")
def panel_caja(request):

    puede_cobrar = (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Caja"
        ).exists()
    )

    es_administrador = request.user.groups.filter(
        name="Administrador"
    ).exists()

    if not (puede_cobrar or es_administrador):
        return HttpResponseForbidden(
            "No tienes permiso para acceder a caja."
        )

    pedidos = Pedido.objects.filter(
        estado="entregado"
    ).select_related("mesa").prefetch_related(
        Prefetch(
            "detallepedido_set",
            queryset=DetallePedido.objects.filter(
                cancelado=False
            ).select_related("producto")
        )
    ).order_by("fecha")

    pagos = Pago.objects.select_related(
        "pedido__mesa"
    ).order_by("-fecha")[:10]

    return render(request, "gestion/caja.html", {
        "pedidos": pedidos,
        "pagos": pagos,
        "solo_consulta": not puede_cobrar
    })


@login_required(login_url="/admin/login/")
@require_POST
def registrar_pago(request, pedido_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Caja"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para registrar pagos."
        )

    formulario = RegistrarPagoForm(request.POST)

    if not formulario.is_valid():
        messages.error(
            request,
            "Revisa el método de pago y el importe."
        )
        return redirect("panel_caja")

    metodo = formulario.cleaned_data["metodo"]
    importe = formulario.cleaned_data["importe"]

    with transaction.atomic():

        pedido_inicial = get_object_or_404(
            Pedido,
            id=pedido_id
        )

        mesa = get_object_or_404(
            Mesa.objects.select_for_update(),
            id=pedido_inicial.mesa_id
        )

        pedido = get_object_or_404(
            Pedido.objects.select_for_update(),
            id=pedido_id,
            mesa=mesa
        )

        if pedido.estado != "entregado":
            messages.error(
                request,
                "El pedido no está disponible para cobrar."
            )
            return redirect("panel_caja")

        if SolicitudCancelacion.objects.filter(
            detalle__pedido=pedido,
            estado="pendiente"
        ).exists():
            messages.error(request, "Hay solicitudes de cancelación pendientes.")
            return redirect("panel_caja")

        if Pago.objects.filter(pedido=pedido).exists():
            messages.error(
                request,
                "Este pedido ya tiene un pago registrado."
            )
            return redirect("panel_caja")

        if pedido.total <= 0:
            messages.error(
                request,
                "El pedido no tiene un total válido."
            )
            return redirect("panel_caja")

        if metodo == "efectivo":

            if importe < pedido.total:
                messages.error(
                    request,
                    "El efectivo recibido es insuficiente."
                )
                return redirect("panel_caja")

            cambio = importe - pedido.total

        else:

            if importe != pedido.total:
                messages.error(
                    request,
                    "En tarjeta el importe debe ser igual al total."
                )
                return redirect("panel_caja")

            cambio = Decimal("0.00")

        Pago.objects.create(
            pedido=pedido,
            cajero=request.user,
            metodo=metodo,
            importe=importe,
            cambio=cambio
        )

        pedido.estado = "pagado"
        pedido.save(update_fields=["estado"])

        mesa.estado = "libre"
        mesa.save(update_fields=["estado"])

    messages.success(
        request,
        "Pago registrado correctamente."
    )

    return redirect("panel_caja")





@login_required(login_url="/admin/login/")
def comprobante_pago(request, pago_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name__in=["Caja", "Administrador"]
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para consultar comprobantes."
        )

    pago = get_object_or_404(
        Pago.objects.select_related(
            "pedido__mesa",
            "cajero"
        ),
        id=pago_id,
        pedido__estado="pagado"
    )

    detalles = DetallePedido.objects.filter(
        pedido=pago.pedido,
        cancelado=False
    ).select_related("producto")

    lineas = []

    for detalle in detalles:

        subtotal = (
            detalle.cantidad * detalle.precio_unitario
        )

        lineas.append({
            "producto": detalle.producto.nombre,
            "cantidad": detalle.cantidad,
            "precio": detalle.precio_unitario,
            "subtotal": subtotal
        })

    folio = f"COMP-{pago.id:06d}"

    return render(
        request,
        "gestion/comprobante.html",
        {
            "pago": pago,
            "lineas": lineas,
            "folio": folio
        }
    )



@login_required(login_url="/admin/login/")
def reporte_ventas(request):

    # Solo administración puede consultar ventas generales
    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para consultar reportes."
        )

    # Fechas del reporte
    hoy = timezone.localdate()

    fecha_inicio = request.GET.get(
        "inicio",
        hoy.replace(day=1).isoformat()
    )

    fecha_fin = request.GET.get(
        "fin",
        hoy.isoformat()
    )

    try:
        inicio = date.fromisoformat(fecha_inicio)
        fin = date.fromisoformat(fecha_fin)

        if inicio > fin:
            raise ValueError

    except ValueError:
        messages.error(
            request,
            "El rango de fechas no es válido."
        )

        inicio = hoy.replace(day=1)
        fin = hoy

    # Convertir fechas al horario local
    zona = timezone.get_current_timezone()

    desde = timezone.make_aware(
        datetime.combine(inicio, time.min),
        zona
    )

    hasta = timezone.make_aware(
        datetime.combine(
            fin + timedelta(days=1),
            time.min
        ),
        zona
    )

    # Consultar únicamente pedidos pagados
    pagos = list(
        Pago.objects.filter(
            pedido__estado="pagado",
            fecha__gte=desde,
            fecha__lt=hasta
        ).select_related(
            "pedido",
            "pedido__mesa"
        ).order_by("-fecha")
    )

    # Totales generales
    total_ventas = Decimal("0.00")
    total_efectivo = Decimal("0.00")
    total_tarjeta = Decimal("0.00")

    ventas_por_dia = {}

    for pago in pagos:

        # La venta es el total del pedido,
        # no el efectivo recibido
        importe = pago.pedido.total

        total_ventas += importe

        if pago.metodo == "efectivo":
            total_efectivo += importe

        elif pago.metodo == "tarjeta":
            total_tarjeta += importe

        # Agrupar ventas por fecha local
        dia = timezone.localtime(
            pago.fecha,
            zona
        ).date()

        if dia not in ventas_por_dia:
            ventas_por_dia[dia] = {
                "fecha": dia,
                "pedidos": 0,
                "total": Decimal("0.00")
            }

        ventas_por_dia[dia]["pedidos"] += 1
        ventas_por_dia[dia]["total"] += importe

    cantidad_pedidos = len(pagos)

    ventas_diarias = sorted(
        ventas_por_dia.values(),
        key=lambda registro: registro["fecha"],
        reverse=True
    )

    # Consultar productos de los pedidos pagados
    pedidos_ids = [
        pago.pedido_id for pago in pagos
    ]

    productos_vendidos = (
        DetallePedido.objects.filter(
            pedido_id__in=pedidos_ids,
            cancelado=False
        )
        .values(
            "producto_id",
            "producto__nombre"
        )
        .annotate(
            unidades=Sum("cantidad"),
            importe=Sum(
                F("cantidad") * F("precio_unitario"),
                output_field=DecimalField(
                    max_digits=14,
                    decimal_places=2
                )
            )
        )
        .order_by("-unidades", "producto__nombre")
    )

    return render(
        request,
        "gestion/reportes.html",
        {
            "inicio": inicio.isoformat(),
            "fin": fin.isoformat(),
            "total_ventas": total_ventas,
            "total_efectivo": total_efectivo,
            "total_tarjeta": total_tarjeta,
            "cantidad_pedidos": cantidad_pedidos,
            "ventas_diarias": ventas_diarias,
            "productos_vendidos": productos_vendidos,
            "pagos": pagos
        }
    )





@login_required(login_url="/admin/login/")
def panel_inventario(request):

  
    es_administrador = (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    )

    es_cocina = request.user.groups.filter(
        name="Cocina"
    ).exists()

    if not (es_administrador or es_cocina):
        return HttpResponseForbidden(
            "No tienes permiso para consultar el inventario."
        )


    ingredientes = Ingrediente.objects.all().order_by(
        "nombre"
    )

    movimientos = MovimientoInventario.objects.select_related(
        "ingrediente",
        "responsable"
    )

    # Filtrar por ingrediente
    filtro_ingrediente = request.GET.get(
        "ingrediente", ""
    )

    if filtro_ingrediente.isdigit():
        movimientos = movimientos.filter(
            ingrediente_id=int(filtro_ingrediente)
        )

    # Filtrar por tipo de movimiento
    filtro_tipo = request.GET.get("tipo", "")

    tipos_validos = [
        "entrada",
        "consumo",
        "ajuste",
        "merma"
    ]

    if filtro_tipo in tipos_validos:
        movimientos = movimientos.filter(
            tipo=filtro_tipo
        )

    # Filtrar por fechas
    fecha_inicio = request.GET.get("inicio", "")
    fecha_fin = request.GET.get("fin", "")

    inicio = None
    fin = None

    try:
        if fecha_inicio:
            inicio = date.fromisoformat(fecha_inicio)

        if fecha_fin:
            fin = date.fromisoformat(fecha_fin)

        if inicio and fin and inicio > fin:
            raise ValueError

    except ValueError:
        messages.error(
            request,
            "Revisa el rango de fechas."
        )
        inicio = None
        fin = None

    zona = timezone.get_current_timezone()

    if inicio:
        desde = timezone.make_aware(
            datetime.combine(inicio, time.min),
            zona
        )

        movimientos = movimientos.filter(
            fecha__gte=desde
        )

    if fin:
        hasta = timezone.make_aware(
            datetime.combine(fin, time.max),
            zona
        )

        movimientos = movimientos.filter(
            fecha__lte=hasta
        )

    movimientos = movimientos.order_by("-fecha")

    formulario = MovimientoInventarioForm()

    
    avisos = AvisoFaltante.objects.select_related(
        "ingrediente",
        "responsable"
    ).order_by("-fecha")[:20]

    
    return render(
        request,
        "gestion/inventario.html",
        {
            "ingredientes": ingredientes,
            "movimientos": movimientos,
            "form": formulario,
            "puede_editar_inventario": es_administrador,
            "filtro_ingrediente": (
                int(filtro_ingrediente)
                if filtro_ingrediente.isdigit()
                else None
            ),
            "filtro_tipo": filtro_tipo,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
            "tipos": MovimientoInventario.TIPOS,
            "avisos": avisos,

        }
    )




@login_required(login_url="/admin/login/")
@require_POST
def registrar_movimiento_inventario(request):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para modificar el inventario."
        )

    formulario = MovimientoInventarioForm(request.POST)

    if not formulario.is_valid():
        messages.error(
            request,
            "Revisa los datos del movimiento."
        )
        return redirect("panel_inventario")

    datos = formulario.cleaned_data

    tipo = datos["tipo"]
    cantidad = datos["cantidad"]
    motivo = datos["motivo"]

    with transaction.atomic():

        ingrediente = get_object_or_404(
            Ingrediente.objects.select_for_update(),
            id=datos["ingrediente"].id
        )

        if tipo in ["entrada", "ajuste_entrada"]:
            nueva_existencia = ingrediente.existencia + cantidad

        else:
            nueva_existencia = ingrediente.existencia - cantidad

        if nueva_existencia < 0:
            messages.error(
                request,
                "No puedes retirar más cantidad de la disponible."
            )
            return redirect("panel_inventario")

        if nueva_existencia > Decimal("99999999.99"):
            messages.error(
                request,
                "La cantidad supera el máximo permitido."
            )
            return redirect("panel_inventario")

        if tipo == "ajuste_entrada":
            tipo_registro = "ajuste"
            motivo_registro = "Ajuste (+): " + motivo

        elif tipo == "ajuste_salida":
            tipo_registro = "ajuste"
            motivo_registro = "Ajuste (-): " + motivo

        else:
            tipo_registro = tipo
            motivo_registro = motivo

        ingrediente.existencia = nueva_existencia

        ingrediente.save(
            update_fields=["existencia"]
        )

        MovimientoInventario.objects.create(
            ingrediente=ingrediente,
            responsable=request.user,
            tipo=tipo_registro,
            cantidad=cantidad,
            motivo=motivo_registro
        )

        existencia_baja = (
            ingrediente.existencia < ingrediente.minimo
        )

    messages.success(
        request,
        "Movimiento registrado correctamente."
    )

    if existencia_baja:
        messages.warning(
            request,
            f"Atención: {ingrediente.nombre} tiene existencias bajas."
        )

    return redirect("panel_inventario")




@login_required(login_url="/admin/login/")
@require_POST
def notificar_faltante(request):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Cocina"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para reportar faltantes."
        )

    formulario = AvisoFaltanteForm(request.POST)

    if formulario.is_valid():

        aviso = formulario.save(commit=False)

        aviso.responsable = request.user

        aviso.save()

        
        messages.success(
            request,
            "Aviso de faltante enviado a administración.",
            extra_tags="aviso_cocina"
        )


    else:
        messages.error(
            request,
            "Revisa los datos del aviso."
        )

    return redirect("panel_cocina")




@login_required(login_url="/ingresar/")
def inicio(request):

    usuario = request.user

   
    if (
        usuario.is_superuser
        or usuario.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return redirect("panel_administrador")


    elif usuario.groups.filter(
        name="Mesero"
    ).exists():
        return redirect("lista_mesas")

    elif usuario.groups.filter(
        name="Cocina"
    ).exists():
        return redirect("panel_cocina")

    elif usuario.groups.filter(
        name="Caja"
    ).exists():
        return redirect("panel_caja")

    return HttpResponseForbidden(
        "Tu usuario no tiene un puesto asignado."
    )





@login_required(login_url="/ingresar/")
def panel_administrador(request):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para acceder "
            "al panel de administración."
        )

   
   
    avisos_pendientes = AvisoFaltante.objects.filter(
        estado="pendiente"
    ).select_related(
        "ingrediente",
        "responsable"
    ).order_by("-fecha")

    avisos_atendidos = AvisoFaltante.objects.filter(
        estado="atendido"
    ).select_related(
        "ingrediente",
        "responsable",
        "atendido_por"
    ).order_by("-fecha_atencion")[:5]

    return render(
        request,
        "gestion/administrador.html",
        {
            "avisos_pendientes": avisos_pendientes,
            "avisos_atendidos": avisos_atendidos
        }
    )




    return render(
        request,
        "gestion/administrador.html",
        {
            "avisos_pendientes": avisos_pendientes,
            "avisos_atendidos": avisos_atendidos
        }
    )






@login_required(login_url="/ingresar/")
def panel_menu(request):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para gestionar el menú."
        )

    productos = list(
        Producto.objects.all().order_by("nombre")
    )

    for producto in productos:

        producto.faltantes = ""

        # Comprobar si el producto está activado
        if not producto.disponible:
            producto.estado_preparacion = "desactivado"
            continue

        # Consultar los ingredientes de su receta
        recetas = list(
            Receta.objects.filter(
                producto=producto
            ).select_related("ingrediente")
        )

        # Comprobar si tiene receta
        if not recetas:
            producto.estado_preparacion = "sin_receta"
            continue

        faltantes = []

        # Verificar ingredientes para una porción
        for receta in recetas:

            ingrediente = receta.ingrediente

            if receta.cantidad <= 0:
                faltantes.append(ingrediente.nombre)

            elif ingrediente.existencia < receta.cantidad:
                faltantes.append(ingrediente.nombre)

        if faltantes:
            producto.estado_preparacion = "insuficiente"
            producto.faltantes = ", ".join(faltantes)

        else:
            producto.estado_preparacion = "disponible"

    return render(
        request,
        "gestion/menu.html",
        {
            "productos": productos
        }
    )



@login_required(login_url="/ingresar/")
@require_http_methods(["GET", "POST"])
def gestionar_producto(request, producto_id=None):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para modificar productos."
        )

    producto = None

    if producto_id is not None:
        producto = get_object_or_404(
            Producto,
            id=producto_id
        )

    if request.method == "POST":

        formulario = ProductoForm(
            request.POST,
            instance=producto
        )

        if formulario.is_valid():

            formulario.save()

            messages.success(
                request,
                "Producto guardado correctamente."
            )

            return redirect("panel_menu")

    else:
        formulario = ProductoForm(
            instance=producto
        )

    return render(
        request,
        "gestion/producto_form.html",
        {
            "form": formulario,
            "producto": producto
        }
    )




@login_required(login_url="/ingresar/")
@require_http_methods(["GET", "POST"])
def gestionar_recetas(request, producto_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para gestionar recetas."
        )

    producto = get_object_or_404(
        Producto,
        id=producto_id
    )

    if request.method == "POST":

        formulario = RecetaForm(request.POST)

        if formulario.is_valid():

            ingrediente = formulario.cleaned_data["ingrediente"]

            # Evitar ingredientes repetidos
            existe = Receta.objects.filter(
                producto=producto,
                ingrediente=ingrediente
            ).exists()

            if existe:

                formulario.add_error(
                    "ingrediente",
                    "Este ingrediente ya está en la receta."
                )

            else:

                receta = formulario.save(
                    commit=False
                )

                receta.producto = producto
                receta.save()

                messages.success(
                    request,
                    "Ingrediente agregado correctamente."
                )

                return redirect(
                    "gestionar_recetas",
                    producto_id=producto.id
                )

    else:
        formulario = RecetaForm()

    recetas = Receta.objects.filter(
        producto=producto
    ).select_related(
        "ingrediente"
    ).order_by("ingrediente__nombre")

    return render(
        request,
        "gestion/recetas.html",
        {
            "producto": producto,
            "recetas": recetas,
            "form": formulario
        }
    )





@login_required(login_url="/ingresar/")
@require_http_methods(["GET", "POST"])
def editar_receta(request, producto_id, receta_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para editar recetas."
        )

    receta = get_object_or_404(
        Receta.objects.select_related(
            "producto",
            "ingrediente"
        ),
        id=receta_id,
        producto_id=producto_id
    )

    if request.method == "POST":

        formulario = EditarRecetaForm(
            request.POST,
            instance=receta
        )

        if formulario.is_valid():

            formulario.save()

            messages.success(
                request,
                "Cantidad actualizada correctamente."
            )

            return redirect(
                "gestionar_recetas",
                producto_id=producto_id
            )

    else:
        formulario = EditarRecetaForm(
            instance=receta
        )

    return render(
        request,
        "gestion/editar_receta.html",
        {
            "receta": receta,
            "form": formulario
        }
    )


@login_required(login_url="/ingresar/")
@require_POST
def eliminar_receta(request, producto_id, receta_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para eliminar recetas."
        )

    receta = get_object_or_404(
        Receta,
        id=receta_id,
        producto_id=producto_id
    )

    receta.delete()

    messages.success(
        request,
        "Ingrediente eliminado de la receta."
    )

    return redirect(
        "gestionar_recetas",
        producto_id=producto_id
    )




@login_required(login_url="/ingresar/")
def panel_usuarios(request):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para gestionar usuarios."
        )

    empleados = User.objects.filter(
        is_superuser=False,
        is_staff=False
    ).prefetch_related(
        "groups"
    ).order_by("username")

    return render(
        request,
        "gestion/usuarios.html",
        {
            "empleados": empleados
        }
    )





@login_required(login_url="/ingresar/")
@require_http_methods(["GET", "POST"])
def crear_empleado(request):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para crear empleados."
        )

    if request.method == "POST":
        formulario = CrearEmpleadoForm(request.POST)

        if formulario.is_valid():

            grupo = get_object_or_404(
                Group,
                name=formulario.cleaned_data["rol"]
            )

            with transaction.atomic():

                empleado = formulario.save(
                    commit=False
                )

                empleado.is_staff = False
                empleado.is_superuser = False
                empleado.save()

                empleado.groups.set([grupo])

            messages.success(
                request,
                "Empleado registrado correctamente."
            )

            return redirect("panel_usuarios")

    else:
        formulario = CrearEmpleadoForm()

    return render(
        request,
        "gestion/empleado_form.html",
        {
            "form": formulario,
            "empleado": None
        }
    )





@login_required(login_url="/ingresar/")
@require_http_methods(["GET", "POST"])
def editar_empleado(request, empleado_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para editar empleados."
        )

    empleado = get_object_or_404(
        User,
        id=empleado_id,
        is_superuser=False,
        is_staff=False
    )

    grupo_actual = empleado.groups.first()

    if request.method == "POST":

        formulario = EditarEmpleadoForm(
            request.POST,
            instance=empleado
        )

        if formulario.is_valid():

            if (
                request.user.id == empleado.id
                and not formulario.cleaned_data["is_active"]
            ):
                formulario.add_error(
                    "is_active",
                    "No puedes desactivar tu propia cuenta."
                )

            else:

                grupo = get_object_or_404(
                    Group,
                    name=formulario.cleaned_data["rol"]
                )

                with transaction.atomic():

                    usuario = formulario.save(
                        commit=False
                    )

                    usuario.save()
                    usuario.groups.set([grupo])

                messages.success(
                    request,
                    "Empleado actualizado correctamente."
                )

                return redirect("panel_usuarios")

    else:

        formulario = EditarEmpleadoForm(
            instance=empleado,
            initial={
                "rol": (
                    grupo_actual.name
                    if grupo_actual else "Mesero"
                )
            }
        )

    return render(
        request,
        "gestion/empleado_form.html",
        {
            "form": formulario,
            "empleado": empleado
        }
    )





@login_required(login_url="/ingresar/")
def panel_cancelaciones(request):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para cancelar pedidos."
        )

    pedidos = Pedido.objects.filter(
        estado="borrador"
    ).select_related(
        "mesa", "mesero"
    ).order_by("-fecha")

    cancelados = Pedido.objects.filter(
        estado="cancelado"
    ).select_related(
        "mesa", "autorizado_por"
    ).order_by("-fecha_cancelacion")[:20]

    solicitudes = SolicitudCancelacion.objects.filter(
        estado="pendiente"
    ).select_related(
        "detalle__pedido__mesa",
        "detalle__producto",
        "solicitado_por"
    ).order_by("-fecha_solicitud")


   
    resueltas = SolicitudCancelacion.objects.filter(
        estado__in=["autorizada", "rechazada"]
    ).select_related(
        "detalle__pedido__mesa", "detalle__producto",
        "solicitado_por", "resuelto_por"
    ).order_by("-fecha_resolucion", "-id")[:20]

    return render(
        request,
        "gestion/cancelaciones.html",
        {
            "pedidos": pedidos,
            "cancelados": cancelados,
            "solicitudes": solicitudes,
            "resueltas": resueltas
        }
    )


@login_required(login_url="/ingresar/")
@require_POST
def cancelar_pedido(request, pedido_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para cancelar pedidos."
        )

    motivo = request.POST.get("motivo", "").strip()

    if not motivo or len(motivo) > 250:
        messages.error(
            request,
            "El motivo es obligatorio y debe tener máximo 250 caracteres."
        )
        return redirect("panel_cancelaciones")

    with transaction.atomic():

        pedido_inicial = get_object_or_404(
            Pedido,
            id=pedido_id
        )

        mesa = get_object_or_404(
            Mesa.objects.select_for_update(),
            id=pedido_inicial.mesa_id
        )

        pedido = get_object_or_404(
            Pedido.objects.select_for_update(),
            id=pedido_id,
            mesa=mesa
        )

        if pedido.estado != "borrador":
            messages.error(
                request,
                "Solo se pueden cancelar pedidos en Borrador."
            )
            return redirect("panel_cancelaciones")

        pedido.estado = "cancelado"
        pedido.motivo_cancelacion = motivo
        pedido.autorizado_por = request.user
        pedido.fecha_cancelacion = timezone.now()

        pedido.save(
            update_fields=[
                "estado",
                "motivo_cancelacion",
                "autorizado_por",
                "fecha_cancelacion"
            ]
        )

        mesa.estado = "libre"
        mesa.save(update_fields=["estado"])

    messages.success(
        request,
        "Pedido cancelado correctamente."
    )

    return redirect("panel_cancelaciones")





@login_required(login_url="/ingresar/")
@require_POST
def confirmar_adiciones(request, mesa_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Mesero"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para confirmar adiciones."
        )

    with transaction.atomic():

        pedido = Pedido.objects.select_for_update().filter(
            mesa_id=mesa_id,
            estado__in=["pendiente", "en_preparacion"]
        ).first()

        if pedido is None:
            messages.error(
                request,
                "No hay un pedido válido para confirmar adiciones."
            )
            return redirect("detalle_mesa", mesa_id=mesa_id)

        detalles = list(
            DetallePedido.objects.filter(
                pedido=pedido,
                confirmado=False,
                cancelado=False
            ).select_related("producto")
        )

        if not detalles:
            messages.error(
                request,
                "No hay adiciones pendientes."
            )
            return redirect("detalle_mesa", mesa_id=mesa_id)

        necesidades = {}
        consumos_por_detalle = {}

        # Revisar solamente las nuevas adiciones
        for detalle in detalles:

            if not detalle.producto.disponible:
                messages.error(
                    request,
                    f"{detalle.producto.nombre} no está disponible."
                )
                return redirect("detalle_mesa", mesa_id=mesa_id)

            recetas = list(
                Receta.objects.filter(
                    producto=detalle.producto
                )
            )

            if not recetas:
                messages.error(
                    request,
                    f"{detalle.producto.nombre} no tiene receta."
                )
                return redirect("detalle_mesa", mesa_id=mesa_id)

            for receta in recetas:

                if receta.cantidad <= 0:
                    messages.error(
                        request,
                        "Hay una cantidad inválida en la receta."
                    )
                    return redirect("detalle_mesa", mesa_id=mesa_id)

                ingrediente_id = receta.ingrediente_id

                cantidad = (
                    receta.cantidad * detalle.cantidad
                )

                if ingrediente_id not in necesidades:
                    necesidades[ingrediente_id] = Decimal("0.00")

                necesidades[ingrediente_id] += cantidad

                clave = (detalle.id, ingrediente_id)

                if clave not in consumos_por_detalle:
                    consumos_por_detalle[clave] = Decimal("0.00")

                consumos_por_detalle[clave] += cantidad


        # Bloquear los ingredientes mientras se comprueban
        ingredientes = {
            ingrediente.id: ingrediente
            for ingrediente in Ingrediente.objects
                .select_for_update()
                .filter(id__in=necesidades.keys())
                .order_by("id")
        }






        # Eliminar adiciones con inventario insuficiente

        if retirar_productos_sin_existencias(
            request,
            pedido,
            detalles,
            ingredientes,
            consumos_por_detalle
        ):

            return redirect(
                "detalle_mesa",
                mesa_id=mesa_id
            )







        # Verificar que existan suficientes ingredientes
        for ingrediente_id, cantidad in necesidades.items():

            ingrediente = ingredientes.get(ingrediente_id)

            if ingrediente is None:
                messages.error(
                    request,
                    "No se encontró un ingrediente."
                )
                return redirect("detalle_mesa", mesa_id=mesa_id)

          
            if ingrediente.existencia < cantidad:

                faltante = cantidad - ingrediente.existencia
                unidad = ingrediente.get_unidad_display()

                messages.error(
                    request,
                    (
                        f"Inventario insuficiente: {ingrediente.nombre}. "
                        f"Necesitas {cantidad:.2f} {unidad}, "
                        f"pero solamente tienes "
                        f"{ingrediente.existencia:.2f} {unidad}. "
                        f"Faltan {faltante:.2f} {unidad}. "
                        "El pedido no fue confirmado."
                    )
                )

                return redirect(
                    "detalle_mesa",
                    mesa_id=mesa_id
                )


      
        # Descontar solamente las nuevas adiciones
        for ingrediente_id, cantidad in necesidades.items():

            ingrediente = ingredientes[ingrediente_id]

            ingrediente.existencia -= cantidad

            ingrediente.save(
                update_fields=["existencia"]
            )

        # Registrar el consumo de cada producto
        for (detalle_id, ingrediente_id), cantidad in consumos_por_detalle.items():

            MovimientoInventario.objects.create(
                ingrediente=ingredientes[ingrediente_id],
                detalle_id=detalle_id,
                responsable=request.user,
                tipo="consumo",
                cantidad=cantidad,
                motivo=f"Adición del pedido {pedido.id}"
            )


        # Marcar las líneas nuevas como confirmadas
        DetallePedido.objects.filter(
            pedido=pedido,
            id__in=[detalle.id for detalle in detalles],
            confirmado=False,
            cancelado=False
        ).update(confirmado=True)

    messages.success(
        request,
        "Adiciones confirmadas correctamente."
    )

    return redirect(
        "detalle_mesa",
        mesa_id=mesa_id
    )




@login_required(login_url="/ingresar/")
@require_POST
def eliminar_adicion(request, mesa_id, detalle_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Mesero"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para eliminar adiciones."
        )

    with transaction.atomic():

        pedido = get_object_or_404(
            Pedido.objects.select_for_update(),
            mesa_id=mesa_id,
            estado__in=["pendiente", "en_preparacion"]
        )

        detalle = get_object_or_404(
            DetallePedido,
            id=detalle_id,
            pedido=pedido,
            confirmado=False,
            cancelado=False
        )

        detalle.delete()

        # Consultar los productos que quedan
        lineas = list(
            DetallePedido.objects.filter(
                pedido=pedido,
                cancelado=False
            ).values(
                "cantidad",
                "precio_unitario",
                "confirmado",
                "estado_cocina"
            )
        )

        # Recalcular el total
        pedido.total = sum(
            (
                linea["cantidad"] * linea["precio_unitario"]
                for linea in lineas
            ),
            Decimal("0.00")
        )

        confirmadas = [
            linea for linea in lineas
            if linea["confirmado"]
        ]

        hay_pendientes = any(
            not linea["confirmado"]
            for linea in lineas
        )

        # Recuperar el estado correcto del pedido
        if (
            confirmadas
            and not hay_pendientes
            and all(
                linea["estado_cocina"] == "listo"
                for linea in confirmadas
            )
        ):
            pedido.estado = "listo"

        elif any(
            linea["estado_cocina"] in [
                "en_preparacion",
                "listo"
            ]
            for linea in confirmadas
        ):
            pedido.estado = "en_preparacion"

        else:
            pedido.estado = "pendiente"

        pedido.save(
            update_fields=["total", "estado"]
        )

    messages.success(
        request,
        "Adición eliminada correctamente."
    )

    return redirect(
        "detalle_mesa",
        mesa_id=mesa_id
    )






@login_required(login_url="/ingresar/")
@require_POST
def solicitar_cancelacion(request, mesa_id, detalle_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Mesero"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para solicitar cancelaciones."
        )

    motivo = request.POST.get("motivo", "").strip()

    if not motivo or len(motivo) > 250:

        messages.error(
            request,
            "El motivo es obligatorio y debe tener máximo 250 caracteres."
        )

        return redirect("detalle_mesa", mesa_id=mesa_id)

    with transaction.atomic():

        detalle_inicial = get_object_or_404(
            DetallePedido,
            id=detalle_id,
            pedido__mesa_id=mesa_id
        )

        pedido = get_object_or_404(
            Pedido.objects.select_for_update(),
            id=detalle_inicial.pedido_id,
            mesa_id=mesa_id
        )

        detalle = get_object_or_404(
            DetallePedido.objects.select_for_update(),
            id=detalle_id,
            pedido=pedido
        )

        if not (
            request.user.is_superuser
            or pedido.mesero_id == request.user.id
        ):
            return HttpResponseForbidden(
                "No puedes solicitar cancelaciones de este pedido."
            )

        if pedido.estado not in [
            "pendiente",
            "en_preparacion"
        ]:
            messages.error(
                request,
                "El pedido no admite cancelaciones."
            )

            return redirect("detalle_mesa", mesa_id=mesa_id)

        if not detalle.confirmado or detalle.cancelado:

            messages.error(
                request,
                "Este producto no se puede cancelar."
            )

            return redirect("detalle_mesa", mesa_id=mesa_id)

        if detalle.estado_cocina != "pendiente":

            messages.error(
                request,
                "No puedes cancelar un producto cuya preparación ya inició."
            )

            return redirect("detalle_mesa", mesa_id=mesa_id)

        if not MovimientoInventario.objects.filter(
            detalle=detalle,
            tipo="consumo"
        ).exists():

            messages.error(
                request,
                "El producto no tiene un registro individual de consumo."
            )

            return redirect("detalle_mesa", mesa_id=mesa_id)

        if SolicitudCancelacion.objects.filter(
            detalle=detalle,
            estado="pendiente"
        ).exists():

            messages.error(
                request,
                "Ya existe una solicitud de cancelación pendiente."
            )

            return redirect("detalle_mesa", mesa_id=mesa_id)

        SolicitudCancelacion.objects.create(
            detalle=detalle,
            solicitado_por=request.user,
            motivo=motivo,
            estado="pendiente"
        )

    messages.success(
        request,
        "Solicitud de cancelación enviada a administración."
    )

    return redirect("detalle_mesa", mesa_id=mesa_id)







@login_required(login_url="/ingresar/")
@require_POST
def atender_aviso(request, aviso_id):

    if not (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador"
        ).exists()
    ):
        return HttpResponseForbidden(
            "No tienes permiso para atender avisos."
        )

    with transaction.atomic():

        aviso = get_object_or_404(
            AvisoFaltante.objects.select_for_update(),
            id=aviso_id
        )

        if aviso.estado == "atendido":
            messages.warning(
                request,
                "Este aviso ya fue atendido."
            )
            return redirect("panel_administrador")

        aviso.estado = "atendido"
        aviso.atendido_por = request.user
        aviso.fecha_atencion = timezone.now()

        aviso.save(
            update_fields=[
                "estado",
                "atendido_por",
                "fecha_atencion"
            ]
        )

    messages.success(
        request,
        "Aviso marcado como atendido correctamente."
    )

    return redirect("panel_administrador")



@login_required(login_url="/ingresar/")
@require_POST
def resolver_cancelacion(request, solicitud_id):
    """Resuelve una solicitud y, si procede, revierte su consumo original."""
    if not (
        request.user.is_superuser
        or request.user.groups.filter(name="Administrador").exists()
    ):
        return HttpResponseForbidden("No tienes permiso para resolver cancelaciones.")

    accion = request.POST.get("accion", "")
    motivo = request.POST.get("motivo_resolucion", "").strip()

    if accion not in ("autorizar", "rechazar"):
        messages.error(request, "Selecciona una resolución válida.")
        return redirect("panel_cancelaciones")

    if len(motivo) > 250 or (accion == "rechazar" and not motivo):
        messages.error(request, "El motivo del rechazo es obligatorio y la observación admite máximo 250 caracteres.")
        return redirect("panel_cancelaciones")

    with transaction.atomic():
        # Mismo orden de bloqueo que el cobro y la cancelación completa:
        # mesa -> pedido -> detalle -> solicitud -> ingredientes.
        inicial = get_object_or_404(
            SolicitudCancelacion.objects.select_related("detalle__pedido"),
            id=solicitud_id
        )
        mesa = get_object_or_404(
            Mesa.objects.select_for_update(), id=inicial.detalle.pedido.mesa_id
        )
        pedido = get_object_or_404(
            Pedido.objects.select_for_update(), id=inicial.detalle.pedido_id, mesa=mesa
        )
        detalle = get_object_or_404(
            DetallePedido.objects.select_for_update(), id=inicial.detalle_id, pedido=pedido
        )
        solicitud = get_object_or_404(
            SolicitudCancelacion.objects.select_for_update(), id=solicitud_id, detalle=detalle
        )

        if solicitud.estado != "pendiente":
            messages.warning(request, "Esta solicitud ya fue resuelta.")
            return redirect("panel_cancelaciones")

        if accion == "rechazar":
            solicitud.estado = "rechazada"
        else:
            if (
                pedido.estado not in ("pendiente", "en_preparacion")
                or not detalle.confirmado
                or detalle.cancelado
                or detalle.estado_cocina != "pendiente"
                or Pago.objects.filter(pedido=pedido).exists()
            ):
                messages.error(request, "El producto ya no se puede cancelar. Revisa su estado o rechaza la solicitud.")
                return redirect("panel_cancelaciones")

            # Se usan los consumos históricos, nunca la receta actual.
            consumos = list(MovimientoInventario.objects.filter(
                detalle=detalle, tipo="consumo"
            ).values("ingrediente_id", "cantidad"))

            if not consumos or any(c["cantidad"] <= 0 for c in consumos):
                messages.error(request, "No hay consumos individuales válidos para devolver.")
                return redirect("panel_cancelaciones")

            if MovimientoInventario.objects.filter(detalle=detalle, tipo="entrada").exists():
                messages.error(request, "Este producto ya tiene un registro de devolución. Revisa el historial.")
                return redirect("panel_cancelaciones")

            devoluciones = {}
            for consumo in consumos:
                iid = consumo["ingrediente_id"]
                devoluciones[iid] = devoluciones.get(iid, Decimal("0.00")) + consumo["cantidad"]

            ingredientes = {
                i.id: i for i in Ingrediente.objects.select_for_update()
                .filter(id__in=devoluciones).order_by("id")
            }

            # Validar todas las devoluciones antes de escribir ninguna.
            for iid, cantidad in devoluciones.items():
                ingrediente = ingredientes.get(iid)
                if ingrediente is None or ingrediente.existencia + cantidad > Decimal("99999999.99"):
                    messages.error(request, "No se puede devolver el inventario: revisa las existencias y su límite máximo.")
                    return redirect("panel_cancelaciones")

            for iid, cantidad in devoluciones.items():
                ingrediente = ingredientes[iid]
                ingrediente.existencia += cantidad
                ingrediente.save(update_fields=["existencia"])
                MovimientoInventario.objects.create(
                    ingrediente=ingrediente,
                    detalle=detalle,
                    responsable=request.user,
                    tipo="entrada",
                    cantidad=cantidad,
                    motivo=f"Devolución por cancelación {solicitud.id} del pedido {pedido.id}"
                )

            detalle.cancelado = True
            detalle.save(update_fields=["cancelado"])

            # Se conserva el detalle cancelado para auditoría, sin cobrarlo.
            activas = list(DetallePedido.objects.filter(pedido=pedido, cancelado=False))
            confirmadas = [d for d in activas if d.confirmado]
            pedido.total = sum((d.cantidad * d.precio_unitario for d in activas), Decimal("0.00"))
            campos = ["total", "estado"]

            if not activas:
                pedido.estado = "cancelado"
                pedido.motivo_cancelacion = solicitud.motivo
                pedido.autorizado_por = request.user
                pedido.fecha_cancelacion = timezone.now()
                campos += ["motivo_cancelacion", "autorizado_por", "fecha_cancelacion"]
                mesa.estado = "libre"
                mesa.save(update_fields=["estado"])
            elif not confirmadas:
                # Quedan productos sin confirmar: el mesero puede continuar el borrador.
                pedido.estado = "borrador"
            elif len(confirmadas) == len(activas) and all(d.estado_cocina == "listo" for d in confirmadas):
                pedido.estado = "listo"
            elif any(d.estado_cocina in ("en_preparacion", "listo") for d in confirmadas):
                pedido.estado = "en_preparacion"
            else:
                pedido.estado = "pendiente"

            pedido.save(update_fields=campos)
            solicitud.estado = "autorizada"

        solicitud.resuelto_por = request.user
        solicitud.fecha_resolucion = timezone.now()
        solicitud.motivo_resolucion = motivo
        solicitud.save(update_fields=["estado", "resuelto_por", "fecha_resolucion", "motivo_resolucion"])

    if accion == "autorizar":
        messages.success(request, "Cancelación autorizada. Inventario y total del pedido actualizados.")
    else:
        messages.success(request, "Cancelación rechazada. El producto puede continuar su preparación.")
    return redirect("panel_cancelaciones")
