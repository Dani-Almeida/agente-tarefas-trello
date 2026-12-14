# Agente de Tarefas no Trello

Agente em Python que organiza tarefas em um quadro do Trello a partir de uma
conversa. Usa Google ADK, Gemini 3.5 Flash-Lite e a biblioteca `py-trello`.

Projeto desenvolvido no desafio do bootcamp DXC da DIO, a partir do
[código-base da aula](https://github.com/digitalinnovationone/agent-carbon-footprint/tree/main/agents/agent04).

## Ferramentas

| Ferramenta | O que faz |
| --- | --- |
| `get_temporal_context` | Consulta a data atual no fuso de São Paulo para a primeira resposta. |
| `adicionar_tarefa` | Cria um cartão em **A fazer** com título, descrição e vencimento. |
| `listar_tarefas` | Lista todos os cartões ou filtra por status. |
| `mudar_status_tarefa` | Move um cartão entre **A fazer**, **Em andamento** e **Concluído**. |

## Como configurar

1. Crie um quadro chamado **DIO** no Trello com as listas **A fazer**,
   **Em andamento** e **Concluído**. O quadro pode ficar privado.
2. Registre um aplicativo no [portal do Trello](https://trello.com/apps/admin).
   Na aba **Autenticação do Trello**, gere a chave de API e guarde o segredo.
   Depois, autorize um token com permissões de leitura e escrita conforme o
   [guia do Trello](https://developer.atlassian.com/cloud/trello/guides/rest-api/authorization/).
3. Gere uma chave do Gemini no [Google AI Studio](https://aistudio.google.com/api-keys).
4. Na raiz do projeto, use o PowerShell para criar o ambiente virtual,
   instalar as dependências e copiar o modelo de configuração.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .\.env.exemplo .\agenttaskmanager\.env
```

O último comando é para a primeira configuração. Se você já tiver um
`agenttaskmanager/.env` preenchido, mantenha esse arquivo.

Preencha `GOOGLE_API_KEY`, `TRELLO_API_KEY`, `TRELLO_API_SECRET` e
`TRELLO_TOKEN` no arquivo `agenttaskmanager/.env`. Mantenha as credenciais
nesse arquivo local, que é ignorado pelo Git.

## Como executar

Na raiz do projeto, inicie a interface de testes do ADK com:

```powershell
.\.venv\Scripts\adk.exe web --port 8052
```

Acesse [o ADK Web](http://127.0.0.1:8052) e selecione `agenttaskmanager`.

## Melhoria implementada

O agente recebe, valida e exibe datas no formato **DD-MM-AAAA**. Ao criar
um cartão, converte a data para ISO 8601 com o fuso de São Paulo antes de
enviá-la ao Trello. Ao listar as tarefas, volta a exibir o vencimento no
formato brasileiro.

A conexão com o Trello e a busca pelo quadro **DIO** foram centralizadas
na função `obter_quadro_dio()`, usada pelas ferramentas de criação,
listagem e movimentação. Após a refatoração, testei a listagem, criei o
cartão **Validar conexão compartilhada** e confirmei no Trello que ele
foi movido de **A fazer** para **Em andamento**.

Os cartões criados pelo agente recebem vencimento às **18h no fuso de
São Paulo**, no dia informado. Esse é o horário padrão do projeto.

## Como testei

1. Pedi a criação da tarefa **Revisar o agente** para **15-12-2026**.
   O cartão apareceu em **A fazer**, com vencimento em **15 de dezembro**.
2. Pedi a listagem das tarefas em **A fazer**. O agente chamou
   `listar_tarefas` e exibiu o vencimento como **15-12-2026**.
3. Pedi para marcar a tarefa como feita. O agente chamou
   `mudar_status_tarefa` e confirmei no quadro que o cartão foi para
   **Concluído**, mantendo o vencimento.

Também simulei uma falha de autenticação e uma falha de conexão na
listagem. Nos dois casos, a ferramenta retornou a mensagem de erro esperada.

## Evidências

**Movimentação pelo agente no ADK Web**

![O agente chama a ferramenta mudar_status_tarefa e confirma a mudança para Em andamento](evidencias/adk-movimentacao.png)


**Resultado no quadro DIO**

![Quadro do Trello com um cartão em A fazer, um em Em andamento e um em Concluído](evidencias/trello-quadro.png)

**Listagem de tarefas no ADK Web**

![Listagem das tarefas com status e vencimentos no formato DD-MM-AAAA](evidencias/adk-listagem.png)