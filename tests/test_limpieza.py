import pandas as pd
import pytest

from detector_phishing.datos.fuentes import FUENTES
from detector_phishing.datos.limpieza import es_util, limpiar_texto, texto_legible, trocear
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


def test_las_formas_de_ocultar_datos_quedan_iguales():
    oculto = "Escribe a <EMAIL> o llama al <TELEFONO> hoy"
    visible = "Escribe a <mailto:ana@correo[.]example> o llama al 55 12 34 56 hoy"
    assert limpiar_texto(texto_legible("", oculto)) == limpiar_texto(texto_legible("", visible))


def test_quita_etiquetas_html_e_imagenes_incrustadas():
    assert (
        limpiar_texto(texto_legible("", "<p>Hola</p> [cid:image001.png] equipo")) == "hola equipo"
    )


def test_es_util_descarta_vacios_y_otros_alfabetos():
    assert es_util("Tu factura de este mes ya está disponible")
    assert not es_util("ok")
    assert not es_util("您的账户已被暂停" * 10 + " please verify your account now")


def test_preparar_tabla_descarta_inutiles_y_clases_no_fiables():
    fuente = next(f for f in FUENTES if f.nombre == "spearphishmx")
    original = pd.DataFrame(
        {
            "asunto": ["Aviso importante", None, "Reunión del lunes"],
            "cuerpo_sanitizado": ["Confirma tu cuenta hoy mismo", "ok", "Nos vemos a las diez"],
            "etiqueta": [1, 1, 0],
        }
    )
    tabla = preparar_tabla(original, fuente)

    assert tabla["id"].tolist() == ["spearphishmx-0"]
    assert tabla["texto_limpio"].tolist() == ["aviso importante confirma tu cuenta hoy mismo"]
    assert tabla[["idioma", "uso", "etiqueta"]].iloc[0].tolist() == ["es", "complementaria", 1]


def test_trocear_recuerda_de_donde_sale_cada_pieza():
    texto = "İUrgente! Llama al 55 12 34 o entra en www.banco.example"
    trozos = {p.termino: texto[p.inicio : p.fin] for p in trocear(texto)}
    assert trozos["llama"] == "Llama"
    assert trozos["marcanumero"] == "55 12 34"
    assert trozos["marcaurl"] == "www.banco.example"
