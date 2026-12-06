from django import forms

from .models import Lote, Predio, Sector


class PredioForm(forms.ModelForm):
    class Meta:
        model = Predio
        fields = ["nombre", "superficie_total"]
        labels = {
            "nombre": "Nombre del predio",
            "superficie_total": "Superficie total (m²)",
        }
        error_messages = {
            "nombre": {
                "required": "Ingresa el nombre del predio.",
                "max_length": "El nombre no puede superar los 100 caracteres.",
            },
            "superficie_total": {
                "required": "Ingresa la superficie total del predio.",
                "invalid": "Ingresa una superficie válida.",
            },
        }
        widgets = {
            "nombre": forms.TextInput(attrs={"autocomplete": "off"}),
            "superficie_total": forms.NumberInput(
                attrs={"min": "0.01", "step": "0.01"}
            ),
        }


class SectorForm(forms.ModelForm):
    class Meta:
        model = Sector
        fields = ["predio", "nombre", "superficie"]
        labels = {
            "predio": "Predio",
            "nombre": "Nombre del sector",
            "superficie": "Superficie (m²)",
        }
        error_messages = {
            "predio": {
                "required": "Selecciona el predio al que pertenece este sector.",
                "invalid_choice": "Selecciona un predio válido.",
            },
            "nombre": {
                "required": "Ingresa el nombre del sector.",
                "max_length": "El nombre no puede superar los 100 caracteres.",
            },
            "superficie": {
                "required": "Ingresa la superficie del sector.",
                "invalid": "Ingresa una superficie válida.",
            },
        }
        widgets = {
            "predio": forms.Select(),
            "nombre": forms.TextInput(attrs={"autocomplete": "off"}),
            "superficie": forms.NumberInput(
                attrs={"min": "0.01", "step": "0.01"}
            ),
        }


class LoteForm(forms.ModelForm):
    class Meta:
        model = Lote
        fields = ["sector", "nombre", "superficie"]
        labels = {
            "sector": "Sector",
            "nombre": "Nombre del lote",
            "superficie": "Superficie (m²)",
        }
        error_messages = {
            "sector": {
                "required": "Selecciona el sector al que pertenece este lote.",
                "invalid_choice": "Selecciona un sector válido.",
            },
            "nombre": {
                "required": "Ingresa el nombre del lote.",
                "max_length": "El nombre no puede superar los 100 caracteres.",
            },
            "superficie": {
                "required": "Ingresa la superficie del lote.",
                "invalid": "Ingresa una superficie válida.",
            },
        }
        widgets = {
            "sector": forms.Select(),
            "nombre": forms.TextInput(attrs={"autocomplete": "off"}),
            "superficie": forms.NumberInput(
                attrs={"min": "0.01", "step": "0.01"}
            ),
        }
