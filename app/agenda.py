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
