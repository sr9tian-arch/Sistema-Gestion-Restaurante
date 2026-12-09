from decimal import Decimal
from django import forms
from .models import Producto, Ingrediente
from .models import Receta
from .models import AvisoFaltante

from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm




class AgregarProductoForm(forms.Form):

    producto = forms.ModelChoiceField(
        queryset=Producto.objects.filter(
            disponible=True
        ).order_by("nombre"),
        label="Producto",
        empty_label="Selecciona un producto"
    )

    cantidad = forms.IntegerField(
        min_value=1,
        max_value=100,
        initial=1,
        label="Cantidad",
        widget=forms.NumberInput(
            attrs={
                "min": "1",
                "max": "100",
                "step": "1"
            }
        ),
        error_messages={
            "required": "Debes indicar una cantidad.",
            "invalid": "Introduce un número válido.",
            "min_value": "La cantidad mínima es 1.",
            "max_value": "La cantidad máxima es 100."
        }
    )



class RegistrarPagoForm(forms.Form):

    METODOS = [
        ("efectivo", "Efectivo"),
        ("tarjeta", "Tarjeta"),
    ]

    metodo = forms.ChoiceField(
        choices=METODOS,
        label="Método de pago"
    )

    importe = forms.DecimalField(
        min_value=Decimal("0.01"),
        max_digits=10,
        decimal_places=2,
        label="Importe recibido"
    )




class MovimientoInventarioForm(forms.Form):

    TIPOS = [
        ("entrada", "Entrada de ingredientes"),
        ("merma", "Merma o desperdicio"),
        ("ajuste_entrada", "Ajuste positivo"),
        ("ajuste_salida", "Ajuste negativo"),
    ]

    ingrediente = forms.ModelChoiceField(
        queryset=Ingrediente.objects.all().order_by("nombre"),
        label="Ingrediente",
        empty_label="Selecciona un ingrediente"
    )

    tipo = forms.ChoiceField(
        choices=TIPOS,
        label="Tipo de movimiento"
    )

    cantidad = forms.DecimalField(
        min_value=Decimal("0.01"),
        max_digits=10,
        decimal_places=2,
        label="Cantidad"
    )

    motivo = forms.CharField(
        max_length=250,
        label="Motivo",
        widget=forms.Textarea(
            attrs={"rows": 3}
        )
    )




class AvisoFaltanteForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["ingrediente"].empty_label = "Selecciona un ingrediente"

    class Meta:
        model = AvisoFaltante

        fields = [
            "ingrediente",
            "cantidad_estimada",
            "observacion"
        ]

        labels = {
            "ingrediente": "Ingrediente",
            "cantidad_estimada": "Cantidad faltante estimada",
            "observacion": "Observación"
        }

        widgets = {
            "observacion": forms.Textarea(
                attrs={"rows": 3}
            )
        }


class ProductoForm(forms.ModelForm):

    categoria = forms.ChoiceField(
        choices=[
            ("Platillo", "Platillo"),
            ("Bebida", "Bebida")
        ],
        label="Categoría"
    )

    precio = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
        label="Precio",
        widget=forms.NumberInput(
            attrs={
                "min": "0.01",
                "step": "0.01"
            }
        )
    )

    class Meta:
        model = Producto

        fields = [
            "nombre",
            "categoria",
            "descripcion",
            "precio",
            "disponible"
        ]

        labels = {
            "nombre": "Nombre del producto",
            "descripcion": "Descripción",
            "disponible": "Producto disponible"
        }

        widgets = {
            "descripcion": forms.Textarea(
                attrs={"rows": 3}
            )
        }




class RecetaForm(forms.ModelForm):

    cantidad = forms.DecimalField(
        min_value=Decimal("0.01"),
        max_digits=10,
        decimal_places=2,
        label="Cantidad por porción",
        widget=forms.NumberInput(
            attrs={
                "min": "0.01",
                "step": "0.01"
            }
        )
    )

    class Meta:
        model = Receta

        fields = [
            "ingrediente",
            "cantidad"
        ]

        labels = {
            "ingrediente": "Ingrediente"
        }




class EditarRecetaForm(forms.ModelForm):

    cantidad = forms.DecimalField(
        min_value=Decimal("0.01"),
        max_digits=10,
        decimal_places=2,
        label="Cantidad por porción",
        widget=forms.NumberInput(
            attrs={
                "min": "0.01",
                "step": "0.01"
            }
        )
    )

    class Meta:
        model = Receta
        fields = ["cantidad"]




ROLES_EMPLEADO = [
    ("Administrador", "Administrador"),
    ("Mesero", "Mesero"),
    ("Cocina", "Cocina"),
    ("Caja", "Caja"),
]


class CrearEmpleadoForm(UserCreationForm):

    rol = forms.ChoiceField(
        choices=ROLES_EMPLEADO,
        label="Puesto del empleado"
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email"
        ]


class EditarEmpleadoForm(forms.ModelForm):

    rol = forms.ChoiceField(
        choices=ROLES_EMPLEADO,
        label="Puesto del empleado"
    )

    class Meta:
        model = User

        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "is_active"
        ]

        labels = {
            "username": "Nombre de usuario",
            "first_name": "Nombre",
            "last_name": "Apellido",
            "email": "Correo electrónico",
            "is_active": "Cuenta activa"
        }
