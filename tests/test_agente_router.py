from types import SimpleNamespace

from src.agente import router


def _llm_falso(texto):
    """Devuelve una función que imita al modelo y responde siempre `texto`."""
    return lambda mensajes: SimpleNamespace(content=texto)


def test_elige_la_ruta_indicada_por_el_modelo():
    llm = _llm_falso('{"ruta": "analizar_resena", "motivo": "hay una reseña"}')
    resultado = router.elegir_ruta("Analiza: muy rico", llm=llm)
    assert resultado["ruta"] == "analizar_resena"
    assert resultado["motivo"] == "hay una reseña"


def test_acepta_json_rodeado_de_texto():
    llm = _llm_falso('Claro: {"ruta": "consultar_metricas", "motivo": "pide métricas"} listo')
    assert router.elegir_ruta("¿Qué tan bueno es?", llm=llm)["ruta"] == "consultar_metricas"


def test_ruta_desconocida_cae_en_fuera_de_alcance():
    llm = _llm_falso('{"ruta": "hackear_sistema", "motivo": "x"}')
    assert router.elegir_ruta("hola", llm=llm)["ruta"] == "fuera_de_alcance"


def test_respuesta_que_no_es_json_cae_en_fuera_de_alcance():
    llm = _llm_falso("no sé qué responder")
    assert router.elegir_ruta("hola", llm=llm)["ruta"] == "fuera_de_alcance"