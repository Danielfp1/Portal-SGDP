import os
import io
import re
import time
import base64
import logging
import datetime
import traceback

from pathlib import Path
from flask import session, render_template
from dateutil.relativedelta import relativedelta


from app.config.db import db
from app.utils.sei_API_utils import requisicao_enviar_email, requisicao_enviar_processo, requisicao_incluir_documento_bloco, requisicao_retirar_documento_bloco, requisicao_consultar_processo, requisicao_concluir_processo
from app.utils.log_utils import registrar_log
from .portaria_progressao import *
from .despacho_progressao import *
from ..calcular_progressao.calculo_progressao_promove import calcular_progressao
from ....config.requests import requests_session
from ....services.sistema_de_licenca_premio.pdf_builder import _html_para_pdf
from app.models.sistema_de_progressao_promove.Progressao import Progressao
from app.models.sistema_de_progressao_promove.Desempenho import Desempenho
from app.models.sistema_de_progressao_promove.Acelerador import Acelerador
from ....utils.sei_API_utils import requisicao_incluir_anexo, requisicao_incluir_despacho

E_MAIL_COMISSAO = "csef@seduc.go.gov.br"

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


def buscar_progressoes_solicitadas(query: str, status: str, page: int, portaria: int | str = "", id_solicitacao: int = "", per_page: int = 10):
    """
    Busca as solicitações cadastradas na regional do usuário
    """

    try:
        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/buscar_progressoes_solicitadas',
                                        params={
                                            "query": query,
                                            "status": status,
                                            "page": page,
                                            "id_solicitacao": id_solicitacao,
                                            "per_page": per_page,
                                            "portaria": portaria
                                        },
                                        timeout=300)

        data = response.json()

        for ui, solicitacao in enumerate(data["solicitacoes"]):
            maior_data_validacao = None

            for acelerador in solicitacao["dados_aceleradores"]:
                tipo_acelerador = next(iter(acelerador))

                match tipo_acelerador:
                    case n if n in ("Mensais - Contratos", "Mensais - Geral", "Aperfeiçoamento"):
                        dt_validacao =  acelerador["dt_assinatura_chefia"]
                    case n if n in ("Atuações Únicas", "Titulação Acadêmica"):
                        dt_validacao =  acelerador["dt_assinatura_comissao"]

                if dt_validacao is None:
                    data["solicitacoes"][ui]["dt_pontuacao_atingida"] = f"Validações incompletas - {tipo_acelerador}"
                    continue
                dt_validacao = datetime.datetime.strptime(dt_validacao, '%a, %d %b %Y %H:%M:%S %Z').date()

                if maior_data_validacao is None or maior_data_validacao < dt_validacao:
                    maior_data_validacao = dt_validacao
                    if dt_validacao.month == 12:
                        dt_validacao = datetime.date(dt_validacao.year + 1, 1, 1)
                    else:
                        dt_validacao = datetime.date(dt_validacao.year, dt_validacao.month + 1, 1)
                    data["solicitacoes"][ui]["dt_pontuacao_atingida"] = dt_validacao.strftime("%d/%m/%Y")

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

        # Busca o nível de acesso do usuário para saber me qual unidade será gerado o email
        nivel_acesso = session["nivel_acesso_atual"]["nivel"]
    
        if nivel_acesso != 1:
            caminho = rf"Z:\SUPGDP\SISTEMA_SGDP\PROGRESSAO_PROMOVE\{nome}\APERFEICOAMENTOS"
        else:    
            caminho = rf"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE\{nome}\APERFEICOAMENTOS"

        for i in range(0, len(anexos)):
            arquivo = ""

            # Verifica se está vindo algum arquivo para ser salvo
            if anexos[i].filename:
                arquivo = salvar_anexo(caminho, f"Aperfeicoamento. {i}-aperfeicoamentos-{ids_aceleradores[i]}", anexos[i])

            aperfeicoamentos.append({
                "id_acelerador": ids_aceleradores[i],
                "tipo_capacitacao": tipos[i],
                "modalidade": modalidades[i],
                "acao_educacional": acoes_educacionais[i],
                "instituicao": instituicoes[i],
                "carga_horaria": carga_horarias[i],
                "dt_conclusao": datas_conclusao[i],
                "anexo": arquivo
            })

        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/editar_aperfeicoamentos', headers={"Content-Type": "application/json"}, json={
            "id_progressao": id_progressao,
            "aperfeicoamentos": aperfeicoamentos
        })
        
        # Busca a resposta da API
        data = response.json()

        return data
    
    except Exception as e:
        
        return {"message": f"Não foi possível editar os Aperfeiçoamentos. Problema no service (PORTAL) - {str(e)}", "status": "error"}


def editar_titulos_service(id_progressao: int, tipos: list, nomes_titulos: list, carga_horarias: list, instituicoes: list, areas_de_conhecimento: list, relacoes_com_atribuicoes: list, usados: list, datas_conclusao: list, anexos: list, nome: str, ids_aceleradores: list):
    """
    Função utilizada para fazer a edição dos titulos cadastradas na solicitação
    """
    try:
        # Cria uma lista vazia e define o caminho que será armazenado os comprovantes
        titulos = []

        # Busca o nível de acesso do usuário para saber me qual unidade será gerado o email
        nivel_acesso = session["nivel_acesso_atual"]["nivel"]
    
        if nivel_acesso != 1:
            caminho = rf"Z:\SUPGDP\SISTEMA_SGDP\PROGRESSAO_PROMOVE\{nome}\TITULOS"
        else:    
            caminho = rf"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE\{nome}\TITULOS"

        for i in range(0, len(anexos)):
            arquivo = ""

            # Verifica se está vindo algum arquivo para ser salvo
            if anexos[i].filename:
                arquivo = salvar_anexo(caminho, f"Titulo. {i}-titulacoes-{ids_aceleradores[i]}", anexos[i])

            titulos.append({
                "tipo_titulacao": tipos[i],
                "nome_titulo": nomes_titulos[i],
                "instituicao": instituicoes[i],
                "area_conhecimento": areas_de_conhecimento[i],
                "relacao_atribuicoes": relacoes_com_atribuicoes[i],
                "carga_horaria": carga_horarias[i],
                "dt_conclusao": datas_conclusao[i],
                "usado": usados[i],
                "anexo": arquivo
            })

        # Busca a resposta da API
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/editar_titulos', headers={"Content-Type": "application/json"}, json={
            "id_progressao": id_progressao,
            "titulos": titulos
        })
        data = response.json()

        return data
    except Exception as e:
        logging.error("Erro editar_titulos_service. Erro: %s", e)
        return {"message": f"Não foi possível editar os titulos. Problema no service (PORTAL) - {str(e)}", "status": "error"}


def incluir_documentos_service(dados_requisicao: dict) -> tuple:
    try:
        # ========================================================================================================================================
        # Validação dos dados enviados
        # ========================================================================================================================================
        id_solicitacao = dados_requisicao.get("id_solicitacao")
        nro_processo = dados_requisicao.get("nro_processo")
        dados_servidor = dados_requisicao.get("servidor")
        vinculo_servidor = dados_servidor.get("vinculo_servidor")
        cpf_servidor = dados_servidor.get("cpf_servidor")
        nome_servidor = dados_servidor.get("nome_servidor")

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
        # Busca o nível de acesso do usuário para saber em qual diretório estão os documentos
        nivel_acesso = session["nivel_acesso_atual"]["nivel"]
        if nivel_acesso != 1:
            caminho_documentos = rf"Z:\SUPGDP\SISTEMA_SGDP\PROGRESSAO_PROMOVE\{nome_servidor}"
        else:    
            caminho_documentos = rf"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE\{nome_servidor}"
        anexos = []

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
                            file_subtipo = re.search(r'-([^-]+)-\d+$', file_name).group(1) if re.search(r'-([^-]+)-\d+$', file_name) else None
                            file_id_acelerador = re.search(r'-(\d+)\s*$', file_name).group(1)
                            file_binary = file.read()
                            encoded_binary = base64.b64encode(file_binary).decode('utf-8')

                            anexos.append((tipo_documento, (doc, file_id_acelerador, file_subtipo, encoded_binary))) # Salva o arquivo em uma lista

        if not anexos:
            raise ValueError("Documentos para a requisição inválidos ou inexistentes.")

        nivel_acesso_id = None
        for acesso in session["acessos"]:
            if acesso["sistema_id"] == 49:
                nivel_acesso_id = acesso["nivel_acesso_id"]

    except Exception as e:
        logging.error("Erro incluir_documentos_service. Erro: %s", e)
        return {"status": "error", "message": "Dados da requisição não enviados ou inválidos.", "data": "error"}, 500
    else:
        try:
            response =  buscar_dados_pessoais_progressao_service(solicitacao_id=id_solicitacao)
            if response["status"] != "success":
                raise Exception("Error service: incluir_documentos_service. Erro: Erro na leitura de dados pessoais da solicitação.")
            response = response.get("data")
            identificacao_servidor = response.get("identificacao_servidor")
            identificacao_chefia = response.get("identificacao_chefia")

            try:
                documentos_incluidos_sei = list()
                documentacoes_sei = set()

                for ui, anexo in enumerate(anexos):
                    tentativa = 0
                    while tentativa < 5:
                        try:
                            response = incluir_anexo_documentacao_sei_service(id_procedimento=nro_processo, id_progressao=id_solicitacao, documento=anexo, nivel_acesso_id=nivel_acesso_id, vinculo_servidor=vinculo_servidor)
                            if response.get("status") != "success":
                                raise ConnectionError("Erro na inclusão de anexo no bloco do servidor para a progressão requisitada.")
                            tentativa = 5

                        except Exception as e:
                            tentativa = tentativa + 1
                            logging.error(f"Service error: incluir_documentos_service. Error: {e}. Tentativa: {tentativa}")
                            if tentativa >= 5:
                                raise
                            time.sleep(1)

                    anexos[ui] = None
                    response = response.get("data")
                    anexo_incluido = response.get("DocumentoFormatado")
                    tipo_anexo_incluido = response.get("tipo_documento")

                    documentos_incluidos_sei.append(anexo_incluido)
                    documentacoes_sei.add(tipo_anexo_incluido)

            except Exception as e:
                logging.error("Service error: incluir_documentos_service. Error: %s", e)
                raise
            else:
                for documentacao in documentacoes_sei:
                    tentativa = 0
                    while tentativa < 5:
                        try:
                            response = incluir_documento_documentacao_sei_service(id_solicitacao=id_solicitacao, nro_processo=nro_processo, tipo_documento=documentacao, identificacao_servidor=identificacao_servidor, identificacao_chefia=identificacao_chefia, nivel_acesso_id=nivel_acesso_id, vinculo_servidor=vinculo_servidor)
                            if response.get("status") != "success":
                                raise ConnectionError("Erro na inclusão do documento no bloco do servidor para a progressão requisitada.")
                            tentativa = 5

                        except Exception as e:
                            tentativa = tentativa + 1
                            logging.error(f"Service error: incluir_documentos_service. Error: {e}. Tentativa: {tentativa}")
                            if tentativa >= 5:
                                raise
                            time.sleep(1)

                    # Se foi incluído nessa operação adiciona a lista de inclusos. Em caso de erros deleta todos os documentos incluídos na operação.
                    response = response.get("data")
                    documento_formatado = response.get("DocumentoFormatado")
                    documentos_incluidos_sei.append((documentacao, documento_formatado))

        except Exception as e:
            tentativa = 0
            while tentativa < 5:
                try:
                    response = cancelar_documentos_erro_service(nivel_acesso_id=nivel_acesso_id, vinculo_servidor=vinculo_servidor, id_solicitacao=id_solicitacao, documentos_incluidos_sei=documentos_incluidos_sei)
                    if response.get("status") != "success":
                        raise ConnectionError("Erro na exclusão de documentos do processo SEI da requisição solicitada após erro nas gerações de documentos.")

                except Exception as e:
                    logging.error("Service error: incluir_documentos_service. Erro: %s", e)
                    tentativa = tentativa + 1
                    if tentativa >= 5:
                        raise
                    time.sleep(1)
                else:
                    tentativa = 5

            logging.error("Erro incluir_documentos_service. Erro: %s", e)
            return {"status": "error", "message": "Falha na inclusão de documentos no processo SEI.", "data": "error"}, 500
        else:
            tentativa = 0
            while tentativa < 5:
                try:
                    response = update_progressao_status_service(id_solicitacao=id_solicitacao, status="AGUARDANDO ASSINATURAS - SERVIDOR")
                    if response.get("status") != "success":
                        raise ConnectionError("Não foi possível atualizar o status da solicitação requisitada.")

                    for acelerador in documentos_incluidos_sei:
                        response = update_aceleradores_evento_service(id_solicitacao=id_solicitacao, tipo_acelerador=acelerador[0], tipo_evento="SERVIDOR", nro_evento=acelerador[1])
                        if response.get("status") != "success":
                            raise ConnectionError("Não foi possível atualizar os números dos eventos dos aceleradores que forma inseridos no processo SEI.")

                except Exception as e:
                    logging.error("Service error: incluir_documentos_service. Erro: %s", e)
                    tentativa = tentativa + 1
                    if tentativa >= 5:
                        raise
                    time.sleep(1)
                else:
                    tentativa = 5

            return {"status": "success", "message": "Documentos incluídos com sucesso no processo SEI.", "data": response.get("data")}


def editar_atuacoes_mensais_geral_service(id_progressao: int, nome: str, cargos_comissao: list, fcs_grat: list, funcoes_designadas: list, conselhos_comites: list, prioritarias: list):
    """
    Função que copia o arquivo para o diretório desejado e faz a edição dos dados cadastrados
    """
    try:
        # Busca o nível de acesso do usuário para saber me qual unidade será gerado o email
        nivel_acesso = session["nivel_acesso_atual"]["nivel"]
    
        if nivel_acesso != 1:
            caminho = rf"Z:\SUPGDP\SISTEMA_SGDP\PROGRESSAO_PROMOVE\{nome}\ATUACOES_MENSAIS_GERAL"
        else:    
            caminho = rf"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE\{nome}\ATUACOES_MENSAIS_GERAL"

        # Cria listas vazias
        lista_cargos_comissao = []
        lista_fcs_grat = []
        lista_funcoes_designadas = []
        lista_conselho_comites = []
        lista_prioritarias = []

        for index, cargo in enumerate(cargos_comissao):
            arquivo = ""

            # Verifica se está vindo algum arquivo para ser salvo
            if cargo['anexo'].filename:
                arquivo = salvar_anexo(caminho, f"Cargo. {index}-cargos_em_comissao-{cargo["id"]}", cargo['anexo'])

            lista_cargos_comissao.append({
                "id": cargo["id"],
                "simbolo": cargo["simbolo"],
                "portaria": cargo["portaria"],
                "dt_inicio": cargo["data_inicio"],
                "dt_fim": cargo["data_fim"],
                "anexo": arquivo
            })
        
        for index, fc_grat in enumerate(fcs_grat):
            arquivo = ""

            # Verifica se está vindo algum arquivo para ser salvo
            if fc_grat['anexo'].filename:
                arquivo = salvar_anexo(caminho, f"FCs_GRATs. {index}-fcs_grats-{fc_grat["id"]}", fc_grat['anexo'])

            lista_fcs_grat.append({
                "id": fc_grat["id"],
                "tipo": fc_grat["tipo"],
                "valor": fc_grat["valor"],
                "portaria": fc_grat["portaria"],
                "dt_inicio": fc_grat["data_inicio"],
                "dt_fim": fc_grat["data_fim"],
                "anexo": arquivo
            })

        for index, funcao_designada in enumerate(funcoes_designadas):
            arquivo = ""

            # Verifica se está vindo algum arquivo para ser salvo
            if funcao_designada['anexo'].filename:
                arquivo = salvar_anexo(caminho, f"Designada. {index}-funcoes_designada-{funcao_designada["id"]}", funcao_designada['anexo'])

            lista_funcoes_designadas.append({
                "id": funcao_designada["id"],
                "valor": funcao_designada["valor"],
                "portaria": funcao_designada["portaria"],
                "dt_inicio": funcao_designada["data_inicio"],
                "dt_fim": funcao_designada["data_fim"],
                "anexo": arquivo
            })

        for index, conselho_comite in enumerate(conselhos_comites):
            arquivo = ""

            # Verifica se está vindo algum arquivo para ser salvo
            if conselho_comite['anexo'].filename:
                arquivo = salvar_anexo(caminho, f"Conselho. {index}-atuacoes-{conselho_comite["id"]}", conselho_comite['anexo'])

            lista_conselho_comites.append({
                "id": conselho_comite["id"],
                "tipo": conselho_comite["tipo"],
                "objeto": conselho_comite["objeto"],
                "portaria": conselho_comite["portaria"],
                "dt_inicio": conselho_comite["data_inicio"],
                "dt_fim": conselho_comite["data_fim"],
                "anexo": arquivo
            })

        for index, prioritaria in enumerate(prioritarias):
            arquivo = ""

            # Verifica se está vindo algum arquivo para ser salvo
            if prioritaria['anexo'].filename:
                arquivo = salvar_anexo(caminho, f"Prioritaria. {index}-atuacoes-{prioritaria["id"]}", prioritaria['anexo'])

            lista_prioritarias.append({
                "id": prioritaria["id"],
                "descricao": prioritaria["descricao"],
                "portaria": prioritaria["portaria"],
                "dt_inicio": prioritaria["data_inicio"],
                "dt_fim": prioritaria["data_fim"],
                "anexo": arquivo
            })

        payload = {
            "id_progressao": id_progressao,
            "atuacoes_mensais_geral": {
                "cargo_em_comissao": lista_cargos_comissao,
                "fcs_grats": lista_fcs_grat,
                "funcao_designada": lista_funcoes_designadas,
                "conselhos_comites": lista_conselho_comites,
                "prioritarias": lista_prioritarias
            }
        }
        
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/editar_atuacoes_mensais_geral', headers={"Content-Type": "application/json"}, json=payload)
        
        # Busca a resposta da API
        data = response.json()

        return data
    
    except Exception as e:    
        logging.error(f"Não foi possível alterar as atuações mensais - Erro: {str(e)}")
        return {"message": f"Não foi possível alterar as atuações mensais - Problema no service (PORTAL) - {str(e)}", "status": "error"}
    

def editar_atuacoes_mensais_contratos_convenios_service(id_progressao: int, nome: str, agentes_contratacao: list, gestor_fiscal: list):
    """
    
    """
    try:
        # Busca o nível de acesso do usuário para saber me qual unidade será gerado o email
        nivel_acesso = session["nivel_acesso_atual"]["nivel"]
    
        if nivel_acesso != 1:
            caminho = rf"Z:\SUPGDP\SISTEMA_SGDP\PROGRESSAO_PROMOVE\{nome}\ATUACOES_MENSAIS_CONTRATOS_CONVENIOS"
        else:    
            caminho = rf"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE\{nome}\ATUACOES_MENSAIS_CONTRATOS_CONVENIOS"

        # Cria uma lista vazia e define o caminho que será armazenado os comprovantes
        lista_agentes_contratacao = []
        lista_gestor_fiscal = []

        for atuacao in agentes_contratacao:
            processos_agentes_contratacao = []

            for index, processo in enumerate(atuacao['processos']):
                arquivo = ""

                # Verifica se está vindo algum arquivo para ser salvo
                if processo['anexo'].filename:
                    arquivo = salvar_anexo(caminho, f"Agente Contratação {atuacao["id"]}_{processo["id"]}. {index}-atuacoes-{atuacao["id"]}", processo['anexo'])

                processos_agentes_contratacao.append({
                    "processo": processo['processo'],
                    "objeto": processo['objeto'],
                    "portaria": processo['portaria'],
                    "anexo": arquivo
                })

            lista_agentes_contratacao.append({
                "designado": atuacao['designado'],
                "periodo": atuacao['periodo'],
                "processos_atuados": processos_agentes_contratacao
            })
        
        for atuacao in gestor_fiscal:
            processos_gestores_fiscais = []
            
            for index, processo in enumerate(atuacao['processos']):
                arquivo = ""

                # Verifica se está vindo algum arquivo para ser salvo
                if processo['anexo'].filename:
                    arquivo = salvar_anexo(caminho, f"Gestor Fiscal {atuacao['id']}_{processo["id"]}. {index}-atuacoes-{atuacao["id"]}", processo['anexo'])

                processos_gestores_fiscais.append({
                    "id": index,
                    "processo": processo['processo'],
                    "objeto": processo['objeto'],
                    "portaria": processo['portaria'],
                    "nivel_complexidade": processo['nivel_complexidade'], 
                    "anexo": arquivo
                })

            lista_gestor_fiscal.append({
                "designado": atuacao['designado'],
                "nivel_qtd": atuacao["nivel_qtd"],
                "periodo": atuacao["periodo"],
                "processos_atuados": processos_gestores_fiscais
            })
        
        payload = {
            "id_progressao": id_progressao,
            "atuacoes_mensais_contratos_convenios": {
                "agente_contratacao": lista_agentes_contratacao,
                "gestor_fiscal": lista_gestor_fiscal
            }
        }  

        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/editar_atuacoes_mensais_contratos_convenios', headers={"Content-Type": "application/json"}, json=payload)
            
        # Busca a resposta da API
        data = response.json()

        return data

    except Exception as e:

        logging.error(f"Não foi possível editar atuações mensais dos contratos e convênios. {str(e)}")
        return {"message": f"Não foi possivel editar atuaçãoes mensais dos contratos e convênios. Erro no service (PORTAL): {str(e)}", "status": "error"}


def editar_atuacoes_unicas_service(id_progressao: int, nome: str, dados_issn: list, dados_isbn: list, dados_evento: list, dados_pc: list, dados_estagio: list):
    """
    Função que copia o arquivo para o diretório desejado e faz a edição dos dados cadastrados
    """
    try:
        # Busca o nível de acesso do usuário para saber me qual unidade será gerado o email
        nivel_acesso = session["nivel_acesso_atual"]["nivel"]
    
        if nivel_acesso != 1:
            caminho = rf"Z:\SUPGDP\SISTEMA_SGDP\PROGRESSAO_PROMOVE\{nome}\ATUACOES_UNICAS"
        else:    
            caminho = rf"Z:\SUPGDP\PSS_REGIONAIS\DOCUMENTOS\PROGRESSAO_PROMOVE\{nome}\ATUACOES_UNICAS"

        # Cria uma lista vazia e define o caminho que será armazenado os comprovantes
        lista_dados_issn = []
        lista_dados_isbn = []
        lista_dados_eventos = []
        lista_dados_pc = []
        lista_dados_estagio = []
 
        for index, issn in enumerate(dados_issn):
            arquivo = ""
 
            # Verifica se está vindo algum arquivo para ser salvo
            if issn['anexo'].filename:
                arquivo = salvar_anexo(caminho, f"ISSN. {index}-publicacoes-{issn["id"]}", issn['anexo'])
 
            lista_dados_issn.append({
                "faixa": issn["faixa"],
                "titulo": issn["titulo"],
                "periodico": issn["periodico"],
                "numero": issn["numero"],
                "relacao": issn["relacao"],
                "dt_publicacao": issn["data_da_publicacao"],
                "anexo": arquivo
            })
       
        for index, isbn in enumerate(dados_isbn):
            arquivo = ""
 
            # Verifica se está vindo algum arquivo para ser salvo
            if isbn['anexo'].filename:
                arquivo = salvar_anexo(caminho, f"ISBN. {index}-publicacoes-{isbn["id"]}", isbn['anexo'])
 
            lista_dados_isbn.append({
                "faixa": isbn["faixa"],
                "titulo": isbn["titulo"],
                "editora": isbn["editora"],
                "numero": isbn["numero"],
                "relacao": isbn["relacao"],
                "dt_publicacao": isbn["data_da_publicacao"],
                "anexo": arquivo
            })
 
        for index, evento in enumerate(dados_evento):
            arquivo = ""
 
            # Verifica se está vindo algum arquivo para ser salvo
            if evento['anexo'].filename:
                arquivo = salvar_anexo(caminho, f"Pub_evento. {index}-publicacoes-{evento["id"]}", evento['anexo'])
 
            lista_dados_eventos.append({
                "abrangencia": evento["abrangencia"],
                "titulo": evento["titulo"],
                "nome": evento["nome"],
                "relacao": evento["relacao"],
                "dt_aprovacao": evento["dt_aprovacao"],
                "anexo": arquivo
            })
 
        for index, patente_cultivar in enumerate(dados_pc):
            arquivo = ""
 
            # Verifica se está vindo algum arquivo para ser salvo
            if patente_cultivar['anexo'].filename:
                arquivo = salvar_anexo(caminho, f"Cultivar. {index}-publicacoes-{patente_cultivar["id"]}", patente_cultivar['anexo'])
 
            lista_dados_pc.append({
                "faixa": patente_cultivar["faixa"],
                "descricao": patente_cultivar["descricao"],
                "orgao_registrador": patente_cultivar["orgao_registrador"],
                "registro": patente_cultivar["registro"],
                "relacao": patente_cultivar["relacao"],
                "dt_registro": patente_cultivar["dt_registro"],
                "anexo": arquivo
            })
 
        for index, estagio in enumerate(dados_estagio):
            arquivo = ""
 
            # Verifica se está vindo algum arquivo para ser salvo
            if estagio['anexo'].filename:
                arquivo = salvar_anexo(caminho, f"Estagio. {index}-atuacoes-{estagio["id"]}", estagio['anexo'])
 
            lista_dados_estagio.append({
                "titulo": estagio["titulo"],
                "descricao": estagio["descricao"],
                "edital": estagio["edital"],
                "carga_horaria": estagio["carga_horaria"],
                "dt_inicio": estagio["dt_inicio"],
                "dt_fim": estagio["dt_termino"],
                "duracao": estagio["duracao_meses"],
                "anexo": arquivo
            })
 
        payload = {
            "id_progressao": id_progressao,
            "atuacoes_unicas": {
                "publicacoes_issn": lista_dados_issn,
                "publicacoes_isbn": lista_dados_isbn,
                "publicacoes_eventos": lista_dados_eventos,
                "publicacoes_patente_cultivar": lista_dados_pc,
                "estagio_pos_doutoral": lista_dados_estagio
            }
        }
       
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/editar_atuacoes_unicas', headers={"Content-Type": "application/json"}, json=payload)
       
        # Busca a resposta da API
        data = response.json()
 
        return data
   
    except Exception as e:    
        logging.error(f"Não foi possível alterar as atuações mensais - Erro: {str(e)}")
        return {"message": f"Não foi possível alterar as atuações mensais - Problema no service (PORTAL) - {str(e)}", "status": "error"}


def buscar_dados_aceleradores_service(id_progressao: int, acelerador: str):
    """
    Função que busca os dados que aparecem no modal de edição dos aceleradores
    """

    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/buscar_dados_aceleradores?id_progressao={id_progressao}&acelerador={acelerador}', headers={"Content-Type": "application/json"})

    return response.json()


def salvar_anexo(caminho: str, prefix: str, fileObject):
    """
    Função que fica por conta de salvar os anexos no caminho informado
    """
    # Veririca se a pasta existe e cria caso necessário
    pasta = Path(caminho)
    pasta.mkdir(parents=True, exist_ok=True)

    arquivo = f"{prefix}{Path(fileObject.filename).suffix}"
    
    # Deleta arquivos com o mesmo id e tipo
    arquivos_caminho = [os.path.splitext(doc)[0] for doc in os.listdir(caminho)]
    doc_id = re.match(r"(.+?)\.", prefix).group()
    doc_tipo = re.search(r"\d+$", prefix).group()
    for doc in arquivos_caminho:
        if re.match(r"(.+?)\.", doc).group() == doc_id and re.search(r"\d+$", doc).group() == doc_tipo:
            doc_caminho_completo = os.path.join(caminho, doc)
            os.remove(doc_caminho_completo+".pdf")

    # Cria uma cópia na pasta do servidor
    fileObject.save(rf"{caminho}\{arquivo}")

    return arquivo


def buscar_dados_pessoais_service(id_progressao: int):
    """
    Service que busca os dados pessoais do servidor e da chefia para exibir no modal de edição
    """
    
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/buscar_dados_pessoais?id_progressao={id_progressao}', headers={"Content-Type": "application/json"})
    
    return response.json()


def salvar_dados_pessoais_service(dados: dict):
    """
    Service que salva os dados do servidor que foram inseridos no modal
    """

    # Faz a requisição para a api enviando os dados a serem salvos
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/editar_dados_pessoais', headers={"Content-Type": "application/json"}, json={"dados": dados})

    return response


def validar_comissao_service(progressao_id: int, avaliacoes: dict, acelerador: str):
    """
    Service que envia a análise feita pela comissão
    """

    # Faz a requisição para a api enviando os dados a serem salvos
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/validar_comissao', headers={"Content-Type": "application/json"}, json={"dados": {"progressao_id": progressao_id, "avaliacoes": avaliacoes, "acelerador": acelerador}})

    return response


def buscar_membros_comissao_service(id_progressao: int) -> dict:
    """
    Busca a composição vigente da comissão e se a comissão já validou todos os itens da solicitação
    """
    try:
        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/buscar_membros_comissao', params={"id_progressao": id_progressao}, timeout=300)

        return response.json()

    except Exception as e:
        logging.error(f"Erro ao buscar os membros da comissão: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": f"Não foi possível buscar os membros da comissão. Problema no service (PORTAL) - {str(e)}"}


def buscar_blocos_assinatura_comissao_service() -> dict:
    """
    Busca os blocos de assinatura da comissão (CSEF) disponíveis para a inclusão dos documentos
    """
    try:
        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/buscar_blocos_assinatura_csef', timeout=300)

        return response.json()

    except Exception as e:
        logging.error(f"Erro ao buscar os blocos de assinatura da comissão: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": f"Não foi possível buscar os blocos de assinatura da comissão. Problema no service (PORTAL) - {str(e)}"}


def salvar_membros_comissao_service(id_progressao: int, membros: list) -> dict:
    """
    Salva a composição vigente da comissão a partir dos CPFs informados
    """
    try:
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/salvar_membros_comissao', json={"id_progressao": id_progressao, "membros": membros}, timeout=300)

        return response.json()

    except Exception as e:
        logging.error(f"Erro ao salvar os membros da comissão: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": f"Não foi possível salvar os membros da comissão. Problema no service (PORTAL) - {str(e)}"}


def executar_com_tentativas(funcao, *args, **kwargs) -> dict:
    """
    Executa a função até 5 vezes, aguardando 1 segundo entre as tentativas, até que ela retorne status de sucesso
    """
    for tentativa in range(1, 6):
        try:
            response = funcao(*args, **kwargs)
            if response.get("status") != "success":
                raise ConnectionError(response.get("message", "Retorno sem sucesso."))
            return response

        except Exception as e:
            logging.error(f"Service error: {funcao.__name__}. Erro: {e}. Tentativa: {tentativa}")
            if tentativa == 5:
                raise
            time.sleep(1)


def incluir_documento_bloco_comissao_service(documento: str, id_bloco: int) -> dict:
    """
    Inclui o documento no bloco de assinatura da comissão
    """
    response = requisicao_incluir_documento_bloco(23850, id_bloco, documento, "Documento da comissão do PROMOVE inserido no bloco via API")
    data = response.json()

    if not response.ok or data.get("status") == "error":
        return {"status": "error", "message": data.get("message", f"Não foi possível incluir o documento {documento} no bloco de assinatura.")}

    return {"status": "success", "message": "Documento incluído no bloco de assinatura."}


def retirar_documento_bloco_comissao_service(documento: str, id_bloco: int = None) -> dict:
    """
    Retira o documento do bloco de assinatura da comissão
    """
    response = requisicao_retirar_documento_bloco(23850, id_bloco, documento)
    data = response.json()

    if not response.ok or data.get("status") == "error":
        return {"status": "error", "message": data.get("message", f"Não foi possível retirar o documento {documento} do bloco de assinatura.")}

    return {"status": "success", "message": "Documento retirado do bloco de assinatura."}


def incluir_documentos_comissao_service(dados_requisicao: dict) -> tuple:
    """
    Gera no processo SEI um documento da comissão por acelerador validado (Titulação Acadêmica e Atuações Únicas),
    inclui os documentos no bloco de assinatura da comissão e encaminha a solicitação para as assinaturas da comissão.
    """
    try:
        TIPOS_DOCUMENTO_COMISSAO = {"Titulação Acadêmica": "TITULOS", "Atuações Únicas": "ATUACOES_UNICAS"}
        # ========================================================================================================================================
        # Validação dos dados enviados
        # ========================================================================================================================================
        id_solicitacao = int(dados_requisicao.get("id_solicitacao"))
        nro_processo = int(dados_requisicao.get("nro_processo"))
        vinculo_servidor = int(dados_requisicao.get("vinculo_servidor"))
        membros = [membro for membro in dados_requisicao.get("comissao", []) if membro.get("cpf")]
        aceleradores = [acelerador for acelerador in dados_requisicao.get("documentos", []) if acelerador in TIPOS_DOCUMENTO_COMISSAO.keys()]
        nro_bloco = int(dados_requisicao.get("nro_bloco")) if dados_requisicao.get("nro_bloco") else None

        if not membros:
            raise ValueError("Informe ao menos um membro da comissão.")

        if not aceleradores:
            raise ValueError("A solicitação não possui aceleradores validados pela comissão.")

        if nro_bloco is None:
            raise ValueError("Selecione o bloco de assinatura da comissão.")

        nivel_acesso_id = None
        for acesso in session["acessos"]:
            if acesso["sistema_id"] == 49:
                nivel_acesso_id = acesso["nivel_acesso_id"]
                break

        response = buscar_dados_pessoais_progressao_service(solicitacao_id=id_solicitacao)
        if response["status"] != "success":
            raise ValueError(response["message"])

        identificacao_servidor = response["data"].get("identificacao_servidor")
        identificacao_chefia = response["data"].get("identificacao_chefia")

    except Exception as e:
        logging.error(f"Erro incluir_documentos_comissao_service. Erro: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": f"Dados da requisição não enviados ou inválidos - {str(e)}", "data": "error"}, 500

    # ========================================================================================================================================
    # Geração dos documentos e inclusão no bloco de assinatura
    # ========================================================================================================================================
    documentos_incluidos_sei = []
    documentos_no_bloco = []

    try:
        for acelerador in aceleradores:
            response = executar_com_tentativas(incluir_documento_documentacao_sei_service, id_solicitacao=id_solicitacao, nro_processo=nro_processo, tipo_documento=TIPOS_DOCUMENTO_COMISSAO[acelerador], identificacao_servidor=identificacao_servidor, identificacao_chefia=identificacao_chefia, nivel_acesso_id=nivel_acesso_id, vinculo_servidor=vinculo_servidor, identificacao_comissao=membros, comissao=True)
            documento_formatado = response["data"].get("DocumentoFormatado")
            documentos_incluidos_sei.append((acelerador, documento_formatado))

            executar_com_tentativas(incluir_documento_bloco_comissao_service, documento_formatado, nro_bloco)
            documentos_no_bloco.append(documento_formatado)

    except Exception as e:
        logging.error(f"Erro incluir_documentos_comissao_service. Erro: {e}\n{traceback.format_exc()}")

        # Desfaz o que foi incluído: retira os documentos do bloco e exclui os documentos gerados no processo
        try:
            for documento in documentos_no_bloco:
                executar_com_tentativas(retirar_documento_bloco_comissao_service, documento, nro_bloco)

            if documentos_incluidos_sei:
                executar_com_tentativas(cancelar_documentos_erro_service, nivel_acesso_id=nivel_acesso_id, vinculo_servidor=vinculo_servidor, id_solicitacao=id_solicitacao, documentos_incluidos_sei=documentos_incluidos_sei)

        except Exception as e:
            logging.error(f"Erro ao desfazer a geração dos documentos da comissão. Erro: {e}\n{traceback.format_exc()}")
            return {"status": "error", "message": f"Falha na geração dos documentos da comissão e não foi possível desfazer a inclusão. Verifique os documentos {', '.join(doc[1] for doc in documentos_incluidos_sei)} no processo SEI.", "data": "error"}, 500

        return {"status": "error", "message": "Falha na inclusão dos documentos da comissão no processo SEI.", "data": "error"}, 500

    # ========================================================================================================================================
    # Atualização dos eventos dos aceleradores e do status da solicitação
    # ========================================================================================================================================
    try:
        for acelerador, documento_formatado in documentos_incluidos_sei:
            executar_com_tentativas(update_aceleradores_evento_service, id_solicitacao=id_solicitacao, tipo_acelerador=TIPOS_DOCUMENTO_COMISSAO[acelerador], tipo_evento="COMISSÃO", nro_evento=documento_formatado)

        executar_com_tentativas(update_progressao_status_service, id_solicitacao=id_solicitacao, status="AGUARDANDO ASSINATURAS - COMISSÃO")

    except Exception as e:
        logging.error(f"Erro ao atualizar a solicitação após gerar os documentos da comissão. Erro: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": f"Os documentos {', '.join(doc[1] for doc in documentos_incluidos_sei)} foram gerados, mas não foi possível atualizar a solicitação. Entre em contato com o suporte.", "data": "error"}, 500

    return {"status": "success", "message": "Documentos da comissão incluídos no processo SEI e no bloco de assinatura.", "data": [doc[1] for doc in documentos_incluidos_sei]}


def confirmar_assinaturas_comissao_service(id_progressao: int) -> dict:
    """
    Confirma na API se os documentos da comissão foram assinados (a API grava a data de assinatura e muda o status para AGUARDANDO PORTARIA).
    """
    try:
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/confirmar_assinaturas_comissao', json={"id_progressao": id_progressao}, timeout=300)
        data = response.json()

        return data

    except Exception as e:
        logging.error(f"Erro ao confirmar as assinaturas da comissão: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": f"Não foi possível confirmar as assinaturas da comissão. Problema no service (PORTAL) - {str(e)}"}


def buscar_dados_chefia_service(cpf: str):
    """
    Service que busca os dados da chefia através do CPF informado
    """

    # Faz a requisição para a api enviando os dados a serem salvos
    response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/buscar_dados_chefia?cpf={cpf}', headers={"Content-Type": "application/json"})

    return response.json()


def encaminhar_para_chefia_service(id_solicitacao: int, processo: int):
    """
    Envia um comunicado para a chefia via SEI, cria um usuário para a chefia caso necessário e encaminha o processo para a unidade pertinente.
    """
    try:
        # Busca o nível de acesso do usuário para saber me qual unidade será gerado o email
        nivel_acesso = session["nivel_acesso_atual"]["nivel"]

        if nivel_acesso != 1 and nivel_acesso != 10:
            unidade_id = 23850
        else:
            unidade_id = session['modulacao']['unidade']['mdl']

        # Busca os dados pessoais do servidor
        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/buscar_dados_pessoais?id_progressao={id_solicitacao}', headers={"Content-Type": "application/json"})
        dados = response.json()

        if dados["status"] == "error":
            return {"status": "error", "message": f"{dados["message"]} - Tente novamente."}

        # Busca os dados da chefia
        response = requests_session.get(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/buscar_dados_chefia?cpf={dados["dados_chefia"]["cpf_chefia"]}', headers={"Content-Type": "application/json"})
        dados_chefia = response.json()

        if dados_chefia["status"] == "error":
            return {"status": "error", "message": f"{dados_chefia["message"]} - Tente novamente."}

        dados_chefia = dados_chefia["dados"]

        # Define as variáveis para fazer o encaminhamento
        nome_chefia = dados["dados_chefia"]["nome_chefia"]
        nome_servidor = dados["dados_servidor"]["nome_servidor"]
        mdl_chefia = dados_chefia["mdl"]
        unidade_chefia = dados_chefia["unidade"]
        email_chefia = dados["dados_chefia"]["email_chefia"]
        cpf_chefia = dados_chefia['cpf']

        # Concede acesso a chefia
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/conceder_acesso_chefia', headers={"Content-Type": "application/json"}, json={"cpf": cpf_chefia})
        data = response.json()

        if data['status'] == "error":
            return {"message": f"{data['message']} - Tente novamente.", "status": "error"}

        # Faz o encaminhamento do processo para a unidade da chefia
        response = requisicao_enviar_processo(unidade_id, processo, [str(mdl_chefia)])
        data = response.json()

        if data['status'] == "error":
            return {"message": f"Não foi possivel fazer o encaminhamento para a unidade: {dados_chefia["unidade"]} - Tente novamente.", "status": "error"}

        # Guarda a unidade que foi encaminhada
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/salvar_unidade_encaminhada', headers={"Content-Type": "application/json"}, json={"id_progressao": id_solicitacao, "unidade": mdl_chefia})
        data = response.json()

        if data['status'] == "error":
            return {"message": f"Não foi possivel salvar unidade de encaminhamento: {dados_chefia["unidade"]} - Tente novamente.", "status": "error"}
        
        # Encaminha o email
        email = encaminhar_email_chefia(processo, unidade_id, nome_chefia, nome_servidor, mdl_chefia, unidade_chefia, email_chefia)

        if email['status'] == "error":
            return {"message": f'{email["message"]} - Tente Novamente', "status": "error"}

        # Faz a alteração do status do para análise da chefia
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/alterar_status_progressao', headers={"Content-Type": "application/json"}, json={"id_progressao": id_solicitacao, "status": "AGUARDANDO ANÁLISE - CHEFIA"})
        data = response.json()
        
        if data["status"] == "error":
            return {"message": f'{dados["message"]} - Contate o administrador!', "status": "error"}

        return {"message": "Processo foi encaminhado para a chefia com sucesso!", "status": "success"}
    except Exception as e:
        return {"status": "error", "message": f"Não foi possível encaminhar para a chefia - {str(e)}"}
    

def encaminhar_email_chefia(processo: int, unidade_id: int, nome_chefia: str, nome_servidor: str, mdl_chefia: int, unidade_chefia: str, email_chefia: str):
    """
    Monta a mensagem do corpo do email e faz a requisição para a API 
    """
    try:
        global E_MAIL_COMISSAO

        # Monta a mensagem do email
        mensagem = f"""Prezado(a) {nome_chefia},

            Informamos que o(a) servidor(a) {nome_servidor} solicitou progressão de nível, conforme processo nº {processo}.

            Para que a solicitação tenha continuidade, é necessária a sua avaliação dos documentos anexados pelo(a) servidor(a). Seguem as instruções de acesso:

            1. Acesse o portal SGDP através do link: https://sgdp.educacao.go.gov.br
            2. Faça login com suas credenciais institucionais.
            3. Acesse o sistema "Progressão Promove"
            4. Pesquise pelo número do processo ({processo}) na área de consulta de processos.
            5. Analise os documentos anexados pelo(a) servidor(a).
            6. Realize a validação (aprovação ou reprovação) diretamente pelo sistema.

            O processo será encaminhado para a unidade: {mdl_chefia} - {unidade_chefia}
            Solicitamos que a análise seja realizada com a maior brevidade possível, a fim de evitar atrasos no andamento do processo.

            Qualquer dúvida, estamos à disposição.

            Atenciosamente,
            Comissão Setorial de Evolução Funcional 
        """
        
        # Faz o encaminhamento do email para a chefia
        response = requisicao_enviar_email(unidade_id, int(processo), E_MAIL_COMISSAO, email_chefia, "Nova análise te aguardando - PROMOVE", mensagem)

        if response["status"] == "error":
            return {"status": "error", "message": response["message"]}

        return {"message": "O processo foi encaminhado para a chefia com successo.", "status": "success"}

    except Exception as e:
        return {"status": "error", "message": f"Não foi possivel enviar o email - {str(e)}"}


def excluir_progressao_service(id_progressao: str):
    """
    Service que faz a exclusão de uma progressão
    """

     # Guarda a unidade que foi encaminhada
    response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_progressao_promove/excluir_progressao', headers={"Content-Type": "application/json"}, json={"id_progressao": id_progressao})
    data = response.json()

    if data["status"] == "success":
        registrar_log("info", f'A progressão {id_progressao} foi excluido.')
    
    return data


def buscar_dados_recalculo_service(nro_processo: str | int, status: str) -> dict:
    """
    Busca os dados do servidor e os afastamentos registrados na solicitação para o modal de recálculo da pontuação
    """
    try:
        dados_progressao = buscar_progressoes_solicitadas(query=nro_processo, status=status, page=1)
        solicitacoes = dados_progressao.get("solicitacoes")
        if not solicitacoes:
            return {"status": "error", "message": f"Nenhuma solicitação com o status \"{status}\" foi encontrada para o processo nro. \"{nro_processo}\".", "data": "error"}

        dados_solicitacao = solicitacoes[0]
        dados_servidor = dados_solicitacao.get("dados_pessoais", {}).get("servidor", {})
        dados_documento = dados_solicitacao.get("efetivo_exercicio", {}).get("dados_documento", {})

        # Os períodos de substituição são gravados separados, mas o cálculo os recebe junto aos afastamentos
        afastamentos = [*dados_documento.get("afastamentos_nao_considerados_efetivo_exercicio", []), *dados_documento.get("periodos_substituido", [])]

    except Exception as e:
        logging.error("Erro Service: buscar_dados_recalculo_service. Erro: %s", traceback.format_exc())
        return {"status": "error", "message": "Não foi possível buscar os dados da solicitação requisitada.", "data": "error"}
    else:
        return {
            "status": "success",
            "message": "Dados da solicitação buscados com sucesso.",
            "data": {
                "nome": dados_solicitacao.get("nome"),
                "cpf": dados_solicitacao.get("cpf"),
                "vinculo": dados_servidor.get("vinculo_efetivo"),
                "pontos": dados_solicitacao.get("pontos"),
                "afastamentos": afastamentos
            }
        }


def calcular_pontuacao_validados_service(nro_processo: str | int, status: str, afastamentos: list | None = None):
    """
    Recalcula a pontuação da solicitação e atualiza as pontuações no banco de dados.
    Quando informados, os afastamentos substituem os registrados na solicitação.
    """
    try:
        id_solicitacao, pontuacao_total_recalculada, pontuacao_excedente_recalculada, logs, req_minimos, _ = recalculo_solicitacao(nro_processo=nro_processo, status=status, afastamentos=afastamentos)

        efetivo_exercicio_desempenho = {"EFETIVO EXERCICIO": {"pontuacao": logs.get("efetivo_exercicio").get("pontuacao_total"), "dados_documento": logs.get("efetivo_exercicio")}, "DESEMPENHO": {"pontuacao": logs.get("desempenho").get("pontuacao_total"), "dados_documento": logs.get("desempenho")}}

    except Exception as e:
        logging.error("Erro Service: calcular_pontuacao_validados_service. Erro: %s", e)
        return {"status": "error", "message": "Erro no recalculo da pontuação. Pontuação não atualizada.", "data": "error"}
    else:
        try:
            response = salvar_nova_pontuacao_aceleradores(id_solicitacao=id_solicitacao, logs=logs)
            if not response:
                raise Exception("Não foi possível salvar as novas pontuações dos aceleradores no banco de dados.")

            tentativa = 0
            pontuacao_aceleradores = True
            pontuacao_desempenho = True
            while tentativa < 5:
                try:
                    # Pontuações da progressão (aceleradores)
                    if pontuacao_aceleradores:
                        response = requests_session.put(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/update_pontuacao_progressao",
                                                        json={
                                                            "id_solicitacao": id_solicitacao,
                                                            "pontuacao_total": pontuacao_total_recalculada
                                                    }, timeout=300)
                        response = response.json()
                        if response.get("status") != "success":
                            raise ConnectionError("Não foi possível editar a pontuação dos aceleradores da progressão requisitada.")
                        else:
                            pontuacao_aceleradores = False

                    # Pontuações do desempenho
                    if pontuacao_desempenho:
                        response = requests_session.put(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/update_desempenho_promove",
                                                        json={
                                                            "id_solicitacao": id_solicitacao,
                                                            "efetivo_exercicio_desempenho": efetivo_exercicio_desempenho
                                                    }, timeout=300)
                        response = response.json()
                        if response.get("status") != "success":
                            raise ConnectionError("Não foi possível editar a pontuação do desempenho da progressão requisitada.")
                        else:
                            pontuacao_desempenho = False

                    # Pontuação excedente
                    response = requests_session.put(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/pontuacao_excedente_progressao",
                                                    json={
                                                        "id_solicitacao": id_solicitacao,
                                                        "pontuacao_excedente": pontuacao_excedente_recalculada
                                                }, timeout=300)
                    response = response.json()
                    if response.get("status") != "success":
                        raise ConnectionError("Não foi possível editar a pontuação excedente da progressão requisitada.")
                
                except Exception as e:
                    tentativa = tentativa + 1
                    logging.error(f"Erro service: calcular_pontuacao_validados_service. Tentativa: {tentativa}. Erro: %s", e)
                    if tentativa >= 5:
                        raise
                    time.sleep(1)
                else:
                    tentativa = 5

        except Exception as e:
            return {"status": "error", "message": f"{e}", "data": "error"}
        else:
            if req_minimos:
                requisitos_n_atingidos = ""
                for ui, req in enumerate(req_minimos):
                    if ui == 0:
                        requisitos_n_atingidos = requisitos_n_atingidos + f"{req['requisito']}: {req['minimo']}"
                    else:
                        requisitos_n_atingidos = requisitos_n_atingidos + f"; {req['requisito']}: {req['minimo']}"
                return {"status": "Error", "message": f"A progressão solicitada não possui os requisitos mínimos para a progressão. {requisitos_n_atingidos}", "data": ""}
            return {"status": "success", "message": "A pontuação da solicitação requisitada foi recalculada e atualizada com sucesso!", "data": pontuacao_total_recalculada}


def estruturar_aceleradores_recalculo(dados_solicitacao: dict, dt_fim_ajustada: str, afastamentos: list | None = None) -> dict:
    try:
        dados_aceleradores = dados_solicitacao.get("dados_aceleradores")
        dados_aceleradores = {k: v for d in dados_aceleradores for k, v in d.items()}
        dados_servidor = dados_solicitacao.get("dados_pessoais").get("servidor")
        servidor_efetivo_exercicio = dados_solicitacao.get("efetivo_exercicio").get("dados_documento")

        dados_calculo = dict()

        dados_calculo["vinculo_servidor"] = dados_servidor["vinculo_efetivo"]
        dados_calculo["aposentadoria_especial"] = dados_servidor["aposentadoria_especial"]
        dados_calculo["nivel_atual"] = dados_servidor["nivel_atual"]
        if afastamentos is None:
            # Os períodos de substituição são gravados separados, mas o cálculo os recebe junto aos afastamentos
            afastamentos = [*servidor_efetivo_exercicio.get("afastamentos_nao_considerados_efetivo_exercicio", []), *servidor_efetivo_exercicio.get("periodos_substituido", [])]
        dados_calculo["afastamentos"] = afastamentos
        dados_calculo["dt_inicio_pontos"] = servidor_efetivo_exercicio.get("dt_inicio_pontos")
        dados_calculo["dt_fim_pontos"] = dt_fim_ajustada
        dados_calculo["dt_enquadramento"] = servidor_efetivo_exercicio.get("dt_enquadramento")
        dados_calculo["pontos_excedentes"] = servidor_efetivo_exercicio.get("pontos_excedentes", 0)

        acelerador = dados_aceleradores.get("Aperfeiçoamento", {}).get("aperfeicoamentos", {}).get("aperfeicoamentos", [])
        acelerador = [aperfeicoamento for aperfeicoamento in acelerador if aperfeicoamento.get("validacao_chefia") == "True"]
        dados_calculo["aperfeicoamentos"] = acelerador

        acelerador = dados_aceleradores.get("Titulação Acadêmica", {}).get("titulacoes_academicas", {}).get("titulacoes", [])
        acelerador = [titulacao for titulacao in acelerador if titulacao.get("validacao_chefia") == "True" and titulacao.get("validacao_csef") == "True"]
        dados_calculo["titulacoes"] = acelerador

        acelerador = dados_aceleradores.get("Mensais - Geral", {}).get("cargo_em_comissao", {}).get("cargos_em_comissao", [])
        acelerador = [cargo_em_comissao for cargo_em_comissao in acelerador if cargo_em_comissao.get("validacao_chefia") == "True"]
        acelerador = ajustar_dt_fim_com_dt_validacoes(aceleradores=acelerador, data_ajustada=dt_fim_ajustada)
        dados_calculo["cargo_comissao"] = acelerador

        acelerador = dados_aceleradores.get("Mensais - Geral", {}).get("conselhos_comites", {}).get("atuacoes", [])
        acelerador = [atuacao for atuacao in acelerador if atuacao.get("validacao_chefia") == "True"]
        acelerador = ajustar_dt_fim_com_dt_validacoes(aceleradores=acelerador, data_ajustada=dt_fim_ajustada)
        dados_calculo["conselho"] = acelerador

        acelerador = dados_aceleradores.get("Mensais - Geral", {}).get("fcs_grats", {}).get("fcs_grats", [])
        acelerador = [fc_grat for fc_grat in acelerador if fc_grat.get("validacao_chefia") == "True"]
        acelerador = ajustar_dt_fim_com_dt_validacoes(aceleradores=acelerador, data_ajustada=dt_fim_ajustada)
        dados_calculo["fcs_grats"] = acelerador

        acelerador = dados_aceleradores.get("Mensais - Geral", {}).get("funcao_designada", {}).get("funcoes_designada", [])
        acelerador = [designada for designada in acelerador if designada.get("validacao_chefia") == "True"]
        acelerador = ajustar_dt_fim_com_dt_validacoes(aceleradores=acelerador, data_ajustada=dt_fim_ajustada)
        dados_calculo["funcao_designada"] = acelerador

        acelerador = dados_aceleradores.get("Mensais - Geral", {}).get("prioritarias", {}).get("atuacoes", [])
        acelerador = [atuacao for atuacao in acelerador if atuacao.get("validacao_chefia") == "True"]
        acelerador = ajustar_dt_fim_com_dt_validacoes(aceleradores=acelerador, data_ajustada=dt_fim_ajustada)
        dados_calculo["prioritarias"] = acelerador

        acelerador = dados_aceleradores.get("Atuações Únicas", {}).get("estagio_pos_doutoral", {}).get("atuacoes", [])
        acelerador = [atuacao for atuacao in acelerador if atuacao.get("validacao_chefia") == "True" and atuacao.get("validacao_csef") == "True"]
        dados_calculo["doutoral"] = acelerador

        acelerador = dados_aceleradores.get("Atuações Únicas", {}).get("publicacoes_eventos", {}).get("publicacoes", [])
        acelerador = [publicacao for publicacao in acelerador if publicacao.get("validacao_chefia") == "True" and publicacao.get("validacao_csef") == "True"]
        dados_calculo["eventos"] = acelerador

        acelerador = dados_aceleradores.get("Atuações Únicas", {}).get("publicacoes_isbn", {}).get("publicacoes", [])
        acelerador = [publicacao for publicacao in acelerador if publicacao.get("validacao_chefia") == "True" and publicacao.get("validacao_csef") == "True"]
        dados_calculo["isbn"] = acelerador

        acelerador = dados_aceleradores.get("Atuações Únicas", {}).get("publicacoes_issn", {}).get("publicacoes", [])
        acelerador = [publicacao for publicacao in acelerador if publicacao.get("validacao_chefia") == "True" and publicacao.get("validacao_csef") == "True"]
        dados_calculo["issn"] = acelerador

        acelerador = dados_aceleradores.get("Atuações Únicas", {}).get("publicacoes_patente_cultivar", {}).get("publicacoes", [])
        acelerador = [publicacao for publicacao in acelerador if publicacao.get("validacao_chefia") == "True" and publicacao.get("validacao_csef") == "True"]
        dados_calculo["cultivar"] = acelerador

        # Especificamente para contratos e convênios a faixa é ajustada nas validações da chefia imediata
        dados_calculo["agente"] = dados_aceleradores.get("Mensais - Contratos", {}).get("agente_contratacao", {}).get("atuacoes", [])
        dados_calculo["gestor"] = dados_aceleradores.get("Mensais - Contratos", {}).get("gestor_fiscal", {}).get("atuacoes", [])

    except Exception as e:
        logging.error("Erro Service: estruturar_aceleradores_recalculo. Erro: %s", e)
        raise
    else:
        return dados_calculo


def ajustar_dt_fim_com_dt_validacoes(aceleradores: list, data_ajustada: str):
    try:
        if not aceleradores:
            return []

        for ui, acel in enumerate(aceleradores):
            if acel.get("dt_fim").casefold() == "Em curso".casefold():
                aceleradores[ui]["dt_fim_calc"] = data_ajustada

    except Exception as e:
        logging.error("Service error: ajustar_dt_fim_com_dt_validacoes. Erro: %s", e)
        raise
    else:
        return aceleradores


def salvar_nova_pontuacao_aceleradores(id_solicitacao: int, logs: dict) -> dict:
    try:
        # Busca os tipos de aceleradores presentes naquela solicitação
        response = buscar_tipos_aceleradores_service(id_solicitacao=id_solicitacao)
        if response.get("status") != "success":
            logging.error("Erro service: salvar_nova_pontuacao_aceleradores. Erro: Não foi possível discriminar os tipos de aceleradores presente na solicitação requisitada.")
            raise Exception("Erro service: salvar_nova_pontuacao_aceleradores. Erro: Não foi possível discriminar os tipos de aceleradores presente na solicitação requisitada.")
        tipos_aceleradores = response.get("data")

        for tipo in tipos_aceleradores:
            # Busca os aceleradores daquele tipo de acelerador
            response = buscar_dados_aceleradores_service(id_progressao=id_solicitacao, acelerador=tipo)
            if response.get("status") != "success":
                raise ConnectionError(f"Não foi possível ler os dados de acelerador requisitado. A atualização de pontos dos aceleradores {tipo} não foi realizada.")
            aceleradores_progressao = response.get("dados").get("aceleradores")

            # Titulações acadêmicas e aperfeiçoamentos retornam listas
            pontuacao_total = 0 # Pontuação total daquele tipo de acelerador atualizado
            if isinstance(aceleradores_progressao, dict):
                for k, v in aceleradores_progressao.items():
                    iterator = iter(logs[k])
                    next(iterator)
                    logs_lookup = {item["id"]: item for item in logs[k][next(iterator)]}

                    pontuacao_subtipo_total = 0 # Pontuação total daquele subtipo de acelerador atualizado
                    for ui, acelerador in enumerate(v):
                        pontuacao_acelerador = logs_lookup[acelerador["id"]]["pontuacao"] if acelerador.get("id") in logs_lookup.keys() else 0
                        aceleradores_progressao[k][ui]["pontuacao"] = pontuacao_acelerador
                        pontuacao_total = round(pontuacao_total + pontuacao_acelerador, 4)
                        pontuacao_subtipo_total = round(pontuacao_subtipo_total + pontuacao_acelerador, 4)
            else:
                subtipo = "titulacoes_academicas" if tipo == "Titulação Acadêmica" else "aperfeicoamentos"
                iterator = iter(logs[subtipo])
                next(iterator)
                logs_lookup = {item["id"]: item for item in logs[subtipo][next(iterator)]}

                pontuacao_subtipo_total = 0 # Pontuação total daquele subtipo de acelerador atualizado
                for ui, acelerador in enumerate(aceleradores_progressao):
                    pontuacao_acelerador = logs_lookup[acelerador["id"]]["pontuacao"] if acelerador.get("id") in logs_lookup.keys() else 0
                    aceleradores_progressao[ui]["pontuacao"] = pontuacao_acelerador
                    pontuacao_total = round(pontuacao_total + pontuacao_acelerador, 4)
                    pontuacao_subtipo_total = round(pontuacao_subtipo_total + pontuacao_acelerador, 4)

            # Tenta editar 5 vezes antes de falhar a operação
            tentativas = 0
            while tentativas < 5:
                try:
                    match tipo:
                        case "Mensais - Contratos":
                            response = requests_session.post(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/editar_atuacoes_mensais_contratos_convenios", json={ "id_progressao": id_solicitacao, "atuacoes_mensais_contratos_convenios": aceleradores_progressao }, timeout=300)
                        case "Mensais - Geral":
                            response = requests_session.post(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/editar_atuacoes_mensais_geral", json={ "id_progressao": id_solicitacao, "atuacoes_mensais_geral": aceleradores_progressao }, timeout=300)
                        case "Atuações Únicas":
                            response = requests_session.post(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/editar_atuacoes_unicas", json={ "id_progressao": id_solicitacao, "atuacoes_unicas": aceleradores_progressao }, timeout=300)
                        case "Titulação Acadêmica":
                            response = requests_session.post(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/editar_titulos", json={ "id_progressao": id_solicitacao, "titulos": aceleradores_progressao }, timeout=300)
                        case "Aperfeiçoamento":
                            response = requests_session.post(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/editar_aperfeicoamentos", json={ "id_progressao": id_solicitacao, "aperfeicoamentos": aceleradores_progressao }, timeout=300)

                    response = response.json() 
                    if response.get("status") != "success":
                        raise ConnectionError(f"Erro: Erro na edição dos aceleradores requisitados; tipo requisitado: {tipo}.")

                except Exception as e:
                    logging.error(f"Erro service: salvar_nova_pontuacao_aceleradores. Erro: %s", e)
                    tentativas = tentativas + 1
                    if tentativas < 5:
                        time.sleep(1)
                    else:
                        raise ConnectionError(f"Erro: Erro na edição dos aceleradores requisitados; tipo requisitado: {tipo}.")
                else:
                    tentativas = 5

                    tentativas_pontuacao_total = 0
                    while tentativas_pontuacao_total < 5:
                        try:
                            response = update_pontuacao_total_service(id_solicitacao=id_solicitacao, pontuacao_total=pontuacao_total, tipo_acelerador=tipo)

                            if response.get("status") != "success":
                                raise ConnectionError(f"Não foi possível atualizar a pontuação total do acelerador requisitado. Acelerador requisitado: {tipo}")

                        except Exception as e:
                            logging.error(f"Erro service: salvar_nova_pontuacao_aceleradores. Erro: Não foi possível atualizar a pontuação total do acelerador requisitado; tentativa: {tentativas_pontuacao_total}. Erro: %s", e)
                            tentativas_pontuacao_total = tentativas_pontuacao_total + 1
                            if tentativas_pontuacao_total < 5:
                                time.sleep(1)
                            else:
                                raise
                        else:
                            tentativas_pontuacao_total = 5
    
    except Exception as e:
        logging.error("Erro service: salvar_nova_pontuacao_aceleradores. Erro: Não foi possível salvar as novas pontuações dos aceleradores no banco de dados. Erro: %s", e)
        return False
    else:
        return True


def buscar_tipos_aceleradores_service(id_solicitacao: int) -> dict:
    try:
        id_solicitacao = int(id_solicitacao)

        response = requests_session.get(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/read_tipos_aceleradores",
                                params={
                                    "id_solicitacao": id_solicitacao
                                },
                                timeout=300)
        response = response.json() 
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível buscar os tipos de aceleradores da solicitação requisitada.")

        data = response.get("data")

    except Exception as e:
        logging.error("Erro service: buscar_tipos_aceleradores_service. Erro: %s", e)
        return {"status": "error", "message": "Não foi possível buscar os tipos de aceleradores da solicitação requisitada.", "data": "error"}
    else:
        return {"status": "success", "message": "Tipos de aceleradores da solicitação requisitada buscados com sucesso!", "data": data}


def update_pontuacao_total_service(id_solicitacao: int | str, pontuacao_total: float | str, tipo_acelerador: str) -> dict:
    try:
        id_solicitacao = int(id_solicitacao)
        pontuacao_total = float(pontuacao_total)
        if tipo_acelerador not in ("Mensais - Contratos", "Mensais - Geral", "Atuações Únicas", "Titulação Acadêmica", "Aperfeiçoamento"):
            raise ValueError("Tipo de acelerador enviado para a atualização da pontuação total inválido ou ausente.")

        response = requests_session.put(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/update_pontuacao_total",
                                json={
                                    "id_solicitacao": id_solicitacao,
                                    "pontuacao_total": pontuacao_total,
                                    "tipo_acelerador": tipo_acelerador
                                },
                                timeout=300)
        response = response.json() 
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível atualizar a pontuação total da solicitação requisitada.")

        data = response.get("data")

    except Exception as e:
        logging.error("Erro service: update_pontuacao_total_service. Erro: %s", e)
        return {"status": "error", "message": "Não foi possível atualizar a pontuação total da solicitação requisitada.", "data": "error"}
    else:
        return {"status": "success", "message": "Pontuação total da solicitação requisitada atualizada com sucesso!", "data": data}


def buscar_dados_pessoais_progressao_service(solicitacao_id: int) -> dict:
    try:
        response = requests_session.get(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/read_dados_pessoais_solicitacao",
                                params={
                                    "id_solicitacao": solicitacao_id,
                                },
                                timeout=300)
        response = response.json() 
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível realizar a leitura de dados pessoais da solicitação requisitada.")

        data = response.get("data")

    except Exception as e:
        logging.error("Service error: buscar_dados_pessoais_service. Error: %s", e)
        return {"status": "error", "message": "Erro na busca de dados pessoais da solicitação requisitada.", "data": "error"}
    else:
        return {"status": "success", "message": "Dados pessoais da solicitação requisitada buscados com sucesso!", "data": data}


def incluir_anexo_documentacao_sei_service(id_procedimento: int, id_progressao: int, nivel_acesso_id: int, vinculo_servidor: int, documento):
    try:
        response = requests_session.post(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/incluir_anexo_documentacao_sei",
                                json={
                                    "id_procedimento": id_procedimento,
                                    "id_progressao": id_progressao,
                                    "nivel_acesso_id": nivel_acesso_id,
                                    "vinculo_servidor": vinculo_servidor,
                                    "documento": documento
                                },
                                timeout=300)
        response = response.json() 
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível realizar a inclusão do anexo no processo da solicitação requisitada.")

        data = response.get("data")

    except Exception as e:
        logging.error("Service error: incluir_anexo_documentacao_sei_service. Erro: %s", e)
        raise
    else:
        return {"status": "success", "message": "Anexo incluso ao processo com sucesso!", "data": data}


def incluir_documento_documentacao_sei_service(id_solicitacao: int, nro_processo: int, tipo_documento: str, identificacao_servidor: dict, identificacao_chefia: dict, nivel_acesso_id: int, vinculo_servidor: int, identificacao_comissao: list = None, comissao=False):
    try:
        payload = {
            "id_progressao": id_solicitacao,
            "id_procedimento": nro_processo,
            "identificacao_servidor": identificacao_servidor,
            "identificacao_chefia": identificacao_chefia,
            "nivel_acesso_id": nivel_acesso_id,
            "vinculo_servidor": vinculo_servidor,
            "tipo_documento": tipo_documento,
            "comissao": comissao
        }

        # Os membros da comissão só são enviados na geração dos documentos da comissão
        if identificacao_comissao is not None:
            payload["identificacao_csef"] = identificacao_comissao

        response = requests_session.post(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/incluir_documento_documentacao_sei",
                                json=payload,
                                timeout=300)
        response = response.json() 
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível realizar a leitura de dados pessoais da solicitação requisitada.")

        data = response.get("data")

    except Exception as e:
        logging.error("Service error: incluir_documento_documentacao_sei_service. Erro: %s", e)
        raise
    else:
        return {"status": "success", "message": "Documento incluso ao processo com sucesso!", "data": data}


def update_progressao_status_service(id_solicitacao: int, status: str) -> dict:
    try:
        id_solicitacao = int(id_solicitacao)

        response = requests_session.post(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/update_progressao_status",
                                json={
                                    "id_solicitacao": id_solicitacao,
                                    "status": status
                                },
                                timeout=300)
        response = response.json() 
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível realizar a atualização de status da solicitação requisitada.")

        data = response.get("data")

    except Exception as e:
        logging.error("Service error: update_progressao_status_service. Erro: %s", e)
        return {"status": "error", "message": "Não foi possível atualizar o status da progressão requisitada.", "data": ""}
    else:
        return {"status": "success", "message": "Status do processo atualizado com sucesso!", "data": data}


def cancelar_documentos_erro_service(nivel_acesso_id: int, vinculo_servidor: int, id_solicitacao: int, documentos_incluidos_sei: list) -> dict:
    try:
        nivel_acesso_id = int(nivel_acesso_id)
        vinculo_servidor = int(vinculo_servidor)
        id_solicitacao = int(id_solicitacao)
        if not isinstance(documentos_incluidos_sei, list):
            raise ValueError("Parâmetro de \"documentos_incluidos_sei\" incorreto ou inválido, esperava-se \"list\".")
        documentos_incluidos_sei = [item[1] for item in documentos_incluidos_sei]
        
        response = requests_session.post(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/cancelar_documentos_erro",
                                json={
                                    "id_solicitacao": id_solicitacao,
                                    "documentos_incluidos_sei": documentos_incluidos_sei,
                                    "nivel_acesso_id": nivel_acesso_id,
                                    "vinculo_servidor": vinculo_servidor
                                },
                                timeout=300)
        response = response.json() 
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível excluir os documentos criados no processo SEI da solicitação requisitada.")

        data = response.get("data")

    except Exception as e:
        logging.error("Service error: cancelar_documentos_erro_service. Erro: %s", e)
        return {"status": "error", "message": "Erro na exclusão de documentos criados no processo SEI da solicitação requisitada.", "data": ""}
    else:
        return {"status": "success", "message": "Documentos excluídos com sucesso do processo SEI da solicitação requisitada!", "data": data}


def update_aceleradores_evento_service(id_solicitacao: int, tipo_acelerador: str, tipo_evento: str, nro_evento: int):
    try:
        response = requests_session.put(os.getenv("API_BASE_URL")+"/api/sistema_de_progressao_promove/update_aceleradores_evento",
                                json={
                                    "id_solicitacao": id_solicitacao,
                                    "tipo_acelerador": tipo_acelerador,
                                    "tipo_evento": tipo_evento,
                                    "nro_evento": nro_evento
                                },
                                timeout=300)
        response = response.json() 
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível atualizar os eventos dos aceleradores inseridos no banco de dados.")

        data = response.get("data")

    except Exception as e:
        logging.error("Service error: cancelar_documentos_erro_service. Erro: %s", e)
        return {"status": "error", "message": "Erro na exclusão de documentos criados no processo SEI da solicitação requisitada.", "data": ""}
    else:
        return {"status": "success", "message": "Documentos excluídos com sucesso do processo SEI da solicitação requisitada!", "data": data}


def gerar_relatorio_progressao_pdf_service(nro_processo: int, id_solicitacao: int, hide_sensitive_data: bool = False):
    try:
        response = buscar_progressoes_solicitadas(query=nro_processo, page=1, status="TODOS", id_solicitacao=id_solicitacao)
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível consultar a solicitação de progressão requisitada.") 
        dados_progressao = response.get("solicitacoes")[0]
        if not dados_progressao:
            return {"status": "success", "message": "O relatório não foi gerado, porém não houve nenhum erro no tratamento da solicitação. O processo requisitado não possui nenhuma solicitação em aberto.", "data": ""}

        dados_servidor = dados_progressao.get("dados_pessoais").get("servidor")
        dados_chefia = dados_progressao.get("dados_pessoais").get("chefia")
        dados_chefia["telefone"] = dados_chefia["telefone"].replace("+", "").replace("-", "").replace(" ", "").replace(")", "").replace("(", "")
        dados_servidor["telefone"] = dados_servidor["telefone"].replace("+", "").replace("-", "").replace(" ", "").replace(")", "").replace("(", "")
        dados_comissao = dados_progressao.get("dados_pessoais").get("comissao")
        efetivo_exercicio = dados_progressao.get("efetivo_exercicio")
        detalhes_progressao = {"proximo_nivel": dados_progressao.get("proximo_nivel") or " — ", "intersticio": efetivo_exercicio.get("intersticio") or " — ", "excedente": dados_progressao.get("pontos_excedentes") or " — ", "dt_enquadramento": efetivo_exercicio.get("dt_enquadramento") or " — ", "portaria": dados_progressao.get("portaria") or " — "}
        afastamentos = efetivo_exercicio["dados_documento"]["afastamentos_nao_considerados_efetivo_exercicio"] + efetivo_exercicio["dados_documento"]["periodos_substituido"]
        desempenho = dados_progressao.get("desempenho")

        aceleradores = dados_progressao.get("aceleradores")
        dados_aceleradores = {next(iter(acelerador)): acelerador for acelerador in dados_progressao.get("dados_aceleradores")}

        e_mail_servidor_length = len(re.search(r"([^@]+)@", dados_servidor["e_mail"]).group(1)) - 2 if hide_sensitive_data else None
        e_mail_servidor_dominio = re.search(r"@(.+)", dados_servidor["e_mail"]).group(0) if hide_sensitive_data else None
        e_mail_chefia_length = len(re.search(r"([^@]+)@", dados_chefia["e_mail"]).group(1)) - 2 if hide_sensitive_data else None
        e_mail_chefia_dominio = re.search(r"@(.+)", dados_chefia["e_mail"]).group(0) if hide_sensitive_data else None

    except Exception as e:
        logging.error("Service error: gerar_relatorio_progressao_pdf_service-01. Erro: %s", e)
        raise
    else:
        try:
            conveter_datas = lambda x: datetime.datetime.strptime(x, "%a, %d %b %Y %H:%M:%S %Z").strftime("%d/%m/%Y")
            html = render_template("sistema_de_progressao_promove/documentos/relatorio_progressao.html", conveter_datas=conveter_datas, nro_processo=nro_processo, dados_progressao=dados_progressao, detalhes_progressao=detalhes_progressao, dados_servidor=dados_servidor, dados_chefia=dados_chefia, dados_comissao=dados_comissao, efetivo_exercicio=efetivo_exercicio, afastamentos=afastamentos, desempenho=desempenho, aceleradores=aceleradores, dados_aceleradores=dados_aceleradores, hide_sensitive_data=hide_sensitive_data, e_mail_servidor_length=e_mail_servidor_length, e_mail_servidor_dominio=e_mail_servidor_dominio, e_mail_chefia_length=e_mail_chefia_length, e_mail_chefia_dominio=e_mail_chefia_dominio)

            response = _html_para_pdf(html=html, mensagem_erro="Erro em converter HTML para PDF.")
            response = io.BytesIO(response)
        
        except Exception as e:
            logging.error("Service error: gerar_relatorio_progressao_pdf_service-02. Erro: %s", e)
            raise
        return response


def gerar_portaria_progressao_service(nro_processo: int, id_unidade: int, numero_portaria: int, dt_implementacao: str = None):
    try:
        nro_processo = int(nro_processo)
        id_unidade = int(id_unidade)
        numero_portaria = int(numero_portaria)
        solicitacoes = list()
        solicitacoes_status_atualizados = list()

        periodo_implementacao = f"{dt_implementacao:%m/%Y}"
        dt_implementacao = f"{dt_implementacao:%d/%m/%Y}"

        paginas_totais = None
        continuar = True
        pagina = 1
        while continuar:
            response = buscar_progressoes_solicitadas(query="", status="AGUARDANDO DESPACHO", page=pagina)
            if response.get("status") != "success":
                raise ConnectionError("Não foi possível buscar toas as progressões da portaria, tente novamente.")

            if paginas_totais is None:
                paginas_totais = response.get("paginas_total")
            if pagina < paginas_totais:
                pagina = pagina + 1
            else:
                continuar = False

            for solicitacao in response.get("solicitacoes"):
                # cargo_efetivo = solicitacao.get("dados_pessoais").get("servidor").get("cargo_efetivo").strip().upper()
                cargo_efetivo = "AGENTE ADMINISTRATIVO EDUCACIONAL TÉCNICO - 22.493" # if cargo_efetivo in AGENTE_TECNICO else cargo_efetivo

                solicitacoes.append({
                    "id_solicitacao": solicitacao.get("id_solicitacao"),
                    "nro_processo": solicitacao.get("processo"),
                    "nome_servidor": solicitacao.get("dados_pessoais").get("servidor").get("nome_servidor").upper(),
                    "cpf_servidor": solicitacao.get("dados_pessoais").get("servidor").get("cpf_servidor"),
                    "vinculo_servidor": solicitacao.get("dados_pessoais").get("servidor").get("vinculo_efetivo"),
                    "nivel_atual": solicitacao.get("nivel_atual"),
                    "nivel_previsto": solicitacao.get("proximo_nivel"),
                    "pontuacao_total": solicitacao.get("pontos"),
                    "pontuacao_excedente": solicitacao.get("pontos_excedentes"),
                    "cargo_efetivo": cargo_efetivo
                })
        solicitacoes = sorted(solicitacoes, key=lambda x: (x['cargo_efetivo'], x['nivel_atual'], x['nome_servidor']))

        html = documento_portaria_html(solicitacoes=solicitacoes, dt_implementacao=dt_implementacao, periodo_implementacao=periodo_implementacao)

        response = requests_session.post(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/create_portaria_progressoes_promove",
                                        json={
                                            "html": html,
                                            "nro_processo": nro_processo,
                                            "id_unidade": id_unidade,
                                            "numero_portaria": numero_portaria
                                        }, timeout=300)
        response = response.json()
        if response.get("status") != "success":
            raise ConnectionError("Não foi possível realizar a comunicação com a requisição de criar um documento via SEI.")
        data = response.get("data")

        for solicitacao in solicitacoes:
            response = update_progressao_status_service(id_solicitacao=solicitacao.get("id_solicitacao"), status="AGUARDANDO DESPACHO")
            if response.get("status") != "success":
                raise ConnectionError("Não foi possível buscar toas as progressões da portaria, tente novamente.")
            else:
                solicitacoes_status_atualizados.append(solicitacao.get("id_solicitacao"))

    except Exception as e:
        logging.error("Service error: gerar_portaria_progressao-01. Erro: %s", e)
        for ui, solicitacao in enumerate(solicitacoes_status_atualizados):
            tentativa = 0
            while tentativa < 10:
                try:
                    logging.info(f"Attempting to rollback \"solicitacoes\" status; id: {solicitacao}; attempt: {ui + 1}.")

                    response = update_progressao_status_service(id_solicitacao=solicitacao, status="INCLUSO PORTARIA")
                    if response.get("status") != "success":
                        raise ConnectionError("Não restaurar o status da solicitação.")

                except Exception as e:
                    tentativa = tentativa + 1
                    logging.info(f"Attempt failed, retrying ...")
                    if tentativa >= 10: # Caso esse erro ocorra significa que ele não conseguiu dar rollback do status da solicitação de "CONCLUIDO" de volta para "INCLUSO PORTARIA".
                        return {"status": "error", "message": "Não foi possível restaurar as solicitações após falha na geração da portaria. Por favor, entre em contato com um ADMINISTRADOR do sistema e NÃO tente novamente.", "data": ""} # É necessário investigar manualmente (recomenda-se os logs) quais foram as solicitações que falharam e ajustar corretamente os status, ou a portaria ficará errada ao tentar novamente.
                    if tentativa <= 5:
                        time.sleep(1)
                    else:
                        time.sleep(60)
                else:
                    logging.info("Attempt successful.")
                    tentativa = 10
        return {"status": "error", "message": "A geração da portaria falhou, mas todas as solicitações foram devidamente restauradas, tente novamente.", "data": ""}
    else:
        return {"status": "success", "message": "Portaria gerada com sucesso no processo requisitado!", "data": data}


def documento_portaria_html(solicitacoes: list[dict], dt_implementacao: str, periodo_implementacao: str):
    html = PORTARIA_INICIO\
        .replace("@dt_implementacao@", dt_implementacao)\
        .replace("@periodo_implementacao@", periodo_implementacao)

    cargo_ultimo_servidor = ""
    for ui, solicitacao in enumerate(solicitacoes):
        if (ui == 0) or (solicitacao.get("cargo_efetivo").upper() != cargo_ultimo_servidor.upper()):
            html = html + PORTARIA_LINHA_CARGO\
                .replace("@cargo_efetivo@", solicitacao.get("cargo_efetivo"))

        dados_solicitacao = PORTARIA_LINHA_TABELA\
            .replace("@nro_ordem@", str(ui + 1))\
            .replace("@nro_processo@", str(solicitacao.get("nro_processo")))\
            .replace("@nome_servidor@", solicitacao.get("nome_servidor"))\
            .replace("@cpf_servidor@", f"***{str(solicitacao.get("cpf_servidor"))[3:12]}**")\
            .replace("@vinculo_servidor@", str(solicitacao.get("vinculo_servidor")))\
            .replace("@nivel_atual@", str(solicitacao.get("nivel_atual")))\
            .replace("@nivel_previsto@", str(solicitacao.get("nivel_previsto")))\
            .replace("@pontuacao_total@", str(solicitacao.get("pontuacao_total")))\
            .replace("@pontuacao_excedente@", str(solicitacao.get("pontuacao_excedente")))

        html = html + dados_solicitacao
        cargo_ultimo_servidor = solicitacao.get("cargo_efetivo")

    html = html + PORTARIA_FIM

    return html


# def gerar_portaria_progressoes_solicitadas_service(nro_processo: int, id_unidade: int, numero_portaria: int, solicitacoes: list[dict], periodo_implementacao: str = None):
    # try:
        # MESES = {1: "janeiro", 2: "fevereiro", 3: "março", 4: "abril", 5: "maio", 6: "junho", 7: "julho", 8: "agosto", 9: "setembro", 10: "outubro", 11: "novembro", 12: "dezembro"}
        # if periodo_implementacao is None:
            # dt_implementacao = f"01/{datetime.datetime.now().month + 1}/{datetime.datetime.now().year}" if datetime.datetime.now().month + 1 <= 12 else f"01/01/{datetime.datetime.now().year + 1}"
            # periodo_implementacao = f"{MESES[datetime.datetime.now().month + 1]} de {datetime.datetime.now().year}" if datetime.datetime.now().month + 1 <= 12 else f"janeiro de {datetime.datetime.now().year + 1}"

        # solicitacoes = detalhar_solicitacoes_service(solicitacoes=solicitacoes)

    # except Exception as e:
        # logging.error("Service error: gerar_portaria_progressoes_solicitadas_service-01. Error: %s", e)
        # return {"status": "error", "message": "Não foi possível gerar a portaria no número de processo requisitado.", "data": ""}
    # else:
        # tentativa = 0
        # while tentativa < 5:
            # try:
                # response = gerar_portaria_progressao_service(nro_processo=nro_processo, id_unidade=id_unidade, numero_portaria=numero_portaria, solicitacoes=solicitacoes, dt_implementacao=dt_implementacao, periodo_implementacao=periodo_implementacao)
                # if response.get("status") != "success":
                    # raise ConnectionError("Não foi possível gerar a portaria das progressões requisitadas.")

            # except Exception as e:
                # tentativa = tentativa + 1
                # logging.error(f"Service error: concluir_progressoes_solicitadas-02. Error: {e}. Tentativa: {tentativa}")
                # if tentativa >= 5:
                    # return {"status": "error", "message": "Não foi possível gerar a portaria no número de processo requisitado.", "data": ""}
                # time.sleep(1)
            # tentativa = 5

        # return {"status": "success", "message": "A portaria foi gerada com sucesso no número de processo requisitado!", "data": ""}


def concluir_progressoes_solicitadas_service(id_unidade: int, portaria: int, nro_diario_oficial: str, dt_diario_oficial: datetime.date, pdf_anexar_bytes):
    try:
        page = 1
        total_pages = 1
        while page <= total_pages:
            solicitacoes, total_pages = detalhar_solicitacoes_service(portaria=portaria, page=page)

            MESES = {1: "janeiro", 2: "fevereiro", 3: "março", 4: "abril", 5: "maio", 6: "junho", 7: "julho", 8: "agosto", 9: "setembro", 10: "outubro", 11: "novembro", 12: "dezembro"}

            for solicitacao in solicitacoes:
                tentativa = 0
                relatorio_gerado = False
                despacho_gerado = False
                dt_portaria_upd = False
                pdf_anexado = False

                while tentativa < 5:
                    try:
                        # Adiciona a data de publicação da portaria como a data da portaria para a progressão no banco de dados
                        if not dt_portaria_upd:
                            response = update_portaria_progressao_service(id_solicitacao=solicitacao.get("id_solicitacao"), dt_portaria=dt_diario_oficial)
                            if response.get("status") != "success":
                                raise ConnectionError("Não foi possível atualizar a portaria da progressão requisitada com a data de publicação da portaria no Diário Oficial.")
                            else:
                                dt_portaria_upd = True

                        # Gerar e adicionar o relatório da progressão no processo do servidor
                        if not relatorio_gerado:
                            # Adicionar o relatório da progressão no processo do servidor
                            pdf_relatorio = gerar_relatorio_progressao_pdf_service(nro_processo=solicitacao.get("nro_processo"), id_solicitacao=solicitacao.get("id_solicitacao"))
                            base64_string = base64.b64encode(pdf_relatorio.getvalue()).decode("utf-8")

                            response = requisicao_incluir_anexo(idUnidade=id_unidade, tipo="R", idProcedimento=solicitacao.get("nro_processo"), idSerie=293, nomeArvore=f"RELATORIO {solicitacao.get("nivel_atual")} -> {solicitacao.get("nivel_previsto")}", caminhoArquivo="", nomeArquivo="relatorio_promove.pdf", base64_string=base64_string)
                            response = response.json()
                            if response.get("status") != "success":
                                raise ConnectionError("Não foi possível gerar o relatório da progressão no processo do servidor.")
                            else:
                                relatorio_gerado = True

                        # Adicionar o despacho da progressão no processo do servidor
                        if not despacho_gerado:
                            data_portaria = f"{dt_diario_oficial.day} de {MESES[dt_diario_oficial.month]} de {dt_diario_oficial.year}"
                            data_efeitos_financeiros = f"{MESES[dt_diario_oficial.month + 1]} de {dt_diario_oficial.year}" if dt_diario_oficial.month + 1 <= 12 else f"{MESES[1]} de {dt_diario_oficial.year + 1}"

                            html = DESPACHO\
                                .replace("@nome_servidor@", str(solicitacao.get("nome_servidor")))\
                                .replace("@cpf_servidor@", str(solicitacao.get("cpf_servidor")))\
                                .replace("@cargo_servidor@", str(solicitacao.get("cargo_servidor")))\
                                .replace("@data_de_pontuacao@", str(solicitacao.get("dt_pontuacao")))\
                                .replace("@nivel_atual@", str(solicitacao.get("nivel_atual")))\
                                .replace("@nivel_previsto@", str(solicitacao.get("nivel_previsto")))\
                                .replace("@portaria_seduc@", str(solicitacao.get("portaria")))\
                                .replace("@data_portaria_seduc@", str(data_portaria))\
                                .replace("@nro_diario_oficial@", str(nro_diario_oficial))\
                                .replace("@dt_diario_oficial@", f"{dt_diario_oficial.strftime("%d")}/{dt_diario_oficial.strftime("%m")}/{dt_diario_oficial.strftime("%Y")}")\
                                .replace("@dt_efeitos_financeiros@", str(data_efeitos_financeiros))\
                                .replace("@portaria_documento_formatado@", str(solicitacao.get("portaria_sei")))

                            response = requisicao_incluir_despacho(idUnidade=id_unidade, processo=solicitacao.get("nro_processo"), nome=solicitacao.get("nome_servidor"), assunto="", corpoTexto=html, assinatura="")
                            response = response.json()
                            if response.get("status") != "success":
                                raise ConnectionError("Não foi possível gerar o despacho da progressão no processo do servidor.")
                            else:
                                despacho_gerado = True
            
                        # Adicionar a cópia em PDF da portaria assinada ao processo
                        if not pdf_anexado:
                            base64_string = base64.b64encode(pdf_anexar_bytes).decode("utf-8")

                            response = requisicao_incluir_anexo(idUnidade=id_unidade, tipo="R", idProcedimento=solicitacao.get("nro_processo"), idSerie=293, nomeArvore=f"COPIA PORTARIA - {solicitacao.get("nivel_atual")} -> {solicitacao.get("nivel_previsto")}", caminhoArquivo="", nomeArquivo="copia_portaria.pdf", base64_string=base64_string)
                            response = response.json()
                            if response.get("status") != "success":
                                raise ConnectionError("Não foi possível anexar a cópia da portaria da progressão assinada no processo do servidor.")
                            else:
                                pdf_anexado = True

                        response = requisicao_consultar_processo(idUnidade=id_unidade, protocoloProcedimento=int(solicitacao.get("nro_processo")), SinRetornarUnidadesProcedimentoAberto="S")
                        response = response.json()
                        if response.get("status") != "success":
                            raise ConnectionError("Não foi possível buscar as informações do procedimento da solicitação.")
                        data = response.get("data").get("UnidadesProcedimentoAberto")
                        unidades_aberto = [unidade.get("Unidade").get("IdUnidade") for unidade in data]

                        if str(solicitacao.get("unidade_geradora_id")) not in unidades_aberto:
                            response = requisicao_enviar_processo(idUnidade=id_unidade, protocoloProcedimento=int(solicitacao.get("nro_processo")), unidadesDestino=[str(solicitacao.get("unidade_geradora_id"))], SinManterAbertoUnidade="N")
                            response = response.json()
                            if response.get("status") != "success":
                                raise ConnectionError("Não foi possível enviar o processo a unidade de origem (regional).")
                        else:
                            response = requisicao_concluir_processo(idUnidade=id_unidade, protocoloProcedimento=int(solicitacao.get("nro_processo")))
                            response = response.json()
                            if response.get("status") != "success":
                                raise ConnectionError("Não foi possível concluir o processo na unidade.")

                        response = update_progressao_status_service(id_solicitacao=solicitacao.get("id_solicitacao"), status="CONCLUIDO")
                        if response.get("status") != "success":
                            raise ConnectionError("Não foi possível atualizar o status da progressão como concluído.")

                    except Exception as e:
                        tentativa = tentativa + 1
                        logging.error(f"Service error: concluir_progressoes_solicitadas-01. Error: {e}. Tentativa: {tentativa}")
                        if tentativa >= 5:
                            tentativa_02 = 0
                            while tentativa_02 < 10:
                                try:
                                    logging.info(f"Attempting to rollback \"solicitacao\" status; id: {solicitacao.get("id_solicitacao")}; attempt: {tentativa_02 + 1}.")

                                    response = update_progressao_status_service(id_solicitacao=solicitacao.get("id_solicitacao"), status="AGUARDANDO DESPACHO")
                                    if response.get("status") != "success":
                                        raise ConnectionError("Não foi possível restaurar o status da solicitação.")

                                except Exception as e:
                                    tentativa_02 = tentativa_02 + 1
                                    logging.info(f"Attempt failed, retrying ...")
                                    if tentativa_02 >= 10:
                                        raise
                                    if tentativa_02 <= 5:
                                        time.sleep(1)
                                    else:
                                        time.sleep(60)
                                else:
                                    tentativa_02 = 10
                            raise
                        time.sleep(1)
                    else:
                        tentativa = 5

    except Exception as e:
        logging.error("Service error: concluir_progressoes_solicitadas-02. Error: %s", e)
    else:
        return {"status": "success", "message": "Todas as solicitações foram inclusas na portaria, bem como a portaria, despacho e relatórios inclusos nos processos dos servidores da mesma com sucesso!", "data": ""}


def detalhar_solicitacoes_service(portaria: int, page: int):
    try:
        solicitacoes = list()

        tentativa = 0
        while tentativa < 5:
            try:
                response = buscar_progressoes_solicitadas(query="", status="AGUARDANDO DESPACHO", portaria=portaria, page=page, per_page=5)
                if response.get("status") != "success":
                    raise ConnectionError(f"Não foi possível consultar os detalhes das solicitações.")
                tentativa = 5

            except Exception as e:
                tentativa = tentativa + 1
                logging.error(f"Service error: incluir_documentos_service. Error: {e}. Tentativa: {tentativa}")
                if tentativa >= 5:
                    raise
                time.sleep(1)
            else:
                dados_solicitacao = response.get("solicitacoes")
                total_solicitacoes = response.get("paginas_total")

                solicitacoes = solicitacoes + [{
                    "id_solicitacao": progressao.get("id_solicitacao"),
                    "nro_processo": progressao.get("processo"),
                    "nome_servidor": progressao.get("nome"),
                    "cpf_servidor": progressao.get("dados_pessoais").get("servidor").get("cpf_servidor"),
                    "vinculo_servidor": progressao.get("dados_pessoais").get("servidor").get("vinculo_efetivo"),
                    "nivel_atual": progressao.get("nivel_atual"),
                    "nivel_previsto": progressao.get("proximo_nivel"),
                    "dt_pontuacao": progressao.get("dt_pontuacao_atingida"),
                    "cargo_servidor": progressao.get("dados_pessoais").get("servidor").get("cargo_efetivo"),
                    "portaria": progressao.get("portaria"),
                    "dt_portaria": datetime.datetime.fromisoformat(progressao.get("dt_portaria")).date() if progressao.get("dt_portaria") else "",
                    "portaria_sei": progressao.get("portaria_sei"),
                    "unidade_geradora_id": progressao.get("unidade_geradora_id")
                } for progressao in dados_solicitacao]

                tentativa = 5
    
    except Exception as e:
        logging.error("Service error: detalhar_solicitacoes_service. Erro: %s", e)
        raise
    else:
        return solicitacoes, total_solicitacoes


def update_portaria_progressao_service(id_solicitacao: int, nro_portaria: int = "", doc_formatado_portaria: int = "", dt_portaria: datetime.datetime | str = ""):
    try:
        id_solicitacao = int(id_solicitacao)
        nro_portaria = int(nro_portaria) if nro_portaria else ""
        doc_formatado_portaria = int(doc_formatado_portaria) if doc_formatado_portaria else ""
        dt_portaria = str(dt_portaria) if dt_portaria else ""

        response = requests_session.put(os.getenv("API_BASE_URL") + "/api/sistema_de_progressao_promove/update_portaria_progressao",
                                        json={
                                            "id_solicitacao": id_solicitacao,
                                            "nro_portaria": nro_portaria,
                                            "doc_formatado_portaria": doc_formatado_portaria,
                                            "dt_portaria": dt_portaria
                                        },
                                        timeout=300
                                    )
        response = response.json()

    except Exception as e:
        logging.error("Service error: update_portaria_progressao_service. Erro: %s", e)
        raise
    else:
        return response


def recalculo_solicitacao(nro_processo: int, status: str, afastamentos: list | None = None):
    try:
        dados_progressao = buscar_progressoes_solicitadas(query=nro_processo, status=status, page=1)
        if dados_progressao.get("status") != "success":
            raise
        dados_progressao = dados_progressao.get("solicitacoes")
        if not dados_progressao:
            return {"status": "success", "message": "O recálculo não foi realizado, porém não houve nenhum erro no tratamento da solicitação. O processo requisitado não possui nenhuma solicitação em aberto.", "data": ""}

        dados_solicitacao = dados_progressao[0]
        _d = datetime.datetime.strptime(dados_solicitacao["dt_pontuacao_atingida"], "%d/%m/%Y") - relativedelta(days=1)
        _d = datetime.datetime.strftime(_d, "%Y-%m-%d")
        # dt_fim_recalculo = f"{_d[-4:]}-{_d[3:5]}-{_d[:2]}" # O ùltimo dia do mês anterior ao da pontuação atingida (mês da validação)
        dados_calculo = estruturar_aceleradores_recalculo(dados_solicitacao=dados_solicitacao, dt_fim_ajustada=_d, afastamentos=afastamentos)
        response = calcular_progressao(dados_form=dados_calculo)

        pontuacao_total_recalculada = response[0]
        logs = response[2]
        pontuacao_excedente_recalculada = float(logs["progressao"]["pontuacao_excedente"])
        req_minimos = response[1]
        id_solicitacao = dados_progressao[0].get("id_solicitacao")
        dados_servidor = dados_progressao[0].get("dados_pessoais").get("servidor")

    except Exception as e:
        logging.error("Service error: indeferir_solicitacao_service-01. Erro: %s", e)
        raise
    else:
        return id_solicitacao, pontuacao_total_recalculada, pontuacao_excedente_recalculada, logs, req_minimos, dados_servidor


def indeferir_solicitacao_service(nro_processo: int | str, status: str) -> dict:
    try:
        global E_MAIL_COMISSAO
        nro_processo = int(nro_processo)
        unidade_id = 23850 # Comissão
        id_solicitacao, _, _, logs, req_minimos, dados_servidor = recalculo_solicitacao(nro_processo=nro_processo, status=status)

        mensagem = f"\tPrezado(a) {dados_servidor.get('nome_servidor')},\n\n\tInformamos que a progressão de nível, previamente solicitada foi, após as devidas validações e análises pela Comissão Setorial de Evolução Funcional, indeferida por não atingir os requisitos mínimos necessários para a progressão de nível.\n\n\tRequisitos mínimos necessários para a progressão de nível que não foram atendidos:\n"
        for req in req_minimos:
            mensagem = mensagem + f"\t\t- {req.get("requisito")}: {req.get("minimo")}\n"
        mensagem = mensagem + f"\n\tQualquer dúvida, estamos à disposição.\n\n\tAtenciosamente,\n\tComissão Setorial de Evolução Funcional"
        
        email_gerado = False
        relatorio_gerado = False
        tentativa = 0
        while tentativa < 5:
            try:
                # Faz o encaminhamento do email para a servidor
                if not email_gerado:
                    response = requisicao_enviar_email(unidade_id, nro_processo, E_MAIL_COMISSAO, dados_servidor.get("e_mail"), "Solicitação PROMOVE - INDEFERIDA", mensagem)
                    if response["status"] == "error":
                        raise ConnectionError(f"{response.get("message")}")
                    else:
                        email_gerado = True

                # Adicionar o relatório da progressão no processo do servidor
                if not relatorio_gerado:
                    pdf_relatorio = gerar_relatorio_progressao_pdf_service(nro_processo=nro_processo, id_solicitacao=id_solicitacao)
                    base64_string = base64.b64encode(pdf_relatorio.getvalue()).decode("utf-8")

                    response = requisicao_incluir_anexo(idUnidade=unidade_id, tipo="R", idProcedimento=nro_processo, idSerie=293, nomeArvore=f"RELATORIO {logs.get("progressao").get("nivel_atual")} -> {logs.get("progressao").get("proximo_nivel")} - INDEFERIDO", caminhoArquivo="", nomeArquivo="relatorio_promove.pdf", base64_string=base64_string)
                    response = response.json()
                    if response.get("status") != "success":
                        raise ConnectionError("Não foi possível gerar o relatório da progressão no processo do servidor.")
                    else:
                        relatorio_gerado = True

            except Exception as e:
                tentativa = tentativa + 1
                logging.error(f"Service error: incluir_documentos_service. Error: {e}. Tentativa: {tentativa}")
                if tentativa >= 5:
                    raise
                time.sleep(1)
            else:
                tentativa = 5

    except Exception as e:
        logging.error("Service error: indeferir_solicitacao_service-01. Erro: %s", e)
        return {"status": "error", "message": "Não foi possível anexar o e-mail e relatório de indeferição da solicitação de progressão do servidor(a).", "data": ""}
    else:
        try:
            response = update_progressao_status_service(id_solicitacao=id_solicitacao, status="INDEFERIDA")
            if response.get("status") != "success":
                raise ConnectionError("Não foi possível atualizar o status da progressão requisitada.")

        except Exception as e:
            logging.error("Service error: indeferir_solicitacao_service-02. Erro: %s", e)
            return {"status": "error", "message": "Não foi possível atualizar o status da progressão requisitada como indeferida.", "data": ""}
        else:
            return {"status": "success", "message": "A progressão requisitada foi indeferida com sucesso!", "data": id_solicitacao}
