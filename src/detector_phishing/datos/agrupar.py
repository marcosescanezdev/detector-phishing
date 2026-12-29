"""Busca grupos de correos casi iguales sin comparar todos con todos.

Con 75.000 correos habría unos 2.800 millones de parejas. MinHash resume cada correo en
64 números: la proporción de números iguales entre dos correos se aproxima a su similitud
de Jaccard. Solo se comparan de verdad los que coinciden en algún bloque de 4 números.

Uso: python -m detector_phishing.datos.agrupar
"""

import zlib
from collections.abc import Iterable

import numpy as np
import pandas as pd

from detector_phishing.datos.duplicados import fragmentos, ids_a_conservar, similitud_jaccard
from detector_phishing.datos.fuentes import CARPETA_PROCESADOS
from detector_phishing.datos.preparar import RUTA_LIMPIOS

RUTA_SIN_DUPLICADOS = CARPETA_PROCESADOS / "sin_duplicados.csv"
UMBRAL = 0.8

_FUNCIONES = 64
_POR_BLOQUE = 4
_PRIMO = np.uint64(4_294_967_291)  # el mayor primo de 32 bits


def _firmas(textos: Iterable[str]) -> np.ndarray:
    azar = np.random.default_rng(0)
    a = azar.integers(1, 2**31, _FUNCIONES, dtype=np.uint64)[:, None]
    b = azar.integers(0, 2**31, _FUNCIONES, dtype=np.uint64)[:, None]
    firmas = []
    for texto in textos:
        codigos = [zlib.crc32(f.encode()) for f in fragmentos(texto)] or [0]
        x = np.array(codigos, dtype=np.uint64)
        firmas.append(((a * x + b) % _PRIMO).min(axis=1))
    return np.array(firmas)


def _parejas_candidatas(firmas: np.ndarray) -> set[tuple[int, int]]:
    """Une cada correo con el primero y el anterior de su mismo bloque."""
    parejas = set()
    for inicio in range(0, _FUNCIONES, _POR_BLOQUE):
        vistos: dict[bytes, tuple[int, int]] = {}
        for i, bloque in enumerate(firmas[:, inicio : inicio + _POR_BLOQUE]):
            clave = bloque.tobytes()
            if clave in vistos:
                primero, anterior = vistos[clave]
                parejas.update({(primero, i), (anterior, i)})
                vistos[clave] = (primero, i)
            else:
                vistos[clave] = (i, i)
    return parejas


def asignar_grupos(textos: list[str], umbral: float = UMBRAL) -> list[int]:
    """Da a cada texto un número de grupo; los casi iguales comparten número."""
    jefe = list(range(len(textos)))

    def buscar(i: int) -> int:
        while jefe[i] != i:
            jefe[i] = jefe[jefe[i]]
            i = jefe[i]
        return i

    for i, j in sorted(_parejas_candidatas(_firmas(textos))):
        if buscar(i) == buscar(j):
            continue
        if similitud_jaccard(fragmentos(textos[i]), fragmentos(textos[j])) >= umbral:
            jefe[buscar(j)] = buscar(i)
    return [buscar(i) for i in range(len(textos))]


def eliminar_duplicados(correos: pd.DataFrame, umbral: float = UMBRAL) -> pd.DataFrame:
    grupos = pd.Series(asignar_grupos(correos["texto_limpio"].tolist(), umbral), correos.index)
    repetidos = grupos.duplicated(keep=False)
    conservar = set(correos.loc[~repetidos, "id"])
    for _, grupo in correos[repetidos].groupby(grupos[repetidos]):
        conservar.update(ids_a_conservar(grupo))
    return correos[correos["id"].isin(conservar)]


def main() -> None:
    correos = pd.read_csv(RUTA_LIMPIOS, keep_default_na=False)
    unicos = eliminar_duplicados(correos)
    unicos.to_csv(RUTA_SIN_DUPLICADOS, index=False)

    claves = ["fuente", "etiqueta"]
    resumen = pd.DataFrame(
        {"antes": correos.groupby(claves).size(), "después": unicos.groupby(claves).size()}
    )
    print(resumen.fillna(0).astype(int).to_string())
    print(f"\nTotal: {len(correos)} -> {len(unicos)}")


if __name__ == "__main__":
    main()
