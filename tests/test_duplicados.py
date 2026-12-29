import pandas as pd
import pytest

from detector_phishing.datos.agrupar import eliminar_duplicados
from detector_phishing.datos.duplicados import fragmentos, ids_a_conservar, similitud_jaccard


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("tu cuenta ha caducado", {"tu cuenta ha", "cuenta ha caducado"}),
        ("a b c a b c", {"a b c", "b c a", "c a b"}),
        ("tres palabras justas", {"tres palabras justas"}),
        ("muy corto", {"muy corto"}),
        ("", set()),
    ],
)
def test_fragmentos(texto, esperado):
    assert fragmentos(texto) == esperado


def test_fragmentos_con_otro_tamano():
    assert fragmentos("uno dos tres", n=2) == {"uno dos", "dos tres"}


@pytest.mark.parametrize(
    ("a", "b", "esperado"),
    [
        ({"x", "y"}, {"x", "y"}, 1.0),
        ({"x"}, {"y"}, 0.0),
        ({"x", "y", "z"}, {"y", "z", "w"}, 0.5),
        ({"x"}, set(), 0.0),
        (set(), set(), 0.0),
    ],
)
def test_similitud_jaccard(a, b, esperado):
    assert similitud_jaccard(a, b) == pytest.approx(esperado)


def grupo(*filas):
    return pd.DataFrame(filas, columns=["id", "uso", "etiqueta"])


def test_conservar_uno_solo():
    correos = grupo(("a", "entrenamiento", 1), ("b", "entrenamiento", 1))
    assert ids_a_conservar(correos) == ["a"]


def test_conservar_da_prioridad_a_la_prueba_externa():
    correos = grupo(("a", "entrenamiento", 1), ("b", "externa", 1), ("c", "externa", 1))
    assert ids_a_conservar(correos) == ["b"]


def test_conservar_ninguno_si_las_etiquetas_se_contradicen():
    correos = grupo(("a", "entrenamiento", 0), ("b", "externa", 1))
    assert ids_a_conservar(correos) == []


def test_conservar_descarta_antes_la_fuente_complementaria():
    correos = grupo(("a", "complementaria", 1), ("b", "entrenamiento", 0))
    assert ids_a_conservar(correos) == ["b"]


def test_conservar_en_el_proceso_completo():
    base = " ".join(f"palabra{i}" for i in range(60))
    correos = pd.DataFrame(
        {
            "id": ["original", "variante", "distinto"],
            "uso": ["entrenamiento", "externa", "entrenamiento"],
            "etiqueta": [1, 1, 0],
            "texto_limpio": [base, base + " final cambiado", "reunión del equipo el lunes"],
        }
    )
    assert eliminar_duplicados(correos)["id"].tolist() == ["variante", "distinto"]
