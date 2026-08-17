# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import io
import os
import logging
import traceback
import base64

# Imports de terceiros
from flask import flash, redirect, request, url_for, render_template, session, jsonify, send_file

# Imports locais
from app.config.requests import requests_session
from app.models.sistema_de_atestados.Encaminhamento import Encaminhamento

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

################################################################################################################################################################################################
# Services de Encaminhamento
################################################################################################################################################################################################

def buscar_encaminhamento():
    """
    Busca os registros de unidades com encaminhamentos.
    """

    try:
        
        # Gera json para requisição a API
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_encaminhamento",
            headers={'Content-type': 'application/json'}
        )

        response.raise_for_status()

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar encaminhamentos: {str(e)}\n{traceback.format_exc()}')
        return{
            "status": "error",
            "message": "Erro ao buscar encaminhamentos"
        }
    
def buscar_unidades():
    """
    Busca unidades.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_unidades',
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar unidades: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao buscar unidades.'}

def buscar_vinculos_por_nome(query):
    """
    Busca vínculos.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_vinculos_por_nome',
            json={'query': query},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar vínculos: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao buscar vínculos.'}
    
def busca_vinculos_por_cpf(query):
    """
    Busca vínculos.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/busca_vinculos_por_cpf',
            json={'query': query}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar vínculos: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao buscar vínculos.'}

def cadastrar_encaminhamento(unidade_lotacao_mdl, unidade_superior_mdl, vinculo_chefia_id):
    """
    Cadastra um novo encaminhamento.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/cadastrar_encaminhamento',
            json={'unidade_lotacao_mdl': unidade_lotacao_mdl, 'unidade_superior_mdl': unidade_superior_mdl, 'vinculo_chefia_id': vinculo_chefia_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao cadastrar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao cadastrar encaminhamento.'}
    
def editar_encaminhamento(encaminhamento_id, unidade_lotacao_mdl, vinculo_chefia_id, vinculo_chefia_id_antigo, unidade_superior_mdl):
    """
    Edita um encaminhamento.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/editar_encaminhamento',
            json={'encaminhamento_id': encaminhamento_id, 'unidade_lotacao_mdl': unidade_lotacao_mdl, 'vinculo_chefia_id': vinculo_chefia_id, 'vinculo_chefia_id_antigo': vinculo_chefia_id_antigo, 'unidade_superior_mdl': unidade_superior_mdl},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao editar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao editar encaminhamento.'}
    
def deletar_encaminhamento(encaminhamento_id):
    """
    Deleta um encaminhamento.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/deletar_encaminhamento',
            json={'encaminhamento_id': encaminhamento_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao deletar encaminhamento: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao deletar encaminhamento.'}
    
################################################################################################################################################################################################
# Services de Solicitações
################################################################################################################################################################################################

def buscar_solicitacao(servidor_id):
    """
    Busca os registros de solicitações de atestado do usuário.
    """

    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_solicitacao",
            json={'servidor_id': servidor_id},
            headers={'Content-type': 'application/json'}
        )

        response.raise_for_status()

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar solicitações de atestado do usuário: {str(e)}\n{traceback.format_exc()}')
        return{
            "status": "error",
            "message": "Erro ao buscar solicitações de atestado"
        }

def buscar_vinculos_usuario(servidor_id):
    """
    Busca os vinculos do usuário.
    """

    try:
        response = requests_session.post(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_vinculos_usuario",
            json={'servidor_id': servidor_id},
            headers={'Content-type': 'application/json'}
        )

        response.raise_for_status()

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar vínculos do usuário: {str(e)}\n{traceback.format_exc()}')
        return{
            "status": "error",
            "message": "Erro ao buscar vínculos do usuário"
        }

def buscar_chefia_unidade(vinculo):
    """
    Busca encarregado da unidade com base no vínculo escolhido.
    """

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_chefia_unidade',
            json={'vinculo': vinculo},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar encarregado da unidade: {str(e)}\n{traceback.format_exc()}')

def verificar_limite_atestados(solicitacaoId, vinculo, data, duracaoPeriodo, tipoPeriodo, categoria):
    """
    Verifica o limite de atestados associados ao vínculo.
    """

    try:
        response = requests_session.post(
<<<<<<< HEAD
<<<<<<< HEAD
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/verificar_limite_atestados',
            json={'solicitacaoId': solicitacaoId, 'vinculo': vinculo, 'data': data, 'duracaoPeriodo': duracaoPeriodo, 'tipoPeriodo': tipoPeriodo, 'categoria': categoria},
=======
def cadastrar_solicitacao(vinculos, categoria_atestado, parentesco, data_inicio, quantidade_periodo, tipo_periodo, justificativa, caminho_atestado, caminho_parentesco, entrega_fora_do_prazo):
=======
=======
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/verifica_limite_atestados',
=======
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/verificar_limite_atestados',
            json={'solicitacaoId': solicitacaoId, 'vinculo': vinculo, 'data': data, 'duracaoPeriodo': duracaoPeriodo, 'tipoPeriodo': tipoPeriodo, 'categoria': categoria},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar atestados do vínculo: {str(e)}\n{traceback.format_exc()}')

def cadastrar_solicitacao(vinculos, categoria_atestado, parentesco, data_inicio, duracao_periodo, tipo_periodo, carga_horaria, nome_profissional, registro_profissional, especialidade, data_consulta, unidade_analise, justificativa, atestado_file, parentesco_file, cpf, entrega_fora_do_prazo):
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

        payload = {
            "vinculos": (
                vinculos
                if isinstance(vinculos, list)
                else ([vinculos] if vinculos else [])
            ),
            "categoria_atestado": categoria_atestado,
            "parentesco": parentesco,
            "data_inicio": data_inicio,
            "duracao_periodo": duracao_periodo,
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
        }

        api_url = f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/cadastrar_solicitacao"

        response = requests_session.post(api_url, json=payload)

        return response.json()

    except Exception as e:
        logging.error(
            f"Erro ao cadastrar nova solicitação: {str(e)}\n{traceback.format_exc()}"
        )

def buscar_justificativas(solicitacao_id):

    try:

        response = requests_session.get(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_justificativas',
            json={'solicitacao_id': solicitacao_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
<<<<<<< HEAD
<<<<<<< HEAD
        logging.error(f'Erro ao buscar justificativas da solicitação: {str(e)}\n{traceback.format_exc()}')

def editar_solicitacao(editor, solicitacao_id, vinculos, categoria_atestado, parentesco, data_inicio, duracao_periodo, tipo_periodo, nome_profissional, registro_profissional, especialidade, data_consulta, unidade_analise, justificativa, justificativa_id, atestado_file, parentesco_file, cpf):
=======
        logging.error(f'Erro ao buscar justificativas da solicitação: {str(e)}\n{traceback.format_exc()}')

def editar_solicitacao(editor, solicitacao_id, vinculos, categoria_atestado, parentesco, data_inicio, duracao_periodo, tipo_periodo, nome_profissional, registro_profissional, especialidade, data_consulta, unidade_analise, justificativa, justificativa_id, atestado_file, parentesco_file, cpf):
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
            
        payload = {
            'editor': editor,
            'solicitacao_id': solicitacao_id,
            'vinculos': (
                vinculos
                if isinstance(vinculos, list)
                else ([vinculos] if vinculos else [])
            ),
            'categoria_atestado': categoria_atestado,
            'parentesco': parentesco,
            'data_inicio': data_inicio,
            'duracao_periodo': duracao_periodo,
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
            'cpf': cpf
        }
        
        api_url = f"{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/editar_solicitacao"
            
        response = requests_session.post(api_url, json=payload)

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao editar solicitação: {str(e)}\n{traceback.format_exc()}')
<<<<<<< HEAD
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

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/deletar_solicitacao',
            json={'cpf': cpf, 'solicitacao_id': solicitacao_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
<<<<<<< HEAD
        logging.error(f'Erro ao deletar solicitação: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao deletar solicitação.'}
    
def buscar_solicitacao_analise(servidor_id):
    """
    Busca as solicitações submetidas para análise.
    """

    try:
        response = requests_session.get(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_solicitacao_analise',
            json={'servidor_id': servidor_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar solicitações para análise: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao buscar solicitações para análise'}
    
def analisar_solicitacao(servidor_id, solicitacao_id, resultado_analise, justificativa):

    try:
        response = requests_session.get(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/analisar_solicitacao',
            json={'servidor_id': servidor_id, 'solicitacao_id': solicitacao_id, 'resultado_analise': resultado_analise, 'justificativa': justificativa},
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar solicitações para análise: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao analisar solicitação'}

def buscar_aguardando_lancamento(servidor_id):
    """
    Busca as solicitações submetidas para análise.
    """

    try:
        response = requests_session.get(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_aguardando_lancamento',
            json={'servidor_id': servidor_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar solicitações para análise: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao buscar solicitações aguardando lançamento no RHNet'}
=======
        logging.error(f'Erro ao cadastrar nova solicitação: {str(e)}\n{traceback.format_exc()}')
>>>>>>> 4bc2944d (feat(Sistema de Atestados): Cadastro de nova solicitação)
=======
        logging.error(f'Erro ao buscar justificativas da solicitação: {str(e)}\n{traceback.format_exc()}')
>>>>>>> 6357308d (feat(Sistema de Atestados): busca de justificativas da solicitação)
=======
        return {'status': 'error', 'message': 'Erro ao editar solicitação.'}
>>>>>>> 0b15d4f1 (feat(Sistema de Atestados): implementação de edição de solicitações.)
=======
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

    try:
        response = requests_session.post(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/deletar_solicitacao',
            json={'cpf': cpf, 'solicitacao_id': solicitacao_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao deletar solicitação: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao deletar solicitação.'}
<<<<<<< HEAD
>>>>>>> 21e93cc3 (feat(Sistema de Atestados): Implementado opção para deletar solicitações que ainda não foram analisadas.)
=======
    
def buscar_solicitacao_analise(servidor_id):
    """
    Busca as solicitações submetidas para análise.
    """

    try:
        response = requests_session.get(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_solicitacao_analise',
            json={'servidor_id': servidor_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar solicitações para análise: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao buscar solicitações para análise'}
    
def analisar_solicitacao(servidor_id, solicitacao_id, resultado_analise, justificativa):

    try:
        response = requests_session.get(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/analisar_solicitacao',
            json={'servidor_id': servidor_id, 'solicitacao_id': solicitacao_id, 'resultado_analise': resultado_analise, 'justificativa': justificativa},
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar solicitações para análise: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao analisar solicitação'}

def buscar_aguardando_lancamento(servidor_id):
    """
    Busca as solicitações submetidas para análise.
    """

    try:
        response = requests_session.get(
            f'{os.getenv('API_BASE_URL')}/api/sistema_de_atestados/buscar_aguardando_lancamento',
            json={'servidor_id': servidor_id},
            headers={'Content-Type': 'application/json'}
        )

        return response.json()
    
    except Exception as e:
        logging.error(f'Erro ao buscar solicitações para análise: {str(e)}\n{traceback.format_exc()}')
        return {'status': 'error', 'message': 'Erro ao buscar solicitações aguardando lançamento no RHNet'}