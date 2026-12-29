"""Entrena y mide los modelos base.

Compara tres configuraciones: con marcas (marcaurl, marcaemail, marcanumero), sin ellas y la
final, que usa la mejor de las dos y limpia el vocabulario. Los ajustes y los umbrales se
eligen solo con datos de entrenamiento: las pruebas externas no deciden nada.

Uso: python -m detector_phishing.modelos.entrenar_base en|es
"""

import json
import sys

import joblib
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.model_selection import StratifiedGroupKFold, train_test_split

from detector_phishing.datos.agrupar import RUTA_SIN_DUPLICADOS
from detector_phishing.datos.fuentes import RAIZ
from detector_phishing.evaluacion import calcular_metricas, elegir_umbral
from detector_phishing.modelos.base import (
    MIN_CORREOS,
    SEMILLA,
    VALORES_C,
    VARIANTE_ELEGIDA,
    crear_modelo,
    quitar_marcas,
)
from detector_phishing.modelos.vocabulario import elegir_vocabulario

CARPETA_MODELOS = RAIZ / "models"
CARPETA_INFORMES = RAIZ / "reports"
CONFIGURACIONES = ("con_marcas", "sin_marcas", "final")
REPETICIONES = 3

# A partir de este umbral se avisa de "phishing probable"; entre 0,5 y él, "sospechoso".
# En inglés se valida con fuentes no vistas, una prueba más dura, y se tolera más.
TASA_MAXIMA = {"en": 0.05, "es": 0.01}


def cargar(idioma: str) -> pd.DataFrame:
    correos = pd.read_csv(RUTA_SIN_DUPLICADOS, keep_default_na=False)
    correos = correos[correos["idioma"] == idioma].reset_index(drop=True)
    correos["con_marcas"] = correos["texto_limpio"]
    correos["sin_marcas"] = correos["texto_limpio"].map(quitar_marcas)
    correos["final"] = correos[VARIANTE_ELEGIDA[idioma]]
    return correos


def _vocabulario(entreno: pd.DataFrame, configuracion: str) -> list[str] | None:
    if configuracion != "final":
        return None
    minimo = MIN_CORREOS[entreno["idioma"].iloc[0]]
    return elegir_vocabulario(entreno, configuracion, minimo)


def _entrenar(entreno: pd.DataFrame, configuracion: str, c: float, vocabulario=None):
    if vocabulario is None:
        vocabulario = _vocabulario(entreno, configuracion)
    minimo = MIN_CORREOS[entreno["idioma"].iloc[0]]
    modelo = crear_modelo(c, minimo, vocabulario)
    return modelo.fit(entreno[configuracion], entreno["etiqueta"])


def _predecir_con_cada_c(
    entreno: pd.DataFrame, prueba: pd.DataFrame, configuracion: str, vocabulario=None
) -> dict[float, np.ndarray]:
    """Prueba todos los valores de C calculando el TF-IDF una sola vez."""
    modelo = crear_modelo(1.0, MIN_CORREOS[entreno["idioma"].iloc[0]], vocabulario)
    x = modelo["tfidf"].fit_transform(entreno[configuracion])
    x_prueba = modelo["tfidf"].transform(prueba[configuracion])
    clasificador = modelo["clasificador"]
    return {
        c: clasificador.set_params(C=c).fit(x, entreno["etiqueta"]).predict_proba(x_prueba)[:, 1]
        for c in VALORES_C
    }


def _probabilidades(modelo, correos: pd.DataFrame, configuracion: str) -> np.ndarray:
    return modelo.predict_proba(correos[configuracion])[:, 1]


def medir(modelo, correos: pd.DataFrame, configuracion: str, umbral: float) -> dict:
    """Mide con los dos umbrales: el de "sospechoso" y el de "phishing probable"."""
    probabilidades = _probabilidades(modelo, correos, configuracion)
    return {
        "umbral_0.5": calcular_metricas(correos["etiqueta"], probabilidades),
        "umbral_alto": calcular_metricas(correos["etiqueta"], probabilidades, umbral),
    }


def guardar(modelo, idioma: str, umbral: float) -> None:
    paquete = {
        "modelo": modelo,
        "idioma": idioma,
        "variante": VARIANTE_ELEGIDA[idioma],
        "umbral_alto": umbral,
    }
    joblib.dump(paquete, CARPETA_MODELOS / f"base_{idioma}.joblib")


# --- Inglés: hay varias fuentes, así que se valida siempre con una no vista ---


def _validar_en_otra_fuente(entreno: pd.DataFrame, configuracion: str, fuera: str) -> dict:
    """Entrena sin una fuente y devuelve sus predicciones en ella para cada valor de C."""
    dentro, validacion = entreno[entreno["fuente"] != fuera], entreno[entreno["fuente"] == fuera]
    vocabulario = _vocabulario(dentro, configuracion)
    probabilidades = _predecir_con_cada_c(dentro, validacion, configuracion, vocabulario)
    return {c: (validacion["etiqueta"].to_numpy(), p) for c, p in probabilidades.items()}


def separar_ingles() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Devuelve entrenamiento, prueba interna y prueba externa, siempre los mismos."""
    correos = cargar("en")
    propios = correos[correos["uso"] == "entrenamiento"]
    entreno, prueba = train_test_split(
        propios,
        test_size=0.2,
        random_state=SEMILLA,
        stratify=propios["fuente"] + propios["etiqueta"].astype(str),
    )
    return entreno, prueba, correos[correos["uso"] == "externa"]


def entrenar_ingles() -> dict:
    entreno, prueba, externa = separar_ingles()

    # Nazario solo tiene phishing: sirve para entrenar y medir detección, no para elegir C.
    fuentes = ("ceas_08", "enron")
    casos = [(conf, fuera) for conf in CONFIGURACIONES for fuera in (*fuentes, "nazario")]
    resultados = Parallel(n_jobs=4)(delayed(_validar_en_otra_fuente)(entreno, *x) for x in casos)
    validacion = dict(zip(casos, resultados, strict=True))

    informe = {}
    for conf in CONFIGURACIONES:
        f1 = {
            c: [calcular_metricas(*validacion[conf, f][c])["f1"] for f in fuentes]
            for c in VALORES_C
        }
        c = max(VALORES_C, key=lambda valor: np.mean(f1[valor]))
        umbral = elegir_umbral([validacion[conf, f][c] for f in fuentes], TASA_MAXIMA["en"])
        modelo = _entrenar(entreno, conf, c)
        if conf == "final":
            guardar(modelo, "en", umbral)
        nazario = validacion[conf, "nazario"][c]
        informe[conf] = {
            "c": c,
            "umbral_alto": umbral,
            "validacion_f1_por_fuente": dict(zip(fuentes, f1[c], strict=True)),
            "validacion_f1_media_por_c": {str(k): float(np.mean(v)) for k, v in f1.items()},
            "nazario_sin_haberlo_visto": {
                "umbral_0.5": calcular_metricas(*nazario),
                "umbral_alto": calcular_metricas(*nazario, umbral),
            },
            "prueba_interna": medir(modelo, prueba, conf, umbral),
            "prueba_externa_spamassassin": medir(modelo, externa, conf, umbral),
        }
    return informe


# --- Español: una sola fuente y pocos correos, así que se usa validación cruzada ---


def agrupar_campanas(textos: pd.Series, umbral: float = 0.3) -> np.ndarray:
    """Agrupa correos de una misma campaña, aunque cambien bastante entre sí.

    Si variantes de una estafa cayeran a ambos lados del corte, el resultado sería demasiado
    optimista. Son pocos correos, así que se comparan todos con todos.
    """
    presencia = CountVectorizer(token_pattern=r"\S+", ngram_range=(3, 3), binary=True)
    x = presencia.fit_transform(textos).astype(np.int32)
    comunes = (x @ x.T).tocoo()
    tamanos = np.asarray(x.sum(axis=1)).ravel()
    union = tamanos[comunes.row] + tamanos[comunes.col] - comunes.data
    comunes.data = (comunes.data / union >= umbral).astype(np.int32)
    comunes.eliminate_zeros()
    return connected_components(comunes, directed=False)[1]


def _buscar_c(datos: pd.DataFrame, configuracion: str, semilla: int):
    """Elige C con una validación cruzada interna y entrena con todos los datos recibidos."""
    vocabulario = _vocabulario(datos, configuracion)
    cortes = StratifiedGroupKFold(4, shuffle=True, random_state=semilla).split(
        datos, datos["etiqueta"], datos["campana"]
    )
    f1 = {c: [] for c in VALORES_C}
    for entreno, prueba in cortes:
        dentro, fuera = datos.iloc[entreno], datos.iloc[prueba]
        for c, p in _predecir_con_cada_c(dentro, fuera, configuracion, vocabulario).items():
            f1[c].append(calcular_metricas(fuera["etiqueta"], p)["f1"])
    mejor = max(VALORES_C, key=lambda c: np.mean(f1[c]))
    return _entrenar(datos, configuracion, mejor, vocabulario)


def _predecir_parte(datos, configuracion, semilla, entreno, prueba):
    modelo = _buscar_c(datos.iloc[entreno], configuracion, semilla)
    return prueba, _probabilidades(modelo, datos.iloc[prueba], configuracion)


def predicciones_cruzadas(propios: pd.DataFrame, configuracion: str) -> list[np.ndarray]:
    """Predice cada correo con un modelo que no lo ha visto; una lista por repetición."""
    repeticiones = []
    for semilla in range(REPETICIONES):
        cortes = StratifiedGroupKFold(5, shuffle=True, random_state=semilla).split(
            propios, propios["etiqueta"], propios["campana"]
        )
        partes = Parallel(n_jobs=4)(
            delayed(_predecir_parte)(propios, configuracion, semilla, a, b) for a, b in cortes
        )
        probabilidades = np.empty(len(propios))
        for indices, valores in partes:
            probabilidades[indices] = valores
        repeticiones.append(probabilidades)
    return repeticiones


def cargar_espanol() -> tuple[pd.DataFrame, pd.DataFrame]:
    correos = cargar("es")
    propios = correos[correos["uso"] == "entrenamiento"].reset_index(drop=True)
    propios["campana"] = agrupar_campanas(propios["con_marcas"])
    return propios, correos[correos["uso"] == "complementaria"]


def _media(repeticiones: list[dict]) -> dict:
    claves = ("precision", "exhaustividad", "f1", "tasa_falsos_positivos", "auc")
    return {clave: float(np.mean([r[clave] for r in repeticiones])) for clave in claves}


def entrenar_espanol() -> dict:
    propios, complementaria = cargar_espanol()
    reales = propios["etiqueta"].to_numpy()
    informe = {"campanas": int(propios["campana"].nunique()), "correos": len(propios)}
    for conf in CONFIGURACIONES:
        repeticiones = predicciones_cruzadas(propios, conf)
        umbral = elegir_umbral([(reales, p) for p in repeticiones], TASA_MAXIMA["es"])
        final = _buscar_c(propios, conf, SEMILLA)
        if conf == "final":
            guardar(final, "es", umbral)
        informe[conf] = {
            "c": final["clasificador"].C,
            "umbral_alto": umbral,
            "validacion_cruzada": {
                "umbral_0.5": _media([calcular_metricas(reales, p) for p in repeticiones]),
                "umbral_alto": _media([calcular_metricas(reales, p, umbral) for p in repeticiones]),
            },
            "complementaria_spearphishmx": medir(final, complementaria, conf, umbral),
        }
    return informe


def main() -> None:
    idioma = sys.argv[1]
    CARPETA_MODELOS.mkdir(exist_ok=True)
    CARPETA_INFORMES.mkdir(exist_ok=True)
    informe = {"en": entrenar_ingles, "es": entrenar_espanol}[idioma]()
    ruta = CARPETA_INFORMES / f"base_{idioma}.json"
    ruta.write_text(
        json.dumps(informe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Informe guardado en {ruta}")


if __name__ == "__main__":
    main()
