from app.core.security import crear_token, hash_clave, leer_token, verificar_clave


def test_hash_no_contiene_la_clave_y_es_argon2():
    h = hash_clave("una-clave-larga-123")
    assert h.startswith("$argon2id$")
    assert "una-clave-larga" not in h


def test_verificar_clave():
    h = hash_clave("correcta-123")
    assert verificar_clave("correcta-123", h)
    assert not verificar_clave("incorrecta", h)
    assert not verificar_clave("lo-que-sea", None)       # usuario inexistente


def test_dos_hashes_de_la_misma_clave_son_distintos():
    assert hash_clave("misma-clave-1") != hash_clave("misma-clave-1")


def test_token_ida_y_vuelta():
    d = leer_token(crear_token(7, "administrador"))
    assert d["sub"] == "7" and d["rol"] == "administrador"


def test_token_alterado_o_basura_se_rechaza():
    t = crear_token(1, "jefe_cocina")
    assert leer_token(t[:-3] + "abc") is None
    assert leer_token("no.es.un.token") is None
