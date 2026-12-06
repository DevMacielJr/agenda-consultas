"""Modelos de dados (o formato do que entra e sai da API).

Usamos Pydantic: ele valida os dados automaticamente.
Ex.: se alguém mandar um nome vazio, o Pydantic já recusa.
"""

from datetime import date, datetime

from pydantic import BaseModel, Field


class PacienteCriar(BaseModel):
    """Dados necessários para cadastrar um paciente."""

    nome: str = Field(min_length=2, max_length=100)
    data_nascimento: date


class Paciente(PacienteCriar):
    """Paciente já cadastrado (ganha um id)."""

    id: int


class ConsultaCriar(BaseModel):
    """Dados necessários para agendar uma consulta."""

    paciente_id: int
    medico: str = Field(min_length=2, max_length=100)
    inicio: datetime


class Consulta(ConsultaCriar):
    """Consulta já agendada."""

    id: int
    fim: datetime
    cancelada: bool = False
