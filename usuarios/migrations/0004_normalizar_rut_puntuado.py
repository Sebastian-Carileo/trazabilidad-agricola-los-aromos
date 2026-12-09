import re
import unicodedata

from django.db import migrations


_RUT_PATTERN = re.compile(r"[0-9]{7,8}[0-9K]\Z")


def _normalizar_rut(rut, usuario_id):
    compacto = re.sub(
        r"[.\s-]+",
        "",
        unicodedata.normalize("NFKC", rut or "").strip().upper(),
    )
    if not _RUT_PATTERN.fullmatch(compacto):
        raise RuntimeError(
            f"El usuario {usuario_id} tiene un RUT con formato inválido."
        )

    cuerpo, digito_ingresado = compacto[:-1], compacto[-1]
    suma = 0
    factor = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1

    resto = 11 - suma % 11
    digito_esperado = "0" if resto == 11 else "K" if resto == 10 else str(resto)
    if digito_ingresado != digito_esperado:
        raise RuntimeError(
            f"El usuario {usuario_id} tiene un RUT con dígito verificador inválido."
        )

    cuerpo_puntuado = re.sub(
        r"\B(?=(?:\d{3})+(?!\d))",
        ".",
        cuerpo,
    )
    return f"{cuerpo_puntuado}-{digito_ingresado}"


def normalizar_ruts_existentes(apps, schema_editor):
    Usuario = apps.get_model("usuarios", "Usuario")
    db_alias = schema_editor.connection.alias
    valores_normalizados = {}
    cambios = []

    registros = (
        Usuario.objects.using(db_alias)
        .values_list("pk", "rut")
        .iterator()
    )
    for usuario_id, rut in registros:
        rut_normalizado = _normalizar_rut(rut, usuario_id)
        otro_usuario_id = valores_normalizados.get(rut_normalizado)
        if otro_usuario_id is not None:
            raise RuntimeError(
                "Los usuarios "
                f"{otro_usuario_id} y {usuario_id} tendrían el mismo RUT "
                "después de normalizar."
            )

        valores_normalizados[rut_normalizado] = usuario_id
        if rut != rut_normalizado:
            cambios.append((usuario_id, rut_normalizado))

    for usuario_id, rut_normalizado in cambios:
        Usuario.objects.using(db_alias).filter(pk=usuario_id).update(
            rut=rut_normalizado,
        )


def quitar_puntuacion_ruts(apps, schema_editor):
    Usuario = apps.get_model("usuarios", "Usuario")
    db_alias = schema_editor.connection.alias
    cambios = []

    registros = (
        Usuario.objects.using(db_alias)
        .values_list("pk", "rut")
        .iterator()
    )
    for usuario_id, rut in registros:
        rut_sin_puntos = rut.replace(".", "")
        if rut_sin_puntos != rut:
            cambios.append((usuario_id, rut_sin_puntos))

    for usuario_id, rut_sin_puntos in cambios:
        Usuario.objects.using(db_alias).filter(pk=usuario_id).update(
            rut=rut_sin_puntos,
        )


class Migration(migrations.Migration):

    dependencies = [
        ("usuarios", "0003_alter_usuario_options"),
    ]

    operations = [
        migrations.RunPython(
            normalizar_ruts_existentes,
            quitar_puntuacion_ruts,
        ),
    ]
