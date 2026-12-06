"""Camada da API (FastAPI).

Aqui só recebemos as requisições HTTP, chamamos o serviço e
transformamos erros de negócio em respostas HTTP (404, 422...).

Para rodar:  uvicorn app.main:app --reload
Documentação automática: http://127.0.0.1:8000/docs
"""

from datetime import date

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.modelos import Consulta, ConsultaCriar, Paciente, PacienteCriar
from app.servico import AgendaServico, NaoEncontrado, RegraViolada

app = FastAPI(title="Agenda de Consultas", version="1.0.0")
servico = AgendaServico()


@app.exception_handler(NaoEncontrado)
def tratar_nao_encontrado(request: Request, erro: NaoEncontrado):
    return JSONResponse(status_code=404, content={"detail": str(erro)})


@app.exception_handler(RegraViolada)
def tratar_regra_violada(request: Request, erro: RegraViolada):
    return JSONResponse(status_code=422, content={"detail": str(erro)})


@app.post("/pacientes", response_model=Paciente, status_code=201)
def cadastrar_paciente(dados: PacienteCriar):
    return servico.cadastrar_paciente(dados)


@app.get("/pacientes", response_model=list[Paciente])
def listar_pacientes():
    return servico.listar_pacientes()


@app.get("/pacientes/{paciente_id}", response_model=Paciente)
def buscar_paciente(paciente_id: int):
    return servico.buscar_paciente(paciente_id)


@app.post("/consultas", response_model=Consulta, status_code=201)
def agendar(dados: ConsultaCriar):
    return servico.agendar(dados)


@app.post("/consultas/{consulta_id}/cancelar", response_model=Consulta)
def cancelar(consulta_id: int):
    return servico.cancelar(consulta_id)


@app.get("/consultas", response_model=list[Consulta])
def consultas_do_dia(dia: date):
    return servico.consultas_do_dia(dia)
