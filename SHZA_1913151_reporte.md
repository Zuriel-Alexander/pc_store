# Reporte Técnico Final y Manual de Despliegue: Sistema de Inventario y Punto de Venta (`pc_store` / TechCore)

[![Pruebas Automáticas Django y PostgreSQL](https://github.com/Zuriel-Alexander/pc_store/actions/workflows/ci.yml/badge.svg)](https://github.com/Zuriel-Alexander/pc_store/actions/workflows/ci.yml)

* **Institución:** Facultad de Ingeniería, Universidad Autónoma del Estado de México (UAEMéx)
* **Licenciatura:** Ingeniería en Computación
* **Materia:** Tecnologías Computacionales I (`LINC49`)
* **Profesor:** Dr. J. Servín
* **Alumno:** Zuriel Alexander Sánchez Hinojosa
* **Número de Cuenta:** `1913151`
* **Repositorio Oficial (GitHub):** [https://github.com/Zuriel-Alexander/pc_store](https://github.com/Zuriel-Alexander/pc_store)
* **Fecha de entrega:** Diciembre de 2026

---

## Tabla de Contenidos

1. [Especificaciones del Proyecto](#1-especificaciones-del-proyecto)
2. [Tecnologías Utilizadas (Descripción Técnica)](#2-tecnologías-utilizadas-descripción-técnica)
3. [Flujo Operativo del Sistema](#3-flujo-operativo-del-sistema)
4. [Arquitectura Técnica, Diagrama y Recorrido de una Petición](#4-arquitectura-técnica-diagrama-y-recorrido-de-una-petición)
5. [Modelo Relacional y Mapa del Código Fuente](#5-modelo-relacional-y-mapa-del-código-fuente)
6. [Modelo de Servicio y de Despliegue en la Nube (NIST SP 800-145)](#6-modelo-de-servicio-y-de-despliegue-en-la-nube-nist-sp-800-145)
7. [Control de Versiones, Pruebas Unitarias y Pipeline CI/CD](#7-control-de-versiones-pruebas-unitarias-y-pipeline-cicd)
8. [Manual de Instalación, Ejecución y Evidencias por Sistema Operativo](#8-manual-de-instalación-ejecución-y-evidencias-por-sistema-operativo)
9. [Declaración de Código de Terceros y Referencias Bibliográficas](#9-declaración-de-código-de-terceros-y-referencias-bibliográficas)
10. [Conclusiones y Glosario Técnico](#10-conclusiones-y-glosario-técnico)

---

## 1. Especificaciones del Proyecto

**`pc_store` (TechCore)** es una aplicación web pensada para resolver un problema común en tiendas de hardware y armado de computadoras: cuando el inventario se lleva en hojas de cálculo aparte del mostrador, es muy fácil vender piezas que ya se acabaron, perder la lista de componentes que lleva cada equipo ensamblado o que cambien los precios viejos de un ticket si sube el precio del catálogo.

Para evitar esto, el proyecto reúne en un solo sistema el **inventario de componentes** (`inventario`) y el **Punto de Venta en mostrador (POS)** (`ventas`), además de dos rutas en JSON (`/api/productos/` y `/api/estado/`) para consultar el catálogo o verificar que el servicio está en línea. Permite registrar piezas sueltas (procesadores, tarjetas gráficas, RAM, SSD/NVMe, fuentes de poder, tarjetas madre y gabinetes) con su código **SKU único**, así como asociar fichas técnicas completas a **computadoras armadas** mediante una relación uno a uno.

La parte más importante del sistema es su **módulo de cobro atómico** (`ventas/services.py`). Cuando se confirma una venta desde el POS o desde la venta rápida del tablero, Django abre una **transacción atómica** (`transaction.atomic()`) y bloquea las filas de los productos involucrados (`SELECT ... FOR UPDATE`). Esto asegura tres cosas en la operación diaria:

* **Stock consistente:** Antes de descontar existencias, el servidor revisa el inventario real en base de datos. Si un solo producto del carrito no alcanza, toda la venta se cancela (*rollback*) sin cobrar ni descontar nada a medias.
* **Sin sobreventas por concurrencia:** Al bloquear las filas ordenadas por clave primaria (`order_by('pk')`), si dos cajeros intentan vender la última unidad del mismo componente al mismo tiempo, uno espera al otro y nunca se venden piezas inexistentes ni se traba la base de datos (*deadlocks*).
* **Historial de ventas protegido:** Cada renglón (`DetalleVenta`) guarda una copia del precio unitario del día de la venta y usa `ON DELETE PROTECT`. Si alguien intenta borrar un producto que ya aparece en ventas anteriores, la base de datos lo impide y la vista lo marca como inactivo (`activo = False`) para que los tickets pasados sigan completos.

---

## 2. Tecnologías Utilizadas (Descripción Técnica)

Para construir el proyecto se eligieron herramientas estándar que facilitan el mantenimiento, cuidan la integridad de los cobros y permiten correr el sistema igual en cualquier equipo:

* **Python 3.11 y Django 5.x (Backend):** Usa el patrón **MVT (Modelo - Vista - Template)** junto con una capa de servicios en `ventas/services.py` para las ventas y respuestas JSON con `JsonResponse` en `/api/productos/` y `/api/estado/`. El **ORM de Django** optimiza las consultas usando `select_related`, `prefetch_related`, `aggregate` y operaciones en lote (`bulk_update` y `bulk_create`), además de encargarse de sesiones, permisos con `@login_required` y protección contra CSRF e inyección SQL.
* **PostgreSQL 15 Alpine (Base de Datos):** Se eligió porque cumple **ACID** y soporta bloqueo real por fila (`select_for_update()`) cuando hay ventas simultáneas, además de aplicar llaves foráneas restrictivas (`ON DELETE PROTECT` y `ON DELETE SET NULL`). SQLite se conserva solo como respaldo local automático para pruebas rápidas cuando no se configuran variables de Postgres.
* **Docker y Docker Compose (`compose.yaml`):** Separa el sistema en dos contenedores conectados en red interna (*Bridge*): `techcore_web` (Python 3.11 + Gunicorn) y `techcore_db` (PostgreSQL 15 Alpine). Incluye un *healthcheck* con `pg_isready` (con valores por defecto seguros si no se editan los de `.env.example`) y tres volúmenes persistentes (`postgres_data`, `static_volume` y `media_volume`) para no perder datos al reiniciar.
* **Gunicorn + WSGI + WhiteNoise (`config/wsgi.py`):** Servidor WSGI para atender múltiples peticiones simultáneas en el puerto `8000`, acompañado de **WhiteNoise** (`whitenoise.middleware.WhiteNoiseMiddleware`) para que `static/css/styles.css` (recolectado en `staticfiles/`) siga cargando correctamente aun con `DJANGO_DEBUG=False`.
* **HTML5, CSS3 y Bootstrap 5.3 (Frontend SSR):** Plantillas HTML con herencia a partir de `base.html`, diseño oscuro (*TechCore Command Center*), tarjetas de métricas (KPIs), tablas con filtros, insignias de estado de stock (verde, ámbar y rojo) y modales de registro rápido.
* **Bash (`entrypoint.sh`):** Script de arranque en formato Unix (`LF`), asegurado con `.gitattributes` (`*.sh text eol=lf`) y permiso ejecutable (`100755`) en Git. Espera a que PostgreSQL responda con `nc -z`, corre `migrate --noinput`, ejecuta `collectstatic --noinput`, carga datos iniciales sin duplicarlos con `seed_data` e inicia Gunicorn.
* **GitHub Actions (CI/CD):** Flujo automatizado en `.github/workflows/ci.yml` que, en cada `push` o `pull_request` a `main`, levanta un servicio `postgres:15-alpine`, verifica migraciones y corre las **20 pruebas unitarias**.

---

## 3. Flujo Operativo del Sistema

En esta sección se muestra el recorrido completo de la aplicación, desde el arranque de los contenedores hasta el registro de una venta en PostgreSQL.

### 3.1 Despliegue del entorno con Docker

![Figura 1. Despliegue de contenedores techcore_db y techcore_web mediante Docker Compose](docs/img/reporte/fig01_despliegue_docker.png)
*Figura 1. Evidencia visual: Despliegue de contenedores `techcore_db` y `techcore_web` mediante Docker Compose.*

El flujo inicia en la terminal ejecutando `docker compose up --build` (usando la definición de servicios en `compose.yaml`). Docker construye la imagen web desde el `Dockerfile`, descarga PostgreSQL 15 Alpine y crea los volúmenes persistentes. Cuando el *healthcheck* confirma que la base de datos está lista, `entrypoint.sh` aplica las migraciones, reúne los archivos estáticos, carga los datos iniciales (`seed_data`) y levanta el servicio en el puerto `8000`.

### 3.2 Interfaz Principal (Dashboard)

![Figura 2. Panel de control principal (Dashboard) con métricas en tiempo real y catálogo visual](docs/img/reporte/fig02_dashboard.png)
*Figura 2. Evidencia visual: Panel de control principal (Dashboard) con métricas en tiempo real y catálogo visual.*

Después de iniciar sesión en `/login/`, se abre el Dashboard principal. Arriba aparecen cuatro tarjetas de métricas calculadas en tiempo real: Total de Componentes, Stock Óptimo, Alertas de Stock Bajo (productos con existencias menores o iguales a su `stock_minimo`) e Ingresos por Ventas junto con el número de ventas del día. Debajo están la Venta Rápida de Mostrador, las tarjetas de hardware y la lista de ventas recientes.

### 3.3 Gestión de Inventario y Catálogo

![Figura 3. Vista tabular del inventario con filtros combinados y semáforo de existencias](docs/img/reporte/fig03_inventario_catalogo.png)
*Figura 3. Evidencia visual: Vista tabular del inventario con filtros combinados y semáforo de existencias.*

En **Inventario de Componentes** (`/inventario/productos/`) se muestra el catálogo completo en tabla. Tiene una barra de búsqueda (por nombre, SKU o descripción) junto con filtros por categoría, marca, estado de disponibilidad (`Disponible`, `Stock bajo` o `Agotado`) y orden por precio o existencias. Además, el módulo de **PCs Armadas** (`/inventario/computadoras/`) muestra el desglose técnico de cada equipo (CPU, GPU, RAM, almacenamiento, tarjeta madre, fuente y gabinete).

### 3.4 Registro de Nuevos Componentes

![Figura 4. Formulario de alta de productos y ventana modal de registro rápido](docs/img/reporte/fig04_registro_producto.png)
*Figura 4. Evidencia visual: Formulario de alta de productos y ventana modal de registro rápido.*

Para dar de alta mercancía hay dos opciones: el formulario completo (`/inventario/productos/nuevo/`), donde se capturan SKU, nombre, marca, categoría, descripción, precio de compra, precio de venta, stock inicial, stock mínimo e imagen; y el modal de registro rápido en el Dashboard (`/inventario/productos/rapido/`, vista `producto_quick_create`), que valida que el SKU no esté repetido y calcula el precio de compra como el $75\%$ del precio de venta.

### 3.5 Transacción en el Punto de Venta (POS)

![Figura 5. Terminal de Punto de Venta (POS) con carrito en sesión y cálculo de subtotales](docs/img/reporte/fig05_punto_venta_pos.png)
*Figura 5. Evidencia visual: Terminal de Punto de Venta (POS) con carrito en sesión y cálculo de subtotales.*

En la Terminal POS (`/ventas/`), el cajero selecciona los componentes o equipos y captura la cantidad que lleva el cliente. Al agregar cada producto, el sistema revisa que la cantidad acumulada en el carrito de sesión (`pos_carrito`) no pase de las existencias en bodega y calcula los subtotales y el Total a Pagar. Al pulsar **Confirmar Venta**, llama a `procesar_venta()`, que bloquea las filas en PostgreSQL, descuenta el stock de forma atómica, vacía el carrito y genera el ticket con folio único.

### 3.6 Historial y Registro en Base de Datos

![Figura 6. Libro de ventas histórico, recibo detallado y persistencia en PostgreSQL](docs/img/reporte/fig06_historial_ventas.png)
*Figura 6. Evidencia visual: Libro de ventas histórico, recibo detallado y persistencia en PostgreSQL.*

Cada venta confirmada queda guardada en PostgreSQL y se puede consultar en el **Historial de Ventas** (`/ventas/historial/`), en el **Recibo Detallado** (`/ventas/<id>/`) y en el panel de **Django Admin** (`/admin/`). Cada ticket conserva folio, fecha y hora, vendedor, nota del cliente, detalle de productos con precio unitario congelado e importe total.

---

## 4. Arquitectura Técnica, Diagrama y Recorrido de una Petición

`pc_store` usa **Renderizado del Lado del Servidor (SSR)** para su interfaz web y dos **endpoints de API REST en JSON** (`/api/productos/` y `/api/estado/`) hechos con `JsonResponse` de Django (`inventario/views.py`). Para la interfaz en navegador, el servidor procesa la petición, consulta PostgreSQL y devuelve el HTML completo usando `base.html`, sin necesidad de un frontend SPA aparte; al mismo tiempo, otros clientes o pruebas pueden consultar el inventario activo y el estado del servicio en JSON.

### 4.1 Diagrama de Arquitectura del Sistema

```mermaid
flowchart LR
    subgraph Cliente["Clientes HTTP"]
        Browser["Navegador Web (HTML / Bootstrap 5.3)"]
        ApiClient["Cliente REST / curl (JSON)"]
    end

    subgraph DockerHost["Docker Compose (compose.yaml): Red Privada Bridge"]
        subgraph Web["Contenedor techcore_web (:8000)"]
            Entry["entrypoint.sh (nc -z, migrate, collectstatic, seed_data)"]
            Gunicorn["Gunicorn (WSGI / 3 Workers)"]
            Urls["Django Router (config/urls.py)"]
            Views["Vistas MVT + API JSON (/api/productos/, /api/estado/)"]
            Services["Capa de Servicios (ventas/services.py: transaction.atomic + select_for_update)"]
            Templates["Plantillas SSR (base.html, dashboard.html, POS)"]
            ORM["Django ORM"]
        end

        subgraph DB["Contenedor techcore_db (:5432)"]
            Postgres[("PostgreSQL 15 Alpine (ACID / Row-Level Locking)")]
        end

        subgraph Volumes["Volúmenes Persistentes"]
            VolPG[("postgres_data")]
            VolStatic[("static_volume")]
            VolMedia[("media_volume")]
        end
    end

    subgraph CICD["GitHub & Integración Continua"]
        GitHub["Repositorio GitHub (Zuriel-Alexander/pc_store)"]
        Actions["GitHub Actions (.github/workflows/ci.yml: 20 Tests + Postgres 15)"]
    end

    Browser -->|"HTTP GET / POST :8000"| Gunicorn
    ApiClient -->|"HTTP GET /api/* :8000"| Gunicorn
    Entry -.->|"Inicia"| Gunicorn
    Gunicorn -->|"config/wsgi.py"| Urls
    Urls --> Views
    Views --> Services
    Views --> Templates
    Templates -->|"HTML SSR"| Browser
    Views -->|"JsonResponse"| ApiClient
    Views --> ORM
    Services --> ORM
    ORM -->|"SQL Parametrizado + SELECT FOR UPDATE"| Postgres
    Postgres --- VolPG
    Web --- VolStatic
    Web --- VolMedia
    GitHub -->|"push / pull_request main"| Actions
```

### 4.2 Recorrido paso a paso de una petición

```text
Navegador / Cliente HTTP
   -> Gunicorn (3 workers en :8000)
   -> WSGI (config/wsgi.py)
   -> Django: config/urls.py -> views.py -> [ventas/services.py]
   -> Django ORM
   -> PostgreSQL 15 (techcore_db:5432)
   -> Respuesta: Plantillas SSR (base.html -> HTML) o JsonResponse (JSON)
```

1. **Cliente (HTTP):** El operador abre una ruta HTML o envía un formulario (`GET`/`POST`), o bien un cliente externo consulta `/api/productos/` o `/api/estado/` en el puerto `8000`.
2. **Gunicorn (workers):** Recibe las peticiones HTTP y las distribuye entre sus procesos *worker* para atención concurrente.
3. **WSGI (`config/wsgi.py`):** Traduce la petición HTTP al estándar Python WSGI invocado por Django.
4. **Django (`urls.py` $\to$ `views.py` $\to$ `services.py`):** El enrutador selecciona la vista correspondiente; las vistas operativas exigen sesión activa (`@login_required`), mientras que los endpoints de la API validan el método HTTP (`@require_GET`). Las ventas se delegan íntegramente a `procesar_venta()`.
5. **ORM $\to$ PostgreSQL 15:** El ORM traduce las consultas a SQL parametrizado y gestiona bloqueos transaccionales en PostgreSQL.
6. **Respuesta:** Para vistas SSR se renderiza el HTML heredando de `base.html`; para los endpoints `/api/productos/` y `/api/estado/` se retorna un objeto JSON con codificación UTF-8 (`ensure_ascii=False`).

### 4.3 Códigos de estado HTTP manejados

| Código | Significado | Cuándo ocurre en `pc_store` |
| :--- | :--- | :--- |
| **`200 OK`** | Petición exitosa | Renderizado de Dashboard, catálogo, POS, historial, detalle de venta o respuesta JSON válida en `/api/productos/` y `/api/estado/`. |
| **`302 Found`** | Redirección | Tras un `POST` exitoso (patrón *Post/Redirect/Get*: alta de producto, agregar al carrito, confirmar venta) y cuando un usuario anónimo intenta entrar a una vista protegida (redirige a `/login/`). |
| **`403 Forbidden`** | Acceso denegado | Formulario `POST` sin token CSRF válido, o acceso al panel `/admin/` sin permisos de usuario *staff*. |
| **`404 Not Found`** | Recurso inexistente | Producto o venta no encontrada (`get_object_or_404`) o identificador de producto no numérico en el carrito. |
| **`405 Method Not Allowed`** | Método no permitido | Petición distinta de `GET` (p. ej. `POST`) enviada a los endpoints de solo lectura `@require_GET` (`/api/productos/` o `/api/estado/`). |
| **`500 Internal Server Error`** | Error no controlado | Falla inesperada del servidor. Los errores de negocio (stock insuficiente, SKU duplicado, datos numéricos inválidos) se capturan y muestran como mensajes al usuario sin llegar a `500`. |

### 4.4 Operaciones del ORM utilizadas

| Operación | Qué hace | Dónde y para qué se usa |
| :--- | :--- | :--- |
| **`select_related`** | Une tablas relacionadas (llave foránea / uno a uno) en una sola consulta SQL con `JOIN`. | Catálogo, Dashboard, detalle de producto y `/api/productos/`: trae `marca`, `categoria` y `especificaciones_pc` sin consultas N+1. |
| **`prefetch_related`** | Ejecuta una consulta adicional y agrupa en memoria relaciones de muchos objetos. | Historial y detalle de venta: carga los renglones (`detalles`) de todas las ventas en pocas consultas. |
| **`select_for_update()`** | Bloquea las filas seleccionadas hasta finalizar la transacción (`SELECT ... FOR UPDATE`). | `procesar_venta()` en `ventas/services.py`: impide que dos ventas simultáneas descuenten el mismo stock (evita inventario negativo). |
| **`bulk_create` / `bulk_update`** | Inserta o actualiza múltiples registros en una sola sentencia SQL. | `procesar_venta()`: actualiza el stock de todos los productos involucrados y crea los renglones `DetalleVenta` en lote. |
| **`aggregate`** | Calcula conteos y sumas (`Count`, `Sum`) directamente en PostgreSQL. | Dashboard, `context_processors.py` y `/api/productos/`: calcula disponibles, stock bajo, agotados, ventas del día e ingresos totales en una sola ida a la BD. |

---

## 5. Modelo Relacional y Mapa del Código Fuente

### 5.1 Entidades principales

| Entidad | Descripción | Relaciones y reglas |
| :--- | :--- | :--- |
| **`Categoria`** | Tipo de producto (procesadores, memoria RAM, gabinetes, etc.). | Nombre único. `1` categoría : `N` productos (`ON DELETE PROTECT`). |
| **`Marca`** | Fabricante del producto (AMD, Kingston, ASUS, TechCore, etc.). | Nombre único. `1` marca : `N` productos (`ON DELETE PROTECT`). |
| **`Producto`** | Artículo vendible: SKU único, precios de compra y venta, stock, stock mínimo, imagen y bandera `activo`. | Pertenece a una `Marca` y a una `Categoria`. Stock nunca negativo (`PositiveIntegerField`). Baja lógica con `activo = False`. |
| **`ComputadoraArmada`** | Ficha técnica de una PC ensamblada: CPU, GPU, RAM, almacenamiento, tarjeta madre, fuente y gabinete. | Relación `1` a `1` con `Producto` (`related_name='especificaciones_pc'`, `ON DELETE CASCADE`). |
| **`Venta`** | Encabezado del ticket: vendedor, cliente/nota, fecha, subtotal, total y estado (`Completada` / `Cancelada`). | Vendedor opcional (`ON DELETE SET NULL`: la venta se conserva si se elimina al usuario). `1` venta : `N` detalles. |
| **`DetalleVenta`** | Renglón del ticket: producto, cantidad, precio unitario congelado y subtotal. | Pertenece a una `Venta` (`CASCADE`) y a un `Producto` (`ON DELETE PROTECT`). |

### 5.2 Reglas de integridad referencial

* **`ON DELETE PROTECT`:** La base de datos rechaza borrar un `Producto` que tenga renglones en `DetalleVenta`, así como una `Marca` o `Categoria` con productos asociados. De este modo el historial contable nunca queda con referencias huérfanas.
* **Baja lógica (`activo = False`):** Cuando se intenta eliminar un producto con ventas registradas, la vista `producto_delete` captura `ProtectedError` y marca el registro como inactivo; deja de aparecer en el catálogo, en el POS y en `/api/productos/`, pero los tickets históricos permanecen intactos.
* **`ON DELETE SET NULL`:** Si se elimina al usuario vendedor, la `Venta` se conserva con el campo `usuario` en `NULL`.
* **Precio congelado:** `DetalleVenta` guarda `precio_unitario` al momento de confirmar la venta, por lo que futuras actualizaciones de precio en el catálogo no alteran los importes históricos.

### 5.3 Mapa de archivos y carpetas del proyecto

| Archivo / Carpeta | Función |
| :--- | :--- |
| **`manage.py`** | Utilidad administrativa de línea de comandos de Django (`runserver`, `migrate`, `test`, `seed_data`). |
| **`config/`** | Configuración global: `settings.py` (variables de entorno, PostgreSQL/SQLite), `urls.py` (rutas raíz y `/api/*`), `wsgi.py` y `asgi.py`. |
| **`inventario/`** | Dominio de catálogo: modelos, vistas SSR y API JSON (`/api/productos/`, `/api/estado/`), formularios, admin, *context processor* de métricas globales, comando `seed_data` y 10 pruebas unitarias. |
| **`ventas/`** | Dominio transaccional: modelos `Venta` y `DetalleVenta`, servicio atómico `procesar_venta()` en `services.py`, vistas del POS con carrito en sesión y 10 pruebas unitarias. |
| **`templates/`** | Plantillas HTML con herencia: `base.html`, `login.html`, `dashboard.html` y subcarpetas `inventario/` y `ventas/`. |
| **`static/`** | Archivos estáticos del proyecto (`css/styles.css` con la hoja de estilos oscura). |
| **`docs/img/`** | Evidencias visuales organizadas en `docs/img/reporte/` y `docs/img/guia/` referenciadas por los entregables Markdown. |
| **`.github/workflows/ci.yml`** | Pipeline de Integración Continua (GitHub Actions) que ejecuta las pruebas unitarias contra PostgreSQL 15. |
| **`Dockerfile`** | Receta de construcción de la imagen web (`python:3.11-slim`, instalación de `netcat-traditional` y dependencias Python). |
| **`compose.yaml`** | Orquestación de los servicios `techcore_db` y `techcore_web`, red interna, *healthcheck* de PostgreSQL y volúmenes persistentes. |
| **`entrypoint.sh`** | Script de arranque automático (`LF`, permiso `+x`): espera a PostgreSQL (`nc -z`), aplica migraciones, recolecta estáticos, ejecuta `seed_data` e inicia Gunicorn. |
| **`requirements.txt`** | Dependencias de Python (`Django`, `psycopg2-binary`, `gunicorn`, `whitenoise`, `Pillow`). |
| **`.env.example`** | Plantilla pública de variables de entorno (sin credenciales reales). |
| **`.gitignore` / `.gitattributes` / `.dockerignore`** | Exclusiones de Git (`.env`, `.venv/`, `__pycache__/`, `db.sqlite3`, etc.), garantía de finales de línea `LF` para scripts `.sh` y exclusiones de construcción Docker. |
| **`README.md`, `SHZA_1913151_reporte.md`, `SHZA_1913151_guia.md`** | Documentación operativa del repositorio, reporte técnico final y guía de estudio auditada. |

---

## 6. Modelo de Servicio y de Despliegue en la Nube (NIST SP 800-145)

### 6.1 Clasificación según NIST SP 800-145

* **Modelo de Servicio:**
  * **Infraestructura base (IaaS / CaaS portable):** En su configuración actual con `compose.yaml`, `pc_store` se despliega sobre una máquina virtual Linux o servidor anfitrión con motor Docker, lo que corresponde a **IaaS** (*Infrastructure as a Service*) cuando se aloja en instancias como AWS EC2, DigitalOcean Droplets o Azure VMs (el equipo administra desde el sistema operativo y la red hasta los contenedores).
  * **Evolución a PaaS de Contenedores:** Gracias a que la aplicación está empaquetada en una imagen OCI estándar (`Dockerfile`) y desacoplada por variables de entorno, puede migrarse sin modificar el código hacia un **PaaS** (*Platform as a Service*) de contenedores como Google Cloud Run o AWS App Runner combinado con una base de datos administrada (RDS / Cloud SQL).
* **Modelo de Despliegue:**
  * **Nube Pública** para operación comercial en sucursal o acceso multi-ubicación bajo esquema de pago por uso de infraestructura virtualizada.
  * **Nube Privada o Híbrida** si la tienda decide ejecutar el contenedor web y la base de datos en un servidor local propio (Nube Privada *on-premise*) enviando únicamente respaldos cifrados y réplicas de solo lectura hacia almacenamiento externo en la nube.

### 6.2 Arquitectura Propuesta para Despliegue Productivo en la Nube

Para llevar `pc_store` de un entorno local de demostración a un entorno productivo seguro en **AWS EC2** o **DigitalOcean**:

1. **Proxy Inverso con Terminación TLS/HTTPS:** Colocar **Nginx** (o Caddy/Traefik) frente a Gunicorn escuchando en los puertos `80`/`443` con certificados TLS automatizados (Let's Encrypt) para cifrar credenciales de inicio de sesión y transacciones del POS, redirigiendo el tráfico interno hacia `techcore_web:8000` sin exponer Gunicorn directamente a Internet.
2. **Aislamiento de Red de Base de Datos:** Eliminar el mapeo público de puertos de PostgreSQL hacia el host y mantener `techcore_db` exclusivamente en una red Docker privada (o usar PostgreSQL administrado en subred privada), accesible solo para el contenedor de aplicación.
3. **Endurecimiento de Configuración y Secretos:** Configurar `DJANGO_DEBUG=False`, una `DJANGO_SECRET_KEY` aleatoria de alta entropía, `ALLOWED_HOSTS` restringido al dominio real, y desactivar `--reload` en Gunicorn para producción.
4. **Respaldos Automatizados de Volúmenes:** Programar tareas diarias (`cron` / systemd timer) que ejecuten `pg_dump` comprimido y cifrado del volumen `postgres_data` y sincronización de `media_volume`, almacenando copias fuera del servidor principal (p. ej. AWS S3 / DigitalOcean Spaces) con pruebas periódicas de restauración.

---

## 7. Control de Versiones, Pruebas Unitarias y Pipeline CI/CD

### 7.1 Control de Versiones y Publicación en GitHub

![Figura 7. Repositorio oficial de pc_store publicado en GitHub](docs/img/reporte/fig07_repositorio_github.png)
*Figura 7. Evidencia visual: Repositorio oficial publicado en GitHub (`Zuriel-Alexander/pc_store`).*

Para respaldar y entregar el código fuente se aplicó un flujo ordenado con **Git**:

| Etapa | Acción realizada |
| :--- | :--- |
| **Inicialización y sincronización** | Creación del repositorio con `git init` y trabajo sobre la rama `main` enlazada a `origin`. |
| **Protección de credenciales** | `.gitignore` excluye `.env`, `.venv/`, `__pycache__/`, `db.sqlite3` y archivos temporales; se versiona `.env.example` como plantilla pública. |
| **Compatibilidad multiplataforma** | `.gitattributes` fuerza `eol=lf` en scripts `*.sh` y `git update-index --chmod=+x entrypoint.sh` registra el modo ejecutable `100755`. |
| **Commits granulares** | Historial limpio separado por responsabilidad (orquestación Docker, endpoints JSON y test, pipeline CI, documentación y evidencias) publicado en `https://github.com/Zuriel-Alexander/pc_store`. |

### 7.2 Suite de Pruebas Unitarias Automatizadas (20 Tests)

El proyecto cuenta con **20 pruebas unitarias** distribuidas entre ambos dominios de negocio (`inventario/tests.py` y `ventas/tests.py`), validadas tanto en entorno local como en el pipeline de CI contra PostgreSQL:

| Módulo | Clase de pruebas | Cantidad | Cobertura verificada |
| :--- | :--- | :---: | :--- |
| **`inventario`** | `InventarioModelTests` | 2 | Cálculo automático de `estado_stock` / `badge_class` (`Disponible`, `Stock bajo`, `Agotado`) y unicidad de código `SKU` (`IntegrityError`). |
| **`inventario`** | `InventarioViewsTests` | 8 | Filtros de disponibilidad, búsqueda textual, ordenamiento, métricas agregadas del Dashboard, borrado físico sin ventas, baja lógica con historial (`activo = False`), alta rápida con costo al $75\%$, rechazo de SKU duplicado y **`test_api_productos_json`** (HTTP `200`, `application/json`, exclusión de inactivos y resumen). |
| **`ventas`** | `VentasLogicTests` | 6 | Descuento atómico de stock, rechazo ante stock insuficiente sin alterar bodega, ventas multilínea, *rollback* completo si falla una línea, rechazo de carrito vacío / cantidad $\le 0$ / producto inexistente, y protección de rutas por `@login_required`. |
| **`ventas`** | `PuntoVentaFlowTests` | 4 | Validación de stock al agregar al carrito de sesión, flujo completo de compra y vaciado de carrito en POS, venta rápida desde Dashboard y renderizado de historial y recibo detallado. |
| **Total** | | **20** | **Cobertura de modelos, vistas SSR, API JSON, POS atómico e historial protegido.** |

### 7.3 Pipeline de Integración Continua (`.github/workflows/ci.yml`)

Cada `push` o `pull_request` hacia la rama `main` dispara automáticamente el flujo de **GitHub Actions** definido en `.github/workflows/ci.yml`:

1. **Entorno:** Runner `ubuntu-latest` con contenedor de servicio `postgres:15-alpine` y *healthcheck* (`pg_isready`).
2. **Preparación:** Descarga del repositorio (`actions/checkout@v4`), instalación de Python 3.11 (`actions/setup-python@v5` con caché de `pip`) e instalación de `requirements.txt`.
3. **Espera activa de BD:** Script en Python con `psycopg2` que verifica conectividad real hacia PostgreSQL (`127.0.0.1:5432`).
4. **Verificación y Pruebas:** Ejecuta `python manage.py check`, `python manage.py makemigrations --check --dry-run` (asegura que no existan migraciones olvidadas) y `python manage.py test --verbosity=2` corriendo los **20 tests** sobre PostgreSQL 15.

---

## 8. Manual de Instalación, Ejecución y Evidencias por Sistema Operativo

Guía paso a paso para clonar y ejecutar el proyecto desde cero en **Windows, Linux y macOS**.

### 8.1 Prerrequisitos

* **Git:** instalado y disponible en la terminal (`git --version`).
* **Docker Desktop:** instalado y **en ejecución** en Windows, Linux o macOS (`docker compose version`).

### 8.2 Clonación del Repositorio

```powershell
# Windows (PowerShell o CMD): ir a la carpeta de escritorio antes de clonar
cd $HOME\Desktop
git clone https://github.com/Zuriel-Alexander/pc_store.git
cd pc_store
```

```bash
# Linux y macOS (Bash / Zsh): ir al directorio personal (~) antes de clonar
cd ~
git clone https://github.com/Zuriel-Alexander/pc_store.git
cd pc_store
```

![Figura 8. Clonación del repositorio en terminal](docs/img/reporte/fig08_clonacion_terminal.png)
*Figura 8. Evidencia visual: Terminal tras clonar el repositorio `pc_store`.*

### 8.3 Configuración de Variables de Entorno (`.env`) por Sistema Operativo

Crea el archivo `.env` a partir de la plantilla `.env.example` y, si hace falta, ajusta las credenciales de PostgreSQL y de Django:

```powershell
# Windows (CMD / PowerShell)
copy .env.example .env
```

```bash
# Linux / macOS (Bash / Zsh)
cp .env.example .env
```

![Figura 9a. Comando de creación del archivo .env](docs/img/reporte/fig09a_env_comando.png)
![Figura 9b. Archivo .env configurado en el proyecto](docs/img/reporte/fig09b_env_archivo.png)
*Figura 9. Evidencia visual: Creación y configuración del archivo `.env` a partir de `.env.example`.*

### 8.4 Despliegue con Docker Compose (Windows / Linux / macOS)

```bash
docker compose up --build
```

El arranque definido en `compose.yaml` y `entrypoint.sh` es completamente automático:
1. **Imágenes y red:** Descarga de `python:3.11-slim` y `postgres:15-alpine`, construcción de la imagen `techcore_web`, creación de la red interna y de los tres volúmenes persistentes.
2. **Healthcheck:** `techcore_db` debe reportar estado saludable en el puerto `5432` antes de iniciar el servicio web.
3. **Preparación:** Ejecución automática de `migrate --noinput`, `collectstatic --noinput` y `seed_data` (catálogo inicial sin duplicar datos).
4. **Servidor:** `Gunicorn` queda escuchando en el puerto `8000`.

![Figura 10. Docker Desktop con los contenedores activos](docs/img/reporte/fig10_docker_desktop.png)
*Figura 10. Evidencia visual: Docker Desktop con los contenedores `techcore_db` y `techcore_web` en ejecución.*

### 8.5 Acceso, Endpoints de API y Credenciales

| Recurso | URL / Valor |
| :--- | :--- |
| **Aplicación Web (Login / Dashboard / POS)** | `http://localhost:8000/` |
| **Panel Administrativo (Django Admin)** | `http://localhost:8000/admin/` |
| **API JSON: Catálogo y Métricas** | `http://localhost:8000/api/productos/` |
| **API JSON: Estado del Servicio** | `http://localhost:8000/api/estado/` |
| **Usuario administrador (`seed_data`)** | `admin` |
| **Contraseña inicial (pruebas)** | `admin123` |

![Figura 11. Dashboard principal tras iniciar sesión en localhost:8000](docs/img/reporte/fig11_dashboard_acceso.png)
*Figura 11. Evidencia visual: Dashboard principal en `http://localhost:8000/` tras iniciar sesión.*

### 8.6 Ejecución de Pruebas Unitarias y Control del Entorno

```bash
# Verificar estado de los contenedores
docker compose ps

# Ejecutar las 20 pruebas unitarias automatizadas contra PostgreSQL
docker compose exec web python manage.py test

# Ver los logs del servidor web en tiempo real
docker compose logs -f web

# Apagar el entorno conservando los datos en volúmenes (postgres_data)
docker compose down
```

![Figura 12. Terminal mostrando la ejecución exitosa de la suite de pruebas unitarias](docs/img/reporte/fig12_pruebas_unitarias.png)
*Figura 12. Evidencia visual: Terminal ejecutando la suite de pruebas unitarias (`OK`). Nota: La captura corresponde a la iteración inicial de 19 pruebas; tras añadir `test_api_productos_json`, la suite actual ejecuta **20 pruebas unitarias**.*

---

## 9. Declaración de Código de Terceros y Referencias Bibliográficas

### 9.1 Declaración de Componentes, Librerías y Herramientas de Terceros

Todo el código del proyecto (`inventario/`, `ventas/`, `config/`, plantillas HTML y `entrypoint.sh`) fue desarrollado para `pc_store` usando las siguientes librerías y herramientas de terceros:

| Componente / Herramienta | Versión / Origen | Licencia | Uso en `pc_store` |
| :--- | :--- | :--- | :--- |
| **Python** | `3.11-slim` (PSF) | PSF License | Lenguaje de programación base del backend y scripts de pruebas. |
| **Django** | `>=5.0, <5.2` | BSD-3-Clause | Framework web MVT, ORM, migraciones, sesiones, seguridad CSRF/Auth y `JsonResponse`. |
| **PostgreSQL** | `15-alpine` | PostgreSQL License | Motor de base de datos relacional ACID y bloqueo transaccional por fila. |
| **psycopg2-binary** | `>=2.9.9` | LGPL-3.0 | Adaptador oficial de conexión entre Python/Django y PostgreSQL. |
| **Gunicorn** | `>=21.2.0` | MIT | Servidor HTTP WSGI concurrente dentro del contenedor `techcore_web`. |
| **WhiteNoise** | `>=6.6.0` | MIT | Middleware WSGI (`WhiteNoiseMiddleware`) para servir archivos estáticos (`styles.css`) bajo Gunicorn con `DJANGO_DEBUG=False`. |
| **Pillow** | `>=10.2.0` | HPND | Procesamiento y validación de imágenes (`ImageField`) en el catálogo de productos. |
| **Bootstrap & Bootstrap Icons** | `5.3.3` / `1.11.3` (CDN) | MIT | Sistema de cuadrícula responsiva, tema oscuro, modales, alertas e iconografía. |
| **Docker & Docker Compose** | Docker Engine / Compose v2 | Apache-2.0 | Contenerización, aislamiento de red, *healthchecks* y gestión de volúmenes persistentes. |
| **GitHub Actions (`checkout@v4`, `setup-python@v5`)** | GitHub | MIT | Ejecución automatizada del pipeline CI contra PostgreSQL 15. |
| **Herramientas de IA generativa** | Asistencia en refactorización y auditoría | Uso académico declarado | Apoyo en documentación técnica (docstrings y guías Markdown), auditoría matemática y estructuración de pruebas unitarias, revisado y validado íntegramente por el autor. |

### 9.2 Referencias Bibliográficas (Formato APA 7)

* Django Software Foundation. (2024). *Django documentation (Version 5.1)*. [https://docs.djangoproject.com/en/5.1/](https://docs.djangoproject.com/en/5.1/)
* Docker Inc. (2024). *Docker Compose specification and CLI reference*. [https://docs.docker.com/compose/](https://docs.docker.com/compose/)
* Grubor, S. (2017). *Deployment with Docker: Apply continuous integration models, deploy applications quicker, and scale at large by putting Docker to work*. Packt Publishing.
* Mell, P., & Grance, T. (2011). *The NIST definition of cloud computing* (NIST Special Publication 800-145). National Institute of Standards and Technology. [https://doi.org/10.6028/NIST.SP.800-145](https://doi.org/10.6028/NIST.SP.800-145)
* PostgreSQL Global Development Group. (2024). *PostgreSQL 15 documentation: Explicit locking and transaction isolation*. [https://www.postgresql.org/docs/15/](https://www.postgresql.org/docs/15/)

---

## 10. Conclusiones y Glosario Técnico

### 10.1 Conclusión Técnica

Con **`pc_store` (TechCore)** se resolvió la seguridad de los cobros centralizando toda la lógica de venta en `procesar_venta()`: al bloquear las filas con `select_for_update()` en orden de clave primaria y validar el stock dentro de `transaction.atomic()`, cualquier error revierte toda la operación y evita ventas con existencias negativas, incluso con varios cajeros trabajando al mismo tiempo. Las llaves foráneas con `ON DELETE PROTECT`, el precio congelado en `DetalleVenta` y la baja lógica (`activo = False`) mantienen completo el historial de tickets.

Del lado de la portabilidad, `compose.yaml`, `entrypoint.sh` (con saltos `LF` y permisos `+x`) y `.env.example` permiten levantar el entorno completo en Windows, Linux o macOS con `docker compose up --build`, con sus estilos estáticos servidos vía WhiteNoise en modo no-debug, endpoints JSON activos (`/api/productos/` y `/api/estado/`), **20 pruebas unitarias** y validación automática en GitHub Actions.

### 10.2 Glosario Técnico

| Término | Definición |
| :--- | :--- |
| **HTTP** | Protocolo de comunicación entre navegador/cliente y servidor basado en peticiones (`GET`, `POST`) y respuestas con códigos de estado (`200`, `302`, `404`, etc.). |
| **WSGI** | Estándar de interfaz en Python que conecta un servidor web concurrente (Gunicorn) con una aplicación web (Django). |
| **MVT** | *Modelo - Vista - Template*: patrón arquitectónico de Django. El Modelo define los datos, la Vista procesa la petición y el Template genera la salida HTML. |
| **SSR** | *Server-Side Rendering*: el servidor construye y entrega páginas HTML completas al navegador en lugar de delegar todo el renderizado al cliente. |
| **API REST / JSON** | Interfaz web que expone recursos estructurados en formato ligero JSON (`application/json`) consumibles por otros sistemas o scripts. |
| **ORM** | Mapeo Objeto-Relacional: permite consultar y modificar la base de datos con clases y métodos de Python generando SQL parametrizado seguro. |
| **ACID** | Propiedades de una transacción confiable en bases de datos: *Atomicidad*, *Consistencia*, *Aislamiento* (*Isolation*) y *Durabilidad*. |
| **`select_for_update`** | Método del ORM que emite `SELECT ... FOR UPDATE` para bloquear filas hasta que concluya la transacción y evitar condiciones de carrera. |
| **Contenedor / Volumen** | **Contenedor:** entorno aislado que empaqueta una aplicación con sus dependencias. **Volumen:** almacenamiento administrado por Docker que persiste datos al apagar o recrear contenedores. |
| **CI/CD** | Integración Continua y Entrega/Despliegue Continuo: automatización de pruebas y validaciones en cada cambio del repositorio (GitHub Actions). |
