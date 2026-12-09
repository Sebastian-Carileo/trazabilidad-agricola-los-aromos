from decimal import Decimal

from django import forms
from django.db.models import Sum

from .models import Lote, Predio, Sector


SQUARE_METERS_PER_HECTARE = Decimal("10000")
SQUARE_METER_PRECISION = Decimal("0.01")


def _available_surface_by_parent(
    parents,
    children,
    parent_field,
    parent_capacity_field,
    instance,
):
    parent_id_field = f"{parent_field}_id"
    occupied_by_parent = dict(
        children.values(parent_id_field)
        .annotate(total=Sum("superficie"))
        .values_list(parent_id_field, "total")
    )
    current_parent_id = getattr(instance, parent_id_field, None)
    current_surface = instance.superficie if instance.pk else Decimal("0.00")
    available_by_parent = {}

    for parent in parents:
        available = (
            getattr(parent, parent_capacity_field)
            - occupied_by_parent.get(parent.pk, Decimal("0.00"))
        )
        if instance.pk and current_parent_id == parent.pk:
            available += current_surface
        available_by_parent[str(parent.pk)] = f"{max(available, Decimal('0.00')):.2f}"

    return available_by_parent


def _surface_input(label, required_message):
    return forms.DecimalField(
        max_digits=16,
        decimal_places=6,
        min_value=Decimal("0.000001"),
        label=label,
        error_messages={
            "required": required_message,
            "invalid": "Ingresa una superficie válida.",
            "min_value": "La superficie debe ser mayor a 0.",
        },
        widget=forms.NumberInput(attrs={"min": "0.000001", "step": "0.000001"}),
    )


class SurfaceUnitModelForm(forms.ModelForm):
    unidad_superficie = forms.ChoiceField(
        choices=[
            ("m2", "Metros cuadrados (m²)"),
            ("ha", "Hectáreas (ha)"),
        ],
        initial="m2",
        required=False,
        label="Unidad de superficie",
        help_text="Los valores se guardan en m² para mantener los cálculos consistentes.",
    )
    surface_field_name = ""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        surface_field = self.fields[self.surface_field_name]
        surface_field.widget.attrs["data-surface-input"] = ""
        self.fields["unidad_superficie"].widget.attrs["data-surface-unit"] = ""

        ordered_fields = list(self.fields)
        ordered_fields.remove("unidad_superficie")
        ordered_fields.insert(
            ordered_fields.index(self.surface_field_name),
            "unidad_superficie",
        )
        self.order_fields(ordered_fields)

    def clean(self):
        cleaned_data = super().clean()
        surface = cleaned_data.get(self.surface_field_name)
        if surface is None:
            return cleaned_data

        unit = cleaned_data.get("unidad_superficie") or "m2"
        if unit == "m2":
            normalized_surface = surface.quantize(SQUARE_METER_PRECISION)
            if surface != normalized_surface:
                self.add_error(
                    self.surface_field_name,
                    "En m², ingresa como máximo 2 decimales.",
                )
                return cleaned_data
        else:
            normalized_surface = (
                surface * SQUARE_METERS_PER_HECTARE
            ).quantize(SQUARE_METER_PRECISION)

        cleaned_data[self.surface_field_name] = normalized_surface
        return cleaned_data


class PredioForm(SurfaceUnitModelForm):
    surface_field_name = "superficie_total"
    superficie_total = _surface_input(
        "Superficie total",
        "Ingresa la superficie total del predio.",
    )

    class Meta:
        model = Predio
        fields = ["nombre", "superficie_total"]
        labels = {
            "nombre": "Nombre del predio",
            "superficie_total": "Superficie total",
        }
        error_messages = {
            "nombre": {
                "required": "Ingresa el nombre del predio.",
                "max_length": "El nombre no puede superar los 100 caracteres.",
            },
        }
        widgets = {
            "nombre": forms.TextInput(attrs={"autocomplete": "off"}),
        }


class SectorForm(SurfaceUnitModelForm):
    surface_field_name = "superficie"
    superficie = _surface_input(
        "Superficie",
        "Ingresa la superficie del sector.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["predio"].widget.attrs["data-surface-parent"] = ""
        self.area_allocation_data = _available_surface_by_parent(
            Predio.objects.all(),
            Sector.objects.all(),
            "predio",
            "superficie_total",
            self.instance,
        )

    class Meta:
        model = Sector
        fields = ["predio", "nombre", "superficie"]
        labels = {
            "predio": "Predio",
            "nombre": "Nombre del sector",
            "superficie": "Superficie",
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
        }
        widgets = {
            "predio": forms.Select(),
            "nombre": forms.TextInput(attrs={"autocomplete": "off"}),
        }


class LoteForm(SurfaceUnitModelForm):
    surface_field_name = "superficie"
    superficie = _surface_input(
        "Superficie",
        "Ingresa la superficie del lote.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["sector"].widget.attrs["data-surface-parent"] = ""
        self.area_allocation_data = _available_surface_by_parent(
            Sector.objects.all(),
            Lote.objects.all(),
            "sector",
            "superficie",
            self.instance,
        )

    class Meta:
        model = Lote
        fields = ["sector", "nombre", "superficie"]
        labels = {
            "sector": "Sector",
            "nombre": "Nombre del lote",
            "superficie": "Superficie",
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
        }
        widgets = {
            "sector": forms.Select(),
            "nombre": forms.TextInput(attrs={"autocomplete": "off"}),
        }
