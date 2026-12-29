"""Modelo de lenguaje: multilingual-e5-small con el vocabulario recortado a es + en.

El 82 % del modelo original es una tabla con 250.000 piezas de unos 100 idiomas. Al conservar
solo las que aparecen en nuestros correos cabe en GitHub Pages. El recorte se hace antes de
entrenar, así que el modelo aprende ya con el vocabulario definitivo.
"""

import json
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path

import numpy as np
import torch
from tokenizers import Tokenizer
from transformers import BertForSequenceClassification, BertModel

MAX_PIEZAS = 256
TAMANO_LOTE = 64
_ESPECIALES = 4  # <s>, <pad>, </s> y <unk> ocupan las cuatro primeras posiciones
_RELLENO = 1


def _es_letra_latina(pieza: str) -> bool:
    letra = pieza.removeprefix("▁")
    return len(letra) == 1 and letra < "\u0250"


def recortar(original: Path, destino: Path, textos: Iterable[str], min_correos: int = 3) -> int:
    """Guarda una copia del modelo con las piezas usadas. Devuelve cuántas quedan."""
    troceador = Tokenizer.from_file(str(original / "tokenizer.json"))
    usos = Counter()
    for codificado in troceador.encode_batch(list(textos)):
        usos.update(set(codificado.ids))

    datos = json.loads((original / "tokenizer.json").read_text(encoding="utf-8"))
    piezas = datos["model"]["vocab"]
    conservar = [
        i
        for i, (pieza, _) in enumerate(piezas)
        # Las letras sueltas se conservan siempre: con ellas se puede escribir cualquier palabra.
        if i < _ESPECIALES or usos[i] >= min_correos or _es_letra_latina(pieza)
    ]
    datos["model"]["vocab"] = [piezas[i] for i in conservar]
    datos["added_tokens"] = [t for t in datos["added_tokens"] if t["id"] < _ESPECIALES]
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "tokenizer.json").write_text(json.dumps(datos, ensure_ascii=False), "utf-8")

    modelo = BertModel.from_pretrained(original)
    tabla = modelo.get_input_embeddings().weight.data[conservar].clone()
    modelo.set_input_embeddings(
        torch.nn.Embedding.from_pretrained(tabla, freeze=False, padding_idx=_RELLENO)
    )
    modelo.config.vocab_size = len(conservar)
    modelo.save_pretrained(destino)
    return len(conservar)


def cargar_troceador(carpeta: Path) -> Tokenizer:
    troceador = Tokenizer.from_file(str(carpeta / "tokenizer.json"))
    troceador.no_padding()
    troceador.enable_truncation(MAX_PIEZAS)
    return troceador


def codificar(troceador: Tokenizer, textos: Iterable[str]) -> list[list[int]]:
    return [c.ids for c in troceador.encode_batch(list(textos))]


def crear_clasificador(carpeta: Path, semilla: int) -> BertForSequenceClassification:
    torch.manual_seed(semilla)
    modelo = BertForSequenceClassification.from_pretrained(carpeta, num_labels=2)
    return modelo.to("cuda" if torch.cuda.is_available() else "cpu")


def repartir_en_lotes(longitudes: np.ndarray, azar: np.random.Generator) -> Iterator[np.ndarray]:
    """Junta correos de longitud parecida para no gastar cálculo en relleno."""
    orden = azar.permutation(len(longitudes))
    lotes = []
    for i in range(0, len(orden), TAMANO_LOTE * 50):
        tramo = orden[i : i + TAMANO_LOTE * 50]
        tramo = tramo[np.argsort(longitudes[tramo], kind="stable")]
        lotes += [tramo[j : j + TAMANO_LOTE] for j in range(0, len(tramo), TAMANO_LOTE)]
    for i in azar.permutation(len(lotes)):
        yield lotes[i]


def _rellenar(piezas: list[list[int]], dispositivo) -> dict[str, torch.Tensor]:
    # Múltiplo de 16: con menos tamaños distintos, la tarjeta gráfica va más rápida.
    largo = -(-max(map(len, piezas)) // 16) * 16
    ids = torch.tensor([p + [_RELLENO] * (largo - len(p)) for p in piezas])
    return {
        "input_ids": ids.to(dispositivo, non_blocking=True),
        "attention_mask": (ids != _RELLENO).long().to(dispositivo, non_blocking=True),
    }


def _precision_mixta(modelo):
    return torch.autocast(modelo.device.type, torch.bfloat16, enabled=modelo.device.type == "cuda")


def ajustar(
    modelo: BertForSequenceClassification,
    piezas: list[list[int]],
    etiquetas: np.ndarray,
    epocas: int,
    semilla: int,
    ritmo: float = 5e-5,
) -> None:
    """Entrena el modelo recibido; las dos clases pesan lo mismo en total."""
    azar = np.random.default_rng(semilla)
    torch.manual_seed(semilla)
    longitudes = np.array([len(p) for p in piezas])
    etiquetas = np.asarray(etiquetas)
    recuento = np.bincount(etiquetas, minlength=2)
    pesos = torch.tensor(len(etiquetas) / (2 * recuento), dtype=torch.float32).to(modelo.device)

    pasos = epocas * -(-len(piezas) // TAMANO_LOTE)
    optimizador = torch.optim.AdamW(modelo.parameters(), lr=ritmo, weight_decay=0.01)
    calendario = torch.optim.lr_scheduler.OneCycleLR(
        optimizador, max_lr=ritmo, total_steps=pasos + 1, pct_start=0.1, anneal_strategy="linear"
    )
    for _ in range(epocas):
        modelo.train()
        for lote in repartir_en_lotes(longitudes, azar):
            objetivo = torch.from_numpy(etiquetas[lote]).long().to(modelo.device)
            with _precision_mixta(modelo):
                salida = modelo(**_rellenar([piezas[i] for i in lote], modelo.device)).logits
            perdida = torch.nn.functional.cross_entropy(salida.float(), objetivo, weight=pesos)
            perdida.backward()
            torch.nn.utils.clip_grad_norm_(modelo.parameters(), 1.0)
            optimizador.step()
            optimizador.zero_grad(set_to_none=True)
            calendario.step()


@torch.inference_mode()
def predecir(modelo: BertForSequenceClassification, piezas: list[list[int]]) -> np.ndarray:
    """Probabilidad de phishing de cada correo."""
    modelo.eval()
    orden = np.argsort([len(p) for p in piezas], kind="stable")
    resultado = np.empty(len(piezas))
    for i in range(0, len(orden), 256):
        lote = orden[i : i + 256]
        with _precision_mixta(modelo):
            salida = modelo(**_rellenar([piezas[j] for j in lote], modelo.device)).logits
        resultado[lote] = salida.float().softmax(-1)[:, 1].cpu().numpy()
    return resultado
