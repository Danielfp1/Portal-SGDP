# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import json
import time
import re
import os
import base64
import logging

# Imports de terceiros
from flask import session

# Imports locais
from app.config.requests import requests_session


def requisicao_set_authentication_token():
    
    # Requisição de login
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/login_api/autenticacao',
        json={"username": os.getenv("USUARIO_PORTAL_SGDP_DESENVOLVEDOR"),"password": os.getenv("SENHA_PORTAL_SGDP_DESENVOLVEDOR")},)
    json = response.json()
    
    # Obtém o token JWT
    token = json.get("jwt")
    requests_session.headers.update({'Authorization': f'Bearer {token}'})   
    
    # Retorna o token JWT
    return token 
    
    
def requisicao_login(usuario, senha):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/login_api/autenticacao',
        json={
            "username": usuario,
            "password": senha
        }
    )
    
    return response


def get_token():
    usuario = os.getenv("usuario_SEI")
    senha = os.getenv("senha_SEI")
    response = requisicao_login(usuario, senha)
    response.raise_for_status()

    data = response.json()
    token = data.get("jwt")

    if not token:
        raise ValueError("Token JWT não encontrado na resposta.")

    return token

def requisicao_gerar_processo(
    id_unidade,
    procedimento,
    documentos=None,
    procedimentos_relacionados=None,
    unidades_envio=None,
    sin_manter_aberto_unidade="S",
    sin_enviar_email_notificacao="N",
    data_retorno_programado=None,
    dias_retorno_programado=None,
    sin_dias_uteis_retorno_programado="N",
    id_marcador=None,
    texto_marcador=None,
    data_controle_prazo=None,
    dias_controle_prazo=None,
    sin_dias_uteis_controle_prazo="N"
):
    """
    Gera um novo procedimento (processo) no SEI.
    """
    
    payload = {k: v for k, v in {
        "IdUnidade": id_unidade,
        "Procedimento": procedimento,
        "Documentos": documentos,
        "ProcedimentosRelacionados": procedimentos_relacionados,
        "UnidadesEnvio": unidades_envio,
        "SinManterAbertoUnidade": sin_manter_aberto_unidade,
        "SinEnviarEmailNotificacao": sin_enviar_email_notificacao,
        "DataRetornoProgramado": data_retorno_programado,
        "DiasRetornoProgramado": dias_retorno_programado,
        "SinDiasUteisRetornoProgramado": sin_dias_uteis_retorno_programado,
        "IdMarcador": id_marcador,
        "TextoMarcador": texto_marcador,
        "DataControlePrazo": data_controle_prazo,
        "DiasControlePrazo": dias_controle_prazo,
        "SinDiasUteisControlePrazo": sin_dias_uteis_controle_prazo
    }.items() if v is not None and v != ""}


    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/gerar_procedimento',
        json=payload,
        headers={'Authorization': f'Bearer {get_token()}'}
    )
    return response



def requisicao_consultar_processo(idUnidade, protocoloProcedimento, SinRetornarAssuntos="N", SinRetornarInteressados="N", SinRetornarObservacoes="N", SinRetornarAndamentoGeracao="N", SinRetornarAndamentoConclusao="N", SinRetornarUltimoAndamento="N", SinRetornarUnidadesProcedimentoAberto="N", SinRetornarProcedimentosRelacionados="N", SinRetornarProcedimentosAnexados="N"):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/consultar_procedimento',
        json={
            "IdUnidade": idUnidade,
            "ProtocoloProcedimento": protocoloProcedimento,
            "SinRetornarAssuntos": SinRetornarAssuntos,
            "SinRetornarInteressados": SinRetornarInteressados,
            "SinRetornarObservacoes": SinRetornarObservacoes,
            "SinRetornarAndamentoGeracao": SinRetornarAndamentoGeracao,
            "SinRetornarAndamentoConclusao": SinRetornarAndamentoConclusao,
            "SinRetornarUltimoAndamento": SinRetornarUltimoAndamento,
            "SinRetornarUnidadesProcedimentoAberto": SinRetornarUnidadesProcedimentoAberto,
            "SinRetornarProcedimentosRelacionados": SinRetornarProcedimentosRelacionados,
            "SinRetornarProcedimentosAnexados": SinRetornarProcedimentosAnexados
        },
    )
    return response

def requisicao_concluir_processo(idUnidade, protocoloProcedimento):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/concluir_processo',
        json={
            "IdUnidade": idUnidade,
            "ProtocoloProcedimento": protocoloProcedimento
        },
    )
    return response

def requisicao_enviar_processo(idUnidade, protocoloProcedimento, unidadesDestino, SinManterAbertoUnidade="S", SinRemoverAnotacao="N", SinEnviarEmailNotificacao="N", DataRetornoProgramado=None, DiasRetornoProgramado=None, SinDiasUteisRetornoProgramado="N", SinReabrir="S"):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/enviar_processo',
        json={
            "IdUnidade": idUnidade,
            "ProtocoloProcedimento": protocoloProcedimento,
            "UnidadesDestino": unidadesDestino,
            "SinManterAbertoUnidade": SinManterAbertoUnidade,
            "SinRemoverAnotacao": SinRemoverAnotacao,
            "SinEnviarEmailNotificacao": SinEnviarEmailNotificacao,
            "DataRetornoProgramado": "",
            "DiasRetornoProgramado": "",
            "SinDiasUteisRetornoProgramado": SinDiasUteisRetornoProgramado,
            "SinReabrir": SinReabrir
        },
    )
    return response


def requisicao_reabrir_processo(idUnidade, processo):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/reabrir_processo',
        json={
            "IdUnidade": idUnidade,
            "ProtocoloProcedimento": processo
        },
    )
    return response

def requisicao_incluir_declaracao(idUnidade, processo, corpoTexto, data, rodape, descricao, nome):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/incluir_documento', 
        json={
            "IdUnidade": idUnidade,
            "Documento": {
                "IdProcedimento": processo,
                "Tipo": "G",
                "IdSerie": 457,
                "Descricao": descricao,
                "Interessados":  [
                    {"Nome": nome}
                ],
                "ConteudoSecoes": [
                    {"Nome": 'Corpo do Texto', 'Conteudo': corpoTexto},
                    {"Nome": 'Data', 'Conteudo': data},
                    {"Nome": 'Rodapé', 'Conteudo': rodape}
                ]
            }
        },
    )

def requisicao_incluir_infromacao(idUnidade, processo, corpoTexto, data, rodape, descricao, nome):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/incluir_documento', 
        json={
            "IdUnidade": idUnidade,
            "Documento": {
                "IdProcedimento": processo,
                "Tipo": "G",
                "IdSerie": 310,
                "Descricao": descricao,
                "Interessados":  [
                    {"Nome": nome}
                ],
                "ConteudoSecoes": [
                    {"Nome": 'Corpo do Texto', 'Conteudo': corpoTexto},
                    {"Nome": 'Data do documento', 'Conteudo': data},
                    {"Nome": 'Rodapé', 'Conteudo': rodape}
                ]
            }
        },
    )

    return response

def requisicao_incluir_documento_bloco(idUnidade, idBloco, protocoloDocumento, anotacao ="Documento inserido no bloco via API"):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/incluir_documento_bloco',
        json={
            "IdUnidade": idUnidade,
            "IdBloco": idBloco,
            "ProtocoloDocumento": protocoloDocumento,
            "Anotacao": anotacao
        },
    )
    return response

def requisicao_retirar_documento_bloco(idUnidade, idBloco, protocoloDocumento):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/retirar_documento_bloco',
        json={
            "IdUnidade": idUnidade,
            "IdBloco": idBloco,
            "ProtocoloDocumento": protocoloDocumento
        },
    )
    return response

def requisicao_consultar_bloco(idUnidade, idBloco, sinRetornarProtocolos="N"):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/consultar_bloco',
        json={
            "IdUnidade": idUnidade,
            "IdBloco": idBloco,
            "SinRetornarProtocolos": sinRetornarProtocolos
        },
    )
    return response

def requisicao_disponibilizar_bloco(idUnidade, idBloco):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/disponibilizar_bloco',
        json={
            "IdUnidade": idUnidade,
            "IdBloco": idBloco
        },
    )
    return response

def requisicao_cancelar_disponibilizacao_bloco(idUnidade, idBloco):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/cancelar_disponibilizacao_bloco',
        json={
            "IdUnidade": idUnidade,
            "IdBloco": idBloco
        },
    )
    return response


def requisicao_consultar_documento(idUnidade, protocoloDocumento, sinRetornarAndamentoGeracao="N", sinRetornarAssinaturas="N", sinRetornarPublicacao="N", sinRetornarCampos="N", sinRetornarBlocos="N"):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/consultar_documento',
        json={
            "IdUnidade": idUnidade,
            "ProtocoloDocumento": protocoloDocumento,
            "SinRetornarAndamentoGeracao": sinRetornarAndamentoGeracao,
            "SinRetornarAssinaturas": sinRetornarAssinaturas,
            "SinRetornarPublicacao": sinRetornarPublicacao,
            "SinRetornarCampos": sinRetornarCampos,
            "SinRetornarBlocos": sinRetornarBlocos
        },
    )
    return response


def requisicao_excluir_documento(idUnidade, protocoloDocumento):
    """
    Exclui um documento do processo: ele some da árvore. O SEI recusa a exclusão do documento que já não pode sumir,
    em geral o assinado; esse só pode ser cancelado (requisicao_cancelar_documento).
    """
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/excluir_documento',
        json={
            "IdUnidade": idUnidade,
            "ProtocoloDocumento": protocoloDocumento
        },
    )
    return response


def requisicao_cancelar_documento(idUnidade, protocoloDocumento, motivo):
    """Cancela um documento do processo: ele continua na árvore, marcado como cancelado, com o motivo informado."""
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/cancelar_documento',
        json={
            "IdUnidade": idUnidade,
            "ProtocoloDocumento": protocoloDocumento,
            "Motivo": motivo
        },
    )
    return response


def requisicao_incluir_parecer(idUnidade, processo, nome, assunto, corpoTexto, descricao="Parecer inserido via API"):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/incluir_documento', 
        json={
            "IdUnidade": idUnidade,
            "Documento": {
                "IdProcedimento": processo,
                "Tipo": "G",
                "IdSerie": 9340,
                "Descricao": descricao,
                "NivelAcesso": 1,
                "IdHipoteseLegal": 19,
                "Interessados":  [
                    {"Nome": nome}
                ],
                "ConteudoSecoes": [
                    {"Nome": 'Endereçamento-assunto', 'Conteudo': assunto},
                    {"Nome": 'Corpo do Texto', 'Conteudo': corpoTexto},
                    {"Nome": 'Data do Documento', 'Conteudo': ""}
                ]
            }
        },
    )

    return response


def requisicao_incluir_despacho(idUnidade, processo, nome, assunto, corpoTexto, assinatura, descricao="Despacho inserido via API"):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/incluir_documento', 
        json={
            "IdUnidade": idUnidade,
            "Documento": {
                "IdProcedimento": processo,
                "Tipo": "G",
                "IdSerie": 291,
                "Descricao": descricao,
                "NivelAcesso": 1,
                "IdHipoteseLegal": 19,
                "Interessados":  [
                    {"Nome": nome}
                ],
                "ConteudoSecoes": [
                    {"Nome": 'Endereçamento-assunto', 'Conteudo': assunto},
                    {"Nome": 'Corpo do Texto', 'Conteudo': corpoTexto},
                    {"Nome": 'Data do Documento', 'Conteudo': ""},
                    {"Nome": 'Nome e cargo/função do servidor', 'Conteudo': assinatura}
                ]
            }
        },
    )

    return response


def requisicao_incluir_calculo_media_carga_horaria(processo, corpoTexto):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/incluir_documento', 
        json={
            "IdUnidade": 6631,
            "Documento": {
                "IdProcedimento": processo,
                "Tipo": "G",
                "IdSerie": 5840,
                "Descricao": "Cálculo inserido via API",
                "NivelAcesso": 1,
                "IdHipoteseLegal": 19,
                "ConteudoSecoes": [
                    {"Nome": 'Corpo do Texto', 'Conteudo': corpoTexto},
                    {"Nome": 'Data do documento', 'Conteudo': ""},
                    {"Nome": 'Rodapé', 'Conteudo': ""}
                ]
            }
        },
    )

    return response


def requisicao_incluir_documento_generico_sei(IdUnidade, 
                                              IdProcedimento, 
                                              IdSerie, 
                                              ConteudoSecoes=[
                                                {"Nome": 'Corpo do Texto', 'Conteudo': ""},
                                                {"Nome": 'Data do documento', 'Conteudo': ""},
                                                {"Nome": 'Rodapé', 'Conteudo': ""}],
                                              NivelAcesso=1, 
                                              IdHipoteseLegal=19):
    """Requisição para incluir um documento genérico no SEI.

    Args:
        IdUnidade (_type_): Código SEI da unidade onde o documento será incluído.
        IdProcedimento (_type_): Número do processo onde o documento será incluído.
        IdSerie (_type_): Código do tipo de documento.
        NivelAcesso (int, optional): Nível de acesso do documento. Defaults to 1.
        IdHipoteseLegal (int, optional): Código da hipótese legal de documentos privados. Defaults to 19.
        ConteudoSecoes (list, optional): Seções de conteúdo do documento. Defaults to [ {"Nome": 'Corpo do Texto', 'Conteudo': ""}, {"Nome": 'Data do documento', 'Conteudo': ""}, {"Nome": 'Rodapé', 'Conteudo': ""}].

    Returns:
        response: Resposta da requisição.
    """
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/incluir_documento', 
        json={
            "IdUnidade": IdUnidade,
            "Documento": {
                "IdProcedimento": IdProcedimento,
                "Tipo": "G",
                "IdSerie": IdSerie,
                "Descricao": "Documento inserido via API",
                "NivelAcesso": NivelAcesso,
                "IdHipoteseLegal": IdHipoteseLegal,
                "ConteudoSecoes": ConteudoSecoes
            }
        },
    )

    return response


def requisicao_incluir_termo_de_efetivo_exercicio_professor(idUnidade, processo, nome, corpoTexto, descricao="Termo inserido via API"):
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/incluir_documento', 
        json={
            "IdUnidade": idUnidade,
            "Documento": {
                "IdProcedimento": processo,
                "Tipo": "G",
                "IdSerie": 13979,
                "Descricao": descricao,
                "Interessados":  [
                    {"Nome": nome}
                ],
                "ConteudoSecoes": [
                    {"Nome": 'Corpo do Texto', 'Conteudo': corpoTexto}
                ]
            }
        },
    )

    return response


def requisicao_incluir_anexo(idUnidade, tipo, idProcedimento, idSerie, nomeArquivo, nomeArvore, caminhoArquivo, base64_string = False):
    
    if not base64_string:
        if not os.path.exists(caminhoArquivo):
            raise Exception(f"Arquivo não encontrado: {caminhoArquivo}")

        # Monta a string em base 64 a partir do arquivo 
        with open(caminhoArquivo, "rb") as f:
            file_content = f.read()
        base64_string = base64.b64encode(file_content).decode("utf-8")

    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/incluir_documento', 
        json={
            "IdUnidade": idUnidade,
            "Documento": {
                "Tipo": tipo,
                "IdProcedimento": idProcedimento,
                "IdSerie": idSerie,
                "NomeArvore": nomeArvore,
                "Data": datetime.now().strftime("%d/%m/%Y"),
                "Descricao": "Documento inserido via API",
                "NivelAcesso": 1,
                "IdHipoteseLegal": 19,
                "Remetente": {"Nome": "PSGDP"},
                "NomeArquivo": nomeArquivo,
                "Conteudo": base64_string
            }
        },
    )

    return response


def requisicao_incluir_portaria_progressao_horizontal(idUnidade, processo, corpoTexto, descricao, numero_portaria):
    
    response = requests_session.post(
        f'{os.getenv("API_BASE_URL")}/api/sei_api/incluir_documento', 
        json={
            "IdUnidade": idUnidade,
            "Documento": {
                "IdProcedimento": processo,
                "Tipo": "G",
                "IdSerie": 3,
                "Numero":  f'{numero_portaria}',
                "NomeArvore": " - SEDUC",
                "Descricao": descricao,
                "ConteudoSecoes": [
                    {
                        "Nome": "Preâmbulo",
                        "Conteudo": ""
                    },
                    {
                        "Nome": "ementa",
                        "Conteudo": ""
                    },
                    {
                        "Nome": "Nome do titular",
                        "Conteudo": ""
                    },
                    {
                        "Nome": "Corpo do Texto",
                        "Conteudo": corpoTexto
                    }
                ]
            }
        },
    )

    return response


def requisicao_atribuir_processo(idUnidade, processo, idUsuario):
    """
    Atribui um processo a um usuário específico.
    Args:
        idUnidade (int): ID da unidade onde o processo está localizado.
        processo (str): Protocolo do processo a ser atribuído.
        idUsuario (int): ID do usuário ao qual o processo será atribuído.
    Returns:
        dict: Resposta da API com o resultado da atribuição.
    """
    
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sei_api/atribuir_processo', json={
            "IdUnidade": idUnidade,
            "ProtocoloProcedimento": processo,
            "IdUsuario": idUsuario},)
    json = response.json()
    return json


def requisicao_listar_processos_unidade(idUnidade):
    """
    Lista os processos de uma unidade específica.
    Args:
        idUnidade (int): ID da unidade onde o processo está localizado.
    Returns:
        dict: Resposta da API com o resultado da atribuição.
    """
    
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sei_api/listar_processos', json={
            "IdUnidade": idUnidade,
            "DataFinal": datetime.now().strftime("%d/%m/%Y")},)
    json = response.json()
    return json


def requisicao_listar_documentos_processo(idUnidade, processo):
    """
    Lista os documentos de um processo específico.
    Args:
        idUnidade (int): ID da unidade onde o processo está localizado.
        processo (str): Protocolo do processo a ser atribuído.
    Returns:
        dict: Resposta da API com o resultado da atribuição.
    """
    
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sei_api/listar_documentos', json={
            "IdUnidade": idUnidade,
            "ProtocoloFormatado": processo,
    })
    json = response.json()
    return json

def requisicao_enviar_email(idUnidade, processo, remetente, destinatario, assunto, mensagem):
    """
    Encaminha um email usando o servidor do sei.
    Args:
        idUnidade (int): ID da unidade onde o processo está localizado.
        processo (str): Protocolo do processo a ser atribuído.
        remetente (str): Email que está fazendo o encaminhamento e será usado para uma possivel resposta do destinatário.
        destinatario (str): Email que será destinado a mensagem.
        assunto (str): Assunto que será usado no email.
        mensagem (str): Corpo da mensagem que será enviado.
    Returns:
        dict: Resposta da API com o resultado da atribuição.
    """
    
    response = requests_session.post(f'{os.getenv('API_BASE_URL')}/api/sei_api/enviar_email', json={
            "IdUnidade": str(idUnidade),
            "ProtocoloProcedimento": processo,
            "De": remetente,
            "Para": destinatario,
            "Assunto": assunto,
            "Mensagem": mensagem,
            "NivelAcesso": 0
    })

    json = response.json()
    return json


def docs_assinados_bloco01_encaminhar_bloco02(unidade_origem: int, unidade_destino: int, bloco_origem: int, bloco_destino: int, anotacao: str = "Incluído via Portal-SGDP", generator: bool = False):
    try:
        idUnidade01 = int(unidade_origem)
        idUnidade02 = int(unidade_destino)
        idBloco01 = int(bloco_origem)
        idBloco02 = int(bloco_destino)
        lista_erros_incluir = set()
        lista_erros_retirar = set()
        lista_docs_incluidos = set()
        lista_docs_retirados = set()

        response = requisicao_consultar_bloco(idUnidade=idUnidade01, idBloco=idBloco01, sinRetornarProtocolos="S")
        response = response.json()
        if response.get("status") != "success":
            logging.error("Não foi possível consultar o bloco requisitado. Bloco requisitado: %s", idBloco01)
            raise ConnectionError(f"Não foi possível consultar o bloco requisitado. Bloco requisitado: {idBloco01}")
        request_data = response.get("data")
        lista_documentos = [documento for documento in request_data.get("Protocolos") if documento.get("Assinaturas")]

        for documento in lista_documentos:
            if generator: yield documento.get("ProtocoloFormatado")
            tentativa = 0
            incluido = False
            retirado = False
            while tentativa < 5:
                try:
                    if not incluido:
                        response = requisicao_incluir_documento_bloco(idUnidade=idUnidade02, idBloco=idBloco02, protocoloDocumento=documento.get("ProtocoloFormatado"), anotacao="Incluído via Portal-SGDP.")
                        response = response.json()
                        if response.get("status") != "success":
                            logging.error("Não foi possível consultar o bloco requisitado. Bloco requisitado: %s", idBloco01)
                            lista_erros_incluir.add(documento.get("ProtocoloFormatado"))
                            raise ConnectionError("Não foi possível incluir o documento do bloco requisitado.")
                        else:
                            incluido = True
                            lista_docs_incluidos.add(documento.get("ProtocoloFormatado"))
            
                except Exception as e:
                    logging.error("Service error: docs_assinados_bloco01_encaminhar_bloco02. Erro: %s", e)
                    tentativa = tentativa + 1
                    if tentativa >= 5:
                        tentativa = 5
                    time.sleep(1)
                else:
                    try:
                        if not retirado:
                            response = requisicao_retirar_documento_bloco(idUnidade=idUnidade01, idBloco=idBloco01, protocoloDocumento=documento.get("ProtocoloFormatado"))
                            response = response.json()
                            if response.get("status") != "success":
                                logging.error("Não foi possível retirar o documento do bloco requisitado. Documento requisitado: %s", documento.get("ProtocoloFormatado"))
                                raise ConnectionError("Não foi possível retirar o documento do bloco requisitado.")
                            else:
                                retirado = True
                                lista_docs_retirados.add(documento.get("ProtocoloFormatado"))

                    except Exception as e:
                        logging.error("Service error: docs_assinados_bloco01_encaminhar_bloco02. Erro: %s", e)
                        lista_erros_retirar.add(documento.get("ProtocoloFormatado"))
                    tentativa = 5
            if generator: yield True

    except Exception as e:
        logging.error("Service error: docs_assinados_bloco01_encaminhar_bloco02. Erro: %s", e)
        return (False, lista_docs_incluidos, lista_docs_retirados)
    else:
        return (True, lista_erros_incluir, lista_erros_retirar)
