"""Reconocer el texto de escaneos y fotos con ocrmypdf + tesseract."""

import contextlib
import os
import shutil
import subprocess
from functools import cache

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageSequence

from .limites import limites

with contextlib.suppress(ImportError):  # las fotos de un iPhone son .heic
    from pi_heif import register_heif_opener

    register_heif_opener()

# El OCR es lo único que gasta de verdad: como mucho estos núcleos por archivo
NUCLEOS = os.environ.get("NOMINAS_OCR_NUCLEOS", "2")
_ESPERA = 1800  # un escaneo de cientos de páginas
_PUNTOS_POR_PULGADA = 200  # los que se le suponen a una foto
_LADO_MAXIMO = 3600  # una hoja entera a 300 puntos por pulgada: con más, tarda el doble y no se lee mejor
_RUTAS = os.pathsep.join([os.environ.get("PATH", ""), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin"])


class ErrorOCR(Exception):
    """No se ha podido reconocer el texto."""


@cache
def disponible():
    return shutil.which("ocrmypdf", path=_RUTAS) is not None


@cache
def _idiomas():
    """Español e inglés, si están: los pasaportes y los nombres extranjeros salen mejor con los dos."""
    tesseract = shutil.which("tesseract", path=_RUTAS)
    try:
        instalados = subprocess.run(
            [tesseract, "--list-langs"], capture_output=True, text=True, timeout=30
        ).stdout.split()
    except (OSError, TypeError, subprocess.SubprocessError):
        instalados = []
    return "+".join(i for i in ("spa", "eng") if i in instalados) or "eng"


def _ocrmypdf(origen, destino, *opciones):
    # Umbral de giro bajo: endereza también las fotos de móvil hechas de lado
    orden = [
        shutil.which("ocrmypdf", path=_RUTAS), "--quiet", "--jobs", NUCLEOS, "-l", _idiomas(),
        "--rotate-pages", "--rotate-pages-threshold", "3", "--oversample", "300",
        "--output-type", "pdf", "--optimize", "0", *opciones, str(origen), str(destino),
    ]  # fmt: skip
    # Los programas que abren archivos de fuera no reciben las contraseñas de la nube
    entorno = {k: v for k, v in os.environ.items() if not k.startswith("NOMINAS__")} | {"PATH": _RUTAS}
    try:
        r = subprocess.run(orden, capture_output=True, text=True, timeout=_ESPERA, env=entorno)
    except (OSError, subprocess.SubprocessError) as e:
        raise ErrorOCR(str(e)) from e
    if r.returncode != 0 or not destino.exists():
        raise ErrorOCR((r.stderr or "").strip()[-300:] or f"ocrmypdf ha acabado con {r.returncode}")


def pdf_con_texto(origen, destino, con_sellos=False):
    """Copia del PDF con el texto reconocido; el que ya tenía no se toca. «con_sellos»: hay fotos con algo de texto
    encima, que si no se darían por leídas."""
    if con_sellos:
        _ocrmypdf(origen, destino, "--redo-ocr")
        return
    try:
        _ocrmypdf(origen, destino, "--skip-text", "--deskew")
    except ErrorOCR:
        _ocrmypdf(origen, destino, "--skip-text")  # hay páginas que no se dejan enderezar


def foto_a_pdf(origen, destino):
    limpia = destino.with_suffix(".limpia.pdf")
    try:
        with limites(), Image.open(origen) as foto:
            # Un .tif puede traer varias hojas, como un fax. En un .jpg, lo que hay detrás es la miniatura del móvil
            hojas = ImageSequence.Iterator(foto) if foto.format == "TIFF" else [foto]
            primera, *demas = [_sin_sombras(hoja) for hoja in hojas]
        primera.save(limpia, save_all=True, append_images=demas, resolution=_PUNTOS_POR_PULGADA, quality=92)
        _ocrmypdf(limpia, destino)
    except Image.DecompressionBombError as e:
        raise ErrorOCR("la foto es demasiado grande") from e
    except OSError:  # foto a medias (un envío cortado): se intenta tal cual
        _ocrmypdf(origen, destino, "--image-dpi", str(_PUNTOS_POR_PULGADA))


def _sin_sombras(hoja):
    """Deja el papel blanco y parejo: con media hoja en penumbra, el OCR se salta líneas enteras."""
    foto = ImageOps.exif_transpose(hoja).convert("L")
    foto.thumbnail((_LADO_MAXIMO, _LADO_MAXIMO))
    pequena = foto.resize((max(1, foto.width // 8), max(1, foto.height // 8)))
    papel = pequena.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(6)).resize(foto.size)
    tinta = ImageChops.subtract(papel, foto)
    return ImageOps.invert(tinta.point(lambda v: min(255, int(v * 1.8))))
