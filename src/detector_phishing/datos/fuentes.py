"""Catálogo de fuentes: de dónde sale cada archivo y para qué se usa."""

from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
CARPETA_ORIGINALES = RAIZ / "data" / "originales"
CARPETA_PROCESADOS = RAIZ / "data" / "procesados"

ZENODO = "https://zenodo.org/records/8339691"
SPAPHISH = "https://data.mendeley.com/datasets/hz2d6gz7pc/5"
SPEARPHISHMX = "https://data.mendeley.com/datasets/h4bxjk84jb/2"


@dataclass(frozen=True)
class Fuente:
    nombre: str
    idioma: str  # "en" o "es"
    uso: str  # "entrenamiento", "externa" o "complementaria" (solo mide detección)
    archivo: str  # nombre original, tal como lo publica el autor
    pagina: str
    suma: str  # "algoritmo:valor", publicada por el repositorio de origen
    url: str | None = None  # None: hay que descargarlo a mano desde la página
    columna_asunto: str = "subject"
    columna_cuerpo: str = "body"
    columna_etiqueta: str = "label"
    separador: str = ","
    solo_etiqueta: int | None = None  # si se indica, se descartan las demás clases

    @property
    def ruta(self) -> Path:
        return CARPETA_ORIGINALES / self.archivo


def _de_zenodo(nombre: str, uso: str, archivo: str, suma: str) -> Fuente:
    url = f"https://zenodo.org/api/records/8339691/files/{archivo}/content"
    return Fuente(nombre, "en", uso, archivo, ZENODO, suma, url)


FUENTES = (
    _de_zenodo("ceas_08", "entrenamiento", "CEAS_08.csv", "md5:1f0d59191eec892a709995d48cd8decb"),
    _de_zenodo("enron", "entrenamiento", "Enron.csv", "md5:10489e0fdcc8af6fe62135c689367d40"),
    _de_zenodo("nazario", "entrenamiento", "Nazario.csv", "md5:4022d055bb7cf8602f30f768f652e91e"),
    # "Assasin" está escrito así en el original.
    _de_zenodo(
        "spamassassin", "externa", "SpamAssasin.csv", "md5:d921e0b2333bfaa058bd38193e6b3fbd"
    ),
    Fuente(
        nombre="spaphish",
        idioma="es",
        uso="entrenamiento",
        archivo="Spaphish dataset - DiB.csv",
        pagina=SPAPHISH,
        suma="sha256:656b2245d58da72d640680e5c2a168673a130b38607f2a427c773bbb167e995e",
        columna_etiqueta="Label",
    ),
    # Su clase 0 significa "no es spear phishing", no "legítimo": incluye estafas genéricas
    # (Netflix, iCloud, paquetería) que SpaPhish marca como phishing. Solo se usa la clase 1.
    Fuente(
        nombre="spearphishmx",
        idioma="es",
        uso="complementaria",
        archivo="SpearPhishMX_dataset_publico.csv",
        pagina=SPEARPHISHMX,
        suma="sha256:12c4f5fbd6458fe0a73f44db4abd634f04055e64e40d8d104f7cece5ce53ae32",
        columna_asunto="asunto",
        columna_cuerpo="cuerpo_sanitizado",
        columna_etiqueta="etiqueta",
        separador=";",
        solo_etiqueta=1,
    ),
)
