import pytest

from detector_phishing.datos.limpieza import limpiar_texto, texto_legible
from detector_phishing.explicacion import explicar
from detector_phishing.modelos.base import crear_modelo

MALO = "Su cuenta ha sido bloqueada. Verifique su contraseña ya!"
BUENO = "Nos vemos el lunes en la reunión. Llevo el acta del equipo."


@pytest.fixture
def paquete():
    textos = [limpiar_texto(MALO), limpiar_texto(BUENO)] * 10
    modelo = crear_modelo(10).fit(textos, [1, 0] * 10)
    return {"modelo": modelo, "variante": "con_marcas", "umbral_alto": 0.9}


def test_los_aportes_suman_exactamente_la_probabilidad_del_modelo(paquete):
    cuerpo = f"{BUENO}\n{MALO} Verifique su contraseña en http://banco.example"
    esperada = paquete["modelo"].predict_proba([limpiar_texto(texto_legible("Hola", cuerpo))])[0, 1]
    assert explicar("Hola", cuerpo, paquete).probabilidad == pytest.approx(esperada)


def test_senala_la_frase_sospechosa_en_el_texto_original(paquete):
    explicacion = explicar("", f"{BUENO} {MALO}", paquete)
    frases = [p.texto for p in explicacion.frases_sospechosas()]
    assert set(frases) == {"Su cuenta ha sido bloqueada", "Verifique su contraseña ya!"}
    for parte in explicacion.palabras:
        assert explicacion.texto[parte.inicio : parte.fin] == parte.texto


def test_niveles(paquete):
    assert explicar("", MALO, paquete).nivel == "phishing probable"
    assert explicar("", BUENO, paquete).nivel == "sin señales claras"


def test_sin_marcas_no_senala_enlaces(paquete):
    palabras = explicar(
        "", f"{MALO} http://x.example", {**paquete, "variante": "sin_marcas"}
    ).palabras
    assert not [p for p in palabras if "http" in p.texto]


def test_correo_vacio(paquete):
    assert explicar("", "", paquete).frases_sospechosas() == []
