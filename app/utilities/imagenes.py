"""Validación y guardado de imágenes en la carpeta compartida.

Pillow se usa para mirar el contenido real del archivo: no alcanza con
confiar en la extensión que viene en el nombre.
"""

import os
import uuid

from werkzeug.utils import secure_filename

from app import config


class ErrorImagen(Exception):
    """Error apto para mostrar al usuario (sin detalles internos)."""


# Formato real detectado por Pillow -> extensiones permitidas.
FORMATOS = {
    'JPEG': ('.jpg', '.jpeg'),
    'PNG': ('.png',),
    'WEBP': ('.webp',),
}


def validar_imagen(archivo):
    """Valida extensión, tamaño y contenido real; devuelve la extensión."""
    # Pillow se importa dentro de la función: así el panel puede arrancar
    # aunque aún no esté instalada. Sin ella, el alta muestra un error claro.
    try:
        from PIL import Image, UnidentifiedImageError
    except ImportError:
        raise ErrorImagen(
            'Falta instalar Pillow para validar imágenes. Ejecutá: '
            r'.\.venv\Scripts\python.exe -m pip install Pillow'
        )

    nombre_seguro = secure_filename(archivo.filename or '')
    extension = os.path.splitext(nombre_seguro)[1].lower()

    if extension not in config.EXTENSIONES_IMAGEN:
        raise ErrorImagen('Formato no permitido: elegí JPG, JPEG, PNG o WEBP.')

    # Medimos el archivo subido (no el disco).
    archivo.seek(0, os.SEEK_END)
    tamano = archivo.tell()
    archivo.seek(0)
    if tamano == 0:
        raise ErrorImagen('El archivo de imagen está vacío.')
    if tamano > config.MAX_IMAGEN_BYTES:
        raise ErrorImagen('La imagen supera el tamaño máximo de 5 MB.')

    # verify() detecta archivos cortados o que solo tienen extensión de imagen.
    try:
        with Image.open(archivo.stream) as imagen:
            formato = imagen.format
            imagen.verify()
    except (UnidentifiedImageError, OSError, ValueError):
        raise ErrorImagen('El archivo no es una imagen válida.')

    if formato not in FORMATOS or extension not in FORMATOS[formato]:
        raise ErrorImagen('La extensión no coincide con el contenido real de la imagen.')

    # Después de verify() el stream queda al final; lo devolvemos al inicio.
    archivo.stream.seek(0)
    return extension


def guardar_imagen(archivo, extension):
    """Guarda con nombre único en IMAGENES_DIR y devuelve solo el nombre."""
    if not os.path.isdir(config.IMAGENES_DIR):
        raise ErrorImagen(
            'La carpeta de imágenes configurada no existe. '
            'Revisá IMAGENES_DIR en app/config.py.'
        )

    nombre = uuid.uuid4().hex + extension
    ruta = os.path.join(config.IMAGENES_DIR, nombre)
    try:
        archivo.save(ruta)
    except OSError:
        # Si se creó un archivo parcial, se limpia solo ese intento.
        if os.path.exists(ruta):
            try:
                os.remove(ruta)
            except OSError:
                pass
        raise ErrorImagen('No se pudo guardar la imagen en la carpeta compartida.')
    return nombre


def eliminar_imagen(nombre):
    """Borra SOLO la imagen nueva cuando falló el INSERT."""
    ruta = ruta_segura(nombre)
    if ruta and os.path.isfile(ruta):
        try:
            os.remove(ruta)
        except OSError:
            # No alteramos otras imágenes ni interrumpimos el aviso al usuario.
            pass


def ruta_segura(nombre):
    """Devuelve una ruta dentro de IMAGENES_DIR, o None si es sospechosa."""
    nombre = os.path.basename(nombre or '')
    if not nombre or nombre in ('.', '..'):
        return None
    if os.path.splitext(nombre)[1].lower() not in config.EXTENSIONES_SERVIR:
        return None

    directorio = os.path.abspath(config.IMAGENES_DIR)
    ruta = os.path.abspath(os.path.join(directorio, nombre))
    try:
        # commonpath evita rutas que salgan de la carpeta (por ejemplo con ..).
        if os.path.commonpath([directorio, ruta]) != directorio:
            return None
    except ValueError:
        return None
    return ruta
