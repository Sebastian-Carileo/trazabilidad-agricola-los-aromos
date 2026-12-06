from django.db import migrations


UNIDAD_DENSIDAD = "Plantas por metro cuadrado (plantas/m²)"


def agregar_unidades_siembra(apps, schema_editor):
    alias = schema_editor.connection.alias
    Cultivo = apps.get_model("produccion", "Cultivo")
    UnidadMedida = apps.get_model("produccion", "UnidadMedida")
    UnidadPermitida = apps.get_model("produccion", "UnidadPermitida")

    densidad, _ = UnidadMedida.objects.using(alias).get_or_create(
        nombre=UNIDAD_DENSIDAD
    )
    gramos, _ = UnidadMedida.objects.using(alias).get_or_create(
        nombre="Gramos (g) de semilla"
    )
    kilogramos, _ = UnidadMedida.objects.using(alias).get_or_create(
        nombre="Kilogramos (kg)"
    )

    for nombre in ("Cerezas", "Uva de mesa y vino"):
        cultivo = Cultivo.objects.using(alias).get(nombre=nombre)
        UnidadPermitida.objects.using(alias).get_or_create(
            cultivo=cultivo,
            unidad_medida=densidad,
            etapa="siembra",
        )

    for nombre in ("Choclo", "Trigo, maíz y avena"):
        cultivo = Cultivo.objects.using(alias).get(nombre=nombre)
        for unidad in (kilogramos, gramos):
            UnidadPermitida.objects.using(alias).get_or_create(
                cultivo=cultivo,
                unidad_medida=unidad,
                etapa="siembra",
            )


class Migration(migrations.Migration):
    dependencies = [
        ("produccion", "0005_seed_crop_unit_matrix"),
    ]

    operations = [
        migrations.RunPython(
            agregar_unidades_siembra,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
