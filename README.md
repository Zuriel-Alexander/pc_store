# TechCore (pc_store) — Sistema Web de Inventario y Punto de Venta

Aplicación web transaccional desarrollada con **Python 3.11**, **Django 5.x**, **PostgreSQL 15**, **Gunicorn**, **Bootstrap 5.3** y **Docker Compose** para la gestión integral de inventario de hardware, fichas de computadoras armadas y procesamiento seguro de ventas en mostrador (POS).

* **Institución:** Facultad de Ingeniería, Universidad Autónoma del Estado de México (UAEMéx)
* **Materia:** Tecnologías Computacionales I
* **Catedrático:** Dr. J. Servin
* **Autor:** Zuriel Alexander Sánchez Hinojosa

---

## Arquitectura del Sistema

* **Renderizado del Lado del Servidor (SSR):** Django procesa las vistas bajo el patrón **MVT** y renderiza plantillas HTML modulares (`base.html`) sin requerir APIs externas.
* **Servidor WSGI:** **Gunicorn** atiende peticiones HTTP concurrentes en el puerto `8000` mediante `config/wsgi.py`.
* **Integridad Transaccional:** El cobro en el POS (`ventas/services.py`) opera mediante `transaction.atomic()` y bloqueo a nivel de fila (`select_for_update()`) en PostgreSQL, evitando sobreventas ante operaciones simultáneas y protegiendo el historial contable (`ON DELETE PROTECT` y baja lógica `activo = False`).
* **Automatización (`entrypoint.sh`):** Espera la disponibilidad de PostgreSQL con `netcat` (`nc -z`), ejecuta migraciones, recolecta estáticos (`collectstatic`), carga datos semilla (`seed_data`) e inicia Gunicorn.

---

## Guía de Instalación y Ejecución (Windows / Linux / macOS)

### 1. Prerrequisitos
* **Git** instalado (`git --version`)
* **Docker Desktop** instalado y en ejecución (`docker compose version`)

### 2. Clonar el repositorio

    # Windows (PowerShell)
    cd $HOME\Desktop
    git clone https://github.com/Zuriel-Alexander/pc_store.git
    cd pc_store

    # Linux / macOS (Bash / Zsh)
    cd ~
    git clone https://github.com/Zuriel-Alexander/pc_store.git
    cd pc_store

### 3. Configurar variables de entorno

    # Windows (CMD / PowerShell)
    copy .env.example .env

    # Linux / macOS (Bash / Zsh)
    cp .env.example .env

### 4. Construir y levantar los contenedores

    docker compose up --build

### 5. Acceso al sistema
* **URL Principal:** `http://localhost:8000/`
* **Panel Administrativo:** `http://localhost:8000/admin/`
* **Usuario inicial:** `admin`
* **Contraseña inicial (entorno de pruebas):** `admin123`

---

## Comandos Útiles de Administración

    # Verificar estado de contenedores
    docker compose ps

    # Ejecutar las 19 pruebas unitarias automatizadas
    docker compose exec web python manage.py test

    # Monitorear registros del servidor web en tiempo real
    docker compose logs -f web

    # Apagar contenedores conservando los datos en volúmenes
    docker compose down
