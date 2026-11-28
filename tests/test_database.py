from unittest.mock import Mock

from app.core import database


def test_get_db_entrega_sessao_e_fecha_ao_finalizar(monkeypatch):
    sessao_falsa = Mock()

    monkeypatch.setattr(
        database,
        "SessionLocal",
        lambda: sessao_falsa,
    )

    gerador = database.get_db()

    sessao_entregue = next(gerador)

    assert sessao_entregue is sessao_falsa
    sessao_falsa.close.assert_not_called()

    try:
        next(gerador)
    except StopIteration:
        pass

    sessao_falsa.close.assert_called_once()


def test_get_db_fecha_sessao_quando_ocorre_erro(monkeypatch):
    sessao_falsa = Mock()

    monkeypatch.setattr(
        database,
        "SessionLocal",
        lambda: sessao_falsa,
    )

    gerador = database.get_db()

    sessao_entregue = next(gerador)

    assert sessao_entregue is sessao_falsa

    try:
        gerador.throw(RuntimeError("Erro de teste"))
    except RuntimeError:
        pass

    sessao_falsa.close.assert_called_once()