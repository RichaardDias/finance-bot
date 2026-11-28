import pytest
from unittest.mock import Mock

from app.integrations import whatsapp_client


def test_enviar_mensaje_whatsapp_com_sucesso(monkeypatch):
    resposta_falsa = Mock()
    resposta_falsa.status_code = 200
    resposta_falsa.json.return_value = {
        "messages": [{"id": "wamid.teste123"}]
    }

    def post_falso(url, headers, json):
        assert whatsapp_client.settings.meta_phone_number_id in url
        assert headers["Authorization"].startswith("Bearer ")
        assert json["messaging_product"] == "whatsapp"
        assert json["to"] == "5511999999999"
        assert json["text"]["body"] == "Teste de mensagem"
        return resposta_falsa

    monkeypatch.setattr(whatsapp_client.httpx, "post", post_falso)

    resultado = whatsapp_client.enviar_mensaje_whatsapp(
        "5511999999999",
        "Teste de mensagem",
    )

    assert resultado["messages"][0]["id"] == "wamid.teste123"


def test_enviar_mensaje_whatsapp_com_erro_da_api(monkeypatch, capsys):
    resposta_falsa = Mock()
    resposta_falsa.status_code = 400
    resposta_falsa.text = "Número inválido"
    resposta_falsa.json.return_value = {"error": "Bad Request"}

    monkeypatch.setattr(
        whatsapp_client.httpx,
        "post",
        lambda *args, **kwargs: resposta_falsa,
    )

    resultado = whatsapp_client.enviar_mensaje_whatsapp(
        "5511999999999",
        "Teste",
    )

    assert resultado == {"error": "Bad Request"}
    assert "400" in capsys.readouterr().out
def test_enviar_typing_indicator_com_sucesso(monkeypatch):
    resposta_falsa = Mock()
    resposta_falsa.status_code = 200
    resposta_falsa.json.return_value = {"success": True}

    def post_falso(url, headers, json):
        assert whatsapp_client.settings.meta_phone_number_id in url
        assert json["messaging_product"] == "whatsapp"
        assert json["status"] == "read"
        assert json["message_id"] == "wamid.entrada123"
        assert json["typing_indicator"]["type"] == "text"
        return resposta_falsa

    monkeypatch.setattr(whatsapp_client.httpx, "post", post_falso)

    resultado = whatsapp_client.enviar_typing_indicator(
        "wamid.entrada123"
    )

    assert resultado == {"success": True}


def test_enviar_typing_indicator_com_erro(monkeypatch, capsys):
    resposta_falsa = Mock()
    resposta_falsa.status_code = 500
    resposta_falsa.text = "Erro interno"
    resposta_falsa.json.return_value = {"error": "Internal Server Error"}

    monkeypatch.setattr(
        whatsapp_client.httpx,
        "post",
        lambda *args, **kwargs: resposta_falsa,
    )

    resultado = whatsapp_client.enviar_typing_indicator(
        "wamid.entrada123"
    )

    assert resultado == {"error": "Internal Server Error"}
    assert "500" in capsys.readouterr().out