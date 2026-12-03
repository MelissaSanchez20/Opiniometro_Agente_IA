from fastapi.testclient import TestClient

from api.main import app
from src.agente import aprobacion, registro

CLASIFICACION = {
    "ok": True,
    "sentimiento": "positivo",
    "probabilidad": 0.9,
    "certeza_porcentaje": 90.0,
    "modelo": "falso",
}


def test_endpoint_decision_aprueba_una_respuesta_pendiente(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "RUTA_REGISTRO", tmp_path / "registro.jsonl")
    monkeypatch.setattr(aprobacion, "RUTA_APROBADAS", tmp_path / "aprobadas.jsonl")
    aprobacion.PENDIENTES.clear()
    aprobacion.registrar_pendiente("s1", CLASIFICACION, "Gracias por su visita.")

    respuesta = TestClient(app).post(
        "/api/v1/agente/decision", json={"solicitud_id": "s1", "decision": "aprobar"}
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "aprobada"
    assert aprobacion.RUTA_APROBADAS.exists()


def test_endpoint_decision_rechaza_una_decision_desconocida():
    respuesta = TestClient(app).post(
        "/api/v1/agente/decision", json={"solicitud_id": "s1", "decision": "borrar"}
    )
    assert respuesta.status_code == 422