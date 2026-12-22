import httpx
import pytest

from app import email_sender


@pytest.fixture
def script(monkeypatch):
    """Apps Script de mentira: guarda o que recebeu e devolve `resposta`."""
    monkeypatch.setenv("GOOGLE_SCRIPT_URL", "https://script.example/exec")
    monkeypatch.setenv("GAS_TOKEN", "segredo")
    estado = {"resposta": httpx.Response(200, json={"ok": True})}

    def post(url, json, **_):
        estado["enviado"] = json
        return estado["resposta"]

    monkeypatch.setattr(email_sender.httpx, "post", post)
    return estado


def test_envia_o_token(script):
    assert email_sender.enviar_email("a@x.com", "Oi", "<p>oi</p>") is True
    assert script["enviado"] == {
        "token": "segredo", "to": "a@x.com", "subject": "Oi", "html": "<p>oi</p>",
    }


def test_recusa_com_http_200_e_falha(script):
    script["resposta"] = httpx.Response(200, json={"ok": False, "error": "não autorizado"})
    assert email_sender.enviar_email("a@x.com", "Oi", "") is False


def test_erro_http_e_falha(script):
    script["resposta"] = httpx.Response(500)
    assert email_sender.enviar_email("a@x.com", "Oi", "") is False


def test_resposta_sem_json_continua_valendo(script):
    script["resposta"] = httpx.Response(200, text="ok")
    assert email_sender.enviar_email("a@x.com", "Oi", "") is True
