"""Descarga los archivos originales y comprueba que son exactamente los publicados.

Uso: python -m detector_phishing.datos.descarga
"""

import hashlib
import shutil
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from detector_phishing.datos.fuentes import CARPETA_ORIGINALES, FUENTES, Fuente


def calcular_suma(ruta: Path, algoritmo: str) -> str:
    with ruta.open("rb") as archivo:
        return hashlib.file_digest(archivo, algoritmo).hexdigest()


def es_valido(ruta: Path, suma: str) -> bool:
    """Indica si el archivo existe y coincide con la suma "algoritmo:valor"."""
    algoritmo, esperada = suma.split(":")
    return ruta.exists() and calcular_suma(ruta, algoritmo) == esperada


def descargar(fuente: Fuente) -> None:
    # Se descarga con otro nombre: si se corta a medias, no parecerá un archivo bueno.
    parcial = fuente.ruta.with_suffix(".parcial")
    try:
        with urllib.request.urlopen(fuente.url, timeout=120) as origen, parcial.open("wb") as copia:
            shutil.copyfileobj(origen, copia)
        if not es_valido(parcial, fuente.suma):
            raise ValueError(f"{fuente.archivo}: la suma de verificación no coincide")
        parcial.replace(fuente.ruta)
    finally:
        parcial.unlink(missing_ok=True)


def obtener(fuente: Fuente) -> str:
    """Deja la fuente lista en disco y devuelve una frase con el resultado."""
    if es_valido(fuente.ruta, fuente.suma):
        return "correcto, ya estaba"
    if fuente.url is None:
        problema = "no coincide con el original" if fuente.ruta.exists() else "falta"
        return f"{problema}: descárgalo a mano de {fuente.pagina}"
    descargar(fuente)
    return "descargado y verificado"


def main() -> None:
    CARPETA_ORIGINALES.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as hilos:
        for fuente, estado in zip(FUENTES, hilos.map(obtener, FUENTES), strict=True):
            print(f"{fuente.archivo:<34}{estado}")


if __name__ == "__main__":
    main()
