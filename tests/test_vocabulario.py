import pandas as pd

from detector_phishing.datos.limpieza import limpiar_texto
from detector_phishing.modelos.vocabulario import elegir_vocabulario, nombres_propios


def correos(fuente, textos):
    tabla = pd.DataFrame({"fuente": fuente, "texto": textos})
    tabla["texto_limpio"] = tabla["texto"].map(limpiar_texto)
    return tabla


def test_nombres_propios_ignora_el_comienzo_de_frase():
    textos = pd.Series(["Urgente aviso para Marta hoy", "Urgente, llama a Marta y espera"])
    assert nombres_propios(textos) == {"marta"}


def test_quita_el_nombre_de_una_fuente_pero_no_el_comun_a_todas():
    a = correos("a", ["please ask Vince about it, Dear friend"] * 3)
    b = correos("b", ["we wrote to our Dear client"] * 3)
    vocabulario = elegir_vocabulario(pd.concat([a, b]), "texto_limpio", 1)
    assert "dear" in vocabulario
    assert not [t for t in vocabulario if "vince" in t.split()]
