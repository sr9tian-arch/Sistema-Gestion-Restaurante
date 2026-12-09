
from django.contrib.auth import views as auth_views

from django.urls import path
from . import views

urlpatterns = [
    path(
        "mesas/",
        views.lista_mesas,
        name="lista_mesas"
    ),

    path(
        "mesas/<int:mesa_id>/",
        views.detalle_mesa,
        name="detalle_mesa"
    ),

    path(
        "mesas/<int:mesa_id>/agregar/",
        views.agregar_producto,
        name="agregar_producto"
    ),



    path(
        "mesas/<int:mesa_id>/eliminar/<int:detalle_id>/",
        views.eliminar_producto,
        name="eliminar_producto"
    ),



path(
    "mesas/<int:mesa_id>/cantidad/<int:detalle_id>/",
    views.modificar_cantidad,
    name="modificar_cantidad"
),



path(
    "mesas/<int:mesa_id>/confirmar/",
    views.confirmar_pedido,
    name="confirmar_pedido"
),



path(
    "cocina/",
    views.panel_cocina,
    name="panel_cocina"
),


path(
    "cocina/detalle/<int:detalle_id>/estado/",
    views.cambiar_estado_cocina,
    name="cambiar_estado_cocina"
),



path(
    "mesas/<int:mesa_id>/entregar/",
    views.registrar_entrega,
    name="registrar_entrega"
),



path(
    "caja/",
    views.panel_caja,
    name="panel_caja"
),

path(
    "caja/<int:pedido_id>/cobrar/",
    views.registrar_pago,
    name="registrar_pago"
),


path(
    "caja/comprobante/<int:pago_id>/",
    views.comprobante_pago,
    name="comprobante_pago"
),



path(
    "reportes/",
    views.reporte_ventas,
    name="reporte_ventas"
),



path(
    "inventario/",
    views.panel_inventario,
    name="panel_inventario"
),

path(
    "inventario/movimiento/",
    views.registrar_movimiento_inventario,
    name="registrar_movimiento_inventario"
),



path(
    "cocina/faltantes/",
    views.notificar_faltante,
    name="notificar_faltante"
),




path(
    "",
    views.inicio,
    name="inicio"
),

path(
    "ingresar/",
    auth_views.LoginView.as_view(
        template_name="gestion/ingresar.html"
    ),
    name="ingresar"
),

path(
    "salir/",
    auth_views.LogoutView.as_view(
        next_page="ingresar"
    ),
    name="salir"
),




path(
    "administracion/",
    views.panel_administrador,
    name="panel_administrador"
),




path(
    "administracion/menu/",
    views.panel_menu,
    name="panel_menu"
),

path(
    "administracion/menu/nuevo/",
    views.gestionar_producto,
    name="nuevo_producto"
),

path(
    "administracion/menu/<int:producto_id>/editar/",
    views.gestionar_producto,
    name="editar_producto"
),




path(
    "administracion/menu/<int:producto_id>/recetas/",
    views.gestionar_recetas,
    name="gestionar_recetas"
),




path(
    "administracion/menu/<int:producto_id>/recetas/<int:receta_id>/editar/",
    views.editar_receta,
    name="editar_receta"
),

path(
    "administracion/menu/<int:producto_id>/recetas/<int:receta_id>/eliminar/",
    views.eliminar_receta,
    name="eliminar_receta"
),




path(
    "administracion/usuarios/",
    views.panel_usuarios,
    name="panel_usuarios"
),

path(
    "administracion/usuarios/nuevo/",
    views.crear_empleado,
    name="crear_empleado"
),

path(
    "administracion/usuarios/<int:empleado_id>/editar/",
    views.editar_empleado,
    name="editar_empleado"
),




path(
    "administracion/cancelaciones/",
    views.panel_cancelaciones,
    name="panel_cancelaciones"
),

path(
    "administracion/cancelaciones/<int:pedido_id>/cancelar/",
    views.cancelar_pedido,
    name="cancelar_pedido"
),




path(
    "mesas/<int:mesa_id>/confirmar-adiciones/",
    views.confirmar_adiciones,
    name="confirmar_adiciones"
),





path(
    "mesas/<int:mesa_id>/eliminar-adicion/<int:detalle_id>/",
    views.eliminar_adicion,
    name="eliminar_adicion"
),





path(
    "administracion/avisos/<int:aviso_id>/atender/",
    views.atender_aviso,
    name="atender_aviso"
),





path(
    "administracion/avisos/<int:aviso_id>/atender/",
    views.atender_aviso,
    name="atender_aviso"
),





path(
    "mesas/<int:mesa_id>/solicitar-cancelacion/<int:detalle_id>/",
    views.solicitar_cancelacion,
    name="solicitar_cancelacion"
),




path(
    "administracion/cancelaciones/<int:solicitud_id>/resolver/",
    views.resolver_cancelacion,
    name="resolver_cancelacion"
),



]
