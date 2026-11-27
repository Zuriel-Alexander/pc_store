"""MODELOS DE VENTAS (el "ticket" de cada compra).

Una venta se guarda en dos partes, como un ticket de papel:
  - Venta: el encabezado (quién vendió, a quién, cuándo y el total).
  - DetalleVenta: cada renglón del ticket (qué producto, cuántos y a qué precio).
"""
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models

from inventario.models import Producto


class Venta(models.Model):
    """El encabezado del ticket: vendedor, cliente, fecha, total y si se completó o canceló."""

    ESTADOS = [
        ('Completada', 'Completada'),
        ('Cancelada', 'Cancelada'),
    ]
    # Si algún día se borra al vendedor, la venta se conserva (solo queda sin vendedor).
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Vendedor")
    cliente_nota = models.CharField(max_length=150, blank=True, default="Cliente Mostrador", verbose_name="Cliente / Nota")
    fecha = models.DateTimeField(auto_now_add=True, verbose_name="Fecha y Hora")
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name="Subtotal")
    total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name="Total")
    estado = models.CharField(max_length=20, choices=ESTADOS, default='Completada', verbose_name="Estado")

    class Meta:
        verbose_name = "Venta"
        verbose_name_plural = "Ventas"
        ordering = ['-fecha']

    def __str__(self):
        """Texto que identifica la venta: su folio y su total, por ejemplo "Venta #0003 - $1500"."""
        return f"Venta #{self.id:04d} - ${self.total}"

    @property
    def cantidad_productos(self):
        """Suma cuántas piezas se llevó el cliente en total en esta venta.

        Se usa en el historial de ventas para mostrar "N unidades".
        """
        return sum(d.cantidad for d in self.detalles.all())


class DetalleVenta(models.Model):
    """Un renglón del ticket: qué producto se vendió, cuántas piezas y a qué precio.

    El precio se guarda aquí tal como era el día de la venta, así que si el
    producto cambia de precio después, los tickets viejos no se alteran.
    """

    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name='detalles', verbose_name="Venta")
    # PROTECT: un producto que ya se vendió no se puede borrar, para no dañar el historial de ventas.
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT, related_name='ventas_detalle', verbose_name="Producto")
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)], verbose_name="Cantidad")
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Precio Unitario")
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Subtotal")

    class Meta:
        verbose_name = "Detalle de Venta"
        verbose_name_plural = "Detalles de Venta"

    def save(self, *args, **kwargs):
        """Antes de guardar el renglón, calcula su importe: cantidad × precio de cada pieza."""
        self.subtotal = Decimal(self.cantidad) * self.precio_unitario
        super().save(*args, **kwargs)

    def __str__(self):
        """Texto que identifica el renglón, por ejemplo "Ryzen 5 5600 x2"."""
        return f"{self.producto.nombre} x{self.cantidad}"
