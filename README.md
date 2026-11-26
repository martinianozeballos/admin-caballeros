# Panel de administración de Caballeros del Zodiaco

Proyecto Flask **independiente**: contiene el listado administrativo y el alta,
edición y eliminación de personajes con imagen. La aplicación pública existente
**no se modifica**: solo se comparte la base `caballeros_zodiaco` y la carpeta de imágenes.

## Qué incluye y qué no

Incluye:

- `GET/POST /login` → ingreso al panel con contraseña hasheada.
- `POST /logout` → cierre de sesión.
- `GET /` → redirección a `/admin/personajes` (si no hay sesión, va a `/login`).
- `GET /admin/personajes` → tabla administrativa con miniaturas y botón «Nuevo personaje».
- `GET/POST /admin/personajes/nuevo` → formulario de alta con validación en servidor.
- `GET/POST /admin/personajes/<id>/editar` → edición; la imagen nueva es opcional.
- `POST /admin/personajes/<id>/eliminar` → baja del personaje y de su imagen.
- `GET /imagenes/<nombre>` → miniaturas servidas **solo** desde `IMAGENES_DIR`.

No incluye: portada pública, wiki, tarjetas, buscador, detalle público ni alta de
usuarios desde el panel. Los usuarios ya existen en la tabla `usuarios` de MySQL;
el panel solo los consulta.

## Archivos

| Archivo | Función |
| --- | --- |
| `run.py` | Arranca Flask en el puerto 5000. |
| `app/config.py` | MySQL, `IMAGENES_DIR`, límites de imagen y clave de sesión. |
| `app/__init__.py` | Crea la app y carga la configuración. |
| `app/database.py` | `conectar()`: abre conexiones a la base existente. |
| `app/models/personaje.py` | Clases `Personaje` y `RepositorioPersonajes` (SQL parametrizado, sin ORM). |
| `app/models/usuario.py` | `RepositorioUsuarios`: busca en la tabla `usuarios` existente (solo lectura). |
| `app/utilities/imagenes.py` | Validación real de imágenes, nombres únicos y borrado del archivo nuevo si falla el INSERT. |
| `app/utilities/seguridad.py` | Compara la contraseña con `usuarios.pass` usando `check_password_hash`. |
| `crear_hash.py` | Genera un hash para guardar en `usuarios.pass` (no crea usuarios ni toca MySQL). |
| `app/routes.py` | Rutas del panel (login, logout, listar, alta, edición, baja, imágenes y raíz) y manejadores de errores. |
| `app/templates/*.html` | Plantillas Jinja del panel. |
| `app/static/css/estilos.css` | CSS simple con Flexbox y medidas en píxeles. |
| `app/static/img/` | Queda vacío en el panel: las imágenes van a la carpeta compartida. |
| `requirements.txt` | Lista de dependencias (opcional). |

## 1. Instalación (comandos individuales)

Ejecutalos desde PowerShell, en esta carpeta. El entorno `.venv` ya existe; si querés
crearlo de cero usá `python -m venv .venv`.

```powershell
.\.venv\Scripts\python.exe -m pip install Flask
```

```powershell
.\.venv\Scripts\python.exe -m pip install mysql-connector-python
```

```powershell
.\.venv\Scripts\python.exe -m pip install Pillow
```

**¿Para qué sirve Pillow?** Lee la cabecera y decodifica el archivo subido para
confirmar que realmente es JPG, PNG o WEBP (y no un texto cualquiera renombrado o un
archivo cortado). Es la dependencia extra que pide el requisito de validar el
«contenido real» de la imagen. Si no está instalada, el panel igual arranca, pero el
formulario muestra un error claro hasta que la instales. (Antes, un `ModuleNotFoundError:
No module named 'PIL'` impedía iniciar Flask; eso ya no pasa.)

Opcional (solo si el hash de `usuarios.pass` viene de PHP `password_hash()` y
empieza con `$2y$`/`$2b$`):

```powershell
.\.venv\Scripts\python.exe -m pip install bcrypt
```

Sirve para verificar hashes bcrypt de PHP; si usás `crear_hash.py` (Werkzeug),
no hace falta. Opcional, todo junto:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 2. Configuración

### MySQL

1. Iniciá Apache y MySQL desde XAMPP.
2. Si aún no existe, creá la base `caballeros_zodiaco` e importá
   `requisitos/caballeros_zodiaco.sql` **manualmente** desde phpMyAdmin.
   El panel **no ejecuta ese SQL** ni crea, modifica o borra tablas/registros.
3. En `app/config.py`, ajustá `MYSQL_CONFIG['user']` y `MYSQL_CONFIG['password']`
   según tu instalación (por defecto `root` con contraseña vacía).

### IMAGENES_DIR (ruta compartida)

En `app/config.py` reemplazá el marcador:

```python
IMAGENES_DIR = r"C:\CAMBIAR\RUTA\ABSOLUTA\A\LA\APP\PUBLICA\app\static\img"
```

por la **ruta absoluta real** de la carpeta `app/static/img` de la aplicación pública
de Caballeros del Zodiaco. Ejemplo de forma (no es tu ruta):

```python
IMAGENES_DIR = r"C:\Users\TU_USUARIO\Desktop\mi-app-publica\app\static\img"
```

La carpeta debe existir y tener permisos de escritura. Si no existe, el panel muestra
un error claro de configuración. En MySQL se guarda **solo el nombre del archivo**;
no se crea una segunda copia dentro de este proyecto.

### Usuario administrador (tabla `usuarios`)

El usuario **ya existe en MySQL** (`caballeros_zodiaco.usuarios`: `id`, `nombre`,
`email`, `pass`). El panel no crea usuarios ni registros: solo consulta esa tabla.
Ingresás con `nombre` **o** `email` y la contraseña; en `pass` se guarda el hash,
nunca la contraseña en texto plano.

Para crear otro usuario o cambiar una contraseña, hacelo **manualmente** desde
phpMyAdmin (el panel no tiene alta de usuarios):

1. Generá el hash (el script pide la contraseña dos veces y no la muestra):

   ```powershell
   .\.venv\Scripts\python.exe crear_hash.py
   ```

2. En phpMyAdmin, insertá o actualizá el usuario pegando el hash en `pass`:

   ```sql
   INSERT INTO usuarios (nombre, email, `pass`)
   VALUES ('admin', 'admin@ejemplo.com', 'PEGAR_HASH_ACA');
   ```

   Para cambiar la contraseña de uno existente:

   ```sql
   UPDATE usuarios SET `pass` = 'PEGAR_HASH_ACA' WHERE id = 1;
   ```

`werkzeug.security` genera el hash con sal y `check_password_hash()` lo verifica
contra `usuarios.pass`. No ejecutes estos SQL automáticamente: son ejemplos para
que los apliques a mano si hace falta.

**Si dice «Usuario o contraseña incorrectos» pero los datos son correctos**, mirá la
consola donde corre Flask: ahora deja mensajes como «no se encontró el usuario»,
«contraseña incorrecta», «formato de hash no reconocido (empieza con ...)» o «hash sin
valor». No muestran la contraseña y permiten saber en qué paso falló.

El panel entiende tres formatos:
- `scrypt$...` / `pbkdf2$...` (Werkzeug 3, generado por `crear_hash.py`).
- `scrypt:...$sal$hash` / `pbkdf2:sha256:...$sal$hash` (Werkzeug 2, formatos viejos).
- `32768:8:1$sal$hash` (scrypt viejo sin el prefijo `scrypt:`).
- `$2y$` / `$2b$` / `$2a$` de PHP (requiere instalar `bcrypt`).

Si el prefijo que muestra el log no coincide con ninguno (por ejemplo un MD5 de 32
caracteres), generá un hash nuevo con `crear_hash.py` y reemplazá `usuarios.pass`.

## 3. Ejecución

```powershell
.\.venv\Scripts\python.exe run.py
```

También podés activar el entorno con `.\.venv\Scripts\Activate.ps1` y después
ejecutar `python run.py`.

Abrir en el navegador: **http://127.0.0.1:5000/**
(sin sesión redirige a `http://127.0.0.1:5000/login`; con sesión, al listado
`http://127.0.0.1:5000/admin/personajes`).

## 4. Cómo probar un alta

1. Abrir `http://127.0.0.1:5000/`: sin sesión debe pedir login. Ingresar con el
   usuario y la contraseña configurados; después se ve el listado existente.
2. Clic en «Nuevo personaje» y completar todos los campos.
3. Elegir categoría y afiliación de los selectores (vienen de la base).
4. Seleccionar una imagen JPG, JPEG, PNG o WEBP de hasta 5 MB.
5. Clic en «Guardar personaje»: debe aparecer el mensaje verde y el personaje en el listado, con su miniatura.
6. Para probar errores sin ensuciar la base: enviar campos vacíos, un nombre ya
   existente, IDs inválidos, un `.txt` renombrado a `.jpg` o una imagen de más de 5 MB.
   Los valores de texto se conservan y la imagen hay que volver a seleccionarla.

### Probar edición y eliminación

7. En el listado, clic en «Editar» de un personaje: los campos llegan cargados.
   Cambiá un dato y guardá; si no elegís imagen, se mantiene la actual.
8. Probá un nombre repetido: el panel lo rechaza y conserva los valores escritos.
9. Si subís una imagen nueva, la anterior se borra **solo** si ningún otro
   personaje la usa.
10. Clic en «Eliminar» (pide confirmación): se borra el registro y su imagen,
    sin afectar a otros personajes.

## 5. Recorrido del alta (resumen)

`formulario` (multipart/form-data) → `validación` (obligatorios, longitudes,
nombre repetido, IDs existentes, extensión + contenido real y tamaño) →
`guardar_imagen()` en la carpeta compartida con nombre único → `INSERT`
parametrizado con `commit()` (si falla: `rollback()` y se borra solo la imagen nueva)
→ `redirect` al listado con mensaje de confirmación.

## 6. Estado de la verificación

Se revisaron los archivos y el código **sin ejecutar Python** (según lo pedido) y
**sin acceder a MySQL**. Por lo tanto quedan pendientes de ejecución local:

- Arranque del servidor, login correcto, login incorrecto, cierre de sesión y
  protección de todas las rutas del panel.
- Carga del listado con datos reales.
- Alta correcta y visualización de la miniatura desde `IMAGENES_DIR`.
- Casos de error: campos vacíos, nombre repetido, IDs inexistentes, imagen inválida
  y mayor a 5 MB.
- Comprobación de que un INSERT/UPDATE fallido no deje registros incompletos ni
  archivos nuevos sin registro asociado.
- Edición correcta (con y sin imagen nueva) y eliminación con su confirmación.
- Verificación de que no se borre una imagen compartida por otro personaje.
- Visualización de imágenes antiguas (por ejemplo `.svg` o `.jfif`) en el panel.

Nota: el requisito pide validar el nombre hasta 100 caracteres, pero la columna
`personajes.nombre` del SQL es `varchar(50)`. Si tu MySQL usa modo estricto, un
nombre de 51 a 100 caracteres puede ser rechazado por la base; el panel mostrará un
mensaje genérico y no dejará datos incompletos. No se modificó el esquema.
