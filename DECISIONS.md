# Decisões do projeto

Cada decisão importante do projeto fica registrada aqui, com o motivo.

Modelo:

    ## NNN. Título curto
    Data:
    Contexto:
    Opções:
    Decisão:
    Por quê:
    Consequência:

---

## 001. Dados reais da profissional fora do repositório público
Data: 11/11/2026

Contexto: o repositório é público e os dados reais da profissional (serviços, preços, telefone, Instagram, endereço do salão) são informações de um negócio real.

Opções:
- A: commitar os dados reais.
- B: usar só dados fictícios em todo o projeto.
- C: commitar um arquivo de exemplo e manter o arquivo real fora do Git.

Decisão: opção C. O `servicos.exemplo.json` vai para o repositório e o `servicos.json` real fica no `.gitignore`.

Por quê: o projeto continua rodável por quem clonar (basta copiar o exemplo), e os dados dela não ficam expostos publicamente.

Consequência: a rota `/servicos` ainda usa uma lista fixa fictícia no `main.py`. Ler o arquivo `servicos.json` (com fallback para o exemplo) fica para a V1, com teste próprio.

---

## 002. Nome do arquivo de diário
Data: 11/11/2026

Contexto: o projeto tem o `APRENDIZADO.md` (diário do que fiz e errei) e agora o `DECISIONS.md` (decisões técnicas).

Decisão: manter os dois, cada um com uma função. `APRENDIZADO.md` conta o que aprendi no dia. `DECISIONS.md` registra escolhas e motivos.

Por quê: misturar os dois dificulta achar uma decisão depois.

Consequência: nenhuma além de lembrar de atualizar o arquivo certo.

---

## 003. Fechar a V0 sem resposta automática e sem proteção contra mensagem duplicada
Data: 12/11/2026

Contexto: a V0 é o servidor que recebe as mensagens da Meta pelo webhook (verificação por GET e recebimento por POST), com testes e túnel ngrok funcionando. O plano pedia fechar a V0 com a tag `v0` antes de começar a V1.

Opções:
- A: continuar na V0 até ela responder pela API e tratar mensagem repetida.
- B: fechar a V0 só com o recebimento e registrar o que falta.

Decisão: opção B. A V0 foi para a `main` pelo PR #1 e recebeu a tag `v0`, que está no GitHub.

Por quê: versões pequenas e fechadas deixam o histórico claro e evitam misturar assuntos num mesmo PR.

Consequência: a V0 ainda não responde pela API da Meta e não evita processar a mesma mensagem duas vezes (a Meta pode reenviar). A resposta pela API fica para as próximas versões e a proteção contra duplicata (idempotência) para a V3.

---

## 004. Serviços validados com Pydantic na leitura do arquivo
Data: 12/11/2026

Contexto: a rota `/servicos` devolvia uma lista fixa no `main.py`. Os serviços reais dela estão no `servicos.json`, que não vai para o Git (decisão 001).

Opções:
- A: validar só na saída da rota.
- B: validar cada item na leitura do arquivo e também declarar o formato da resposta da rota.

Decisão: opção B. O modelo `Servico` (`id` int, `nome` str, `duracao_min` int, `preco` float) fica em `app/models.py`. O `carregar_servicos()` em `app/servicos.py` lê o `servicos.json` (se não existir, usa o `servicos.exemplo.json`) e cria um `Servico` para cada item. A rota usa `response_model=list[Servico]`.

Por quê: se o arquivo estiver errado (campo faltando ou tipo trocado), o erro aparece na hora de ler, e não depois, quando o agente já estiver respondendo uma cliente. O `id` ficou int para não parecer igual ao nome.

Consequência: um JSON inválido derruba a leitura com `ValidationError`. Os testes usam dados falsos (`monkeypatch` na rota e `tmp_path` no leitor), então não dependem do arquivo real dela e passam em qualquer máquina. O erro ainda não diz qual arquivo falhou, o que fica no backlog. O preço está como float; se precisar de cálculo financeiro preciso, avaliar Decimal.

## 005. Gemini no protótipo de atendimento

O protótipo usa o Gemini para interpretar as mensagens e responder a partir do catálogo e do histórico da conversa. A cota gratuita permite experimentar o fluxo com dados fictícios. O nome do modelo fica em `GEMINI_MODEL` para que uma mudança de disponibilidade possa ser resolvida na configuração. Os testes simulam as chamadas externas e podem ser repetidos sem consumir cota.

Ao chamar o modelo, a aplicação envia a pergunta atual, o histórico selecionado e a instrução de sistema com o catálogo e as informações do salão. Nos serviços gratuitos, os termos do Google preveem uso das entradas e respostas para melhoria dos produtos e possível revisão humana. Para a demonstração, usamos nomes, mensagens e dados do salão fictícios. O uso com clientes reais exige rever o plano e quais dados serão enviados. [Termos da API Gemini](https://ai.google.dev/gemini-api/terms#unpaid-services)

## 006. Memória da conversa em SQLite
Data: 15/11/2026

Contexto: o Gemini não guarda nada entre uma chamada e outra. Hoje o `responder(texto)` recebe só a mensagem atual, então a cliente diz "quero cílios", depois pergunta "quanto custa?" e o modelo não sabe do que se trata. A memória precisa ficar no nosso sistema, e ela tem de sobreviver a um reinício do servidor.

Opções:
- A: guardar as mensagens numa lista na memória do programa.
- B: guardar num banco SQLite, que vive num único arquivo.
- C: usar desde já um Postgres.

Decisão: opção B. O módulo `app/memoria.py` tem três funções que recebem o caminho do arquivo do banco: `iniciar_banco` cria a tabela `mensagens` (id, numero, papel, texto), `salvar_mensagem` grava uma linha e `buscar_historico` devolve as últimas 10 mensagens de um número, da mais antiga para a mais nova. Os valores entram nos comandos com `?`, nunca montados em texto, para evitar SQL injection por mensagem de WhatsApp. O arquivo `*.db` está no `.gitignore`.

Por quê: a lista em memória (A) some quando o uvicorn reinicia e não permite consultar por número. O Postgres (C) exige instalar e manter um servidor, o que é exagero para uma profissional e poucas conversas. O SQLite não precisa de servidor, já vem no Python (`sqlite3`) e guarda tudo num arquivo. O limite de 10 mensagens evita gastar cota, deixar a resposta lenta e estourar o limite de contexto do modelo; para agendamento, as últimas mensagens bastam. A ordem da mais antiga para a mais nova existe porque o modelo lê a conversa de cima para baixo: o banco busca com `ORDER BY id DESC LIMIT ?` (as mais novas) e a função inverte a lista.

Consequência: as funções recebem o caminho do banco, então os testes usam um banco temporário (`tmp_path`) e não tocam nos dados reais. O SQLite aceita muitas leituras, mas só uma gravação por vez, o que serve para este piloto e deixa de servir com muitos acessos simultâneos; o plano prevê trocar por Postgres na V7. Falta ligar a memória ao agente e ao webhook (V1, segunda 16/11) e definir onde fica o arquivo real do banco. A proteção contra mensagem duplicada da Meta (guardar o id de cada mensagem) continua no backlog; o banco já dá o lugar para isso.

## 007. Salvar as mensagens só depois da resposta do Gemini
Data: 17/11/2026

Contexto: com a memória ligada ao webhook, cada mensagem passa por quatro passos: buscar o histórico, pedir a resposta ao Gemini, salvar as mensagens e enviar a resposta. A dúvida é em que momento gravar a mensagem da cliente.

Opções:
- A: salvar a mensagem da cliente assim que ela chega, antes de chamar o Gemini.
- B: buscar o histórico, chamar o Gemini e só então salvar as duas mensagens (cliente e agente), dentro do `try`.

Decisão: opção B. O webhook chama `buscar_historico`, depois `responder(texto, historico)`, depois `salvar_mensagem` para a cliente e `salvar_mensagem` para o agente, nessa ordem, e só então `enviar_mensagem`.

Por quê: se o Gemini falhar ou demorar, a mensagem da cliente não fica gravada sem resposta. Com a opção A, a cliente reenviaria a pergunta e o histórico mostraria duas perguntas seguidas sem nenhuma resposta do agente, o que confunde o modelo. Buscar o histórico antes de salvar também evita que a mensagem atual chegue duplicada ao Gemini, uma vez no histórico e outra como o texto novo. A cliente é gravada antes do agente porque o histórico é lido pela ordem do `id`, e a conversa real foi nessa ordem.

Consequência: se o servidor cair entre a resposta do Gemini e a gravação, aquela troca se perde. Para o piloto da agenda do salão isso é aceitável. O `iniciar_banco` roda a cada mensagem; é seguro, porque `CREATE TABLE IF NOT EXISTS` não recria nada, mas é trabalho repetido, e fica para revisar na V3 junto com a proteção contra mensagem duplicada. Os testes do webhook usam um banco temporário (`tmp_path`), e um deles prova que a segunda mensagem recebe a primeira troca no histórico.

## 008. Agendamento por tool calling, com agenda provisória em memória
Data: 29/11/2026

Contexto: a V2 precisa que o agente ofereça horários livres e marque atendimentos sem conflito. O cálculo dos horários livres já existe em `app/agenda.py`. Falta decidir como o Gemini usa esse cálculo e onde ficam os agendamentos até a integração com o Google Agenda.

Opções:
- A: colocar os horários livres dos próximos dias direto no prompt e pedir que o modelo escreva uma linha especial quando a cliente confirmar.
- B: tool calling: o Gemini recebe duas funções Python (`consultar_horarios_livres` e `agendar_horario`) e decide quando chamá-las; o SDK executa a função e devolve o resultado ao modelo.
- C: integrar o Google Agenda já na V2.

Decisão: opção B, com uma `AgendaEmMemoria` como agenda provisória. As ferramentas ficam em `app/ferramentas.py` e são criadas a cada mensagem, já presas à agenda e ao número da cliente.

Por quê: com a opção A, o prompt cresce a cada dia de agenda e o modelo pode "ler errado" um horário, além de depender de um texto especial frágil. Com a B, o modelo só escolhe o dia, o serviço e o horário, e o código valida tudo: data passada, dia sem atendimento, limite de dias à frente, serviço inexistente, expediente, almoço e conflito. Se o modelo pedir um horário ocupado, a ferramenta devolve erro e sugere os livres. A opção C exigiria conta de serviço e credenciais agora, sem mudar a lógica; a `AgendaEmMemoria` tem os mesmos dois métodos (`horarios_ocupados` e `agendar`) que a classe do Google Agenda vai ter, então a troca não mexe no resto.

Consequência: os agendamentos somem quando o servidor reinicia, o que serve para demonstração e não para uso real. Os testes cobrem as ferramentas com um relógio fixo (`agora`), sem depender da data em que rodam. O comportamento do modelo (chamar a ferramenta antes de oferecer horário, confirmar antes de agendar) depende do prompt e precisa ser medido com conversas de teste na V3.
