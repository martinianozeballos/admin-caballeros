"""Conexión a la base de datos existente.

Esta función solo abre conexiones: NO crea tablas, NO ejecuta el SQL de
requisitos y NO modifica los datos.
"""

import mysql.connector

from app import config


def conectar():
    """Devuelve una conexión nueva a la base caballeros_zodiaco."""
    return mysql.connector.connect(**config.MYSQL_CONFIG)
