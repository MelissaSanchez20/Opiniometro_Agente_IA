import json
from types import SimpleNamespace

import pytest

from src.agente import agente, registro
from src.agente.llm import ErrorModelo

RUTA_ANALIZAR = '{"ruta": "analizar_resena", "motivo": "hay una reseña"}'
RUTA_METRICAS = '{"ruta": "consultar_metricas", "motivo": "pide métricas"}'
RUTA_PEDIR = '{"ruta": "pedir_informacion", "motivo": "falta la reseña"}'
RUTA_FUERA = '{"ruta": "fuera_de_alcance", "motivo": "otro tema"}'

CLASIFICACION_OK = {
    "ok": True,
    "sentimiento": "positivo",
    "probabilidad": 0.9,
    "certeza_porcentaje": 90.0,
    "modelo": "falso",
}
METRICAS_OK = {
    "ok": True,
    "modelo": "falso",
    "accuracy": 0.9,
    "f1_macro": 0.9,
    "precision": 0.9,
    "recall": 0.9,
}


@pytest.fixture(autouse=True)
def registro_temporal(tmp_path, monkeypatch):
    """Cada prueba escribe su registro en una carpeta temporal."""
    monkeypatch.setattr(registro, "RUTA_REGISTRO", tmp_path / "registro.jsonl")


def _respuesta(contenido=None, llamadas=None):
    return SimpleNamespace(content=contenido, tool_calls=llamadas)


def _llamada(nombre, argumentos="{}", id_="c1"):
    return SimpleNamespace(id=id_, function=SimpleNamespace(name=nombre, arguments=argumentos))


def _llm_guion(*respuestas):
    """Modelo falso: entrega las respuestas en el orden dado."""
    cola = list(respuestas)
    return lambda mensajes, herramientas=None: cola.pop(0)


def _funciones(clasificar=None, metricas=None):
    return {
        "clasificar_resena": clasificar or (lambda texto: CLASIFICACION_OK),
        "consultar_metricas": metricas or (lambda: METRICAS_OK),
    }


def test_resena_valida_usa_el_modelo_y_propone_respuesta():
    llm = _llm_guion(
        _respuesta(RUTA_ANALIZAR),
        _respuesta(llamadas=[_llamada("clasificar_resena", '{"texto": "muy rico"}')]),
        _respuesta("Gracias por su visita."),
    )
    resultado = agente.responder("Analiza: muy rico", llm=llm, funciones=_funciones())
    assert resultado["estado"] == "pendiente_aprobacion"
    assert resultado["clasificacion"]["sentimiento"] == "positivo"
    assert resultado["respuesta_sugerida"] == "Gracias por su visita."


def test_pregunta_sobre_el_modelo_usa_otra_ruta():
    llm = _llm_guion(
        _respuesta(RUTA_METRICAS),
        _respuesta(llamadas=[_llamada("consultar_metricas")]),
        _respuesta("El modelo funciona bien."),
    )
    resultado = agente.responder("¿Qué tan bueno es?", llm=llm, funciones=_funciones())
    assert resultado["estado"] == "completado"
    assert resultado["ruta"] == "consultar_metricas"
    assert resultado["metricas"]["f1_macro"] == 0.9


def test_solicitud_incompleta_pide_la_resena():
    llm = _llm_guion(_respuesta(RUTA_PEDIR))
    resultado = agente.responder("Quiero analizar una reseña", llm=llm, funciones=_funciones())
    assert resultado["estado"] == "necesita_informacion"
    assert resultado["mensaje"] == agente.MENSAJE_PEDIR_RESENA


def test_solicitud_fuera_de_alcance_se_rechaza():
    llm = _llm_guion(_respuesta(RUTA_FUERA))
    resultado = agente.responder("Dame una receta de pizza", llm=llm, funciones=_funciones())
    assert resultado["estado"] == "fuera_de_alcance"
    assert resultado["mensaje"] == agente.MENSAJE_FUERA_DE_ALCANCE


def test_fallo_del_servicio_devuelve_mensaje_claro():
    error = "No se pudo conectar con el servicio de predicción."
    llm = _llm_guion(
        _respuesta(RUTA_ANALIZAR),
        _respuesta(llamadas=[_llamada("clasificar_resena", '{"texto": "muy rico"}')]),
    )
    funciones = _funciones(clasificar=lambda texto: {"ok": False, "error": error})
    resultado = agente.responder("Analiza: muy rico", llm=llm, funciones=funciones)
    assert resultado["estado"] == "error_servicio"
    assert resultado["mensaje"] == error


def test_herramienta_no_permitida_se_bloquea():
    llm = _llm_guion(
        _respuesta(RUTA_ANALIZAR),
        _respuesta(llamadas=[_llamada("consultar_metricas")]),
    )
    resultado = agente.responder("Analiza: muy rico", llm=llm, funciones=_funciones())
    assert resultado["estado"] == "error_servicio"
    assert "no permitida" in resultado["mensaje"]


def test_se_limita_el_numero_de_llamadas_a_herramientas():
    tres_llamadas = [
        _llamada("clasificar_resena", '{"texto": "a"}', "c1"),
        _llamada("clasificar_resena", '{"texto": "b"}', "c2"),
        _llamada("clasificar_resena", '{"texto": "c"}', "c3"),
    ]
    llm = _llm_guion(_respuesta(RUTA_ANALIZAR), _respuesta(llamadas=tres_llamadas))
    resultado = agente.responder("Analiza: muy rico", llm=llm, funciones=_funciones())
    assert resultado["estado"] == "error"


def test_mensaje_vacio_no_llama_al_modelo():
    def llm(*args, **kwargs):
        raise AssertionError("no debe llamar al modelo")

    resultado = agente.responder("   ", llm=llm, funciones=_funciones())
    assert resultado["estado"] == "entrada_invalida"


def test_mensaje_demasiado_largo_se_rechaza():
    def llm(*args, **kwargs):
        raise AssertionError("no debe llamar al modelo")

    mensaje = "a" * (agente.MAX_CARACTERES_MENSAJE + 1)
    resultado = agente.responder(mensaje, llm=llm, funciones=_funciones())
    assert resultado["estado"] == "entrada_invalida"


def test_si_falla_el_modelo_de_lenguaje_responde_con_claridad():
    def llm(*args, **kwargs):
        raise ErrorModelo("falló")

    resultado = agente.responder("Analiza: muy rico", llm=llm, funciones=_funciones())
    assert resultado["estado"] == "error"
    assert resultado["mensaje"] == agente.MENSAJE_ERROR_MODELO


def test_el_registro_guarda_la_ruta_y_las_herramientas():
    llm = _llm_guion(
        _respuesta(RUTA_ANALIZAR),
        _respuesta(llamadas=[_llamada("clasificar_resena", '{"texto": "muy rico"}')]),
        _respuesta("Gracias por su visita."),
    )
    resultado = agente.responder("Analiza: muy rico", llm=llm, funciones=_funciones())

    lineas = registro.RUTA_REGISTRO.read_text(encoding="utf-8").splitlines()
    eventos = [json.loads(linea) for linea in lineas]
    assert [e["evento"] for e in eventos] == ["solicitud", "ruta", "herramienta", "respuesta"]
    assert {e["solicitud_id"] for e in eventos} == {resultado["solicitud_id"]}
    assert eventos[2]["nombre"] == "clasificar_resena"

    

def test_el_agente_deja_la_respuesta_pendiente_y_no_la_guarda(tmp_path, monkeypatch):
    from src.agente import aprobacion

    monkeypatch.setattr(aprobacion, "RUTA_APROBADAS", tmp_path / "aprobadas.jsonl")
    aprobacion.PENDIENTES.clear()
    llm = _llm_guion(
        _respuesta(RUTA_ANALIZAR),
        _respuesta(llamadas=[_llamada("clasificar_resena", '{"texto": "muy rico"}')]),
        _respuesta("Gracias por su visita."),
    )

    resultado = agente.responder("Analiza: muy rico", llm=llm, funciones=_funciones())

    assert resultado["solicitud_id"] in aprobacion.PENDIENTES
    assert not aprobacion.RUTA_APROBADAS.exists()
    aprobacion.PENDIENTES.clear()