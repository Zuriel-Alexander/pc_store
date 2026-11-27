"""DATOS COMPARTIDOS CON TODAS LAS PÁGINAS.

Un "context processor" es una función que prepara datos que todas las pantallas
pueden usar sin pedirlos una por una. Aquí se preparan los números de la barra
de arriba del sistema (cuántos productos hay, cuántos con existencias, cuántas ventas).
"""
from django.db.models import Count, Q

from ventas.models import Venta

from .models import Producto


def metricas_globales(request):
    """Cuenta productos activos, productos con existencias y ventas hechas.

    Estos tres números se ven en la barra superior de todas las pantallas.
    Si la base de datos todavía no está lista (por ejemplo, al instalar por
    primera vez), muestra ceros en vez de romper la página.
    """
    try:
        # Una sola consulta cuenta los productos activos y los que tienen existencias.
        conteos = Producto.objects.filter(activo=True).aggregate(
            total=Count('pk'),
            en_stock=Count('pk', filter=Q(stock__gt=0)),
        )
        total_componentes, en_stock = conteos['total'], conteos['en_stock']
        ventas_realizadas = Venta.objects.count()
    except Exception:
        total_componentes = en_stock = ventas_realizadas = 0

    return {
        'nav_total_componentes': total_componentes,
        'nav_en_stock': en_stock,
        'nav_ventas_realizadas': ventas_realizadas,
    }
