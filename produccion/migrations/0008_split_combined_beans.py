from django.db import migrations


NOMBRE_ORIGEN = "Porotos (y poroto metro)"
NOMBRES_NUEVOS = ("Poroto tórtola", "Poroto verde")


def separar_porotos(apps, schema_editor):
    alias = schema_editor.connection.alias
    Cultivo = apps.get_model("produccion", "Cultivo")
    Siembra = apps.get_model("produccion", "Siembra")
    UnidadPermitida = apps.get_model("produccion", "UnidadPermitida")

    cultivo_origen = (
        Cultivo.objects.using(alias).filter(nombre=NOMBRE_ORIGEN).first()
    )
    if cultivo_origen is None:
        raise RuntimeError(
            f"No se encontró el cultivo compuesto '{NOMBRE_ORIGEN}'."
        )

    if Siembra.objects.using(alias).filter(cultivo_id=cultivo_origen.pk).exists():
        raise RuntimeError(
            f"No se puede separar '{NOMBRE_ORIGEN}': existen siembras "
            "históricas asociadas y deben reasignarse manualmente."
        )

    unidades = list(
        UnidadPermitida.objects.using(alias)
        .filter(cultivo_id=cultivo_origen.pk)
        .values_list("unidad_medida_id", "etapa")
    )
    if not unidades:
        raise RuntimeError(
            f"El cultivo compuesto '{NOMBRE_ORIGEN}' no tiene unidades "
            "permitidas para copiar."
        )

    for nombre_nuevo in NOMBRES_NUEVOS:
        cultivo_nuevo, _ = Cultivo.objects.using(alias).get_or_create(
            nombre=nombre_nuevo
        )
        for unidad_medida_id, etapa in unidades:
            UnidadPermitida.objects.using(alias).get_or_create(
                cultivo_id=cultivo_nuevo.pk,
                unidad_medida_id=unidad_medida_id,
                etapa=etapa,
            )

    cultivo_origen.delete(using=alias)


class Migration(migrations.Migration):
    dependencies = [
        ("produccion", "0007_split_combined_crops"),
    ]

    operations = [
        migrations.RunPython(separar_porotos),
    ]
