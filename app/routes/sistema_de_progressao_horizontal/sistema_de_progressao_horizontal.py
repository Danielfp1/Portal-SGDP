# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros
import os
from flask import Blueprint, flash, jsonify, redirect, request, send_from_directory, session, url_for, render_template
import traceback
from sqlalchemy import create_engine
from dotenv import load_dotenv
import urllib

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.services.sistema_de_progressao_horizontal.criar_planilha_inicial import criar_planilha_inicial
from app.services.sistema_de_progressao_horizontal.criar_portaria import criar_portaria
from app.services.sistema_de_progressao_horizontal.criacao_portaria_sei import enviar_portaria
from app.services.sistema_de_progressao_horizontal.criar_planilha_sead import criar_planilha_sead
from app.services.sistema_de_progressao_horizontal.criar_previsao_progressao import criar_previsao_progressao
from app.services.sistema_de_progressao_horizontal.bots.busca_manual import buscar_rh_multiprocessamento
from app.services.sistema_de_progressao_horizontal.bots.tempo_afastamento import calculo_tempo_afastamento
from app.services.sistema_de_progressao_horizontal.bots.sql_server_db import get_engine
from app.services.sistema_de_progressao_horizontal.bots.calculo_impacto import menu_impacto
from app.services.sistema_de_progressao_horizontal.bots.registro_bots import get_record_count, get_tempo_afastamento_count, get_busca_manual_count
import pyodbc
from app.config.requests import requests_session
from datetime import datetime
from threading import Thread, Lock

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_progressao_horizontal_blueprint = Blueprint('sistema_de_progressao_horizontal', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

bot_status_lock = Lock()
bot_status = {
    'busca_manual': {
        'running': False,
        'message': '',
        'processed': 0,
        'total': 0
    },
    'tempo_afastamento': {
        'running': False,
        'message': '',
        'processed': 0,
        'total': 0
    }
}


@sistema_de_progressao_horizontal_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def home():
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    # Renderiza a página
    return render_template("sistema_de_progressao_horizontal/home.html", nivel_acesso=nivel_acesso)

@sistema_de_progressao_horizontal_blueprint.route("/criar_planilha")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def menu_planilha_inicial():
    cargos_extensos = [
    ("Cargo: Professor - I", 1), ("Cargo: Professor - II", 2),("Cargo: Professor - III", 3),
    ("Cargo: Professor - IV", 4), ("Cargo: Professor Assistente A", 5), ("Cargo: Professor Assistente B" , 6),
    ("Cargo: Professor Assistente C", 7), ("Cargo: Professor Assistente D", 8), ("Cargo: Agente Administrativo Educacional Técnico", 9),
    ("Cargo: Agente Administrativo Educacional Apoio", 10)]
    voltar_href = url_for('sistema_de_progressao_horizontal.home')
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    return render_template("sistema_de_progressao_horizontal/criar_planilha.html", nivel_acesso=nivel_acesso, lista_cargos = cargos_extensos, voltar_href=voltar_href)

@sistema_de_progressao_horizontal_blueprint.route("/planilha_inicial", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def baixar_planilha_inicial():
    funcoes_selecionadas = request.form.getlist('funcoes')
    funcoes_selecionadas = list(map(int, funcoes_selecionadas))# Captura os índices selecionados
    data_analise_str = request.form.get("data_analise")
    if not funcoes_selecionadas or not data_analise_str:
        flash("É preciso selecionar ao menos um cargo e digitar a data para análise.", "error")
        return redirect(url_for('sistema_de_progressao_horizontal.menu_planilha_inicial'))
    try:
        criar_planilha_inicial(funcoes_selecionadas, data_analise_str)
        flash("Planilha criada com sucesso!", "success")
    except:
        flash("Erro ao criar planilha.", "error")

    return redirect(url_for('sistema_de_progressao_horizontal.home'))

@sistema_de_progressao_horizontal_blueprint.route("/menu_portaria")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def menu_portaria():
    voltar_href = url_for('sistema_de_progressao_horizontal.home')
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    return render_template("sistema_de_progressao_horizontal/criar_portaria.html", nivel_acesso=nivel_acesso, voltar_href=voltar_href)

@sistema_de_progressao_horizontal_blueprint.route("/criar_portaria", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def criar_portaria_sei_word():
    sei = request.form.get("numSEI")
    portaria = request.form.get("numPort")
    if not sei or not portaria:
        flash("É preciso inserir o processo do SEI e o número da portaria.", "error")
        return redirect(url_for('sistema_de_progressao_horizontal.menu_portaria'))
    try:
        criar_portaria(sei, portaria)
        flash("Portaria criada com sucesso!", "success")
    except:
        flash("Erro ao criar portaria.", "error")

    return redirect(url_for('sistema_de_progressao_horizontal.home'))

@sistema_de_progressao_horizontal_blueprint.route("/menu_envio_portaria")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def menu_envio_portaria():
    voltar_href = url_for('sistema_de_progressao_horizontal.home')
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    return render_template("sistema_de_progressao_horizontal/enviar_portaria.html", nivel_acesso=nivel_acesso, voltar_href=voltar_href)

@sistema_de_progressao_horizontal_blueprint.route("/enviar_portaria", methods = ["Post"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def enviar_portaria_sei():
    sei = request.form.get("num_sei")
    portaria = request.form.get("num_port")
    html_path = os.path.expanduser(r'~/Desktop/PortariaProgressaoHorizontal.html')
    if not sei or not portaria:
        flash("É preciso inserir o processo do SEI e o número da portaria.", "error")
    try:
        enviar_portaria(sei, portaria, html_path)
        flash("Portaria enviada com sucesso!", "success")
    except Exception as e:
        flash("Erro ao enviar portaria.", "error")
        print("Erro ao executar enviar_portaria:")
        traceback.print_exc()
    return redirect(url_for('sistema_de_progressao_horizontal.home'))

@sistema_de_progressao_horizontal_blueprint.route("/menu_planilha_sead")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def menu_planilha_sead():
    voltar_href = url_for('sistema_de_progressao_horizontal.home')
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    return render_template("sistema_de_progressao_horizontal/criar_planilha_sead.html", nivel_acesso=nivel_acesso, voltar_href=voltar_href)

@sistema_de_progressao_horizontal_blueprint.route("/criar_planilha_sead", methods=['POST'])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
# def criar_planilha_formatada_sead():
#     try:
#         criar_planilha_sead()
#         flash("Planilha SEAD criada com sucesso!", "success")
#     except:
#         flash("Erro ao criar planilha SEAD.", "error")

#     return redirect(url_for('sistema_de_progressao_horizontal.home'))

def criar_planilha_formatada_sead():
    try:

        required_fields = ['data_inicio_ocorrencia', 'tipo_ocorrencia', 'tipo_diploma_legal', 'num_diploma_legal', 'data_publicacao_diploma', 'data_vigencia_diploma', 'data_enquadramento', 'cod_grupo_cargo', 'data_direito_a_evolucao']

        missing = [field for field in required_fields if not request.form.get(field)]
        if missing:
            flash(f"Missing fields: {', '.join(missing)}", "error")
            return redirect(url_for('sistema_de_progressao_horizontal.menu_planilha_sead'))

        try:
            data_inicio_ocorrencia = datetime.strptime(request.form.get('data_inicio_ocorrencia'), "%d/%m/%Y")
            data_publicacao_diploma = datetime.strptime(request.form.get('data_publicacao_diploma'), "%d/%m/%Y")
            data_vigencia_diploma = datetime.strptime(request.form.get('data_vigencia_diploma'), "%d/%m/%Y")


            # Add validation for other date fields here
        except ValueError as e:
            flash(f"Invalid date format: {str(e)}. Use DD/MM/YYYY", "error")
            return redirect(url_for('sistema_de_progressao_horizontal.home'))


       # If validation passes, proceed
        criar_planilha_sead(
            data_inicio_ocorrencia.strftime("%d/%m/%Y"),  # Convert back to string if needed
            request.form.get('tipo_ocorrencia'),
            request.form.get('tipo_diploma_legal'),
            request.form.get('num_diploma_legal'),
            data_publicacao_diploma.strftime("%d/%m/%Y"),
            data_vigencia_diploma.strftime("%d/%m/%Y"),
            request.form.get('data_enquadramento'),
            request.form.get('cod_grupo_cargo'),
            request.form.get('data_direito_a_evolucao')
            # Add all other parameters here...
        )
        flash("Planilha criada!", "success")

    except Exception as e:
        flash(f"Error: {str(e)}", "error")

    return redirect(url_for('sistema_de_progressao_horizontal.home'))

@sistema_de_progressao_horizontal_blueprint.route("/previsao_progressao")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def menu_previsao_progressao():
    cargos_extensos = [
    ("Cargo: Professor - I", 1), ("Cargo: Professor - II", 2),("Cargo: Professor - III", 3),
    ("Cargo: Professor - IV", 4), ("Cargo: Professor Assistente A", 5), ("Cargo: Professor Assistente B" , 6),
    ("Cargo: Professor Assistente C", 7), ("Cargo: Professor Assistente D", 8), ("Cargo: Agente Administrativo Educacional Técnico", 9),
    ("Cargo: Agente Administrativo Educacional Apoio", 10)]
    voltar_href = url_for('sistema_de_progressao_horizontal.home')
    # Busca o nível de acesso do usuário para esse sistema
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    return render_template("sistema_de_progressao_horizontal/previsao_progressao.html", nivel_acesso=nivel_acesso, lista_cargos = cargos_extensos, voltar_href=voltar_href)

@sistema_de_progressao_horizontal_blueprint.route("/previsao_progressao", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def baixar_previsao_progressao():
    funcoes_selecionadas = request.form.getlist('funcoes')
    funcoes_selecionadas = list(map(int, funcoes_selecionadas))
    data_inicial_str = request.form.get("data_inicial")
    data_final_str = request.form.get("data_final")
    
    if not funcoes_selecionadas or not data_inicial_str or not data_final_str:
        flash("É preciso selecionar ao menos um cargo e definir o período de análise.", "error")
        return redirect(url_for('sistema_de_progressao_horizontal.menu_planilha_inicial'))
    
    try:
        # Convert strings to date objects
        data_inicial = datetime.strptime(data_inicial_str, "%Y-%m-%d")
        data_final = datetime.strptime(data_final_str, "%Y-%m-%d")
        
        # Validate the 2-year period
        # if (data_final - data_inicial).days < 700 or (data_final - data_inicial).days > 701:
        if data_final <= data_inicial:
            flash("O período deve ser exatamente de 2 anos (730/731 dias).", "error")
            return redirect(url_for('sistema_de_progressao_horizontal.menu_previsao_progressao'))
        
        criar_previsao_progressao(funcoes_selecionadas, data_inicial_str, data_final_str)
        flash("Planilha criada com sucesso!", "success")
    except Exception as e:
        flash(f"Erro ao criar planilha: {str(e)}", "error")

    return redirect(url_for('sistema_de_progressao_horizontal.home'))

@sistema_de_progressao_horizontal_blueprint.route("/busca_manual", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def busca_manual():
    try:
        from threading import Thread
        connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\\Users\\70462036103\\Documents\\Database1.accdb;"
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM BuscarAfastamentos WHERE ok IS NULL")
        conn.commit()
        conn.close()

        Thread(target=run_busca_process).start()
        return jsonify({"message": "Busca iniciada!"}), 200
        # Thread(target=buscar_rh_multiprocessamento).start()
        # return jsonify({"message": "Busca manual bem sucedida! processo finalizado"}), 200
    except Exception as e:
        return jsonify({"error": f"Erro ao executar: {str(e)}"}), 500

def run_busca_process():
    global bot_status
    try:
        with bot_status_lock:
            bot_status['busca_manual']['running'] = True
            bot_status['busca_manual']['message'] = "Executando busca manual..."
            bot_status['busca_manual']['processed'] = 0

        buscar_rh_multiprocessamento()

        # example of post-processing result
        connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\\Users\\70462036103\\Documents\\Database1.accdb;"
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM BuscarAfastamentos WHERE ok IS NULL")
        remaining = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM BuscarAfastamentos")
        total = cursor.fetchone()[0]
        conn.close()

        with bot_status_lock:
            bot_status['busca_manual']['running'] = False
            bot_status['busca_manual']['processed'] = get_busca_manual_count()
            bot_status['busca_manual']['total'] = get_record_count("BuscarAfastamentos")
            bot_status['busca_manual']['message'] = "Finalizado com sucesso."

    except Exception as e:
        with bot_status_lock:
            bot_status['busca_manual'] = {
                'running': False,
                'message': f"Erro: {str(e)}",
                'processed': 0,
                'total': 0,
                'error': str(e)
            }

@sistema_de_progressao_horizontal_blueprint.route("/check_status", methods=["GET"])
def check_status():
    bot_name = request.args.get('bot')

    if bot_name not in bot_status:
        return jsonify({"error": "Invalid bot name"}), 400

    with bot_status_lock:
        status = bot_status[bot_name].copy()

    try:
        connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\\Users\\70462036103\\Documents\\Database1.accdb;"
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()

            if bot_name == 'tempo_afastamento':
                cursor.execute("SELECT COUNT(*) FROM BuscarAfastamentos")
                status['total'] = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM BuscarAfastamentos WHERE ok IS NOT NULL")
                status['processed'] = cursor.fetchone()[0]

            elif bot_name == 'busca_manual':
                cursor.execute("SELECT COUNT(*) FROM BuscarAfastamentos")
                status['total'] = cursor.fetchone()[0]

                cursor.execute("""
                    SELECT COUNT(*) FROM (
                        SELECT cpf FROM BuscarAfastamentos WHERE ok = 'ok' GROUP BY cpf
                    ) AS grouped
                """)
                status['processed'] = cursor.fetchone()[0]

    except Exception as e:
        status['error'] = f"Database error: {str(e)}"

    return jsonify(status)

# def get_engine():
#     """
#     Function to get a engine

#     Returns a engine from the DB in .env BIGDATA_DB_CONNECTION_STRING
#     """
#     connection_string = os.getenv('BIGDATA_DB_CONNECTION_STRING')

#     engine = create_engine(connection_string)
#     return engine

@sistema_de_progressao_horizontal_blueprint.route("/tempo_afastamento", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def tempo_afastamento():
    try:
        from threading import Thread
        connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\\Users\\70462036103\\Documents\\Database1.accdb;"
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM ResultadoBuscarAfastamentos")
        conn.commit()
        conn.close()

        Thread(target=run_afastamento_process).start()
        return jsonify({"message": "Busca iniciada!"}), 200
        # Thread(target=buscar_rh_multiprocessamento).start()
        # return jsonify({"message": "Busca manual bem sucedida! processo finalizado"}), 200
    except Exception as e:
        return jsonify({"error": f"Erro ao executar: {str(e)}"}), 500

def run_afastamento_process():
    global bot_status
    try:
        db_path = r"C:\Users\70462036103\Documents\Database1.accdb"


        connection_string = (
            r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
            f"DBQ={db_path};"
        )
        quoted_conn_str = urllib.parse.quote_plus(connection_string)
        engine = create_engine(f"access+pyodbc:///?odbc_connect={quoted_conn_str}")

        with bot_status_lock:
            bot_status['tempo_afastamento']['running'] = True
            bot_status['tempo_afastamento']['message'] = "Executando cálculo de tempo de afastamento..."
            bot_status['tempo_afastamento']['processed'] = 0

        calculo_tempo_afastamento()

        # example of post-processing result
        connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\\Users\\70462036103\\Documents\\Database1.accdb;"
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        # cursor.execute("SELECT COUNT(*) FROM ResultadoBuscarAfastamentos")
        # 1. Query for remaining records
        cursor.execute("SELECT COUNT(*) FROM ResultadoBuscarAfastamentos")
        remaining = cursor.fetchone()[0]
        
        # 2. Query for total records
        cursor.execute("SELECT COUNT(*) FROM ResultadoBuscarAfastamentos")
        total = cursor.fetchone()[0]

        conn.close()

        with bot_status_lock:
            bot_status['tempo_afastamento']['running'] = False
            bot_status['tempo_afastamento']['processed'] = get_tempo_afastamento_count()
            bot_status['tempo_afastamento']['total'] = get_record_count("ResultadoBuscarAfastamentos")
            bot_status['tempo_afastamento']['message'] = "Finalizado com sucesso."

    except Exception as e:
        with bot_status_lock:
            bot_status['tempo_afastamento'] = {
                'running': False,
                'message': f"Erro: {str(e)}",
                'processed': 0,
                'total': 0,
                'error': str(e)
            }

@sistema_de_progressao_horizontal_blueprint.route("/calculo_impacto", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def calculo_impacto():
    engine = get_engine()
    try:
        menu_impacto(engine)
        return jsonify({"message": "Cálculo de impacto concluído!"}), 200
    except Exception as e:
        return jsonify({"error": f"Erro ao executar: {str(e)}"}), 500

#Registro de execução dos bots
@sistema_de_progressao_horizontal_blueprint.route("/menu_bots_calculo")
@login_requerido()
def menu_bots_calculo():
    counts = {
        'busca_manual': get_busca_manual_count(),
        'tempo_afastamento': get_tempo_afastamento_count(),

    }
    
    return render_template(
        'sistema_de_progressao_horizontal/bots/bots_calculo.html',
        counts=counts,
    )

@sistema_de_progressao_horizontal_blueprint.route("/update_counts")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def update_counts():
    counts = {
        'busca_manual': get_record_count('BuscarAfastamentos'),
        'tempo_afastamento': get_record_count('ResultadoBuscarAfastamentos'),
    }
    return jsonify(counts)

