"""Entrena el modelo de lenguaje y lo mide con las mismas pruebas que el modelo base.

Es un solo modelo para los dos idiomas y se entrena en dos etapas:

1. Con los correos en inglés, que son muchos.
2. Con los correos en español y una muestra en inglés, para que no olvide lo aprendido.

El umbral se elige solo con datos de entrenamiento.

Uso: python -m detector_phishing.modelos.entrenar_lenguaje
"""

import copy
import json
import time

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from detector_phishing.evaluacion import calcular_metricas, elegir_umbral
from detector_phishing.modelos.base import SEMILLA
from detector_phishing.modelos.entrenar_base import (
    CARPETA_INFORMES,
    CARPETA_MODELOS,
    TASA_MAXIMA,
    _media,
    cargar_espanol,
    separar_ingles,
)
from detector_phishing.modelos.lenguaje import (
    ajustar,
    cargar_troceador,
    codificar,
    crear_clasificador,
    predecir,
    recortar,
)

ORIGINAL = CARPETA_MODELOS / "e5-small-original"
RECORTADO = CARPETA_MODELOS / "e5-small-recortado"
FINAL = CARPETA_MODELOS / "lenguaje"

# Sin marcas en ambos idiomas: en español un enlace sería una falsa señal de correo legítimo.
ENTRADA = "sin_marcas"

# Valores fijados de antemano, sin buscar los mejores, para acortar el entrenamiento.
EPOCAS_INGLES = 1
EPOCAS_ESPANOL = 3
INGLES_POR_CORREO_ESPANOL = 2
REPETICIONES = 1  # el modelo base usa tres


def _registrar(mensaje: str, inicio: float = time.perf_counter()) -> None:
    print(f"[{time.perf_counter() - inicio:6.0f} s] {mensaje}", flush=True)


def etapa_ingles(entreno: pd.DataFrame):
    modelo = crear_clasificador(RECORTADO, SEMILLA)
    ajustar(modelo, entreno["piezas"].tolist(), entreno["etiqueta"], EPOCAS_INGLES, SEMILLA)
    return modelo


def etapa_espanol(modelo_ingles, ingles: pd.DataFrame, espanol: pd.DataFrame, semilla: int):
    """Continúa el entrenamiento sobre una copia, sin modificar el modelo recibido."""
    modelo = copy.deepcopy(modelo_ingles)
    repaso = ingles.sample(INGLES_POR_CORREO_ESPANOL * len(espanol), random_state=semilla)
    datos = pd.concat([espanol, repaso])
    ajustar(modelo, datos["piezas"].tolist(), datos["etiqueta"], EPOCAS_ESPANOL, semilla)
    return modelo


def medir(correos: pd.DataFrame, probabilidades: np.ndarray, umbral: float) -> dict:
    return {
        "umbral_0.5": calcular_metricas(correos["etiqueta"], probabilidades),
        "umbral_alto": calcular_metricas(correos["etiqueta"], probabilidades, umbral),
    }


def main() -> None:
    entreno, prueba, externa = separar_ingles()
    propios, complementaria = cargar_espanol()

    n = recortar(ORIGINAL, RECORTADO, pd.concat([entreno[ENTRADA], propios[ENTRADA]]))
    _registrar(f"vocabulario recortado a {n} piezas")
    troceador = cargar_troceador(RECORTADO)
    tablas = [entreno, prueba, externa, propios, complementaria]
    entreno, prueba, externa, propios, complementaria = (
        t.assign(piezas=codificar(troceador, t[ENTRADA])) for t in tablas
    )

    # Predicciones en fuentes no vistas, con el proceso completo de dos etapas.
    no_vistas = {}
    for fuera in ("ceas_08", "enron", "nazario"):
        dentro, resto = entreno[entreno["fuente"] != fuera], entreno[entreno["fuente"] == fuera]
        modelo = etapa_espanol(etapa_ingles(dentro), dentro, propios, SEMILLA)
        no_vistas[fuera] = (
            resto["etiqueta"].to_numpy(),
            predecir(modelo, resto["piezas"].tolist()),
        )
        exh = calcular_metricas(*no_vistas[fuera])["exhaustividad"]
        _registrar(f"dos etapas sin {fuera}: exhaustividad {exh:.3f}")
    umbral_en = elegir_umbral([no_vistas["ceas_08"], no_vistas["enron"]], TASA_MAXIMA["en"])

    # Validación cruzada en español con los mismos cortes que el modelo base.
    modelo_ingles = etapa_ingles(entreno)
    reales = propios["etiqueta"].to_numpy()
    repeticiones = []
    for semilla in range(REPETICIONES):
        probabilidades = np.empty(len(propios))
        cortes = StratifiedGroupKFold(5, shuffle=True, random_state=semilla)
        for a, b in cortes.split(propios, reales, propios["campana"]):
            modelo = etapa_espanol(modelo_ingles, entreno, propios.iloc[a], semilla)
            probabilidades[b] = predecir(modelo, propios.iloc[b]["piezas"].tolist())
        repeticiones.append(probabilidades)
        f1 = calcular_metricas(reales, probabilidades)["f1"]
        _registrar(f"español, repetición {semilla + 1}: F1 {f1:.3f}")
    umbral_es = elegir_umbral([(reales, p) for p in repeticiones], TASA_MAXIMA["es"])

    final = etapa_espanol(modelo_ingles, entreno, propios, SEMILLA)
    final.save_pretrained(FINAL)
    (FINAL / "tokenizer.json").write_bytes((RECORTADO / "tokenizer.json").read_bytes())
    (FINAL / "umbrales.json").write_text(json.dumps({"en": umbral_en, "es": umbral_es}))

    def medir_final(correos: pd.DataFrame, umbral: float) -> dict:
        return medir(correos, predecir(final, correos["piezas"].tolist()), umbral)

    informe = {
        "piezas_vocabulario": n,
        "parametros": sum(p.numel() for p in final.parameters()),
        "en": {
            "umbral_alto": umbral_en,
            "prueba_interna": medir_final(prueba, umbral_en),
            "prueba_externa_spamassassin": medir_final(externa, umbral_en),
            "nazario_sin_haberlo_visto": {
                "umbral_0.5": calcular_metricas(*no_vistas["nazario"]),
                "umbral_alto": calcular_metricas(*no_vistas["nazario"], umbral_en),
            },
        },
        "es": {
            "umbral_alto": umbral_es,
            "validacion_cruzada": {
                "umbral_0.5": _media([calcular_metricas(reales, p) for p in repeticiones]),
                "umbral_alto": _media(
                    [calcular_metricas(reales, p, umbral_es) for p in repeticiones]
                ),
            },
            "complementaria_spearphishmx": medir_final(complementaria, umbral_es),
        },
    }
    ruta = CARPETA_INFORMES / "lenguaje.json"
    ruta.write_text(
        json.dumps(informe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    _registrar(f"informe guardado en {ruta}")


if __name__ == "__main__":
    main()
