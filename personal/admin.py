from django.contrib import admin
from django.utils.html import format_html
from .models import Empleado


@admin.register(Empleado)
class EmpleadoAdmin(admin.ModelAdmin):
    list_display = (
        "miniatura_foto",
        "codigo_empleado",
        "nombre_completo",
        "cargo",
        "activo",
        "acciones_rapidas",
        "descargas_imprenta",
    )
    list_filter = ("activo", "sede", "departamento")
    search_fields = ("codigo_empleado", "nombres", "apellidos", "dpi", "cargo")
    list_editable = ("activo",)
    readonly_fields = ("codigo_validacion", "slug", "qr_code", "url_oficial")

    fieldsets = (
        ("Identificación Corporativa (Anverso)", {
            "fields": (
                "codigo_empleado",
                "nombres",
                "apellidos",
                "cargo",
                "departamento",
                "dpi",
                "sede",
                "vigencia",
                "foto",
                "activo",
            )
        }),
        ("Datos de Contacto, Emergencia y Seguridad (Reverso / VCard)", {
            "fields": (
                "telefono",
                "correo",
                "tipo_sangre",
                "contacto_emergencia",
                "certificaciones",
            )
        }),
        ("Validación Digital NFC / QR", {
            "fields": ("url_oficial", "codigo_validacion", "qr_code")
        }),
    )

    def miniatura_foto(self, obj):
        if obj.foto:
            return format_html(
                '<img src="{}" style="width:45px;height:45px;border-radius:8px;object-fit:cover;" />',
                obj.foto.url,
            )
        return "-"
    miniatura_foto.short_description = "Foto"

    def acciones_rapidas(self, obj):
        return format_html(
            '<a href="/validar/{}/" target="_blank" style="display:inline-block;padding:4px 8px;background:#00A859;color:#fff;border-radius:6px;text-decoration:none;font-weight:600;font-size:11px;margin-right:4px;">Ver VCard ↗</a>'
            '<button type="button" onclick="navigator.clipboard.writeText(\'{}\');this.innerText=\'¡Copiado!\';setTimeout(()=>this.innerText=\'Copiar URL NFC\',1500);" '
            'style="padding:4px 8px;background:#00529B;color:#fff;border:none;border-radius:6px;cursor:pointer;font-weight:600;font-size:11px;">Copiar URL NFC</button>',
            obj.codigo_validacion,
            obj.url_oficial,
        )
    acciones_rapidas.short_description = "Digital / NFC"

    def descargas_imprenta(self, obj):
        return format_html(
            '<a href="/imprimir/{}/anverso/" style="display:inline-block;padding:4px 8px;background:#2d3748;color:#fff;border-radius:6px;text-decoration:none;font-size:11px;margin-right:4px;">⬇ PNG Frente</a>'
            '<a href="/imprimir/{}/reverso/" style="display:inline-block;padding:4px 8px;background:#4a5568;color:#fff;border-radius:6px;text-decoration:none;font-size:11px;">⬇ PNG Reverso+QR</a>',
            obj.slug,
            obj.slug,
        )
    descargas_imprenta.short_description = "Imprenta (300 DPI)"
