"""Testes de integração: chamam a API de verdade (via HTTP simulado).

Diferença para test_servico.py: aqui testamos também as rotas,
os códigos HTTP (201, 404, 422) e o formato do JSON.
"""

import pytest

pytest.importorskip("fastapi")  # pula se o FastAPI não estiver instalado

from fastapi.testclient import TestClient  # noqa: E402

from app import main  # noqa: E402
from app.servico import AgendaServico  # noqa: E402


@pytest.fixture
def cliente():
    # Agenda nova a cada teste, para um teste não interferir no outro.
    main.servico = AgendaServico()
    return TestClient(main.app)


def test_cadastrar_e_buscar_paciente(cliente):
    resp = cliente.post("/pacientes", json={"nome": "Maria", "data_nascimento": "1990-05-20"})

    assert resp.status_code == 201
    paciente_id = resp.json()["id"]
    assert cliente.get(f"/pacientes/{paciente_id}").json()["nome"] == "Maria"


def test_paciente_inexistente_retorna_404(cliente):
    resp = cliente.get("/pacientes/999")

    assert resp.status_code == 404
    assert "não encontrado" in resp.json()["detail"]


def test_dados_invalidos_retornam_422(cliente):
    resp = cliente.post("/pacientes", json={"nome": "", "data_nascimento": "não é data"})

    assert resp.status_code == 422


def test_agendar_no_passado_retorna_422(cliente):
    cliente.post("/pacientes", json={"nome": "Maria", "data_nascimento": "1990-05-20"})

    resp = cliente.post(
        "/consultas",
        json={"paciente_id": 1, "medico": "Dr. João", "inicio": "2020-01-06T10:00:00"},
    )

    assert resp.status_code == 422
    assert "passado" in resp.json()["detail"]
