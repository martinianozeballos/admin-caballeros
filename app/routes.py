"""Rutas del panel: SOLO listado administrativo y formulario de alta."""

import os
from urllib.parse import urlparse

import mysql.connector
from flask import (
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)

from app import app, config
from app.models.personaje import Personaje, RepositorioPersonajes
from app.utilities.imagenes import (
    ErrorImagen,
    eliminar_imagen,
    guardar_imagen,
    ruta_segura,
    validar_imagen,
)
from app.utilities.seguridad import verificar_credenciales


@app.before_request
def exigir_login():
    """Protege el panel: solo login y los archivos estáticos son libres."""
    if request.endpoint in ('login', 'static'):
        return None
    if not session.get('autenticado'):
        return redirect(url_for('login', next=request.path))


def _siguiente_seguro(valor):
    """Evita redirecciones a sitios externos mediante el parámetro next."""
    if not valor:
        return url_for('listado')
    analizado = urlparse(valor)
    if (
        analizado.scheme
        or analizado.netloc
        or not analizado.path.startswith('/')
        or valor.startswith('//')
    ):
        return url_for('listado')
    return valor


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Ingreso al panel con usuario y contraseña hasheada."""
    siguiente = _siguiente_seguro(request.args.get('next'))
    errores = []
    usuario = ''

    if request.method == 'POST':
        usuario = (request.form.get('usuario') or '').strip()
        # Nombre de campo en ASCII para evitar problemas de codificación ñ.
        contraseña = request.form.get('password') or ''
        try:
            # Devuelve el nombre real del usuario o None si no coincide.
            nombre_usuario = verificar_credenciales(usuario, contraseña)
        except mysql.connector.Error:
            # No mostramos detalles internos de MySQL en la página.
            app.logger.exception('Error al verificar credenciales')
            errores.append(
                'No se pudo verificar el usuario. Revisá la configuración de MySQL.'
            )
        else:
            if nombre_usuario is None:
                # Mensaje genérico: no revelamos cuál de los dos datos falló.
                errores.append('Usuario o contraseña incorrectos.')
            else:
                session['autenticado'] = True
                session['usuario'] = nombre_usuario
                flash('Sesión iniciada correctamente.', 'ok')
                return redirect(siguiente)

    return render_template(
        'login.html', titulo='Iniciar sesión', errores=errores,
        usuario=usuario, siguiente=siguiente,
    )


@app.route('/logout', methods=['POST'])
def logout():
    """Cierra la sesión del panel."""
    session.clear()
    flash('Sesión cerrada.', 'ok')
    return redirect(url_for('login'))


@app.route('/')
def inicio():
    """La raíz no es una portada pública: lleva al listado del panel."""
    return redirect(url_for('listado'))


@app.route('/admin/personajes')
def listado():
    """Muestra la tabla administrativa de personajes existentes."""
    repositorio = RepositorioPersonajes()
    try:
        personajes = repositorio.listar()
    except mysql.connector.Error:
        # No mostramos detalles internos de MySQL en la página.
        app.logger.exception('Error al listar personajes')
        flash('No se pudo conectar con la base de datos. Revisá la configuración de MySQL.', 'error')
        personajes = []
    return render_template(
        'listado.html', titulo='Listado de personajes', personajes=personajes
    )


def _cargar_combos(repositorio, errores):
    """Obtiene las opciones de los selectores desde la base existente."""
    try:
        return repositorio.categorias(), repositorio.afiliaciones()
    except mysql.connector.Error:
        app.logger.exception('Error al cargar categorías y afiliaciones')
        errores.append(
            'No se pudieron cargar las opciones de la base de datos. '
            'Revisá la configuración de MySQL.'
        )
        return [], []


def _render_nuevo(valores, errores, categorias, afiliaciones):
    """Centraliza el render del formulario para conservar lo ya escrito."""
    return render_template(
        'nuevo.html',
        titulo='Nuevo personaje',
        valores=valores or {},
        errores=errores or [],
        categorias=categorias,
        afiliaciones=afiliaciones,
    )


@app.route('/admin/personajes/nuevo', methods=['GET', 'POST'])
def nuevo_personaje():
    """Alta de personaje: valida, guarda imagen e INSERT, o vuelve al form."""
    repositorio = RepositorioPersonajes()
    errores = []
    categorias, afiliaciones = _cargar_combos(repositorio, errores)

    if request.method == 'GET':
        # Aviso temprano si el estudiante todavía no configuró la ruta compartida.
        if not os.path.isdir(config.IMAGENES_DIR):
            flash(
                'Configuración incompleta: la carpeta de imágenes no existe. '
                'Revisá IMAGENES_DIR en app/config.py.',
                'error',
            )
        return _render_nuevo({}, [], categorias, afiliaciones)

    # Conservamos los valores de texto para que el usuario no tenga que
    # escribirlos de nuevo si hay errores.
    valores = request.form.to_dict()
    archivo = request.files.get('imagen')
    extension = None

    # La imagen es obligatoria y se valida antes de guardar nada.
    if archivo is None or not (archivo.filename or '').strip():
        errores.append('La imagen es obligatoria.')
    else:
        try:
            extension = validar_imagen(archivo)
        except ErrorImagen as error:
            errores.append(str(error))

    personaje = Personaje.desde_formulario(valores)
    try:
        errores.extend(personaje.validar(repositorio))
    except mysql.connector.Error:
        app.logger.exception('Error al validar contra la base de datos')
        errores.append(
            'No se pudo verificar los datos contra la base de datos. '
            'Revisá la configuración de MySQL.'
        )

    # Solo se escribe en disco y en MySQL si NO hay errores de validación.
    if not errores and extension:
        try:
            nombre_imagen = guardar_imagen(archivo, extension)
        except ErrorImagen as error:
            errores.append(str(error))
        else:
            personaje.imagen = nombre_imagen
            try:
                repositorio.insertar(personaje)
            except mysql.connector.Error:
                # Si falla el INSERT, se borra SOLAMENTE la imagen nueva.
                eliminar_imagen(nombre_imagen)
                app.logger.exception('Error al insertar personaje')
                errores.append(
                    'No se pudo guardar el personaje. Se conservaron los datos '
                    'cargados; volvé a seleccionar la imagen.'
                )

    if errores:
        return _render_nuevo(valores, errores, categorias, afiliaciones)

    flash('Personaje guardado correctamente.', 'ok')
    return redirect(url_for('listado'))


@app.route('/admin/personajes/<int:id_personaje>/editar', methods=['GET', 'POST'])
def editar_personaje(id_personaje):
    """Edita un personaje; la imagen nueva es opcional."""
    repositorio = RepositorioPersonajes()
    errores = []
    categorias, afiliaciones = _cargar_combos(repositorio, errores)

    try:
        actual = repositorio.obtener_por_id(id_personaje)
    except mysql.connector.Error:
        app.logger.exception('Error al buscar personaje para editar')
        flash('No se pudo acceder a la base de datos. Revisá la configuración de MySQL.', 'error')
        return redirect(url_for('listado'))
    if actual is None:
        flash('El personaje solicitado no existe.', 'error')
        return redirect(url_for('listado'))

    if request.method == 'GET':
        if not os.path.isdir(config.IMAGENES_DIR):
            flash(
                'Configuración incompleta: la carpeta de imágenes no existe. '
                'Revisá IMAGENES_DIR en app/config.py.',
                'error',
            )
        return render_template(
            'editar.html', titulo='Editar personaje', valores=actual,
            errores=[], categorias=categorias, afiliaciones=afiliaciones,
            id_personaje=id_personaje, imagen_actual=actual['imagen'],
        )

    # Si no viene archivo, se conserva el nombre de imagen actual.
    valores = request.form.to_dict()
    archivo = request.files.get('imagen')
    nueva_extension = None
    if archivo is not None and (archivo.filename or '').strip():
        try:
            nueva_extension = validar_imagen(archivo)
        except ErrorImagen as error:
            errores.append(str(error))

    personaje = Personaje.desde_formulario(
        valores, imagen=actual['imagen'], id_personaje=id_personaje
    )
    try:
        # El ID evita que el nombre se compare contra el propio registro.
        errores.extend(personaje.validar(repositorio, excluir_id=id_personaje))
    except mysql.connector.Error:
        app.logger.exception('Error al validar la edición contra la base de datos')
        errores.append(
            'No se pudo verificar los datos contra la base de datos. '
            'Revisá la configuración de MySQL.'
        )

    nombre_imagen_nueva = None
    if not errores and nueva_extension:
        try:
            nombre_imagen_nueva = guardar_imagen(archivo, nueva_extension)
        except ErrorImagen as error:
            errores.append(str(error))
        else:
            personaje.imagen = nombre_imagen_nueva

    if not errores:
        try:
            # MySQL devuelve rowcount = 0 si los valores no cambiaron; eso no
            # es un error. El registro ya se verificó con obtener_por_id().
            repositorio.actualizar(personaje)
        except mysql.connector.Error:
            # Falló el UPDATE: se borra solo la imagen nueva de este intento.
            if nombre_imagen_nueva:
                eliminar_imagen(nombre_imagen_nueva)
            app.logger.exception('Error al actualizar personaje')
            errores.append(
                'No se pudo guardar el cambio. Se conservaron los datos; '
                'volvé a seleccionar la imagen si era nueva.'
            )
        else:
            # La imagen anterior se borra solo si nadie más la utiliza.
            if nombre_imagen_nueva and actual['imagen']:
                try:
                    en_uso = repositorio.imagen_en_uso(actual['imagen'])
                except mysql.connector.Error:
                    app.logger.exception('Error al comprobar imagen en uso')
                    en_uso = True  # Por seguridad, no borramos nada.
                if not en_uso:
                    eliminar_imagen(actual['imagen'])
            flash('Personaje actualizado correctamente.', 'ok')
            return redirect(url_for('listado'))

    return render_template(
        'editar.html', titulo='Editar personaje', valores=valores, errores=errores,
        categorias=categorias, afiliaciones=afiliaciones,
        id_personaje=id_personaje, imagen_actual=actual['imagen'],
    )


@app.route('/admin/personajes/<int:id_personaje>/eliminar', methods=['POST'])
def eliminar_personaje(id_personaje):
    """Elimina un personaje y su imagen, sin tocar la de otros registros."""
    repositorio = RepositorioPersonajes()
    try:
        actual = repositorio.obtener_por_id(id_personaje)
    except mysql.connector.Error:
        app.logger.exception('Error al buscar personaje para eliminar')
        flash('No se pudo acceder a la base de datos. Revisá la configuración de MySQL.', 'error')
        return redirect(url_for('listado'))
    if actual is None:
        flash('El personaje ya no existe.', 'error')
        return redirect(url_for('listado'))

    try:
        filas = repositorio.eliminar(id_personaje)
    except mysql.connector.Error:
        app.logger.exception('Error al eliminar personaje')
        flash('No se pudo eliminar el personaje. No se realizó ningún cambio.', 'error')
        return redirect(url_for('listado'))

    if filas:
        imagen = actual['imagen']
        if imagen:
            try:
                en_uso = repositorio.imagen_en_uso(imagen)
            except mysql.connector.Error:
                app.logger.exception('Error al comprobar imagen en uso')
                en_uso = True  # Si hay duda, conservamos el archivo.
            if not en_uso:
                eliminar_imagen(imagen)
        flash('Personaje eliminado correctamente.', 'ok')
    else:
        flash('El personaje ya no existe.', 'error')
    return redirect(url_for('listado'))


@app.route('/imagenes/<nombre>')
def imagenes(nombre):
    """Sirve miniaturas SOLO desde IMAGENES_DIR (acepta imágenes antiguas)."""
    ruta = ruta_segura(nombre)
    if ruta is None or not os.path.isfile(ruta):
        abort(404)
    return send_file(ruta)


@app.errorhandler(413)
def peticion_demasiado_grande(error):
    """Flask lanza 413 cuando la petición supera MAX_CONTENT_LENGTH."""
    return render_template(
        '404.html',
        titulo='Archivo demasiado grande',
        mensaje='La imagen supera el tamaño permitido (máximo 5 MB).',
    ), 413


@app.errorhandler(404)
def pagina_no_encontrada(error):
    return render_template(
        '404.html',
        titulo='Página no encontrada',
        mensaje='La página o la imagen solicitada no existe en el panel.',
    ), 404
