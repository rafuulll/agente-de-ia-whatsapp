from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.responses import PlainTextResponse
from app.agenda import AgendaEmMemoria
from app.agente import responder
from app.config import settings
from app.models import Servico
from app.ferramentas import criar_ferramentas
from app.servicos import carregar_servicos
from app.whatsapp import enviar_mensagem, extrair_mensagem
from app.memoria import buscar_historico, iniciar_banco, salvar_mensagem

app = FastAPI()
CAMINHO_BANCO = "memoria.db"
# Agenda provisória (V2): some ao reiniciar. Próximo passo: Google Agenda.
AGENDA = AgendaEmMemoria()

@app.get("/health")
def health():
    return {"status":"ok"}

@app.get("/servicos", response_model=list[Servico])
def servicos():
    return carregar_servicos()

@app.get("/webhook")
def webhook(
    mode:str = Query(alias="hub.mode"), 
    token:str = Query(alias="hub.verify_token"), 
    challenge:str = Query(alias="hub.challenge")):

    if(mode == "subscribe" and token == settings.meta_verify_token):
        return PlainTextResponse(challenge)
    raise HTTPException(status_code=403, detail="Sem permissão")

@app.post("/webhook")
async def receber_mensagem(request: Request):
    corpo = await request.json()

    resultado = extrair_mensagem(corpo)
    if resultado is None:
        return {"status": "ok"}

    numero, texto = resultado
    iniciar_banco(CAMINHO_BANCO)
    historico = buscar_historico(CAMINHO_BANCO, numero)
    try:
        ferramentas = criar_ferramentas(AGENDA, numero)
        resposta = responder(texto, historico, ferramentas=ferramentas)
        salvar_mensagem(CAMINHO_BANCO, numero, "cliente", texto)
        salvar_mensagem(CAMINHO_BANCO, numero, "agente", resposta)
        enviar_mensagem(numero, resposta)
    except Exception as erro:
        print("Erro ao atender a mensagem:", erro)

    return {"status": "ok"}

