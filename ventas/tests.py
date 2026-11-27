"""PRUEBAS AUTOMÁTICAS DE VENTAS Y LA CAJA (POS).

Aquí se comprueba automáticamente la parte más importante del negocio:
que al vender se descuenten las piezas de la bodega, que no se pueda vender lo
que no hay y que si algo falla a mitad de cobro, todo quede como estaba antes.
"""
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from inventario.models import Categoria, Marca, Producto

from .models import Venta
from .services import procesar_venta


class VentasLogicTests(TestCase):
    """Comprueba que el servicio de cobro descuente el stock bien y nunca deje datos a medias."""

    def setUp(self):
        """Prepara un vendedor y un producto con 10 piezas en la bodega antes de cada prueba."""
        self.user = User.objects.create_user(username='vendedor', password='password123')
        self.cat = Categoria.objects.create(nombre="GPUs")
        self.marca = Marca.objects.create(nombre="AMD")
        self.producto = Producto.objects.create(
            sku="RX-7600",
            nombre="AMD Radeon RX 7600",
            marca=self.marca,
            categoria=self.cat,
            precio_compra=Decimal("4000.00"),
            precio_venta=Decimal("5500.00"),
            stock=10,
            stock_minimo=2,
        )

    def _crear_producto_extra(self, sku="RX-6600", stock=4, precio="3000.00"):
        """Crea un segundo producto de apoyo cuando se quiere probar una venta con varios artículos."""
        return Producto.objects.create(
            sku=sku, nombre=f"Producto {sku}", marca=self.marca, categoria=self.cat,
            precio_venta=Decimal(precio), stock=stock,
        )

    def test_venta_exitosa_y_descuento_stock(self):
        """Al vender 3 piezas, quedan 7 en la bodega y el ticket marca el total correcto."""
        venta = procesar_venta(self.user, [{'producto_id': self.producto.id, 'cantidad': 3}])
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 7)
        self.assertEqual(venta.total, Decimal("16500.00"))
        self.assertEqual(venta.detalles.count(), 1)
        self.assertEqual(venta.detalles.get().subtotal, Decimal("16500.00"))

    def test_rechazo_venta_sin_stock_suficiente(self):
        """Si el cliente pide 6 piezas pero solo hay 5, se rechaza la venta y las 5 piezas siguen intactas."""
        self.producto.stock = 5
        self.producto.save()
        with self.assertRaises(ValidationError) as ctx:
            procesar_venta(self.user, [{'producto_id': self.producto.id, 'cantidad': 6}])
        self.assertIn("No hay suficiente stock disponible", str(ctx.exception))
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 5)

    def test_venta_multiple_lineas(self):
        """Una venta con dos productos distintos suma ambos importes y descuenta el stock de cada uno."""
        extra = self._crear_producto_extra()
        venta = procesar_venta(self.user, [
            {'producto_id': self.producto.id, 'cantidad': 1},
            {'producto_id': extra.id, 'cantidad': 2},
        ])
        self.assertEqual(venta.total, Decimal("11500.00"))
        self.assertEqual(venta.detalles.count(), 2)
        self.assertEqual(venta.cantidad_productos, 3)
        extra.refresh_from_db()
        self.assertEqual(extra.stock, 2)

    def test_rollback_atomico_si_falla_una_linea(self):
        """Si el segundo producto no alcanza, tampoco se descuentan las piezas del primero (todo o nada)."""
        extra = self._crear_producto_extra(stock=1)
        with self.assertRaises(ValidationError):
            procesar_venta(self.user, [
                {'producto_id': self.producto.id, 'cantidad': 2},
                {'producto_id': extra.id, 'cantidad': 5},
            ])
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 10)
        self.assertEqual(Venta.objects.count(), 0)

    def test_rechazo_carrito_vacio_cantidad_invalida_y_producto_inexistente(self):
        """No se permite cobrar un carrito vacío, cantidades en cero ni productos que no existen."""
        with self.assertRaises(ValidationError):
            procesar_venta(self.user, [])
        with self.assertRaises(ValidationError):
            procesar_venta(self.user, [{'producto_id': self.producto.id, 'cantidad': 0}])
        with self.assertRaises(ValidationError):
            procesar_venta(self.user, [{'producto_id': 99999, 'cantidad': 1}])

    def test_acceso_protegido_login(self):
        """Nadie puede ver el tablero sin haber iniciado sesión antes."""
        resp = self.client.get(reverse('dashboard'))
        self.assertEqual(resp.status_code, 302)
        self.client.login(username='vendedor', password='password123')
        resp2 = self.client.get(reverse('dashboard'))
        self.assertEqual(resp2.status_code, 200)


class PuntoVentaFlowTests(TestCase):
    """Comprueba el uso diario de la caja: meter al carrito, revisar el total y cobrar."""

    def setUp(self):
        """Inicia sesión como cajero y deja listo un producto con 5 piezas en bodega."""
        self.user = User.objects.create_user(username='cajero', password='password123')
        self.client.login(username='cajero', password='password123')
        cat = Categoria.objects.create(nombre="RAM")
        marca = Marca.objects.create(nombre="Kingston")
        self.producto = Producto.objects.create(
            sku="RAM-16", nombre="RAM 16GB", marca=marca, categoria=cat,
            precio_venta=Decimal("700.00"), stock=5,
        )

    def test_carrito_agregar_respeta_stock(self):
        """La caja no deja meter al carrito más piezas de las que existen en la bodega."""
        self.client.post(reverse('carrito_agregar'), {'producto_id': self.producto.id, 'cantidad': 9})
        self.assertEqual(self.client.session.get('pos_carrito', {}), {})

    def test_flujo_completo_agregar_y_confirmar(self):
        """Recorrido completo: meter 2 piezas al carrito, ver el total, cobrar y comprobar que quedan 3."""
        self.client.post(reverse('carrito_agregar'), {'producto_id': self.producto.id, 'cantidad': 2})
        self.assertEqual(self.client.session['pos_carrito'], {str(self.producto.id): 2})
        resp = self.client.get(reverse('punto_venta'))
        self.assertEqual(resp.context['total_carrito'], Decimal("1400.00"))

        resp = self.client.post(reverse('confirmar_venta_pos'), {'cliente_nota': 'Juan'})
        venta = Venta.objects.get()
        self.assertRedirects(resp, reverse('venta_detail', kwargs={'pk': venta.pk}))
        self.assertEqual(venta.cliente_nota, 'Juan')
        self.assertEqual(self.client.session['pos_carrito'], {})
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 3)

    def test_venta_rapida_dashboard(self):
        """La venta exprés del tablero principal cobra una pieza y la descuenta de la bodega."""
        self.client.post(reverse('venta_rapida'), {'producto_id': self.producto.id, 'cantidad': 1})
        self.assertEqual(Venta.objects.count(), 1)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 4)

    def test_historial_y_detalle_responden(self):
        """Las pantallas de historial de ventas y de ticket abren sin errores."""
        venta = procesar_venta(self.user, [{'producto_id': self.producto.id, 'cantidad': 1}])
        self.assertEqual(self.client.get(reverse('historial_ventas')).status_code, 200)
        self.assertEqual(self.client.get(reverse('venta_detail', kwargs={'pk': venta.pk})).status_code, 200)
