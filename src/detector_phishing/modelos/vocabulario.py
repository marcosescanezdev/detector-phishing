"""Elige qué palabras puede usar el modelo.

Deja fuera nombres propios y pistas que delatan el archivo de origen: no indican engaño y,
como la demo publica el vocabulario, podrían exponer nombres de personas.
"""

import re
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer

from detector_phishing.modelos.nombres import es_nombre_completo, personas_en_cabeceras

MAX_TERMINOS = 30_000

# Palabras ligadas al origen de los datos que no se detectan como nombres propios.
PISTAS_DE_ORIGEN = frozenset(
    "enron ect hou hpl daren ceas gvc monkey jose opensuse spamassassin "  # de las fuentes
    "pablito pancracio missxtranger naikdow ezequiela genovevo guadalupe".split()  # de SpaPhish
)

_FUENTES_EN_MINUSCULAS = ("enron",)
_PALABRA = re.compile(r"[^\W\d_]+")
_EN_MITAD_DE_FRASE = re.compile(r"(?<=[a-záéíóúñü,] )[^\W\d_]+")


def nombres_propios(textos: pd.Series) -> set[str]:
    """Palabras que en mitad de una frase van casi siempre con mayúscula inicial."""
    con_mayuscula, en_minuscula = Counter(), Counter()
    for texto in textos:
        texto = " ".join(texto.split())
        con_mayuscula.update(
            {p.lower() for p in _EN_MITAD_DE_FRASE.findall(texto) if p.istitle() and len(p) > 1}
        )
        en_minuscula.update({p for p in _PALABRA.findall(texto) if p.islower()})
    return {
        palabra
        for palabra, veces in con_mayuscula.items()
        if veces >= 2 and veces / (veces + en_minuscula[palabra]) >= 0.9
    }


def palabras_excluidas(correos: pd.DataFrame, personas: set[tuple[str, str]]) -> set[str]:
    con_mayusculas = correos[~correos["fuente"].isin(_FUENTES_EN_MINUSCULAS)]
    nombres = nombres_propios(con_mayusculas["texto"])
    if correos["fuente"].nunique() > 1:
        nombres |= {parte for persona in personas for parte in persona}
        # Con varias fuentes solo sobran los concentrados en una. "Dear" también lleva
        # siempre mayúscula, pero aparece en todas y ayuda a reconocer el phishing.
        por_fuente = {
            fuente: Counter(p for t in grupo["texto_limpio"] for p in set(t.split()) & nombres)
            for fuente, grupo in correos.groupby("fuente")
        }
        nombres = {
            n
            for n in nombres
            if max(c[n] for c in por_fuente.values())
            >= 0.9 * sum(c[n] for c in por_fuente.values())
        }
    return nombres | PISTAS_DE_ORIGEN


def elegir_vocabulario(correos: pd.DataFrame, columna: str, min_correos: int) -> list[str]:
    """Devuelve los términos más frecuentes que no contienen palabras excluidas."""
    contador = CountVectorizer(token_pattern=r"\S+", ngram_range=(1, 2), min_df=min_correos)
    frecuencias = np.asarray(contador.fit_transform(correos[columna]).sum(axis=0)).ravel()
    terminos = contador.get_feature_names_out()
    en_minusculas = correos[correos["fuente"].isin(_FUENTES_EN_MINUSCULAS)]
    personas = personas_en_cabeceras(en_minusculas["texto"])
    apellidos = {apellido for _, apellido in personas}
    excluidas = palabras_excluidas(correos, personas)
    validos = [
        i
        for i, t in enumerate(terminos)
        if excluidas.isdisjoint(t.split()) and not es_nombre_completo(t, personas, apellidos)
    ]
    validos.sort(key=lambda i: (-frecuencias[i], terminos[i]))
    return sorted(terminos[i] for i in validos[:MAX_TERMINOS])
