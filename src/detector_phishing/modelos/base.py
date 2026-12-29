"""Modelo base: TF-IDF con regresión logística."""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from detector_phishing.datos.limpieza import MARCA_EMAIL, MARCA_NUMERO, MARCA_URL

SEMILLA = 0
VALORES_C = (0.3, 1.0, 3.0, 10.0, 30.0)
# Inglés: con marcas valida algo mejor y un enlace suma sospecha, como es razonable.
# Español: rinden casi igual, pero con marcas un enlace sería la mayor señal de correo
# legítimo (en SpaPhish el phishing apenas conserva enlaces), y sería fácil de explotar.
VARIANTE_ELEGIDA = {"en": "con_marcas", "es": "sin_marcas"}
_MARCAS = {MARCA_URL, MARCA_EMAIL, MARCA_NUMERO}


def quitar_marcas(texto: str) -> str:
    return " ".join(p for p in texto.split() if p not in _MARCAS)


def crear_modelo(c: float = 1.0, min_correos: int = 5) -> Pipeline:
    """Crea el modelo sin entrenar.

    c: cuanto mayor, más se ajusta a los datos de entrenamiento.
    min_correos: una palabra debe salir en al menos tantos correos para contar. Reduce el
        tamaño y evita que nombres o datos de una sola persona acaben en el vocabulario.
    """
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    token_pattern=r"\S+",  # el texto ya viene limpio y separado por espacios
                    ngram_range=(1, 2),
                    min_df=min_correos,
                    max_features=30_000,
                    sublinear_tf=True,
                ),
            ),
            (
                "clasificador",
                LogisticRegression(C=c, class_weight="balanced", max_iter=1000),
            ),
        ]
    )
