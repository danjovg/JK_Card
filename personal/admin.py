from django.contrib import admin
from django.utils.html import format_html
from .models import Empleado


@admin.register(Empleado)
class EmpleadoAdmin(admin.ModelAdmin):
    list_display = (
        "miniatura_foto",
        "nombre_completo",
        "cargo",
        "dpi",
        "activo",
        "ver_tarjeta",
        "miniatura_qr",
    )
    list_filter = ("activo", "sede")
    search_fields = ("nombres", "apellidos", "dpi", "cargo")
    list_editable = ("activo",)
    readonly_fields = ("codigo_validacion", "slug", "qr_code", "url_oficial")

    fieldsets = (
        ("Información del Gafete (Anverso)", {
            "fields": ("nombres", "apellidos", "cargo", "dpi", "sede", "foto", "activo")
        }),
        ("Datos de Contacto y VCard (Reverso)", {
            "fields": ("telefono", "correo", "tipo_sangre", "contacto_emergencia")
        }),
        ("Validación Digital Automática", {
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

    def miniatura_qr(self, obj):
        if obj.qr_code:
            return format_html('<img src="{}" style="width:45px;height:45px;" />', obj.qr_code.url)
        return "-"
    miniatura_qr.short_description = "QR Oficial"

    def ver_tarjeta(self, obj):
        return format_html(
            '<a href="/validar/{}/" target="_blank" style="font-weight:bold;color:#00A859;">Abrir VCard ↗</a>',
            obj.slug,
        )
    ver_tarjeta.short_description = "Vista Pública"
