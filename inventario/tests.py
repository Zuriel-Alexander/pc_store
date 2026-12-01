"""PRUEBAS AUTOMÁTICAS DEL INVENTARIO.

Las pruebas son pequeños "experimentos" que el sistema corre solo para comprobar
que todo sigue funcionando bien después de hacer un cambio: que el estado de
existencias sea el correcto, que los filtros funcionen y que borrar un producto
no arruine las ventas pasadas.
"""
from decimal import Decimal

from django.contrib.auth.models import User
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from ventas.services import procesar_venta

from .models import Categoria, Marca, Producto


class InventarioModelTests(TestCase):
    """Comprueba que las fichas de productos cumplan las reglas básicas de la bodega."""

    def setUp(self):
        """Prepara una categoría y una marca de ejemplo antes de cada prueba."""
        self.categoria = Categoria.objects.create(nombre="Procesadores", descripcion="CPUs")
        self.marca = Marca.objects.create(nombre="AMD", descripcion="Advanced Micro Devices")

    def test_creacion_producto_y_estado_stock(self):
        """Comprueba que el letrero y el color cambien según las piezas que quedan: Disponible, Stock bajo o Agotado."""
        prod = Producto.objects.create(
            sku="CPU-5600",
            nombre="AMD Ryzen 5 5600",
            marca=self.marca,
            categoria=self.categoria,
            precio_compra=Decimal("1800.00"),
            precio_venta=Decimal("2350.00"),
            stock=10,
            stock_minimo=3,
        )
        self.assertEqual(prod.estado_stock, "Disponible")
        self.assertEqual(prod.badge_class, "bg-success")
        prod.stock = 2
        prod.save()
        self.assertEqual(prod.estado_stock, "Stock bajo")
        self.assertEqual(prod.badge_class, "bg-warning text-dark")
        prod.stock = 0
        prod.save()
        self.assertEqual(prod.estado_stock, "Agotado")
        self.assertEqual(prod.badge_class, "bg-danger")

    def test_sku_unico(self):
        """Comprueba que el sistema no permita guardar dos productos con el mismo código (SKU)."""
        datos = dict(marca=self.marca, categoria=self.categoria, precio_venta=Decimal("6500.00"), stock=5)
        Producto.objects.create(sku="GPU-4060", nombre="RTX 4060", **datos)
        with self.assertRaises(IntegrityError):
            Producto.objects.create(sku="GPU-4060", nombre="Otra RTX 4060", **datos)


class InventarioViewsTests(TestCase):
    """Comprueba que las pantallas del inventario muestren, filtren y borren productos como se espera."""

    def setUp(self):
        """Entra con un usuario de prueba y crea 3 productos: uno con buen stock, uno bajo y uno agotado."""
        self.user = User.objects.create_user(username='admin1', password='password123')
        self.client.login(username='admin1', password='password123')
        cat = Categoria.objects.create(nombre="Varios")
        marca = Marca.objects.create(nombre="Gen")
        datos = dict(marca=marca, categoria=cat, precio_venta=Decimal("100.00"), stock_minimo=3)
        self.ok = Producto.objects.create(sku="A", nombre="Alpha", stock=10, **datos)
        self.bajo = Producto.objects.create(sku="B", nombre="Beta", stock=2, **datos)
        self.agotado = Producto.objects.create(sku="C", nombre="Gamma", stock=0, **datos)

    def _skus(self, **params):
        """Abre el catálogo con los filtros indicados y devuelve la lista de códigos que aparecen."""
        resp = self.client.get(reverse('producto_list'), params)
        return [p.sku for p in resp.context['productos']]

    def test_filtros_de_estado(self):
        """Comprueba que el filtro de disponibilidad muestre solo los productos que corresponden."""
        self.assertEqual(self._skus(estado='disponible'), ['A'])
        self.assertEqual(self._skus(estado='bajo'), ['B'])
        self.assertEqual(self._skus(estado='agotado'), ['C'])

    def test_busqueda_y_orden(self):
        """Comprueba que el buscador por texto y el orden de mayor a menor stock funcionen."""
        self.assertEqual(self._skus(q='alp'), ['A'])
        self.assertEqual(self._skus(orden='stock_desc'), ['A', 'B', 'C'])
        self.assertEqual(self._skus(orden='stock_asc'), ['C', 'B', 'A'])

    def test_dashboard_metricas(self):
        """Comprueba que los contadores del tablero principal muestren las cantidades correctas."""
        resp = self.client.get(reverse('dashboard'))
        self.assertEqual(resp.context['productos_disponibles'], 1)
        self.assertEqual(resp.context['stock_bajo_count'], 1)
        self.assertEqual(resp.context['ventas_hoy_count'], 0)
        self.assertEqual(resp.context['total_vendido'], Decimal('0.00'))

    def test_borrar_producto_sin_ventas_lo_elimina(self):
        """Si un producto nunca se ha vendido, al borrarlo desaparece por completo de la bodega."""
        self.client.post(reverse('producto_delete', kwargs={'pk': self.agotado.pk}))
        self.assertFalse(Producto.objects.filter(pk=self.agotado.pk).exists())

    def test_borrar_producto_con_ventas_lo_desactiva(self):
        """Si un producto ya se vendió antes, no se borra (para cuidar el historial): solo se desactiva."""
        procesar_venta(self.user, [{'producto_id': self.ok.id, 'cantidad': 1}])
        self.client.post(reverse('producto_delete', kwargs={'pk': self.ok.pk}))
        self.ok.refresh_from_db()
        self.assertFalse(self.ok.activo)

    def test_creacion_rapida_producto(self):
        """El registro exprés calcula automáticamente el precio de compra como el 75 % del precio de venta."""
        self.client.post(reverse('producto_quick_create'), {
            'sku': 'Q1', 'nombre': 'Rapido', 'marca': self.ok.marca_id,
            'categoria': self.ok.categoria_id, 'precio_venta': '200', 'stock': '4',
        })
        prod = Producto.objects.get(sku='Q1')
        self.assertEqual(prod.precio_compra, Decimal('150.00'))
        self.assertEqual(prod.stock_minimo, 5)

    def test_creacion_rapida_sku_duplicado(self):
        """Si alguien intenta registrar otro producto con un código repetido, el sistema lo rechaza."""
        self.client.post(reverse('producto_quick_create'), {
            'sku': 'A', 'nombre': 'Dup', 'marca': self.ok.marca_id,
            'categoria': self.ok.categoria_id, 'precio_venta': '10', 'stock': '1',
        })
        self.assertEqual(Producto.objects.filter(sku='A').count(), 1)

    def test_api_productos_json(self):
        """Comprueba que /api/productos/ responda HTTP 200 y devuelva solo productos activos en JSON."""
        Producto.objects.create(
            sku="INACTIVO", nombre="Oculto", marca=self.ok.marca, categoria=self.ok.categoria,
            precio_venta=Decimal("50.00"), stock=3, activo=False,
        )
        cliente_publico = self.client_class()
        resp = cliente_publico.get(reverse('api_productos'))
        self.assertEqual(resp.status_code, 200)
        self.assertIn('application/json', resp['Content-Type'])

        data = resp.json()
        self.assertEqual(data['resumen'], {
            'total_productos': 3,
            'disponibles': 1,
            'stock_bajo': 1,
            'agotados': 1,
        })
        self.assertEqual(len(data['productos']), 3)
        skus = {p['sku'] for p in data['productos']}
        self.assertEqual(skus, {'A', 'B', 'C'})
        for item in data['productos']:
            for clave in ('sku', 'nombre', 'marca', 'categoria', 'precio_venta', 'stock', 'estado_stock'):
                self.assertIn(clave, item)
