from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from .models import Empleado


def portada_privada(request):
    return render(request, "personal/portada_privada.html")


def tarjeta_digital(request, slug):
    empleado = get_object_or_404(Empleado, slug=slug)
    return render(request, "personal/vcard_digital.html", {"empleado": empleado})


def descargar_vcf(request, slug):
    empleado = get_object_or_404(Empleado, slug=slug, activo=True)
    telefono_limpio = empleado.telefono.replace(" ", "").replace("-", "")

    vcf_content = "\n".join([
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"N:{empleado.apellidos};{empleado.nombres};;;",
        f"FN:{empleado.nombres} {empleado.apellidos}",
        "ORG:JK Energy - Soluciones Renovables",
        f"TITLE:{empleado.cargo}",
        f"TEL;TYPE=CELL,VOICE:{telefono_limpio}",
        f"EMAIL;TYPE=PREF,INTERNET:{empleado.correo}",
        f"ADR;TYPE=WORK:;;{empleado.sede};;;;",
        f"URL:{empleado.url_oficial}",
        f"NOTE:DPI {empleado.dpi} - Personal Verificado JK Energy",
        "END:VCARD",
    ])

    response = HttpResponse(vcf_content, content_type="text/vcard; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{empleado.slug}.vcf"'
    return response
