from django.db import migrations


CROP_SPLITS = {
    "Brócoli y coliflor": ("Brócoli", "Coliflor"),
    "Trigo, maíz y avena": ("Trigo", "Maíz", "Avena"),
}


def separar_cultivos_compuestos(apps, schema_editor):
    alias = schema_editor.connection.alias
    Cultivo = apps.get_model("produccion", "Cultivo")
    Siembra = apps.get_model("produccion", "Siembra")
    UnidadPermitida = apps.get_model("produccion", "UnidadPermitida")

    cultivos_origen = {}
    unidades_por_cultivo = {}
    for nombre_origen in CROP_SPLITS:
        cultivo_origen = (
            Cultivo.objects.using(alias).filter(nombre=nombre_origen).first()
        )
        if cultivo_origen is None:
            raise RuntimeError(
                f"No se encontró el cultivo compuesto '{nombre_origen}'."
            )

        if Siembra.objects.using(alias).filter(cultivo_id=cultivo_origen.pk).exists():
            raise RuntimeError(
                f"No se puede separar '{nombre_origen}': existen siembras "
                "históricas asociadas y deben reasignarse manualmente."
            )

        unidades = list(
            UnidadPermitida.objects.using(alias)
            .filter(cultivo_id=cultivo_origen.pk)
            .values_list("unidad_medida_id", "etapa")
        )
        if not unidades:
            raise RuntimeError(
                f"El cultivo compuesto '{nombre_origen}' no tiene unidades "
                "permitidas para copiar."
            )

        cultivos_origen[nombre_origen] = cultivo_origen
        unidades_por_cultivo[nombre_origen] = unidades

    for nombre_origen, nombres_nuevos in CROP_SPLITS.items():
        for nombre_nuevo in nombres_nuevos:
            cultivo_nuevo, _ = Cultivo.objects.using(alias).get_or_create(
                nombre=nombre_nuevo
            )
            for unidad_medida_id, etapa in unidades_por_cultivo[nombre_origen]:
                UnidadPermitida.objects.using(alias).get_or_create(
                    cultivo_id=cultivo_nuevo.pk,
                    unidad_medida_id=unidad_medida_id,
                    etapa=etapa,
                )

    for cultivo_origen in cultivos_origen.values():
        cultivo_origen.delete(using=alias)


class Migration(migrations.Migration):
    dependencies = [
        ("produccion", "0006_add_seeding_units_for_crops"),
    ]

    operations = [
        migrations.RunPython(separar_cultivos_compuestos),
    ]
