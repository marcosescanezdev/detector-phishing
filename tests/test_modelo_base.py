import pandas as pd

from detector_phishing.modelos.base import crear_modelo, quitar_marcas
from detector_phishing.modelos.entrenar_base import agrupar_campanas


def test_quitar_marcas():
    assert quitar_marcas("entra en marcaurl antes de marcanumero horas") == (
        "entra en antes de horas"
    )


def test_el_modelo_aprende_un_caso_sencillo():
    textos = ["verifica tu cuenta ya !", "nos vemos en la reunión"] * 10
    modelo = crear_modelo().fit(textos, [1, 0] * 10)
    assert modelo.predict(["verifica tu cuenta", "vemos la reunión"]).tolist() == [1, 0]


def test_agrupar_campanas_une_variantes_de_la_misma_estafa():
    textos = pd.Series(
        [
            "su paquete está retenido en aduanas pague ahora la tasa de envío",
            "ana su paquete está retenido en aduanas pague ahora la tasa",
            "adjunto el acta de la reunión del departamento de ayer",
        ]
    )
    a, b, c = agrupar_campanas(textos)
    assert a == b != c
