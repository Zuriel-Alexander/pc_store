"""PANEL DE ADMINISTRACIÓN (/admin/) para el inventario.

Es la "trastienda" que Django genera sola: permite al dueño ver, buscar,
filtrar y corregir categorías, marcas, productos y fichas de PCs armadas.
"""
from django.contrib import admin

from .models import Categoria, ComputadoraArmada, Marca, Producto


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    """Cómo se ve y se busca la lista de categorías en el panel de administración."""

    list_display = ('id', 'nombre', 'descripcion', 'fecha_creacion')
    search_fields = ('nombre', 'descripcion')


@admin.register(Marca)
class MarcaAdmin(admin.ModelAdmin):
    """Cómo se ve y se busca la lista de marcas en el panel de administración."""

    list_display = ('id', 'nombre', 'descripcion', 'fecha_creacion')
    search_fields = ('nombre', 'descripcion')


class ComputadoraArmadaInline(admin.StackedInline):
    """Permite llenar la ficha técnica de la PC en la misma pantalla del producto."""

    model = ComputadoraArmada
    can_delete = True
    extra = 0


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    """Lista de productos con precio, existencias y estado, más filtros y buscador."""

    list_display = (
        'sku', 'nombre', 'marca', 'categoria', 'precio_venta',
        'stock', 'stock_minimo', 'estado_stock', 'activo'
    )
    list_filter = ('categoria', 'marca', 'activo')
    search_fields = ('sku', 'nombre', 'marca__nombre', 'categoria__nombre')
    list_select_related = ('marca', 'categoria')  # Trae marca y categoría de una vez para que la lista cargue rápido
    inlines = [ComputadoraArmadaInline]


@admin.register(ComputadoraArmada)
class ComputadoraArmadaAdmin(admin.ModelAdmin):
    """Lista y buscador de las fichas técnicas de PCs armadas."""

    list_display = ('producto', 'procesador', 'tarjeta_grafica', 'memoria_ram', 'almacenamiento')
    search_fields = ('producto__nombre', 'procesador', 'tarjeta_grafica')
    list_select_related = ('producto',)
