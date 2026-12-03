import json

import pytest

from src.agente import aprobacion, registro

CLASIFICACION = {
    "ok": True,
    "sentimiento": "negativo",
    "probabilidad": 0.9,
    "certeza_porcentaje": 90.0,
    "modelo": "falso",
}


@pytest.fixture(autouse=True)
def entorno_temporal(tmp_path, monkeypatch):
    """Cada prueba usa archivos temporales y una lista de pendientes vacía."""
    monkeypatch.setattr(registro, "RUTA_REGISTRO", tmp_path / "registro.jsonl")
    monkeypatch.setattr(aprobacion, "RUTA_APROBADAS", tmp_path / "aprobadas.jsonl")
    aprobacion.PENDIENTES.clear()
    yield
    aprobacion.PENDIENTES.clear()


def _dejar_pendiente():
    aprobacion.registrar_pendiente("s1", CLASIFICACION, "Lamentamos lo ocurrido.")


def _guardadas():
    ruta = aprobacion.RUTA_APROBADAS
    if not ruta.exists():
        return []
    return [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines()]


def test_aprobar_guarda_la_respuesta_sugerida():
    _dejar_pendiente()
    resultado = aprobacion.decidir("s1", "aprobar")
    assert resultado["estado"] == "aprobada"
    assert _guardadas()[0]["respuesta"] == "Lamentamos lo ocurrido."
    assert "s1" not in aprobacion.PENDIENTES


def test_editar_guarda_el_texto_corregido():
    _dejar_pendiente()
    resultado = aprobacion.decidir("s1", "editar", "Pedimos disculpas y lo revisaremos.")
    assert resultado["estado"] == "editada_y_aprobada"
    assert _guardadas()[0]["respuesta"] == "Pedimos disculpas y lo revisaremos."


def test_editar_sin_texto_no_guarda_y_sigue_pendiente():
    _dejar_pendiente()
    resultado = aprobacion.decidir("s1", "editar", "   ")
    assert resultado["estado"] == "entrada_invalida"
    assert _guardadas() == []
    assert "s1" in aprobacion.PENDIENTES


def test_rechazar_no_guarda_nada():
    _dejar_pendiente()
    resultado = aprobacion.decidir("s1", "rechazar")
    assert resultado["estado"] == "rechazada"
    assert _guardadas() == []
    assert "s1" not in aprobacion.PENDIENTES


def test_decidir_sin_pendiente_devuelve_no_encontrada():
    resultado = aprobacion.decidir("inexistente", "aprobar")
    assert resultado["estado"] == "no_encontrada"


def test_decision_desconocida_se_rechaza():
    _dejar_pendiente()
    resultado = aprobacion.decidir("s1", "borrar")
    assert resultado["estado"] == "entrada_invalida"
    assert _guardadas() == []


def test_no_se_puede_decidir_dos_veces():
    _dejar_pendiente()
    aprobacion.decidir("s1", "aprobar")
    segundo = aprobacion.decidir("s1", "aprobar")
    assert segundo["estado"] == "no_encontrada"
    assert len(_guardadas()) == 1