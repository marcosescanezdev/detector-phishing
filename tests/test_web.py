"""La demo en JavaScript debe dar lo mismo que el código de Python."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from detector_phishing.datos.limpieza import es_util, limpiar_texto, texto_legible
from detector_phishing.explicacion import explicar
from detector_phishing.idioma import detectar_idioma
from detector_phishing.modelos.base import crear_modelo
from detector_phishing.modelos.exportar_web import (
    CARPETA_WEB,
    exportar,
    exportar_entidades,
    exportar_resultados,
)
from detector_phishing.modelos.nombres import es_nombre_completo

NODE = shutil.which("node")
GUION = Path(__file__).parent / "web" / "analizar.mjs"
pytestmark = pytest.mark.skipif(NODE is None, reason="hace falta Node.js")

MALO = "Su cuenta ha sido bloqueada. Verifique su contraseña ya!! en http://banco.example/a?b=1"
BUENO = "Nos vemos el lunes en la reunión. Llevo el acta del equipo; son 12.500 € y 3 copias."
CORREOS = [
    ["Aviso", MALO],
    ["", BUENO],
    ["Aviso", f"{BUENO}\n\n{MALO}\n{MALO}"],
    ["", ""],
    ["Your account", "Please verify your account: it is on hold. Click www . bank . example / a"],
    [
        "HTML",
        "<p>Su&nbsp;cuenta est&aacute; <b>bloqueada</b></p> &#8364;50 &#x80; &notit; &amp &zzz;",
    ],
    [
        "Ocultos",
        "pa\u200bypal bloq\u00adueada ana@correo[.]com <EMAIL> <TELEFONO> [cid:x] mailto:a@b.co",
    ],
    [
        "Teléfono",
        "Llame al 55 12 34 o al 12-34, ext. 7\nsu cuenta\nVerifique ANA @ correo . com ya",
    ],
    ["Unicode", "ﬁrma １２ İstanbul ΟΔΟΣ 😀 su cuenta 😀 x² ½ ª\x07 fin\x85 contraseña\u2003ya"],
    ["Largo", "😀" * 50 + "su cuenta ha sido bloqueada " * 900],
]


@pytest.mark.parametrize("variante", ["con_marcas", "sin_marcas"])
def test_javascript_da_lo_mismo_que_python(tmp_path, variante):
    textos = [limpiar_texto(MALO), limpiar_texto(BUENO)] * 10
    paquete = {
        "modelo": crear_modelo(10).fit(textos, [1, 0] * 10),
        "variante": variante,
        "umbral_alto": 0.9,
    }
    exportar(paquete, tmp_path / "modelo.json")
    exportar_entidades(tmp_path / "entidades.json")
    proceso = subprocess.run(
        [NODE, GUION, tmp_path / "modelo.json", tmp_path / "entidades.json"],
        input=json.dumps(CORREOS).encode(),
        capture_output=True,
        check=True,
    )
    for (asunto, cuerpo), web in zip(CORREOS, json.loads(proceso.stdout), strict=True):
        texto = texto_legible(asunto, cuerpo)
        python = explicar(asunto, cuerpo, paquete)
        assert web["texto"] == texto
        assert web["limpio"] == limpiar_texto(texto)
        assert web["util"] == es_util(texto)
        assert web["idioma"] == detectar_idioma(limpiar_texto(texto))
        assert web["probabilidad"] == pytest.approx(python.probabilidad, abs=1e-3)
        assert web["nivel"] == python.nivel
        assert [p[0] for p in web["palabras"]] == [p.texto for p in python.palabras]
        assert [p[1] for p in web["palabras"]] == pytest.approx(
            [p.aporte for p in python.palabras], abs=1e-3
        )
        assert web["frases"] == [f.texto for f in python.frases_sospechosas()]


@pytest.mark.parametrize("idioma", ["en", "es"])
def test_el_vocabulario_publicado_no_tiene_nombres_completos_ni_direcciones(idioma):
    modelo = json.loads((CARPETA_WEB / f"{idioma}.json").read_text("utf-8"))
    terminos = modelo["terminos"].split("\n")
    assert len(terminos) == len(modelo["idf"]) == len(modelo["pesos"])
    assert not [t for t in terminos if es_nombre_completo(t, set(), set())]
    assert not [t for t in terminos if "@" in t or any(c.isdigit() for c in t)]


def test_las_cifras_publicadas_son_las_de_los_informes(tmp_path):
    exportar_resultados(tmp_path / "resultados.json")
    publicado = (CARPETA_WEB / "resultados.json").read_text("utf-8")
    assert publicado == (tmp_path / "resultados.json").read_text("utf-8")
