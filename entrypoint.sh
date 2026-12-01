#!/bin/sh
# ============================================================================
# SCRIPT DE ARRANQUE DE LA TIENDA EN DOCKER
# Se ejecuta automáticamente cada vez que se enciende el contenedor "web".
# Sus pasos: esperar a la base de datos, prepararla y encender el sistema.
# ============================================================================

# Si cualquier paso falla, el script se detiene (así no arranca algo a medias).
set -e

# Paso 1: la base de datos tarda unos segundos en encender. Aquí se espera,
# revisando cada segundo, hasta que esté lista para recibir conexiones.
echo "Esperando a PostgreSQL en ${POSTGRES_HOST:-db}:${POSTGRES_PORT:-5432}..."
while ! nc -z "${POSTGRES_HOST:-db}" "${POSTGRES_PORT:-5432}"; do
  sleep 1
done
echo "PostgreSQL conectado correctamente."

# Paso 2: crear/actualizar las tablas de la base de datos.
# (Las instrucciones de migración ya vienen guardadas en el proyecto; aquí solo se aplican.)
python manage.py migrate --noinput
# Paso 3: reunir los archivos de diseño (estilos, íconos) en una sola carpeta.
python manage.py collectstatic --noinput
# Paso 4: cargar los datos de ejemplo (usuario admin, productos...). Es seguro repetirlo:
# no duplica nada si los datos ya existen.
python manage.py seed_data

# Paso 5: encender el servidor web que atiende a los usuarios.
echo "Iniciando servidor Gunicorn en 0.0.0.0:8000..."
# "--workers 3" = atiende a 3 personas a la vez. "--reload" reinicia el servidor al editar
# el código (cómodo para desarrollar; conviene quitarlo cuando la tienda esté en producción).
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3 --reload
