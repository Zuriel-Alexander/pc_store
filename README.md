# TechCore (pc_store) - Sistema de Inventario y Punto de Venta

[![Pruebas Automáticas Django y PostgreSQL](https://github.com/Zuriel-Alexander/pc_store/actions/workflows/ci.yml/badge.svg)](https://github.com/Zuriel-Alexander/pc_store/actions/workflows/ci.yml)

Sistema web para el control de inventario de componentes de PC, registro de equipos armados y ventas en mostrador (POS). Está desarrollado con Python 3.11, Django 5.x, PostgreSQL 15, Gunicorn, WhiteNoise, Bootstrap 5.3 y Docker Compose para facilitar su despliegue local en contenedores.

* **Institución:** Facultad de Ingeniería, Universidad Autónoma del Estado de México (UAEMéx)
* **Materia:** Tecnologías Computacionales I (`LINC49`)
* **Profesor:** Dr. J. Servin
* **Alumno:** Zuriel Alexander Sánchez Hinojosa - 1913151

---

## Arquitectura del Sistema

* **Interfaz MVT (SSR) y API JSON ligera:** Django procesa las vistas desde el servidor con plantillas HTML modulares (`base.html`) y expone endpoints de solo lectura en JSON (`/api/productos/` y `/api/estado/`) mediante `JsonResponse`.
* **Servidor WSGI y estáticos:** **Gunicorn** atiende las peticiones HTTP en el puerto `8000` mediante `config/wsgi.py`, y **WhiteNoise** sirve los estilos propios (`styles.css`) incluso cuando `DJANGO_DEBUG=False`.
* **Control de inventario en ventas:** El cobro en el POS (`ventas/services.py`) se ejecuta dentro de `transaction.atomic()` con bloqueo de filas (`select_for_update()`) en PostgreSQL para evitar sobreventas cuando hay dos cobros al mismo tiempo. Los productos ya vendidos quedan protegidos con `ON DELETE PROTECT` y pasan a inactivos (`activo = False`) si se intenta borrarlos.
* **Orquestación (`compose.yaml`) y arranque (`entrypoint.sh`):** Al levantar el entorno, el contenedor espera a que PostgreSQL (`techcore_db`) responda con `netcat` (`nc -z`), aplica migraciones, reúne archivos estáticos (`collectstatic`), carga datos iniciales sin duplicarlos (`seed_data`) e inicia Gunicorn. La información se conserva en los volúmenes `postgres_data`, `static_volume` y `media_volume`.

---

## Inicio Rápido

### Prerrequisitos
* **Git** instalado (`git --version`)
* **Docker Desktop** instalado y en ejecución (`docker compose version`)

### 1. Clonar el repositorio

```bash
git clone https://github.com/Zuriel-Alexander/pc_store.git && cd pc_store
```

### 2. Configurar variables de entorno

```powershell
# Windows (CMD / PowerShell)
copy .env.example .env
```

```bash
# Linux / macOS (Bash / Zsh)
cp .env.example .env
```

### 3. Construir y levantar los contenedores

```bash
docker compose up --build
```

---

## Accesos, API y Credenciales de Prueba

* **Aplicación web (Dashboard y POS):** `http://localhost:8000/`
* **Panel administrativo (Django Admin):** `http://localhost:8000/admin/`
* **API JSON de productos y resumen:** `http://localhost:8000/api/productos/`
* **API JSON de estado del servicio:** `http://localhost:8000/api/estado/`
* **Usuario inicial (`seed_data`):** `admin`
* **Contraseña inicial (pruebas):** `admin123`

---

## Comandos Útiles de Administración, Pruebas y Persistencia

```bash
# Ver el estado de los contenedores (techcore_web y techcore_db)
docker compose ps

# Ejecutar las 20 pruebas unitarias dentro del contenedor web
docker compose exec web python manage.py test

# Ver los registros del servidor web en tiempo real
docker compose logs -f web

# Apagar los contenedores sin perder los datos (guardados en postgres_data)
docker compose down

# Volver a encender para comprobar que los datos se conservaron
docker compose up -d
```

### Comandos útiles de Docker y consulta rápida de API

| Ruta | Método | Descripción |
| :--- | :--- | :--- |
| `/` | `GET` | Interfaz principal (Dashboard y catálogo visual; requiere inicio de sesión) |
| `/admin/` | `GET` | Panel administrativo de Django |
| `/api/productos/` | `GET` | Listado JSON de productos activos y resumen de existencias |
| `/api/estado/` | `GET` | Estado del servicio y verificación de conexión a PostgreSQL en JSON |

```bash
# Consultar la API desde la terminal
curl http://localhost:8000/api/productos/
curl http://localhost:8000/api/estado/

# Seguir los registros de Gunicorn/Django en vivo
docker compose logs -f web

# Apagar y borrar volúmenes (reinicio limpio de la base de datos)
docker compose down -v
```

---

## Entregables del Curso (UAEMéx, Tecnologías Computacionales I)

* **Alumno:** Zuriel Alexander Sánchez Hinojosa
* **Número de cuenta:** `1913151`
* **Prefijo oficial de entregables:** `SHZA_1913151_`

### Documentos finales en este repositorio

* **[`SHZA_1913151_reporte.md`](SHZA_1913151_reporte.md)**: Reporte técnico final, diagrama de arquitectura en Mermaid, modelo en la nube (NIST SP 800-145), resumen de las 20 pruebas y CI/CD, manual de despliegue y declaración de terceros.
* **[`SHZA_1913151_guia.md`](SHZA_1913151_guia.md)**: Guía de estudio y 30 ejercicios resueltos y auditados (Unidades 1 a 6) con capturas de evidencia.
