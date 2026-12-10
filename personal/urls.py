from django.urls import path
from . import views

urlpatterns = [
    path("", views.portada_privada, name="portada_privada"),
    path("validar/<slug:slug>/", views.tarjeta_digital, name="tarjeta_digital"),
    path("validar/<slug:slug>/contacto.vcf", views.descargar_vcf, name="descargar_vcf"),
]
