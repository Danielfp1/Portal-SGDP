# Imports padrão
import os
import requests
import logging

# Imports locais
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.utils.sei_API_utils import requisicao_gerar_processo

# Imports de terceiro


def criar_processo_com_oficio(id_unidade, id_tipo_procedimento, nivel_acesso, id_hipotese_legal=None):
    """
    Cria um processo no SEI com um documento inicial.
    
    Args:
        id_unidade (int): ID da unidade onde o processo será aberto.
        id_tipo_procedimento (str): ID do tipo de procedimento no SEI.
        nivel_acesso (int): Nível de acesso do processo (0 para público, 1 para restrito, 2 para sigiloso).
        id_hipotese_legal (int): ID da hipótese legal que será associada ao processo. (ignorada para processos publicos)
        id_serie_documento (int): ID da série que define o tipo de documento no SEI.
    """

    dados = [
        {
            "Nome": "Data do Documento",
            "Conteudo": "<h1>Teste</h1><br>"
        },
        {
            "Nome": "Endereçamento-Vocativo-Destinatario",
            "Conteudo": "<h1>Teste</h1><br>"
        },
        {
            "Nome": "Endereçamento-assunto",
            "Conteudo": "<h1>Teste</h1><br>"
        },
        {
            "Nome": "Vocativo",
            "Conteudo": "<h1>Teste</h1><br>"
        },
        {
            "Nome": "Corpo do Texto",
            "Conteudo": "<h1>Teste</h1><br>"
        }
    ]
    
    try:
        # Monta o documento
        documentos = [{
            "Tipo": "G",  # Geral
            "IdSerie": 290,  # ID do ofício
            "ConteudoSecoes": dados
        }]
        
        procedimento = {
            "IdTipoProcedimento": id_tipo_procedimento,
            "NivelAcesso": nivel_acesso,
            "IdHipoteseLegal": id_hipotese_legal,
            "Observacao": "Processo aberto via API"
        }
        
        # Remove as chaves com valores None
        procedimento = {k: v for k, v in procedimento.items() if v is not None}
        
        # Faz a requisição
        resposta = requisicao_gerar_processo(
            id_unidade=id_unidade,
            procedimento=procedimento,
            documentos=documentos
        )
        
        resposta = resposta.json()
                
        if resposta.get("status") == "success":
            logging.info(f"Processo criado com sucesso!")
            return resposta
        else:
            logging.error(f"Erro ao criar processo.")
            raise Exception(resposta)

    except Exception as e:
        logging.error(f"Erro ao criar processo no SEI: {e}")
        raise