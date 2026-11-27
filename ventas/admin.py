"""PANEL DE ADMINISTRACIÓN (/admin/) para las ventas.

Permite al dueño revisar, buscar y filtrar los tickets de venta y sus renglones.
"""
from django.contrib import admin

from .models import DetalleVenta, Venta


class DetalleVentaInline(admin.TabularInline):
    """Muestra los renglones del ticket dentro de la misma pantalla de la venta."""

    model = DetalleVenta
    extra = 0
    readonly_fields = ('subtotal',)


@admin.register(Venta)
class VentaAdmin(admin.ModelAdmin):
    """Lista de ventas con filtros por estado, fecha y vendedor, y buscador por folio o cliente."""

    list_display = ('id', 'fecha', 'usuario', 'cliente_nota', 'subtotal', 'total', 'estado')
    list_filter = ('estado', 'fecha', 'usuario')
    search_fields = ('id', 'cliente_nota', 'usuario__username')
    list_select_related = ('usuario',)
    inlines = [DetalleVentaInline]


@admin.register(DetalleVenta)
class DetalleVentaAdmin(admin.ModelAdmin):
    """Lista de todos los renglones vendidos, con filtro por categoría y buscador de producto."""

    list_display = ('venta', 'producto', 'cantidad', 'precio_unitario', 'subtotal')
    list_filter = ('producto__categoria',)
    search_fields = ('producto__nombre', 'producto__sku', 'venta__id')
    list_select_related = ('venta', 'producto')
