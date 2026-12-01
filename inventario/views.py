"""PANTALLAS DEL INVENTARIO.

Una "vista" es lo que pasa cuando el empleado abre una página o pulsa un botón:
busca la información necesaria y la entrega a la pantalla para mostrarla.
Aquí están el tablero principal, el catálogo de productos, y el registro de
categorías, marcas y computadoras armadas.
"""
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import DatabaseError
from django.db.models import Count, F, ProtectedError, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET

from ventas.models import Venta

from .forms import CategoriaForm, ComputadoraArmadaForm, MarcaForm, ProductoForm
from .models import Categoria, ComputadoraArmada, Marca, Producto

# Reglas para clasificar un producto según sus existencias.
# Las usan tanto el tablero principal como el catálogo.
DISPONIBLE = Q(stock__gt=F('stock_minimo'))                 # Hay más piezas que el mínimo
STOCK_BAJO = Q(stock__gt=0, stock__lte=F('stock_minimo'))   # Quedan pocas: hay que resurtir
AGOTADO = Q(stock=0)                                        # Ya no queda ninguna

# Traduce lo que el usuario elige en el filtro "Estado" a la regla correspondiente.
FILTROS_ESTADO = {'disponible': DISPONIBLE, 'bajo': STOCK_BAJO, 'agotado': AGOTADO}

# Traduce lo que el usuario elige en "Ordenar por" al campo con el que se ordena la lista.
ORDENES = {
    'precio_asc': 'precio_venta',
    'precio_desc': '-precio_venta',
    'stock_asc': 'stock',
    'stock_desc': '-stock',
}


def _productos_activos():
    """Devuelve los productos que están a la venta, ya con su marca, categoría y ficha de PC.

    Se traen todos esos datos juntos y de una vez para que las pantallas
    carguen rápido (en vez de preguntar a la base de datos producto por producto).
    """
    return Producto.objects.filter(activo=True).select_related(
        'categoria', 'marca', 'especificaciones_pc'
    )


@login_required
def dashboard_view(request):
    """Tablero principal: es lo primero que ve el empleado al entrar.

    Muestra cuántos productos hay disponibles, cuántos tienen stock bajo,
    cuánto se ha vendido en total, cuántas ventas hubo hoy, el catálogo
    y las últimas 8 ventas. Solo entra quien haya iniciado sesión.
    """
    productos = _productos_activos()
    # Cuenta los productos disponibles y con stock bajo en una sola consulta.
    stats_productos = productos.aggregate(
        disponibles=Count('pk', filter=DISPONIBLE),
        stock_bajo=Count('pk', filter=STOCK_BAJO),
    )
    # Suma el dinero vendido y cuenta las ventas de hoy en una sola consulta.
    stats_ventas = Venta.objects.aggregate(
        total=Sum('total'),
        hoy=Count('pk', filter=Q(fecha__date=timezone.localdate())),
    )

    return render(request, 'dashboard.html', {
        'productos_disponibles': stats_productos['disponibles'],
        'stock_bajo_count': stats_productos['stock_bajo'],
        'ventas_hoy_count': stats_ventas['hoy'],
        'total_vendido': stats_ventas['total'] or Decimal('0.00'),
        'ventas_recientes': Venta.objects.all()[:8],
        'productos_lista': productos,
        'categorias': Categoria.objects.all(),
        'marcas': Marca.objects.all(),
    })


@login_required
def producto_list(request):
    """Catálogo de productos con buscador, filtros y orden.

    El empleado puede buscar por nombre/código, filtrar por categoría, marca
    o estado de existencias, y ordenar por precio o stock. Lo que elige llega
    en la dirección de la página y aquí se aplica a la lista.
    """
    productos = _productos_activos()

    q = request.GET.get('q', '').strip()
    categoria_id = request.GET.get('categoria', '')
    marca_id = request.GET.get('marca', '')
    estado = request.GET.get('estado', '')
    orden = request.GET.get('orden', '')

    if q:
        productos = productos.filter(
            Q(nombre__icontains=q) | Q(sku__icontains=q) | Q(descripcion__icontains=q)
        )
    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)
    if marca_id:
        productos = productos.filter(marca_id=marca_id)
    if estado in FILTROS_ESTADO:
        productos = productos.filter(FILTROS_ESTADO[estado])
    if orden in ORDENES:
        productos = productos.order_by(ORDENES[orden])

    return render(request, 'inventario/producto_list.html', {
        'productos': productos,
        'categorias': Categoria.objects.all(),
        'marcas': Marca.objects.all(),
        'q': q,
        'categoria_id': categoria_id,
        'marca_id': marca_id,
        'estado': estado,
        'orden': orden,
    })


@login_required
def producto_detail(request, pk):
    """Muestra la ficha completa de un producto (y sus piezas, si es una PC armada)."""
    producto = get_object_or_404(
        Producto.objects.select_related('categoria', 'marca', 'especificaciones_pc'), pk=pk
    )
    return render(request, 'inventario/producto_detail.html', {'producto': producto})


@login_required
def producto_create(request):
    """Pantalla para registrar un producto nuevo.

    Al abrirla muestra el formulario vacío; al guardarlo revisa que los datos
    sean correctos y, si lo son, crea el producto y lleva a su ficha.
    """
    if request.method == 'POST':
        form = ProductoForm(request.POST, request.FILES)
        if form.is_valid():
            producto = form.save()
            messages.success(request, "Producto registrado correctamente.")
            return redirect('producto_detail', pk=producto.pk)
        messages.error(request, "Por favor corrige los errores en el formulario.")
    else:
        form = ProductoForm()
    return render(request, 'inventario/producto_form.html', {'form': form, 'titulo': 'Agregar Nuevo Producto'})


@login_required
def producto_quick_create(request):
    """Registro exprés de un producto desde el tablero principal.

    Pide solo lo básico (código, nombre, marca, categoría, precio y cantidad).
    Para ahorrar tiempo, el sistema supone que el producto se compró al 75 %
    del precio de venta y fija el aviso de stock bajo en 5 piezas.
    Si el código ya existe o algún dato no es válido, avisa con un mensaje.
    """
    if request.method == 'POST':
        sku = request.POST.get('sku', '').strip()
        if Producto.objects.filter(sku=sku).exists():
            messages.error(request, f"El SKU '{sku}' ya está registrado.")
            return redirect('dashboard')

        try:
            precio_venta = Decimal(request.POST.get('precio_venta', '0'))
            Producto.objects.create(
                sku=sku,
                nombre=request.POST.get('nombre', '').strip(),
                marca_id=request.POST.get('marca'),
                categoria_id=request.POST.get('categoria'),
                precio_compra=precio_venta * Decimal('0.75'),
                precio_venta=precio_venta,
                stock=int(request.POST.get('stock', '0')),
                stock_minimo=5,
            )
            messages.success(request, "Producto registrado correctamente.")
        except (ArithmeticError, ValueError, DatabaseError) as e:
            # Se escribió algo que no es número, o la marca/categoría no existe.
            messages.error(request, f"Error al registrar producto: {e}")
    return redirect('dashboard')


@login_required
def producto_update(request, pk):
    """Pantalla para corregir los datos de un producto que ya existe (precio, stock, etc.)."""
    producto = get_object_or_404(Producto, pk=pk)
    if request.method == 'POST':
        form = ProductoForm(request.POST, request.FILES, instance=producto)
        if form.is_valid():
            form.save()
            messages.success(request, "Producto actualizado correctamente.")
            return redirect('producto_detail', pk=producto.pk)
    else:
        form = ProductoForm(instance=producto)
    return render(request, 'inventario/producto_form.html', {
        'form': form,
        'producto': producto,
        'titulo': f'Editar Producto: {producto.nombre}'
    })


@login_required
def producto_delete(request, pk):
    """Borra un producto, pero cuida el historial de ventas.

    Si el producto nunca se vendió, se elimina de verdad. Si ya aparece en
    ventas pasadas, NO se borra (así los tickets antiguos siguen completos):
    solo se marca como inactivo y deja de aparecer en el catálogo y en el POS.
    """
    producto = get_object_or_404(Producto, pk=pk)
    if request.method == 'POST':
        try:
            producto.delete()
            messages.success(request, "Producto eliminado correctamente.")
        except ProtectedError:
            producto.activo = False
            producto.save(update_fields=['activo', 'fecha_actualizacion'])
            messages.warning(request, "El producto tiene historial de ventas; se marcó como inactivo.")
        return redirect('producto_list')
    return render(request, 'inventario/producto_confirm_delete.html', {'producto': producto})


def _listado_con_formulario(request, form_class, queryset, plantilla, contexto_lista,
                            mensaje_ok, url_name):
    """Arma las pantallas que tienen una tabla arriba y un formulario para agregar.

    Categorías, marcas y computadoras armadas funcionan igual, así que comparten
    esta función: si se envió el formulario y está bien, lo guarda, avisa y
    recarga la página; si no, muestra la lista con el formulario (y sus errores).
    """
    if request.method == 'POST':
        form = form_class(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, mensaje_ok)
            return redirect(url_name)
    else:
        form = form_class()
    return render(request, plantilla, {contexto_lista: queryset, 'form': form})


@login_required
def categoria_list(request):
    """Pantalla de categorías: lista las que existen y permite registrar una nueva."""
    return _listado_con_formulario(
        request, CategoriaForm, Categoria.objects.all(), 'inventario/categoria_list.html',
        'categorias', "Categoría registrada correctamente.", 'categoria_list',
    )


@login_required
def marca_list(request):
    """Pantalla de marcas: lista las que existen y permite registrar una nueva."""
    return _listado_con_formulario(
        request, MarcaForm, Marca.objects.all(), 'inventario/marca_list.html',
        'marcas', "Marca registrada correctamente.", 'marca_list',
    )


@login_required
def computadora_list(request):
    """Pantalla de PCs armadas: lista sus fichas técnicas y permite registrar una nueva."""
    return _listado_con_formulario(
        request, ComputadoraArmadaForm,
        ComputadoraArmada.objects.select_related('producto', 'producto__marca', 'producto__categoria'),
        'inventario/computadora_list.html', 'computadoras',
        "Especificaciones de Computadora Armada registradas correctamente.", 'computadora_list',
    )


@require_GET
def api_productos(request):
    """Endpoint ligero de solo lectura que expone el catálogo activo y métricas en JSON.

    Sirve para consultar el inventario de la tienda desde herramientas externas,
    pruebas automatizadas o integraciones sin exponer costos internos ni requerir
    pantallas HTML.
    """
    productos_qs = _productos_activos()
    resumen = productos_qs.aggregate(
        total_productos=Count('pk'),
        disponibles=Count('pk', filter=DISPONIBLE),
        stock_bajo=Count('pk', filter=STOCK_BAJO),
        agotados=Count('pk', filter=AGOTADO),
    )
    productos = [
        {
            'id': p.id,
            'sku': p.sku,
            'nombre': p.nombre,
            'marca': p.marca.nombre,
            'categoria': p.categoria.nombre,
            'precio_venta': float(p.precio_venta),
            'stock': p.stock,
            'stock_minimo': p.stock_minimo,
            'estado_stock': p.estado_stock,
            'es_computadora_armada': p.es_computadora_armada,
        }
        for p in productos_qs
    ]
    return JsonResponse(
        {'resumen': resumen, 'productos': productos},
        json_dumps_params={'ensure_ascii': False},
    )


@require_GET
def api_estado(request):
    """Endpoint de diagnóstico rápido (healthcheck) que confirma conexión a la base de datos."""
    total_activos = Producto.objects.filter(activo=True).count()
    return JsonResponse({
        'status': 'ok',
        'servicio': 'pc_store',
        'base_de_datos': 'conectada',
        'productos_activos': total_activos,
    })
