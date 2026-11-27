"""FICHA DE PRESENTACIÓN DEL MÓDULO DE INVENTARIO.

Le dice a Django cómo se llama este módulo ("inventario") y con qué título
amigable mostrarlo en el panel de administración.
"""
from django.apps import AppConfig


class InventarioConfig(AppConfig):
    """Datos de identificación del módulo de inventario dentro de la tienda."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'inventario'
    verbose_name = 'Inventario y Componentes'
