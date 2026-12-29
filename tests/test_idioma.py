import pytest

from detector_phishing.idioma import detectar_idioma


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("please confirm your account to avoid the suspension of our service", "en"),
        ("confirme su cuenta para evitar la suspensión del servicio", "es"),
        ("bitte beachten sie die angebote unserer werbepartner", None),
        ("marcaurl marcanumero", None),
        ("", None),
    ],
)
def test_detectar_idioma(texto, esperado):
    assert detectar_idioma(texto) == esperado
