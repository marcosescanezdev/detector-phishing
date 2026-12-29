"""Métricas de clasificación. La clase positiva (1) es phishing."""

import math

import numpy as np
from sklearn.metrics import roc_auc_score


def intervalo_wilson(aciertos: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de confianza del 95 % para una proporción."""
    p = aciertos / total
    centro = p + z**2 / (2 * total)
    margen = z * math.sqrt(p * (1 - p) / total + z**2 / (4 * total**2))
    divisor = 1 + z**2 / total
    return (centro - margen) / divisor, (centro + margen) / divisor


def elegir_umbral(predicciones: list[tuple], tasa_maxima: float) -> float:
    """Menor umbral (de 0,50 a 0,999) cuya tasa media de falsos positivos no supera la máxima.

    predicciones: una pareja (reales, probabilidades) por cada validación.
    """
    for umbral in (*np.arange(50, 100) / 100, *np.arange(991, 1000) / 1000):
        tasas = [
            np.mean(np.asarray(probabilidades)[np.asarray(reales) == 0] >= umbral)
            for reales, probabilidades in predicciones
        ]
        if np.mean(tasas) <= tasa_maxima:
            return float(umbral)
    return 0.999


def calcular_metricas(reales, probabilidades, umbral: float = 0.5) -> dict:
    """Calcula las métricas; las que no se pueden medir con esos datos quedan en None.

    Por ejemplo, un conjunto donde todo es phishing no permite medir falsos positivos.
    """
    reales = np.asarray(reales)
    probabilidades = np.asarray(probabilidades)
    avisos = probabilidades >= umbral
    vp = int((avisos & (reales == 1)).sum())
    fp = int((avisos & (reales == 0)).sum())
    fn = int((~avisos & (reales == 1)).sum())
    vn = int((~avisos & (reales == 0)).sum())
    phishing, legitimos = vp + fn, fp + vn

    metricas = {
        "phishing": phishing,
        "legitimos": legitimos,
        "detectados": vp,
        "falsos_positivos": fp,
        "exhaustividad": vp / phishing if phishing else None,
        "exhaustividad_ic95": intervalo_wilson(vp, phishing) if phishing else None,
        "tasa_falsos_positivos": fp / legitimos if legitimos else None,
        "tasa_falsos_positivos_ic95": intervalo_wilson(fp, legitimos) if legitimos else None,
        "precision": None,
        "f1": None,
        "auc": None,
    }
    if phishing and legitimos:
        metricas["precision"] = vp / (vp + fp) if vp + fp else 0.0
        metricas["f1"] = 2 * vp / (2 * vp + fp + fn)
        metricas["auc"] = float(roc_auc_score(reales, probabilidades))
    return metricas
