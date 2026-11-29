from collections.abc import Iterable
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo


FUSO_SALAO = ZoneInfo("America/Sao_Paulo")


def _hora_local_em_utc(dia: date, hora: time) -> datetime:
    return datetime.combine(dia, hora, tzinfo=FUSO_SALAO).astimezone(timezone.utc)


def calcular_horarios_livres(
    dia: date,
    duracao_min: int,
    *,
    abertura: time,
    fechamento: time,
    passo_min: int,
    ocupados: Iterable[tuple[datetime, datetime]] = (),
    almoco: tuple[time, time] | None = None,
) -> list[datetime]:
    """Devolve inícios livres em ordem, no fuso do salão.

    Expediente e almoço são horas locais do mesmo dia. Compromissos são
    pares (início, fim) com fuso, inclusive quando vêm em UTC.
    """
    if duracao_min <= 0 or passo_min <= 0:
        raise ValueError("A duração e o passo devem ser positivos.")

    inicio_expediente = _hora_local_em_utc(dia, abertura)
    fim_expediente = _hora_local_em_utc(dia, fechamento)
    if inicio_expediente >= fim_expediente:
        raise ValueError("A abertura deve vir antes do fechamento no mesmo dia.")

    bloqueios = []
    for inicio, fim in ocupados:
        if inicio.utcoffset() is None or fim.utcoffset() is None:
            raise ValueError("Os compromissos devem ter fuso horário.")
        inicio = inicio.astimezone(timezone.utc)
        fim = fim.astimezone(timezone.utc)
        if inicio >= fim:
            raise ValueError("O início do compromisso deve vir antes do fim.")
        bloqueios.append((inicio, fim))

    if almoco is not None:
        inicio_almoco = _hora_local_em_utc(dia, almoco[0])
        fim_almoco = _hora_local_em_utc(dia, almoco[1])
        if inicio_almoco >= fim_almoco:
            raise ValueError("O início do almoço deve vir antes do fim.")
        bloqueios.append((inicio_almoco, fim_almoco))

    duracao = timedelta(minutes=duracao_min)
    passo = timedelta(minutes=passo_min)
    horarios = []
    candidato = inicio_expediente

    while candidato <= fim_expediente - duracao:
        fim_candidato = candidato + duracao
        sobrepoe = any(
            candidato < fim and inicio < fim_candidato
            for inicio, fim in bloqueios
        )
        if not sobrepoe:
            horarios.append(candidato.astimezone(FUSO_SALAO))

        candidato += passo

    return horarios


class HorarioIndisponivel(Exception):
    """O horário pedido bate com um compromisso que já existe."""


class AgendaEmMemoria:
    """Agenda provisória da V2: guarda os compromissos na memória do programa.

    Tudo some quando o servidor reinicia. A troca pelo Google Agenda real
    só precisa de uma classe com os mesmos dois métodos.
    """

    def __init__(self, ocupados: Iterable[tuple[datetime, datetime]] = ()):
        self.compromissos: list[tuple[datetime, datetime, str]] = [
            (inicio, fim, "ocupado") for inicio, fim in ocupados
        ]

    def horarios_ocupados(self, dia: date) -> list[tuple[datetime, datetime]]:
        inicio_dia = _hora_local_em_utc(dia, time(0))
        fim_dia = inicio_dia + timedelta(days=1)
        return [
            (inicio, fim)
            for inicio, fim, _ in self.compromissos
            if inicio < fim_dia and inicio_dia < fim
        ]

    def agendar(self, inicio: datetime, duracao_min: int, descricao: str) -> tuple[datetime, datetime]:
        if inicio.utcoffset() is None:
            raise ValueError("O horário do agendamento deve ter fuso horário.")
        if duracao_min <= 0:
            raise ValueError("A duração do agendamento deve ser positiva.")
        fim = inicio + timedelta(minutes=duracao_min)
        for inicio_ocupado, fim_ocupado, _ in self.compromissos:
            if inicio < fim_ocupado and inicio_ocupado < fim:
                raise HorarioIndisponivel("Esse horário já está ocupado.")
        self.compromissos.append((inicio, fim, descricao))
        return inicio, fim
