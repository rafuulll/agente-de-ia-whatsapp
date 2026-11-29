"""Ferramentas que o Gemini pode chamar durante a conversa (tool calling).

Cada conversa recebe as suas próprias ferramentas, já presas à agenda e ao
número da cliente. O Gemini só escolhe quando chamar e com quais valores;
quem decide se o horário existe e está livre é sempre o código.
"""

from collections.abc import Callable
from datetime import date, datetime, timedelta

from app.agenda import (
    FUSO_SALAO,
    HorarioIndisponivel,
    calcular_horarios_livres,
)
from app.config import settings
from app.servicos import carregar_servicos


def _agora() -> datetime:
    return datetime.now(FUSO_SALAO)


def _buscar_servico(servico_id: int):
    for servico in carregar_servicos():
        if servico.id == servico_id:
            return servico
    return None


def _validar_dia(dia: date, agora: datetime) -> str | None:
    hoje = agora.date()
    if dia < hoje:
        return "Essa data já passou."
    if dia > hoje + timedelta(days=settings.agenda_dias_a_frente):
        return f"A agenda só abre até {settings.agenda_dias_a_frente} dias à frente."
    if dia.weekday() not in settings.agenda_dias:
        return "A profissional não atende nesse dia da semana."
    return None


def _livres(agenda, dia: date, duracao_min: int, agora: datetime) -> list[datetime]:
    almoco = None
    if settings.agenda_almoco_inicio and settings.agenda_almoco_fim:
        almoco = (settings.agenda_almoco_inicio, settings.agenda_almoco_fim)
    horarios = calcular_horarios_livres(
        dia,
        duracao_min,
        abertura=settings.agenda_abertura,
        fechamento=settings.agenda_fechamento,
        passo_min=settings.agenda_passo_min,
        ocupados=agenda.horarios_ocupados(dia),
        almoco=almoco,
    )
    return [horario for horario in horarios if horario > agora]


def criar_ferramentas(agenda, numero: str, agora: Callable[[], datetime] = _agora) -> list:
    def consultar_horarios_livres(data: str, servico_id: int) -> dict:
        """Consulta os horários livres de um dia para um serviço do salão.

        Use sempre antes de oferecer horários à cliente.

        Args:
            data: o dia desejado, no formato AAAA-MM-DD.
            servico_id: o id do serviço, conforme a lista de serviços.
        """
        servico = _buscar_servico(servico_id)
        if servico is None:
            return {"erro": "Serviço não encontrado."}
        try:
            dia = date.fromisoformat(data)
        except ValueError:
            return {"erro": "Data inválida. Use o formato AAAA-MM-DD."}

        momento = agora()
        problema = _validar_dia(dia, momento)
        if problema:
            return {"erro": problema}

        horarios = _livres(agenda, dia, servico.duracao_min, momento)
        return {
            "servico": servico.nome,
            "data": dia.isoformat(),
            "horarios_livres": [horario.strftime("%H:%M") for horario in horarios],
        }

    def agendar_horario(data_hora: str, servico_id: int, nome_cliente: str) -> dict:
        """Marca um horário na agenda da profissional.

        Só chame depois que a cliente confirmar o serviço, o dia, o horário e o nome.

        Args:
            data_hora: início do atendimento, no formato AAAA-MM-DDTHH:MM.
            servico_id: o id do serviço, conforme a lista de serviços.
            nome_cliente: o nome da cliente.
        """
        servico = _buscar_servico(servico_id)
        if servico is None:
            return {"erro": "Serviço não encontrado."}
        try:
            inicio = datetime.fromisoformat(data_hora)
        except ValueError:
            return {"erro": "Data e hora inválidas. Use o formato AAAA-MM-DDTHH:MM."}
        if inicio.tzinfo is None:
            inicio = inicio.replace(tzinfo=FUSO_SALAO)
        inicio = inicio.astimezone(FUSO_SALAO)

        momento = agora()
        problema = _validar_dia(inicio.date(), momento)
        if problema:
            return {"erro": problema}

        livres = _livres(agenda, inicio.date(), servico.duracao_min, momento)
        if inicio not in livres:
            return {
                "erro": "Esse horário não está disponível.",
                "horarios_livres": [horario.strftime("%H:%M") for horario in livres],
            }

        descricao = f"{servico.nome} - {nome_cliente} ({numero})"
        try:
            agenda.agendar(inicio, servico.duracao_min, descricao)
        except HorarioIndisponivel:
            return {"erro": "Esse horário acabou de ser ocupado."}

        return {
            "confirmado": True,
            "servico": servico.nome,
            "data": inicio.strftime("%d/%m/%Y"),
            "horario": inicio.strftime("%H:%M"),
            "duracao_min": servico.duracao_min,
        }

    return [consultar_horarios_livres, agendar_horario]
