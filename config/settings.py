"""AJUSTES GENERALES DE LA TIENDA (settings).

Aquí se configura todo el sistema: qué módulos usa, en qué base de datos guarda
la información, el idioma, la zona horaria y dónde están las imágenes y estilos.
Los datos delicados (contraseñas, claves) NO se escriben aquí: se leen de
variables de entorno, que en Docker vienen del archivo `.env`.
"""
import os
from pathlib import Path

# Carpeta principal del proyecto (la que contiene manage.py). Desde aquí se calculan las demás rutas.
BASE_DIR = Path(__file__).resolve().parent.parent

# --- Seguridad -------------------------------------------------------------
# Clave secreta que protege las sesiones. En producción debe ser una clave larga y privada.
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-default-dev-key')
# Modo de pruebas: muestra errores detallados. En producción debe estar apagado (False).
DEBUG = os.environ.get('DJANGO_DEBUG', 'True').lower() in ('true', '1', 'yes')
# Direcciones desde las que se permite abrir el sistema ('*' = cualquiera).
ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', '*').split(',')

# --- Aplicaciones y middleware ---------------------------------------------
# Lista de módulos que forman el sistema (los de Django y los dos propios de la tienda).
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'inventario',  # Catálogo, tablero principal y administración de productos
    'ventas',      # Punto de venta e historial de ventas
]

# Pasos de seguridad y utilidad por los que pasa cada petición antes de llegar a la pantalla
# (sesiones, protección contra ataques, usuario conectado, mensajes, etc.).
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # Sirve los archivos estáticos (CSS) incluso con DEBUG=False
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# Archivo que contiene el mapa de direcciones principal.
ROOT_URLCONF = 'config.urls'

# Configuración de las plantillas (los archivos HTML que forman las pantallas).
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                # Prepara los números de la barra superior para que todas las pantallas los muestren.
                'inventario.context_processors.metricas_globales',
            ],
        },
    },
]

# Punto de entrada que usa el servidor (Gunicorn) para arrancar el sistema.
WSGI_APPLICATION = 'config.wsgi.application'

# --- Base de datos ---------------------------------------------------------
# Donde se guarda toda la información. Con Docker se usa PostgreSQL (una base
# de datos profesional); si no hay datos de PostgreSQL, se usa un archivo
# SQLite sencillo, ideal para probar en tu propia computadora.
if os.environ.get('POSTGRES_DB') and os.environ.get('POSTGRES_HOST') != 'db_disabled':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('POSTGRES_DB', 'pcstore_db'),
            'USER': os.environ.get('POSTGRES_USER', 'pcstore_user'),
            'PASSWORD': os.environ.get('POSTGRES_PASSWORD', 'pcstore_secret_pass'),
            'HOST': os.environ.get('POSTGRES_HOST', 'db'),
            'PORT': os.environ.get('POSTGRES_PORT', '5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Reglas que deben cumplir las contraseñas de los usuarios.
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
]

# --- Idioma y hora ---------------------------------------------------------
LANGUAGE_CODE = 'es-mx'              # Español de México
TIME_ZONE = 'America/Mexico_City'    # Hora que se usa para fechas y "ventas de hoy"
USE_I18N = True
USE_TZ = True

# --- Archivos estáticos y multimedia ---------------------------------------
# Estáticos: los archivos fijos del diseño (estilos, íconos).
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Multimedia: archivos que suben los usuarios, como las fotos de los productos.
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# --- Inicio de sesión ------------------------------------------------------
LOGIN_URL = '/login/'                # A dónde se manda a quien no ha iniciado sesión
LOGIN_REDIRECT_URL = '/dashboard/'   # A dónde se llega después de iniciar sesión
LOGOUT_REDIRECT_URL = '/login/'      # A dónde se llega después de cerrar sesión

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
