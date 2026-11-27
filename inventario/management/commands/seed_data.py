"""CARGA INICIAL DE EJEMPLO (el comando `manage.py seed_data`).

Cuando la tienda se instala por primera vez, la base de datos está vacía.
Este archivo la llena con datos de muestra para poder probar el sistema de
inmediato: un usuario administrador, categorías, marcas, productos, tres PCs
armadas y una primera venta de ejemplo.

Es seguro ejecutarlo varias veces (por ejemplo, cada vez que enciende Docker):
antes de crear algo, revisa si ya existe para no duplicar ni borrar lo que
el usuario haya agregado después.
"""
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from inventario.models import Categoria, ComputadoraArmada, Marca, Producto
from ventas.models import DetalleVenta, Venta


class Command(BaseCommand):
    """Llena la tienda con datos de demostración si todavía no existen."""

    help = "Carga datos iniciales de prueba (superusuario, categorías, marcas, productos y PCs armadas)"

    def handle(self, *args, **options):
        """Paso a paso: crea el usuario admin, el catálogo, las PCs armadas y una venta de muestra."""
        # Paso 1: crear el usuario administrador de prueba (admin / admin123) si aún no existe.
        admin_user = User.objects.filter(username='admin').first()
        if admin_user is None:
            admin_user = User.objects.create_superuser('admin', 'admin@techcore.local', 'admin123')
            self.stdout.write(self.style.SUCCESS("Superusuario creado: admin / admin123"))

        # Paso 2: crear las categorías básicas de la tienda (tipos de piezas y equipos).
        categorias_data = [
            ("Procesadores", "CPUs AMD Ryzen e Intel Core para escritorio"),
            ("Tarjetas Gráficas", "GPUs dedicadas NVIDIA GeForce y AMD Radeon"),
            ("Memoria RAM", "Módulos DDR4 y DDR5 de alto rendimiento"),
            ("Almacenamiento", "Unidades SSD NVMe M.2 y discos duros SATA"),
            ("Fuentes de Poder", "PSUs certificadas 80 Plus Bronze y Gold"),
            ("Tarjetas Madre", "Motherboards socket AM4, AM5 y LGA1700"),
            ("Gabinetes", "Chasis ATX y Micro-ATX con flujo de aire optimizado"),
            ("Computadoras Armadas", "Equipos completos ensamblados y listos para usar"),
        ]
        cats = {}
        for nombre, desc in categorias_data:
            cat, _ = Categoria.objects.get_or_create(nombre=nombre, defaults={'descripcion': desc})
            cats[nombre] = cat

        # Paso 3: crear las marcas más comunes de componentes (y la marca propia de la tienda: TechCore).
        marcas_data = [
            "AMD", "Intel", "NVIDIA", "ASUS", "MSI", "Gigabyte",
            "Corsair", "Kingston", "Samsung", "WD", "Cooler Master", "NZXT", "TechCore"
        ]
        marcas = {}
        for m_nombre in marcas_data:
            marca, _ = Marca.objects.get_or_create(nombre=m_nombre, defaults={'descripcion': f'Fabricante oficial {m_nombre}'})
            marcas[m_nombre] = marca

        # Paso 4: registrar los productos de muestra con su código (SKU), precios y existencias en bodega.
        # Incluye productos disponibles, con stock bajo y agotados para poder ver todos los estados.
        productos_data = [
            ("CPU-R5-5600", "AMD Ryzen 5 5600 6-Core 3.5GHz", "AMD", "Procesadores", "1750.00", "2290.00", 8, 3),
            ("CPU-R7-5700X", "AMD Ryzen 7 5700X 8-Core 16-Thread", "AMD", "Procesadores", "2600.00", "3450.00", 6, 3),
            ("CPU-I5-12400F", "Intel Core i5-12400F 6-Core LGA1700", "Intel", "Procesadores", "1900.00", "2490.00", 5, 2),
            ("GPU-RTX-4060", "NVIDIA GeForce RTX 4060 8GB GDDR6", "NVIDIA", "Tarjetas Gráficas", "5200.00", "6590.00", 3, 4),
            ("GPU-RX-7600", "AMD Radeon RX 7600 8GB GDDR6", "AMD", "Tarjetas Gráficas", "4300.00", "5490.00", 7, 3),
            ("GPU-RTX-4060TI", "NVIDIA GeForce RTX 4060 Ti 8GB", "ASUS", "Tarjetas Gráficas", "6900.00", "8490.00", 2, 3),
            ("RAM-KF-16G", "Kingston Fury Beast 16GB DDR4 3200MHz", "Kingston", "Memoria RAM", "480.00", "690.00", 15, 5),
            ("RAM-CV-16G", "Corsair Vengeance LPX 16GB DDR4 3200MHz", "Corsair", "Memoria RAM", "510.00", "720.00", 10, 4),
            ("RAM-KF-32G", "Kingston Fury Beast 32GB (2x16GB) DDR4 3600MHz", "Kingston", "Memoria RAM", "980.00", "1390.00", 6, 3),
            ("SSD-KNV2-1TB", "Kingston NV2 1TB NVMe PCIe 4.0 M.2", "Kingston", "Almacenamiento", "890.00", "1190.00", 12, 4),
            ("SSD-SAM980-1TB", "Samsung 980 1TB NVMe M.2", "Samsung", "Almacenamiento", "1150.00", "1550.00", 4, 4),
            ("HDD-WDB-1TB", "WD Blue 1TB SATA 7200RPM", "WD", "Almacenamiento", "650.00", "890.00", 0, 3),
            ("PSU-COR-650", "Corsair CV650 650W 80+ Bronze", "Corsair", "Fuentes de Poder", "950.00", "1290.00", 8, 3),
            ("PSU-CM-650", "Cooler Master MWE 650W 80+ Bronze V2", "Cooler Master", "Fuentes de Poder", "920.00", "1250.00", 5, 3),
            ("MB-ASUS-B550", "ASUS PRIME B550M-A AC WiFi AM4", "ASUS", "Tarjetas Madre", "1650.00", "2190.00", 6, 2),
            ("MB-MSI-B550", "MSI PRO B550M-VC WiFi AM4", "MSI", "Tarjetas Madre", "1750.00", "2290.00", 5, 2),
            ("MB-GIG-B660", "Gigabyte B660M DS3H DDR4 LGA1700", "Gigabyte", "Tarjetas Madre", "1600.00", "2150.00", 3, 3),
            ("GAB-NZXT-H5", "NZXT H5 Flow ATX Mid-Tower Cristal Templado", "NZXT", "Gabinetes", "1350.00", "1790.00", 4, 2),
            ("PC-GAMER-R5-4060", "PC Gamer Ryzen 5 5600 + RTX 4060", "TechCore", "Computadoras Armadas", "11500.00", "14490.00", 3, 2),
            ("PC-GAMER-R7-7600", "PC Gamer Ryzen 7 5700X + RX 7600", "TechCore", "Computadoras Armadas", "12200.00", "15290.00", 4, 2),
            ("PC-GAMER-I5-4060", "PC Gaming Intel Core i5-12400F + RTX 4060", "TechCore", "Computadoras Armadas", "11800.00", "14890.00", 2, 2),
        ]

        for sku, nombre, m_key, c_key, p_compra, p_venta, stock, s_min in productos_data:
            Producto.objects.get_or_create(
                sku=sku,
                defaults={
                    'nombre': nombre,
                    'marca': marcas[m_key],
                    'categoria': cats[c_key],
                    'descripcion': f"{nombre} original con garantía de tienda TechCore.",
                    'precio_compra': Decimal(p_compra),
                    'precio_venta': Decimal(p_venta),
                    'stock': stock,
                    'stock_minimo': s_min,
                    'activo': True,
                }
            )

        # Paso 5: anotar la ficha técnica (procesador, gráfica, RAM, etc.) de las 3 PCs armadas.
        pcs_specs = [
            (
                "PC-GAMER-R5-4060",
                "AMD Ryzen 5 5600 (6 núcleos / 12 hilos)",
                "NVIDIA GeForce RTX 4060 8GB GDDR6",
                "16GB DDR4 3200MHz Kingston Fury (2x8GB)",
                "1TB SSD NVMe Kingston NV2 PCIe 4.0",
                "ASUS PRIME B550M-A AC",
                "Corsair CV650 650W 80+ Bronze",
                "ATX Mid-Tower con 4 ventiladores ARGB y malla frontal",
                "Ideal para gaming en 1080p Ultra y streaming con DLSS 3."
            ),
            (
                "PC-GAMER-R7-7600",
                "AMD Ryzen 7 5700X (8 núcleos / 16 hilos)",
                "AMD Radeon RX 7600 8GB GDDR6",
                "32GB DDR4 3600MHz Dual Channel",
                "1TB SSD NVMe PCIe 4.0",
                "MSI PRO B550M-VC WiFi",
                "Cooler Master MWE 650W 80+ Bronze",
                "NZXT H5 Flow Negro",
                "Excelente estación para multitarea pesada, edición, streaming y gaming competitivo."
            ),
            (
                "PC-GAMER-I5-4060",
                "Intel Core i5-12400F 4.4GHz Turbo",
                "NVIDIA GeForce RTX 4060 8GB GDDR6",
                "16GB DDR4 3200MHz Corsair Vengeance",
                "1TB SSD NVMe Samsung 980",
                "Gigabyte B660M DS3H DDR4",
                "Corsair CV650 650W 80+ Bronze",
                "Gabinete ATX Cristal Templado Airflow",
                "Equilibrio perfecto para arquitectura, programación e inteligencia artificial ligera."
            ),
        ]

        for sku, cpu, gpu, ram, ssd, mb, psu, gab, notas in pcs_specs:
            prod = Producto.objects.get(sku=sku)
            ComputadoraArmada.objects.get_or_create(
                producto=prod,
                defaults={
                    'procesador': cpu,
                    'tarjeta_grafica': gpu,
                    'memoria_ram': ram,
                    'almacenamiento': ssd,
                    'tarjeta_madre': mb,
                    'fuente_poder': psu,
                    'gabinete': gab,
                    'descripcion_especificaciones': notas,
                }
            )

        # Paso 6: si todavía no hay ninguna venta, crear una de ejemplo para que el historial no se vea vacío.
        if Venta.objects.count() == 0:
            p1 = Producto.objects.get(sku="CPU-R5-5600")
            p2 = Producto.objects.get(sku="RAM-KF-16G")
            subtotal = p1.precio_venta + (p2.precio_venta * 2)
            v1 = Venta.objects.create(
                usuario=admin_user,
                cliente_nota="Cliente Mostrador - Armado Básico",
                subtotal=subtotal,
                total=subtotal,
                estado="Completada"
            )
            DetalleVenta.objects.create(venta=v1, producto=p1, cantidad=1, precio_unitario=p1.precio_venta, subtotal=p1.precio_venta)
            DetalleVenta.objects.create(venta=v1, producto=p2, cantidad=2, precio_unitario=p2.precio_venta, subtotal=p2.precio_venta * 2)

        self.stdout.write(self.style.SUCCESS("Datos iniciales verificados y cargados con éxito."))
