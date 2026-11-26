"""POO básica: clase Personaje y repositorio con SQL directo y parametrizado.

No hay ORM: las consultas se escriben a mano y se cierran conexiones y cursores.
"""

from decimal import Decimal, InvalidOperation

import mysql.connector

from app.database import conectar

# Longitudes según requisitos_panel(1).md.
LONGITUD_NOMBRE = 100
LONGITUD_TEXTO = 50

# (nombre del atributo, etiqueta visible en los errores)
CAMPOS_TEXTO = (
    ('tecnicas_principales', 'Técnicas principales'),
    ('edad', 'Edad'),
    ('altura', 'Altura'),
    ('peso', 'Peso'),
    ('genero', 'Género'),
    ('lugar_nacimiento', 'Lugar de nacimiento'),
    ('constelaciones', 'Constelación'),
)


class Personaje:
    """Representa un personaje con los campos de la tabla personajes."""

    def __init__(self, nombre, tecnicas_principales, edad, altura, peso,
                 genero, descripcion, imagen, categorias_id, afiliacion_id,
                 lugar_nacimiento, constelaciones, id=None):
        self.id = id
        self.nombre = nombre
        self.tecnicas_principales = tecnicas_principales
        self.edad = edad
        self.altura = altura
        self.peso = peso
        self.genero = genero
        self.descripcion = descripcion
        self.imagen = imagen
        self.categorias_id = categorias_id
        self.afiliacion_id = afiliacion_id
        self.lugar_nacimiento = lugar_nacimiento
        self.constelaciones = constelaciones

    @classmethod
    def desde_formulario(cls, form, imagen=None, id_personaje=None):
        """Constructor alternativo: limpia espacios de lo que envió el formulario.

        id_personaje se usa en la edición: sin él, el UPDATE quedaría con
        WHERE id = NULL y no modificaría ningún registro.
        """
        def texto(campo):
            return (form.get(campo) or '').strip()

        return cls(
            id=id_personaje,
            nombre=texto('nombre'),
            tecnicas_principales=texto('tecnicas_principales'),
            edad=texto('edad'),
            altura=texto('altura'),
            peso=texto('peso'),
            genero=texto('genero'),
            descripcion=texto('descripcion'),
            imagen=imagen,
            categorias_id=texto('categorias_id'),
            afiliacion_id=texto('afiliacion_id'),
            lugar_nacimiento=texto('lugar_nacimiento'),
            constelaciones=texto('constelaciones'),
        )

    def validar(self, repositorio, excluir_id=None):
        """Valida en el servidor y devuelve una lista de mensajes de error.

        excluir_id se usa en la edición para no comparar el nombre contra
        el propio personaje que se está modificando.
        """
        errores = []

        # Nombre: obligatorio, sin espacios y con longitud máxima.
        # Nota: la tabla tiene varchar(50); el requisito pide validar hasta 100.
        if not self.nombre:
            errores.append('El nombre es obligatorio.')
        elif len(self.nombre) > LONGITUD_NOMBRE:
            errores.append('El nombre no puede superar los 100 caracteres.')
        elif repositorio.existe_nombre(self.nombre, excluir_id=excluir_id):
            errores.append('Ya existe un personaje con ese nombre.')

        # Campos de texto obligatorios con tope de caracteres.
        for atributo, etiqueta in CAMPOS_TEXTO:
            valor = getattr(self, atributo)
            if not valor:
                errores.append(f'{etiqueta} es obligatorio/a.')
            elif len(valor) > LONGITUD_TEXTO:
                errores.append(
                    f'{etiqueta} no puede superar los {LONGITUD_TEXTO} caracteres.'
                )

        # Descripción: solo obligatoria (es un campo TEXT en la base).
        if not self.descripcion:
            errores.append('La descripción es obligatoria.')

        # Selectores: deben venir IDs válidos y existir en la base.
        self.categorias_id = self._validar_id(
            self.categorias_id, 'La categoría', repositorio.existe_categoria, errores
        )
        self.afiliacion_id = self._validar_id(
            self.afiliacion_id, 'La afiliación', repositorio.existe_afiliacion, errores
        )

        # Edad y peso son INT en MySQL; altura es DECIMAL. Se convierten aquí
        # para que el INSERT no falle por tipos de datos.
        self.edad = self._validar_entero(self.edad, 'La edad', errores)
        self.peso = self._validar_entero(self.peso, 'El peso', errores)
        self.altura = self._validar_decimal(self.altura, errores)

        return errores

    def _validar_id(self, valor, etiqueta, existe, errores):
        """Convierte un ID a int y comprueba que exista en su tabla."""
        if not valor or not valor.isdigit() or int(valor) <= 0:
            errores.append(f'{etiqueta} seleccionada no es válida.')
            return None
        id_entero = int(valor)
        if not existe(id_entero):
            errores.append(f'{etiqueta} seleccionada no existe en la base de datos.')
            return None
        return id_entero

    def _validar_entero(self, valor, etiqueta, errores):
        """Convierte edad/peso a entero; devuelve None si no es válido."""
        if not valor or not valor.isdigit():
            errores.append(f'{etiqueta} debe ser un número entero.')
            return None
        return int(valor)

    def _validar_decimal(self, valor, errores):
        """Convierte altura a decimal válido para la columna DECIMAL(10,2)."""
        try:
            numero = Decimal(valor) if valor else None
        except (InvalidOperation, TypeError):
            numero = None
        # is_finite() descarta valores como "NaN" o "Infinity".
        if numero is None or not numero.is_finite() or numero <= 0:
            errores.append('La altura debe ser un número mayor que cero.')
            return None
        return str(numero)


class RepositorioPersonajes:
    """Consultas parametrizadas a las tablas existentes."""

    def listar(self):
        """Devuelve personajes con los nombres de categoría y afiliación."""
        consulta = """
            SELECT p.id, p.nombre, p.tecnicas_principales, p.edad, p.altura,
                   p.peso, p.genero, p.descripcion, p.imagen,
                   c.nombre AS categoria, a.nombre AS afiliacion,
                   p.lugar_nacimiento, p.constelaciones
            FROM personajes p
            LEFT JOIN categoria c ON c.id = p.categorias_id
            LEFT JOIN afiliaciones a ON a.id = p.afiliacion_id
            ORDER BY p.nombre
        """
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)
        try:
            cursor.execute(consulta)
            return cursor.fetchall()
        finally:
            cursor.close()
            conexion.close()

    def categorias(self):
        """Opciones del selector de categoría: (id, nombre)."""
        return self._listar_opciones('SELECT id, nombre FROM categoria ORDER BY nombre')

    def afiliaciones(self):
        """Opciones del selector de afiliación: (id, nombre)."""
        return self._listar_opciones('SELECT id, nombre FROM afiliaciones ORDER BY nombre')

    def _listar_opciones(self, consulta):
        conexion = conectar()
        cursor = conexion.cursor()
        try:
            cursor.execute(consulta)
            return cursor.fetchall()  # filas (id, nombre)
        finally:
            cursor.close()
            conexion.close()

    def existe_nombre(self, nombre, excluir_id=None):
        """Comprueba duplicados (en edición ignora el registro actual)."""
        if excluir_id is None:
            return self._existe(
                'SELECT 1 FROM personajes WHERE nombre = %s LIMIT 1', (nombre,)
            )
        return self._existe(
            'SELECT 1 FROM personajes WHERE nombre = %s AND id <> %s LIMIT 1',
            (nombre, excluir_id),
        )

    def imagen_en_uso(self, nombre, excluir_id=None):
        """Evita borrar una imagen compartida por otro personaje."""
        if not nombre:
            return False
        if excluir_id is None:
            return self._existe(
                'SELECT 1 FROM personajes WHERE imagen = %s LIMIT 1', (nombre,)
            )
        return self._existe(
            'SELECT 1 FROM personajes WHERE imagen = %s AND id <> %s LIMIT 1',
            (nombre, excluir_id),
        )

    def existe_categoria(self, id_categoria):
        return self._existe('SELECT 1 FROM categoria WHERE id = %s LIMIT 1', (id_categoria,))

    def existe_afiliacion(self, id_afiliacion):
        return self._existe('SELECT 1 FROM afiliaciones WHERE id = %s LIMIT 1', (id_afiliacion,))

    def _existe(self, consulta, valores):
        conexion = conectar()
        cursor = conexion.cursor()
        try:
            cursor.execute(consulta, valores)
            return cursor.fetchone() is not None
        finally:
            cursor.close()
            conexion.close()

    def insertar(self, personaje):
        """Guarda el personaje con consulta parametrizada, commit y rollback."""
        consulta = """
            INSERT INTO personajes
                (nombre, tecnicas_principales, edad, altura, peso, genero,
                 descripcion, imagen, categorias_id, afiliacion_id,
                 lugar_nacimiento, constelaciones)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        valores = (
            personaje.nombre, personaje.tecnicas_principales, personaje.edad,
            personaje.altura, personaje.peso, personaje.genero,
            personaje.descripcion, personaje.imagen, personaje.categorias_id,
            personaje.afiliacion_id, personaje.lugar_nacimiento,
            personaje.constelaciones,
        )
        conexion = conectar()
        cursor = conexion.cursor()
        try:
            cursor.execute(consulta, valores)
            conexion.commit()
            return cursor.lastrowid
        except mysql.connector.Error:
            # Si falla, no queda registro incompleto.
            conexion.rollback()
            raise
        finally:
            cursor.close()
            conexion.close()

    def obtener_por_id(self, id_personaje):
        """Trae un personaje para cargar el formulario de edición."""
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)
        try:
            cursor.execute(
                'SELECT id, nombre, tecnicas_principales, edad, altura, peso, '
                'genero, descripcion, imagen, categorias_id, afiliacion_id, '
                'lugar_nacimiento, constelaciones '
                'FROM personajes WHERE id = %s',
                (id_personaje,),
            )
            return cursor.fetchone()
        finally:
            cursor.close()
            conexion.close()

    def actualizar(self, personaje):
        """Modifica un personaje existente con SQL parametrizado.

        Ojo: cursor.rowcount puede ser 0 cuando no cambió ningún valor.
        Por eso la ruta no usa ese número para decidir si hubo error.
        """
        consulta = """
            UPDATE personajes
            SET nombre = %s, tecnicas_principales = %s, edad = %s, altura = %s,
                peso = %s, genero = %s, descripcion = %s, imagen = %s,
                categorias_id = %s, afiliacion_id = %s,
                lugar_nacimiento = %s, constelaciones = %s
            WHERE id = %s
        """
        valores = (
            personaje.nombre, personaje.tecnicas_principales, personaje.edad,
            personaje.altura, personaje.peso, personaje.genero,
            personaje.descripcion, personaje.imagen, personaje.categorias_id,
            personaje.afiliacion_id, personaje.lugar_nacimiento,
            personaje.constelaciones, personaje.id,
        )
        conexion = conectar()
        cursor = conexion.cursor()
        try:
            cursor.execute(consulta, valores)
            conexion.commit()
            return cursor.rowcount
        except mysql.connector.Error:
            conexion.rollback()
            raise
        finally:
            cursor.close()
            conexion.close()

    def eliminar(self, id_personaje):
        """Borra un personaje; devuelve la cantidad de filas afectadas."""
        conexion = conectar()
        cursor = conexion.cursor()
        try:
            cursor.execute('DELETE FROM personajes WHERE id = %s', (id_personaje,))
            conexion.commit()
            return cursor.rowcount
        except mysql.connector.Error:
            conexion.rollback()
            raise
        finally:
            cursor.close()
            conexion.close()
