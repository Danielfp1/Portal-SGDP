# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import io
import os
import logging
import traceback
import base64

# Imports de terceiros
from flask import send_file

# Imports locais
from app.config.requests import requests_session
from app.services.sistema_de_atestados.sistema_de_atestados import api_request

################################################################################################################################################################################################
# Services de Solicitações
################################################################################################################################################################################################

def buscar_unidades(servidor_id, nivel_acesso = None, mdl = None, rota = None):
    """
    Busca unidades.
    """
    json={'servidor_id': servidor_id, 'nivel_acesso': nivel_acesso, 'mdl': mdl, 'rota': rota}

    return api_request("post", "buscar_unidades", json)

def buscar_solicitacao(servidor_id=None, mdl=None):
    """
    Busca os registros de solicitações de atestado do usuário.
    """
    json={'servidor_id': servidor_id, 'mdl': mdl}

    return api_request("get", "buscar_solicitacao", json)

def exportar_solicitacoes_excel(mdl):
    """
    Exporta planilha dos atestados da unidade
    """

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/exportar_solicitacoes_excel",
            params={'mdl': mdl},
            headers={'Content-type': 'application/json'}
        )

        if response.headers.get("Content-Type") == "application/json":
            return response.json()

        response.raise_for_status()

        return response
    
    except Exception as e:
        logging.error(f'Erro ao gerar arquivo Excel: {str(e)}\n{traceback.format_exc()}')
        return{
            "status": "error",
            "message": f"Erro ao gerar arquivo Excel: {str(e)}"
        }
    
def buscar_vinculos_usuario(servidor_id):
    """
    Busca os vinculos do usuário.
    """
    json={'servidor_id': servidor_id}

    return api_request("post", "buscar_vinculos_usuario", json)

def buscar_chefia_unidade(vinculo):
    """
    Busca encarregado da unidade com base no vínculo escolhido.
    """
    json={'vinculo': vinculo}

    return api_request("post", "buscar_chefia_unidade", json)

def verificar_limite_atestados(solicitacaoId, vinculo, data, duracaoPeriodo, minutos, tipoPeriodo, categoria):
    """
    Verifica o limite de atestados associados ao vínculo.
    """
    json={'solicitacaoId': solicitacaoId, 'vinculo': vinculo, 'data': data, 'duracaoPeriodo': duracaoPeriodo, 'minutos': minutos, 'tipoPeriodo': tipoPeriodo, 'categoria': categoria}

    return api_request("post", "verificar_limite_atestados", json)

def verificar_mesma_data_inicio(solicitacaoId, vinculo, data):
    """
    Verifica se tem um atestado com a mesma data de início associado ao vínculo.
    """
    json={'solicitacaoId': solicitacaoId, 'vinculo': vinculo, 'data': data}

    return api_request("get", "verificar_mesma_data_inicio", json)

def cadastrar_solicitacao(vinculos, categoria_atestado, parentesco, data_inicio, duracao_periodo, minutos, tipo_periodo, carga_horaria, nome_profissional, registro_profissional, especialidade, data_consulta, unidade_analise, justificativa, atestado_file, parentesco_file, cpf, entrega_fora_do_prazo, cadastro_terceirizado = False):
    """Cadastra uma ou mais solicitações novas enviando dados e arquivos via JSON em Base64."""

    try:
        atestado_file_data = None
        if atestado_file and getattr(atestado_file, "filename", "") != "":
            atestado_file.seek(0)
            file_bytes = atestado_file.read()
            atestado_file_data = {
                "filename": atestado_file.filename,
                "mimetype": getattr(atestado_file, "mimetype", None),
                "content": base64.b64encode(file_bytes).decode("utf-8"),
            }

        parentesco_file_data = None
        if parentesco_file and getattr(parentesco_file, "filename", "") != "":
            parentesco_file.seek(0)
            file_bytes = parentesco_file.read()
            parentesco_file_data = {
                "filename": parentesco_file.filename,
                "mimetype": getattr(parentesco_file, "mimetype", None),
                "content": base64.b64encode(file_bytes).decode("utf-8"),
            }

        json = {
            "vinculos": (
                vinculos
                if isinstance(vinculos, list)
                else ([vinculos] if vinculos else [])
            ),
            "categoria_atestado": categoria_atestado,
            "parentesco": parentesco,
            "data_inicio": data_inicio,
            "duracao_periodo": duracao_periodo,
            "minutos": minutos,
            "tipo_periodo": tipo_periodo,
            "carga_horaria": carga_horaria,
            "nome_profissional": nome_profissional,
            "registro_profissional": registro_profissional,
            "especialidade": especialidade,
            "data_consulta": data_consulta,
            "unidade_analise": unidade_analise,
            "justificativa": justificativa,
            "atestado_file": atestado_file_data,
            "parentesco_file": parentesco_file_data,
            "cpf": cpf,
            "entrega_fora_do_prazo": entrega_fora_do_prazo,
            "cadastro_terceirizado": cadastro_terceirizado
        }

        return api_request("post", "cadastrar_solicitacao", json)

    except Exception as e:
        logging.error(
            f"Erro ao cadastrar nova solicitação: {str(e)}\n{traceback.format_exc()}"
        )

def buscar_justificativas(solicitacao_id):
    json={'solicitacao_id': solicitacao_id}

    return api_request("get", "buscar_justificativas", json)

def editar_solicitacao(editor, solicitacao_id, vinculos, carga_horaria, categoria_atestado, parentesco, data_inicio, duracao_periodo, minutos, tipo_periodo, nome_profissional, registro_profissional, especialidade, data_consulta, unidade_analise, justificativa, justificativa_id, atestado_file, parentesco_file, cpf, entrega_fora_do_prazo):
    """
    Editar uma solicitação de atestado.
    """

    try:
        
        atestado_file_data = None
        if atestado_file and getattr(atestado_file, "filename", "") != "":
            atestado_file.seek(0)
            file_bytes = atestado_file.read()
            atestado_file_data = {
                "filename": atestado_file.filename,
                "mimetype": getattr(atestado_file, "mimetype", None),
                "content": base64.b64encode(file_bytes).decode("utf-8"),
            }
    
        parentesco_file_data = None
        if parentesco_file and getattr(parentesco_file, "filename", "") != "":
            parentesco_file.seek(0)
            file_bytes = parentesco_file.read()
            parentesco_file_data = {
                "filename": parentesco_file.filename,
                "mimetype": getattr(parentesco_file, "mimetype", None),
                "content": base64.b64encode(file_bytes).decode("utf-8"),
            }
            
        json = {
            'editor': editor,
            'solicitacao_id': solicitacao_id,
            'vinculos': (
                vinculos
                if isinstance(vinculos, list)
                else ([vinculos] if vinculos else [])
            ),
            'carga_horaria': carga_horaria,
            'categoria_atestado': categoria_atestado,
            'parentesco': parentesco,
            'data_inicio': data_inicio,
            'duracao_periodo': duracao_periodo,
            'minutos': minutos,
            'tipo_periodo': tipo_periodo,
            'nome_profissional': nome_profissional,
            'registro_profissional': registro_profissional,
            'especialidade': especialidade,
            'data_consulta': data_consulta,
            'unidade_analise': unidade_analise,
            'justificativa': justificativa,
            'justificativa_id': justificativa_id,
            'atestado_file': atestado_file_data,
            'parentesco_file': parentesco_file_data,
            'cpf': cpf,
            'entrega_fora_do_prazo': entrega_fora_do_prazo
        }

        return api_request("post", "editar_solicitacao", json)
    
    except Exception as e:
        logging.error(f'Erro ao editar solicitação: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao editar solicitação.'}
    
def verificar_arquivos(cpf_servidor, solicitacao_id):
    """
    Verifica se uma solicitação sendo editada possúi um atestado médico e comprovante de parentesco anexado.
    """
    
    try:
        api_url = f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/verificar_arquivos/{cpf_servidor}/{solicitacao_id}"

        return requests_session.get(api_url)
        
    except Exception as e:
        logging.error(f'Erro ao verificar arquivos: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao verificar arquivos.'}
    
def visualizar_arquivo(cpf, solicitacao_id, tipo_arquivo):
    
    try:
        
        api_url = f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/arquivo/{cpf}/{solicitacao_id}/{tipo_arquivo}"
        response = requests_session.get(api_url, stream=True)
        
        if response.status_code == 200:
            return send_file(
                io.BytesIO(response.content),
                mimetype="application/pdf",
                as_attachment=False,
            )

        return "Arquivo não encontrado.", 404

    except Exception as e:
            logging.error(f'Erro ao vizualizar arquivo: {str(e)}\n{traceback.format_exc()}')
            return {'status': 'error', 'message': 'Erro ao vizualizar arquivo.'}

def deletar_solicitacao(cpf, solicitacao_id):
    """
    Deleta uma solicitação de atestado.
    """
    json={'cpf': cpf, 'solicitacao_id': solicitacao_id}
    
    return api_request("post", "deletar_solicitacao", json)
    
def buscar_solicitacao_analise(servidor_id):
    """
    Busca as solicitações submetidas para análise.
    """
    json={'servidor_id': servidor_id}

    return api_request("get", "buscar_solicitacao_analise", json)
    
def analisar_solicitacao(servidor_id, solicitacao_id, resultado_analise, justificativa):

    json={'servidor_id': servidor_id, 'solicitacao_id': solicitacao_id, 'resultado_analise': resultado_analise, 'justificativa': justificativa}
    
    return api_request("get", "analisar_solicitacao", json)

def retornar_para_folha(servidor_id, solicitacao_id):

    json={'servidor_id': servidor_id, 'solicitacao_id': solicitacao_id}
        
    return api_request("post", "retornar_para_folha", json)

def buscar_aguardando_lancamento(servidor_id):
    """
    Busca as solicitações submetidas para análise.
    """
    json={'servidor_id': servidor_id}

    return api_request("get", "buscar_aguardando_lancamento", json)
    
def buscar_referencia():
    """
    Busca a folha de referência para o lançamento de atestados no RHNet.
    """
    
    return api_request("get", "buscar_referencia")

def encaminhar_email_solicitacao(vinculos, categoria_atestado, parentesco, data_inicio, duracao_periodo, minutos, tipo_periodo, data_consulta, mdl_unidade_analise, unidade_analise, responsaveis, cpf, etapa, destinatario = None):
    """Envia email avisando do cadastro de uma nova solicitação."""
    
    try:
        json = {
            "vinculos": (
                vinculos
                if isinstance(vinculos, list)
                else ([vinculos] if vinculos else [])
            ),
            "categoria_atestado": categoria_atestado,
            "parentesco": parentesco,
            "data_inicio": data_inicio,
            "duracao_periodo": duracao_periodo,
            "minutos": minutos,
            "tipo_periodo": tipo_periodo,
            "data_consulta": data_consulta,
            "mdl_unidade_analise": mdl_unidade_analise,
            "unidade_analise": unidade_analise,
            "responsaveis": responsaveis,
            "cpf": cpf,
            "etapa": etapa
        }
    
        return api_request("post", "encaminhar_email_solicitacao", json)

    except Exception as e:
        logging.error(
            f"Erro ao enciar email de nova solicitação: {str(e)}\n{traceback.format_exc()}"
        )

def buscar_servidores_cadastro_terceiro_autorizado(mdl):
    json={'mdl': mdl}

    return api_request("get", "buscar_servidores_cadastro_terceiro_autorizado", json)