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
import requests

# Imports de terceiros
from dotenv import load_dotenv
from engineio.async_drivers import gevent # Hidden import
import pyodbc # Hidden import
from flask import Flask
from flask_migrate import Migrate
import webview

# Imports locais
from app.config.socketio import socketio
from app.routes.base.index import index_page
from app.routes.base.login import login_page
from app.routes.base.home import home_page
from app.routes.sistema_do_processo_seletivo_simplificado.sistema_do_processo_seletivo_simplificado import sistema_do_processo_seletivo_simplificado_blueprint
from app.routes.sistema_de_registro_de_admissao_tce.sistema_de_registro_de_admissao_tce import sistema_de_registro_de_admissao_tce_blueprint
from app.routes.sistema_de_progressao_horizontal.sistema_de_progressao_horizontal import sistema_de_progressao_horizontal_blueprint
from app.routes.sistema_de_cadastro_de_processos.sistema_de_cadastro_de_processos import sistema_de_cadastro_de_processos_blueprint
from app.routes.sistema_de_cadastro_de_processos.calculo_tempo import calculo_tempo_blueprint
from app.routes.sistema_de_declaracoes_da_suponto.sistema_de_declaracoes_da_suponto import sistema_de_declaracoes_da_suponto_blueprint
from app.routes.sistema_de_gratificacao_de_formacao_avancada.sistema_de_gratificacao_de_formacao_avancada import sistema_de_gratificacao_de_formacao_avancada_blueprint
from app.routes.sistema_de_buscar_modulacoes.sistema_de_buscar_modulacoes import sistema_de_buscar_modulacoes_blueprint
from app.routes.sistema_de_buscar_modulacoes_2.sistema_de_buscar_modulacoes_2 import sistema_de_buscar_modulacoes_2_blueprint
from app.routes.sistema_de_ferias_coletivas.sistema_de_ferias_coletivas import sistema_de_ferias_coletivas_blueprint
from app.routes.sistema_de_frequencia.sistema_de_frequencia import sistema_de_frequencia_blueprint
from app.routes.sistema_de_empenhos.sistema_de_empenhos import sistema_de_empenhos_blueprint
from app.routes.base.update import update_page
from app.routes.base.error import error_404_page_not_found, uncaught_exception
from app.utils.encode_utils import encode, decode
from app.routes.sistema_de_ressarcimentos.sistema_de_ressarcimentos import sistema_de_ressarcimentos_blueprint
from app.config.db import db
from app.routes.sistema_de_atualizacao_do_banco.sistema_de_atualizacao_do_banco import sistema_de_atualizacao_do_banco_blueprint
from app.routes.sistema_de_acessos.sistema_de_acessos import sistema_de_acessos_blueprint
from app.routes.sistema_de_inclusao.sistema_de_inclusao import sistema_de_inclusao_blueprint
from app.routes.sistema_de_buscar_modulacoes_pge.sistema_de_buscar_modulacoes_pge import sistema_de_buscar_modulacoes_pge_blueprint
from app.routes.painel_sgdp.painel_sgdp import painel_sgdp_blueprint
from app.routes.sistema_de_gestao_de_riscos.sistema_de_gestao_de_riscos import sistema_de_gestao_de_riscos_blueprint
from app.routes.sistema_de_referencias.sistema_de_referencias import sistema_de_referencias_blueprint
from app.routes.sistema_de_aposentadoria.sistema_de_aposentadoria import sistema_de_aposentadoria_blueprint
from app.routes.sistema_de_fcs.sistema_de_fcs import sistema_de_fcs_e_grat_blueprint
from app.routes.sistema_de_contratos.sistema_de_contratos import sistema_de_contratos_blueprint
from app.routes.sistema_de_consultas_de_pad.sistema_de_consultas_de_pad import sistema_de_consultas_de_pad_blueprint
from app.routes.relatorio_de_ocorrencias.relatorio_de_ocorrencias import relatorio_de_ocorrencias_blueprint
from app.routes.sistema_de_progressao_promove.sistema_de_progressao_promove import sistema_de_progressao_promove_blueprint
from app.routes.sistema_de_licenca_premio.sistema_de_licenca_premio import sistema_de_licenca_premio_blueprint
from app.routes.sistema_de_atestados.sistema_de_atestados import sistema_de_atestados_blueprint
from app.routes.sistema_de_relatorio_de_faltas.sistema_de_relatorio_de_faltas import sistema_de_relatorio_de_faltas_blueprint
from app.routes.sistema_de_documentos_sei.sistema_de_documentos_sei import sistema_de_documentos_sei_blueprint
from app.routes.sistema_de_ferias.sistema_de_ferias import sistema_de_ferias_blueprint

from app.routes.sistema_de_financas.sistema_de_financas import sistema_de_financas_blueprint
from app.routes.sistema_de_cadastro_de_processos.gefop.ajustar_lp import ajustar_lp_blueprint
from app.routes.sistema_de_relatorio_goiasprev.sistema_de_relatorio_goiasprev import sistema_de_relatorio_goiasprev_blueprint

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
    app.template_folder = r'app\templates'                              # Define o diretório de templates
    app.static_folder = r'app\templates'                                # Define o diretório de arquivos estáticos
    app.upload_folder = r'app\uploads'

    # Versão da aplicação
    app.config['Portal SGDP'] = '1.0.0'                                     
    app.config['Sistema de Acessos'] = '1.1.1'
    app.config['Sistema de Agendamentos'] = '1.0.0'
    app.config['Sistema de Aposentadoria'] = '1.9.7' # Sistema de Cadastro de Processos
    app.config['Sistema de Atestados'] = '1.5.1'
    app.config['Sistema de Atualização do Banco'] = '2.0.0'
    app.config['Sistema de Buscar Modulações'] = '1.0.83'
    app.config['Sistema de Buscar Modulações de Aposentadoria'] = '1.0.51'
    app.config['Sistema de Buscar Modulações PGE'] = '1.0.83'
    app.config['Sistema de Consultas de PAD'] = '1.2'
    app.config['Sistema de Contratos'] = '0.1.0'
    app.config['Sistema de Declarações'] = '0.1.0'
    app.config['Sistema de Declarações da SUPONTO'] = '2.2.3'
    app.config['Sistema de Documentos SEI'] = '0.2.93'
    app.config['Sistema de Dossiê'] = '0.1.0'
    app.config['Sistema de Empenhos'] = '1.0.2'
    app.config['Sistema de Estágio Probatório'] = '0.0.0'
    app.config['Sistema de Férias'] = '1.2.1'
    app.config['Sistema de Férias Coletivas'] = '1.10.2'
    app.config['Sistema de Finanças'] = '1.0.6'
    app.config['Sistema de Frequência'] = '2'
    app.config['Sistema de Gestão de Riscos'] = '2'
    app.config['Sistema de Gratificação de Formação Avançada'] = '1.9.2'
    app.config['Sistema de Licença Prêmio'] = '0.2.32'
    app.config['Sistema do Processo Seletivo Simplificado'] = '1.6.0'
    app.config['Sistema de Progressão Horizontal'] = '0.1.0'
    app.config['Sistema de Progressão Promove'] = '1.0.10'
    app.config['Sistema de Referências'] = '0.0.1'
    app.config['Sistema de Registro de Admissão TCE'] = '0.3.0'
    app.config['Sistema de Relatório de Faltas'] = '1.1.0'
    app.config['Sistema de Relatórios de Ocorrências'] = '1.5.2'
    app.config['Sistema de Ressarcimentos'] = '1.0.0'
    app.config['DESATIVADO Sistema de Aposentadoria'] = '0.0.1'
    app.config['Sistema de Relatório Goiasprev'] = '1.0.0'

def configure_blueprints(app) -> None:
    """
    Função para configurar os blueprints do Flask.
    """

    app.register_blueprint(index_page)
    app.register_blueprint(login_page)
    app.register_blueprint(home_page)
    app.register_blueprint(update_page)
    app.register_blueprint(sistema_de_registro_de_admissao_tce_blueprint, url_prefix='/sistema_de_registro_de_admissao_tce')
    app.register_blueprint(sistema_do_processo_seletivo_simplificado_blueprint, url_prefix='/sistema_do_processo_seletivo_simplificado')
    app.register_blueprint(sistema_de_progressao_horizontal_blueprint, url_prefix='/sistema_de_progressao_horizontal')
    app.register_blueprint(sistema_de_cadastro_de_processos_blueprint, url_prefix='/sistema_de_aposentadoria')
    app.register_blueprint(calculo_tempo_blueprint, url_prefix='/sistema_de_aposentadoria')
    app.register_blueprint(sistema_de_gratificacao_de_formacao_avancada_blueprint, url_prefix='/sistema_de_gratificacao_de_formacao_avancada')
    app.register_blueprint(sistema_de_declaracoes_da_suponto_blueprint, url_prefix='/sistema_de_declaracoes_da_suponto')
    app.register_blueprint(sistema_de_ressarcimentos_blueprint, url_prefix='/sistema_de_ressarcimentos')
    app.register_blueprint(sistema_de_ferias_blueprint, url_prefix='/sistema_de_ferias')
    app.register_blueprint(sistema_de_ferias_coletivas_blueprint, url_prefix='/sistema_de_ferias_coletivas')
    app.register_blueprint(sistema_de_atualizacao_do_banco_blueprint, url_prefix='/sistema_de_atualizacao_do_banco')
    app.register_blueprint(sistema_de_acessos_blueprint, url_prefix='/sistema_de_acessos')
    app.register_blueprint(sistema_de_buscar_modulacoes_blueprint, url_prefix='/sistema_de_buscar_modulacoes')
    app.register_blueprint(sistema_de_buscar_modulacoes_2_blueprint, url_prefix='/sistema_de_buscar_modulacoes_de_aposentadoria')
    app.register_blueprint(sistema_de_inclusao_blueprint, url_prefix='/sistema_de_inclusao')
    app.register_blueprint(sistema_de_frequencia_blueprint, url_prefix='/sistema_de_frequencia')
    app.register_blueprint(sistema_de_empenhos_blueprint, url_prefix='/sistema_de_empenhos')
    app.register_blueprint(sistema_de_buscar_modulacoes_pge_blueprint, url_prefix='/sistema_de_buscar_modulacoes_pge')
    app.register_blueprint(painel_sgdp_blueprint, url_prefix='/painel_sgdp')
    app.register_blueprint(sistema_de_gestao_de_riscos_blueprint, url_prefix='/sistema_de_gestao_de_riscos')
    app.register_blueprint(sistema_de_referencias_blueprint, url_prefix='/sistema_de_referencias')
    app.register_blueprint(sistema_de_aposentadoria_blueprint, url_prefix='/desativado_sistema_de_aposentadoria')
    app.register_blueprint(sistema_de_fcs_e_grat_blueprint, url_prefix='/sistema_de_fcs_e_grat')
    app.register_blueprint(sistema_de_contratos_blueprint, url_prefix='/sistema_de_contratos')
    app.register_blueprint(sistema_de_consultas_de_pad_blueprint, url_prefix='/sistema_de_consultas_de_pad')
    app.register_blueprint(relatorio_de_ocorrencias_blueprint, url_prefix='/sistema_de_relatorios_de_ocorrencias')
    app.register_blueprint(sistema_de_progressao_promove_blueprint, url_prefix='/sistema_de_progressao_promove')
    app.register_blueprint(sistema_de_licenca_premio_blueprint, url_prefix='/sistema_de_licenca_premio')
    app.register_blueprint(sistema_de_atestados_blueprint, url_prefix='/sistema_de_atestados')
    app.register_blueprint(sistema_de_relatorio_de_faltas_blueprint, url_prefix='/sistema_de_relatorio_de_faltas')
    app.register_blueprint(sistema_de_documentos_sei_blueprint, url_prefix='/sistema_de_documentos_sei')
    app.register_blueprint(sistema_de_financas_blueprint, url_prefix='/sistema_de_financas')
    app.register_blueprint(ajustar_lp_blueprint, url_prefix='/sistema_de_aposentadoria')
    app.register_blueprint(sistema_de_relatorio_goiasprev_blueprint, url_prefix='/sistema_de_relatorio_goiasprev')
    

def configure_dotenv() -> dict:
    """
    Função para carregar as variáveis de ambiente em desenvolvimento e produção após instalação com pyinstaller e Innosetup.

    Returns:
        dict: Dicionário com as variáveis de ambiente.
    """

    # Carrega as variáveis de ambiente
    load_dotenv(override=True)

    # Verifica se o arquivo .env está presente e codifica o conteúdo para gerar o arquivo .key
    if os.path.isfile('.env'):
        encode('.env', '.key')

    # Verifica se a aplicação está rodando em produção e carrega as variáveis de ambiente
    else:
        decoded_content = decode('_internal/.key')
        env_file = StringIO(decoded_content)
        load_dotenv(stream=env_file)

    # Verifica se o arquivo .user está presente e carrega os dados do usuário
    if os.path.isfile('tmp/.user'):
        decoded_user = decode('tmp/.user')
        user_stream = StringIO(decoded_user)
        load_dotenv(stream=user_stream)


def configure_error_handlers(app) -> None:
    """
    Função para configurar os handlers de erro.

    Args:
        app (Flask): Aplicação Flask.
    """

    app.register_error_handler(404, error_404_page_not_found)
    app.register_error_handler(Exception, uncaught_exception)


def configure_logging():
    """
    Função para configurar o logging com limite de tamanho do log.
    """

    # Configura pasta temporária
    if not os.path.exists('tmp'):
        os.makedirs('tmp')

    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    ja_tem_file_handler = any(
        isinstance(handler, logging.handlers.RotatingFileHandler)
        for handler in logger.handlers
    )

    # Verifica se o logger já está configurado
    if not ja_tem_file_handler:
        
        # Configura o RotatingFileHandler para limitar o tamanho do log
        file_handler = logging.handlers.RotatingFileHandler('tmp/.log', encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logger.addHandler(file_handler)

    # Verifica se já existe um StreamHandler
    ja_tem_console_handler = any(
        isinstance(handler, logging.StreamHandler)
        and not isinstance(handler, logging.handlers.RotatingFileHandler)
        for handler in logger.handlers
    )
    
    if not ja_tem_console_handler:
        # Configura o StreamHandler para log no console
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logger.addHandler(console_handler)


def configure_socketio(app) -> None:
    """
    Função para inicializar o SocketIO.

    Args:
        app (Flask): Aplicação Flask.
    """
    
    socketio.init_app(app, async_mode="gevent", ping_interval=86400, ping_timeout=172800, cors_allowed_origins="*") # Ping a cada 24 horas, timeout de 48 horas

    return socketio


def configure_multiprocessing() -> None:
    """
    Função para configurar o multiprocessing no Windows.
    """

    # Configura o multiprocessing para Windows
    if multiprocessing.get_start_method() is None:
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
    configure_flask(app)
    configure_blueprints(app)
    configure_error_handlers(app)
    configure_logging()
    configure_socketio(app)
    configure_multiprocessing()
    initialize_models()
    configure_db(app)
    
    # Retorna a aplicação
    return app


# Janela do PDF no PyWebView: uma só, reaproveitada, e reaberta onde o usuário a deixou (pode ser outro monitor).
# A posição e o tamanho valem até fechar o Portal.
_janela_pdf = {"janela": None, "minimizada": False, "x": None, "y": None, "largura": 1000, "altura": 900}
_trava_janela_pdf = threading.Lock()


def _manter_sessao_nas_janelas_secundarias() -> None:
    """
    No modo privado (padrão), o PyWebView apaga todos os cookies quando cada janela fica pronta, e as janelas
    compartilham os cookies: abrir uma segunda janela deslogaria o Portal. Aqui só a janela principal apaga os
    cookies (na abertura do Portal) e as outras herdam a sessão. O modo privado continua: nada fica gravado ao fechar.

    Troca um método interno do pywebview 5.3.2 (EdgeChrome.on_webview_ready): revisar ao mudar a versão do pywebview.
    """

    from webview.platforms import edgechromium

    on_webview_ready_original = edgechromium.EdgeChrome.on_webview_ready

    def on_webview_ready(self, sender, args):
        if self.pywebview_window is webview.windows[0]:
            return on_webview_ready_original(self, sender, args)

        # Desliga o modo privado só enquanto a janela secundária fica pronta (roda na thread da interface)
        configuracoes = edgechromium._settings
        private_mode = configuracoes["private_mode"]
        configuracoes["private_mode"] = False
        try:
            return on_webview_ready_original(self, sender, args)
        finally:
            configuracoes["private_mode"] = private_mode

    edgechromium.EdgeChrome.on_webview_ready = on_webview_ready


def _guardar_posicao_janela_pdf(x, y) -> None:
    # Minimizada, o Windows leva a janela para -32000: essa posição não serve para reabrir
    if x > -30000 and y > -30000:
        _janela_pdf["x"], _janela_pdf["y"] = x, y


def _guardar_tamanho_janela_pdf(largura, altura) -> None:
    # Minimizada, a janela fica com o tamanho da barra de título: esse tamanho não serve para reabrir
    if largura >= 300 and altura >= 200:
        _janela_pdf["largura"], _janela_pdf["altura"] = largura, altura


def _marcar_janela_pdf_minimizada() -> None:
    _janela_pdf["minimizada"] = True


def _marcar_janela_pdf_visivel() -> None:
    _janela_pdf["minimizada"] = False


def _esquecer_janela_pdf() -> None:
    _janela_pdf["janela"] = None
    _janela_pdf["minimizada"] = False


def _fechar_janela_pdf() -> None:
    # Fecha o PDF junto com o Portal, senão o programa segue aberto até o PDF ser fechado
    janela = _janela_pdf["janela"]
    if janela is not None:
        janela.destroy()


def _abrir_janela_pdf(url: str) -> bool:
    """
    Mostra o PDF na janela do PDF. Se ela já estiver aberta, troca o documento e a traz para a frente;
    senão, cria a janela com a última posição e o último tamanho usados.
    """

    with _trava_janela_pdf:
        janela = _janela_pdf["janela"]
        if janela is not None:
            try:
                janela.load_url(url)
                if _janela_pdf["minimizada"]:
                    janela.restore()
                janela.show()
                return True
            except Exception:
                # Fechou no meio do caminho: abre outra
                logging.exception("Janela do PDF indisponível; abrindo outra.")
                _janela_pdf["janela"] = None

        janela = webview.create_window(
            "Visualização de Documento - Portal SGDP",
            url,
            width=_janela_pdf["largura"],
            height=_janela_pdf["altura"],
            x=_janela_pdf["x"],
            y=_janela_pdf["y"],
            text_select=True,
        )
        janela.events.moved += _guardar_posicao_janela_pdf
        janela.events.resized += _guardar_tamanho_janela_pdf
        janela.events.minimized += _marcar_janela_pdf_minimizada
        janela.events.restored += _marcar_janela_pdf_visivel
        janela.events.maximized += _marcar_janela_pdf_visivel
        janela.events.closed += _esquecer_janela_pdf
        _janela_pdf["janela"] = janela
        return True


class _ApiJanelas:
    """
    Funções do Python que o JavaScript do Portal chama por window.pywebview.api (só existe no PyWebView).
    """

    def __init__(self, endereco_base: str) -> None:
        self._endereco_base = endereco_base

    def abrir_janela_pdf(self, caminho: str) -> bool:
        """
        Abre um PDF do Portal numa janela própria, que pode ir para outro monitor.

        Args:
            caminho (str): Caminho da rota do PDF no Portal (ex.: /sistema_de_licenca_premio/ver_pdf_gevan/10).

        Returns:
            bool: True se a janela abriu.
        """

        # Só caminhos do próprio Portal: a janela usa a sessão do usuário
        if not isinstance(caminho, str) or not caminho.startswith("/"):
            return False

        return _abrir_janela_pdf(self._endereco_base + caminho)


def start_app(app):
    """
    Função para configurar o PyWebView.

    Args:
        app (Flask): Aplicação Flask.
    """
    
    # Abre a aplicação pelo navegador ao invés do PyWebView se a variável WEB estiver presente
    if not eval(os.getenv("HABILITAR_WEBVIEW")):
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
    logging.info(f"Iniciando aplicação em: http://127.0.0.1:{port}.")
    webview.settings['ALLOW_DOWNLOADS'] = True
    _manter_sessao_nas_janelas_secundarias()
    janela_principal = webview.create_window(
        'Portal SGDP', f'http://{addr}:{port}', maximized=True, text_select=True, confirm_close=False,
        js_api=_ApiJanelas(f'http://{addr}:{port}'),
    )
    janela_principal.events.closed += _fechar_janela_pdf
    webview.start(debug=eval(os.getenv('DEBUG')))


def initialize_models():
    """
    Função para inicializar os modelos do banco de dados.
    
    """
    from app.models.sistema_de_acessos.Acesso import Acesso
    from app.models.sistema_de_agendamentos.Agendamento import Agendamento
    from app.models.sistema_de_agendamentos.AgendamentoCoordenacaoRegional import AgendamentoCoordenacaoRegional
    from app.models.sistema_de_agendamentos.Indisponibilidade import Indisponibilidade
    from app.models.sistema_de_atualizacao_do_banco.Atualizacao import Atualizacao
    from app.models.base.Aula import Aula
    from app.models.base.Cargo import Cargo
    from app.models.base.CargoGrupo import CargoGrupo
    from app.models.base.Contato import Contato
    from app.models.base.ContatoCoordenacaoRegional import ContatoCoordenacaoRegional
    from app.models.base.CoordenacaoRegional import CoordenacaoRegional
    from app.models.base.Endereco import Endereco
    from app.models.base.Funcao import Funcao
    from app.models.base.Ferias import Ferias
    from app.models.base.FuncaoHistorico import FuncaoHistorico
    from app.models.base.ImagemCarrossel import ImagemCarrossel
    from app.models.base.Modulacao import Modulacao
    from app.models.base.Municipio import Municipio
    from app.models.base.Referencia import Referencia
    from app.models.base.ReferenciaModulacao import ReferenciaModulacao
    from app.models.base.Rubrica import Rubrica
    from app.models.base.RubricaGrupo import RubricaGrupo
    from app.models.base.RubricaVinculo import RubricaVinculo
    from app.models.base.Servidor import Servidor
    from app.models.base.Unidade import Unidade
    from app.models.base.UnidadeHistorico import UnidadeHistorico
    from app.models.base.Vinculo import Vinculo
    from app.models.base.CargoComissao import CargoComissao
    from app.models.base.Formacao import Formacao
    from app.models.base.Log import Log
    from app.models.sistema_de_aposentadoria.CargaHorariaReferencia import CargaHorariaReferencia
    from app.models.sistema_de_atualizacao_do_banco.SistemaAtualizacaoBancoLogVinculo import SistemaAtualizacaoBancoLogVinculo
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_acessos.Sistema import Sistema
    from app.models.sistema_de_acessos.NivelAcesso import NivelAcesso
    from app.models.sistema_de_acessos.PerfilAcesso import PerfilAcesso
    from app.models.sistema_de_acessos.Aviso import Aviso
    from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao
    from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
    from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
    from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
    from app.models.sistema_processo_seletivo_simplificado.ConvocacaoStatus import ConvocacaoStatus
    from app.models.sistema_processo_seletivo_simplificado.SolicitacaoStatus import SolicitacaoStatus
    from app.models.sistema_de_registro_de_admissao_tce.RegistroAdmissaoTCE import RegistroAdmissaoTCE
    from app.models.sistema_de_progressao_horizontal.ProgressaoHorizontal import ProgressaoHorizontal
    from app.models.sistema_de_gratificacao_formacao_avancada.ProcessoVinculo import ProcessoVinculo
    from app.models.sistema_de_gratificacao_formacao_avancada.Processo import Processo
    from app.models.sistema_de_dossie.Dossie import Dossie
    from app.models.sistema_de_dossie.DossieAuditoria import DossieAuditoria
    from app.models.sistema_de_cadastro_de_processos.CadastroProcesso import CadastroProcesso
    from app.models.sistema_de_cadastro_de_processos.AssuntoUnidade import AssuntoUnidade
    from app.models.sistema_de_declaracoes_da_suponto.DeclaracaoSUPONTO import DeclaracaoSUPONTO
    from app.models.sistema_de_declaracoes.LevantamentoPGE import LevantamentoPGE
    from app.models.sistema_de_ressarcimentos.DadosCessao import DadosCessao
    from app.models.sistema_de_ressarcimentos.CessaoVinculos import CessaoVinculos
    from app.models.sistema_de_ressarcimentos.RessarcimentoValores import RessarcimentoValores
    from app.models.sistema_de_ressarcimentos.Ressarcimento import Ressarcimento
    from app.models.sistema_de_ressarcimentos.VinculosExternos import VinculosExternos
    from app.models.sistema_processo_seletivo_simplificado.Regiao import Regiao
    from app.models.sistema_de_aposentadoria.Analista import Analista
    from app.models.sistema_de_aposentadoria.SalarioMinimo import SalarioMinimo
    from app.models.sistema_de_aposentadoria.EstruturaSalarial import EstruturaSalarial
    from app.models.base.Ocorrencia import Ocorrencia
    from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
    from app.models.sistema_de_ferias_coletivas.AnalisesFeriasColetivas import AnalisesFeriasColetivas
    from app.models.base.AutoLog import AutoLog
    from app.models.sistema_de_inclusao.Inclusao import Inclusao
    from app.models.sistema_de_inclusao.Vaga import Vaga
    from app.models.sistema_de_inclusao.QuantitativoCargo import QuantitativoCargo
    from app.models.sistema_de_inclusao.InstituicaoEnsino import InstituicaoEnsino
    from app.models.sistema_de_inclusao.Pais import Pais
    from app.models.sistema_de_inclusao.UF import UF
    from app.models.sistema_de_inclusao.Curso import Curso
    from app.models.painel_sgdp.AcessoDashboard import AcessoDashboard
    from app.models.sistema_de_gestao_de_riscos.Diferenciacao import Diferenciacao
    from app.models.sistema_de_gestao_de_riscos.DiferenciacaoEstabelecimento import DiferenciacaoEstabelecimento
    from app.models.sistema_de_gestao_de_riscos.Alocacao import Alocacao
    from app.models.sistema_de_fcs.AtualizacoesTabelas import AtualizacoesTabelas
    from app.models.sistema_de_fcs.OcorrenciasParaAtualizar import OcorrenciaParaAtualizar
    from app.models.sistema_de_fcs.sistema_de_fcs_geral import FCsGeral
    from app.models.sistema_de_fcs.sistema_de_fcs_servidores import FCsServidor
    from app.models.sistema_de_fcs.sistema_de_fcs_ramificado import FCsRamificadas
    from app.models.sistema_de_frequencia.DadosServidor import DadosServidor
    from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR
    from app.models.sistema_de_frequencia.ExpressaoCalculoDevolucao import ExpressaoCalculoDevolucao
    from app.models.sistema_de_frequencia.TipoOcorrenciaDevolucao import TipoOcorrenciaDevolucao
    from app.models.sistema_de_frequencia.AfastamentoSistemaFrequencia import AfastamentoSistemaFrequencia
    from app.models.sistema_de_frequencia.MaquinaDePonto import MaquinaDePonto
    from app.models.sistema_de_frequencia.TabelasDeHorarios import TabelaDeHorarios
    from app.models.sistema_de_fcs.sistema_de_fcs_unificado import FCsUnificado
    from app.models.sistema_de_fcs.Geral import Geral
    from app.models.sistema_de_fcs.Tipada import Tipada
    from app.models.sistema_de_fcs.Variavel import Variavel
    from app.models.sistema_de_fcs.Historico_FCs import Historico_FCs
    from app.models.base.ProcessosSEI import ProcessosSEI
    from app.models.sistema_de_fcs.Base import Base
    from app.models.sistema_de_fcs.Detalhes import Detalhes
    from app.models.sistema_de_licenca_premio.AfastamentosLp import AfastamentosLp
    from app.models.sistema_de_licenca_premio.RegistrosCalculoLp import RegistrosCalculoLp
    from app.models.sistema_de_licenca_premio.Quinquenios import Quinquenios
    from app.models.sistema_de_contratos.ControleVagaContrato import ControleVagaContrato
    from app.models.sistema_de_contratos.QuantitativoCargoContrato import QuantitativoCargoContrato
    from app.models.sistema_de_contratos.VagaContrato import VagaContrato
    from app.models.sistema_de_contratos.inclusao.Contrato import Contrato
    from app.models.sistema_de_contratos.inclusao.ContratoStatus import ContratoStatus
    from app.models.sistema_de_contratos.inclusao.AutomacaoLog import AutomacaoLog
    from app.models.sistema_de_contratos.inclusao.DadoPessoal import DadoPessoal
    from app.models.sistema_de_licenca_premio.RankingLp import RankingLP
    from app.models.sistema_de_licenca_premio.ProcessoLpStatus import ProcessoLpStatus
    from app.models.sistema_de_licenca_premio.ProcessoLP import ProcessoLP
    from app.models.sistema_de_progressao_horizontal.DetalhesProgressaoHorizontal import DetalhesProgressaoHorizontal
    from app.models.sistema_de_cadastro_de_processos.TemplateDocumento import TemplateDocumento
    from app.models.sistema_de_cadastro_de_processos.TabelaDocumento import TabelaDocumento
    from app.models.sistema_de_acessos.AcessoDetalhado import AcessoDetalhado
    from app.models.sistema_de_cadastro_de_processos.ProcessosGoiasprev import ProcessosGoiasprev
    from app.models.sistema_de_cadastro_de_processos.RegistroInteressados import RegistroInteressados
    from app.models.sistema_de_cadastro_de_processos.TabelaSuperintendente import TabelaSuperintendente
    from app.models.sistema_de_cadastro_de_processos.LogDocumentosSEI import LogDocumentosSEI
    from app.models.sistema_de_atestados.Auditoria import Auditoria
    from app.models.sistema_de_atestados.Justificativa import Justificativa
    from app.models.sistema_de_atestados.SolicitacaoAtestado import SolicitacaoAtestado
    from app.models.sistema_de_atestados.SolicitacaoVinculo import SolicitacaoVinculo
    from app.models.sistema_de_atestados.Encaminhamento import Encaminhamento
    from app.models.sistema_de_atestados.EncaminhamentoVinculo import EncaminhamentoVinculo
    from app.models.sistema_de_atestados.EncaminhamentoExcecao import EncaminhamentoExcecao
    from app.models.sistema_de_atestados.CadastroTerceirizado import CadastroTerceirizado
    from app.models.sistema_de_atestados.Devolucao import Devolucao
    from app.models.sistema_de_atestados.DevolucaoAtestado import DevolucaoAtestado
    from app.models.base.UsuarioSei import UsuarioSei
    from app.models.sistema_de_progressao_promove.Progressao import Progressao
    from app.models.sistema_de_progressao_promove.Acelerador import Acelerador
    from app.models.sistema_de_progressao_promove.Desempenho import Desempenho
    from app.models.sistema_de_progressao_promove.ProcessoPromove import ProcessoPromove
    from app.models.sistema_de_progressao_promove.MembroComissao import MembroComissao
    from app.models.sistema_de_cadastro_de_processos.ProcessosPGE import ProcessosPGE
    from app.models.sistema_de_acessos.SistemaDetalhado import SistemaCards
    from app.models.sistema_de_licenca_premio.LocksLP import LocksLP
    from app.models.sistema_de_ferias.SolicitacaoFerias import SolicitacaoFerias
    from app.models.sistema_de_progressao_horizontal.HistoricoProgressaoHorizontal import HistoricoProgressaoHorizontal
    from app.models.sistema_de_ferias.ProcessoFerias import ProcessoFerias
    from app.models.sistema_de_documentos_sei.HistoricoGeaads import HistoricoGeaads
    from app.models.sistema_de_documentos_sei.ParametroSistema import ParametroSistema
    from app.models.sistema_de_cadastro_de_processos.HistoricoFuncional import HistoricoFuncional
    from app.models.sistema_de_folha_de_pagamento.UnidadeComissionados import UnidadeComissionados
    from app.models.sistema_de_folha_de_pagamento.TipoCargoComissionados import TipoCargoComissionados
    from app.models.sistema_de_folha_de_pagamento.PostoComissionados import PostoComissionados
    from app.models.sistema_de_folha_de_pagamento.OcupacaoComissionados import OcupacaoComissionados
    from app.models.sistema_de_folha_de_pagamento.RemanejamentoComissionados import RemanejamentoComissionados
    from app.models.sistema_de_folha_de_pagamento.HistoricoComissionados import HistoricoComissionados
    from app.models.sistema_de_folha_de_pagamento.ComparativoVerificacaoComissionados import ComparativoVerificacaoComissionados
    from app.models.base.CodigoOcorrencia import CodigoOcorrencia
    from app.models.sistema_de_folha_de_pagamento.EsquemaVersaoFrequencia import EsquemaVersaoFrequencia
    from app.models.sistema_de_folha_de_pagamento.ExecucaoFrequencia import ExecucaoFrequencia
    from app.models.sistema_de_folha_de_pagamento.FotoFrequencia import FotoFrequencia
    from app.models.sistema_de_folha_de_pagamento.AlertaFrequencia import AlertaFrequencia
    from app.models.sistema_de_folha_de_pagamento.TriagemHistoricoFrequencia import TriagemHistoricoFrequencia
    from app.models.sistema_de_folha_de_pagamento.AuditoriaAcessoFrequencia import AuditoriaAcessoFrequencia
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.Simbolo import Simbolo
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.Componente import Componente
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.Valor import Valor
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.RubricaComponente import RubricaComponente
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.Escola import Escola
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.EscolaVaga import EscolaVaga
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.Lotacao import Lotacao
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.Quadro import Quadro
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.Movimentacao import Movimentacao
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.MovimentacaoItem import MovimentacaoItem
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.Historico import Historico
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.Concessao import Concessao
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.ConcessaoAto import ConcessaoAto
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.ConcessaoHistorico import ConcessaoHistorico
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.Substituicao import Substituicao
    from app.models.sistema_de_folha_de_pagamento.fc_gratiedus.RevisaoComparativo import RevisaoComparativo
    from app.models.sistema_de_relatorio_de_faltas.FaltasVinculo import FaltasVinculo
    from app.models.sistema_de_relatorio_de_faltas.HistoricoFaltas import HistoricoFaltas

    from app.models.sistema_de_licenca_premio.ProcessoLpHistorico import ProcessoLpHistorico
    from app.models.base.Turma import Turma
    from app.models.base.EscolaEstrutura import EscolaEstrutura
    from app.models.base.EscolaQuantitativo import EscolaQuantitativo
    from app.models.base.CHMatriz import CHMatriz
    from app.models.sistema_de_comparacao_modulacao_x_folha.AcessosCRE import AcessosCRE
    from app.models.base.AcertoEfetivo import AcertoEfetivo
    from app.models.base.AcertoTipos import AcertoTipos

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
    configure_flask(app)
    configure_blueprints(app)
    configure_error_handlers(app)
    configure_logging()
    configure_socketio(app)
    configure_multiprocessing()
    initialize_models()
    configure_db(app)

    # Inicia a aplicação
    start_app(app)