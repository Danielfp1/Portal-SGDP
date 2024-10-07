from flask_wtf import CSRFProtect
from dotenv import dotenv_values

from app.config.db import db
from app.config.login import login_manager

from app.routes.index import index_page
from app.routes.login import login_page
from app.routes.atendimentos import atendimentos_page
from app.routes.home import home_page
from app.routes.modulacoes import modulacoes_page

from app.routes.error import error_404_page_not_found
from app.routes.error import error_500_internal_server_error

def configure_flask(app, config) -> None:
    """
    Função para configurar o Flask.

    Args:
        app (Flask): Aplicação Flask.
        config (dict): Dicionário com as variáveis de ambiente
    """

    app.config['SECRET_KEY'] = config['SECRET_KEY']     # Chave secreta para sessões
    app.config['VERSION'] = '0.1.0'                    # Versão da aplicação
    app.template_folder = r'app\templates'              # Define o diretório de templates
    app.static_folder = r'app\templates'                # Define o diretório de arquivos estáticos


def configure_blueprints(app) -> None:
    """
    Função para configurar os blueprints do Flask.
    """

    app.register_blueprint(index_page)
    app.register_blueprint(login_page)
    app.register_blueprint(home_page)
    app.register_blueprint(atendimentos_page)
    app.register_blueprint(modulacoes_page)
    

def configure_dotenv() -> dict:
    """
    Função para configurar as variáveis de ambiente.

    Returns:
        dict: Dicionário com as variáveis de ambiente.
    """

    config = {
        **dotenv_values(".env"),
        **dotenv_values("_internal/.env")
    }

    return config


def configure_db(app, config) -> None:
    """
    Função para configurar o banco de dados.

    Args:
        app (Flask): Aplicação Flask
        config (dict): Dicionário com as variáveis de ambiente
    """

    app.config['SQLALCHEMY_DATABASE_URI'] = config['DATABASE_URI']
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False # Remove warnings do SQLAlchemy
    db.init_app(app)


def configure_login(app, config) -> None:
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
    from app.models.Servidor import Servidor
    @login_manager.user_loader
    def load_user(servidor_id):
        return Servidor.query.get(int(servidor_id))

    # Outras configurações de segurança se tratando de dados sensíveis
    app.config['SESSION_PROTECTION'] = 'strong'                         # help prevent session fixation attacks.
    app.config['SESSION_COOKIE_HTTPONLY'] = True                        # help prevent XSS. 
    app.config['SESSION_COOKIE_SECURE'] = not eval(config['DEBUG'])     # you will want to set this to False during development. this is due to the lack of SSL during development.
    app.config['SESSION_COOKIE_SAMESITE'] = 'Strict'                    # help prevent CSRF.
    app.config['PERMANENT_SESSION_LIFETIME'] = 3600                     # session timeout. 3600 seconds = 1 hour.
    csrf = CSRFProtect(app)


def configure_error_handlers(app) -> None:
    """
    Função para configurar os handlers de erro.

    Args:
        app (Flask): Aplicação Flask.
    """

    app.register_error_handler(404, error_404_page_not_found)
    app.register_error_handler(500, error_500_internal_server_error)


def run(app) -> None:
    """
    Função para rodar a aplicação.

    Args:
        app (Flask): Aplicação Flask.
    """

    # Configura a aplicação
    config = configure_dotenv()
    configure_flask(app, config)
    configure_db(app, config)
    configure_login(app, config)
    configure_blueprints(app)
    configure_error_handlers(app)

    # Inicia a aplicação
    app.run(debug=eval(config['DEBUG']))