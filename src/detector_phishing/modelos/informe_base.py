"""Genera reports/base.md a partir de los resultados medidos y de un análisis de errores.

Uso: python -m detector_phishing.modelos.informe_base
"""

import json

import numpy as np
import pandas as pd

from detector_phishing.explicacion import UMBRAL_SOSPECHA, cargar_modelo
from detector_phishing.idioma import detectar_idioma
from detector_phishing.modelos.base import VARIANTE_ELEGIDA
from detector_phishing.modelos.entrenar_base import (
    CARPETA_INFORMES,
    CONFIGURACIONES,
    cargar,
    cargar_espanol,
    predicciones_cruzadas,
)

_COLUMNAS = ("precision", "exhaustividad", "f1", "tasa_falsos_positivos")
_NOMBRES = {"con_marcas": "con marcas", "sin_marcas": "sin marcas"}
_PRUEBAS = {
    "en": {
        "prueba_interna": "Interna (mismas fuentes)",
        "prueba_externa_spamassassin": "Externa (SpamAssassin)",
        "nazario_sin_haberlo_visto": "Phishing de Nazario, sin haberlo visto",
    },
    "es": {
        "validacion_cruzada": "Validación cruzada (SpaPhish)",
        "complementaria_spearphishmx": "Complementaria (SpearPhishMX)",
    },
}


def porcentaje(valor: float | None) -> str:
    return "–" if valor is None else f"{valor * 100:.1f} %".replace(".", ",")


def _fila(*celdas) -> str:
    return "| " + " | ".join(str(c) for c in celdas) + " |"


def _celdas(metricas: dict) -> list[str]:
    return [porcentaje(metricas[c]) for c in _COLUMNAS]


def tabla_final(informe: dict, idioma: str) -> str:
    alto = f"{informe['final']['umbral_alto']:.2f}".replace(".", ",")
    niveles = {
        "umbral_0.5": "Sospechoso (≥ 0,50)",
        "umbral_alto": f"Phishing probable (≥ {alto})",
    }
    lineas = [
        "| Prueba | Aviso | Precisión | Exhaustividad | F1 | Falsos positivos |",
        "|---|---|---|---|---|---|",
    ]
    for clave, titulo in _PRUEBAS[idioma].items():
        for nivel, nombre in niveles.items():
            lineas.append(_fila(titulo, nombre, *_celdas(informe["final"][clave][nivel])))
    return "\n".join(lineas)


def tabla_comparativa(informe: dict, idioma: str) -> str:
    lineas = [
        "| Prueba | Configuración | Precisión | Exhaustividad | F1 | Falsos positivos |",
        "|---|---|---|---|---|---|",
    ]
    for clave, titulo in _PRUEBAS[idioma].items():
        for conf in CONFIGURACIONES:
            nombre = _NOMBRES.get(conf)
            if nombre is None:
                nombre = f"**final** ({_NOMBRES[VARIANTE_ELEGIDA[idioma]]}, vocabulario limpio)"
            lineas.append(_fila(titulo, nombre, *_celdas(informe[conf][clave]["umbral_0.5"])))
    return "\n".join(lineas)


def tabla_errores(correos: pd.DataFrame, probabilidades: np.ndarray) -> str:
    """Falsas alarmas y phishing no detectado, según la longitud y el idioma detectado."""
    palabras = correos["texto_limpio"].str.split().str.len()
    longitud = pd.cut(
        palabras,
        [0, 50, 150, 400, np.inf],
        labels=["Hasta 50 palabras", "De 51 a 150", "De 151 a 400", "Más de 400"],
    )
    propio = correos["idioma"] == correos["texto_limpio"].map(detectar_idioma)
    idioma = propio.map({True: "Idioma reconocido", False: "Idioma no reconocido"})
    aviso = pd.Series(probabilidades >= UMBRAL_SOSPECHA, index=correos.index)
    legitimo = correos["etiqueta"] == 0

    lineas = ["| Tipo de correo | Falsas alarmas | Phishing no detectado |", "|---|---|---|"]
    for grupos in (longitud, idioma):
        for nombre in grupos.astype("category").cat.categories:
            celdas = []
            for errores, clase in ((aviso, legitimo), (~aviso, ~legitimo)):
                caso = errores[clase & (grupos == nombre)]
                tasa = porcentaje(caso.mean() if len(caso) else None)
                celdas.append(f"{tasa} ({caso.sum()} de {len(caso)})")
            lineas.append(_fila(nombre, *celdas))
    return "\n".join(lineas)


def main() -> None:
    ingles, espanol = (
        json.loads((CARPETA_INFORMES / f"base_{i}.json").read_text(encoding="utf-8"))
        for i in ("en", "es")
    )
    externa = cargar("en").query("uso == 'externa'")
    p_externa = cargar_modelo("en")["modelo"].predict_proba(externa["final"])[:, 1]
    propios, _ = cargar_espanol()
    p_propios = np.mean(predicciones_cruzadas(propios, "final"), axis=0)

    texto = f"""# Modelo base: TF-IDF con regresión logística

Archivo generado por `informe_base.py`; no lo edites a mano.
Un guion significa que esa prueba solo contiene phishing y la métrica no se puede medir.

El detector da tres respuestas: *sin señales claras*, *sospechoso* y *phishing probable*. El
umbral más alto se eligió con datos de entrenamiento para limitar los falsos positivos al 5 % en
inglés (validando con fuentes no vistas) y al 1 % en español (validación cruzada).

## Inglés

{tabla_final(ingles, "en")}

En CEAS_08, Enron y SpamAssassin, la clase positiva incluye spam corriente. Nazario es la única
fuente que solo contiene phishing.

## Español

{tabla_final(espanol, "es")}

Validación cruzada de cinco partes repetida tres veces, con {espanol["correos"]} correos. Los de
una misma campaña van siempre juntos ({espanol["campanas"]} grupos). No hay prueba externa
completa: los falsos positivos solo se han medido con correos de la misma fuente. Los de «phishing
probable» son algo optimistas, porque el umbral se eligió con esas mismas predicciones.

## Comparación de configuraciones (umbral 0,50)

### Inglés

{tabla_comparativa(ingles, "en")}

### Español

{tabla_comparativa(espanol, "es")}

Limpiar el vocabulario tiene un coste: detecta menos phishing de Nazario. Se hace para no publicar
nombres de personas y para que el modelo no se apoye en pistas del archivo de origen.

## Dónde falla (umbral 0,50)

### Inglés, prueba externa

{tabla_errores(externa, p_externa)}

### Español, validación cruzada

{tabla_errores(propios, p_propios)}

Al revisar los errores uno a uno, antes de quitar los últimos nombres de personas, se vio que:

- En inglés, varias de las falsas alarmas más seguras son boletines en alemán. También confunde
  bromas y titulares cortos.
- En español confunde avisos reales de entrega, recibos de pago y códigos de seguridad con las
  estafas que los imitan.
- Se le escapan estafas con tono de conversación, sin urgencia ni enlaces, y las ofertas de
  crédito o inversión.
"""
    (CARPETA_INFORMES / "base.md").write_text(texto, encoding="utf-8", newline="\n")
    print(texto)


if __name__ == "__main__":
    main()
