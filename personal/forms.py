from django import forms
from .models import Empleado


class EmpleadoForm(forms.ModelForm):
    class Meta:
        model = Empleado
        fields = [
            "codigo_empleado",
            "nombres",
            "apellidos",
            "cargo",
            "departamento",
            "dpi",
            "sede",
            "fecha_ingreso",
            "fecha_vencimiento",
            "foto",
            "telefono",
            "correo",
            "tipo_sangre",
            "contacto_emergencia",
            "certificaciones",
            "motivo_baja",
            "activo",
        ]
        widgets = {
            "codigo_empleado": forms.TextInput(attrs={"placeholder": "Ej. JKE-004", "required": True}),
            "nombres": forms.TextInput(attrs={"placeholder": "Nombres completos"}),
            "apellidos": forms.TextInput(attrs={"placeholder": "Apellidos completos"}),
            "cargo": forms.TextInput(attrs={"placeholder": "Ej. Técnico Instalador Solar"}),
            "departamento": forms.TextInput(attrs={"placeholder": "Ej. Operaciones / TI"}),
            "dpi": forms.TextInput(attrs={"placeholder": "0000 00000 0000"}),
            "sede": forms.TextInput(attrs={"placeholder": "Chiquimula, Guatemala"}),
            "fecha_ingreso": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "fecha_vencimiento": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "foto": forms.FileInput(attrs={"accept": "image/*", "id": "id_foto_input"}),
            "telefono": forms.TextInput(attrs={"placeholder": "+502 0000-0000"}),
            "correo": forms.EmailInput(attrs={"placeholder": "nombre@jkenergy.org"}),
            "tipo_sangre": forms.TextInput(attrs={"placeholder": "Ej. O+"}),
            "contacto_emergencia": forms.TextInput(attrs={"placeholder": "Nombre y teléfono"}),
            "certificaciones": forms.TextInput(attrs={"placeholder": "Ej. Trabajo en Alturas"}),
            "motivo_baja": forms.Select(),
        }
