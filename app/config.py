"""Configuración del panel de administración.

Todo lo que el estudiante debe ajustar para su máquina está en este archivo.
No se ejecuta ningún SQL automáticamente: la base ya debe existir en XAMPP.
"""

# ---------------------------------------------------------------------------
# 1) Conexión a la base existente (no se crea ni se modifica el esquema)
# ---------------------------------------------------------------------------
MYSQL_CONFIG = {
    'host': '127.0.0.1',
    'port': 3306,
    'user': 'root',
    'password': '',            # Cambiar si tu XAMPP tiene contraseña para root.
    'database': 'caballeros_zodiaco',
    'charset': 'utf8mb4',
    'use_pure': True,          # Implementación interna de mysql-connector.
}

# ---------------------------------------------------------------------------
# 2) Carpeta COMPARTIDA de imágenes con la aplicación pública
# ---------------------------------------------------------------------------
# IMPORTANTE: reemplazá este marcador por la RUTA ABSOLUTA real de:
#     <carpeta de la aplicación pública>\app\static\img
# Ejemplo (NO es tu ruta, es solo una referencia de forma):
#     r"C:\Users\TU_USUARIO\Desktop\mi-app-publica\app\static\img"
# El panel guarda las imágenes ahí y en MySQL guarda SOLAMENTE el nombre.
IMAGENES_DIR = r"D:\trabajo-caballeros\app\static\img"

# ---------------------------------------------------------------------------
# 3) Límites y formatos de las imágenes nuevas
# ---------------------------------------------------------------------------
MAX_IMAGEN_BYTES = 5 * 1024 * 1024        # 5 MB por archivo.
MAX_CONTENT_LENGTH = 6 * 1024 * 1024      # Límite de petición algo mayor.
EXTENSIONES_IMAGEN = {'.jpg', '.jpeg', '.png', '.webp'}   # Solo para altas.

# Extensiones que se pueden MOSTRAR (incluye imágenes antiguas como .svg o .jfif).
EXTENSIONES_SERVIR = {
    '.jpg', '.jpeg', '.png', '.webp', '.gif', '.svg', '.jfif', '.bmp', '.ico',
}

# Clave simple para los mensajes flash y para firmar la sesión (uso local).
# En un proyecto real, cambiala por una clave larga y aleatoria.
SECRET_KEY = 'panel-local-caballeros-clave-cambiar'

# Los usuarios NO van acá: ya existe la tabla usuarios en MySQL
# (id, nombre, email, pass). El panel solo consulta esa tabla.
