import uuid
import qrcode
from io import BytesIO
from django.conf import settings
from django.core.files import File
from django.db import models
from django.utils.text import slugify


class Empleado(models.Model):
    codigo_validacion = models.UUIDField(
        default=uuid.uuid4, editable=False, unique=True
    )
    slug = models.SlugField(max_length=150, unique=True, blank=True)
    activo = models.BooleanField(
        default=True,
        help_text="Si se desactiva, el QR mostrará que el colaborador ya no labora en la empresa."
    )

    nombres = models.CharField(max_length=100, verbose_name="Nombres")
    apellidos = models.CharField(max_length=100, verbose_name="Apellidos")
    cargo = models.CharField(max_length=120, verbose_name="Cargo / Puesto")
    dpi = models.CharField(max_length=20, verbose_name="DPI (ej. 2755 38427 1901)")
    sede = models.CharField(
        max_length=100, default="Chiquimula, Guatemala", verbose_name="Sede / Ubicación"
    )
    foto = models.ImageField(upload_to="personal/fotos/", verbose_name="Fotografía")

    telefono = models.CharField(max_length=25, verbose_name="Teléfono / WhatsApp")
    correo = models.EmailField(verbose_name="Correo Corporativo")
    tipo_sangre = models.CharField(max_length=10, blank=True, verbose_name="Tipo de Sangre")
    contacto_emergencia = models.CharField(
        max_length=150, blank=True, verbose_name="Contacto de Emergencia"
    )

    qr_code = models.ImageField(upload_to="personal/qrs/", blank=True, editable=False)

    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Colaborador"
        verbose_name_plural = "Personal JK Energy"
        ordering = ["nombres", "apellidos"]

    def __str__(self):
        return f"{self.nombres} {self.apellidos} - {self.cargo}"

    @property
    def nombre_completo(self):
        return f"{self.nombres} {self.apellidos}".upper()

    @property
    def url_oficial(self):
        return f"{settings.SITE_URL}/validar/{self.slug}/"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(f"{self.nombres}-{self.apellidos}")
            slug_unico = base_slug
            contador = 1
            while Empleado.objects.filter(slug=slug_unico).exclude(pk=self.pk).exists():
                slug_unico = f"{base_slug}-{contador}"
                contador += 1
            self.slug = slug_unico

        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=2,
        )
        qr.add_data(self.url_oficial)
        qr.make(fit=True)

        img_qr = qr.make_image(fill_color="#00529B", back_color="white")
        buffer = BytesIO()
        img_qr.save(buffer, format="PNG")
        filename = f"qr_{self.slug}.png"
        self.qr_code.save(filename, File(buffer), save=False)

        super().save(*args, **kwargs)
