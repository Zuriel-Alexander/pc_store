"""PANTALLAS DE VENTAS: el Punto de Venta (caja), la venta rápida y el historial.

El "carrito" de la caja se guarda temporalmente en la sesión del empleado
(como una libreta personal) hasta que se confirma la venta.
"""
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from inventario.models import Producto

from .models import Venta
from .services import procesar_venta

# Nombre de la "libreta" de la sesión donde se anota el carrito: {producto: cantidad}.
CART_SESSION_KEY = 'pos_carrito'


def _entero(valor, por_defecto=1):
    """Convierte lo que escribió el usuario en un número entero.

    Si escribió algo que no es un número (o nada), usa el valor por defecto
    para que el sistema no se rompa.
    """
    try:
        return int(valor)
    except (TypeError, ValueError):
        return por_defecto


@login_required
def punto_venta_view(request):
    """Pantalla de la caja: muestra el catálogo y lo que lleva el cliente hasta ahora.

    Calcula el importe de cada producto del carrito y el total a cobrar.
    Si algún producto del carrito ya no existe o fue desactivado, lo saca solo.
    """
    carrito = request.session.get(CART_SESSION_KEY, {})
    productos_disponibles = Producto.objects.filter(activo=True).select_related('marca', 'categoria')
    # Los productos se buscan por número en este "directorio" (una sola consulta a la base de datos).
    catalogo = {str(p.pk): p for p in productos_disponibles}

    items_detalle = []
    total_carrito = Decimal('0.00')
    for prod_id, cantidad in list(carrito.items()):
        prod = catalogo.get(prod_id)
        if prod is None:
            del carrito[prod_id]
            request.session.modified = True
            continue
        subtotal = prod.precio_venta * Decimal(cantidad)
        total_carrito += subtotal
        items_detalle.append({
            'producto': prod,
            'cantidad': cantidad,
            'precio': prod.precio_venta,
            'subtotal': subtotal,
        })

    return render(request, 'ventas/punto_venta.html', {
        'productos': productos_disponibles,
        'items_carrito': items_detalle,
        'total_carrito': total_carrito,
    })


@login_required
def carrito_agregar(request):
    """Mete un producto al carrito de la caja.

    Antes de agregarlo revisa que la cantidad sea mayor a cero y que no se
    pida más de lo que hay en la bodega (contando lo que ya está en el carrito).
    """
    if request.method == 'POST':
        cantidad = _entero(request.POST.get('cantidad', 1))
        if cantidad <= 0:
            messages.error(request, "La cantidad debe ser mayor a 0.")
            return redirect('punto_venta')

        try:
            producto = get_object_or_404(Producto, pk=request.POST.get('producto_id'), activo=True)
        except ValueError:  # El número de producto no era válido
            raise Http404("Producto no encontrado.")

        carrito = request.session.get(CART_SESSION_KEY, {})
        nueva_cant = carrito.get(str(producto.id), 0) + cantidad
        if nueva_cant > producto.stock:
            messages.error(
                request,
                f"No hay suficiente stock disponible. Existencias actuales: {producto.stock}."
            )
            return redirect('punto_venta')

        carrito[str(producto.id)] = nueva_cant
        request.session[CART_SESSION_KEY] = carrito
        messages.success(request, f"Se agregó '{producto.nombre}' (x{cantidad}) a la venta actual.")

    return redirect('punto_venta')


@login_required
def carrito_eliminar_item(request, producto_id):
    """Quita un producto del carrito (por ejemplo, si el cliente ya no lo quiere)."""
    carrito = request.session.get(CART_SESSION_KEY, {})
    if carrito.pop(str(producto_id), None) is not None:
        request.session[CART_SESSION_KEY] = carrito
        messages.info(request, "Producto retirado de la lista de venta.")
    return redirect('punto_venta')


@login_required
def carrito_limpiar(request):
    """Vacía todo el carrito para empezar una venta nueva desde cero."""
    request.session[CART_SESSION_KEY] = {}
    messages.info(request, "Punto de venta reiniciado.")
    return redirect('punto_venta')


@login_required
def confirmar_venta_pos(request):
    """Botón "Cobrar": convierte el carrito en una venta real.

    Le pasa el carrito al servicio de cobro (que descuenta la bodega y crea el
    ticket). Si todo sale bien, vacía el carrito y muestra el ticket; si falta
    stock o algo falla, avisa con un mensaje y no cobra nada.
    """
    if request.method == 'POST':
        carrito = request.session.get(CART_SESSION_KEY, {})
        cliente_nota = request.POST.get('cliente_nota', 'Cliente Mostrador').strip()
        items = [{'producto_id': int(k), 'cantidad': int(v)} for k, v in carrito.items()]

        try:
            venta = procesar_venta(request.user, items, cliente_nota=cliente_nota)
        except ValidationError as e:
            messages.error(request, "; ".join(e.messages))
            return redirect('punto_venta')

        request.session[CART_SESSION_KEY] = {}
        messages.success(request, f"Venta #{venta.id:04d} registrada correctamente. Total: ${venta.total:,.2f}")
        return redirect('venta_detail', pk=venta.pk)

    return redirect('punto_venta')


@login_required
def venta_rapida_dashboard(request):
    """Venta exprés desde el tablero principal: un solo producto, sin usar el carrito.

    Sirve para cobros rápidos de una sola pieza. Usa el mismo servicio de cobro
    que la caja, así que también revisa el stock. Al terminar regresa al tablero.
    """
    if request.method == 'POST':
        cliente_nota = request.POST.get('cliente_nota', 'Cliente Mostrador').strip()
        item = {
            'producto_id': request.POST.get('producto_id'),
            'cantidad': _entero(request.POST.get('cantidad', 1)),
        }
        try:
            venta = procesar_venta(request.user, [item], cliente_nota=cliente_nota)
            messages.success(request, f"Venta registrada correctamente (Folio #{venta.id:04d} por ${venta.total:,.2f}).")
        except ValidationError as e:
            messages.error(request, "; ".join(e.messages))

    return redirect('dashboard')


@login_required
def historial_ventas(request):
    """Lista de todas las ventas hechas, de la más reciente a la más antigua.

    Muestra el folio, la fecha, el vendedor, el cliente, cuántas piezas y el total.
    """
    ventas = Venta.objects.select_related('usuario').prefetch_related('detalles')
    return render(request, 'ventas/historial_list.html', {'ventas': ventas})


@login_required
def venta_detail(request, pk):
    """Muestra el ticket completo de una venta: cada producto, su cantidad, precio y el total."""
    venta = get_object_or_404(
        Venta.objects.select_related('usuario').prefetch_related('detalles__producto__marca'),
        pk=pk
    )
    return render(request, 'ventas/venta_detail.html', {'venta': venta})
