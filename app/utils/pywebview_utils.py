# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import threading

# Imports de terceiros
import webview

# Imports locais

# =================================================================================================================================================================
# Constantes e estado
# =================================================================================================================================================================

# Janela do PDF no PyWebView: uma só, reaproveitada, e reaberta onde o usuário a deixou (pode ser outro monitor).
# A posição e o tamanho valem até fechar o Portal.
_janela_pdf = {"janela": None, "minimizada": False, "x": None, "y": None, "largura": 1000, "altura": 900}
_trava_janela_pdf = threading.Lock()

# As janelas secundárias são preparadas uma vez só, na primeira janela de PDF aberta
_janelas_secundarias_preparadas = False

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================


def _manter_sessao_nas_janelas_secundarias() -> None:
    """
    No modo privado (padrão), o PyWebView apaga todos os cookies quando cada janela fica pronta, e as janelas
    compartilham os cookies: abrir uma segunda janela deslogaria o Portal. Aqui só a janela principal apaga os
    cookies e as outras herdam a sessão. O modo privado continua: nada fica gravado ao fechar.

    Roda na primeira janela de PDF, quando a janela principal já ficou pronta: a troca só vale para as janelas novas.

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


def _preparar_janelas_secundarias() -> None:
    """
    Mantém a sessão nas janelas novas e faz o PDF fechar junto com a janela principal.
    Chamada com a trava da janela do PDF, antes de criar a primeira janela secundária.
    """

    global _janelas_secundarias_preparadas

    if _janelas_secundarias_preparadas:
        return

    _manter_sessao_nas_janelas_secundarias()
    webview.windows[0].events.closed += _fechar_janela_pdf
    _janelas_secundarias_preparadas = True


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


# =================================================================================================================================================================
# Funções principais
# =================================================================================================================================================================


def abrir_janela_pdf(url: str) -> bool:
    """
    Mostra um PDF do Portal numa janela própria do PyWebView, que pode ir para outro monitor. Se ela já estiver
    aberta, troca o documento e a traz para a frente; senão, cria a janela com a última posição e o último tamanho usados.

    Chamada pelas rotas do Flask: o pywebview aceita criar janelas fora da thread principal depois do webview.start.

    Args:
        url (str): Endereço completo da rota do PDF no Portal (ex.: http://127.0.0.1:5000/sistema_de_licenca_premio/ver_pdf_gevan/10).

    Returns:
        bool: True se a janela abriu; False fora do Portal instalado (no navegador não existe janela do PyWebView).
    """

    # No navegador (dev, sem HABILITAR_WEBVIEW) não há janela principal do PyWebView
    if not webview.windows:
        return False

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

        _preparar_janelas_secundarias()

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
