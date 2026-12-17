# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
from datetime import datetime
import traceback
import logging
import threading
import multiprocessing

# Imports de terceiros
from flask import Blueprint, request, copy_current_request_context
from flask import jsonify
from flask import render_template
from app.config.socketio import socketio

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import buscar_datas_ultima_atualizacao
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_analitico import buscar_analitico                   # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_cargos import buscar_cargos                         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_escola_estrutura import buscar_escola_estrutura     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_folha import buscar_folha                           # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_funcoes import buscar_funcoes                       # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_rubricas import buscar_rubricas                     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_unidades import buscar_unidades                     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_referencias import buscar_referencias               # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.preprocessing.preprocessar_analitico import preprocessar_analitico     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.preprocessing.preprocessar_folha import preprocessar_folha             # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.funcoes import atualizar_funcoes                               # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.cargos_grupos import atualizar_cargos_grupos                   # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.cargos import atualizar_cargos                                 # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.rubricas_grupos import atualizar_rubricas_grupos               # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.rubricas import atualizar_rubricas                             # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.coordenacoes_regionais import atualizar_coordenacoes_regionais # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.municipios import atualizar_municipios                         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.servidores import atualizar_servidores                         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.vinculos import atualizar_vinculos                             # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.vinculos_sem_vinculos import atualizar_sem_vinculos            # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.unidades import atualizar_unidades                             # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.modulacoes import atualizar_modulacoes                         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.referencias import atualizar_referencias                       # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.rubricas_vinculos import atualizar_rubricas_vinculos           # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.rubricas_sem_vinculos import atualizar_rubricas_sem_vinculo    # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.modulacoes_sem_vinculo import atualizar_modulacoes_sem_vinculo # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.verificacoes.processo_seletivo import verificar_processo_seletivo      # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.verificacoes.declaracoes import verificar_declaracoes                  # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping_demorado.buscar_ocorrencias import buscar_ocorrencias      # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping_demorado.buscar_dados_servidor_sfr import buscar_dados_sfr # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping_demorado.buscar_codigos_ocorrencias import buscar_codigos_ocorrencias # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping_demorado.buscar_ferias import buscar_ferias # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.verificacoes.modulacoes_sfr import verificar_modulacoes_sfr            # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_processos_sei import buscar_processos_sei           # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.processos_sei import atualizar_processos_sei                   # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.cargas_horarias import atualizar_cargas_horarias               # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_estruturas_salariais import buscar_estruturas_salariais     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.estruturas_salariais import atualizar_estruturas_salariais     # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_salario_minimo import buscar_salario_minimo         # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.salario_minimo import atualizar_salario_minimo                 # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_detalhes_faltas import atualizar_detalhes_faltas    # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_cargos_comissionados import buscar_cargos_comissionados    # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.cargos_comissionados import atualizar_cargos_comissionados            # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_turma import buscar_turma                           # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_escola_quantitativo import buscar_escola_quantitativo      # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.escola_estrutura import atualizar_escola_estrutura
from app.services.sistema_de_atualizacao_do_banco.updates.escola_quantitativo import atualizar_escola_quantitativo
from app.services.sistema_de_atualizacao_do_banco.updates.turma import atualizar_turma
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_faltas_e_atrasos import buscar_faltas_e_atrasos

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_atualizacao_do_banco_blueprint = Blueprint('sistema_de_atualizacao_do_banco', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_atualizacao_do_banco_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Atualização do Banco", descricao_nivel_minimo="Desenvolvedor")
def home():
    """
    Rota para a página principal do sistema de banco de dados.

    - / (GET) - Redireciona para a rota /webscraping

    Returns:
        redirect: Redireciona para a rota /webscraping
    """

    # Procura a data das últimas atualizações
    WEBSCRAPING_INFO, PREPROCESSING_INFO, ATUALIZACOES_DIARIAS, ATUALIZACOES_DIARIAS_OUTROS_SISTEMAS, WEBSCRAPING_DEMORADO = buscar_datas_ultima_atualizacao()

    # Renderiza a página
    return render_template("sistema_de_atualizacao_do_banco/home.html", 
                           webscraping=WEBSCRAPING_INFO, 
                           preprocessing=PREPROCESSING_INFO, 
                           atualizacoes_diarias=ATUALIZACOES_DIARIAS, 
                           atualizacoes_diarias_outros_sistemas=ATUALIZACOES_DIARIAS_OUTROS_SISTEMAS,
                           webscraping_demorado=WEBSCRAPING_DEMORADO)


@sistema_de_atualizacao_do_banco_blueprint.route("/service", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atualização do Banco", descricao_nivel_minimo="Desenvolvedor")
def get_service():
    """
    Rota para executar as funções chamadas pelo frontend.

    - /service (POST) - Executa a função passada no corpo da requisição.

    Returns:
        jsonify: Retorna a resposta da função executada.
    """

    # Obtém o corpo da requisição
    body = request.json

    # Obtém a função a ser executada
    action = body.get("action")

    # Executa a função
    resposta = eval(f"{action}()")

    # Retorna a resposta
    return jsonify(resposta)


@sistema_de_atualizacao_do_banco_blueprint.route("/update_all", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Atualização do Banco", descricao_nivel_minimo="Desenvolvedor")
def update_all():
    """
    Inicia as atualizações com threading para enviar eventos de socket de maneira assíncrona.

    Returns:
        jsonify: Retorna a resposta da função executada.
    """
    
    # Procura a data das últimas atualizações
    WEBSCRAPING_INFO, PREPROCESSING_INFO, ATUALIZACOES_DIARIAS, ATUALIZACOES_DIARIAS_OUTROS_SISTEMAS, WEBSCRAPING_DEMORADO = buscar_datas_ultima_atualizacao()
    
    # Cria as threads de webscrap
    logging.info("Iniciando atualizações automáticas do sistema de atualização do banco de dados.")
    processes_webscrap = []
    webscraping_automatico = [info for info in WEBSCRAPING_INFO if info['atualizacao_automatica']]
    for webscrap in webscraping_automatico:
        
        # Verifica a data da última atualização já foi hoje
        if webscrap['ultima_atualizacao'] != "Não encontrado." and datetime.strptime(webscrap['ultima_atualizacao'], "%d/%m/%Y %H:%M:%S").date() == datetime.now().date():
            processes_webscrap.append(None)
            socketio.emit('update', {'btn': webscrap['id'], 'text': 'Atualizado', 'datetime': webscrap['ultima_atualizacao']})
            socketio.sleep(0.1)
            continue
        
        # Cria a thread
        process = multiprocessing.Process(target=eval(webscrap['action']))
        processes_webscrap.append(process)
        process.start()
            
    # Aguarda o término das threads de webscrap
    for i, process in enumerate(processes_webscrap):
        
        # Ignora os casos já atualizados
        if process is None:
            continue
        
        # Aguarda o término da thread
        process.join()
        
        # Verifica se a thread foi concluída com sucesso, senão reinicia
        while process.exitcode != 0:
            process = multiprocessing.Process(target=eval(webscraping_automatico[i]['action']))
            process.start()
            process.join()
            
        # Envia o evento de conclusão
        socketio.emit('update', {'btn': webscraping_automatico[i]['id'], 'text': 'Atualizar', 'datetime': datetime.now().strftime("%d/%m/%Y %H:%M:%S")})
        socketio.sleep(0.1)
        logging.info(f"Atualização automática {webscraping_automatico[i]['action']} concluída com sucesso.")

    # Realiza o pré-processamento e atualizações diárias
    logging.info("Iniciando pré-processamento e atualizações diárias do sistema de atualização do banco de dados.")
    for update in PREPROCESSING_INFO + ATUALIZACOES_DIARIAS + ATUALIZACOES_DIARIAS_OUTROS_SISTEMAS + WEBSCRAPING_DEMORADO:
        
        # Verifica a atualização automática
        if not update['atualizacao_automatica']:
            continue
        
        # Verifica se já foi atualizado hoje
        if update['ultima_atualizacao'] != "Não encontrado." and datetime.strptime(update['ultima_atualizacao'], "%d/%m/%Y %H:%M:%S").date() == datetime.now().date():
            socketio.emit('update', {'btn': update['id'], 'text': 'Atualizado', 'datetime': update['ultima_atualizacao']})
            socketio.sleep(0.1)
            continue
        
        # Executa a atualização
        try:
            eval(update['action'] + "()")
            socketio.emit('update', {'btn': update['id'], 'text': 'Atualizado', 'datetime': datetime.now().strftime("%d/%m/%Y %H:%M:%S")})
            socketio.sleep(0.1)
        except Exception as e:
            logging.error(f"Erro ao executar {update['action']}: {str(e)} - {traceback.format_exc()}")
            socketio.emit('update_error', {'btn': update['id'], 'text': 'Erro', 'datetime': datetime.now().strftime("%d/%m/%Y %H:%M:%S"), 'error': str(e)})
            socketio.sleep(0.1)
            raise e
            
    # Retorna uma resposta
    logging.info("Atualizações automáticas do sistema de atualização do banco de dados concluídas.")
    return {"status": "success", "message": "Atualização iniciada com sucesso."}