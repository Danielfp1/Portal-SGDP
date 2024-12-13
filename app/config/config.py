# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import multiprocessing
import os
from io import StringIO
import logging
import logging.handlers
import threading
import socket

# Imports de terceiros
from dotenv import load_dotenv
from engineio.async_drivers import gevent # Hidden import
import pyodbc # Hidden import
from flask import Flask
from flask_migrate import Migrate
import webview

# Imports locais
from app.config.db import db
from app.config.socketio import socketio
from app.config.login import login_manager
from app.routes.base.index import index_page
from app.routes.base.login import login_page
from app.routes.base.home import home_page
from app.routes.sistema_de_atualizacao_do_banco.sistema_de_atualizacao_do_banco import sistema_de_atualizacao_do_banco_blueprint
from app.routes.sistema_de_agendamentos.sistema_de_agendamentos import sistema_de_agendamentos_blueprint
from app.routes.sistema_de_acessos.sistema_de_acessos import sistema_de_acessos_blueprint
from app.routes.sistema_do_processo_seletivo_simplificado.sistema_do_processo_seletivo_simplificado import sistema_do_processo_seletivo_simplificado_blueprint
from app.routes.sistema_de_contratos.sistema_de_contratos import sistema_de_contratos_blueprint
from app.routes.sistema_processo_seletivo_grad.sistema_do_processo_seletivo__grad import sistema_do_processo_seletivo__grad
from app.routes.sistema_de_remocao.sistema_de_remocao import sistema_de_remocao_blueprint
from app.routes.base.error import error_404_page_not_found, uncaught_exception
from app.utils.encode_utils import encode, decode


# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


def configure_flask(app) -> None:
    """
    Função para configurar o Flask.

    Args:
        app (Flask): Aplicação Flask.
    """

    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')                  # Chave secreta para sessões
    app.config['VERSION'] = '1.0.0'                                     # Versão da aplicação
    app.config['VERSION_SISTEMA_DE_ATUALIZACAO_DO_BANCO'] = '0.1.0'     # Versão do sistema de banco de dados
    app.template_folder = r'app\templates'                              # Define o diretório de templates
    app.static_folder = r'app\templates'                                # Define o diretório de arquivos estáticos
    

def configure_blueprints(app) -> None:
    """
    Função para configurar os blueprints do Flask.
    """

    app.register_blueprint(index_page)
    app.register_blueprint(login_page)
    app.register_blueprint(home_page)
    app.register_blueprint(sistema_de_atualizacao_do_banco_blueprint, url_prefix='/sistema_de_atualizacao_do_banco')
    app.register_blueprint(sistema_do_processo_seletivo__grad, url_prefix='/sistema_do_processo_seletivo__grad')
    app.register_blueprint(sistema_de_agendamentos_blueprint, url_prefix='/sistema_de_agendamentos')
    app.register_blueprint(sistema_do_processo_seletivo_simplificado_blueprint, url_prefix='/sistema_do_processo_seletivo_simplificado')
    app.register_blueprint(sistema_de_contratos_blueprint, url_prefix='/sistema_de_contratos')
    app.register_blueprint(sistema_de_remocao_blueprint, url_prefix='/sistema_de_remocao')
    app.register_blueprint(sistema_de_acessos_blueprint, url_prefix='/sistema_de_acessos')
    

def configure_dotenv() -> dict:
    """
    Função para carregar as variáveis de ambiente em desenvolvimento e produção após instalação com pyinstaller e Innosetup.

    Returns:
        dict: Dicionário com as variáveis de ambiente.
    """

    # Carrega as variáveis de ambiente
    load_dotenv()

    # Verifica se o arquivo .env está presente
    if os.path.isfile('.env'):

        # Codifica o conteúdo do arquivo .env para gerar o arquivo .key
        encode('.env', '.key')

    # Verifica se a aplicação está rodando em produção
    else:
        
        # Decodifica o conteúdo do arquivo .key
        decoded_content = decode('_internal/.key')

        # Cria uma stream com o conteúdo decodificado
        env_file = StringIO(decoded_content)

        # Carrega as variáveis de ambiente
        load_dotenv(stream=env_file)


def load_session(app) -> None:
    """
    Função para carregar a sessão do Flask.

    Args:
        app (Flask): Aplicação Flask.
    """

    # Verifica se o arquivo .save está presente
    if os.path.isfile('.save'):

        pass

    # Verifica se a aplicação está rodando em produção
    else:
        
        # Decodifica o conteúdo do arquivo .key
        decoded_content = decode('_internal/.save')

        # Cria uma stream com o conteúdo decodificado
        env_file = StringIO(decoded_content)

        # Carrega as variáveis de ambiente
        load_dotenv(stream=env_file)


def configure_db(app) -> None:
    """
    Função para configurar o banco de dados.

    Args:
        app (Flask): Aplicação Flask
    """

    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URI') # String de conexão com o banco de dados
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False              # Remove warnings do SQLAlchemy sobre feature que não está sendo utilizada
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_recycle': 600,                                          # Recycle connections after 600 seconds
        'pool_pre_ping': True                                         # Enable pre-ping to ensure connections are valid
    }

    db.init_app(app)                                                  # Coneta o banco de dados com a aplicação
    migrate = Migrate(app, db)                                        # Inicializa o Migrate com a aplicação e o banco de dados


def configure_login(app) -> None:
    """
    Função para setar as configurações de autenticação do Flask-Login.

    Args:
        app (Flask): Aplicação Flask.
    """

    # Inicializa o login manager
    login_manager.init_app(app)

    # Define a rota de login
    login_manager.login_view = 'login_page.login'

    # Carrega o usuário
    from app.models.sistema_de_acessos.Usuario import Usuario
    @login_manager.user_loader
    def load_user(user_id):
        return Usuario.query.get(int(user_id))

    # Outras configurações de segurança se tratando de dados sensíveis.
    # app.config['SESSION_PROTECTION'] = 'strong'                         # help prevent session fixation attacks.
    # app.config['SESSION_COOKIE_HTTPONLY'] = True                        # help prevent XSS. 
    # app.config['SESSION_COOKIE_SECURE'] = not eval(os.getenv('DEBUG'))  # you will want to set this to False during development. this is due to the lack of SSL during development.
    # app.config['SESSION_COOKIE_SAMESITE'] = 'Strict'                    # help prevent CSRF.
    # app.config['PERMANENT_SESSION_LIFETIME'] = 3600                     # session timeout. 3600 seconds = 1 hour.
    # csrf = CSRFProtect(app)


def configure_error_handlers(app) -> None:
    """
    Função para configurar os handlers de erro.

    Args:
        app (Flask): Aplicação Flask.
    """

    app.register_error_handler(404, error_404_page_not_found)
    app.register_error_handler(Exception, uncaught_exception)


def initialize_models():
    """
    Função para inicializar os modelos do banco de dados.
    """
    from app.models.sistema_de_acessos.Acesso import Acesso
    from app.models.sistema_de_agendamentos.Agendamento import Agendamento
    from app.models.sistema_de_agendamentos.AgendamentoCoordenacaoRegional import AgendamentoCoordenacaoRegional
    from app.models.sistema_de_atualizacao_do_banco.Atualizacao import Atualizacao
    from app.models.base.Aula import Aula
    from app.models.base.Cargo import Cargo
    from app.models.base.CargoGrupo import CargoGrupo
    from app.models.base.Contato import Contato
    from app.models.base.CoordenacaoRegional import CoordenacaoRegional
    from app.models.base.Endereco import Endereco
    from app.models.base.Funcao import Funcao
    from app.models.base.Modulacao import Modulacao
    from app.models.base.Municipio import Municipio
    from app.models.base.Referencia import Referencia
    from app.models.base.Rubrica import Rubrica
    from app.models.base.RubricaGrupo import RubricaGrupo
    from app.models.base.RubricaVinculo import RubricaVinculo
    from app.models.base.Servidor import Servidor
    from app.models.base.Unidade import Unidade
    from app.models.base.UnidadeHistorico import UnidadeHistorico
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_atualizacao_do_banco.SistemaAtualizacaoBancoLogVinculo import SistemaAtualizacaoBancoLogVinculo
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_acessos.Sistema import Sistema
    from app.models.sistema_de_acessos.NivelAcesso import NivelAcesso
    from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao
    from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
    from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
    from app.models.sistema_processo_seletivo_simplificado.Processo import Processo
    from app.models.sistema_processo_seletivo_simplificado.ConvocacaoStatus import ConvocacaoStatus
    from app.models.sistema_processo_seletivo_simplificado.SolicitacaoStatus import SolicitacaoStatus
    from app.models.sistema_processo_seletivo_simplificado.Documento import Documento


def configure_logging():
    """
    Função para configurar o logging com limite de tamanho do log.
    """

    # Configura pasta temporária
    if not os.path.exists('tmp'):
        os.makedirs('tmp')

    # Configura o RotatingFileHandler para limitar o tamanho do log
    file_handler = logging.handlers.RotatingFileHandler('tmp/.log', encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
    
    # Configura o StreamHandler para log no console
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

    # Obtém o logger padrão do Python e adiciona os handlers
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)


def configure_socketio(app) -> None:
    """
    Função para inicializar o SocketIO.

    Args:
        app (Flask): Aplicação Flask.
    """
    
    socketio.init_app(app, async_mode="gevent")

    return socketio


def configure_multiprocessing() -> None:
    """
    Função para configurar o multiprocessing no Windows.
    """

    # Configura o multiprocessing para Windows
    multiprocessing.freeze_support()
    multiprocessing.set_start_method("spawn")


def create_context():
    """
    Função para criar o contexto da aplicação Flask para uso em scripts de uso único.

    Returns:
        Flask: Aplicação Flask.
    """

    # Inicializa a aplicação
    app = Flask(__name__)

    # Configura a aplicação
    configure_dotenv()
    initialize_models()
    configure_flask(app)
    configure_db(app)
    configure_login(app)
    configure_blueprints(app)
    configure_error_handlers(app)
    configure_logging()
    configure_socketio(app)
    configure_multiprocessing()

    # Retorna a aplicação
    return app


def start_app(app):
    """
    Função para configurar o PyWebView.

    Args:
        app (Flask): Aplicação Flask.
    """
    
    # Abre a aplicação pelo navegador ao invés do PyWebView se a variável WEB estiver presente
    if not eval(os.getenv("WEBVIEW")):
        logging.info(f"Iniciando aplicação em: http://127.0.0.1:5000.")
        socketio.run(app, debug=eval(os.getenv('DEBUG')))
        return

    # Busca uma porta livre
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('127.0.0.1', 0))
    addr, port = s.getsockname()
    s.close()

    # Inicia o servidor Flask em uma thread separada
    server_thread = threading.Thread(target=lambda: socketio.run(app, host=addr, port=port))
    server_thread.daemon = True
    server_thread.start()

    # Inicia o PyWebView
    webview.create_window('Portal SGDP', f'http://{addr}:{port}', maximized=True, text_select=True, confirm_close=True)
    webview.start(debug=eval(os.getenv('DEBUG')))


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def run(app) -> None:
    """
    Função para rodar a aplicação.

    Args:
        app (Flask): Aplicação Flask.
    """

    # Configura a aplicação
    configure_dotenv()
    initialize_models()
    configure_flask(app)
    configure_db(app)
    configure_login(app)
    configure_blueprints(app)
    configure_error_handlers(app)
    configure_logging()
    configure_socketio(app)
    configure_multiprocessing()

    # Inicia a aplicação
    start_app(app)