import json

from src.agente import registro


def test_registrar_escribe_una_linea_json(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "RUTA_REGISTRO", tmp_path / "agente" / "registro.jsonl")

    registro.registrar("abc123", "ruta", ruta="analizar_resena")

    lineas = registro.RUTA_REGISTRO.read_text(encoding="utf-8").splitlines()
    datos = json.loads(lineas[0])
    assert datos["solicitud_id"] == "abc123"
    assert datos["evento"] == "ruta"
    assert datos["ruta"] == "analizar_resena"


def test_nueva_solicitud_genera_ids_distintos():
    assert registro.nueva_solicitud() != registro.nueva_solicitud()