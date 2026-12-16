from django.contrib.auth.models import User
from datetime import date
from django.utils import timezone
import os
import uuid
import qrcode
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageOps
from django.conf import settings
from django.core.files import File
from django.db import models
from django.utils.text import slugify


def fin_de_anio_actual():
    return date(timezone.localdate().year, 12, 31)


class Empleado(models.Model):
    codigo_validacion = models.UUIDField(
        default=uuid.uuid4, editable=False, unique=True
    )
    codigo_empleado = models.CharField(
        max_length=20, unique=True, blank=True, null=True, verbose_name="Código Interno (ej. JKE-001)"
    )
    slug = models.SlugField(max_length=150, unique=True, blank=True)
    activo = models.BooleanField(
        default=True,
        help_text="Si se desactiva, el NFC/QR mostrará que el colaborador ya no labora en la empresa."
    )

    # Datos visibles en el gafete (Anverso)
    nombres = models.CharField(max_length=100, verbose_name="Nombres")
    apellidos = models.CharField(max_length=100, verbose_name="Apellidos")
    cargo = models.CharField(max_length=120, verbose_name="Cargo / Puesto")
    departamento = models.CharField(
        max_length=100, blank=True, verbose_name="Departamento / Área"
    )
    dpi = models.CharField(max_length=20, verbose_name="DPI (ej. 2755 38427 1901)")
    sede = models.CharField(
        max_length=100, default="Chiquimula, Guatemala", verbose_name="Sede / Ubicación"
    )
    vigencia = models.CharField(
        max_length=30, default="2026 - 2027", blank=True, verbose_name="Nota de Vigencia (Opcional)"
    )
    fecha_vencimiento = models.DateField(
        default=fin_de_anio_actual, verbose_name="Vence el (31 de Dic.)"
    )
    fecha_ingreso = models.DateField(
        null=True, blank=True, verbose_name="Fecha de Ingreso"
    )
    MOTIVOS_BAJA = [
        ("", "Ninguno (Personal Activo)"),
        ("RENUNCIA", "Renuncia"),
        ("DESPIDO", "Despido"),
        ("EXTRAVIO", "Extravío / Robo de Carnet"),
        ("LICENCIA", "Licencia / Suspensión Temporal"),
    ]
    motivo_baja = models.CharField(
        max_length=20, choices=MOTIVOS_BAJA, blank=True, default="", verbose_name="Motivo de Baja / Estado Interno"
    )
    total_escaneos = models.PositiveIntegerField(default=0, editable=False)
    ultimo_escaneo = models.DateTimeField(null=True, blank=True, editable=False)
    actualizado_por = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, editable=False
    )
    foto = models.ImageField(upload_to="personal/fotos/", verbose_name="Fotografía")

    # Datos de contacto, seguridad y emergencia (Reverso / VCard)
    telefono = models.CharField(max_length=25, verbose_name="Teléfono / WhatsApp")
    correo = models.EmailField(verbose_name="Correo Corporativo")
    tipo_sangre = models.CharField(max_length=10, blank=True, verbose_name="Tipo de Sangre")
    contacto_emergencia = models.CharField(
        max_length=150, blank=True, verbose_name="Contacto de Emergencia (Nombre y Tel.)"
    )
    certificaciones = models.CharField(
        max_length=150, blank=True, verbose_name="Certificaciones / Seguridad (Opcional)"
    )

    qr_code = models.ImageField(upload_to="personal/qrs/", blank=True, editable=False)

    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Colaborador"
        verbose_name_plural = "Personal JK Energy"
        ordering = ["codigo_empleado", "nombres"]

    def __str__(self):
        prefijo = f"[{self.codigo_empleado}] " if self.codigo_empleado else ""
        return f"{prefijo}{self.nombres} {self.apellidos} - {self.cargo}"

    @property
    def nombre_completo(self):
        return f"{self.nombres} {self.apellidos}".upper()

    @property
    def esta_vigente(self):
        return self.activo and timezone.localdate() <= self.fecha_vencimiento

    @property
    def url_oficial(self):
        return f"{settings.SITE_URL}/validar/{self.codigo_validacion}/"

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
        filename = f"qr_{self.slug}_{str(self.codigo_validacion)[:8]}.png"
        self.qr_code.save(filename, File(buffer), save=False)

        super().save(*args, **kwargs)


    def reemitir_credencial(self, usuario=None, motivo="Extravío / Robo"):
        """Revoca el token actual (bloqueando el QR/NFC anterior) y genera uno nuevo."""
        CredencialRevocada.objects.create(
            empleado=self,
            codigo_anterior=self.codigo_validacion,
            motivo=motivo,
            revocado_por=usuario,
        )
        self.codigo_validacion = uuid.uuid4()
        self.activo = True
        self.motivo_baja = ""
        if usuario:
            self.actualizado_por = usuario
        self.save()
        return self.url_oficial

    def _cargar_fuente(self, size, peso="regular"):
        mapa = {
            "regular": "Montserrat-Regular.ttf",
            "semibold": "Montserrat-SemiBold.ttf",
            "bold": "Montserrat-Bold.ttf",
            "extrabold": "Montserrat-ExtraBold.ttf",
            "bold_italic": "Montserrat-BoldItalic.ttf",
        }
        archivo = mapa.get(peso, "Montserrat-Regular.ttf")
        ruta_local = os.path.join(settings.BASE_DIR, "static", "fonts", archivo)
        if os.path.exists(ruta_local):
            return ImageFont.truetype(ruta_local, size)

        # Respaldo del sistema si faltara el archivo
        for ruta in [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]:
            if os.path.exists(ruta):
                return ImageFont.truetype(ruta, size)
        return ImageFont.load_default()

    def _crear_fondo_corporativo(self, W, H, con_marca_agua=True):
        """Crea un fondo limpio con degradado sutil y marca de agua del logo al 6%."""
        canvas = Image.new("RGB", (W, H), "#FFFFFF")
        draw = ImageDraw.Draw(canvas)

        # Degradado vertical muy sutil (#FFFFFF arriba -> #F1F6FB abajo)
        for y in range(H):
            ratio = y / H
            r = int(255 - (255 - 241) * ratio)
            g = int(255 - (255 - 246) * ratio)
            b = int(255 - (255 - 251) * ratio)
            draw.line([(0, y), (W, y)], fill=(r, g, b))

        if con_marca_agua:
            logo_path = os.path.join(settings.BASE_DIR, "static", "img", "logo_jk.png")
            if os.path.exists(logo_path):
                marca = Image.open(logo_path).convert("RGBA")
                marca.thumbnail((680, 680), Image.Resampling.LANCZOS)
                # Reducir opacidad al 6%
                r, g, b, a = marca.split()
                a = a.point(lambda p: int(p * 0.06))
                marca = Image.merge("RGBA", (r, g, b, a))

                overlay = Image.new("RGBA", (W, H), (255, 255, 255, 0))
                overlay.paste(marca, (W - marca.width + 130, H - marca.height - 60), marca)
                canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")

        return canvas

    def _dibujar_bandera_gt(self, canvas, x, y, w=34, h=22):
        """Dibuja la bandera de Guatemala."""
        draw = ImageDraw.Draw(canvas)
        tercio = w // 3
        celeste = "#4997D0"
        draw.rectangle([x - 2, y - 2, x + w + 2, y + h + 2], fill="#FFFFFF")
        draw.rectangle([x, y, x + tercio, y + h], fill=celeste)
        draw.rectangle([x + tercio, y, x + tercio * 2, y + h], fill="#FFFFFF")
        draw.rectangle([x + tercio * 2, y, x + w, y + h], fill=celeste)
        cx, cy = x + w // 2, y + h // 2
        draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill="#00A859")

    def generar_carnet_impresion_png(self, cara="anverso"):
        """Genera imagen PNG en tamaño CR80 (638x1011 px) a 300 DPI lista para imprenta."""
        W, H = 638, 1011
        AZUL = "#00529B"
        VERDE = "#00A859"
        BLANCO = "#FFFFFF"
        TEXTO_OSCURO = "#1A202C"
        TEXTO_GRIS = "#4A5568"

        canvas = self._crear_fondo_corporativo(W, H, con_marca_agua=True)
        draw = ImageDraw.Draw(canvas)

        if cara == "anverso":
            # Zona blanca superior limpia para el logo
            draw.rectangle([0, 0, W, 205], fill=BLANCO)

            logo_path = os.path.join(settings.BASE_DIR, "static", "img", "logo_jk.png")
            if os.path.exists(logo_path):
                logo = Image.open(logo_path).convert("RGBA")
                logo.thumbnail((400, 138), Image.Resampling.LANCZOS)
                canvas.paste(logo, ((W - logo.width) // 2, 34), logo)

            # Franja geométrica corporativa
            draw.rectangle([0, 205, W, 221], fill=VERDE)
            draw.polygon([(0, 221), (W, 221), (W, 412), (W // 2, 495), (0, 412)], fill=AZUL)
            draw.polygon([(0, 412), (W // 2, 495), (W, 412), (W, 428), (W // 2, 511), (0, 428)], fill=VERDE)

            # Fotografía con sombra suave y marco verde redondeado
            if self.foto and os.path.exists(self.foto.path):
                foto_w, foto_h = 285, 325
                fx, fy = (W - foto_w) // 2, 208

                # Sombra sutil debajo del marco
                draw.rounded_rectangle(
                    [fx - 6, fy - 2, fx + foto_w + 14, fy + foto_h + 16],
                    radius=44,
                    fill="#D5E2EE"
                )
                # Marco exterior verde
                draw.rounded_rectangle(
                    [fx - 10, fy - 10, fx + foto_w + 10, fy + foto_h + 10],
                    radius=42,
                    fill=VERDE
                )

                foto = Image.open(self.foto.path).convert("RGB")
                foto = ImageOps.fit(foto, (foto_w, foto_h), Image.Resampling.LANCZOS)

                mask = Image.new("L", (foto_w, foto_h), 0)
                mask_draw = ImageDraw.Draw(mask)
                mask_draw.rounded_rectangle([0, 0, foto_w, foto_h], radius=34, fill=255)
                canvas.paste(foto, (fx, fy), mask)

            # Tipografía Montserrat
            f_nombre = self._cargar_fuente(34, "extrabold")
            f_cargo = self._cargar_fuente(21, "bold_italic")
            f_dpi = self._cargar_fuente(24, "bold")
            f_meta = self._cargar_fuente(17, "semibold")
            f_sede = self._cargar_fuente(22, "semibold")

            palabras = self.nombre_completo.split()
            if len(palabras) >= 3:
                linea1 = " ".join(palabras[:2])
                linea2 = " ".join(palabras[2:])
                draw.text((W // 2, 595), linea1, fill=AZUL, font=f_nombre, anchor="mm")
                draw.text((W // 2, 638), linea2, fill=AZUL, font=f_nombre, anchor="mm")
                y_cargo = 688
            else:
                draw.text((W // 2, 616), self.nombre_completo, fill=AZUL, font=f_nombre, anchor="mm")
                y_cargo = 668

            draw.text((W // 2, y_cargo), self.cargo.upper(), fill=VERDE, font=f_cargo, anchor="mm")

            # Línea divisoria sutil
            draw.line([(W // 2 - 90, 725), (W // 2 + 90, 725)], fill="#CBD5E0", width=2)

            draw.text((W // 2, 762), f"DPI: {self.dpi}", fill=TEXTO_OSCURO, font=f_dpi, anchor="mm")

            # Píldora limpia para ID y Vigencia
            if self.codigo_empleado:
                texto_meta = f"ID: {self.codigo_empleado}  •  VIGENCIA: VALIDAR EN DIGITAL"
            else:
                texto_meta = "VIGENCIA SUJETA A VALIDACIÓN DIGITAL"
            draw.rounded_rectangle([65, 804, W - 65, 846], radius=21, fill="#E6F0FA", outline="#C3DAEE", width=2)
            draw.text((W // 2, 825), texto_meta, fill=AZUL, font=f_meta, anchor="mm")

            # Barra inferior con Sede + Bandera de Guatemala
            draw.rectangle([0, 915, W, 931], fill=VERDE)
            draw.rectangle([0, 931, W, H], fill=AZUL)

            bbox_sede = draw.textbbox((0, 0), self.sede, font=f_sede)
            ancho_sede = bbox_sede[2] - bbox_sede[0]
            flag_w = 34
            gap = 12
            total_w = ancho_sede + gap + flag_w
            start_x = (W - total_w) // 2

            draw.text((start_x, 970), self.sede, fill=BLANCO, font=f_sede, anchor="lm")
            if "guatemala" in self.sede.lower():
                self._dibujar_bandera_gt(canvas, start_x + ancho_sede + gap, 959, w=flag_w, h=22)

        else:
            # ================= REVERSO CORPORATIVO PARA IMPRENTA =================
            # Línea de acento superior
            draw.rectangle([0, 0, W, 14], fill=AZUL)
            draw.rectangle([0, 14, W, 20], fill=VERDE)

            f_titulo = self._cargar_fuente(24, "extrabold")
            f_texto = self._cargar_fuente(16, "semibold")
            f_bold = self._cargar_fuente(18, "bold")
            f_small = self._cargar_fuente(15, "bold")

            # 1. Título y Disposiciones Generales
            draw.text((W // 2, 72), "DISPOSICIONES GENERALES", fill=AZUL, font=f_titulo, anchor="mm")

            disposiciones = [
                "USO EXCLUSIVO PARA IDENTIFICACIÓN DEL PORTADOR.",
                "ESTE DOCUMENTO ES PROPIEDAD DE LA ENTIDAD QUE",
                "LO EMITE, ES PERSONAL E INTRANSFERIBLE."
            ]
            y_disp = 122
            for linea in disposiciones:
                draw.text((W // 2, y_disp), linea, fill=TEXTO_GRIS, font=f_texto, anchor="mm")
                y_disp += 26

            # 2. QR Oficial en tarjeta blanca con borde verde
            if self.qr_code and os.path.exists(self.qr_code.path):
                qr_size = 240
                qx, qy = (W - qr_size) // 2, 235
                draw.rounded_rectangle(
                    [qx - 18, qy - 18, qx + qr_size + 18, qy + qr_size + 18],
                    radius=26,
                    fill=BLANCO,
                    outline=VERDE,
                    width=5
                )
                qr_img = Image.open(self.qr_code.path).convert("RGB").resize((qr_size, qr_size), Image.Resampling.LANCZOS)
                canvas.paste(qr_img, (qx, qy))

            draw.text((W // 2, 522), "ESCANEA EL QR O ACERCA EL CARNET NFC", fill=VERDE, font=f_small, anchor="mm")
            draw.text((W // 2, 546), "PARA VALIDACIÓN Y CONTACTO OFICIAL", fill=AZUL, font=f_small, anchor="mm")

            # 3. Párrafo de autoridades
            autoridades = [
                "SE SOLICITA A LAS AUTORIDADES CIVILES Y MILITARES",
                "GUARDAR LA CONSIDERACIÓN CORRESPONDIENTE",
                "AL PORTADOR DE ESTA IDENTIFICACIÓN."
            ]
            y_aut = 610
            for linea in autoridades:
                draw.text((W // 2, y_aut), linea, fill=TEXTO_GRIS, font=f_texto, anchor="mm")
                y_aut += 26

            # 4. Caja limpia para datos médicos / emergencia
            if self.tipo_sangre or self.contacto_emergencia:
                draw.rounded_rectangle([85, 725, W - 85, 825], radius=18, fill=BLANCO, outline="#CBD5E0", width=2)
                if self.tipo_sangre and self.contacto_emergencia:
                    draw.text((W // 2, 756), f"TIPO DE SANGRE: {self.tipo_sangre.upper()}", fill="#C53030", font=f_bold, anchor="mm")
                    draw.text((W // 2, 792), f"EMERGENCIA: {self.contacto_emergencia}", fill=TEXTO_OSCURO, font=f_small, anchor="mm")
                elif self.tipo_sangre:
                    draw.text((W // 2, 775), f"TIPO DE SANGRE: {self.tipo_sangre.upper()}", fill="#C53030", font=f_bold, anchor="mm")
                else:
                    draw.text((W // 2, 775), f"EMERGENCIA: {self.contacto_emergencia}", fill=TEXTO_OSCURO, font=f_small, anchor="mm")

            # 5. Franja geométrica inferior
            draw.polygon([(0, 930), (310, 930), (260, H), (0, H)], fill=VERDE)
            draw.polygon([(325, 930), (W, 930), (W, H), (275, H)], fill=AZUL)

        out = BytesIO()
        canvas.save(out, format="PNG", dpi=(300, 300))
        out.seek(0)
        return out


class CredencialRevocada(models.Model):
    empleado = models.ForeignKey(Empleado, on_delete=models.CASCADE, related_name="revocaciones")
    codigo_anterior = models.UUIDField(unique=True, db_index=True)
    motivo = models.CharField(max_length=100, default="Extravío / Robo")
    revocado_por = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    fecha_revocacion = models.DateTimeField(auto_now_add=True)
    intentos_escaneo = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Credencial Revocada"
        verbose_name_plural = "Credenciales Revocadas (Robo/Extravío)"

    def __str__(self):
        return f"Revocada: {self.empleado.nombre_completo} ({self.fecha_revocacion:%d/%m/%Y})"
