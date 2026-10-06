# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import traceback

# Imports locais
from app.config.requests import requests_session

# Nenhum service usa raise_for_status: nos erros 4xx/5xx a `message` da API é o que o usuário precisa ver,
# e a resposta dela vai inteira para a rota, que a devolve para a tela.

################################################################################################################################################################################################
# Services — Processos SEI e vínculos
################################################################################################################################################################################################

def buscar_processos_sei_service(page=1, page_size=10, query="", atribuicao=""):
    """
    Busca na API os processos SEI da SUFOP. A busca livre (processo, servidor, CPF ou vínculo), o filtro
    de atribuição e a paginação são todos resolvidos pela API.
    """

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_processos_sei",
            params={"page": page, "page_size": page_size, "query": query, "atribuicao": atribuicao},
        )

        return response.json()

    except Exception as e:
        logging.error(f"Erro ao buscar processos SEI: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar os processos SEI."}

def verificar_vinculos_por_cpf_service(cpf):
    """
    Consulta na API os vínculos do servidor pelo CPF, com a indicação de quais já têm processo de férias.
    Usado pelos modais "Criar processo" e de cadastro da página de Processos SEI.
    """

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/verificar_vinculos_por_cpf",
            params={"cpf": cpf},
        )

        return response.json()

    except Exception as e:
        logging.error(f"Erro ao verificar vínculos por CPF: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao verificar os vínculos do servidor."}

def vincular_processo_service(dados, usuario_id):
    """
    Pede à API o registro da ligação entre o processo recém-aberto no SEI e o vínculo do servidor.
    Terceiro passo do botão "Criar" do modal "Criar processo"; reenviar o mesmo processo devolve sucesso.
    """

    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/vincular_processo",
            json={**dados, "usuario_id": usuario_id},
        )

        return response.json()

    except Exception as e:
        logging.error(f"Erro ao vincular o processo ao servidor: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao vincular o processo ao servidor."}

################################################################################################################################################################################################
# Services — Cadastro de férias
################################################################################################################################################################################################

def buscar_dados_ferias_por_processo_service(processo):
    """Busca na API o servidor e os períodos aquisitivos do vínculo ligado ao processo."""

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_dados_ferias_por_processo",
            params={"processo": processo},
        )

        return response.json()

    except Exception as e:
        logging.error(f"Erro ao buscar dados das férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar dados das férias."}

def buscar_parcelas_lancadas_service(cpf, vinculo, inicio_aquisitivo, fim_aquisitivo):
    """
    Consulta na API as parcelas de gozo do período aquisitivo já lançadas no RHNet (SGDP_FERIAS).
    O modal de cadastro as exibe bloqueadas, para não cadastrar de novo uma parcela que já existe.
    """

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_parcelas_lancadas",
            params={
                "cpf": cpf,
                "vinculo": vinculo,
                "inicio_aquisitivo": inicio_aquisitivo,
                "fim_aquisitivo": fim_aquisitivo,
            },
        )

        return response.json()

    except Exception as e:
        logging.error(f"Erro ao buscar parcelas já lançadas: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar as parcelas já lançadas."}

def cadastrar_ferias_service(dados, usuario_id):
    """Encaminha para a API o cadastro de um período aquisitivo com as suas parcelas de gozo."""

    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/cadastrar_ferias",
            json={**dados, "usuario_id": usuario_id},
        )

        return response.json()

    except Exception as e:
        logging.error(f"Erro ao cadastrar férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao cadastrar férias."}

################################################################################################################################################################################################
# Services — Consulta e edição de férias
################################################################################################################################################################################################

def buscar_ferias_cadastradas_service(page=1, page_size=10, query="", ano="", status=""):
    """
    Busca na API as férias já cadastradas nos processos SEI da SUFOP. A busca livre (processo, servidor,
    CPF ou vínculo), os filtros de ano e de status e a paginação são todos resolvidos pela API.
    """

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_ferias_cadastradas",
            params={"page": page, "page_size": page_size, "query": query, "ano": ano, "status": status},
        )

        return response.json()

    except Exception as e:
        logging.error(f"Erro ao buscar férias cadastradas: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar as férias cadastradas."}

def editar_ferias_service(dados, usuario_id):
    """
    Encaminha à API a edição de um período aquisitivo já cadastrado, com todas as suas parcelas de gozo.
    O payload traz o "id" da parcela de referência, o período aquisitivo, a observação e "parcelas" (cada
    uma com o seu id, quando já existe no banco): a editada no cartão ou a nova, e as demais como estão.
    Com "simular" no payload, a API só confere e devolve as parcelas afetadas, sem gravar.
    """

    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/editar_ferias",
            json={**dados, "usuario_id": usuario_id},
        )

        return response.json()

    except Exception as e:
        logging.error(f"Erro ao editar o cadastro de férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao editar o cadastro de férias."}

def excluir_ferias_service(ferias_ids, usuario_id, simular=False):
    """
    Pede à API a exclusão das parcelas de gozo informadas, acionada pelo botão "Excluir" de cada parcela
    na página de consulta de férias. A API marca as linhas como "Excluído" e renumera as que sobram. Com
    `simular`, a API só confere e devolve as parcelas afetadas, sem gravar.
    """

    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/excluir_ferias",
            json={"ids": ferias_ids, "usuario_id": usuario_id, "simular": simular},
        )

        return response.json()

    except Exception as e:
        logging.error(f"Erro ao excluir o cadastro de férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao excluir o cadastro de férias."}

################################################################################################################################################################################################
# Services — Automações
################################################################################################################################################################################################

def listar_automacoes_service(ids=None, referencia=""):
    """
    Busca na API as solicitações de férias que ainda não concluíram a esteira de
    automações, com o campo `automacoes` de cada uma.

    Args:
        ids (list | None): quando informado, traz só essas solicitações. É o que
            a execução de uma etapa usa para reler o registro antes de agir.
        referencia (str): folha do lançamento ("10/2026") escolhida no filtro da página.
    """

    try:

        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/listar_automacoes",
            params={"ids": ",".join(str(item) for item in ids or []), "referencia": referencia},
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu à busca das automações (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao listar as automações de férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar as automações de férias."}

def salvar_automacao_service(solicitacao_id, status_esperado, automacoes, usuario_id):
    """
    Grava na API o campo `automacoes` de uma solicitação.

    `status_esperado` é o status que o registro tinha quando a etapa começou: a
    API recusa a gravação se ele já tiver mudado, para que dois usuários não
    executem a mesma etapa em duplicidade.
    """

    try:

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/salvar_automacao",
            json={
                "id": solicitacao_id,
                "status_esperado": status_esperado,
                "automacoes": automacoes,
                "usuario_id": usuario_id,
            },
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu à gravação da automação (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao salvar a automação de férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao salvar o resultado da automação."}
