import unicodedata

from django.core.exceptions import ValidationError


class PasswordMaximumLengthValidator:
    def __init__(self, max_length=128):
        self.max_length = max_length

    def validate(self, password, user=None):
        if len(password) > self.max_length:
            raise ValidationError(
                f"La contraseña no puede superar los {self.max_length} caracteres.",
                code="password_too_long",
                params={"max_length": self.max_length},
            )

    def get_help_text(self):
        return f"Usa como máximo {self.max_length} caracteres."


class PasswordContainsUppercaseValidator:
    def validate(self, password, user=None):
        if not any(character.isupper() for character in password):
            raise ValidationError(
                "La contraseña debe incluir al menos una mayúscula.",
                code="password_no_uppercase",
            )

    def get_help_text(self):
        return "Incluye al menos una mayúscula."


class PasswordContainsNumberValidator:
    def validate(self, password, user=None):
        if not any(character.isdecimal() for character in password):
            raise ValidationError(
                "La contraseña debe incluir al menos un número.",
                code="password_no_number",
            )

    def get_help_text(self):
        return "Incluye al menos un número."


class PasswordContainsSymbolValidator:
    def validate(self, password, user=None):
        if not any(
            unicodedata.category(character)[0] in {"P", "S"}
            for character in password
        ):
            raise ValidationError(
                "La contraseña debe incluir al menos un símbolo, "
                "como @, ?, % o una coma.",
                code="password_no_symbol",
            )

    def get_help_text(self):
        return "Incluye al menos un símbolo, como @, ?, % o una coma."


class PasswordSequenceValidator:
    def validate(self, password, user=None):
        for index in range(len(password) - 2):
            sequence = password[index : index + 3]
            if all(character.isdecimal() for character in sequence):
                digits = tuple(int(character) for character in sequence)
                if digits[1] - digits[0] == digits[2] - digits[1] in (-1, 1):
                    raise ValidationError(
                        "La contraseña no puede incluir tres números consecutivos "
                        "en orden ascendente o descendente.",
                        code="password_sequential_digits",
                    )

            if (
                all(character.isalpha() for character in sequence)
                and len({character.casefold() for character in sequence}) == 1
            ):
                raise ValidationError(
                    "La contraseña no puede repetir una letra tres veces seguidas.",
                    code="password_repeated_letters",
                )

    def get_help_text(self):
        return (
            "No uses tres números consecutivos en orden ascendente o descendente "
            "ni repitas la misma letra tres veces seguidas."
        )
