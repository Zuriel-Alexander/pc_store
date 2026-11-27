"""CONECTOR ALTERNATIVO CON EL SERVIDOR (ASGI).

Cumple la misma función que `wsgi.py` (conectar la tienda con el servidor),
pero pensado para servidores modernos que manejan conexiones en tiempo real.
"""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
application = get_asgi_application()
