"""DIRECCIONES DEL INVENTARIO (todas empiezan con /inventario/)."""
from django.urls import path

from . import views

urlpatterns = [
    path('', views.producto_list, name='inventario_home'),                                   # Catálogo (entrada al inventario)
    path('productos/', views.producto_list, name='producto_list'),                           # Catálogo de productos
    path('productos/nuevo/', views.producto_create, name='producto_create'),                 # Registrar un producto
    path('productos/rapido/', views.producto_quick_create, name='producto_quick_create'),    # Registro exprés desde el tablero
    path('productos/<int:pk>/', views.producto_detail, name='producto_detail'),              # Ficha de un producto
    path('productos/<int:pk>/editar/', views.producto_update, name='producto_update'),       # Corregir un producto
    path('productos/<int:pk>/eliminar/', views.producto_delete, name='producto_delete'),     # Borrar (o desactivar) un producto
    path('categorias/', views.categoria_list, name='categoria_list'),                        # Categorías
    path('marcas/', views.marca_list, name='marca_list'),                                    # Marcas
    path('computadoras/', views.computadora_list, name='computadora_list'),                  # PCs armadas
]
