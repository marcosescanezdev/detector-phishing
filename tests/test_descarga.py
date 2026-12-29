import hashlib

from detector_phishing.datos.descarga import es_valido


def test_solo_acepta_el_archivo_exacto(tmp_path):
    archivo = tmp_path / "datos.csv"
    suma = "sha256:" + hashlib.sha256(b"original").hexdigest()

    assert not es_valido(archivo, suma)  # no existe
    archivo.write_bytes(b"original")
    assert es_valido(archivo, suma)
    archivo.write_bytes(b"alterado")
    assert not es_valido(archivo, suma)
