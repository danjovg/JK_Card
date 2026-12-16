import csv
from datetime import date, timedelta
from functools import wraps
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.db.models import F, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .forms import EmpleadoForm
from django.http import Http404
from .models import CredencialRevocada, Empleado


def es_rrhh(user):
    return user.is_authenticated and (
        user.is_superuser or user.groups.filter(name="Recursos Humanos").exists()
    )


def solo_rrhh(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not es_rrhh(request.user):
            return redirect("rrhh_login")
        return view_func(request, *args, **kwargs)
    return _wrapped


# ================= VISTAS PÚBLICAS DE VALIDACIÓN =================

def portada_privada(request):
    return render(request, "personal/portada_privada.html")


@never_cache
def tarjeta_digital(request, token):
    empleado = Empleado.objects.filter(codigo_validacion=token).first()

    if empleado is None:
        # Si el token pertenece a un carnet robado/extraviado, registrar intento y bloquear
        revocada = CredencialRevocada.objects.filter(codigo_anterior=token).first()
        if revocada:
            CredencialRevocada.objects.filter(pk=revocada.pk).update(
                intentos_escaneo=F("intentos_escaneo") + 1
            )
            return render(request, "personal/credencial_inactiva.html")
        raise Http404("Credencial no encontrada")

    Empleado.objects.filter(pk=empleado.pk).update(
        total_escaneos=F("total_escaneos") + 1,
        ultimo_escaneo=timezone.now(),
    )
    if not empleado.esta_vigente:
        return render(request, "personal/credencial_inactiva.html")
    return render(request, "personal/vcard_digital.html", {"empleado": empleado})


def descargar_vcf(request, token):
    empleado = get_object_or_404(Empleado, codigo_validacion=token)
    if not empleado.esta_vigente:
        return HttpResponse("Credencial no vigente", status=403)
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
        f"NOTE:DPI {empleado.dpi} - ID {empleado.codigo_empleado} - Personal Verificado JK Energy",
        "END:VCARD",
    ])

    response = HttpResponse(vcf_content, content_type="text/vcard; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{empleado.slug}.vcf"'
    return response


# ================= PORTAL PRIVADO DE RECURSOS HUMANOS =================

def rrhh_login(request):
    if es_rrhh(request.user):
        return redirect("rrhh_dashboard")

    error = None
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None and es_rrhh(user):
            login(request, user)
            return redirect("rrhh_dashboard")
        error = "Credenciales incorrectas o usuario sin permiso de Recursos Humanos."

    return render(request, "personal/rrhh_login.html", {"error": error})


def rrhh_logout(request):
    logout(request)
    return redirect("rrhh_login")


@solo_rrhh
def rrhh_dashboard(request):
    q = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "")
    hoy = timezone.localdate()
    limite_alerta = hoy + timedelta(days=30)

    empleados = Empleado.objects.all()
    if q:
        empleados = empleados.filter(
            Q(nombres__icontains=q)
            | Q(apellidos__icontains=q)
            | Q(dpi__icontains=q)
            | Q(codigo_empleado__icontains=q)
            | Q(cargo__icontains=q)
        )
    if estado == "activos":
        empleados = empleados.filter(activo=True, fecha_vencimiento__gte=hoy)
    elif estado == "inactivos":
        empleados = empleados.filter(Q(activo=False) | Q(fecha_vencimiento__lt=hoy))
    elif estado == "por_vencer":
        empleados = empleados.filter(activo=True, fecha_vencimiento__lte=limite_alerta)

    context = {
        "empleados": empleados,
        "q": q,
        "estado": estado,
        "total_empleados": Empleado.objects.count(),
        "total_activos": Empleado.objects.filter(activo=True, fecha_vencimiento__gte=hoy).count(),
        "total_por_vencer": Empleado.objects.filter(activo=True, fecha_vencimiento__lte=limite_alerta).count(),
        "total_inactivos": Empleado.objects.filter(Q(activo=False) | Q(fecha_vencimiento__lt=hoy)).count(),
        "anio_siguiente": hoy.year + 1,
    }
    return render(request, "personal/rrhh_dashboard.html", context)


@solo_rrhh
def rrhh_crear_empleado(request):
    if request.method == "POST":
        form = EmpleadoForm(request.POST, request.FILES)
        if form.is_valid():
            emp = form.save(commit=False)
            emp.actualizado_por = request.user
            emp.save()
            messages.success(request, f"Credencial emitida correctamente para {emp.nombre_completo}.")
            return redirect("rrhh_dashboard")
    else:
        form = EmpleadoForm()
    return render(request, "personal/rrhh_form.html", {"form": form, "titulo": "Emitir Nueva Credencial"})


@solo_rrhh
def rrhh_editar_empleado(request, slug):
    empleado = get_object_or_404(Empleado, slug=slug)
    if request.method == "POST":
        form = EmpleadoForm(request.POST, request.FILES, instance=empleado)
        if form.is_valid():
            emp = form.save(commit=False)
            emp.actualizado_por = request.user
            emp.save()
            messages.success(request, f"Datos actualizados para {emp.nombre_completo}.")
            return redirect("rrhh_dashboard")
    else:
        form = EmpleadoForm(instance=empleado)
    return render(
        request,
        "personal/rrhh_form.html",
        {"form": form, "empleado": empleado, "titulo": f"Editar: {empleado.nombre_completo}"},
    )


@solo_rrhh
@require_POST
def rrhh_toggle_activo(request, slug):
    empleado = get_object_or_404(Empleado, slug=slug)
    empleado.activo = not empleado.activo
    empleado.actualizado_por = request.user
    empleado.save()
    estado_txt = "ACTIVADA" if empleado.activo else "DESACTIVADA"
    messages.success(request, f"Credencial de {empleado.nombre_completo} marcada como {estado_txt}.")
    return redirect("rrhh_dashboard")


@solo_rrhh
@require_POST
def rrhh_renovar_credencial(request, slug):
    empleado = get_object_or_404(Empleado, slug=slug)
    hoy = timezone.localdate()
    nuevo_anio = hoy.year + 1 if empleado.fecha_vencimiento.year >= hoy.year else hoy.year
    empleado.fecha_vencimiento = date(nuevo_anio, 12, 31)
    empleado.activo = True
    empleado.actualizado_por = request.user
    empleado.save()
    messages.success(request, f"Credencial de {empleado.nombre_completo} renovada hasta el 31/12/{nuevo_anio}.")
    return redirect("rrhh_dashboard")


@solo_rrhh
@require_POST
def rrhh_renovar_todos(request):
    hoy = timezone.localdate()
    nuevo_anio = hoy.year + 1
    nueva_fecha = date(nuevo_anio, 12, 31)
    cantidad = Empleado.objects.filter(activo=True).update(
        fecha_vencimiento=nueva_fecha,
        actualizado_por=request.user,
    )
    messages.success(request, f"Se renovaron {cantidad} credenciales activas hasta el 31/12/{nuevo_anio}.")
    return redirect("rrhh_dashboard")


@solo_rrhh
def rrhh_exportar_csv(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="personal_jkenergy.csv"'
    response.write("\ufeff")  # BOM para que Excel abra tildes correctamente

    writer = csv.writer(response)
    writer.writerow([
        "Código", "Nombres", "Apellidos", "Cargo", "Departamento", "DPI",
        "Sede", "Teléfono", "Correo", "Tipo Sangre", "Estado", "Vence",
        "Escaneos", "URL Oficial"
    ])
    for e in Empleado.objects.all():
        writer.writerow([
            e.codigo_empleado, e.nombres, e.apellidos, e.cargo, e.departamento, e.dpi,
            e.sede, e.telefono, e.correo, e.tipo_sangre,
            "Vigente" if e.esta_vigente else "Inactiva/Vencida",
            e.fecha_vencimiento.strftime("%d/%m/%Y"),
            e.total_escaneos, e.url_oficial
        ])
    return response


@solo_rrhh
def descargar_carnet_png(request, slug, cara):
    empleado = get_object_or_404(Empleado, slug=slug)
    cara_valida = "reverso" if cara == "reverso" else "anverso"
    buffer_png = empleado.generar_carnet_impresion_png(cara=cara_valida)

    response = HttpResponse(buffer_png.getvalue(), content_type="image/png")
    response["Content-Disposition"] = f'attachment; filename="carnet_{empleado.slug}_{cara_valida}.png"'
    return response


@solo_rrhh
@require_POST
def rrhh_reemitir_credencial(request, slug):
    empleado = get_object_or_404(Empleado, slug=slug)
    empleado.reemitir_credencial(usuario=request.user, motivo="Extravío / Robo")
    messages.success(
        request,
        f"Carnet anterior de {empleado.nombre_completo} REVOCADO permanentemente. Ya puedes copiar el nuevo enlace NFC y descargar el nuevo Reverso+QR."
    )
    return redirect("rrhh_dashboard")
