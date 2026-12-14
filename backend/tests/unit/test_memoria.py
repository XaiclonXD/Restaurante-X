from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from app.llm.memoria import MAX_MENSAJES, hilo, recortar_mensajes


def test_recorte_empieza_en_mensaje_humano_y_no_deja_tool_huerfano():
    msgs = []
    for i in range(10):
        msgs += [HumanMessage(f"p{i}"), AIMessage("", tool_calls=[{"name": "t", "args": {}, "id": str(i)}]),
                 ToolMessage("r", tool_call_id=str(i)), AIMessage(f"r{i}")]
    r = recortar_mensajes(msgs)
    assert len(r) <= MAX_MENSAJES and isinstance(r[0], HumanMessage)
    assert r[-1].content == "r9"


def test_hilo_aisla_usuarios():
    assert hilo(1)["configurable"]["thread_id"] != hilo(2)["configurable"]["thread_id"]
