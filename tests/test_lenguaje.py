import json

import numpy as np
import pytest

torch = pytest.importorskip("torch")
from tokenizers import Tokenizer  # noqa: E402
from tokenizers.models import Unigram  # noqa: E402
from transformers import BertConfig, BertModel  # noqa: E402

from detector_phishing.modelos.lenguaje import (  # noqa: E402
    ajustar,
    codificar,
    crear_clasificador,
    predecir,
    recortar,
    repartir_en_lotes,
)

PIEZAS = ["<s>", "<pad>", "</s>", "<unk>", "cuenta", "reunión", "счёт", "a", "b"]


@pytest.fixture
def original(tmp_path):
    carpeta = tmp_path / "original"
    vocabulario = [(p, 0.0 if i < 4 else -float(i)) for i, p in enumerate(PIEZAS)]
    carpeta.mkdir()
    Tokenizer(Unigram(vocabulario, unk_id=3)).save(str(carpeta / "tokenizer.json"))
    torch.manual_seed(0)
    config = BertConfig(
        vocab_size=len(PIEZAS),
        hidden_size=16,
        num_hidden_layers=1,
        num_attention_heads=2,
        intermediate_size=16,
    )
    BertModel(config).save_pretrained(carpeta)
    return carpeta


def test_recortar_quita_lo_no_usado_y_conserva_los_valores(original, tmp_path):
    destino = tmp_path / "recortado"
    assert recortar(original, destino, ["cuenta", "reunión"], min_correos=1) == 8

    datos = json.loads((destino / "tokenizer.json").read_text(encoding="utf-8"))
    piezas = [p for p, _ in datos["model"]["vocab"]]
    assert piezas == [p for p in PIEZAS if p != "счёт"]

    antes = BertModel.from_pretrained(original).get_input_embeddings().weight
    despues = BertModel.from_pretrained(destino).get_input_embeddings().weight
    for pieza in ("cuenta", "a", "b"):
        assert torch.equal(antes[PIEZAS.index(pieza)], despues[piezas.index(pieza)])


def test_los_lotes_contienen_cada_correo_una_vez():
    longitudes = np.random.default_rng(1).integers(1, 200, 777)
    lotes = list(repartir_en_lotes(longitudes, np.random.default_rng(0)))
    assert sorted(np.concatenate(lotes)) == list(range(777))


def test_aprende_un_caso_sencillo(original, tmp_path):
    destino = tmp_path / "recortado"
    recortar(original, destino, ["cuenta", "reunión"], min_correos=1)
    troceador = Tokenizer.from_file(str(destino / "tokenizer.json"))
    piezas = codificar(troceador, ["cuenta", "reunión"] * 64)
    modelo = crear_clasificador(destino, 0)
    ajustar(modelo, piezas, np.array([1, 0] * 64), epocas=30, semilla=0, ritmo=5e-3)
    malo, bueno = predecir(modelo, piezas[:2])
    assert malo > 0.9 > 0.1 > bueno
