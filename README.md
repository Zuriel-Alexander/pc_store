# TechCore (`pc_store`) — Sistema Web de Inventario y Punto de Venta

[![CI](https://github.com/Zuriel-Alexander/pc_store/actions/workflows/ci.yml/badge.svg)](https://github.com/Zuriel-Alexander/pc_store/actions/workflows/ci.yml)

Aplicación web transaccional desarrollada con **Python 3.11**, **Django 5.x**, **PostgreSQL 15**, **Gunicorn**, **Bootstrap 5.3** y **Docker Compose** para la gestión integral de inventario de hardware, fichas de computadoras armadas y procesamiento seguro de ventas en mostrador (POS).

* **Institución:** Facultad de Ingeniería, Universidad Autónoma del Estado de México (UAEMéx)
* **Materia:** Tecnologías Computacionales I
* **Catedrático:** Dr. J. Servin
* **Autor:** Zuriel Alexander Sánchez Hinojosa (Cuenta `1913151`)

---

## Arquitectura del Sistema

* **Renderizado del Lado del Servidor (SSR) + API JSON ligera:** Django procesa las vistas bajo el patrón **MVT** (`base.html`) y expone endpoints de solo lectura en JSON (`/api/productos/` y `/api/estado/`) mediante `JsonResponse`.
* **Servidor WSGI:** **Gunicorn** atiende peticiones HTTP concurrentes en el puerto `8000` a través de `config/wsgi.py`.
* **Integridad Transaccional:** El cobro en el POS (`ventas/services.py`) opera dentro de `transaction.atomic()` con bloqueo a nivel de fila (`select_for_update()`) en PostgreSQL, evitando sobreventas ante operaciones simultáneas y protegiendo el historial contable (`ON DELETE PROTECT` y baja lógica `activo = False`).
* **Orquestación (`compose.yaml`) y Automatización (`entrypoint.sh`):** Espera la disponibilidad de PostgreSQL (`techcore_db`) con `netcat` (`nc -z`), aplica migraciones (`migrate`), recolecta estáticos (`collectstatic`), carga datos semilla idempotentes (`seed_data`) e inicia Gunicorn. Los datos persisten en volúmenes nombrados (`postgres_data`, `static_volume`, `media_volume`).

---

## Inicio Rápido (Checklist de Inicio Limpio)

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

* **Aplicación Web (Dashboard / POS):** `http://localhost:8000/`
* **Panel Administrativo (Django Admin):** `http://localhost:8000/admin/`
* **API REST Ligera (Catálogo y métricas en JSON):** `http://localhost:8000/api/productos/`
* **API de Estado (Healthcheck JSON):** `http://localhost:8000/api/estado/`
* **Usuario inicial (`seed_data`):** `admin`
* **Contraseña inicial (entorno de pruebas):** `admin123`

---

## Comandos Útiles de Administración, Pruebas y Persistencia

```bash
# Verificar estado de los contenedores (techcore_web y techcore_db)
docker compose ps

# Ejecutar las 20 pruebas unitarias automatizadas (dentro del contenedor web)
docker compose exec web python manage.py test

# Monitorear registros del servidor web en tiempo real
docker compose logs -f web

# Apagar los contenedores conservando la base de datos intacta (en postgres_data)
docker compose down

# Volver a encender comprobando que los datos persistieron
docker compose up -d
```

---

## Entregables del Curso (UAEMéx — Tecnologías Computacionales I)

* **Alumno:** Zuriel Alexander Sánchez Hinojosa
* **Número de cuenta:** `1913151`
* **Prefijo oficial de entregables:** `SHZA_1913151_`

### Documentos finales en este repositorio

* **[`SHZA_1913151_reporte.md`](SHZA_1913151_reporte.md)** — Reporte técnico final, diagrama de arquitectura Mermaid, modelo cloud (NIST SP 800-145), resumen de las 20 pruebas/CI, manual de despliegue y declaración de terceros.
* **[`SHZA_1913151_guia.md`](SHZA_1913151_guia.md)** — Guía de estudio y 30 ejercicios resueltos y auditados (Unidades 1–6) con evidencias de ejecución.
