"""FICHA DE PRESENTACIÓN DEL MÓDULO DE VENTAS.

Le dice a Django cómo se llama este módulo ("ventas") y con qué título
amigable mostrarlo en el panel de administración.
"""
from django.apps import AppConfig


class VentasConfig(AppConfig):
    """Datos de identificación del módulo de ventas y caja dentro de la tienda."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ventas'
    verbose_name = 'Punto de Venta e Historial'
