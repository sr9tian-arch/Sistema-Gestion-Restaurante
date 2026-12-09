
# Sistema de Gestión de Restaurante

## Proyecto final de Análisis de Software

**Autor:** Hector Sebastian Rodriguez Molina

## Descripción del proyecto

Sistema de gestión de restaurantes desarrollado
para automatizar y administrar las operaciones
relacionadas con pedidos, mesas, cocina, caja,
inventario y administración del personal.

## Tecnologías utilizadas

- Python
- Django
- MariaDB
- HTML
- CSS
- JavaScript
- Git y GitHub
- Visual Studio Code

## Funcionalidades

- Inicio de sesión y control de acceso.
- Administración de empleados y roles.
- Gestión de mesas y pedidos.
- Modificación de productos y cantidades.
- Seguimiento de pedidos en cocina.
- Control automático de inventario.
- Validación de ingredientes disponibles.
- Eliminación de productos por inventario insuficiente.
- Administración de productos y recetas.
- Solicitudes de cancelación de productos.
- Devolución de ingredientes al inventario.
- Registro de pagos en efectivo y tarjeta.
- Cálculo automático del cambio.
- Generación e impresión de comprobantes.
- Historial de pagos para administración.
- Reportes de ventas y gráficas estadísticas.
- Notificaciones de ingredientes faltantes.

## Roles del sistema

### Administrador

Gestiona empleados, productos, recetas, inventario,
cancelaciones, reportes e historial de pagos.

### Mesero

Administra las mesas, registra pedidos, agrega
productos y registra la entrega de los alimentos.

### Cocina

Consulta los pedidos confirmados, actualiza
el estado de preparación y reporta ingredientes
faltantes.

### Caja

Registra pagos, calcula el cambio y genera
comprobantes de consumo.

## Documentación

La documentación académica del proyecto se
encuentra en la carpeta `documentacion`.

Incluye:

- Fase 1 READY.docx
- FASE 2 READY.docx
- FASE 3 READY.docx

## Instalación

1. Clonar el repositorio.
2. Crear un entorno virtual de Python.
3. Instalar las dependencias de requirements.txt.
4. Crear una base de datos en MariaDB.
5. Configurar las variables de entorno en un archivo .env
   de acuerdo con settings.py.
6. Ejecutar las migraciones de Django.
7. Crear los usuarios, grupos y datos iniciales.
8. Iniciar el servidor.

### Comandos principales

    python -m venv .venv

    .\.venv\Scripts\Activate.ps1

    python -m pip install -r requirements.txt

    python manage.py migrate

    python manage.py createsuperuser

    python manage.py runserver

## Seguridad

El sistema cuenta con autenticación de usuarios,
control de permisos por roles, protección CSRF
y validaciones de las operaciones.

Las credenciales privadas se almacenan en
variables de entorno y no se incluyen en
el repositorio.

