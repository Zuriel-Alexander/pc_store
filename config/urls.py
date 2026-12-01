"""MAPA DE DIRECCIONES (rutas) DE LA TIENDA.

Las rutas son como el directorio de un centro comercial: dicen qué pantalla
se abre cuando alguien escribe cada dirección en el navegador.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from inventario.views import api_estado, api_productos, dashboard_view

# Títulos que se ven en el panel de administración (/admin/).
admin.site.site_header = "Administración de Inventario y Ventas - TechCore"
admin.site.site_title = "TechCore PC Store Admin"
admin.site.index_title = "Panel de Control de Componentes y Computadoras"

urlpatterns = [
    path('admin/', admin.site.urls),                       # Panel de administración del dueño
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),  # Iniciar sesión
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),                         # Cerrar sesión
    path('', dashboard_view, name='home'),                 # Página de inicio: el tablero principal
    path('dashboard/', dashboard_view, name='dashboard'),  # Tablero principal (otra dirección)
    path('inventario/', include('inventario.urls')),       # Todo lo del inventario
    path('ventas/', include('ventas.urls')),               # Todo lo de ventas y la caja
    path('api/productos/', api_productos, name='api_productos'),  # API JSON del catálogo
    path('api/estado/', api_estado, name='api_estado'),           # API JSON de estado del sistema
]

# Mientras se desarrolla, Django entrega directamente las imágenes de productos y los estilos.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
