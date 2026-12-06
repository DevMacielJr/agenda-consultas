"""Regras de negócio da agenda.

Este arquivo NÃO depende do FastAPI: é Python puro.
Isso facilita testar as regras sem precisar subir um servidor.
"""

from collections.abc import Callable
from datetime import date, datetime, time, timedelta

from app.modelos import Consulta, ConsultaCriar, Paciente, PacienteCriar

DURACAO_CONSULTA = timedelta(minutes=30)
ABERTURA = time(8, 0)
FECHAMENTO = time(18, 0)


class ErroAgenda(Exception):
    """Erro base: qualquer regra de negócio violada."""


class NaoEncontrado(ErroAgenda):
    """Paciente ou consulta não existe."""


class RegraViolada(ErroAgenda):
    """O pedido existe, mas quebra alguma regra (ex.: horário ocupado)."""


class AgendaServico:
    """Guarda pacientes e consultas em memória e aplica as regras.

    `relogio` é uma função que devolve "agora". Em produção usamos
    datetime.now; nos testes passamos um horário fixo, para que os
    testes não dependam do dia em que são executados.
    """

    def __init__(self, relogio: Callable[[], datetime] = datetime.now):
        self._relogio = relogio
        self._pacientes: dict[int, Paciente] = {}
        self._consultas: dict[int, Consulta] = {}
        self._proximo_paciente = 1
        self._proxima_consulta = 1

    # ---------- Pacientes ----------

    def cadastrar_paciente(self, dados: PacienteCriar) -> Paciente:
        if dados.data_nascimento > self._relogio().date():
            raise RegraViolada("Data de nascimento não pode estar no futuro.")

        paciente = Paciente(id=self._proximo_paciente, **dados.model_dump())
        self._pacientes[paciente.id] = paciente
        self._proximo_paciente += 1
        return paciente

    def listar_pacientes(self) -> list[Paciente]:
        return list(self._pacientes.values())

    def buscar_paciente(self, paciente_id: int) -> Paciente:
        if paciente_id not in self._pacientes:
            raise NaoEncontrado(f"Paciente {paciente_id} não encontrado.")
        return self._pacientes[paciente_id]

    # ---------- Consultas ----------

    def agendar(self, dados: ConsultaCriar) -> Consulta:
        self.buscar_paciente(dados.paciente_id)  # garante que o paciente existe

        inicio = dados.inicio
        fim = inicio + DURACAO_CONSULTA

        if inicio <= self._relogio():
            raise RegraViolada("Não é possível agendar no passado.")
        if inicio.weekday() >= 5:  # 5 = sábado, 6 = domingo
            raise RegraViolada("Consultas apenas de segunda a sexta.")
        if inicio.time() < ABERTURA or fim.time() > FECHAMENTO or fim.date() != inicio.date():
            raise RegraViolada("Consultas apenas entre 08:00 e 18:00.")

        for c in self._consultas_ativas():
            if not _sobrepoe(inicio, fim, c.inicio, c.fim):
                continue
            if c.medico.lower() == dados.medico.lower():
                raise RegraViolada("O médico já tem consulta nesse horário.")
            if c.paciente_id == dados.paciente_id:
                raise RegraViolada("O paciente já tem consulta nesse horário.")

        consulta = Consulta(id=self._proxima_consulta, fim=fim, **dados.model_dump())
        self._consultas[consulta.id] = consulta
        self._proxima_consulta += 1
        return consulta

    def cancelar(self, consulta_id: int) -> Consulta:
        consulta = self._consultas.get(consulta_id)
        if consulta is None:
            raise NaoEncontrado(f"Consulta {consulta_id} não encontrada.")
        if consulta.cancelada:
            raise RegraViolada("Consulta já está cancelada.")
        consulta.cancelada = True
        return consulta

    def consultas_do_dia(self, dia: date) -> list[Consulta]:
        """Consultas ativas de um dia, em ordem de horário."""
        do_dia = [c for c in self._consultas_ativas() if c.inicio.date() == dia]
        return sorted(do_dia, key=lambda c: c.inicio)

    def _consultas_ativas(self) -> list[Consulta]:
        return [c for c in self._consultas.values() if not c.cancelada]


def _sobrepoe(inicio_a: datetime, fim_a: datetime, inicio_b: datetime, fim_b: datetime) -> bool:
    """Dois intervalos se sobrepõem se um começa antes do outro terminar.

    Consultas "encostadas" (uma termina 10:30 e a outra começa 10:30)
    NÃO se sobrepõem.
    """
    return inicio_a < fim_b and inicio_b < fim_a
