"""Genera reports/base.md a partir de los resultados medidos.

Uso: python -m detector_phishing.modelos.informe_base
"""

import json

from detector_phishing.modelos.base import VARIANTE_ELEGIDA
from detector_phishing.modelos.entrenar_base import CARPETA_INFORMES, VARIANTES

_COLUMNAS = ("precision", "exhaustividad", "f1", "tasa_falsos_positivos")
_NOMBRES = {"con_marcas": "Con marcas", "sin_marcas": "Sin marcas"}


def porcentaje(valor: float | None) -> str:
    return "–" if valor is None else f"{valor * 100:.1f} %".replace(".", ",")


def tabla(informe: dict, idioma: str, pruebas: dict[str, str]) -> str:
    lineas = [
        "| Prueba | Variante | Precisión | Exhaustividad | F1 | Falsos positivos |",
        "|---|---|---|---|---|---|",
    ]
    for clave, titulo in pruebas.items():
        for variante in VARIANTES:
            valores = [porcentaje(informe[variante][clave][c]) for c in _COLUMNAS]
            nombre = _NOMBRES[variante]
            if variante == VARIANTE_ELEGIDA[idioma]:
                nombre = f"**{nombre}** (elegida)"
            lineas.append(f"| {titulo} | {nombre} | {' | '.join(valores)} |")
    return "\n".join(lineas)


def main() -> None:
    ingles, espanol = (
        json.loads((CARPETA_INFORMES / f"base_{i}.json").read_text(encoding="utf-8"))
        for i in ("en", "es")
    )
    tabla_en = tabla(
        ingles,
        "en",
        {
            "prueba_interna": "Interna (mismas fuentes)",
            "prueba_externa_spamassassin": "Externa (SpamAssassin)",
            "nazario_sin_haberlo_visto": "Phishing de Nazario, sin haberlo visto",
        },
    )
    tabla_es = tabla(
        espanol,
        "es",
        {
            "validacion_cruzada_media": "Validación cruzada (SpaPhish)",
            "complementaria_spearphishmx": "Complementaria (SpearPhishMX)",
        },
    )
    texto = f"""# Modelo base: TF-IDF con regresión logística

Archivo generado por `informe_base.py`; no lo edites a mano. Umbral de aviso: 0,5.
Un guion significa que esa prueba solo contiene phishing y la métrica no se puede medir.

## Inglés

{tabla_en}

Los ajustes se eligieron entrenando con una fuente y validando con otra. La prueba externa no
intervino. En CEAS_08, Enron y SpamAssassin, la clase positiva incluye spam corriente.

## Español

{tabla_es}

Media de tres validaciones cruzadas de cinco partes, con {espanol["correos"]} correos. Los de una
misma campaña van siempre juntos ({espanol["campanas"]} grupos). No hay prueba externa completa:
los falsos positivos solo se han medido con correos de la misma fuente.
"""
    (CARPETA_INFORMES / "base.md").write_text(texto, encoding="utf-8", newline="\n")
    print(texto)


if __name__ == "__main__":
    main()
