from fastapi.testclient import TestClient

from api.main import app
from api.routers import agente as router_agente


def test_endpoint_devuelve_la_respuesta_del_agente(monkeypatch):
    monkeypatch.setattr(
        router_agente,
        "responder",
        lambda mensaje: {"estado": "completado", "mensaje": mensaje},
    )
    cliente = TestClient(app)
    respuesta = cliente.post("/api/v1/agente/mensaje", json={"mensaje": "hola"})
    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "completado", "mensaje": "hola"}


def test_endpoint_rechaza_un_cuerpo_sin_mensaje():
    cliente = TestClient(app)
    respuesta = cliente.post("/api/v1/agente/mensaje", json={})
    assert respuesta.status_code == 422