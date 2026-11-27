"""MODELOS DEL INVENTARIO (la "bodega" de la tienda).

Un modelo es la descripción de una "ficha" que se guarda en la base de datos.
Aquí están las fichas de: Categorías, Marcas, Productos y Computadoras Armadas.
"""
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Categoria(models.Model):
    """Es el "tipo" de producto: Procesadores, Memoria RAM, Gabinetes, etc.

    Sirve para ordenar la bodega y para filtrar productos en el catálogo.
    """

    nombre = models.CharField(max_length=100, unique=True, verbose_name="Nombre de Categoría")
    descripcion = models.TextField(blank=True, verbose_name="Descripción")
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de creación")

    class Meta:
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"
        ordering = ['nombre']

    def __str__(self):
        """Texto que se muestra cuando se menciona la categoría: su nombre."""
        return self.nombre


class Marca(models.Model):
    """Es el fabricante del producto: AMD, Kingston, ASUS, etc.

    Sirve para saber quién hizo cada pieza y para filtrar el catálogo por marca.
    """

    nombre = models.CharField(max_length=100, unique=True, verbose_name="Nombre de Marca")
    descripcion = models.TextField(blank=True, verbose_name="Descripción")
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de creación")

    class Meta:
        verbose_name = "Marca"
        verbose_name_plural = "Marcas"
        ordering = ['nombre']

    def __str__(self):
        """Texto que se muestra cuando se menciona la marca: su nombre."""
        return self.nombre


class Producto(models.Model):
    """Cada cosa que la tienda puede vender: una pieza suelta o una PC completa.

    Guarda el código (SKU), el precio al que se compró, el precio al que se vende
    y cuántas piezas hay en la bodega (stock). También guarda el "stock mínimo":
    cuando quedan esas piezas o menos, el sistema avisa que ya hay que resurtir.

    Protección importante: no se puede borrar una marca o categoría que tenga
    productos (PROTECT), para no perder el catálogo por accidente.
    """

    sku = models.CharField(max_length=50, unique=True, verbose_name="Código SKU")
    nombre = models.CharField(max_length=200, verbose_name="Nombre del Producto")
    marca = models.ForeignKey(Marca, on_delete=models.PROTECT, related_name='productos', verbose_name="Marca")
    categoria = models.ForeignKey(
        Categoria, on_delete=models.PROTECT, related_name='productos', verbose_name="Categoría"
    )
    descripcion = models.TextField(blank=True, verbose_name="Descripción")
    precio_compra = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name="Precio de Compra"
    )
    precio_venta = models.DecimalField(
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name="Precio de Venta"
    )
    stock = models.PositiveIntegerField(default=0, verbose_name="Stock Actual")
    stock_minimo = models.PositiveIntegerField(default=5, verbose_name="Stock Mínimo")
    imagen = models.ImageField(upload_to='productos/', blank=True, null=True, verbose_name="Imagen")
    activo = models.BooleanField(default=True, verbose_name="Activo")
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")
    fecha_actualizacion = models.DateTimeField(auto_now=True, verbose_name="Última Actualización")

    class Meta:
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        ordering = ['nombre']

    def __str__(self):
        """Texto que se muestra al mencionar el producto: [SKU] Nombre."""
        return f"[{self.sku}] {self.nombre}"

    def _nivel_stock(self):
        """Revisa cuántas piezas quedan y lo resume en un número.

        0 = ya no hay, 1 = quedan pocas (hay que resurtir), 2 = hay suficientes.
        Las demás funciones de estado usan este número para no repetir la cuenta.
        """
        if self.stock == 0:
            return 0
        return 1 if self.stock <= self.stock_minimo else 2

    @property
    def estado_stock(self):
        """Devuelve la palabra que ve el usuario: "Agotado", "Stock bajo" o "Disponible"."""
        return ("Agotado", "Stock bajo", "Disponible")[self._nivel_stock()]

    @property
    def badge_class(self):
        """Devuelve el color de la etiqueta del estado: rojo, amarillo o verde."""
        return ("bg-danger", "bg-warning text-dark", "bg-success")[self._nivel_stock()]

    @property
    def es_computadora_armada(self):
        """Responde sí/no: ¿este producto es una PC completa con ficha técnica?

        Se usa para mostrar el ícono de computadora y sus especificaciones.
        """
        return hasattr(self, 'especificaciones_pc')


class ComputadoraArmada(models.Model):
    """La "ficha técnica" de una PC completa que la tienda ensambla.

    Cada PC armada es también un Producto (para poder venderla), y aquí se
    anota de qué piezas está hecha: procesador, tarjeta gráfica, memoria, etc.
    Si se borra el producto, su ficha técnica se borra con él.
    """

    producto = models.OneToOneField(
        Producto, on_delete=models.CASCADE,
        related_name='especificaciones_pc', verbose_name="Producto Base"
    )
    procesador = models.CharField(max_length=150, verbose_name="Procesador (CPU)")
    tarjeta_grafica = models.CharField(max_length=150, verbose_name="Tarjeta Gráfica (GPU)")
    memoria_ram = models.CharField(max_length=150, verbose_name="Memoria RAM")
    almacenamiento = models.CharField(max_length=150, verbose_name="Almacenamiento")
    tarjeta_madre = models.CharField(max_length=150, verbose_name="Tarjeta Madre (Motherboard)")
    fuente_poder = models.CharField(max_length=150, verbose_name="Fuente de Poder (PSU)")
    gabinete = models.CharField(max_length=150, verbose_name="Gabinete")
    descripcion_especificaciones = models.TextField(blank=True, verbose_name="Notas / Rendimiento Estimado")

    class Meta:
        verbose_name = "Computadora Armada"
        verbose_name_plural = "Computadoras Armadas"

    def __str__(self):
        """Texto que se muestra al mencionar la ficha: "Especificaciones: nombre de la PC"."""
        return f"Especificaciones: {self.producto.nombre}"
