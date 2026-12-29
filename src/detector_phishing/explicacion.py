"""Explica una predicción: qué partes del correo suman o restan sospecha.

En una regresión logística la explicación es exacta. La puntuación es una suma: el valor
inicial del modelo más, por cada término, su TF-IDF por su peso. Aquí se reparte cada sumando
entre las palabras del correo original de las que sale.
"""

import math
import re
from collections import defaultdict
from dataclasses import dataclass

import joblib

from detector_phishing.datos.fuentes import RAIZ
from detector_phishing.datos.limpieza import texto_legible, trocear
from detector_phishing.modelos.base import quitar_marcas

UMBRAL_SOSPECHA = 0.5
_FIN_DE_FRASE = re.compile(r"[.;:]|\n\s*\n")


@dataclass(frozen=True)
class Parte:
    """Un trozo del texto legible y cuánto suma (o resta, si es negativo) a la sospecha."""

    texto: str
    inicio: int
    fin: int
    aporte: float


@dataclass(frozen=True)
class Explicacion:
    texto: str
    probabilidad: float
    nivel: str
    inicial: float
    palabras: list[Parte]

    def _cambia_de_frase(self, anterior: Parte, siguiente: Parte) -> bool:
        if anterior.texto in ("!", "?"):
            return siguiente.texto not in ("!", "?")
        hueco = self.texto[anterior.fin : siguiente.inicio]
        salto = "\n" in hueco and not siguiente.texto[0].islower()
        return salto or bool(_FIN_DE_FRASE.search(hueco))

    def frases_sospechosas(self, maximo: int = 3) -> list[Parte]:
        """Las frases que más suman, de mayor a menor."""
        frases: list[list[Parte]] = []
        for palabra in self.palabras:
            if frases and not self._cambia_de_frase(frases[-1][-1], palabra):
                frases[-1].append(palabra)
            else:
                frases.append([palabra])
        partes = [
            Parte(
                self.texto[f[0].inicio : f[-1].fin],
                f[0].inicio,
                f[-1].fin,
                sum(p.aporte for p in f),
            )
            for f in frases
        ]
        sospechosas = [p for p in partes if p.aporte > 0]
        return sorted(sospechosas, key=lambda p: -p.aporte)[:maximo]


def cargar_modelo(idioma: str) -> dict:
    return joblib.load(RAIZ / "models" / f"base_{idioma}.joblib")


def _nivel(probabilidad: float, umbral_alto: float) -> str:
    if probabilidad >= umbral_alto:
        return "phishing probable"
    return "sospechoso" if probabilidad >= UMBRAL_SOSPECHA else "sin señales claras"


def explicar(asunto: str, cuerpo: str, paquete: dict) -> Explicacion:
    texto = texto_legible(asunto, cuerpo)
    piezas = trocear(texto)
    if paquete["variante"] == "sin_marcas":
        piezas = [p for p in piezas if quitar_marcas(p.termino)]

    # En qué posiciones aparece cada término (una palabra o dos seguidas).
    posiciones = defaultdict(list)
    for i, pieza in enumerate(piezas):
        posiciones[pieza.termino].append((i,))
        if i + 1 < len(piezas):
            posiciones[f"{pieza.termino} {piezas[i + 1].termino}"].append((i, i + 1))

    tfidf, clasificador = paquete["modelo"]["tfidf"], paquete["modelo"]["clasificador"]
    valores = tfidf.transform([" ".join(p.termino for p in piezas)])
    terminos = tfidf.get_feature_names_out()
    aportes = [0.0] * len(piezas)
    for columna, valor in zip(valores.indices, valores.data, strict=True):
        apariciones = posiciones[terminos[columna]]
        aporte = valor * clasificador.coef_[0, columna] / len(apariciones)
        for indices in apariciones:
            for i in indices:
                aportes[i] += aporte / len(indices)

    inicial = float(clasificador.intercept_[0])
    probabilidad = 1 / (1 + math.exp(-(inicial + sum(aportes))))
    palabras = [
        Parte(texto[p.inicio : p.fin], p.inicio, p.fin, float(a))
        for p, a in zip(piezas, aportes, strict=True)
    ]
    return Explicacion(
        texto, probabilidad, _nivel(probabilidad, paquete["umbral_alto"]), inicial, palabras
    )
