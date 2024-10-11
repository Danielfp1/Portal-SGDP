from flask_wtf import CSRFProtect
from dotenv import dotenv_values

from app.config.db import db
from app.config.login import login_manager

from app.routes.index import index_page
from app.routes.login import login_page
from app.routes.home import home_page
from app.routes.sistema_banco_de_dados import sistema_banco_de_dados

from app.routes.error import error_404_page_not_found
from app.routes.error import error_500_internal_server_error


def configure_flask(app, config) -> None:
    """
    Função para configurar o Flask.

    Args:
        app (Flask): Aplicação Flask.
        config (dict): Dicionário com as variáveis de ambiente
    """

    app.config['SECRET_KEY'] = config['SECRET_KEY']         # Chave secreta para sessões
    app.config['VERSION'] = '0.3.0'                         # Versão da aplicação
    app.config['VERSION_SISTEMA_BANCO_DE_DADOS'] = '0.1.0'  # Versão do sistema de banco de dados
    app.template_folder = r'app\templates'                  # Define o diretório de templates
    app.static_folder = r'app\templates'                    # Define o diretório de arquivos estáticos


def configure_blueprints(app) -> None:
    """
    Função para configurar os blueprints do Flask.
    """

    app.register_blueprint(index_page)
    app.register_blueprint(login_page)
    app.register_blueprint(home_page)
    app.register_blueprint(sistema_banco_de_dados, url_prefix='/sistema_banco_de_dados')
    

def configure_dotenv() -> dict:
    """
    Função para carregar as variáveis de ambiente.

    Returns:
        dict: Dicionário com as variáveis de ambiente.
    """

    global config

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
    from app.models.Usuario import Usuario
    @login_manager.user_loader
    def load_user(user_id):
        return Usuario.query.get(int(user_id))

    # Outras configurações de segurança se tratando de dados sensíveis.
    app.config['SESSION_PROTECTION'] = 'strong'                         # help prevent session fixation attacks.
    app.config['SESSION_COOKIE_HTTPONLY'] = True                        # help prevent XSS. 
    app.config['SESSION_COOKIE_SECURE'] = not eval(config['DEBUG'])     # you will want to set this to False during development. this is due to the lack of SSL during development.
    app.config['SESSION_COOKIE_SAMESITE'] = 'Strict'                    # help prevent CSRF.
    # app.config['PERMANENT_SESSION_LIFETIME'] = 3600                     # session timeout. 3600 seconds = 1 hour.
    csrf = CSRFProtect(app)


def configure_error_handlers(app) -> None:
    """
    Função para configurar os handlers de erro.

    Args:
        app (Flask): Aplicação Flask.
    """

    app.register_error_handler(404, error_404_page_not_found)
    app.register_error_handler(500, error_500_internal_server_error)


def initialize_models():
    from app.models.Acesso import Acesso
    from app.models.Atendimento import Atendimento
    from app.models.AtendimentoCoordenacaoRegional import AtendimentoCoordenacaoRegional
    from app.models.Atualizacao import Atualizacao
    from app.models.Aula import Aula
    from app.models.AulaFechamento import AulaFechamento
    from app.models.Cargo import Cargo
    from app.models.CargoGrupo import CargoGrupo
    from app.models.Contato import Contato
    from app.models.CoordenacaoRegional import CoordenacaoRegional
    from app.models.Endereco import Endereco
    from app.models.Funcao import Funcao
    from app.models.Modulacao import Modulacao
    from app.models.ModulacaoFechamento import ModulacaoFechamento
    from app.models.Municipio import Municipio
    from app.models.NivelAcesso import NivelAcesso
    from app.models.Referencia import Referencia
    from app.models.Rubrica import Rubrica
    from app.models.RubricaGrupo import RubricaGrupo
    from app.models.RubricaVinculoFechamento import RubricaVinculoFechamento
    from app.models.Servidor import Servidor
    from app.models.Sistema import Sistema
    from app.models.Unidade import Unidade
    from app.models.UnidadeHistorico import UnidadeHistorico
    from app.models.UpdateLog import UpdateLog
    from app.models.Usuario import Usuario
    from app.models.Vinculo import Vinculo
    from app.models.VinculoCargo import VinculoCargo


def run(app) -> None:
    """
    Função para rodar a aplicação.

    Args:
        app (Flask): Aplicação Flask.
    """

    # Configura a aplicação
    config = configure_dotenv()
    initialize_models()
    configure_flask(app, config)
    configure_db(app, config)
    configure_login(app, config)
    configure_blueprints(app)
    configure_error_handlers(app)

    # Inicia a aplicação
    app.run(debug=eval(config['DEBUG']))