import pandas as pd
import pytest

from detector_phishing.datos.fuentes import FUENTES
from detector_phishing.datos.limpieza import es_util, limpiar_texto, texto_legible
from detector_phishing.datos.preparar import preparar_tabla


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("Entra en https://banco.example/login?id=3 ya", "entra en marcaurl ya"),
        ("Visita www.banco.example ahora", "visita marcaurl ahora"),
        ("Enlace hxxps://malo[.]example/x aquí", "enlace marcaurl aquí"),
        ("Escribe a ana.lopez@correo.example. Gracias", "escribe a marcaemail gracias"),
        ("Debes 1.250,50 € antes del 12/03/2025", "debes marcanumero € antes del marcanumero"),
        ("¡¡URGENTE!! Tu contraseña_caduca", "urgente ! ! tu contraseña caduca"),
    ],
)
def test_limpiar_texto(entrada, esperado):
    assert limpiar_texto(entrada) == esperado


@pytest.mark.parametrize(
    ("normal", "separado"),
    [
        ("Don't wait, click now!", "don ' t wait , click now !"),
        ("Go to http://www.shop.example now", "go to http : / / www . shop . example now"),
        ("Mail bob@shop.example now", "mail bob @ shop . example now"),
        ("Pay $1,500.00 today", "pay $ 1 , 500 . 00 today"),
    ],
)
def test_el_formato_de_enron_queda_igual_que_el_normal(normal, separado):
    assert limpiar_texto(normal) == limpiar_texto(separado)


def test_texto_legible_quita_trucos_pero_conserva_la_redaccion():
    assert texto_legible("Aviso", "Tu cuenta Pa\u200bypal&nbsp;caduca.") == (
        "Aviso\nTu cuenta Paypal caduca."
    )


def test_es_util_descarta_vacios_y_otros_alfabetos():
    assert es_util("Tu factura de este mes ya está disponible")
    assert not es_util("ok")
    assert not es_util("您的账户已被暂停" * 10 + " please verify your account now")


def test_preparar_tabla_conserva_origen_y_descarta_inutiles():
    fuente = next(f for f in FUENTES if f.nombre == "spearphishmx")
    original = pd.DataFrame(
        {
            "subject": ["Aviso importante", None],
            "cuerpo_sanitizado": ["Confirma tu cuenta hoy mismo", "ok"],
            "label": [1, 0],
        }
    )
    tabla = preparar_tabla(original, fuente)

    assert tabla["id"].tolist() == ["spearphishmx-0"]
    assert tabla["texto_limpio"].tolist() == ["aviso importante confirma tu cuenta hoy mismo"]
    assert tabla[["idioma", "uso", "etiqueta"]].iloc[0].tolist() == ["es", "externa", 1]
