"""Convierte el modelo de lenguaje a ONNX de 8 bits y comprueba cuánto cambia.

Uso: python -m detector_phishing.modelos.exportar_lenguaje
"""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import onnxruntime as ort
import pandas as pd
import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from transformers import BertForSequenceClassification

from detector_phishing.evaluacion import calcular_metricas
from detector_phishing.explicacion import cargar_modelo
from detector_phishing.modelos.entrenar_base import (
    CARPETA_INFORMES,
    CARPETA_MODELOS,
    cargar_espanol,
    separar_ingles,
)
from detector_phishing.modelos.entrenar_lenguaje import ENTRADA, FINAL
from detector_phishing.modelos.lenguaje import cargar_troceador, codificar, predecir

COMPLETO = FINAL / "modelo.onnx"
REDUCIDO = FINAL / "modelo_int8.onnx"


class _SoloLogits(torch.nn.Module):
    def __init__(self, modelo):
        super().__init__()
        self.modelo = modelo

    def forward(self, input_ids, attention_mask):
        return self.modelo(input_ids=input_ids, attention_mask=attention_mask).logits


def exportar() -> None:
    modelo = BertForSequenceClassification.from_pretrained(FINAL, attn_implementation="eager")
    ids = torch.tensor([[0, 10, 11, 12, 2], [0, 10, 2, 1, 1]])
    ejes = {0: torch.export.Dim("correos"), 1: torch.export.Dim("piezas", max=512)}
    torch.onnx.export(
        _SoloLogits(modelo.eval()),
        (ids, (ids != 1).long()),
        str(COMPLETO),
        input_names=["input_ids", "attention_mask"],
        output_names=["logits"],
        dynamic_shapes=(ejes, ejes),
        dynamo=True,
        external_data=False,
    )
    # De las variantes probadas, la más parecida al modelo completo en 500 correos de
    # entrenamiento por idioma: mismo aviso en el 99,6 % (es) y el 100 % (en).
    quantize_dynamic(
        COMPLETO, REDUCIDO, weight_type=QuantType.QInt8, per_channel=True, reduce_range=True
    )


def predecir_onnx(ruta: Path, piezas: list[list[int]], a_la_vez: int = 1) -> np.ndarray:
    """Predice cada correo por separado, como hará el navegador."""
    opciones = ort.SessionOptions()
    if a_la_vez > 1:
        opciones.intra_op_num_threads = 1
    sesion = ort.InferenceSession(str(ruta), opciones, providers=["CPUExecutionProvider"])

    def predecir_uno(p: list[int]) -> float:
        ids = np.array([p], dtype=np.int64)
        entrada = {"input_ids": ids, "attention_mask": np.ones_like(ids)}
        a, b = sesion.run(None, entrada)[0][0]
        return 1 / (1 + np.exp(a - b))

    with ThreadPoolExecutor(a_la_vez) as hilos:
        return np.array(list(hilos.map(predecir_uno, piezas)))


def milisegundos_por_correo(funcion, cantidad: int) -> float:
    inicio = time.perf_counter()
    funcion()
    return (time.perf_counter() - inicio) / cantidad * 1000


def main() -> None:
    exportar()
    umbrales = json.loads((FINAL / "umbrales.json").read_text())
    troceador = cargar_troceador(FINAL)
    modelo = BertForSequenceClassification.from_pretrained(FINAL)
    modelo.to("cuda" if torch.cuda.is_available() else "cpu")

    _, _, externa = separar_ingles()
    _, complementaria = cargar_espanol()
    informe = {
        "mb_onnx_completo": COMPLETO.stat().st_size / 1e6,
        "mb_onnx_int8": REDUCIDO.stat().st_size / 1e6,
        "mb_vocabulario": (FINAL / "tokenizer.json").stat().st_size / 1e6,
        "mb_base": {
            i: (CARPETA_MODELOS / f"base_{i}.joblib").stat().st_size / 1e6 for i in ("en", "es")
        },
    }
    pruebas = (("externa_en", externa, "en"), ("complementaria_es", complementaria, "es"))
    for nombre, correos, idioma in pruebas:
        piezas = codificar(troceador, correos[ENTRADA])
        antes, despues = predecir(modelo, piezas), predecir_onnx(REDUCIDO, piezas, a_la_vez=8)
        umbral = umbrales[idioma]
        informe[nombre] = {
            "diferencia_media": float(np.abs(antes - despues).mean()),
            "mismo_aviso": float(((antes >= 0.5) == (despues >= 0.5)).mean()),
            "umbral_0.5": calcular_metricas(correos["etiqueta"], despues),
            "umbral_alto": calcular_metricas(correos["etiqueta"], despues, umbral),
        }

    muestra: pd.DataFrame = externa.sample(300, random_state=0)
    base = cargar_modelo("en")["modelo"]
    informe["ms_por_correo"] = {
        "base": milisegundos_por_correo(
            lambda: [base.predict_proba([t]) for t in muestra["final"]], len(muestra)
        ),
        "lenguaje_int8": milisegundos_por_correo(
            lambda: predecir_onnx(REDUCIDO, codificar(troceador, muestra[ENTRADA])), len(muestra)
        ),
    }
    ruta = CARPETA_INFORMES / "lenguaje_int8.json"
    ruta.write_text(
        json.dumps(informe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(informe, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
