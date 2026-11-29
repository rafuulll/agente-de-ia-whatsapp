# Agente de IA para WhatsApp: agendamento de salão

Assistente virtual que atende as clientes de uma profissional de cílios e sobrancelhas pelo WhatsApp. Ele responde dúvidas sobre serviços, preços e regras do salão, lembra da conversa e marca horários sem conflito na agenda.

O projeto nasceu de um problema real: a profissional perde tempo respondendo as mesmas perguntas e combinando horários no meio dos atendimentos. O repositório é público e usa apenas dados fictícios. Os dados reais ficam fora do Git (veja a decisão 001 em [DECISIONS.md](DECISIONS.md)).

## Como funciona

```
Cliente (WhatsApp) → Meta Cloud API → POST /webhook (FastAPI)
                                         │
                                         ├─ busca o histórico no SQLite
                                         ├─ chama o Gemini com o prompt do salão + histórico + ferramentas
                                         │     └─ o Gemini pode chamar:
                                         │          consultar_horarios_livres(data, servico_id)
                                         │          agendar_horario(data_hora, servico_id, nome_cliente)
                                         ├─ salva a troca no SQLite
                                         └─ envia a resposta pela API da Meta
```

O ponto central de projeto: **o modelo conversa, o código decide.** O Gemini só escolhe quando chamar uma ferramenta. Quem calcula se um horário existe, cabe no expediente, não atravessa o almoço e não bate com outro compromisso é sempre código testado (`app/agenda.py` e `app/ferramentas.py`).

## Tecnologias

- Python 3.10 ou mais novo, FastAPI e Uvicorn
- WhatsApp Cloud API (Meta)
- Google Gemini (`google-genai`), com tool calling automático
- Pydantic e pydantic-settings para validar dados e configuração
- SQLite para a memória da conversa
- pytest para testar o atendimento com dados fictícios e chamadas externas simuladas

## Estrutura

```
app/
  main.py         rotas: /health, /servicos e /webhook (GET de verificação e POST de mensagens)
  agente.py       monta o prompt e chama o Gemini
  prompt.py       prompt de sistema do salão
  ferramentas.py  ferramentas de agenda que o Gemini pode chamar
  agenda.py       cálculo de horários livres e agenda em memória
  memoria.py      histórico da conversa em SQLite
  whatsapp.py     lê a mensagem da Meta e envia a resposta
  servicos.py     lê e valida os serviços (servicos.json ou o exemplo)
  informacoes.py  lê as informações do salão (endereço, regras, pagamento)
  config.py       configuração vinda do .env
tests/            um arquivo de teste por módulo
docs/             diagramas da arquitetura
DECISIONS.md      decisões técnicas e o motivo de cada uma
APRENDIZADO.md    diário do que aprendi em cada etapa
```

## Como rodar

```bash
git clone https://github.com/rafuulll/agente-de-ia-whatsapp.git
cd agente-de-ia-whatsapp
python -m venv .venv
.venv\Scripts\activate          # no Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt pytest

cp .env.example .env            # preencha META_VERIFY_TOKEN e GEMINI_API_KEY
python -m pytest
uvicorn app.main:app --reload
```

Para enviar respostas pelo WhatsApp, preencha também `META_ACCESS_TOKEN` e `META_PHONE_NUMBER_ID` no `.env`. Para receber mensagens de verdade, exponha a porta com um túnel (por exemplo, ngrok) e cadastre a URL `/webhook` no painel da Meta. Sem `servicos.json` e `informacoes.md`, o sistema usa os arquivos de exemplo.

A agenda é configurável pelo `.env`: dias de atendimento, abertura, fechamento, almoço, intervalo entre horários e quantos dias à frente a agenda abre.

## Versões

Cada versão fecha com uma tag e um PR próprio.

### V0: servidor recebendo mensagens (tag `v0`)
- FastAPI com `/health`.
- Verificação do webhook da Meta (`hub.mode`, `hub.verify_token`, `hub.challenge`), com 403 para token errado.
- Recebimento das mensagens por POST, com testes e túnel ngrok.

### V1: agente respondendo com memória (tag `v1`)
- Serviços lidos de arquivo e validados com Pydantic, com rota `/servicos`.
- Prompt de sistema do salão, com serviços, preços, duração e informações do salão.
- O modelo do Gemini é configurado no ambiente. A decisão 005 explica a escolha para o protótipo e o uso de dados fictícios na demonstração. [Decisões do projeto](DECISIONS.md)
- Resposta gerada pelo Gemini e enviada pela WhatsApp Cloud API.
- Memória da conversa em SQLite, com as últimas 10 mensagens por número.
- Mensagens salvas só depois da resposta do Gemini (decisão 007).

### V2: agenda e agendamento
- Cálculo de horários livres: expediente, menos almoço, menos compromissos, com inícios no intervalo configurado e tempo suficiente para concluir o serviço. Trata fuso horário (compromissos podem chegar em UTC).
- Agenda em memória que recusa agendamento com conflito.
- Ferramentas para o Gemini consultar horários e agendar, com validação de data passada, dia sem atendimento, limite de dias à frente e serviço inexistente.
- Prompt atualizado: o agente sabe a data de hoje, só oferece horários vindos da ferramenta e confirma tudo antes de marcar.

## Próxima versão

### V3: confiabilidade e atendimento humano
- Transferir para a profissional quando a cliente pedir ou quando o agente não souber responder, pausando o robô naquela conversa.
- Proteção contra mensagem duplicada da Meta (guardar o id de cada mensagem).
- Tratar falha no envio: não guardar no histórico uma resposta que não chegou à cliente.
- Responder a Meta na hora e processar a mensagem em segundo plano.
- Bateria de conversas de teste para medir se o agente segue as regras.

### Depois
- Trocar a agenda em memória pelo Google Agenda (conta de serviço e `freebusy`). Basta uma classe com os mesmos métodos da `AgendaEmMemoria`.
- Remarcar e cancelar pelo WhatsApp.
- Lembrete automático no dia anterior.
- Postgres no lugar do SQLite e deploy em nuvem.

## Limites conhecidos

- A agenda da V2 fica na memória do programa: os agendamentos somem ao reiniciar o servidor. É provisória até a troca pelo Google Agenda.
- Mensagens que não são texto (áudio, imagem) são ignoradas.
- O número de teste da Meta é dos EUA, e a Meta bloqueia o envio para alguns destinatários no Brasil (erro 130497).
