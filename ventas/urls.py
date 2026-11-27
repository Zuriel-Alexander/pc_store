"""DIRECCIONES DE VENTAS (todas empiezan con /ventas/)."""
from django.urls import path

from . import views

urlpatterns = [
    path('', views.punto_venta_view, name='punto_venta'),                                    # La caja (Punto de Venta)
    path('nueva/', views.punto_venta_view, name='venta_nueva'),  # Otra dirección para abrir la misma caja
    path('carrito/agregar/', views.carrito_agregar, name='carrito_agregar'),                 # Meter un producto al carrito
    path('carrito/eliminar/<int:producto_id>/', views.carrito_eliminar_item, name='carrito_eliminar_item'),  # Quitar uno
    path('carrito/limpiar/', views.carrito_limpiar, name='carrito_limpiar'),                 # Vaciar el carrito
    path('confirmar/', views.confirmar_venta_pos, name='confirmar_venta_pos'),               # Cobrar la venta
    path('rapida/', views.venta_rapida_dashboard, name='venta_rapida'),                      # Venta exprés desde el tablero
    path('historial/', views.historial_ventas, name='historial_ventas'),                     # Lista de ventas hechas
    path('<int:pk>/', views.venta_detail, name='venta_detail'),                              # Ticket de una venta
]
