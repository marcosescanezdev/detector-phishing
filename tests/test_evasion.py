import json

import numpy as np

from detector_phishing.modelos.base import crear_modelo
from detector_phishing.modelos.entrenar_base import CARPETA_INFORMES
from detector_phishing.modelos.evasion import atacar, fragmentos, puntuar
from detector_phishing.modelos.informe_evasion import CARPETA_GRAFICAS, grafica, graficas_web

MALO = "su cuenta ha sido bloqueada verifique su contraseña ya"
BUENO = "nos vemos el lunes en la reunión llevo el acta del equipo"


def test_los_fragmentos_cubren_todo_el_correo_y_no_pasan_del_tamano():
    palabras = [str(i) for i in range(237)]
    partes = [f.split() for f in fragmentos(palabras, 50)]
    assert {p for parte in partes for p in parte} == set(palabras)
    assert all(len(parte) == 50 for parte in partes)
    assert partes[-1][-1] == "236"
    assert fragmentos(palabras, None) == [" ".join(palabras)]
    assert fragmentos(palabras[:50], 50) == [" ".join(palabras[:50])]


def test_los_ataques_conservan_el_correo_y_anaden_todo_el_relleno():
    relleno = [f"r{i}" for i in range(33)]
    for ataque in ("al_final", "intercalado"):
        resultado = atacar(f"{MALO} {BUENO}", relleno, ataque).split()
        assert [p for p in resultado if p in relleno] == relleno
        assert " ".join(p for p in resultado if p not in relleno) == f"{MALO} {BUENO}"
    assert atacar(MALO, [], "intercalado") == MALO


def test_puntuar_por_fragmentos_resiste_el_relleno_al_final():
    modelo = crear_modelo(10, 1).fit([MALO, BUENO] * 10, [1, 0] * 10)
    atacado = atacar(MALO, (BUENO.split() * 20), "al_final")
    entero, por_tramos = puntuar(modelo, [atacado])[0], puntuar(modelo, [atacado], 10)[0]
    assert entero < 0.5 < por_tramos
    # Cada correo recibe su propio máximo, en orden.
    np.testing.assert_allclose(
        puntuar(modelo, [BUENO, atacado, BUENO], 10)[[0, 2]], puntuar(modelo, [BUENO], 10)[0]
    )


def test_las_graficas_publicadas_son_las_del_informe():
    datos = json.loads((CARPETA_INFORMES / "evasion.json").read_text("utf-8"))
    assert (CARPETA_INFORMES / "evasion.svg").read_text("utf-8") == grafica(datos)
    for nombre, svg in graficas_web(datos).items():
        assert (CARPETA_GRAFICAS / nombre).read_text("utf-8") == svg
