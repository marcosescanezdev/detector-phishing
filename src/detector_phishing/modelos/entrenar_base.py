"""Entrena y mide los modelos base, con y sin marcas (marcaurl, marcaemail, marcanumero).

Los ajustes se eligen solo con datos de entrenamiento. Las pruebas externas no deciden nada.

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
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold, train_test_split

from detector_phishing.datos.agrupar import RUTA_SIN_DUPLICADOS
from detector_phishing.datos.fuentes import RAIZ
from detector_phishing.evaluacion import calcular_metricas
from detector_phishing.modelos.base import SEMILLA, VALORES_C, crear_modelo, quitar_marcas

CARPETA_MODELOS = RAIZ / "models"
CARPETA_INFORMES = RAIZ / "reports"
VARIANTES = ("con_marcas", "sin_marcas")
REPETICIONES = 3


def cargar(idioma: str) -> pd.DataFrame:
    correos = pd.read_csv(RUTA_SIN_DUPLICADOS, keep_default_na=False)
    correos = correos[correos["idioma"] == idioma].reset_index(drop=True)
    correos["con_marcas"] = correos["texto_limpio"]
    correos["sin_marcas"] = correos["texto_limpio"].map(quitar_marcas)
    return correos


def medir(modelo, correos: pd.DataFrame, variante: str) -> dict:
    probabilidades = modelo.predict_proba(correos[variante])[:, 1]
    return calcular_metricas(correos["etiqueta"], probabilidades)


# --- Inglés: hay varias fuentes, así que se valida siempre con una no vista ---


def _f1_en_otra_fuente(datos: pd.DataFrame, variante: str, c: float, fuera: str) -> float:
    entreno, validacion = datos[datos["fuente"] != fuera], datos[datos["fuente"] == fuera]
    modelo = crear_modelo(c).fit(entreno[variante], entreno["etiqueta"])
    return medir(modelo, validacion, variante)["f1"]


def _nazario_sin_haberlo_visto(entreno: pd.DataFrame, variante: str, c: float) -> dict:
    """CEAS y Enron mezclan spam y phishing; Nazario es solo phishing.

    Mide si lo aprendido con spam sirve para detectar phishing de una fuente nueva.
    """
    es_nazario = entreno["fuente"] == "nazario"
    otros = entreno[~es_nazario]
    modelo = crear_modelo(c).fit(otros[variante], otros["etiqueta"])
    return medir(modelo, entreno[es_nazario], variante)


def entrenar_ingles() -> dict:
    correos = cargar("en")
    externa = correos[correos["uso"] == "externa"]
    propios = correos[correos["uso"] == "entrenamiento"]
    entreno, prueba = train_test_split(
        propios,
        test_size=0.2,
        random_state=SEMILLA,
        stratify=propios["fuente"] + propios["etiqueta"].astype(str),
    )

    # Nazario solo tiene phishing: sirve para entrenar, no para calcular F1.
    casos = [(v, c, f) for v in VARIANTES for c in VALORES_C for f in ("ceas_08", "enron")]
    notas = Parallel(n_jobs=4)(delayed(_f1_en_otra_fuente)(entreno, *caso) for caso in casos)
    validacion = pd.DataFrame(casos, columns=["variante", "c", "fuera"]).assign(f1=notas)

    informe = {}
    for variante in VARIANTES:
        tabla = validacion[validacion["variante"] == variante]
        medias = tabla.groupby("c")["f1"].mean()
        c = float(medias.idxmax())
        modelo = crear_modelo(c).fit(entreno[variante], entreno["etiqueta"])
        joblib.dump(modelo, CARPETA_MODELOS / f"base_en_{variante}.joblib")
        informe[variante] = {
            "c": c,
            "validacion_f1_por_fuente": tabla[tabla["c"] == c].set_index("fuera")["f1"].to_dict(),
            "validacion_f1_media_por_c": {str(k): v for k, v in medias.items()},
            "prueba_interna": medir(modelo, prueba, variante),
            "prueba_interna_por_fuente": {
                nombre: medir(modelo, grupo, variante) for nombre, grupo in prueba.groupby("fuente")
            },
            "nazario_sin_haberlo_visto": _nazario_sin_haberlo_visto(entreno, variante, c),
            "prueba_externa_spamassassin": medir(modelo, externa, variante),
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


def _buscar_c(datos: pd.DataFrame, variante: str, semilla: int) -> GridSearchCV:
    busqueda = GridSearchCV(
        crear_modelo(min_correos=3),
        {"clasificador__C": VALORES_C},
        scoring="f1",
        cv=StratifiedGroupKFold(4, shuffle=True, random_state=semilla),
    )
    return busqueda.fit(datos[variante], datos["etiqueta"], groups=datos["campana"])


def _predecir_parte(datos, variante, semilla, entreno, prueba):
    busqueda = _buscar_c(datos.iloc[entreno], variante, semilla)
    return prueba, busqueda.predict_proba(datos.iloc[prueba][variante])[:, 1]


def entrenar_espanol() -> dict:
    correos = cargar("es")
    propios = correos[correos["uso"] == "entrenamiento"].reset_index(drop=True)
    propios["campana"] = agrupar_campanas(propios["con_marcas"])
    complementaria = correos[correos["uso"] == "complementaria"]

    informe = {"campanas": int(propios["campana"].nunique()), "correos": len(propios)}
    for variante in VARIANTES:
        repeticiones = []
        for semilla in range(REPETICIONES):
            cortes = StratifiedGroupKFold(5, shuffle=True, random_state=semilla).split(
                propios, propios["etiqueta"], propios["campana"]
            )
            partes = Parallel(n_jobs=4)(
                delayed(_predecir_parte)(propios, variante, semilla, a, b) for a, b in cortes
            )
            probabilidades = np.empty(len(propios))
            for indices, valores in partes:
                probabilidades[indices] = valores
            repeticiones.append(calcular_metricas(propios["etiqueta"], probabilidades))

        final = _buscar_c(propios, variante, SEMILLA)
        joblib.dump(final.best_estimator_, CARPETA_MODELOS / f"base_es_{variante}.joblib")
        informe[variante] = {
            "c": final.best_params_["clasificador__C"],
            "validacion_cruzada": repeticiones,
            "validacion_cruzada_media": {
                clave: float(np.mean([r[clave] for r in repeticiones]))
                for clave in ("precision", "exhaustividad", "f1", "tasa_falsos_positivos", "auc")
            },
            "complementaria_spearphishmx": medir(final, complementaria, variante),
        }
    return informe


def main() -> None:
    idioma = sys.argv[1]
    CARPETA_MODELOS.mkdir(exist_ok=True)
    CARPETA_INFORMES.mkdir(exist_ok=True)
    informe = {"en": entrenar_ingles, "es": entrenar_espanol}[idioma]()
    ruta = CARPETA_INFORMES / f"base_{idioma}.json"
    ruta.write_text(json.dumps(informe, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Informe guardado en {ruta}")


if __name__ == "__main__":
    main()
