"""Mide si se engaña al detector añadiendo texto legítimo, y si puntuar por fragmentos lo evita.

El ataque añade a cada correo de phishing palabras de correos legítimos de entrenamiento:
- "al_final": todas seguidas, después del correo.
- "intercalado": repartidas dentro del correo. Está pensado contra la propia defensa.

La defensa puntúa por separado tramos solapados del correo y se queda con el más sospechoso. El
tamaño del tramo y los umbrales se eligen con validación, de modo que la defensa no dé más
falsos positivos que el modelo base en ella.

Uso: python -m detector_phishing.modelos.evasion
"""

import json

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.model_selection import StratifiedGroupKFold

from detector_phishing.evaluacion import elegir_umbral, intervalo_wilson
from detector_phishing.explicacion import cargar_modelo
from detector_phishing.modelos.base import SEMILLA
from detector_phishing.modelos.entrenar_base import (
    CARPETA_INFORMES,
    TASA_MAXIMA,
    _buscar_c,
    _entrenar,
    cargar_espanol,
    separar_ingles,
)

ATAQUES = ("al_final", "intercalado")
PALABRAS = (0, 50, 100, 200, 400)
TRAMOS = (50, 100, 200)
_BLOQUE = 10  # palabras de phishing seguidas en el ataque intercalado
_MUESTRA = {0: 4000, 1: 1000}  # correos por fuente para validar en inglés


def fragmentos(palabras: list[str], tramo: int | None) -> list[str]:
    """Tramos de ese tamaño que se solapan a la mitad; sin tramo, el correo entero."""
    if tramo is None or len(palabras) <= tramo:
        return [" ".join(palabras)]
    paso = tramo // 2
    ultimo = len(palabras) - tramo
    inicios = [*range(0, ultimo, paso), ultimo]
    return [" ".join(palabras[i : i + tramo]) for i in inicios]


def puntuar(modelo, textos, tramo: int | None = None) -> np.ndarray:
    """Probabilidad del tramo más sospechoso de cada correo."""
    partes = [fragmentos(t.split(), tramo) for t in textos]
    p = modelo.predict_proba([f for correo in partes for f in correo])[:, 1]
    inicios = np.cumsum([0] + [len(correo) for correo in partes[:-1]])
    return np.maximum.reduceat(p, inicios)


def _relleno(legitimos: list[str], cantidad: int, azar: np.random.Generator) -> list[str]:
    palabras: list[str] = []
    while len(palabras) < cantidad:
        palabras += legitimos[azar.integers(len(legitimos))].split()
    return palabras[:cantidad]


def atacar(texto: str, relleno: list[str], ataque: str) -> str:
    palabras = texto.split()
    if ataque == "al_final":
        return " ".join(palabras + relleno)
    bloques = [palabras[i : i + _BLOQUE] for i in range(0, len(palabras), _BLOQUE)]
    cortes = np.linspace(0, len(relleno), len(bloques) + 1).astype(int)
    mezcla: list[str] = []
    for bloque, a, b in zip(bloques, cortes, cortes[1:], strict=False):
        mezcla += bloque + relleno[a:b]
    return " ".join(mezcla)


def _puntuar_todo(modelo, legitimos: pd.DataFrame, correos: pd.DataFrame, tramos) -> dict:
    """Puntúa los correos legítimos y el phishing atacado, con cada tamaño de tramo."""
    fuente_relleno = legitimos["final"].tolist()
    malos = correos.loc[correos["etiqueta"] == 1, "final"].tolist()
    buenos = correos.loc[correos["etiqueta"] == 0, "final"].tolist()
    resultado = {t: {"legitimos": puntuar(modelo, buenos, t) if buenos else None} for t in tramos}
    for ataque in ATAQUES:
        for cantidad in PALABRAS:
            # La misma semilla en cada caso: todos los tramos reciben los mismos correos.
            azar = np.random.default_rng(SEMILLA)
            textos = [atacar(t, _relleno(fuente_relleno, cantidad, azar), ataque) for t in malos]
            for t in tramos:
                resultado[t][ataque, cantidad] = puntuar(modelo, textos, t)
    return resultado


def _umbrales(legitimos: dict, idioma: str) -> dict:
    """Umbral de cada aviso por tramo, con los falsos positivos del modelo base como límite.

    legitimos: por cada tramo, una lista con las puntuaciones en cada validación.
    """
    tasa_base = float(np.mean([np.mean(p >= 0.5) for p in legitimos[None]]))
    umbrales = {}
    for tramo, puntuaciones in legitimos.items():
        casos = [(np.zeros(len(p)), p) for p in puntuaciones]
        umbrales[tramo] = {
            "sospechoso": 0.5 if tramo is None else elegir_umbral(casos, tasa_base),
            "phishing_probable": elegir_umbral(casos, TASA_MAXIMA[idioma]),
        }
    return umbrales


def _detectados(puntuaciones: np.ndarray, umbral: float) -> dict:
    n = int((puntuaciones >= umbral).sum())
    return {
        "tasa": n / len(puntuaciones),
        "ic95": intervalo_wilson(n, len(puntuaciones)),
        "correos": len(puntuaciones),
    }


def _resumen(puntuado: dict, umbrales: dict) -> dict:
    """Detección por aviso, ataque y cantidad, y falsos positivos si hay legítimos."""
    informe = {}
    for aviso, umbral in umbrales.items():
        informe[aviso] = {
            a: {str(n): _detectados(puntuado[a, n], umbral) for n in PALABRAS} for a in ATAQUES
        }
        if puntuado["legitimos"] is not None:
            informe[aviso]["falsos_positivos"] = _detectados(puntuado["legitimos"], umbral)
    return informe


# --- Inglés: se valida con fuentes no vistas ---


def _validar_fuente(entreno: pd.DataFrame, fuera: str, c: float, tramos) -> dict:
    dentro, resto = entreno[entreno["fuente"] != fuera], entreno[entreno["fuente"] == fuera]
    if fuera != "nazario":
        resto = pd.concat(
            resto[resto["etiqueta"] == e].sample(n, random_state=SEMILLA)
            for e, n in _MUESTRA.items()
        )
    modelo = _entrenar(dentro, "final", c)
    return _puntuar_todo(modelo, dentro[dentro["etiqueta"] == 0], resto, tramos)


def experimento_ingles() -> tuple[dict, int]:
    entreno, _, externa = separar_ingles()
    modelo = cargar_modelo("en")["modelo"]
    c, tramos = modelo["clasificador"].C, (None, *TRAMOS)
    fuentes = ("ceas_08", "enron", "nazario")
    *validacion, nazario = Parallel(n_jobs=3)(
        delayed(_validar_fuente)(entreno, f, c, tramos) for f in fuentes
    )
    umbrales = _umbrales({t: [v[t]["legitimos"] for v in validacion] for t in tramos}, "en")

    def deteccion_media(tramo: int) -> float:
        casos = [(a, n) for a in ATAQUES for n in PALABRAS]
        limite = umbrales[tramo]["sospechoso"]
        return float(np.mean([np.mean(v[tramo][x] >= limite) for v in validacion for x in casos]))

    medias = {t: deteccion_media(t) for t in tramos}
    elegido = max(TRAMOS, key=medias.get)
    legitimos = entreno[entreno["etiqueta"] == 0]
    prueba = _puntuar_todo(modelo, legitimos, externa, (None, elegido))
    informe = {"validacion_deteccion_media_por_tramo": {str(t): m for t, m in medias.items()}}
    for nombre, t in (("base", None), ("fragmentos", elegido)):
        informe[nombre] = {
            "umbrales": umbrales[t],
            "externa_spamassassin": _resumen(prueba[t], umbrales[t]),
            "nazario_sin_haberlo_visto": _resumen(nazario[t], umbrales[t]),
        }
    return informe, elegido


# --- Español: validación cruzada; el umbral de cada parte se elige con las otras cuatro ---


def _puntuar_parte(propios: pd.DataFrame, a: np.ndarray, b: np.ndarray, tramos) -> dict:
    dentro = propios.iloc[a]
    modelo = _buscar_c(dentro, "final", SEMILLA)
    return _puntuar_todo(modelo, dentro[dentro["etiqueta"] == 0], propios.iloc[b], tramos)


def _juntar(resumenes: list[dict]) -> dict:
    """Suma los recuentos de las cinco partes."""
    if "tasa" in resumenes[0]:
        total = sum(r["correos"] for r in resumenes)
        n = round(sum(r["tasa"] * r["correos"] for r in resumenes))
        return {"tasa": n / total, "ic95": intervalo_wilson(n, total), "correos": total}
    return {clave: _juntar([r[clave] for r in resumenes]) for clave in resumenes[0]}


def experimento_espanol(tramo: int) -> dict:
    propios, complementaria = cargar_espanol()
    tramos = (None, tramo)
    cortes = StratifiedGroupKFold(5, shuffle=True, random_state=SEMILLA).split(
        propios, propios["etiqueta"], propios["campana"]
    )
    partes = Parallel(n_jobs=5)(delayed(_puntuar_parte)(propios, a, b, tramos) for a, b in cortes)

    def umbrales_con(elegidas: list[dict]) -> dict:
        return _umbrales(
            {t: [np.concatenate([p[t]["legitimos"] for p in elegidas])] for t in tramos}, "es"
        )

    por_parte = [umbrales_con(partes[:i] + partes[i + 1 :]) for i in range(len(partes))]
    finales = umbrales_con(partes)
    legitimos = propios[propios["etiqueta"] == 0]
    prueba = _puntuar_todo(cargar_modelo("es")["modelo"], legitimos, complementaria, tramos)
    return {
        nombre: {
            "umbrales": finales[t],
            "validacion_cruzada": _juntar(
                [_resumen(p[t], u[t]) for p, u in zip(partes, por_parte, strict=True)]
            ),
            "complementaria_spearphishmx": _resumen(prueba[t], finales[t]),
        }
        for nombre, t in (("base", None), ("fragmentos", tramo))
    }


def main() -> None:
    ingles, tramo = experimento_ingles()
    informe = {
        "palabras": PALABRAS,
        "tramo": tramo,
        "en": ingles,
        "es": experimento_espanol(tramo),
    }
    ruta = CARPETA_INFORMES / "evasion.json"
    ruta.write_text(
        json.dumps(informe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Informe guardado en {ruta}")


if __name__ == "__main__":
    main()
