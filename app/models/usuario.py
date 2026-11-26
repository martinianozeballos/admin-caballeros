"""Acceso a la tabla de usuarios existente (sin crear registros)."""

from app.database import conectar


class RepositorioUsuarios:
    """Consultas parametrizadas a la tabla usuarios de la base existente."""

    def buscar(self, identificador):
        """Busca por nombre o email y devuelve la fila, o None."""
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)
        try:
            # El identificador puede ser el nombre o el email del usuario.
            # `pass` va entre backticks por ser el nombre de la columna.
            cursor.execute(
                'SELECT id, nombre, email, `pass` FROM usuarios '
                'WHERE nombre = %s OR email = %s LIMIT 1',
                (identificador, identificador),
            )
            return cursor.fetchone()
        finally:
            cursor.close()
            conexion.close()
