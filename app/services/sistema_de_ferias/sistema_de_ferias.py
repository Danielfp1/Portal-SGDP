# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import traceback

# Imports locais
from app.config.requests import requests_session

# Nenhum service usa raise_for_status: nos erros 4xx/5xx a `message` da API é o que o usuário precisa ver.
# Resposta sem `status` (ex.: 401 do JWT, que traz `msg`) vira erro, para as rotas poderem ler resultado["status"].

################################################################################################################################################################################################
# Services — Processos SEI e vínculos
################################################################################################################################################################################################

def buscar_processos_sei_service():

    """
    Service responsável por buscar na API os processos SEI
    da SUFOP.
    """
    try:

        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_processos_sei",
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu à busca dos processos SEI (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao buscar processos SEI: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar os processos SEI."}

def atualizar_processos_sei_service():
    """
    Atualiza no banco de dados os processos abertos do SEI da unidade
    SEDUC/SUFOP-06630. Feito para ser acionado pelo botão "Atualizar" da
    página de Processos SEI do Sistema de Férias.

    Returns:
        dict: Mensagem de sucesso, quantidade de processos e horário da atualização.
    """

    return requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/atualizar_processos_sei").json()

def verificar_vinculos_por_cpf_service(cpf):
    """
    Consulta na API os vínculos de um servidor a partir do CPF e retorna,
    para cada vínculo, a indicação de se já existe (ou não) um processo de
    férias associado. Usado pelo modal "Criar processo" da página de Processos SEI.
    """

    try:

        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/verificar_vinculos_por_cpf",
            params={"cpf": cpf},
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu à verificação dos vínculos (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao verificar vínculos por CPF: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao verificar os vínculos do servidor."}

def vincular_processo_service(dados, usuario_id):
    """
    Service responsável por pedir à API o registro da ligação entre o processo
    recém-aberto no SEI e o vínculo do servidor, em
    SGDP_SISTEMA_FERIAS_PROCESSOS_FERIAS.

    Terceiro passo do botão "Criar" do modal "Criar processo". O endpoint é
    idempotente: reenviar o mesmo processo devolve sucesso sem duplicar a
    ligação.
    """

    try:

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/vincular_processo",
            json={**dados, "usuario_id": usuario_id},
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu à vinculação (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao vincular o processo ao servidor: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao vincular o processo ao servidor."}

################################################################################################################################################################################################
# Services — Cadastro de férias
################################################################################################################################################################################################

def buscar_dados_ferias_por_processo_service(processo):
    """
    Busca as informações do vinculo de acordo com o numero do processo
    """
    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_dados_ferias_por_processo",
            params={"processo": processo},
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu à busca dos dados do processo (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao buscar dados das férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar dados das férias."}

def buscar_parcelas_lancadas_service(cpf, vinculo, inicio_aquisitivo, fim_aquisitivo):
    """
    Consulta na API as parcelas de gozo do período aquisitivo que já estão
    lançadas no RHNet (SGDP_FERIAS). O modal de cadastro as exibe bloqueadas,
    para o usuário não cadastrar de novo uma parcela que já existe.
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

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu à busca das parcelas já lançadas (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao buscar parcelas já lançadas: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar as parcelas já lançadas."}

def validar_documento_sei_service(processo, documento):
    """
    Pergunta à API se o documento SEI existe e pertence ao processo. Usado pelo
    campo de documento das parcelas nos modais de cadastro e de edição; a API
    devolve `valido: False` com a `message` quando a regra não é atendida.
    """

    try:

        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/validar_documento_sei",
            params={"processo": processo, "documento": documento},
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu à validação do documento SEI (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao validar o documento SEI: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao validar o documento SEI."}

def cadastrar_ferias_service(dados, usuario_id):
    """
    Service responsável por encaminhar os dados
    de cadastro de férias para a API.
    """

    try:

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/cadastrar_ferias",
            json={**dados, "usuario_id": usuario_id},
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu ao cadastro (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao cadastrar férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao cadastrar férias."}

################################################################################################################################################################################################
# Services — Consulta e edição de férias
################################################################################################################################################################################################

def buscar_ferias_cadastradas_service(page=1, page_size=10, query="", ano="", status=""):
    """
    Service responsável por buscar na API as férias
    já cadastradas nos processos SEI da SUFOP.

    Args:
        page (int): página desejada, começando em 1.
        page_size (int): quantos períodos aquisitivos por página.
        query (str): busca livre por processo, servidor, CPF ou vínculo.
        ano (str): ano de início do período aquisitivo; vazio traz todos.
        status (str): status do período aquisitivo; vazio traz todos.
    """

    try:

        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_ferias_cadastradas",
            params={"page": page, "page_size": page_size, "query": query, "ano": ano, "status": status},
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu à busca das férias cadastradas (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao buscar férias cadastradas: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar as férias cadastradas."}

def editar_ferias_service(dados, usuario_id):
    """
    Service responsável por encaminhar à API a edição de um período aquisitivo
    já cadastrado, com todas as suas parcelas de gozo.

    Acionado pelo botão "Editar" da página de consulta de férias. O payload
    carrega a lista "parcelas" (cada uma com o seu id, quando já existe no
    banco) e "parcelas_removidas" com os ids que devem ser apagados.
    """

    try:

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/editar_ferias",
            json={**dados, "usuario_id": usuario_id},
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu à edição (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao editar o cadastro de férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao editar o cadastro de férias."}

def excluir_ferias_service(ferias_ids, usuario_id):
    """
    Service responsável por solicitar à API a exclusão definitiva das parcelas
    de um período aquisitivo (linhas de SGDP_SISTEMA_FERIAS_FERIAS).

    Acionado pelo botão "Excluir" da página de consulta de férias, onde cada
    linha representa o período inteiro e não uma parcela isolada.
    """

    try:

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/excluir_ferias",
            json={"ids": ferias_ids, "usuario_id": usuario_id},
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu à exclusão (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao excluir o cadastro de férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao excluir o cadastro de férias."}

################################################################################################################################################################################################
# Services — Confirmação das férias
################################################################################################################################################################################################

def confirmar_ferias_service(ferias_ids, automacoes, usuario_id):
    """
    Service responsável por pedir à API a confirmação das parcelas pendentes de
    um período: cada uma grava o JSON inicial da esteira (`automacoes`) e passa
    a "Em andamento", o que a faz aparecer na página de automações.

    Acionado pelo botão "Confirmar" da página de consulta de férias.
    """

    try:

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/confirmar_ferias",
            json={"ids": ferias_ids, "automacoes": automacoes, "usuario_id": usuario_id},
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu à confirmação (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao confirmar as férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao confirmar as férias."}

def desfazer_confirmacao_service(ferias_ids, usuario_id):
    """
    Service responsável por pedir à API que devolva para "Pendente" parcelas
    confirmadas que ainda não tiveram a concessão gerada, tirando-as da esteira.

    Acionado pelo botão "Desfazer" da página de consulta de férias.
    """

    try:

        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/desfazer_confirmacao",
            json={"ids": ferias_ids, "usuario_id": usuario_id},
        )

        data = response.json() if response.content else {}

        return data if data.get("status") else {
            "status": "error",
            "message": data.get("msg") or f"A API não respondeu ao desfazer da confirmação (erro {response.status_code}).",
        }

    except Exception as e:
        logging.error(f"Erro ao desfazer a confirmação das férias: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao desfazer a confirmação das férias."}

################################################################################################################################################################################################
# Services — Automações
################################################################################################################################################################################################

def listar_automacoes_service(ids=None):
    """
    Busca na API as solicitações de férias que ainda não concluíram a esteira de
    automações, com o campo `automacoes` de cada uma.

    Args:
        ids (list | None): quando informado, traz só essas solicitações. É o que
            a execução de uma etapa usa para reler o registro antes de agir.
    """

    try:

        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/listar_automacoes",
            params={"ids": ",".join(str(item) for item in ids)} if ids else None,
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
