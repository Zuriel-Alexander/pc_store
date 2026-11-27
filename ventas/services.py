"""LÓGICA DE COBRO: registrar una venta de forma segura.

Aquí vive la parte más delicada de la tienda: cobrar y descontar las piezas
de la bodega sin equivocarse, aunque dos cajeros vendan al mismo tiempo.
"""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from inventario.models import Producto

from .models import DetalleVenta, Venta


def procesar_venta(usuario, items_carrito, cliente_nota="Cliente Mostrador"):
    """Cobra una venta completa y descuenta las piezas vendidas de la bodega.

    Qué recibe:
        usuario: el empleado que está vendiendo.
        items_carrito: la lista de lo que lleva el cliente (cada uno con el
            número del producto y cuántas piezas).
        cliente_nota: nombre o nota del cliente (si va vacío se usa "Cliente Mostrador").

    Qué hace, paso a paso:
        1. Revisa que el carrito no esté vacío y que las cantidades sean válidas.
        2. Aparta los productos mientras se cobra, para que nadie más los
           venda al mismo tiempo (así no se vende dos veces la misma pieza).
        3. Verifica que haya suficientes piezas en la bodega de cada producto.
        4. Descuenta las piezas y crea el ticket con todos sus renglones.

    Todo o nada: si algo falla (por ejemplo, falta stock de UN producto), no se
    cobra nada ni se descuenta nada, y se avisa con un mensaje de error.

    Devuelve el ticket (Venta) ya creado.
    """
    if not items_carrito:
        raise ValidationError("No hay productos seleccionados para la venta.")

    # Paso 1: revisar que los datos tengan sentido (todavía sin tocar la bodega).
    lineas = []
    for item in items_carrito:
        cantidad = int(item['cantidad'])
        if cantidad <= 0:
            raise ValidationError("La cantidad vendida debe ser mayor a 0.")
        try:
            lineas.append((int(item['producto_id']), cantidad))
        except (TypeError, ValueError):
            raise ValidationError("El producto no existe.")

    # "atomic" significa todo o nada: si algo falla, todo se deshace como si nunca hubiera pasado.
    with transaction.atomic():
        # Paso 2: apartar los productos para que otro cajero no los modifique mientras cobramos.
        # Se piden siempre en el mismo orden para que dos ventas no se "traben" entre sí.
        productos = Producto.objects.select_for_update().filter(
            pk__in={pid for pid, _ in lineas}, activo=True
        ).order_by('pk')
        productos = {p.pk: p for p in productos}

        detalles = []
        subtotal_general = Decimal('0.00')
        for producto_id, cantidad in lineas:
            producto = productos.get(producto_id)
            if producto is None:
                raise ValidationError("El producto no existe.")
            # Paso 3: ¿hay suficientes piezas en la bodega?
            if producto.stock < cantidad:
                raise ValidationError(
                    f"No hay suficiente stock disponible para '{producto.nombre}'. "
                    f"Existencias actuales: {producto.stock}."
                )

            # Paso 4a: sacar las piezas de la bodega y calcular el importe del renglón.
            producto.stock -= cantidad  # Si el producto se repite, se descuenta acumulado.
            subtotal = producto.precio_venta * Decimal(cantidad)
            subtotal_general += subtotal
            detalles.append(DetalleVenta(
                producto=producto, cantidad=cantidad,
                precio_unitario=producto.precio_venta, subtotal=subtotal,
            ))

        # Guardar el nuevo stock de todos los productos de una sola vez,
        # anotando también la hora del último cambio.
        ahora = timezone.now()
        for producto in productos.values():
            producto.fecha_actualizacion = ahora
        Producto.objects.bulk_update(productos.values(), ['stock', 'fecha_actualizacion'])

        # Paso 4b: crear el encabezado del ticket...
        venta = Venta.objects.create(
            usuario=usuario if usuario and usuario.is_authenticated else None,
            cliente_nota=cliente_nota or "Cliente Mostrador",
            subtotal=subtotal_general,
            total=subtotal_general,
            estado='Completada',
        )
        # ...y todos sus renglones.
        for detalle in detalles:
            detalle.venta = venta
        DetalleVenta.objects.bulk_create(detalles)

        return venta
