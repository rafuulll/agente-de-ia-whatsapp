from datetime import date, datetime

from google import genai
from google.genai import types

from app.agenda import FUSO_SALAO
from app.config import settings
from app.informacoes import carregar_informacoes
from app.servicos import carregar_servicos
from app.prompt import PROMPT_SISTEMA

DIAS_DA_SEMANA = [
    "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
    "sexta-feira", "sábado", "domingo",
]


def montar_prompt(hoje: date | None = None) -> str:
    if hoje is None:
        hoje = datetime.now(FUSO_SALAO).date()
    linhas = []
    for servico in carregar_servicos():
        preco = f"{servico.preco:.2f}".replace(".", ",")
        linhas.append(
            f"- {servico.nome}: R$ {preco}, {servico.duracao_min} min (id {servico.id})"
        )
    return PROMPT_SISTEMA.format(
        nome_salao=settings.salao_nome,
        nome_profissional=settings.profissional_nome,
        hoje=f"{DIAS_DA_SEMANA[hoje.weekday()]}, {hoje.strftime('%d/%m/%Y')} ({hoje.isoformat()})",
        servicos="\n".join(linhas),
        informacoes=carregar_informacoes(),
    )

def montar_conteudos(historico: list, texto: str) -> list:
    traducao = {"cliente": "user", "agente": "model"}
    conteudos = []
    for papel, mensagem in historico:
        conteudos.append({"role": traducao[papel], "parts": [{"text": mensagem}]})
    conteudos.append({"role": "user", "parts": [{"text": texto}]})
    return conteudos

def responder(texto_da_cliente: str, historico=None, ferramentas=None) -> str:
    if historico is None:
        historico = []
    # Com funções Python em tools, o SDK do Gemini faz o tool calling sozinho:
    # chama a função que o modelo pediu, devolve o resultado e espera o texto final.
    cliente = genai.Client(api_key=settings.gemini_api_key)
    resposta = cliente.models.generate_content(
        model=settings.gemini_model,
        contents=montar_conteudos(historico, texto_da_cliente),
        config=types.GenerateContentConfig(
            system_instruction=montar_prompt(),
            tools=ferramentas or None,
        ),
    )
    return resposta.text
