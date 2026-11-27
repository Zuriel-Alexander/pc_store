# ============================================================================
# DOCKERFILE: la "receta" para construir la caja (contenedor) donde vive la tienda.
# Docker lee estos pasos de arriba hacia abajo para preparar todo lo necesario.
# ============================================================================

# Punto de partida: un mini-sistema con Python 3.11 ya instalado.
FROM python:3.11-slim

# Ajustes de Python: no crear archivos temporales y mostrar los mensajes al instante en la consola.
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Carpeta de trabajo dentro del contenedor: aquí vivirá el proyecto.
WORKDIR /app

# Instala "netcat", una herramienta pequeña que entrypoint.sh usa para saber si la base de datos ya está lista.
# (psycopg2-binary no necesita gcc ni libpq-dev.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    netcat-traditional && \
    rm -rf /var/lib/apt/lists/*

# Primero se copia solo la lista de librerías y se instalan. Hacerlo por separado
# permite que Docker reutilice este paso y las reconstrucciones sean más rápidas.
COPY requirements.txt /app/
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

# Ahora sí se copia todo el código de la tienda al contenedor.
COPY . /app/

# Da permiso al script de arranque para poder ejecutarse.
RUN chmod +x /app/entrypoint.sh

# Avisa que la tienda atiende en el puerto 8000.
EXPOSE 8000

# Lo primero que se ejecuta al encender el contenedor: el script de arranque.
ENTRYPOINT ["/app/entrypoint.sh"]
