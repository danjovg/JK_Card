from django.urls import path
from . import views

urlpatterns = [
    path("", views.portada_privada, name="portada_privada"),
    path("validar/<uuid:token>/", views.tarjeta_digital, name="tarjeta_digital"),
    path("validar/<uuid:token>/contacto.vcf", views.descargar_vcf, name="descargar_vcf"),
    path("imprimir/<slug:slug>/<str:cara>/", views.descargar_carnet_png, name="descargar_carnet_png"),

    # Portal exclusivo de Recursos Humanos
    path("rrhh/login/", views.rrhh_login, name="rrhh_login"),
    path("rrhh/salir/", views.rrhh_logout, name="rrhh_logout"),
    path("rrhh/", views.rrhh_dashboard, name="rrhh_dashboard"),
    path("rrhh/nuevo/", views.rrhh_crear_empleado, name="rrhh_crear_empleado"),
    path("rrhh/editar/<slug:slug>/", views.rrhh_editar_empleado, name="rrhh_editar_empleado"),
    path("rrhh/estado/<slug:slug>/", views.rrhh_toggle_activo, name="rrhh_toggle_activo"),
    path("rrhh/renovar/<slug:slug>/", views.rrhh_renovar_credencial, name="rrhh_renovar_credencial"),
    path("rrhh/reemitir/<slug:slug>/", views.rrhh_reemitir_credencial, name="rrhh_reemitir_credencial"),
    path("rrhh/renovar-todos/", views.rrhh_renovar_todos, name="rrhh_renovar_todos"),
    path("rrhh/exportar-csv/", views.rrhh_exportar_csv, name="rrhh_exportar_csv"),
]
