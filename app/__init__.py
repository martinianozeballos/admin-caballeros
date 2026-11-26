"""Aplicación Flask: solo el panel de administración."""

from flask import Flask

from app import config

app = Flask(__name__)

# La configuración vive en app/config.py para que sea fácil de explicar y cambiar.
app.config['SECRET_KEY'] = config.SECRET_KEY
app.config['MAX_CONTENT_LENGTH'] = config.MAX_CONTENT_LENGTH
app.config['IMAGENES_DIR'] = config.IMAGENES_DIR

# Se importa al final para evitar problemas de importación circular.
from app import routes  # noqa: E402
