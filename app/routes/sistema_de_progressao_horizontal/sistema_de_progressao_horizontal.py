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
from app.config.requests import requests_session

# Imports locais
from app.config.db import db
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.services.sistema_de_progressao_horizontal.criar_planilha_inicial import criar_planilha_inicial
from app.services.sistema_de_progressao_horizontal.criar_portaria import criar_portaria
from app.services.sistema_de_progressao_horizontal.teste.criacao_portaria_sei import enviar_portaria
from app.services.sistema_de_progressao_horizontal.criar_planilha_sead import criar_planilha_sead
from app.services.sistema_de_progressao_horizontal.criar_previsao_progressao import criar_previsao_progressao
from app.services.sistema_de_progressao_horizontal.bots.busca_manual import buscar_rh_multiprocessamento
from app.services.sistema_de_progressao_horizontal.bots.tempo_afastamento import calculo_tempo_afastamento
from app.services.sistema_de_progressao_horizontal.bots.sql_server_db import get_engine
from app.services.sistema_de_progressao_horizontal.bots.calculo_impacto import menu_impacto
from app.services.sistema_de_progressao_horizontal.bots.registro_bots import get_record_count, get_tempo_afastamento_count, get_busca_manual_count, get_busca_manual_total, get_tempo_afastamento_total, get_calculo_impacto_count, get_calculo_impacto_total
from app.services.sistema_de_progressao_horizontal.bots.retificacoes import analyze_irregular_progressions
from app.services.sistema_de_progressao_horizontal.bots.buscar_detalhes import buscar_detalhes_selenium
import pyodbc
from datetime import datetime
from threading import Thread, Lock
from app.services.sistema_de_progressao_horizontal.bots.atualizar_progressoes import atualizar_progressoes
from app.services.sistema_de_progressao_horizontal.bots.atualizar_banco_geral import atualizar_banco_geral_service
from app.services.sistema_de_progressao_horizontal.bots.atualizar_impedidos import atualizar_impedidos_service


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
    },
    'calculo_impacto': {
        'running': False,
        'message': '',
        'processed': 0,
        'total': 0
    },
    'retificacoes': {
        'running': False,
        'message': '',
        'processed': 0,
        'total': 100
    },
    'buscar_detalhes': {
        'running': False,
        'message': '',
        'processed': 0,
        'total': 100
    }
}

# Add atualizar_impedidos status tracking
bot_status['atualizar_impedidos'] = {
    'running': False,
    'message': '',
    'processed': 0,
    'total': 0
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
    corpoTexto = request.form.get("Corpo do Texto", "")
    descricao = request.form.get("Descricao", "")

    html_path = os.path.expanduser(r'~/Desktop/PortariaProgressaoHorizontal.html')
    if not sei or not portaria:
        flash("É preciso inserir o processo do SEI e o número da portaria.", "error")
    try:
        enviar_portaria(sei, portaria, corpoTexto, descricao)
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
        # connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\\Users\\70462036103\\Documents\\Database1.accdb;"
        connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb;"
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM BuscarAfastamentos WHERE ok IS NULL")
        conn.commit()
        conn.close()

        # Pass the current app context to the thread
        from flask import current_app
        Thread(target=run_busca_process, args=(current_app._get_current_object(),)).start()
        return jsonify({"message": "Busca iniciada!"}), 200
    except Exception as e:
        return jsonify({"error": f"Erro ao executar: {str(e)}"}), 500

def run_busca_process(app):
    """Run the busca process with proper Flask context"""
    global bot_status
    try:
        with app.app_context():  # Use the passed app context
            with bot_status_lock:
                bot_status['busca_manual']['running'] = True
                bot_status['busca_manual']['message'] = "Executando busca manual..."
                bot_status['busca_manual']['processed'] = 0

            # Now this runs within the Flask context
            buscar_rh_multiprocessamento()

            with bot_status_lock:
                bot_status['busca_manual']['running'] = False
                bot_status['busca_manual']['processed'] = get_busca_manual_count()
                bot_status['busca_manual']['total'] = get_busca_manual_total()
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
        return jsonify({
            "error": "Invalid bot name", 
            "requested": bot_name, 
            "available": list(bot_status.keys())
        }), 400

    with bot_status_lock:
        status = bot_status[bot_name].copy()

    try:
        if bot_name == 'tempo_afastamento':
            status['total'] = get_tempo_afastamento_total()
            status['processed'] = get_tempo_afastamento_count()

        elif bot_name == 'busca_manual':
            status['total'] = get_busca_manual_total()
            status['processed'] = get_busca_manual_count()
        
        elif bot_name == 'calculo_impacto':
            status['total'] = get_calculo_impacto_total()
            status['processed'] = get_calculo_impacto_count()
            
        elif bot_name == 'retificacoes':
            pass
        elif bot_name == 'buscar_detalhes':
            pass

    except Exception as e:
        status['error'] = f"Database error: {str(e)}"
        print(f" Error in check_status: {str(e)}")

    return jsonify(status)

@sistema_de_progressao_horizontal_blueprint.route("/tempo_afastamento", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def tempo_afastamento():
    try:
        from threading import Thread
        from flask import current_app
        import pyodbc
        
        # connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=C:\Users\70462036103\Documents\Database1.accdb;"
        connection_string = r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Progressão Horizontal\Database1.accdb;"
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM ResultadoBuscarAfastamentos")
        conn.commit()
        conn.close()

        # PASS THE APP CONTEXT TO THE THREAD
        Thread(target=run_afastamento_process, args=(current_app._get_current_object(),)).start()
        return jsonify({"message": "Busca iniciada!"}), 200
    except Exception as e:
        return jsonify({"error": f"Erro ao executar: {str(e)}"}), 500

def run_afastamento_process(app):
    global bot_status
    try:
        # WRAP IN APP CONTEXT
        with app.app_context():
            with bot_status_lock:
                bot_status['tempo_afastamento']['running'] = True
                bot_status['tempo_afastamento']['message'] = "Executando cálculo de tempo de afastamento..."
                bot_status['tempo_afastamento']['processed'] = 0

            calculo_tempo_afastamento()
        
            with bot_status_lock:
                bot_status['tempo_afastamento']['running'] = False
                bot_status['tempo_afastamento']['processed'] = get_tempo_afastamento_count()
                bot_status['tempo_afastamento']['total'] = get_tempo_afastamento_total()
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
    try:
        from threading import Thread
        Thread(target=run_impacto_process).start()  #  Usar Thread como os outros
        return jsonify({"message": "Cálculo de impacto iniciado!"}), 200
    except Exception as e:
        return jsonify({"error": f"Erro ao executar: {str(e)}"}), 500

def run_impacto_process():
    global bot_status
    try:
        print(" Starting run_impacto_process...")
        
        with bot_status_lock:
            bot_status['calculo_impacto']['running'] = True
            bot_status['calculo_impacto']['message'] = "Executando cálculo de impacto..."
            bot_status['calculo_impacto']['processed'] = 0

        #  Executar com parâmetros corretos
        engine = get_engine()
        menu_impacto(engine, None)  # Segundo parâmetro = None para processar todos

        with bot_status_lock:
            bot_status['calculo_impacto']['running'] = False
            bot_status['calculo_impacto']['processed'] = get_calculo_impacto_count()
            bot_status['calculo_impacto']['total'] = get_calculo_impacto_total()
            bot_status['calculo_impacto']['message'] = "Cálculo de impacto concluído com sucesso."

        print(" run_impacto_process completed successfully")

    except Exception as e:
        print(f" Error in run_impacto_process: {str(e)}")
        import traceback
        traceback.print_exc()
        
        with bot_status_lock:
            bot_status['calculo_impacto'] = {
                'running': False,
                'message': f"Erro: {str(e)}",
                'processed': 0,
                'total': 0,
                'error': str(e)
            }
#Registro de execução dos bots
@sistema_de_progressao_horizontal_blueprint.route("/menu_bots_calculo")
@login_requerido()
def menu_bots_calculo():
    counts = {
        'busca_manual': get_busca_manual_count(),
        'tempo_afastamento': get_tempo_afastamento_count(),
        'calculo_impacto': get_calculo_impacto_count()

    }
    
    return render_template(
        'sistema_de_progressao_horizontal/bots/bots_calculo.html',
        counts=counts,
        hide_btn_voltar=True,
    )

@sistema_de_progressao_horizontal_blueprint.route("/update_counts")
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def update_counts():
    counts = {
        'busca_manual': get_busca_manual_count(),
        'tempo_afastamento': get_tempo_afastamento_count(),
        'calculo_impacto': get_calculo_impacto_count()
    }
    return jsonify(counts)

@sistema_de_progressao_horizontal_blueprint.route("/retificacoes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def retificacoes():
    try:
        from threading import Thread
        from flask import current_app
        
        # Start the thread passing the app context
        Thread(target=run_retificacoes_process, args=(current_app._get_current_object(),)).start()
        return jsonify({"message": "Análise iniciada!"}), 200
    except Exception as e:
        return jsonify({"error": f"Erro ao executar: {str(e)}"}), 500

def run_retificacoes_process(app):
    global bot_status
    try:
        with app.app_context():
            with bot_status_lock:
                bot_status['retificacoes']['running'] = True
                bot_status['retificacoes']['message'] = "Analisando progressões irregulares..."
                bot_status['retificacoes']['processed'] = 0
                bot_status['retificacoes']['total'] = 100 # Fake total for UI

            # Run the script you created
            analyze_irregular_progressions()

            with bot_status_lock:
                bot_status['retificacoes']['running'] = False
                bot_status['retificacoes']['processed'] = 100
                bot_status['retificacoes']['total'] = 100
                bot_status['retificacoes']['message'] = "Relatório gerado na Área de Trabalho."

    except Exception as e:
        with bot_status_lock:
            bot_status['retificacoes'] = {
                'running': False,
                'message': f"Erro: {str(e)}",
                'processed': 0,
                'total': 0,
                'error': str(e)
            }

@sistema_de_progressao_horizontal_blueprint.route("/buscar_detalhes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def buscar_detalhes():
    try:
        from threading import Thread
        from flask import current_app
        Thread(target=run_buscar_detalhes_process, args=(current_app._get_current_object(),)).start()
        return jsonify({"message": "Busca de detalhes iniciada!"}), 200
    except Exception as e:
        return jsonify({"error": f"Erro: {str(e)}"}), 500

def run_buscar_detalhes_process(app):
    global bot_status
    try:
        with app.app_context():
            with bot_status_lock:
                bot_status['buscar_detalhes']['running'] = True
                bot_status['buscar_detalhes']['message'] = "Buscando detalhes no RHNet..."
            
            buscar_detalhes_selenium()

            with bot_status_lock:
                bot_status['buscar_detalhes']['running'] = False
                bot_status['buscar_detalhes']['message'] = "Detalhes salvos no banco de dados."
    except Exception as e:
        with bot_status_lock:
            bot_status['buscar_detalhes'] = {'running': False, 'error': str(e)}

@sistema_de_progressao_horizontal_blueprint.route("/atualizar_banco_novas_prog", methods=["POST"])
@login_requerido()
def atualizar_banco_novas_prog():
    try:
        dados = request.get_json()
        mes = dados.get('mes')
        ano = dados.get('ano')
        
        if not mes or not ano:
            return jsonify({"success": False, "error": "Mês e Ano são obrigatórios."}), 400

        resultado = atualizar_progressoes(mes, ano)
        return jsonify({"success": True, "message": f"Concluído! {resultado['sucesso']} atualizados."}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@sistema_de_progressao_horizontal_blueprint.route("/atualizar_banco_geral", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def atualizar_banco_geral():
    try:
        # Faz a chamada para a API
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_de_progressao_horizontal/atualizar_banco_geral")
        data = response.json()
        
        if response.status_code == 200:
            return jsonify({
                "success": True,
                "message": f"Sincronização concluída! {data.get('sucesso', 0)} registros processados."
            }), 200
        else:
            return jsonify({"success": False, "error": data.get('error', 'Erro na API')}), 500
            
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@sistema_de_progressao_horizontal_blueprint.route("/atualizar_impedidos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def atualizar_impedidos():
    try:
        # Run the atualizar_impedidos service in a background thread and let the UI poll status
        from threading import Thread
        from flask import current_app

        Thread(target=run_atualizar_impedidos_process, args=(current_app._get_current_object(),)).start()
        return jsonify({"message": "Atualização de impedidos iniciada!"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": f"Erro ao iniciar: {str(e)}"}), 500


def run_atualizar_impedidos_process(app):
    global bot_status
    try:
        with app.app_context():
            with bot_status_lock:
                bot_status['atualizar_impedidos']['running'] = True
                bot_status['atualizar_impedidos']['message'] = 'Atualizando impedidos...'
                bot_status['atualizar_impedidos']['processed'] = 0

            # Execute the service
            total = atualizar_impedidos_service()

            with bot_status_lock:
                bot_status['atualizar_impedidos']['running'] = False
                bot_status['atualizar_impedidos']['processed'] = total
                bot_status['atualizar_impedidos']['total'] = total
                bot_status['atualizar_impedidos']['message'] = f'Processamento concluído. {total} atualizados.'

    except Exception as e:
        with bot_status_lock:
            bot_status['atualizar_impedidos'] = {
                'running': False,
                'message': f'Erro: {str(e)}',
                'processed': 0,
                'total': 0,
                'error': str(e)
            }

@sistema_de_progressao_horizontal_blueprint.route("/atualizar_historico_progressoes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Progressão Horizontal", descricao_nivel_minimo="Usuário")
def atualizar_historico_progressoes():
    try:
        # Faz a chamada para a API
        response = requests_session.get(f"{os.getenv('API_BASE_URL')}/api/sistema_de_progressao_horizontal/atualizar_historico_progressoes")
        data = response.json()
        
        if response.status_code == 200:
            return jsonify({
                "success": True,
                "message": f"Sincronização concluída! {data.get('sucesso', 0)} registros processados."
            }), 200
        else:
            return jsonify({"success": False, "error": data.get('error', 'Erro na API')}), 500
            
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500