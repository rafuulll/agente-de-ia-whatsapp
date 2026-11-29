from datetime import datetime, time

from app import ferramentas
from app.agenda import FUSO_SALAO, AgendaEmMemoria
from app.config import settings
from app.models import Servico


# Quinta, 26/11/2026, 8h. A profissional atende de terça a sexta.
AGORA = datetime(2026, 11, 26, 8, 0, tzinfo=FUSO_SALAO)
SERVICOS = [
    Servico(id=1, nome="Design de sobrancelhas", duracao_min=60, preco=40.0),
    Servico(id=2, nome="Volume de cílios", duracao_min=120, preco=100.0),
]


def preparar(monkeypatch, agenda=None, agora=AGORA):
    monkeypatch.setattr(ferramentas, "carregar_servicos", lambda: SERVICOS)
    monkeypatch.setattr(settings, "agenda_dias", [1, 2, 3, 4])
    monkeypatch.setattr(settings, "agenda_abertura", time(9))
    monkeypatch.setattr(settings, "agenda_fechamento", time(17))
    monkeypatch.setattr(settings, "agenda_almoco_inicio", time(12))
    monkeypatch.setattr(settings, "agenda_almoco_fim", time(13))
    monkeypatch.setattr(settings, "agenda_passo_min", 60)
    monkeypatch.setattr(settings, "agenda_dias_a_frente", 30)
    agenda = agenda or AgendaEmMemoria()
    consultar, agendar = ferramentas.criar_ferramentas(
        agenda, "5515999990000", agora=lambda: agora
    )
    return agenda, consultar, agendar


def test_consultar_devolve_horarios_sem_o_almoco(monkeypatch):
    _, consultar, _ = preparar(monkeypatch)

    resposta = consultar("2026-11-27", 1)

    assert resposta["horarios_livres"] == [
        "09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00"
    ]


def test_consultar_hoje_nao_oferece_horario_que_ja_passou(monkeypatch):
    agora = datetime(2026, 11, 26, 13, 30, tzinfo=FUSO_SALAO)
    _, consultar, _ = preparar(monkeypatch, agora=agora)

    resposta = consultar("2026-11-26", 1)

    assert resposta["horarios_livres"] == ["14:00", "15:00", "16:00"]


def test_consultar_recusa_dia_sem_atendimento_e_data_passada(monkeypatch):
    _, consultar, _ = preparar(monkeypatch)

    assert "erro" in consultar("2026-11-29", 1)  # domingo
    assert "erro" in consultar("2026-11-20", 1)  # já passou
    assert "erro" in consultar("amanhã", 1)
    assert "erro" in consultar("2026-11-27", 99)


def test_agendar_marca_e_tira_o_horario_da_lista(monkeypatch):
    agenda, consultar, agendar = preparar(monkeypatch)

    resposta = agendar("2026-11-27T10:00", 1, "Ana")

    assert resposta["confirmado"] is True
    assert resposta["horario"] == "10:00"
    assert "Ana" in agenda.compromissos[0][2]
    assert "10:00" not in consultar("2026-11-27", 1)["horarios_livres"]


def test_agendar_recusa_conflito_e_sugere_outros(monkeypatch):
    _, _, agendar = preparar(monkeypatch)
    agendar("2026-11-27T10:00", 1, "Ana")

    resposta = agendar("2026-11-27T10:00", 1, "Bia")

    assert "confirmado" not in resposta
    assert "erro" in resposta
    assert "11:00" in resposta["horarios_livres"]


def test_agendar_recusa_servico_que_nao_cabe_antes_do_almoco(monkeypatch):
    _, _, agendar = preparar(monkeypatch)

    resposta = agendar("2026-11-27T11:00", 2, "Ana")  # 11h às 13h

    assert "erro" in resposta
