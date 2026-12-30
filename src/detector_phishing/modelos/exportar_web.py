"""Guarda el modelo base en JSON para que la demo lo use en el navegador, sin servidor.

Solo se publican palabras con sus pesos: ningún correo.

Uso: python -m detector_phishing.modelos.exportar_web
"""

import html.entities
import json
from pathlib import Path

from detector_phishing.datos.fuentes import RAIZ
from detector_phishing.explicacion import cargar_modelo

CARPETA_WEB = RAIZ / "docs" / "modelo"
PRUEBAS_WEB = {
    "en": {
        "prueba_interna": "Inglés, mismas fuentes",
        "prueba_externa_spamassassin": "Inglés, otra fuente",
        "nazario_sin_haberlo_visto": "Inglés, solo phishing de otra colección",
    },
    "es": {
        "validacion_cruzada": "Español, validación cruzada",
        "complementaria_spearphishmx": "Español, phishing dirigido",
    },
}
ESCALA = 10_000  # los pesos se guardan como enteros, con cuatro decimales


def exportar(paquete: dict, destino: Path) -> None:
    tfidf, clasificador = paquete["modelo"]["tfidf"], paquete["modelo"]["clasificador"]
    datos = {
        "variante": paquete["variante"],
        "umbral_alto": paquete["umbral_alto"],
        "inicial": float(clasificador.intercept_[0]),
        "escala": ESCALA,
        "terminos": "\n".join(tfidf.get_feature_names_out()),
        "idf": (tfidf.idf_ * ESCALA).round().astype(int).tolist(),
        "pesos": (clasificador.coef_[0] * ESCALA).round().astype(int).tolist(),
    }
    _guardar(datos, destino)


def exportar_entidades(destino: Path) -> None:
    """Tabla de símbolos HTML ("&aacute;" -> "á"), la misma que usa Python."""
    _guardar(html.entities.html5, destino)


def exportar_resultados(destino: Path) -> None:
    """Copia las cifras de los informes, para que la página no pueda quedarse anticuada."""
    filas = []
    for idioma, pruebas in PRUEBAS_WEB.items():
        informe = json.loads((RAIZ / "reports" / f"base_{idioma}.json").read_text("utf-8"))
        for clave, titulo in pruebas.items():
            for umbral, aviso in (
                ("umbral_0.5", "Sospechoso"),
                ("umbral_alto", "Phishing probable"),
            ):
                medida = informe["final"][clave][umbral]
                filas.append(
                    {
                        "prueba": titulo,
                        "aviso": aviso,
                        "detectado": medida["exhaustividad"],
                        "falsas_alarmas": medida["tasa_falsos_positivos"],
                    }
                )
    _guardar(filas, destino)


def _guardar(datos: dict | list, destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":"))
    destino.write_text(texto + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    exportar_entidades(CARPETA_WEB / "entidades.json")
    exportar_resultados(CARPETA_WEB / "resultados.json")
    for idioma in ("en", "es"):
        exportar(cargar_modelo(idioma), CARPETA_WEB / f"{idioma}.json")
    for ruta in sorted(CARPETA_WEB.glob("*.json")):
        print(f"{ruta.name}: {ruta.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
