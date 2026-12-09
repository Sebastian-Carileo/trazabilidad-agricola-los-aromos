import re
import unicodedata

from django.core.exceptions import ValidationError


_RUT_PATTERN = re.compile(r"[0-9]{7,8}[0-9K]\Z")
_NAME_SEPARATORS = {"-", "'", "’"}


def compactar_rut(value: str) -> str:
    rut = unicodedata.normalize("NFKC", value or "").strip().upper()
    return re.sub(r"[.\s-]+", "", rut)


def normalizar_nombre(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value or "").split())


def validar_nombre(value: str) -> None:
    nombre = normalizar_nombre(value)
    if not nombre:
        return

    def es_letra(caracter: str) -> bool:
        return unicodedata.category(caracter).startswith(("L", "M"))

    if not es_letra(nombre[0]) or not es_letra(nombre[-1]):
        raise ValidationError(
            "El nombre debe comenzar y terminar con una letra.",
            code="invalid_name",
        )

    for indice, caracter in enumerate(nombre):
        if es_letra(caracter) or caracter == " ":
            continue
        if caracter in _NAME_SEPARATORS:
            if (
                indice == 0
                or indice == len(nombre) - 1
                or not es_letra(nombre[indice - 1])
                or not es_letra(nombre[indice + 1])
            ):
                raise ValidationError(
                    "Los guiones y apóstrofos deben ir entre letras.",
                    code="invalid_name",
                )
            continue
        raise ValidationError(
            "El nombre solo puede incluir letras, espacios, guiones y apóstrofos.",
            code="invalid_name",
        )


def normalizar_rut(value: str) -> str:
    compactado = compactar_rut(value)
    if not _RUT_PATTERN.fullmatch(compactado):
        raise ValidationError(
            "Ingresa un RUT con 7 u 8 dígitos y su dígito verificador.",
            code="invalid_rut_format",
        )
    cuerpo = re.sub(r"\B(?=(?:\d{3})+(?!\d))", ".", compactado[:-1])
    return f"{cuerpo}-{compactado[-1]}"


def validar_rut(value: str) -> None:
    rut = normalizar_rut(value)
    cuerpo, digito_ingresado = rut.split("-")
    cuerpo = cuerpo.replace(".", "")
    suma = 0
    factor = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1

    resto = 11 - suma % 11
    digito_esperado = "0" if resto == 11 else "K" if resto == 10 else str(resto)
    if digito_ingresado != digito_esperado:
        raise ValidationError(
            "El dígito verificador del RUT no es válido.",
            code="invalid_rut_checksum",
        )
