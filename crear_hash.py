"""Genera el hash de una contraseña para guardarlo en usuarios.pass.

NO crea usuarios, NO toca MySQL y NO modifica archivos: solo imprime el
valor que podés pegar en la columna `pass` de la tabla usuarios.
"""

from getpass import getpass

from werkzeug.security import generate_password_hash


def main():
    contraseña = getpass('Contraseña del administrador: ')
    repeticion = getpass('Repetí la contraseña: ')

    if not contraseña:
        print('La contraseña no puede estar vacía.')
        return
    if contraseña != repeticion:
        print('Las contraseñas no coinciden. Probá de nuevo.')
        return

    print('\nCopiá este valor en la columna `pass` de la tabla usuarios:\n')
    print(generate_password_hash(contraseña))


if __name__ == '__main__':
    main()
