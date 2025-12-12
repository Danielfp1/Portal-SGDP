# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
from datetime import datetime
import traceback
import logging
import threading

# Imports de terceiros
from flask import Blueprint, request, copy_current_request_context
from flask import jsonify
from flask import render_template
from app.config.socketio import socketio

# Imports locais
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.models.sistema_de_atualizacao_do_banco.Atualizacao import Atualizacao
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import (
    WEBSCRAPING_INFO,
    PREPROCESSING_INFO,
    ATUALIZACOES_DIARIAS,
    ATUALIZACOES_DIARIAS_OUTROS_SISTEMAS,
    WEBSCRAPING_DEMORADO,
)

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
from app.services.sistema_de_atualizacao_do_banco.updates.aulas import atualizar_aulas                                   # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.referencias import atualizar_referencias                       # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.rubricas_vinculos import atualizar_rubricas_vinculos           # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.rubricas_sem_vinculos import atualizar_rubricas_sem_vinculo    # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.modulacoes_sem_vinculo import atualizar_modulacoes_sem_vinculo # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.verificacoes.processo_seletivo import verificar_processo_seletivo      # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.verificacoes.declaracoes import verificar_declaracoes                  # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping_demorado.buscar_ocorrencias import buscar_ocorrencias      # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping_demorado.buscar_dados_servidor_sfr import buscar_dados_sfr # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.verificacoes.modulacoes_sfr import verificar_modulacoes_sfr            # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.webscraping.buscar_processos_sei import buscar_processos_sei           # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.processos_sei import atualizar_processos_sei                   # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()
from app.services.sistema_de_atualizacao_do_banco.updates.cargas_horarias import atualizar_cargas_horarias               # Aparece como não utilizado, mas é utilizado na função webscrap_resource com eval()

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

    # Procura a data da última modificação do arquivo em WEBSCRAPING_INFO e PREPROCESSING_INFO
    for info in WEBSCRAPING_INFO + PREPROCESSING_INFO:
        if os.path.exists(info["path"]):
            info["ultima_atualizacao"] = datetime.fromtimestamp(os.path.getmtime(info["path"])).strftime("%d/%m/%Y %H:%M:%S")
        else:
            info["ultima_atualizacao"] = "Não encontrado."

    # Procura a data da última atualização de cada tabela
    for info in ATUALIZACOES_DIARIAS + ATUALIZACOES_DIARIAS_OUTROS_SISTEMAS + WEBSCRAPING_DEMORADO:
        atualizacao = Atualizacao.query.filter(Atualizacao.tabela == info["tabela"]).first()
        if atualizacao:
            info["ultima_atualizacao"] = atualizacao.atualizado_em.strftime("%d/%m/%Y %H:%M:%S")
        else:
            info["ultima_atualizacao"] = "Não encontrado."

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
    resposta = eval(action)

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

    webscraping = [
        {'btn': 'buscar_referencias', 'text': 'Buscar', 'eval': 'buscar_referencias()'},
        {'btn': 'buscar_escola_estrutura', 'text': 'Buscar', 'eval': 'buscar_escola_estrutura()'},
        {'btn': 'buscar_folha', 'text': 'Buscar', 'eval': 'buscar_folha()'},
        {'btn': 'buscar_funcoes', 'text': 'Buscar', 'eval': 'buscar_funcoes()'},
        {'btn': 'buscar_cargos', 'text': 'Buscar', 'eval': 'buscar_cargos()'},
        {'btn': 'buscar_rubricas', 'text': 'Buscar', 'eval': 'buscar_rubricas()'},
        {'btn': 'buscar_analitico', 'text': 'Buscar', 'eval': 'buscar_analitico()'},
        {'btn': 'buscar_unidades', 'text': 'Buscar', 'eval': 'buscar_unidades()'},
        {'btn': 'buscar_processos_sei', 'text': 'Atualizar', 'eval': 'buscar_processos_sei()',},
    ]

    atualizacoes = [
        {'btn': 'preprocessar_analitico', 'text': 'Processar', 'eval': 'preprocessar_analitico()'},
        {'btn': 'preprocessar_folha', 'text': 'Processar', 'eval': 'preprocessar_folha()'},
        {'btn': 'atualizar-atualizar_funcoes', 'text': 'Atualizar', 'eval': 'atualizar_funcoes()'},
        {'btn': 'atualizar-atualizar_cargos_grupos', 'text': 'Atualizar', 'eval': 'atualizar_cargos_grupos()'},
        {'btn': 'atualizar-atualizar_cargos', 'text': 'Atualizar', 'eval': 'atualizar_cargos()'},
        {'btn': 'atualizar-atualizar_coordenacoes_regionais', 'text': 'Atualizar', 'eval': 'atualizar_coordenacoes_regionais()'},
        {'btn': 'atualizar-atualizar_municipios', 'text': 'Atualizar', 'eval': 'atualizar_municipios()'},
        {'btn': 'atualizar-atualizar_unidades', 'text': 'Atualizar', 'eval': 'atualizar_unidades()'},
        {'btn': 'atualizar-atualizar_servidores', 'text': 'Atualizar', 'eval': 'atualizar_servidores()'},
        {'btn': 'atualizar-atualizar_vinculos', 'text': 'Atualizar', 'eval': 'atualizar_vinculos()'},
        {'btn': 'atualizar-atualizar_sem_vinculos', 'text': 'Atualizar', 'eval': 'atualizar_sem_vinculos()'},
        {'btn': 'atualizar-atualizar_modulacoes', 'text': 'Atualizar', 'eval': 'atualizar_modulacoes()'},
        {'btn': 'atualizar-atualizar_modulacoes_sem_vinculo', 'text': 'Atualizar', 'eval': 'atualizar_modulacoes_sem_vinculo()'},
        {'btn': 'atualizar-atualizar_referencias', 'text': 'Atualizar', 'eval': 'atualizar_referencias()'},
        {'btn': 'atualizar-atualizar_rubricas', 'text': 'Atualizar', 'eval': 'atualizar_rubricas()'},
        {'btn': 'atualizar-atualizar_rubricas_grupos', 'text': 'Atualizar', 'eval': 'atualizar_rubricas_grupos()'},
        {'btn': 'atualizar-atualizar_rubricas_vinculos', 'text': 'Atualizar', 'eval': 'atualizar_rubricas_vinculos()'},
        {'btn': 'atualizar-atualizar_rubricas_sem_vinculo', 'text': 'Atualizar', 'eval': 'atualizar_rubricas_sem_vinculo()'},
        {'btn': 'atualizar-atualizar_processos_sei', 'text': 'Atualizar', 'eval': 'atualizar_processos_sei()',},
        {'btn': 'atualizar-verificar_processo_seletivo', 'text': 'Atualizar', 'eval': 'verificar_processo_seletivo()'},
        {'btn': 'atualizar-verificar_declaracoes', 'text': 'Atualizar', 'eval': 'verificar_declaracoes()'},
        {'btn': 'atualizar-verificar_modulacoes_sfr', 'text': 'Atualizar', 'eval': 'verificar_modulacoes_sfr()'},
        # {'btn': 'atualizar-atualizar_aulas', 'text': 'Atualizar', 'eval': 'atualizar_aulas()',}, # Deprecated
    ]

    webscraping_demorado = [
        {'btn': 'atualizar-buscar_ocorrencias', 'text': 'Atualizar', 'eval': 'buscar_ocorrencias()',},
        # {'btn': 'atualizar-buscar_dados_sfr', 'text': 'Atualizar', 'eval': 'buscar_dados_sfr()',} # Executando na máquina sgdp-bots2 do Brainner
    ]

    @copy_current_request_context
    def wrapper(atualizacoes=atualizacoes, webscraping=webscraping, webscraping_demorado=webscraping_demorado):

        try:

            # Tenta realizar os webscrapings
            while webscraping:

                # Insiste nos webscrapings
                while True:
                    try:
                        eval(webscraping[0]['eval'])
                        break
                    except:
                        pass
                socketio.emit('update', {'btn': webscraping[0]['btn'], 'text': webscraping[0]['text'], 'datetime': datetime.now().strftime("%d/%m/%Y %H:%M:%S")})
                webscraping.pop(0)

            # Tenta realizar as atualizações
            for atualizacao in atualizacoes:
                eval(atualizacao['eval'])
                socketio.emit('update', {'btn': atualizacao['btn'], 'text': atualizacao['text'], 'datetime': datetime.now().strftime("%d/%m/%Y %H:%M:%S")})

            # Tenta realizar os webscraping demorado
            while webscraping_demorado:

                # Insiste nos webscraping demorado
                while True:
                    try:
                        eval(webscraping_demorado[0]['eval'])
                        break
                    except:
                        pass
                socketio.emit('update', {'btn': webscraping_demorado[0]['btn'], 'text': webscraping_demorado[0]['text'], 'datetime': datetime.now().strftime("%d/%m/%Y %H:%M:%S")})
                webscraping_demorado.pop(0)

        except Exception as e:

            # Loga mensagem para o console e envia mensagem para o front-end.
            logging.error(f"Erro durante atualização: {e}")
            socketio.emit('update_error', {"atualizacoes": atualizacoes})

    # Inicia a thread de atualização
    threading_atualizacoes = threading.Thread(target=wrapper)
    threading_atualizacoes.start()

    # Retorna uma resposta
    return {"status": "success", "message": "Atualização iniciada com sucesso."}