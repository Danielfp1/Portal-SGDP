import os
import re
import base64
import logging
from pathlib import Path

from app.config.db import db
from ....config.requests import requests_session
from app.models.sistema_de_progressao_promove.Progressao import Progressao
from app.models.sistema_de_progressao_promove.Desempenho import Desempenho
from app.models.sistema_de_progressao_promove.Acelerador import Acelerador



def buscar_lista_solicitados_service(servidor_cpf: str = "", servidor_vinculo: str = ""):
    try:
        if not servidor_cpf and not servidor_vinculo:
            ...

        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/buscar_detalhes_servidor",
                                        json={
                                            "servidor_cpf": servidor_cpf,
                                            "servidor_vinculo": servidor_vinculo
                                        },
                                        timeout=300
                                    )
        response = response.json()

        if response["status"] == "error":
            return {"status": "error", "message": "Erro na busca de detalhes do servidor. Detalhes não consultados.", "data": "error"}

    except Exception as e:
        logging.error(f"Erro na busca de detalhes do servidor. Erro: {e}")
        return {"status": "error", "message": "Erro na busca de detalhes do servidor. Detalhes não consultados.", "data": "error"}
    else:
        return response
    
def buscar_progressoes_solicitadas(query: str, status: str, page: int):
    """
    Busca as solicitações cadastradas na regional do usuário
    """

    try:
        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/buscar_progressoes_solicitadas?query={query}&status={status}&page={page}')

        data = response.json()

        return data
    except Exception as e:
        return {"message": f"Não foi possivel carregar as progressões. Problema no service - {str(e)}", "status": "error"}
    
def editar_aperfeicoamentos_service(id_progressao: int, tipos: list, modalidades: list, carga_horarias: list, instituicoes: list, acoes_educacionais: list, datas_conclusao: list, anexos: list, nome: str, ids_aceleradores: int):
    """
    Função utilizada para fazer a edição dos aperfeicoamentos cadastradas na simulação
    """
    try:
        # Cria uma lista vazia e define o caminho que será armazenado os comprovantes
        aperfeicoamentos = []
        caminho = rf"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE\{nome}\APERFEICOAMENTOS"

        for i in range(0, len(anexos)):
            # Verifica se está vindo algum arquivo para ser salvo
            if anexos[i].filename:
                # Veririca se a pasta existe e cria caso necessário
                pasta = Path(caminho)
                pasta.mkdir(parents=True, exist_ok=True)
                
                # cria o nome do arquivo
                prefix = f"{acoes_educacionais[i]}-aperfeicoamentos-{ids_aceleradores[i]}"
                arquivo = f"{prefix}{Path(anexos[i].filename).suffix}"
                # Deleta arquivoS com o mesmo nome
                for doc in os.listdir(caminho):
                    if ids_aceleradores[i] == os.path.splitext(doc)[0][-1]:
                        doc_caminho_completo = os.path.join(caminho, doc)
                        os.remove(doc_caminho_completo)
                
                # Cria uma cópia na pasta do servidor
                anexos[i].save(rf"{caminho}\{arquivo}")

            aperfeicoamentos.append({
                "id_acelerador": ids_aceleradores[i],
                "tipo": tipos[i],
                "modalidade": modalidades[i],
                "carga_horaria": carga_horarias[i],
                "instituicao": instituicoes[i],
                "acao_educacional": acoes_educacionais[i],
                "data_conclusao": datas_conclusao[i],
                "anexo": arquivo if anexos[i].filename else ""
            })

        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/editar_aperfeicoamentos', headers={"Content-Type": "application/json"}, json={
            "id_progressao": id_progressao,
            "aperfeicoamentos": aperfeicoamentos
        })
        
        # Busca a resposta da API
        data = response.json()

        return data
    
    except Exception as e:
        
        return {"message": f"Não foi possível editar os titulos. Problema no service - {str(e)}", "status": "error"}


def editar_titulos_service(id_progressao: int, tipos: list, nomes_titulos: list, carga_horarias: list, instituicoes: list, areas_de_conhecimento: list, relacoes_com_atribuicoes: list, usados: list, datas_conclusao: list, anexos: list, nome: str, ids_aceleradores: list):
    """
    Função utilizada para fazer a edição dos titulos cadastradas na solicitação
    """
    # Cria uma lista vazia e define o caminho que será armazenado os comprovantes
    try:
        titulos = []
        caminho = rf"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE\{nome}\TITULOS"

        for i in range(0, len(anexos)):
            # Verifica se está vindo algum arquivo para ser salvo
            if anexos[i].filename:
                # Veririca se a pasta existe e cria caso necessário
                pasta = Path(caminho)
                pasta.mkdir(parents=True, exist_ok=True)
            
                # cria o nome do arquivo
                prefix = f"{nomes_titulos[i]}-titulacoes-{ids_aceleradores[i]}"
                arquivo = f"{prefix}{Path(anexos[i].filename).suffix}"
                # Deleta arquivoS com o mesmo nome
                for doc in os.listdir(caminho):
                    if prefix == os.path.splitext(doc)[0]:
                        doc_caminho_completo = os.path.join(caminho, doc)
                        os.remove(doc_caminho_completo)
            
                # Cria uma cópia na pasta do servidor
                anexos[i].save(rf"{caminho}\{arquivo}")

            titulos.append({
                "tipo": tipos[i],
                "nome_titulo": nomes_titulos[i],
                "instituicao": instituicoes[i],
                "carga_horaria": carga_horarias[i],
                "area_de_conhecimento": areas_de_conhecimento[i],
                "relacao_com_atribuicao": relacoes_com_atribuicoes[i],
                "usado": usados[i],
                "data_conclusao": datas_conclusao[i],
                "anexo": arquivo if anexos[i].filename else ""
            })

        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/editar_titulos', headers={"Content-Type": "application/json"}, json={
            "id_progressao": id_progressao,
            "titulos": titulos
        })
    
        # Busca a resposta da API
        data = response.json()

        return data
    except Exception as e:
        logging.error("Erro editar_titulos_service. Erro: %s", e)
        return {"message": f"Não foi possível editar os titulos. Problema no service - {str(e)}", "status": "error"}


def incluir_documentos_service(dados_requisicao: dict) -> tuple:
    try:
        # ========================================================================================================================================
        # Validação dos dados enviados
        # ========================================================================================================================================
        id_solicitacao = dados_requisicao.get("id_solicitacao")
        nro_processo = dados_requisicao.get("nro_processo")
        vinculo_servidor = dados_requisicao.get("vinculo_servidor")
        cpf_servidor = dados_requisicao.get("cpf_servidor")
        nome_servidor = dados_requisicao.get("nome_servidor")

        if not nro_processo or not vinculo_servidor or not cpf_servidor or not nome_servidor:
            raise ValueError("Dados da requisição não enviados.")

        validacao = int(nro_processo)
        validacao = int(vinculo_servidor)
        validacao = int(cpf_servidor.replace("-", "").replace(".", ""))
        validacao = int(id_solicitacao)
        del validacao

        if len(nome_servidor) > 256:
            raise ValueError("Nome do servidor excede o limite definido.")

        # ========================================================================================================================================
        # Busca os arquivos
        # ========================================================================================================================================
        caminho_documentos = rf"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE\{nome_servidor}"
        documentos = []

        if os.path.exists(caminho_documentos) and os.path.isdir(caminho_documentos):
            # Loopa todos os diretórios do servidor
            for tipo_documento in os.listdir(caminho_documentos):
                caminho_tipo_documento = os.path.join(caminho_documentos, tipo_documento)
                documentos_salvos = []
                # Loopa todos os arquivos do diretório
                for doc in os.listdir(caminho_tipo_documento):
                    caminho_doc_completo = os.path.join(caminho_tipo_documento, doc)
                    if os.path.isfile(caminho_doc_completo):
                        with open(caminho_doc_completo, "rb") as file:
                            file_name = os.path.splitext(doc)[0]
                            file_subtipo = re.search(r'-([^-]+)-\d+$', file_name).group(1)
                            file_id_acelerador = re.search(r'-(\d+)\s*$', file_name).group(1)
                            file_binary = file.read()
                            encoded_binary = base64.b64encode(file_binary).decode('utf-8')

                            documentos.append((tipo_documento, (doc, file_id_acelerador, file_subtipo, encoded_binary))) # Salva o arquivo em uma lista

        if not documentos:
            raise ValueError("Documentos para a requisição inválidos ou inexistentes.")

    except Exception as e:
        logging.error("Erro incluir_documentos_service. Erro: %s", e)
        return {"status": "error", "message": "Dados da requisição não enviados ou inválidos.", "data": "error"}, 500
    else:
        try:
            payload = {
                "id_solicitacao": id_solicitacao,
                "nro_processo": nro_processo,
                "vinculo_servidor": vinculo_servidor,
                "cpf_servidor": cpf_servidor,
                "nome_servidor": nome_servidor,
                "documentos": documentos
            }
            response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/incluir_documentos_progressao",
                                            json=payload,
                                            timeout=600)
            response = response.json()

        except Exception as e:
            logging.error("Erro incluir_documentos_service. Erro: %s", e)
            return {"status": "error", "message": "Falha na inclusão de documentos no processo SEI.", "data": "error"}, 500
        else:
            return {"status": "success", "message": "Documentos incluídos com sucesso no processo SEI.", "data": response.get("data")}