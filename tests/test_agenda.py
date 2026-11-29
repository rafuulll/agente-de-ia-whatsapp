from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.agenda import calcular_horarios_livres


DIA = date(2026, 11, 27)
FUSO = ZoneInfo("America/Sao_Paulo")
EXPEDIENTE = {"abertura": time(9), "fechamento": time(17), "passo_min": 20}


def horario_local(hora, minuto=0):
    return datetime.combine(DIA, time(hora, minuto), tzinfo=FUSO)


def test_dia_vazio_devolve_19_horarios():
    horarios = calcular_horarios_livres(DIA, 120, **EXPEDIENTE)

    assert len(horarios) == 19
    assert horarios[0] == horario_local(9)
    assert horarios[-1] == horario_local(15)
    assert all(horario.tzinfo == FUSO for horario in horarios)
    assert all(
        seguinte - atual == timedelta(minutes=20)
        for atual, seguinte in zip(horarios, horarios[1:])
    )


def test_exclui_horarios_que_sobrepoem_um_compromisso():
    compromisso = (
        datetime.combine(DIA, time(17), tzinfo=timezone.utc),
        datetime.combine(DIA, time(17, 40), tzinfo=timezone.utc),
    )
    horarios = calcular_horarios_livres(
        DIA, 120, ocupados=[compromisso], **EXPEDIENTE
    )

    assert horario_local(12) in horarios
    assert horario_local(12, 20) not in horarios
    assert horario_local(14) not in horarios
    assert horario_local(14, 20) not in horarios
    assert horario_local(14, 40) in horarios


def test_exclui_atendimentos_que_atravessam_o_almoco():
    horarios = calcular_horarios_livres(
        DIA, 120, almoco=(time(12), time(13)), **EXPEDIENTE
    )

    assert horario_local(10) in horarios
    assert horario_local(10, 20) not in horarios
    assert horario_local(12) not in horarios
    assert horario_local(13) in horarios


def test_servico_precisa_caber_ate_o_fechamento():
    horarios = calcular_horarios_livres(DIA, 120, **EXPEDIENTE)

    assert horario_local(15) in horarios
    assert horario_local(15, 20) not in horarios
    assert calcular_horarios_livres(DIA, 481, **EXPEDIENTE) == []


# --- Agenda em memória (V2) ---

import pytest

from app.agenda import AgendaEmMemoria, HorarioIndisponivel


def test_agendar_guarda_o_compromisso_no_dia():
    agenda = AgendaEmMemoria()

    agenda.agendar(horario_local(10), 60, "Design de sobrancelhas - Ana")

    assert agenda.horarios_ocupados(DIA) == [(horario_local(10), horario_local(11))]
    assert agenda.horarios_ocupados(DIA + timedelta(days=1)) == []


def test_agendar_recusa_horario_que_sobrepoe():
    agenda = AgendaEmMemoria()
    agenda.agendar(horario_local(10), 60, "primeiro")

    with pytest.raises(HorarioIndisponivel):
        agenda.agendar(horario_local(10, 30), 60, "segundo")

    assert len(agenda.compromissos) == 1


@pytest.mark.parametrize("duracao_min", [0, -1])
def test_agendar_recusa_duracao_nao_positiva_sem_gravar(duracao_min):
    agenda = AgendaEmMemoria()

    with pytest.raises(ValueError):
        agenda.agendar(horario_local(10), duracao_min, "Design de sobrancelhas")

    assert agenda.compromissos == []


def test_agendar_aceita_horario_colado_no_fim_do_outro():
    agenda = AgendaEmMemoria()
    agenda.agendar(horario_local(10), 60, "primeiro")

    agenda.agendar(horario_local(11), 60, "segundo")

    assert len(agenda.compromissos) == 2
