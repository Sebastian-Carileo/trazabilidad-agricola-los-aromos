from django.db import migrations


CROP_UNITS = {
    "Lechuga": {
        "siembra": ("Gramos (g) de semilla", "Plantín (unidad)"),
        "cosecha": ("Unidad (cabeza)",),
    },
    "Papa": {
        "siembra": ("Kilogramos (kg)", "Quintales (qq)"),
        "cosecha": ("Kilogramos (kg)", "Quintales (qq)"),
    },
    "Zanahoria": {
        "siembra": ("Gramos (g) de semilla",),
        "cosecha": ("Kilogramos (kg)",),
    },
    "Betarraga": {
        "siembra": ("Gramos (g) de semilla",),
        "cosecha": ("Atado (unidad)", "Kilogramos (kg)"),
    },
    "Acelga": {
        "siembra": ("Gramos (g) de semilla", "Plantín (unidad)"),
        "cosecha": ("Atado (unidad)",),
    },
    "Cebollín": {
        "siembra": ("Gramos (g) de semilla", "Plantín (unidad)"),
        "cosecha": ("Atado (unidad)", "Vara individual"),
    },
    "Perejil": {
        "siembra": ("Gramos (g) de semilla",),
        "cosecha": ("Atado (unidad)", "Maceta"),
    },
    "Tomate": {
        "siembra": ("Gramos (g) de semilla", "Plantín (unidad)"),
        "cosecha": ("Kilogramos (kg)",),
    },
    "Choclo": {
        "cosecha": ("Unidad (mazorca)", "Kilogramos (kg)"),
    },
    "Porotos (y poroto metro)": {
        "siembra": ("Gramos (g) de semilla",),
        "cosecha": ("Kilogramos (kg)",),
    },
    "Brócoli y coliflor": {
        "siembra": ("Gramos (g) de semilla", "Plantín (unidad)"),
        "cosecha": ("Unidad (cabeza)",),
    },
    "Uva de mesa y vino": {
        "cosecha": ("Kilogramos (kg)", "Caja", "Toneladas (t)"),
    },
    "Cerezas": {
        "cosecha": ("Kilogramos (kg)", "Caja"),
    },
    "Trigo, maíz y avena": {
        "cosecha": ("Quintales (qq)", "Toneladas (t)"),
    },
}


def crear_matriz_unidades(apps, schema_editor):
    alias = schema_editor.connection.alias
    Cultivo = apps.get_model("produccion", "Cultivo")
    UnidadMedida = apps.get_model("produccion", "UnidadMedida")
    UnidadPermitida = apps.get_model("produccion", "UnidadPermitida")

    unidades = {}
    for etapas in CROP_UNITS.values():
        for nombres in etapas.values():
            for nombre in nombres:
                unidad, _ = UnidadMedida.objects.using(alias).get_or_create(
                    nombre=nombre
                )
                unidades[nombre] = unidad

    for nombre_cultivo, etapas in CROP_UNITS.items():
        cultivo, _ = Cultivo.objects.using(alias).get_or_create(
            nombre=nombre_cultivo
        )
        for etapa, nombres_unidad in etapas.items():
            for nombre_unidad in nombres_unidad:
                UnidadPermitida.objects.using(alias).get_or_create(
                    cultivo=cultivo,
                    unidad_medida=unidades[nombre_unidad],
                    etapa=etapa,
                )


class Migration(migrations.Migration):
    dependencies = [
        ("produccion", "0004_unidadpermitida"),
    ]

    operations = [
        migrations.RunPython(
            crear_matriz_unidades,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
