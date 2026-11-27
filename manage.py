#!/usr/bin/env python
"""CONTROL REMOTO DE LA TIENDA DESDE LA TERMINAL (`manage.py`).

Con este archivo se le dan órdenes al sistema desde la línea de comandos:
encender el servidor de pruebas (`runserver`), preparar la base de datos
(`migrate`), cargar los datos de ejemplo (`seed_data`) o correr las pruebas (`test`).
"""
import os
import sys


def main():
    """Lee la orden escrita en la terminal y le pide a Django que la ejecute."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
