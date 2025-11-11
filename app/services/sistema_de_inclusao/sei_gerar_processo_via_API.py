# Imports padrão
import os
import requests
import logging

# Imports locais
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.utils.sei_API_utils import requisicao_gerar_processo

# Imports de terceiro


def criar_processo_com_oficio(id_unidade, id_tipo_procedimento, nivel_acesso, inclusao_data, id_hipotese_legal=None):
    """
    Cria um processo no SEI com um documento inicial.
    
    Args:
        id_unidade (int): ID da unidade onde o processo será aberto.
        id_tipo_procedimento (str): ID do tipo de procedimento no SEI.
        nivel_acesso (int): Nível de acesso do processo (0 para público, 1 para restrito, 2 para sigiloso).
        id_hipotese_legal (int): ID da hipótese legal que será associada ao processo. (ignorada para processos publicos)
        id_serie_documento (int): ID da série que define o tipo de documento no SEI.
    """

    with open(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\templates-sei\Endereçamento-assunto_Oficio_Contratacao.html", "r", encoding="utf-8") as f:
        assunto = f.read()
    assunto = assunto.replace("\n", "")
    while "  " in assunto:
        assunto = assunto.replace("  ", " ")

    with open(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\templates-sei\corpoTexto_Oficio_Contratacao.html", "r", encoding="utf-8") as f:
        corpo_texto = f.read()
    corpo_texto = corpo_texto.replace("\n", "")
    while "  " in corpo_texto:
        corpo_texto = corpo_texto.replace("  ", " ")
        
    corpo_texto = corpo_texto.replace("@funcao@", inclusao_data["funcao"])
    corpo_texto = corpo_texto.replace("@unidade@", inclusao_data["unidade"])
    corpo_texto = corpo_texto.replace("@cargo@", inclusao_data["cargo"])
    corpo_texto = corpo_texto.replace("@obs@", inclusao_data["obs"])
    corpo_texto = corpo_texto.replace("@usuario@", inclusao_data["nome_usuario"])
    corpo_texto = corpo_texto.replace("@funcao_usuario@", inclusao_data["funcao_usuario"])
    corpo_texto = corpo_texto.replace("@nome_CRE@", inclusao_data["nome_CRE"])
    corpo_texto = corpo_texto.replace("@coordenador_CRE@", inclusao_data["coordenador_CRE"])
    
    dados = [
        {
            "Nome": "Endereçamento-Vocativo-Destinatario",
            "Conteudo": ""
        },
        {
            "Nome": "Endereçamento-assunto",
            "Conteudo": assunto
        },
        {
            "Nome": "Vocativo",
            "Conteudo": ""
        },
        {
            "Nome": "Corpo do Texto",
            "Conteudo": corpo_texto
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