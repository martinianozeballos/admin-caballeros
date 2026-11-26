"""Verificación de credenciales contra la tabla usuarios existente."""

import hashlib
import hmac
import re

from flask import current_app
from werkzeug.security import check_password_hash

from app.models.usuario import RepositorioUsuarios


def _comparar_hash_werkzeug_antiguo(hash_guardado, contraseña):
    """Verifica hashes de Werkzeug 2.x: metodo:param$salt$hash.

    Werkzeug 3 cambió el formato y ya no entiende los hashes viejos.
    Devuelve True/False si puede comparar, o None si no es ese formato.
    """
    try:
        cabecera, sal, valor = hash_guardado.split('$', 2)
    except ValueError:
        return None

    partes = cabecera.split(':')
    metodo = partes[0].lower()
    try:
        valor_bytes = bytes.fromhex(valor)
    except ValueError:
        return None

    if metodo == 'pbkdf2' and len(partes) >= 3:
        algoritmo = partes[1].lower()
        if algoritmo not in ('sha256', 'sha512', 'sha1'):
            return None
        try:
            iteraciones = int(partes[2])
        except ValueError:
            return None
        calculado = hashlib.pbkdf2_hmac(
            algoritmo, contraseña.encode('utf-8'), sal.encode('utf-8'), iteraciones
        )
        return hmac.compare_digest(calculado, valor_bytes)

    # Hay hashes que vienen sin el prefijo "scrypt:" y arrancan directo con
    # los parámetros: "32768:8:1$sal$hash".
    parametros_scrypt = None
    if metodo == 'scrypt' and len(partes) >= 4:
        parametros_scrypt = partes[1:4]
    elif re.fullmatch(r'\d+:\d+:\d+', cabecera):
        parametros_scrypt = partes[0:3]

    if parametros_scrypt is not None:
        try:
            n, r, p = (int(valor) for valor in parametros_scrypt)
        except ValueError:
            return None
        try:
            calculado = hashlib.scrypt(
                contraseña.encode('utf-8'), salt=sal.encode('utf-8'),
                n=n, r=r, p=p, dklen=len(valor_bytes),
                maxmem=128 * 1024 * 1024,
            )
        except (ValueError, OverflowError):
            return None
        return hmac.compare_digest(calculado, valor_bytes)

    return None


def _comparar_hash(hash_guardado, contraseña):
    """True/False si puede comparar; None si el formato no es soportado.

    Primero prueba el formato de Werkzeug (el que genera crear_hash.py).
    Si el hash viene de PHP password_hash() ($2y$/$2b$), usa bcrypt si está
    instalado. Devuelve None cuando no hay forma de verificarlo.
    """
    try:
        return check_password_hash(hash_guardado, contraseña)
    except ValueError:
        pass

    # Hash de una versión anterior de Flask/Werkzeug (pbkdf2: o scrypt:).
    antiguo = _comparar_hash_werkzeug_antiguo(hash_guardado, contraseña)
    if antiguo is not None:
        return antiguo

    if hash_guardado.startswith(('$2a$', '$2b$', '$2y$')):
        try:
            import bcrypt
        except ImportError:
            current_app.logger.warning(
                'Login: hash bcrypt detectado pero falta la librería bcrypt'
            )
            return None
        # PHP usa $2y$; la librería bcrypt de Python entiende $2b$.
        hash_bcrypt = hash_guardado.replace('$2y$', '$2b$', 1)
        try:
            return bcrypt.checkpw(
                contraseña.encode('utf-8'), hash_bcrypt.encode('utf-8')
            )
        except (ValueError, TypeError):
            return False

    return None


def verificar_credenciales(usuario, contraseña):
    """Busca el usuario en MySQL y compara la contraseña con su hash.

    No se crea ningún registro: solo se lee la tabla usuarios. Los logs van
    a la consola del servidor (nunca a la página) y NO incluyen contraseñas.
    """
    if not usuario or not contraseña:
        current_app.logger.warning('Login: faltó usuario o contraseña')
        return None

    fila = RepositorioUsuarios().buscar(usuario)
    if fila is None:
        current_app.logger.warning('Login: no se encontró el usuario %r', usuario)
        return None

    # Si el hash se copió con comillas o espacios desde phpMyAdmin, se limpia.
    hash_guardado = (fila.get('pass') or '').strip().strip("'\"")
    if not hash_guardado:
        current_app.logger.warning('Login: el usuario %r no tiene hash en pass', usuario)
        return None

    coincide = _comparar_hash(hash_guardado, contraseña)
    if coincide is None:
        current_app.logger.warning(
            'Login: formato de hash no reconocido para %r (empieza con %r)',
            usuario, hash_guardado[:16],
        )
        return None

    if not coincide:
        current_app.logger.warning('Login: contraseña incorrecta para %r', usuario)
        return None

    # Devolvemos el nombre real para la sesión (puede haber entrado por email).
    return fila['nombre']
