import os
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from google.adk.agents.llm_agent import Agent
from trello import TrelloClient
from requests.exceptions import RequestException
from trello.exceptions import ResourceUnavailable, Unauthorized

load_dotenv(Path(__file__).with_name(".env"))

FUSO = ZoneInfo("America/Sao_Paulo")
FORMATO_DATA = "%d-%m-%Y"


def get_temporal_context() -> dict:
    """Retorna a data de hoje no formato DD-MM-AAAA, no fuso de São Paulo."""
    hoje = datetime.now(FUSO).date()
    return {"data": hoje.strftime(FORMATO_DATA)}


def obter_quadro_dio():
    """Conecta ao Trello e retorna o quadro DIO, se encontrado."""
    cliente = TrelloClient(
        api_key=os.environ["TRELLO_API_KEY"],
        api_secret=os.environ["TRELLO_API_SECRET"],
        token=os.environ["TRELLO_TOKEN"],
    )

    return next(
        (quadro for quadro in cliente.list_boards() if quadro.name == "DIO"),
        None,
    )

def mensagem_erro_trello(erro: Exception) -> str:
    """Gera uma mensagem de erro sem expor credenciais."""
    if isinstance(erro, Unauthorized):
        return "O Trello recusou a autenticação. Confira a chave e o token no .env."

    if isinstance(erro, ResourceUnavailable):
        return "A API do Trello rejeitou a solicitação. Confira o acesso ao quadro."

    return "Falha na comunicação com o Trello. Confira a conexão."


def adicionar_tarefa(nome: str, descricao: str, data: str) -> dict:
    """Cria um cartão em A fazer. Informe a data no formato DD-MM-AAAA."""
    nome = nome.strip()
    data = data.strip()

    if not nome:
        return {"erro": "Informe o nome da tarefa."}

    try:
        dia = datetime.strptime(data, FORMATO_DATA).date()
    except ValueError:
        return {"erro": "Informe uma data válida no formato DD-MM-AAAA."}

    if dia.strftime(FORMATO_DATA) != data:
        return {"erro": "Use dois dígitos para o dia e o mês. Exemplo: 04-12-2026."}

    vencimento = datetime.combine(dia, time(18, 0), tzinfo=FUSO)

    try:
        quadro = obter_quadro_dio()
        if quadro is None:
            return {"erro": "Quadro DIO não encontrado."}

        lista = next(
            (lista for lista in quadro.list_lists()
             if lista.name.strip().casefold() == "a fazer"),
            None,
        )
        if lista is None:
            return {"erro": "Lista A fazer não encontrada."}

        cartao = lista.add_card(
            name=nome,
            desc=descricao,
            due=vencimento.isoformat(),
        )
    except KeyError as erro:
        return {"erro": f"Configuração ausente: confira {erro.args[0]} no .env."}
    except (ResourceUnavailable, RequestException) as erro:
        return {"erro": mensagem_erro_trello(erro)}

    return {
        "id": cartao.id,
        "nome": nome,
        "lista": lista.name,
        "data": dia.strftime(FORMATO_DATA),
    }


def listar_tarefas(status: str = "todas") -> dict:
    """Lista cartões. Aceita todas, a fazer, em andamento, concluído ou feito."""
    status = status.strip().casefold()
    nomes_das_listas = {
        "a fazer": "a fazer",
        "em andamento": "em andamento",
        "concluído": "concluído",
        "concluido": "concluído",
        "feito": "concluído",
    }

    if status != "todas" and status not in nomes_das_listas:
        return {"erro": "Use todas, a fazer, em andamento ou concluído."}

    try:
        quadro = obter_quadro_dio()
        if quadro is None:
            return {"erro": "Quadro DIO não encontrado."}

        listas = quadro.list_lists()
        if status != "todas":
            nome_da_lista = nomes_das_listas[status]
            listas = [
                lista for lista in listas
                if lista.name.strip().casefold() == nome_da_lista
            ]
            if not listas:
                return {"erro": f"Lista para o status '{status}' não encontrada."}

        tarefas = []
        for lista in listas:
            for cartao in lista.list_cards():
                data = None
                if cartao.due:
                    vencimento = datetime.fromisoformat(
                        cartao.due.replace("Z", "+00:00")
                    )
                    data = vencimento.astimezone(FUSO).strftime(FORMATO_DATA)

                tarefas.append({
                    "nome": cartao.name,
                    "descricao": cartao.desc,
                    "data": data,
                    "status": lista.name,
                })

        return {"tarefas": tarefas}
    
    except KeyError as erro:
        return {"erro": f"Configuração ausente: confira {erro.args[0]} no .env."}
    except (ResourceUnavailable, RequestException) as erro:
        return {"erro": mensagem_erro_trello(erro)}


def mudar_status_tarefa(nome: str, novo_status: str) -> dict:
    """Move um cartão pelo título. Aceita a fazer, em andamento, concluído ou feito."""
    destinos = {
        "a fazer": "a fazer",
        "em andamento": "em andamento",
        "concluído": "concluído",
        "concluido": "concluído",
        "feito": "concluído",
    }
    destino = destinos.get(novo_status.strip().casefold())
    if destino is None:
        return {"erro": "Use A fazer, Em andamento ou Concluído."}

    try:
        quadro = obter_quadro_dio()
        if quadro is None:
            return {"erro": "Quadro DIO não encontrado."}

        listas = quadro.list_lists()
        lista_destino = next(
            (lista for lista in listas if lista.name.strip().casefold() == destino),
            None,
        )
        if lista_destino is None:
            return {"erro": "Lista de destino não encontrada."}

        titulo = nome.strip().casefold()
        encontrados = [
            (cartao, lista)
            for lista in listas
            for cartao in lista.list_cards()
            if cartao.name.strip().casefold() == titulo
        ]
        if not encontrados:
            return {"erro": f"Cartão '{nome}' não encontrado."}
        if len(encontrados) > 1:
            return {"erro": "Há mais de um cartão com esse título. Renomeie um deles no Trello."}

        cartao, origem = encontrados[0]
        if origem.id != lista_destino.id:
            cartao.change_list(lista_destino.id)

        return {"id": cartao.id, "nome": cartao.name, "status": lista_destino.name}
    except KeyError as erro:
        return {"erro": f"Configuração ausente: confira {erro.args[0]} no .env."}
    except (ResourceUnavailable, RequestException) as erro:
        return {"erro": mensagem_erro_trello(erro)}


root_agent = Agent(
    model="gemini-3.5-flash-lite",
    name="root_agent",
    description="Organiza tarefas do dia no Trello.",
    instruction="""
        Na primeira resposta, use get_temporal_context e informe a data de hoje.
        Se o usuário ainda não informou nenhuma tarefa, pergunte quais são as tarefas do dia.
        Mostre todas as datas no formato DD-MM-AAAA.

        Quando o usuário pedir para registrar tarefas, chame adicionar_tarefa
        uma vez por tarefa e envie a data no formato DD-MM-AAAA.
        Se ele não informar a data, use a data retornada por get_temporal_context.
        Se ele não informar a descrição, envie uma string vazia.
        Confirme a criação apenas quando a ferramenta retornar o ID do cartão
        e inclua o nome e a data na resposta.

        Use listar_tarefas quando o usuário pedir para consultar o quadro.
        Se ele não indicar um status, liste todas as tarefas.
        Mostre o nome, o status e o vencimento de cada tarefa.

        Use mudar_status_tarefa quando o usuário informar que começou ou terminou uma tarefa.
        Confirme o nome do cartão e o status retornado pela ferramenta.

        Se uma ferramenta retornar um erro, informe o erro sem repetir a tentativa.
    """,
    tools=[
        get_temporal_context,
        adicionar_tarefa,
        listar_tarefas,
        mudar_status_tarefa,
    ],
)