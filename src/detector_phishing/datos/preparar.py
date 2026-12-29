"""Une todas las fuentes en una sola tabla limpia.

Uso: python -m detector_phishing.datos.preparar
"""

from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from detector_phishing.datos.fuentes import CARPETA_PROCESADOS, FUENTES, Fuente
from detector_phishing.datos.limpieza import es_util, limpiar_texto, texto_legible

RUTA_LIMPIOS = CARPETA_PROCESADOS / "limpios.csv"


def preparar_tabla(original: pd.DataFrame, fuente: Fuente) -> pd.DataFrame:
    asuntos = original[fuente.columna_asunto].fillna("").astype(str)
    cuerpos = original[fuente.columna_cuerpo].fillna("").astype(str)
    legibles = [texto_legible(a, c) for a, c in zip(asuntos, cuerpos, strict=True)]
    tabla = pd.DataFrame(
        {
            "id": [f"{fuente.nombre}-{i}" for i in range(len(original))],
            "fuente": fuente.nombre,
            "idioma": fuente.idioma,
            "uso": fuente.uso,
            "etiqueta": original[fuente.columna_etiqueta].astype(int),
            "texto": legibles,
            "texto_limpio": [limpiar_texto(t) for t in legibles],
        }
    )
    if fuente.solo_etiqueta is not None:
        tabla = tabla[tabla["etiqueta"] == fuente.solo_etiqueta]
    return tabla[tabla["texto"].map(es_util)]


def cargar_y_preparar(fuente: Fuente) -> tuple[int, pd.DataFrame]:
    original = pd.read_csv(fuente.ruta, sep=fuente.separador)
    return len(original), preparar_tabla(original, fuente)


def main() -> None:
    disponibles = [f for f in FUENTES if f.ruta.exists()]
    for fuente in FUENTES:
        if fuente not in disponibles:
            print(f"{fuente.nombre:<14}falta el archivo, se omite")

    tablas = []
    with ProcessPoolExecutor(max_workers=3) as procesos:
        resultados = procesos.map(cargar_y_preparar, disponibles)
        for fuente, (total, tabla) in zip(disponibles, resultados, strict=True):
            positivos = int(tabla["etiqueta"].sum())
            print(
                f"{fuente.nombre:<14}{total:>6} originales, {len(tabla):>6} útiles: "
                f"{positivos} positivos y {len(tabla) - positivos} legítimos"
            )
            tablas.append(tabla)

    CARPETA_PROCESADOS.mkdir(parents=True, exist_ok=True)
    pd.concat(tablas).to_csv(RUTA_LIMPIOS, index=False)


if __name__ == "__main__":
    main()
