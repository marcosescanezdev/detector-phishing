"""Genera reports/comparacion.md: modelo base frente a modelo de lenguaje.

Uso: python -m detector_phishing.modelos.informe_comparacion
"""

import json

from detector_phishing.modelos.entrenar_base import CARPETA_INFORMES
from detector_phishing.modelos.informe_base import _PRUEBAS, _celdas, _fila, porcentaje

_NIVELES = {"umbral_0.5": "Sospechoso", "umbral_alto": "Phishing probable"}


def _leer(nombre: str) -> dict:
    return json.loads((CARPETA_INFORMES / f"{nombre}.json").read_text(encoding="utf-8"))


def _numero(valor: float, decimales: int = 1) -> str:
    return f"{valor:.{decimales}f}".replace(".", ",")


# Pruebas repetidas con la versión de 8 bits, que es la que usaría el navegador.
_PRUEBAS_8_BITS = {
    "prueba_externa_spamassassin": "externa_en",
    "complementaria_spearphishmx": "complementaria_es",
}


def tabla(base: dict, lenguaje: dict, reducido: dict, idioma: str) -> str:
    lineas = [
        "| Prueba | Aviso | Modelo | Precisión | Exhaustividad | F1 | Falsos positivos |",
        "|---|---|---|---|---|---|---|",
    ]
    for clave, titulo in _PRUEBAS[idioma].items():
        for nivel, aviso in _NIVELES.items():
            medidas = {"Base": base["final"][clave], "Lenguaje": lenguaje[idioma][clave]}
            if clave in _PRUEBAS_8_BITS:
                medidas["Lenguaje (8 bits)"] = reducido[_PRUEBAS_8_BITS[clave]]
            for nombre, medida in medidas.items():
                lineas.append(_fila(titulo, aviso, nombre, *_celdas(medida[nivel])))
    return "\n".join(lineas)


def main() -> None:
    lenguaje, reducido = _leer("lenguaje"), _leer("lenguaje_int8")
    conclusiones = (CARPETA_INFORMES / "comparacion_conclusiones.md").read_text(encoding="utf-8")
    milisegundos = reducido["ms_por_correo"]
    mb_base = _numero(sum(reducido["mb_base"].values()))
    ms_base, ms_lenguaje = _numero(milisegundos["base"]), _numero(milisegundos["lenguaje_int8"])
    mb_lenguaje = reducido["mb_onnx_int8"] + reducido["mb_vocabulario"]
    externa, complementaria = reducido["externa_en"], reducido["complementaria_es"]

    texto = f"""# Modelo base frente a modelo de lenguaje

Archivo generado por `informe_comparacion.py`; no lo edites a mano.

- **Base:** TF-IDF con regresión logística, un modelo por idioma.
- **Lenguaje:** `multilingual-e5-small` adaptado, uno solo para los dos idiomas.

Los dos usan los mismos correos, los mismos cortes y las mismas reglas para elegir el umbral. Un
guion significa que esa prueba solo contiene phishing y la métrica no se puede medir.

{conclusiones.strip()}

## Inglés

{tabla(_leer("base_en"), lenguaje, reducido, "en")}

## Español

{tabla(_leer("base_es"), lenguaje, reducido, "es")}

## Coste en el navegador

| | Base | Lenguaje (8 bits) |
|---|---|---|
| Tamaño en disco | {mb_base} MB (los dos idiomas) | {_numero(mb_lenguaje)} MB |
| Tiempo por correo en este procesador | {ms_base} ms | {ms_lenguaje} ms |

El vocabulario del modelo de lenguaje se recortó de 250.037 a {lenguaje["piezas_vocabulario"]}
piezas. Pasarlo a 8 bits conserva el mismo aviso en el {porcentaje(externa["mismo_aviso"])} de los
correos de la prueba externa en inglés y en el {porcentaje(complementaria["mismo_aviso"])} de la
complementaria en español.
"""
    (CARPETA_INFORMES / "comparacion.md").write_text(texto, encoding="utf-8", newline="\n")
    print(texto)


if __name__ == "__main__":
    main()
