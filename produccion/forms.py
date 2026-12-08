from django import forms
from django.contrib.admin.widgets import RelatedFieldWidgetWrapper
from django.db.models import Q

from predios.models import Lote, Predio, Sector

from .models import Cosecha, Cultivo, Siembra, UnidadMedida, UnidadPermitida


class CultivoForm(forms.ModelForm):
    class Meta:
        model = Cultivo
        fields = ["nombre"]


class UnidadMedidaForm(forms.ModelForm):
    class Meta:
        model = UnidadMedida
        fields = ["nombre"]


def _opciones_para_etapa(etapa, cultivo_id=None):
    permitidas = UnidadPermitida.objects.filter(etapa=etapa)
    if cultivo_id is not None:
        permitidas = permitidas.filter(cultivo_id=cultivo_id)

    unidades = UnidadMedida.objects.filter(
        pk__in=permitidas.values("unidad_medida_id")
    ).order_by("nombre")
    cultivos_por_unidad = {}
    for unidad_id, cultivo_id_permitido in permitidas.values_list(
        "unidad_medida_id", "cultivo_id"
    ):
        cultivos_por_unidad.setdefault(str(unidad_id), set()).add(
            str(cultivo_id_permitido)
        )

    return unidades, {
        unidad_id: sorted(cultivo_ids)
        for unidad_id, cultivo_ids in cultivos_por_unidad.items()
    }


def _id_desde_valor(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _widget_de_campo(field):
    if isinstance(field.widget, RelatedFieldWidgetWrapper):
        return field.widget.widget
    return field.widget


def _reemplazar_widget_select(field, widget):
    if isinstance(field.widget, RelatedFieldWidgetWrapper):
        field.widget.widget = widget
    else:
        field.widget = widget


class SiembraForm(forms.ModelForm):
    class Meta:
        model = Siembra
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        cultivo_id = _id_desde_valor(
            self.data.get("cultivo")
            or self.initial.get("cultivo")
            or self.instance.cultivo_id
        )
        unidades, cultivos_por_unidad = _opciones_para_etapa(
            UnidadPermitida.Etapa.SIEMBRA,
            cultivo_id,
        )
        unidad_field = self.fields["unidad_medida"]
        unidad_field.queryset = unidades
        _reemplazar_widget_select(
            unidad_field,
            _UnidadMedidaSelect(
                cultivos_por_unidad,
                attrs=dict(_widget_de_campo(unidad_field).attrs),
                choices=unidad_field.choices,
            ),
        )
        unidad_field.error_messages.update(
            {
                "required": "Selecciona una unidad de siembra permitida.",
                "invalid_choice": (
                    "La unidad seleccionada no está permitida para sembrar "
                    "este cultivo."
                ),
            }
        )

    class Media:
        js = ("produccion/admin/unidades_por_contexto.js",)


class SiembraRegistroForm(forms.ModelForm):
    predio = forms.ModelChoiceField(
        queryset=Predio.objects.none(),
        label="Predio",
        empty_label="Selecciona un predio",
    )
    sector = forms.ModelChoiceField(
        queryset=Sector.objects.none(),
        label="Sector",
        empty_label="Selecciona un sector",
    )

    class Meta:
        model = Siembra
        fields = ["lote", "cultivo", "unidad_medida", "fecha_siembra", "cantidad_sembrada"]
        labels = {
            "lote": "Lote",
            "cultivo": "Cultivo",
            "unidad_medida": "Unidad de medida",
            "fecha_siembra": "Fecha de siembra",
            "cantidad_sembrada": "Cantidad sembrada",
        }
        widgets = {"fecha_siembra": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial.setdefault(
                "predio",
                self.instance.lote.sector.predio_id,
            )
            self.initial.setdefault("sector", self.instance.lote.sector_id)

        predio_value = (
            self.data.get("predio")
            if self.is_bound
            else self.initial.get("predio")
        )
        sector_value = (
            self.data.get("sector")
            if self.is_bound
            else self.initial.get("sector")
        )
        predio_id = _id_desde_valor(predio_value)
        sector_id = _id_desde_valor(sector_value)

        self.fields["predio"].queryset = Predio.objects.order_by("nombre")

        sectores = Sector.objects.filter(is_active=True)
        lotes = Lote.objects.filter(is_active=True, sector__is_active=True)
        if self.instance.pk:
            sectores = sectores | Sector.objects.filter(
                pk=self.instance.lote.sector_id
            )
            lotes = lotes | Lote.objects.filter(pk=self.instance.lote_id)

        self.fields["sector"].queryset = (
            sectores.filter(predio_id=predio_id).order_by("nombre")
            if predio_id is not None
            else Sector.objects.none()
        )
        self.fields["lote"].queryset = (
            lotes.filter(sector_id=sector_id).order_by("nombre")
            if sector_id is not None
            else Lote.objects.none()
        )

        unidades, cultivos_por_unidad = _opciones_para_etapa(
            UnidadPermitida.Etapa.SIEMBRA
        )
        unidad_field = self.fields["unidad_medida"]
        unidad_field.queryset = unidades
        _reemplazar_widget_select(
            unidad_field,
            _UnidadMedidaSelect(
                cultivos_por_unidad,
                attrs=dict(_widget_de_campo(unidad_field).attrs),
                choices=unidad_field.choices,
            ),
        )
        self.order_fields(
            [
                "predio",
                "sector",
                "lote",
                "cultivo",
                "unidad_medida",
                "fecha_siembra",
                "cantidad_sembrada",
            ]
        )

    def clean(self):
        cleaned_data = super().clean()
        predio = cleaned_data.get("predio")
        sector = cleaned_data.get("sector")
        lote = cleaned_data.get("lote")

        if sector and predio and sector.predio_id != predio.pk:
            self.add_error("sector", "El sector no pertenece al predio seleccionado.")
        if lote and sector and lote.sector_id != sector.pk:
            self.add_error("lote", "El lote no pertenece al sector seleccionado.")

        return cleaned_data

    class Media:
        js = (
            "produccion/admin/unidades_por_contexto.js",
            "produccion/registro_siembra.js",
        )


class _SectorFilterSelect(forms.Select):
    def create_option(
        self,
        name,
        value,
        label,
        selected,
        index,
        subindex=None,
        attrs=None,
    ):
        option = super().create_option(
            name,
            value,
            label,
            selected,
            index,
            subindex=subindex,
            attrs=attrs,
        )
        sector = getattr(value, "instance", None)
        if sector is not None:
            option["attrs"]["data-predio-id"] = str(sector.predio_id)
        return option


class SiembrasActivasFilterForm(forms.Form):
    predio = forms.ModelChoiceField(
        queryset=Predio.objects.order_by("nombre"),
        label="Predio",
        required=False,
        empty_label="Todos los predios",
    )
    sector = forms.ModelChoiceField(
        queryset=Sector.objects.select_related("predio").order_by(
            "predio__nombre",
            "nombre",
        ),
        label="Sector",
        required=False,
        empty_label="Todos los sectores",
        widget=_SectorFilterSelect(),
    )
    cultivo = forms.ModelChoiceField(
        queryset=Cultivo.objects.order_by("nombre"),
        label="Cultivo",
        required=False,
        empty_label="Todos los cultivos",
    )

    def clean(self):
        cleaned_data = super().clean()
        predio = cleaned_data.get("predio")
        sector = cleaned_data.get("sector")
        if sector and not predio:
            self.add_error("predio", "Selecciona un predio antes de elegir un sector.")
        if predio and sector and sector.predio_id != predio.pk:
            self.add_error("sector", "El sector no pertenece al predio seleccionado.")
        return cleaned_data

    class Media:
        js = ("produccion/filtro_siembras_activas.js",)


class CosechaRegistroForm(forms.ModelForm):
    class Meta:
        model = Cosecha
        fields = ["siembra", "cantidad_cosechada", "unidad_medida", "fecha_cosecha"]
        labels = {
            "siembra": "Siembra activa",
            "unidad_medida": "Unidad de medida",
            "fecha_cosecha": "Fecha de cosecha",
            "cantidad_cosechada": "Cantidad cosechada",
        }
        widgets = {"fecha_cosecha": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        disponibles = Q(
            cosecha__isnull=True,
            estado=Siembra.Estado.CONFIRMADA,
        )
        siembras = Siembra.objects.filter(disponibles)
        siembra_actual_id = self.instance.siembra_id
        if siembra_actual_id is not None:
            siembras = Siembra.objects.filter(disponibles | Q(pk=siembra_actual_id))
        siembra_field = self.fields["siembra"]
        siembra_field.queryset = siembras
        _reemplazar_widget_select(
            siembra_field,
            _SiembraSelect(
                attrs=dict(_widget_de_campo(siembra_field).attrs),
                choices=siembra_field.choices,
            ),
        )

        unidades, cultivos_por_unidad = _opciones_para_etapa(
            UnidadPermitida.Etapa.COSECHA,
        )
        unidad_field = self.fields["unidad_medida"]
        unidad_field.queryset = unidades
        _reemplazar_widget_select(
            unidad_field,
            _UnidadMedidaSelect(
                cultivos_por_unidad,
                attrs=dict(_widget_de_campo(unidad_field).attrs),
                choices=unidad_field.choices,
            ),
        )

    class Media:
        js = (
            "produccion/admin/unidades_por_contexto.js",
            "produccion/registro_cosecha.js",
        )


class CosechaForm(forms.ModelForm):
    class Meta:
        model = Cosecha
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        siembra_id = _id_desde_valor(
            self.data.get("siembra")
            or self.initial.get("siembra")
            or self.instance.siembra_id
        )
        cultivo_id = None
        if siembra_id is not None:
            cultivo_id = (
                Siembra.objects.filter(pk=siembra_id)
                .values_list("cultivo_id", flat=True)
                .first()
            )

        unidades, cultivos_por_unidad = _opciones_para_etapa(
            UnidadPermitida.Etapa.COSECHA,
            cultivo_id,
        )
        unidad_field = self.fields["unidad_medida"]
        unidad_field.queryset = unidades
        _reemplazar_widget_select(
            unidad_field,
            _UnidadMedidaSelect(
                cultivos_por_unidad,
                attrs=dict(_widget_de_campo(unidad_field).attrs),
                choices=unidad_field.choices,
            ),
        )
        siembra_field = self.fields["siembra"]
        disponibles = Q(estado=Siembra.Estado.CONFIRMADA)
        siembras = Siembra.objects.filter(disponibles)
        if self.instance.siembra_id is not None:
            siembras = Siembra.objects.filter(
                disponibles | Q(pk=self.instance.siembra_id)
            )
        siembra_field.queryset = siembras
        _reemplazar_widget_select(
            siembra_field,
            _SiembraSelect(
                attrs=dict(_widget_de_campo(siembra_field).attrs),
                choices=siembra_field.choices,
            ),
        )
        unidad_field.error_messages.update(
            {
                "required": "Selecciona una unidad de cosecha permitida.",
                "invalid_choice": (
                    "La unidad seleccionada no está permitida para cosechar "
                    "este cultivo."
                ),
            }
        )

    class Media:
        js = ("produccion/admin/unidades_por_contexto.js",)


class _UnidadMedidaSelect(forms.Select):
    def __init__(self, cultivos_por_unidad, **kwargs):
        super().__init__(**kwargs)
        self.cultivos_por_unidad = cultivos_por_unidad

    def create_option(
        self,
        name,
        value,
        label,
        selected,
        index,
        subindex=None,
        attrs=None,
    ):
        option = super().create_option(
            name,
            value,
            label,
            selected,
            index,
            subindex=subindex,
            attrs=attrs,
        )
        if value is not None:
            cultivos = self.cultivos_por_unidad.get(str(value), [])
            if cultivos:
                option["attrs"]["data-cultivos"] = ",".join(cultivos)
        return option


class _SiembraSelect(forms.Select):
    def create_option(
        self,
        name,
        value,
        label,
        selected,
        index,
        subindex=None,
        attrs=None,
    ):
        option = super().create_option(
            name,
            value,
            label,
            selected,
            index,
            subindex=subindex,
            attrs=attrs,
        )
        siembra = getattr(value, "instance", None)
        if siembra is not None:
            option["attrs"]["data-cultivo"] = str(siembra.cultivo_id)
        return option
