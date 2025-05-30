# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging
import os

# Imports de terceiros

# Imports locais
from app.config.db import db
from app.config.requests import requests_session
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_cadastro_de_processos.CadastroProcesso import CadastroProcesso
from app.models.sistema_de_declaracoes_da_suponto.DeclaracaoSUPONTO import DeclaracaoSUPONTO
from app.utils.db_utils import set_ultima_atualizacao

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


def _obter_dados_banco():
    """Obtém os registros filtrados pelas convocações aprovadas na entrevista e que não possuem vínculo relacionado ainda."""

    return DeclaracaoSUPONTO.query\
        .join(CadastroProcesso, CadastroProcesso.id == DeclaracaoSUPONTO.processo_id)\
        .filter(DeclaracaoSUPONTO.situacao == "Inserido no bloco",
                CadastroProcesso.excluido == False)\
        .all()


def _verificar_dados(dados: list):
    """Busca o vínculo relacionado à convocação por meio da inscrição e das datas de convocação e início."""

    for declaracao in dados:

        blocos = _verificar_assinatura(declaracao)
        if blocos:
            _remover_blocos(declaracao, blocos)
            _concluir_processo(declaracao)


def _verificar_assinatura(declaracao):

    # Requisição para consultar o documento
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/consultar_documento", json={
        "IdUnidade": "22416",
        "ProtocoloDocumento": declaracao.numero_declaracao,
        "SinRetornarAssinaturas": "S",
        "SinRetornarBlocos": "S"
    })
    json_declaracao = response.json()

    # Verifica por erro
    if json_declaracao["status"] == "error" and "não encontrado" in json_declaracao["traceback"]:
        declaracao.situacao == "Conflito encontrado na conclusão do processo"
        db.session.commit()
        return False

    # Verifica se está assinado pela Tania
    for assinatura in json_declaracao["data"]["Assinaturas"]:
        if assinatura["Sigla"] == "taniacristina":
            return json_declaracao["data"]["Blocos"]

    return False


def _remover_blocos(declaracao, blocos):
    """
    Remove o documento de todos os blocos.
    """

    for bloco in blocos:
        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/retirar_documento_bloco", json={
            "IdUnidade": "22416",
            "IdBloco": bloco["IdBloco"],
            "ProtocoloDocumento": str(declaracao.numero_declaracao)
        })
        response.raise_for_status()
        json_blocos = response.json()
        logging.info(f"Declaração {declaracao.numero_declaracao} removida do bloco {bloco["IdBloco"]}.")


def _concluir_processo(declaracao, blocos):
    """
    Conclui o processo em todas as unidades em que estiver aberto.
    """

    # Consulta as unidades que o processo está aberto
    response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/consultar_procedimento", json={
        "IdUnidade": "22416",
        "ProtocoloProcedimento": declaracao.processo.numero_processo,
        "SinRetornarUnidadesProcedimentoAberto": "S"
    })
    response.raise_for_status()
    json = response.json()

    for bloco in blocos:

        response = requests_session.post(f"{os.getenv('API_BASE_URL')}/api/sei_api/retirarDocumentoBloco", json={
            "IdUnidade": "22416",
            "IdBloco": bloco["IdBloco"],
            "ProtocoloDocumento": declaracao.numero_declaracao
        })
        response.raise_for_status()
        json_blocos = response.json()
        logging.info(f"Declaração {declaracao.numero_declaracao} removida do bloco {bloco["IdBloco"]}.")


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def verificar_declaracoes():
    """
    Função para verificar a inclusão de um vínculo relacionado a uma convocação do processo seletivo.

    Returns:
        dict: Mensagem de sucesso ou erro.
    """

    logging.info("Carregando dados.")
    dados = _obter_dados_banco()

    logging.info("Corrigindo as inconsistências.")
    _verificar_dados(dados)
    set_ultima_atualizacao("SGDP_SISTEMA_DECLARACOES_SUPONTO_DECLARACOES")

    logging.info("Verificação concluída.")
    return {"message": "Verificação concluída com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
    