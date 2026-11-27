"""CONECTOR CON EL SERVIDOR WEB (WSGI).

Este archivo es el "enchufe" que usa el servidor (Gunicorn, dentro de Docker)
para encender la tienda y empezar a atender a los usuarios en el navegador.
"""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
application = get_wsgi_application()
