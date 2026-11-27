"""FORMULARIOS DEL INVENTARIO.

Un formulario es la pantalla con casillas que el empleado llena para registrar
algo (un producto, una marca, etc.). Aquí también se define cómo se ven esas casillas.
"""
from django import forms

from .models import Categoria, ComputadoraArmada, Marca, Producto


def _texto(placeholder):
    """Crea una casilla de texto con estilo bonito y un ejemplo en gris de lo que se debe escribir."""
    return forms.TextInput(attrs={'class': 'form-control', 'placeholder': placeholder})


def _area(filas):
    """Crea una caja de texto grande (para descripciones largas) con la altura indicada."""
    return forms.Textarea(attrs={'class': 'form-control', 'rows': filas})


def _numero(**attrs):
    """Crea una casilla para números (precios, cantidades) con estilo bonito y límites opcionales."""
    return forms.NumberInput(attrs={'class': 'form-control', **attrs})


class ProductoForm(forms.ModelForm):
    """Formulario completo para dar de alta o editar un producto de la tienda."""

    class Meta:
        model = Producto
        fields = [
            'sku', 'nombre', 'marca', 'categoria', 'descripcion',
            'precio_compra', 'precio_venta', 'stock', 'stock_minimo', 'imagen', 'activo'
        ]
        widgets = {
            'sku': _texto('Ej. GPU-RTX4060-01'),
            'nombre': _texto('Nombre del componente o PC'),
            'marca': forms.Select(attrs={'class': 'form-select'}),
            'categoria': forms.Select(attrs={'class': 'form-select'}),
            'descripcion': _area(3),
            'precio_compra': _numero(step='0.01', min='0'),
            'precio_venta': _numero(step='0.01', min='0.01'),
            'stock': _numero(min='0'),
            'stock_minimo': _numero(min='0'),
            'imagen': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class CategoriaForm(forms.ModelForm):
    """Formulario sencillo para registrar una categoría nueva (nombre y descripción)."""

    class Meta:
        model = Categoria
        fields = ['nombre', 'descripcion']
        widgets = {
            'nombre': _texto('Ej. Tarjetas Gráficas'),
            'descripcion': _area(2),
        }


class MarcaForm(forms.ModelForm):
    """Formulario sencillo para registrar una marca nueva (nombre y descripción)."""

    class Meta:
        model = Marca
        fields = ['nombre', 'descripcion']
        widgets = {
            'nombre': _texto('Ej. AMD, NVIDIA, MSI'),
            'descripcion': _area(2),
        }


class ComputadoraArmadaForm(forms.ModelForm):
    """Formulario para anotar las piezas (procesador, memoria, etc.) de una PC armada."""

    class Meta:
        model = ComputadoraArmada
        fields = [
            'producto', 'procesador', 'tarjeta_grafica', 'memoria_ram',
            'almacenamiento', 'tarjeta_madre', 'fuente_poder', 'gabinete',
            'descripcion_especificaciones'
        ]
        widgets = {
            'producto': forms.Select(attrs={'class': 'form-select'}),
            'procesador': _texto('Ej. AMD Ryzen 7 5700X'),
            'tarjeta_grafica': _texto('Ej. AMD Radeon RX 7600 8GB'),
            'memoria_ram': _texto('Ej. 32GB DDR4 3200MHz Dual Channel'),
            'almacenamiento': _texto('Ej. 1TB NVMe PCIe 4.0'),
            'tarjeta_madre': _texto('Ej. MSI B550M PRO-VDH'),
            'fuente_poder': _texto('Ej. 650W 80+ Bronze'),
            'gabinete': _texto('Ej. ATX Airflow Cristal Templado'),
            'descripcion_especificaciones': _area(2),
        }
