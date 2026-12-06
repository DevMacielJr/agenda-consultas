"""Testes unitários das regras de negócio.

Cada teste segue o padrão AAA:
  Arrange (preparar)  ->  Act (executar)  ->  Assert (verificar)
"""

from datetime import date, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.modelos import ConsultaCriar, PacienteCriar
from app.servico import AgendaServico, NaoEncontrado, RegraViolada

# "Agora" fixo: segunda-feira, 07/12/2026, 09:00.
# Assim os testes dão o mesmo resultado em qualquer dia.
AGORA = datetime(2026, 12, 7, 9, 0)
TERCA = date(2026, 12, 8)


def em(dia: date, hora: int, minuto: int = 0) -> datetime:
    """Atalho para montar um datetime: em(TERCA, 10, 30)."""
    return datetime(dia.year, dia.month, dia.day, hora, minuto)


# ---------- Fixtures: preparação reaproveitada entre testes ----------


@pytest.fixture
def agenda() -> AgendaServico:
    return AgendaServico(relogio=lambda: AGORA)


@pytest.fixture
def paciente(agenda):
    return agenda.cadastrar_paciente(
        PacienteCriar(nome="Maria Silva", data_nascimento=date(1990, 5, 20))
    )


def consulta(paciente_id: int, inicio: datetime, medico: str = "Dr. João") -> ConsultaCriar:
    return ConsultaCriar(paciente_id=paciente_id, medico=medico, inicio=inicio)


# ---------- Pacientes ----------


def test_cadastrar_paciente_gera_ids_sequenciais(agenda):
    p1 = agenda.cadastrar_paciente(PacienteCriar(nome="Ana", data_nascimento=date(2000, 1, 1)))
    p2 = agenda.cadastrar_paciente(PacienteCriar(nome="Bruno", data_nascimento=date(2001, 2, 2)))

    assert (p1.id, p2.id) == (1, 2)
    assert agenda.listar_pacientes() == [p1, p2]


def test_nao_aceita_nascimento_no_futuro(agenda):
    amanha = AGORA.date() + timedelta(days=1)

    with pytest.raises(RegraViolada, match="futuro"):
        agenda.cadastrar_paciente(PacienteCriar(nome="Bebê", data_nascimento=amanha))


@pytest.mark.parametrize("nome", ["", "A"])
def test_nome_muito_curto_e_recusado(nome):
    with pytest.raises(ValidationError):
        PacienteCriar(nome=nome, data_nascimento=date(2000, 1, 1))


def test_buscar_paciente_inexistente(agenda):
    with pytest.raises(NaoEncontrado):
        agenda.buscar_paciente(999)


# ---------- Agendamento: caminho feliz ----------


def test_agendar_consulta_com_sucesso(agenda, paciente):
    c = agenda.agendar(consulta(paciente.id, em(TERCA, 10)))

    assert c.id == 1
    assert c.fim == em(TERCA, 10, 30)  # duração fixa de 30 min
    assert c.cancelada is False


# ---------- Agendamento: regras de horário ----------


def test_nao_agenda_para_paciente_inexistente(agenda):
    with pytest.raises(NaoEncontrado):
        agenda.agendar(consulta(999, em(TERCA, 10)))


@pytest.mark.parametrize("inicio", [AGORA, AGORA - timedelta(hours=1)])
def test_nao_agenda_no_passado(agenda, paciente, inicio):
    with pytest.raises(RegraViolada, match="passado"):
        agenda.agendar(consulta(paciente.id, inicio))


def test_nao_agenda_no_fim_de_semana(agenda, paciente):
    sabado = date(2026, 12, 12)

    with pytest.raises(RegraViolada, match="segunda a sexta"):
        agenda.agendar(consulta(paciente.id, em(sabado, 10)))


@pytest.mark.parametrize("hora, minuto", [(7, 0), (7, 59), (17, 31), (18, 0), (23, 45)])
def test_nao_agenda_fora_do_horario(agenda, paciente, hora, minuto):
    with pytest.raises(RegraViolada, match="08:00 e 18:00"):
        agenda.agendar(consulta(paciente.id, em(TERCA, hora, minuto)))


@pytest.mark.parametrize("hora, minuto", [(8, 0), (17, 30)])
def test_aceita_limites_do_horario(agenda, paciente, hora, minuto):
    """Teste de valor-limite: primeiro e último horários possíveis."""
    c = agenda.agendar(consulta(paciente.id, em(TERCA, hora, minuto)))
    assert c.inicio == em(TERCA, hora, minuto)


# ---------- Agendamento: conflitos ----------


def test_medico_nao_pode_ter_consultas_sobrepostas(agenda, paciente):
    outro = agenda.cadastrar_paciente(PacienteCriar(nome="Pedro", data_nascimento=date(1985, 3, 3)))
    agenda.agendar(consulta(paciente.id, em(TERCA, 10)))

    with pytest.raises(RegraViolada, match="médico"):
        agenda.agendar(consulta(outro.id, em(TERCA, 10, 15)))


def test_conflito_de_medico_ignora_maiusculas(agenda, paciente):
    outro = agenda.cadastrar_paciente(PacienteCriar(nome="Pedro", data_nascimento=date(1985, 3, 3)))
    agenda.agendar(consulta(paciente.id, em(TERCA, 10), medico="Dr. João"))

    with pytest.raises(RegraViolada):
        agenda.agendar(consulta(outro.id, em(TERCA, 10), medico="DR. JOÃO"))


def test_consultas_encostadas_sao_permitidas(agenda, paciente):
    """Uma termina 10:30 e a outra começa 10:30: não há conflito."""
    agenda.agendar(consulta(paciente.id, em(TERCA, 10)))
    segunda = agenda.agendar(consulta(paciente.id, em(TERCA, 10, 30)))

    assert segunda.id == 2


def test_paciente_nao_pode_estar_em_duas_consultas_ao_mesmo_tempo(agenda, paciente):
    agenda.agendar(consulta(paciente.id, em(TERCA, 10), medico="Dr. João"))

    with pytest.raises(RegraViolada, match="paciente"):
        agenda.agendar(consulta(paciente.id, em(TERCA, 10), medico="Dra. Ana"))


# ---------- Cancelamento ----------


def test_cancelar_libera_o_horario(agenda, paciente):
    c = agenda.agendar(consulta(paciente.id, em(TERCA, 10)))

    agenda.cancelar(c.id)
    nova = agenda.agendar(consulta(paciente.id, em(TERCA, 10)))

    assert nova.inicio == em(TERCA, 10)


def test_nao_cancela_duas_vezes(agenda, paciente):
    c = agenda.agendar(consulta(paciente.id, em(TERCA, 10)))
    agenda.cancelar(c.id)

    with pytest.raises(RegraViolada, match="já está cancelada"):
        agenda.cancelar(c.id)


def test_cancelar_consulta_inexistente(agenda):
    with pytest.raises(NaoEncontrado):
        agenda.cancelar(42)


# ---------- Listagem ----------


def test_consultas_do_dia_em_ordem_e_sem_canceladas(agenda, paciente):
    tarde = agenda.agendar(consulta(paciente.id, em(TERCA, 15)))
    manha = agenda.agendar(consulta(paciente.id, em(TERCA, 9)))
    cancelada = agenda.agendar(consulta(paciente.id, em(TERCA, 11)))
    agenda.cancelar(cancelada.id)

    assert agenda.consultas_do_dia(TERCA) == [manha, tarde]
    assert agenda.consultas_do_dia(date(2026, 12, 9)) == []
