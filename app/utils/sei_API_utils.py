# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import json
import time
import re

# Imports de terceiros
import os
import requests

# Imports locais


def requisicao_login(usuario, senha):
    response = requests.post(
        'https://sgdp.dev.educacao.go.gov.br/api/login_api/autenticacao',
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


def requisicao_consultar_processo(idUnidade, protocoloProcedimento, SinRetornarAssuntos="N", SinRetornarInteressados="N", SinRetornarObservacoes="N", SinRetornarAndamentoGeracao="N", SinRetornarAndamentoConclusao="N", SinRetornarUltimoAndamento="N", SinRetornarUnidadesProcedimentoAberto="N", SinRetornarProcedimentosRelacionados="N", SinRetornarProcedimentosAnexados="N"):
    response = requests.post(
        'https://sgdp.dev.educacao.go.gov.br/api/sei_api/consultar_procedimento',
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
        headers={'Authorization': f'Bearer {get_token()}'}
    )
    return response


def requisicao_reabrir_processo(idUnidade, processo):
    response = requests.post(
        'https://sgdp.dev.educacao.go.gov.br/api/sei_api/reabrir_processo',
        json={
            "IdUnidade": idUnidade,
            "ProtocoloProcedimento": processo
        },
        headers={'Authorization': f'Bearer {get_token()}'}
    )
    return response


def requisicao_incluir_documento_bloco(idUnidade, idBloco, protocoloDocumento, anotacao ="Documento inserido no bloco via API"):
    response = requests.post(
        'https://sgdp.dev.educacao.go.gov.br/api/sei_api/incluir_documento_bloco',
        json={
            "IdUnidade": idUnidade,
            "IdBloco": idBloco,
            "ProtocoloDocumento": protocoloDocumento,
            "Anotacao": anotacao
        },
        headers={'Authorization': f'Bearer {get_token()}'}
    )
    return response    


def requisicao_consultar_documento(idUnidade, protocoloDocumento, sinRetornarAndamentoGeracao="N", sinRetornarAssinaturas="N", sinRetornarPublicacao="N", sinRetornarCampos="N", sinRetornarBlocos="N"):
    response = requests.post(
        'https://sgdp.dev.educacao.go.gov.br/api/sei_api/consultar_documento',
        json={
            "IdUnidade": idUnidade,
            "ProtocoloDocumento": protocoloDocumento,
            "SinRetornarAndamentoGeracao": sinRetornarAndamentoGeracao,
            "SinRetornarAssinaturas": sinRetornarAssinaturas,
            "SinRetornarPublicacao": sinRetornarPublicacao,
            "SinRetornarCampos": sinRetornarCampos,
            "SinRetornarBlocos": sinRetornarBlocos
        },
        headers={'Authorization': f'Bearer {get_token()}'}
    )
    return response


def requisicao_incluir_parecer(idUnidade, processo, nome, assunto, corpoTexto, descricao="Parecer inserido via API"):
    response = requests.post(
        'https://sgdp.dev.educacao.go.gov.br/api/sei_api/incluir_documento', 
        json={
            "IdUnidade": idUnidade,
            "Documento": {
                "IdProcedimento": processo,
                "Tipo": "G",
                "IdSerie": 9340,
                "Descricao": descricao,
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
        headers={'Authorization': f'Bearer {get_token()}'}
    )

    return response


def requisicao_incluir_despacho(idUnidade, processo, nome, assunto, corpoTexto, assinatura, descricao="Despacho inserido via API"):
    response = requests.post(
        'https://sgdp.dev.educacao.go.gov.br/api/sei_api/incluir_documento', 
        json={
            "IdUnidade": idUnidade,
            "Documento": {
                "IdProcedimento": processo,
                "Tipo": "G",
                "IdSerie": 291,
                "Descricao": descricao,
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
        headers={'Authorization': f'Bearer {get_token()}'}
    )

    return response


def requisicao_incluir_termo_de_efetivo_exercicio_professor(idUnidade, processo, nome, corpoTexto, descricao="Termo inserido via API"):
    response = requests.post(
        'https://sgdp.dev.educacao.go.gov.br/api/sei_api/incluir_documento', 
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
        headers={'Authorization': f'Bearer {get_token()}'}
    )

    return response