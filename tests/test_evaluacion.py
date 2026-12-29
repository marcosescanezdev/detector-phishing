import pytest
from sklearn.metrics import f1_score, precision_score, recall_score

from detector_phishing.evaluacion import calcular_metricas, elegir_umbral, intervalo_wilson

REALES = [1, 1, 1, 1, 0, 0, 0, 0, 0, 0]
PROBABILIDADES = [0.9, 0.8, 0.5, 0.2, 0.7, 0.4, 0.3, 0.1, 0.1, 0.0]


def test_metricas_calculadas_a_mano():
    m = calcular_metricas(REALES, PROBABILIDADES)
    assert (m["detectados"], m["falsos_positivos"]) == (3, 1)
    assert m["precision"] == pytest.approx(3 / 4)
    assert m["exhaustividad"] == pytest.approx(3 / 4)
    assert m["f1"] == pytest.approx(3 / 4)
    assert m["tasa_falsos_positivos"] == pytest.approx(1 / 6)


@pytest.mark.parametrize("umbral", [0.15, 0.5, 0.75])
def test_coinciden_con_scikit_learn(umbral):
    m = calcular_metricas(REALES, PROBABILIDADES, umbral)
    avisos = [p >= umbral for p in PROBABILIDADES]
    assert m["precision"] == pytest.approx(precision_score(REALES, avisos))
    assert m["exhaustividad"] == pytest.approx(recall_score(REALES, avisos))
    assert m["f1"] == pytest.approx(f1_score(REALES, avisos))


def test_sin_legitimos_no_inventa_falsos_positivos_ni_precision():
    m = calcular_metricas([1, 1], [0.9, 0.1])
    assert m["exhaustividad"] == 0.5
    assert m["tasa_falsos_positivos"] is None
    assert m["precision"] is None and m["f1"] is None and m["auc"] is None


def test_intervalo_wilson():
    # Valores de referencia conocidos para 8 aciertos de 10.
    bajo, alto = intervalo_wilson(8, 10)
    assert (bajo, alto) == pytest.approx((0.490, 0.943), abs=0.001)


def test_elegir_umbral_limita_los_falsos_positivos():
    reales = [0] * 10 + [1]
    probabilidades = [0.0] * 8 + [0.6, 0.8, 0.9]
    assert elegir_umbral([(reales, probabilidades)], 0.1) == pytest.approx(0.61)
    assert elegir_umbral([(reales, probabilidades)], 0.0) == pytest.approx(0.81)
