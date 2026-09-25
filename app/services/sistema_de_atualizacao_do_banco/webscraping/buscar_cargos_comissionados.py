"""
Extrai períodos de cargo em comissão do RHNet e grava rhnet_cargos_comissao.xlsx.

Fluxo diário:
  1. SGDP_CARGOS_COMISSOES — verifica períodos com data_fim nula (possível exoneração nova)
  2. SGDP_OCORRENCIAS — busca investiduras novas (ainda não cadastradas em comissões)
  3. RHNet via Selenium — detalhe de investiduras novas e exonerações dos vínculos
  4. Pandas — monta períodos pareados (investidura ↔ exoneração) → Excel
  5. updates/cargos_comissionados.py — upsert em SGDP_CARGOS_COMISSOES
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------

import json
import logging
import os
import sys
import threading
import time
import urllib.request
from collections import deque
from datetime import date, datetime

sys.path.append(os.path.join(os.path.dirname(__file__), "../../../.."))

import pandas as pd
from sqlalchemy import exists, not_
import websocket
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, UnexpectedAlertPresentException

from app.config.db import db
from app.utils.selenium_utils import (
    iniciar_chrome,
    switch_to_window,
    switch_to_frame,
    click,
    click_on_invisible_element,
    send_keys,
    clear,
    get_input,
    remove_implicit_wait_for,
)
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.rhnet_utils import acessar_rhnet
from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.models.base.CargoComissao import CargoComissao
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_CARGOS_COMISSAO


# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------

VINCULO_ID_TESTE = 16451
TAMANHO_LOTE_GRUPOS = 800

TIPO_INVESTIDURA = "Investidura em Cargo Público de Provimento em Comissão%"
TIPO_EXONERACAO = "Exoneração de Ofício%"
SUBSTRING_VINCULO_EFETIVO = "Vínculo Efetivo"
ORGAO_SEDUC = "309"

# Campos HTML (name=) lidos no popup de detalhe — só os usados no Excel/pareamento
CAMPOS_INVESTIDURA = [
    "orrhCodg",             # filtro SEDUC
    "txtSucessor",          # → cargo_id
    "txtCodigoUnAdmExerc",  # → unidade_mdl
    "dataExercicioDia",
    "dataExercicioMes",
    "dataExercicioAno",     # → data_inicio_detalhe
    "dataNomeacaoDia",
    "dataNomeacaoMes",
    "dataNomeacaoAno",      # → data_nomeacao_detalhe
]
CAMPOS_EXONERACAO = [
    "dataInicioDia",
    "dataInicioMes",
    "dataInicioAno",
]

COLUNAS_CARGOS_COMISSAO = [
    "vinculo_id",
    "cargo_id",
    "unidade_mdl",
    "vinculo_efetivo",
    "data_nomeacao",
    "data_inicio",
    "data_fim",
    "ocorrencia_inicio_id_rhnet",
    "ocorrencia_fim_id_rhnet",
]

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


# ---------------------------------------------------------------------------
# Banco SGDP — o que processar
# ---------------------------------------------------------------------------


def usar_leitura_suja() -> None:
    """
    Lê com READ UNCOMMITTED (leitura suja) para não pegar lock compartilhado.
    Essas consultas são só de preparação do scraping; ler sem lock evita que a
    query seja escolhida como vítima de deadlock quando há escrita concorrente.
    """
    db.session.connection(execution_options={"isolation_level": "READ UNCOMMITTED"})


def buscar_periodos_abertos(vinculo_id: int = None) -> list[dict]:
    """
    Busca períodos em SGDP_CARGOS_COMISSOES sem data_fim.
    Esses períodos precisam verificar se houve exoneração nova no RHNet.
    Os dados da investidura já estão no banco — não é necessário re-scrape da investidura.
    """
    q = (
        db.session.query(CargoComissao, Vinculo, Servidor)
        .join(Vinculo, Vinculo.id == CargoComissao.vinculo_id)
        .join(Servidor, Servidor.id == Vinculo.servidor_id)
        .filter(CargoComissao.data_fim.is_(None))
    )

    if vinculo_id is not None:
        q = q.filter(CargoComissao.vinculo_id == vinculo_id)

    rows = q.order_by(Servidor.cpf, Vinculo.vinculo).all()

    resultado = [
        {
            "vinculo_id": comissao.vinculo_id,
            "cargo_id": comissao.cargo_id,
            "unidade_mdl": comissao.unidade_mdl,
            "vinculo_efetivo": comissao.vinculo_efetivo,
            "data_nomeacao": comissao.data_nomeacao,
            "data_inicio": comissao.data_inicio,
            "ocorrencia_inicio_id_rhnet": comissao.ocorrencia_inicio_id_rhnet,
            "cpf": servidor.cpf,
            "vinculo": vinculo.vinculo,
        }
        for comissao, vinculo, servidor in rows
    ]

    logging.info("Períodos abertos em SGDP_CARGOS_COMISSOES: %s", len(resultado))
    return resultado


def buscar_todos_periodos_comissao(vinculo_id: int = None) -> list[dict]:
    """Todos os registros de SGDP_CARGOS_COMISSOES (abertos e fechados)."""
    q = (
        db.session.query(CargoComissao, Vinculo, Servidor)
        .join(Vinculo, Vinculo.id == CargoComissao.vinculo_id)
        .join(Servidor, Servidor.id == Vinculo.servidor_id)
    )

    if vinculo_id is not None:
        q = q.filter(CargoComissao.vinculo_id == vinculo_id)

    rows = q.order_by(Servidor.cpf, Vinculo.vinculo, CargoComissao.data_inicio).all()

    resultado = [
        {
            "vinculo_id": comissao.vinculo_id,
            "cargo_id": comissao.cargo_id,
            "unidade_mdl": comissao.unidade_mdl,
            "vinculo_efetivo": comissao.vinculo_efetivo,
            "data_nomeacao": comissao.data_nomeacao,
            "data_inicio": comissao.data_inicio,
            "data_fim": comissao.data_fim,
            "ocorrencia_inicio_id_rhnet": comissao.ocorrencia_inicio_id_rhnet,
            "ocorrencia_fim_id_rhnet": comissao.ocorrencia_fim_id_rhnet,
            "cpf": servidor.cpf,
            "vinculo": vinculo.vinculo,
        }
        for comissao, vinculo, servidor in rows
    ]

    logging.info("Total de períodos em SGDP_CARGOS_COMISSOES: %s", len(resultado))
    return resultado


def buscar_investiduras_novas(vinculo_id: int = None) -> list[dict]:
    """
    Busca investiduras em SGDP_OCORRENCIAS que ainda não estão em SGDP_CARGOS_COMISSOES.
    Essas investiduras precisam de scrape completo no RHNet.
    """
    ja_cadastrada = exists().where(
        CargoComissao.ocorrencia_inicio_id_rhnet == Ocorrencia.id
    )

    q = (
        Ocorrencia.query
        .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)
        .join(Servidor, Servidor.id == Vinculo.servidor_id)
        .filter(
            Vinculo.data_fim.is_(None),
            Ocorrencia.data_de_invalidacao.is_(None),
            Ocorrencia.tipo_de_ocorrencia.like(TIPO_INVESTIDURA),
            not_(ja_cadastrada),
        )
    )

    if vinculo_id is not None:
        q = q.filter(Vinculo.id == vinculo_id)

    rows = q.order_by(Servidor.cpf, Vinculo.vinculo, Ocorrencia.data_da_transacao.asc()).all()

    resultado = [
        {
            "categoria": "investidura",
            "ocorrencia_id": ocorrencia.id,
            "identificador": str(ocorrencia.identificador),
            "tipo_de_ocorrencia": ocorrencia.tipo_de_ocorrencia,
            "data_da_transacao": ocorrencia.data_da_transacao,
            "data_de_inicio": ocorrencia.data_de_inicio,
            "vinculo_id": ocorrencia.vinculo.id,
            "vinculo": ocorrencia.vinculo.vinculo,
            "cpf": ocorrencia.vinculo.servidor.cpf,
        }
        for ocorrencia in rows
    ]

    logging.info("Investiduras novas em SGDP_OCORRENCIAS: %s", len(resultado))
    return resultado


def buscar_exoneracoes_para_vinculos(vinculo_ids: set[int]) -> list[dict]:
    """
    Busca exonerações pendentes: só as que ainda não fecharam período em
    SGDP_CARGOS_COMISSOES (ocorrencia_fim_id_rhnet ainda não vinculada).
  """
    if not vinculo_ids:
        return []

    ja_vinculada = exists().where(
        CargoComissao.ocorrencia_fim_id_rhnet == Ocorrencia.id
    )

    rows = (
        Ocorrencia.query
        .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)
        .join(Servidor, Servidor.id == Vinculo.servidor_id)
        .filter(
            Vinculo.id.in_(vinculo_ids),
            Vinculo.data_fim.is_(None),
            Ocorrencia.data_de_invalidacao.is_(None),
            Ocorrencia.tipo_de_ocorrencia.like(TIPO_EXONERACAO),
            not_(ja_vinculada),
        )
        .order_by(Servidor.cpf, Vinculo.vinculo, Ocorrencia.data_da_transacao.asc())
        .all()
    )

    resultado = [
        {
            "categoria": "exoneracao",
            "ocorrencia_id": ocorrencia.id,
            "identificador": str(ocorrencia.identificador),
            "tipo_de_ocorrencia": ocorrencia.tipo_de_ocorrencia,
            "data_da_transacao": ocorrencia.data_da_transacao,
            "data_de_inicio": ocorrencia.data_de_inicio,
            "vinculo_id": ocorrencia.vinculo.id,
            "vinculo": ocorrencia.vinculo.vinculo,
            "cpf": ocorrencia.vinculo.servidor.cpf,
        }
        for ocorrencia in rows
    ]

    logging.info(
        "Exonerações pendentes para %s vínculo(s): %s ocorrências",
        len(vinculo_ids),
        len(resultado),
    )
    return resultado


def montar_fila(vinculo_id: int = None) -> dict:
    """
    Monta a fila do dia com duas fontes:
      - periodos_abertos: vêm do banco, sem scrape de investidura
      - investiduras_novas: exigem scrape completo no RHNet
      - exoneracoes: pendentes (ainda não vinculadas em SGDP_CARGOS_COMISSOES)
    """
    periodos_abertos = buscar_periodos_abertos(vinculo_id)
    investiduras_novas = buscar_investiduras_novas(vinculo_id)

    vinculo_ids = {item["vinculo_id"] for item in periodos_abertos + investiduras_novas}
    exoneracoes = buscar_exoneracoes_para_vinculos(vinculo_ids)

    logging.info(
        "Fila do dia: periodos_abertos=%s investiduras_novas=%s exonerações=%s",
        len(periodos_abertos),
        len(investiduras_novas),
        len(exoneracoes),
    )
    return {
        "periodos_abertos": periodos_abertos,
        "investiduras_novas": investiduras_novas,
        "exoneracoes": exoneracoes,
    }


# ---------------------------------------------------------------------------
# Selenium — alerta do RHNet (fora da sessão que pode travar)
# ---------------------------------------------------------------------------

_aceitador_alertas: "AceitadorAlertasRhnet | None" = None


def _eh_alerta_diploma_legal(texto: str | None) -> bool:
    return bool(texto) and "Diploma legal" in texto


def _logar_alerta(texto: str) -> None:
    if _eh_alerta_diploma_legal(texto):
        logging.warning("Alerta Diploma legal: %s", texto)
        return
    logging.info("Alerta RHNet: %s", texto)


class AceitadorAlertasRhnet:
    """
    Aceita window.alert pelo DevTools, em outra conexão.
    O comando Selenium que estiver preso no modal volta a responder.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._id_lock = threading.Lock()
        self._textos: deque[str] = deque()
        self._eco_pendente: str | None = None
        self._eco_ate = 0.0
        self._ultimo_texto: str | None = None
        self._ultimo_registro = 0.0
        self._id = 0
        self._id_alvos: int | None = None
        self._sessoes: set[str] = set()
        self._conectado = threading.Event()
        self._app = None
        self._thread: threading.Thread | None = None

    def iniciar(self, driver) -> None:
        """
        Observa as abas por /json/list e escuta o alerta em cada uma.
        Não usa Target.setAutoAttach: isso deixava o popup do Detalhar em about:blank.
        """
        self._endereco = driver.capabilities["goog:chromeOptions"]["debuggerAddress"]
        self._parar_evento = threading.Event()
        self._apps: list = []
        self._vistos: set[str] = set()
        self._thread = threading.Thread(
            target=self._vigiar_paginas,
            name="aceitador-alertas-rhnet",
            daemon=True,
        )
        self._thread.start()
        if not self._conectado.wait(5):
            raise TimeoutError(f"DevTools não conectou em {self._endereco}")
        logging.info("Aceitador de alertas RHNet conectado em %s", self._endereco)

    def parar(self) -> None:
        if getattr(self, "_parar_evento", None) is not None:
            self._parar_evento.set()
        for app in getattr(self, "_apps", []):
            try:
                app.close()
            except Exception:
                logging.warning("Falha ao fechar o aceitador de alertas", exc_info=True)
        if self._thread is not None:
            self._thread.join(timeout=3)

    def registrar(self, texto: str) -> None:
        """Guarda o texto. Ignora eco do Selenium e o mesmo diálogo vindo de dois alvos."""
        agora = time.monotonic()
        with self._lock:
            if self._eco_pendente == texto and agora < self._eco_ate:
                self._eco_pendente = None
                return
            if texto == self._ultimo_texto and agora - self._ultimo_registro < 0.5:
                return
            self._textos.append(texto)
            self._ultimo_texto = texto
            self._ultimo_registro = agora
        _logar_alerta(texto)

    def consumir_texto(self) -> str | None:
        with self._lock:
            if not self._textos:
                return None
            return self._textos.popleft()

    def devolver_texto(self, texto: str) -> None:
        with self._lock:
            self._textos.appendleft(texto)

    def marcar_visto(self, texto: str) -> None:
        """O Selenium já leu este diálogo; o evento CDP seguinte é eco."""
        with self._lock:
            try:
                self._textos.remove(texto)
            except ValueError:
                self._eco_pendente = texto
                self._eco_ate = time.monotonic() + 0.5

    def _vigiar_paginas(self) -> None:
        while not self._parar_evento.is_set():
            try:
                self._conectar_paginas_novas()
            except Exception:
                logging.exception("Falha ao listar abas do Chrome")
            self._parar_evento.wait(0.2)

    def _conectar_paginas_novas(self) -> None:
        with urllib.request.urlopen(f"http://{self._endereco}/json/list", timeout=2) as resp:
            alvos = json.load(resp)
        if not self._conectado.is_set():
            self._conectado.set()
        for alvo in alvos:
            if alvo.get("type") != "page":
                continue
            ident = alvo.get("id")
            ws_url = alvo.get("webSocketDebuggerUrl")
            if not ident or ident in self._vistos or not ws_url:
                continue
            self._vistos.add(ident)
            app = websocket.WebSocketApp(
                ws_url,
                on_open=self._ao_abrir_pagina,
                on_message=self._ao_receber,
                on_error=self._ao_errar,
            )
            self._apps.append(app)
            threading.Thread(
                target=app.run_forever,
                kwargs={"suppress_origin": True},
                daemon=True,
            ).start()

    def _ao_abrir_pagina(self, ws) -> None:
        self._enviar(ws, "Page.enable")

    def _ao_receber(self, ws, mensagem: str) -> None:
        try:
            self._tratar(ws, json.loads(mensagem))
        except Exception:
            logging.exception("Falha ao tratar evento do DevTools")

    def _ao_errar(self, ws, erro) -> None:
        if self._conectado.is_set():
            logging.warning("Aceitador de alertas: %s", erro)

    def _tratar(self, ws, msg: dict) -> None:
        if msg.get("method") == "Page.javascriptDialogOpening":
            self._aceitar_dialogo(ws, msg)

    def _aceitar_dialogo(self, ws, msg: dict) -> None:
        texto = str((msg.get("params") or {}).get("message") or "")
        self.registrar(texto)
        self._enviar(
            ws,
            "Page.handleJavaScriptDialog",
            {"accept": True},
            session_id=msg.get("sessionId"),
        )

    def _enviar(self, ws, method: str, params: dict | None = None, session_id: str | None = None) -> int:
        with self._id_lock:
            self._id += 1
            msg_id = self._id
        payload = {"id": msg_id, "method": method}
        if params:
            payload["params"] = params
        if session_id:
            payload["sessionId"] = session_id
        ws.send(json.dumps(payload))
        return msg_id


def _consumir_alerta_do_buffer() -> str | None:
    if _aceitador_alertas is None:
        return None
    return _aceitador_alertas.consumir_texto()


def _devolver_alerta_no_buffer(texto: str) -> None:
    if _aceitador_alertas is not None:
        _aceitador_alertas.devolver_texto(texto)


def _marcar_alerta_visto(texto: str) -> None:
    if _aceitador_alertas is not None:
        _aceitador_alertas.marcar_visto(texto)


# ---------------------------------------------------------------------------
# Selenium — navegação no RHNet
# ---------------------------------------------------------------------------


def abrir_consulta_ocorrencias(driver) -> None:
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))


def preencher_cpf(driver, cpf: str) -> None:
    """Preenche o CPF; usa fallback JS quando o campo estiver readonly."""
    abrir_consulta_ocorrencias(driver)
    preenchido = send_keys(driver, (By.NAME, "CPF"), cpf, exception=False)
    if not preenchido:
        driver.execute_script(
            """
            var el = document.querySelector('[name="CPF"]');
            if (el) {
                el.removeAttribute('readonly');
                el.value = arguments[0];
                el.dispatchEvent(new Event('input', { bubbles: true }));
                el.dispatchEvent(new Event('change', { bubbles: true }));
            }
            """,
            cpf,
        )


def selecionar_vinculo_e_consultar(driver, cpf: str, vinculo: str) -> None:
    """Seleciona o vínculo no <select> e clica Consultar."""
    select_element = WebDriverWait(driver, 30).until(
        EC.presence_of_element_located((By.NAME, "codVinculo"))
    )

    if select_element.is_enabled():
        sucesso = driver.execute_script(
            f"""
            try {{
                var select = arguments[0];
                var option = select.querySelector('option[value="{vinculo}"]');
                if (option) {{
                    select.value = "{vinculo}";
                    ['change', 'input', 'click'].forEach(function(tipo) {{
                        select.dispatchEvent(new Event(tipo, {{ bubbles: true }}));
                    }});
                    return true;
                }}
                return false;
            }} catch (e) {{
                return false;
            }}
            """,
            select_element,
        )
        if not sucesso:
            raise Exception(f"Vínculo {vinculo} não encontrado para CPF {cpf}")

    click(driver, (By.NAME, "Consultar"))


def filtrar_grid_por_identificador(driver, identificador: str) -> None:
    id_str = str(identificador).strip()
    send_keys(driver, (By.NAME, "filtroGridRh"), id_str)
    xpath_radio = f"//input[@name='selRegistro' and @value='{id_str}']"

    def _esperar_radio():
        WebDriverWait(driver, 5, poll_frequency=0.2).until(
            EC.presence_of_element_located((By.XPATH, xpath_radio))
        )

    remove_implicit_wait_for(driver, _esperar_radio)


def limpar_filtro_grid(driver) -> None:
    clear(driver, (By.NAME, "filtroGridRh"), exception=False)


def selecionar_linha_na_grid(driver, identificador: str) -> None:
    """Clica no radio da linha correspondente na grid."""
    id_str = str(identificador).strip()
    xpath_radio = f"//input[@name='selRegistro' and @value='{id_str}']"
    xpath_alternativo = f"//tr[td[2][contains(text(), '{id_str}')]]/td[1]/input"

    elementos = (
        driver.find_elements(By.XPATH, xpath_radio)
        or driver.find_elements(By.XPATH, xpath_alternativo)
    )

    if not elementos:
        raise NoSuchElementException(f"Ocorrência {id_str} não encontrada na grid")

    driver.execute_script("arguments[0].click();", elementos[0])


def clicar_detalhar(driver, identificador: str) -> None:
    """
    Clique nativo (não via JS): o onclick do botão chama window.open() para abrir
    o popup de detalhe, e o Chrome só permite popup quando o clique vem de um
    gesto real do usuário. Um clique disparado via execute_script é sintético —
    o onclick roda normalmente, mas o window.open() é bloqueado sem aviso.

    O botão é localizado pelo onclick (verificaFase), não por posição no DOM: a
    página tem um número variável de campos ocultos <input name="listaToco">
    antes dele (varia por servidor), então um XPath posicional como
    "input[4]" às vezes cai num campo oculto em vez do botão.
    """
    locator = (By.XPATH, "//input[@name='Consultar' and contains(@onclick, 'verificaFase')]")

    def _esperar_clicavel():
        WebDriverWait(driver, 10, poll_frequency=0.1).until(
            EC.element_to_be_clickable(locator)
        )

    remove_implicit_wait_for(driver, _esperar_clicavel)
    click(driver, locator)


def aguardar_popup_de_detalhe(driver, timeout: float = 10) -> bool:
    """
    Espera o popup do Detalhar abrir (2ª janela). Sem essa espera, o código pode
    seguir usando a mesma janela da grid — e nunca achar os campos do formulário.
    """
    def _esperar():
        WebDriverWait(driver, timeout, poll_frequency=0.1).until(
            lambda d: len(d.window_handles) > 1
        )
        return True

    try:
        return remove_implicit_wait_for(driver, _esperar)
    except Exception:
        return False


def aguardar_popup_ou_tratar_alerta(driver, timeout: float = 10) -> tuple[str, str | None]:
    """
    Após clicar Detalhar, espera o popup.
    Diploma legal não encerra a espera: o aceitador fecha o diálogo e o loop segue.
    Outro alerta retorna status alerta. Sem popup no prazo, status timeout.
    """
    def _esperar() -> tuple[str, str | None]:
        deadline = time.perf_counter() + timeout
        while time.perf_counter() < deadline:
            texto = detectar_e_aceitar_alerta(driver)
            if texto and not _eh_alerta_diploma_legal(texto):
                return "alerta", texto
            try:
                if len(driver.window_handles) > 1:
                    return "popup", None
            except UnexpectedAlertPresentException:
                texto = detectar_e_aceitar_alerta(driver) or ""
                if not texto or _eh_alerta_diploma_legal(texto):
                    continue
                return "alerta", texto
            time.sleep(0.2)
        return "timeout", None

    try:
        return remove_implicit_wait_for(driver, _esperar)
    except Exception:
        return "timeout", None


def _ler_alerta_aberto(driver) -> str | None:
    try:
        alerta = driver.switch_to.alert
        texto = alerta.text
        alerta.accept()
        return texto
    except Exception:
        return None


def detectar_e_aceitar_alerta(driver) -> str | None:
    """
    Devolve o texto de um alerta do buffer ou ainda aberto no Chrome.
    O buffer cobre o caso em que o aceitador CDP já fechou o diálogo.
    """
    texto_buffer = _consumir_alerta_do_buffer()
    texto_vivo = _ler_alerta_aberto(driver)
    if texto_vivo and texto_vivo != texto_buffer:
        _marcar_alerta_visto(texto_vivo)
    if texto_vivo and texto_buffer and texto_vivo != texto_buffer:
        _devolver_alerta_no_buffer(texto_buffer)
        _logar_alerta(texto_vivo)
        return texto_vivo
    if texto_vivo and not texto_buffer:
        _logar_alerta(texto_vivo)
        return texto_vivo
    return texto_buffer


def aceitar_alertas(driver, limite: int = 10) -> None:
    for _ in range(limite):
        if not detectar_e_aceitar_alerta(driver):
            break


def fechar_detalhe_e_voltar(driver, janela_lista: str) -> None:
    """Fecha o popup de detalhe e restaura o frame da lista de ocorrências."""
    if len(driver.window_handles) > 1:
        popup = next((h for h in driver.window_handles if h != janela_lista), None)
        if popup:
            driver.switch_to.window(popup)
            aceitar_alertas(driver)
            try:
                driver.execute_script(
                    "if (document.Navegacao && document.Navegacao.ok) { document.Navegacao.ok.click(); }"
                )
            except Exception:
                pass
            try:
                WebDriverWait(driver, 2).until(lambda d: len(d.window_handles) == 1)
            except Exception:
                pass

        # Se o popup ainda estiver aberto, força o fechamento
        for handle in [h for h in driver.window_handles if h != janela_lista]:
            try:
                driver.switch_to.window(handle)
                driver.execute_script("window.close();")
            except Exception:
                pass

    driver.switch_to.window(janela_lista)
    aceitar_alertas(driver)
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))
    limpar_filtro_grid(driver)


# ---------------------------------------------------------------------------
# Selenium — extração de dados
# ---------------------------------------------------------------------------


def montar_data_de_campos(dia: str, mes: str, ano: str) -> str | None:
    if dia and mes and ano:
        return f"{dia.zfill(2)}/{mes.zfill(2)}/{ano}"
    return None


def aguardar_formulario(driver, campos: list[str], timeout: int = 10) -> tuple[bool, str | None]:
    """
    Espera qualquer campo do formulário.
    Diploma legal não interrompe: o diálogo é fechado e a espera continua.
    """
    seletor = ", ".join(f'[name="{c}"]' for c in campos)

    def _esperar() -> tuple[bool, str | None]:
        deadline = time.perf_counter() + timeout
        while time.perf_counter() < deadline:
            texto = detectar_e_aceitar_alerta(driver)
            if texto and not _eh_alerta_diploma_legal(texto):
                return False, texto
            try:
                if driver.find_elements(By.CSS_SELECTOR, seletor):
                    return True, None
            except UnexpectedAlertPresentException:
                texto = detectar_e_aceitar_alerta(driver) or ""
                if not texto or _eh_alerta_diploma_legal(texto):
                    continue
                return False, texto
            time.sleep(0.2)
        return False, None

    return remove_implicit_wait_for(driver, _esperar)


def ler_campos_do_formulario(driver, campos: list[str]) -> dict:
    """Lê campos input pelo name= sem travar em campos ausentes."""
    dados = {}
    for campo in campos:
        valor = remove_implicit_wait_for(
            driver, get_input, driver, (By.NAME, campo),
            retries=1, exception=False, verbose=False,
        )
        if valor:
            dados[campo] = valor
    return dados


def ler_valor_do_select(driver, name: str) -> str:
    try:
        elementos = driver.find_elements(By.NAME, name)
        if not elementos:
            return ""
        return str(Select(elementos[0]).first_selected_option.get_attribute("value") or "").strip()
    except Exception:
        return ""


def abrir_detalhe_na_grid(driver, identificador: str) -> tuple[str, str | None]:
    """
    Filtra a grid pelo identificador, seleciona a linha e clica Detalhar — o mesmo
    caminho que um usuário faria manualmente para investidura ou exoneração.
    Retorna (status, texto_alerta): popup | alerta | timeout.
    """
    filtrar_grid_por_identificador(driver, identificador)
    selecionar_linha_na_grid(driver, identificador)
    try:
        clicar_detalhar(driver, identificador)
    except UnexpectedAlertPresentException:
        texto = detectar_e_aceitar_alerta(driver) or ""
        if not _eh_alerta_diploma_legal(texto):
            return "alerta", texto or None
    return aguardar_popup_ou_tratar_alerta(driver)


def extrair_dados_investidura(driver, identificador: str, janela_lista: str) -> dict:
    """
    Abre o detalhe da investidura na grid do RHNet.
    Retorna status=ok, orgao_invalido ou erro.
    """
    id_str = str(identificador).strip()
    resultado = {"status": "erro", "detalhes": None, "erro": None}

    try:
        status_abertura, texto_alerta = abrir_detalhe_na_grid(driver, id_str)

        if status_abertura == "alerta":
            resultado["erro"] = f"Alerta RHNet ao abrir detalhe: {texto_alerta or 'desconhecido'}"
            return resultado

        if status_abertura != "popup":
            resultado["erro"] = "Popup de detalhe não abriu"
            return resultado

        switch_to_window(driver, -1)
        aceitar_alertas(driver)
        form_ok, texto_alerta = aguardar_formulario(driver, CAMPOS_INVESTIDURA)
        if not form_ok:
            resultado["erro"] = (
                f"Alerta RHNet ao carregar detalhe: {texto_alerta or 'formulário indisponível'}"
            )
            return resultado

        campos = ler_campos_do_formulario(driver, CAMPOS_INVESTIDURA)
        campos["data_inicio_detalhe"] = montar_data_de_campos(
            campos.get("dataExercicioDia", ""),
            campos.get("dataExercicioMes", ""),
            campos.get("dataExercicioAno", ""),
        )
        campos["data_nomeacao_detalhe"] = montar_data_de_campos(
            campos.get("dataNomeacaoDia", ""),
            campos.get("dataNomeacaoMes", ""),
            campos.get("dataNomeacaoAno", ""),
        )
        resultado["detalhes"] = campos

        orgao = campos.get("orrhCodg", "")
        if orgao and orgao != ORGAO_SEDUC:
            resultado["status"] = "orgao_invalido"
        else:
            resultado["status"] = "ok"

    except Exception as e:
        resultado["erro"] = str(e)
        logging.exception("Erro ao extrair investidura %s", id_str)

    finally:
        try:
            fechar_detalhe_e_voltar(driver, janela_lista)
        except Exception as e:
            logging.warning("Erro ao fechar detalhe da investidura %s: %s", id_str, e)

    return resultado


def extrair_dados_exoneracao(driver, identificador: str, janela_lista: str) -> dict:
    """
    Abre o detalhe da exoneração na grid do RHNet — mesmo caminho da investidura
    (Consulta Ocorrências → filtro → Detalhar), sem atalhos de URL.
    Retorna status=ok ou erro.
    """
    id_str = str(identificador).strip()
    resultado = {"status": "erro", "detalhes": None, "erro": None}

    try:
        status_abertura, texto_alerta = abrir_detalhe_na_grid(driver, id_str)

        if status_abertura == "alerta":
            resultado["erro"] = f"Alerta RHNet ao abrir detalhe: {texto_alerta or 'desconhecido'}"
            return resultado

        if status_abertura != "popup":
            resultado["erro"] = "Popup de detalhe não abriu"
            return resultado

        switch_to_window(driver, -1)
        aceitar_alertas(driver)
        form_ok, texto_alerta = aguardar_formulario(driver, CAMPOS_EXONERACAO)
        if not form_ok:
            resultado["erro"] = (
                f"Alerta RHNet ao carregar detalhe: {texto_alerta or 'formulário indisponível'}"
            )
            return resultado

        campos = ler_campos_do_formulario(driver, CAMPOS_EXONERACAO)
        campos["vinculo_vaga_value"] = ler_valor_do_select(driver, "vinculo")
        campos["data_fim_detalhe"] = montar_data_de_campos(
            campos.get("dataInicioDia", ""),
            campos.get("dataInicioMes", ""),
            campos.get("dataInicioAno", ""),
        )
        resultado["detalhes"] = campos
        resultado["status"] = "ok"

    except Exception as e:
        resultado["erro"] = str(e)
        logging.exception("Erro ao extrair exoneração %s", id_str)

    finally:
        try:
            fechar_detalhe_e_voltar(driver, janela_lista)
        except Exception as e:
            logging.warning("Erro ao fechar detalhe da exoneração %s: %s", id_str, e)

    return resultado


# ---------------------------------------------------------------------------
# Scraping em lote
# ---------------------------------------------------------------------------


def agrupar_por_servidor(ocorrencias: list[dict]) -> list[dict]:
    """Agrupa ocorrências por (cpf, vinculo) para uma única sessão por servidor no RHNet."""
    grupos: dict[tuple, dict] = {}
    for ocorrencia in ocorrencias:
        chave = (ocorrencia["cpf"], str(ocorrencia["vinculo"]))
        if chave not in grupos:
            grupos[chave] = {
                "cpf": ocorrencia["cpf"],
                "vinculo": str(ocorrencia["vinculo"]),
                "ocorrencias": [],
            }
        grupos[chave]["ocorrencias"].append(ocorrencia)
    return list(grupos.values())


def processar_ocorrencias_servidor(driver, grupo: dict) -> list[dict]:
    """
    Abre a Consulta Ocorrências uma vez para o servidor e extrai o detalhe de
    cada ocorrência do grupo (investidura ou exoneração), como um usuário faria.
    """
    cpf = grupo["cpf"]
    vinculo = grupo["vinculo"]
    resultados = []

    preencher_cpf(driver, cpf)
    click(driver, (By.NAME, "Consultar"))

    alerta = detectar_e_aceitar_alerta(driver)
    if alerta and not _eh_alerta_diploma_legal(alerta):
        logging.warning("Servidor cpf=%s vinculo=%s ignorado: %s", cpf, vinculo, alerta)
        return []

    selecionar_vinculo_e_consultar(driver, cpf, vinculo)

    janela_lista = driver.current_window_handle

    for ocorrencia in grupo["ocorrencias"]:
        identificador = ocorrencia["identificador"]
        categoria = ocorrencia["categoria"]

        try:
            if categoria == "investidura":
                detalhe = extrair_dados_investidura(driver, identificador, janela_lista)
            else:
                detalhe = extrair_dados_exoneracao(driver, identificador, janela_lista)
        except UnexpectedAlertPresentException as e:
            texto = detectar_e_aceitar_alerta(driver) or getattr(e, "alert_text", str(e))
            if texto and "Diploma legal" in texto:
                logging.warning(
                    "Alerta Diploma legal na ocorrência %s (cpf=%s vinculo=%s): %s",
                    identificador, cpf, vinculo, texto,
                )
            try:
                fechar_detalhe_e_voltar(driver, janela_lista)
            except Exception:
                logging.warning(
                    "Falha ao restaurar grid após alerta na ocorrência %s", identificador
                )
            detalhe = {
                "status": "erro",
                "detalhes": None,
                "erro": f"Alerta RHNet: {texto or 'desconhecido'}",
            }

        resultados.append({**ocorrencia, **detalhe})

    return resultados


def scrape_lote(investiduras: list[dict], exoneracoes: list[dict]) -> list[dict]:
    """
    Abre o Chrome, faz login no RHNet e processa a fila do dia.
    Investiduras e exonerações do mesmo servidor são processadas na mesma sessão
    de Consulta Ocorrências, na ordem em que aparecem na grid.
    """
    resultados = []
    grupos = agrupar_por_servidor(investiduras + exoneracoes)
    t0_lote = time.perf_counter()

    logging.info(
        "Scrape RHNet: investiduras=%s exonerações=%s grupos=%s",
        len(investiduras),
        len(exoneracoes),
        len(grupos),
    )

    # Mantém implicit_wait=3 (padrão): login Expresso/RHNet e navegação geral
    # dependem dele. Esperas explícitas (WebDriverWait) desligam o implicit wait
    # via remove_implicit_wait_for para não poluir o polling.
    driver = iniciar_chrome()
    aceitador = AceitadorAlertasRhnet()
    global _aceitador_alertas
    _aceitador_alertas = aceitador

    try:
        try:
            aceitador.iniciar(driver)
        except Exception:
            logging.exception("Aceitador de alertas não conectou; o scrape segue sem ele")

        realizar_login_with_credentials(
            driver,
            os.getenv("usuario_ExpressoGoiasPrev"),
            os.getenv("senha_ExpressoGoiasPrev"),
        )
        acessar_rhnet(driver)

        for i, grupo in enumerate(grupos, start=1):
            logging.info(
                "Grupo %s/%s — cpf=%s vinculo=%s ocorrências=%s",
                i, len(grupos), grupo["cpf"], grupo["vinculo"], len(grupo["ocorrencias"]),
            )
            try:
                resultados.extend(processar_ocorrencias_servidor(driver, grupo))
            except UnexpectedAlertPresentException as e:
                detectar_e_aceitar_alerta(driver)
                logging.warning(
                    "Grupo cpf=%s vinculo=%s ignorado (alerta RHNet): %s",
                    grupo["cpf"], grupo["vinculo"], getattr(e, "alert_text", str(e)),
                )
            except Exception:
                logging.exception(
                    "Erro no grupo cpf=%s vinculo=%s", grupo["cpf"], grupo["vinculo"]
                )

    finally:
        _aceitador_alertas = None
        aceitador.parar()
        driver.quit()

    logging.info(
        "Scrape RHNet concluído: %s resultados em %.1fs",
        len(resultados),
        time.perf_counter() - t0_lote,
    )
    return resultados


# ---------------------------------------------------------------------------
# Geração do Excel
# ---------------------------------------------------------------------------


def parse_data_br(valor) -> date | None:
    """Converte date, datetime ou string dd/mm/yyyy para date; inválido → None."""
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    if isinstance(valor, date) and not isinstance(valor, datetime):
        return valor
    if isinstance(valor, datetime):
        return valor.date()
    try:
        return datetime.strptime(str(valor).strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def parse_int_safe(valor) -> int | None:
    if valor is None or valor == "" or (isinstance(valor, float) and pd.isna(valor)):
        return None
    try:
        return int(str(valor).strip().split(".")[0])
    except (ValueError, TypeError):
        return None


def eh_efetivo(tipo_de_ocorrencia: str | None) -> bool:
    """True quando a investidura está vinculada a vínculo efetivo."""
    if not tipo_de_ocorrencia:
        return False
    return SUBSTRING_VINCULO_EFETIVO in tipo_de_ocorrencia


def cargo_id_da_exoneracao(detalhes: dict) -> int | None:
    """2º segmento do value do select vínculo (ex.: 239788,1395,1719 → 1395)."""
    if not detalhes:
        return None
    valor = detalhes.get("vinculo_vaga_value", "")
    partes = [p.strip() for p in str(valor).split(",") if p.strip()]
    if len(partes) < 2:
        return None
    return parse_int_safe(partes[1])


def data_referencia_exoneracao(row: dict) -> date | None:
    """Data fim da exoneração: prioriza data do banco (detalhe RHNet pode repetir datas atuais)."""
    detalhes = row.get("detalhes") or {}
    return (
        parse_data_br(row.get("data_de_inicio"))
        or parse_data_br(row.get("data_da_transacao"))
        or parse_data_br(detalhes.get("data_fim_detalhe"))
    )


def montar_df_de_periodos_abertos(periodos_abertos: list[dict]) -> pd.DataFrame:
    """
    Converte períodos abertos do banco diretamente para DataFrame de investiduras.
    Não passa pelo scrape porque os dados já estão em SGDP_CARGOS_COMISSOES.
    """
    colunas = [
        "vinculo_id", "cargo_id", "unidade_mdl", "vinculo_efetivo",
        "data_nomeacao", "data_inicio", "ocorrencia_inicio_id_rhnet",
    ]

    if not periodos_abertos:
        return pd.DataFrame(columns=colunas)

    df = pd.DataFrame([{col: p[col] for col in colunas} for p in periodos_abertos])
    df["vinculo_efetivo"] = df["vinculo_efetivo"].astype("boolean")

    logging.info("Investiduras de períodos abertos: %s", len(df))
    return df


def montar_df_completo_do_banco(periodos: list[dict]) -> pd.DataFrame:
    """Converte todos os registros do banco para DataFrame com COLUNAS_CARGOS_COMISSAO."""
    if not periodos:
        return pd.DataFrame(columns=COLUNAS_CARGOS_COMISSAO)

    df = pd.DataFrame([{col: p[col] for col in COLUNAS_CARGOS_COMISSAO} for p in periodos])
    df["vinculo_efetivo"] = df["vinculo_efetivo"].astype("boolean")

    for col in ("cargo_id", "unidade_mdl", "ocorrencia_inicio_id_rhnet", "ocorrencia_fim_id_rhnet"):
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    df = df.sort_values(
        ["vinculo_id", "data_inicio", "ocorrencia_inicio_id_rhnet"],
        na_position="last",
    ).reset_index(drop=True)

    logging.info("Snapshot do banco: %s períodos", len(df))
    return df


def montar_df_de_scrape(resultados_scrape: list[dict]) -> pd.DataFrame:
    """
    Converte resultados de scrape de investiduras novas para DataFrame.
    Inclui apenas linhas com status=ok.
    """
    colunas = [
        "vinculo_id", "cargo_id", "unidade_mdl", "vinculo_efetivo",
        "data_nomeacao", "data_inicio", "ocorrencia_inicio_id_rhnet",
    ]

    linhas = []
    for row in resultados_scrape:
        if row.get("categoria") != "investidura" or row.get("status") != "ok":
            continue
        detalhes = row.get("detalhes") or {}
        linhas.append({
            "vinculo_id": row["vinculo_id"],
            "cargo_id": parse_int_safe(detalhes.get("txtSucessor")),
            "unidade_mdl": parse_int_safe(detalhes.get("txtCodigoUnAdmExerc")),
            "vinculo_efetivo": eh_efetivo(row.get("tipo_de_ocorrencia")),
            "data_nomeacao": parse_data_br(detalhes.get("data_nomeacao_detalhe")),
            "data_inicio": (
                parse_data_br(detalhes.get("data_inicio_detalhe"))
                or parse_data_br(row.get("data_de_inicio"))
            ),
            "ocorrencia_inicio_id_rhnet": row["ocorrencia_id"],
        })

    if not linhas:
        return pd.DataFrame(columns=colunas)

    df = pd.DataFrame(linhas)
    df["vinculo_efetivo"] = df["vinculo_efetivo"].astype("boolean")

    # Deduplicação: mesmo (vinculo_id, cargo_id, data_inicio) → mantém a de maior ocorrencia_inicio_id_rhnet
    df = df.sort_values("ocorrencia_inicio_id_rhnet", ascending=False)
    df = df.drop_duplicates(subset=["vinculo_id", "cargo_id", "data_inicio"], keep="first")
    duplicatas = len(linhas) - len(df)
    if duplicatas:
        logging.warning("Removidas %s investidura(s) duplicada(s) do scrape", duplicatas)

    df = df.sort_values(
        ["vinculo_id", "cargo_id", "data_inicio", "ocorrencia_inicio_id_rhnet"],
        na_position="last",
    )
    logging.info("Investiduras scrapeadas com sucesso: %s", len(df))
    return df.reset_index(drop=True)


def montar_df_investiduras(df_abertos: pd.DataFrame, df_novas: pd.DataFrame) -> pd.DataFrame:
    """Combina investiduras do banco (períodos abertos) e do scrape (investiduras novas)."""
    df = pd.concat([df_abertos, df_novas]).reset_index(drop=True)

    if df.empty:
        return df

    df = df.sort_values(
        ["vinculo_id", "cargo_id", "data_inicio", "ocorrencia_inicio_id_rhnet"],
        na_position="last",
    ).reset_index(drop=True)

    logging.info(
        "Investiduras combinadas: %s | vínculos=%s",
        len(df),
        df["vinculo_id"].nunique(),
    )
    return df


def montar_df_exoneracoes(resultados_scrape: list[dict]) -> pd.DataFrame:
    """Converte exonerações com status=ok do scrape para DataFrame."""
    linhas = []
    for row in resultados_scrape:
        if row.get("categoria") != "exoneracao" or row.get("status") != "ok":
            continue
        detalhes = row.get("detalhes") or {}
        cargo_id = cargo_id_da_exoneracao(detalhes)
        if cargo_id is None:
            logging.warning(
                "Exoneração sem cargo_id: ocorrencia=%s vinculo_vaga_value=%s",
                row.get("ocorrencia_id"),
                detalhes.get("vinculo_vaga_value"),
            )
            continue
        linhas.append({
            "vinculo_id": row["vinculo_id"],
            "cargo_id": cargo_id,
            "data_fim": data_referencia_exoneracao(row),
            "ocorrencia_fim_id_rhnet": row["ocorrencia_id"],
            "vinculo_vaga_value": detalhes.get("vinculo_vaga_value"),
        })

    if not linhas:
        return pd.DataFrame(
            columns=["vinculo_id", "cargo_id", "data_fim", "ocorrencia_fim_id_rhnet", "vinculo_vaga_value", "usada"]
        )

    df = pd.DataFrame(linhas)
    df = df.sort_values(
        ["vinculo_id", "cargo_id", "data_fim", "ocorrencia_fim_id_rhnet"],
        na_position="last",
    )
    df["usada"] = False

    logging.info("Exonerações: %s | vínculos=%s", len(df), df["vinculo_id"].nunique())
    return df.reset_index(drop=True)


def parear_investiduras_exoneracoes(
    df_inv: pd.DataFrame, df_exo: pd.DataFrame
) -> pd.DataFrame:
    """
    Para cada investidura, busca exoneração do mesmo (vinculo_id, cargo_id) com data_fim
    entre data_inicio e a próxima investidura no mesmo cargo. Cada exoneração só pode
    ser usada uma vez (coluna usada).
    """
    if df_inv.empty:
        return pd.DataFrame(columns=COLUNAS_CARGOS_COMISSAO)

    df_inv = df_inv.sort_values(
        ["vinculo_id", "cargo_id", "data_inicio", "ocorrencia_inicio_id_rhnet"],
        na_position="last",
    ).copy()

    # Janela superior: data da próxima investidura do mesmo (vinculo_id, cargo_id)
    df_inv["proximo_data_inicio"] = (
        df_inv.groupby(["vinculo_id", "cargo_id"], dropna=False)["data_inicio"].shift(-1)
    )
    df_inv["proximo_ocorrencia_id"] = (
        df_inv.groupby(["vinculo_id", "cargo_id"], dropna=False)["ocorrencia_inicio_id_rhnet"].shift(-1)
    )

    df_inv["data_fim"] = None
    df_inv["ocorrencia_fim_id_rhnet"] = None

    df_exo = df_exo.copy()
    if "usada" not in df_exo.columns:
        df_exo["usada"] = False

    for idx in df_inv.index:
        vinculo_id = df_inv.at[idx, "vinculo_id"]
        cargo_id = df_inv.at[idx, "cargo_id"]
        data_inicio = df_inv.at[idx, "data_inicio"]
        proximo_ocorrencia_id = df_inv.at[idx, "proximo_ocorrencia_id"]

        if cargo_id is None or (isinstance(cargo_id, float) and pd.isna(cargo_id)):
            continue

        if df_exo.empty:
            continue

        mask = (
            (~df_exo["usada"])
            & (df_exo["vinculo_id"] == vinculo_id)
            & (df_exo["cargo_id"] == cargo_id)
        )

        if data_inicio is not None and not (isinstance(data_inicio, float) and pd.isna(data_inicio)):
            mask &= df_exo["data_fim"].isna() | (df_exo["data_fim"] >= data_inicio)

        if proximo_ocorrencia_id is not None and not (isinstance(proximo_ocorrencia_id, float) and pd.isna(proximo_ocorrencia_id)):
            mask &= df_exo["ocorrencia_fim_id_rhnet"] < proximo_ocorrencia_id

        candidatos = df_exo[mask]

        if candidatos.empty:
            exo_restantes = df_exo[
                (~df_exo["usada"])
                & (df_exo["vinculo_id"] == vinculo_id)
                & (df_exo["cargo_id"] == cargo_id)
            ]
            if not exo_restantes.empty:
                logging.warning(
                    "Investidura sem par mas há exoneração disponível: inv=%s cargo_id=%s exos=%s",
                    df_inv.at[idx, "ocorrencia_inicio_id_rhnet"],
                    cargo_id,
                    exo_restantes["ocorrencia_fim_id_rhnet"].tolist(),
                )
            continue

        # Entre candidatos válidos, prefere a exoneração mais antiga (fecha o período mais cedo)
        melhor = candidatos.sort_values(
            ["data_fim", "ocorrencia_fim_id_rhnet"], na_position="last"
        ).iloc[0]

        df_inv.at[idx, "data_fim"] = melhor["data_fim"]
        df_inv.at[idx, "ocorrencia_fim_id_rhnet"] = melhor["ocorrencia_fim_id_rhnet"]
        df_exo.loc[melhor.name, "usada"] = True

    df = df_inv.sort_values(
        ["vinculo_id", "data_inicio", "ocorrencia_inicio_id_rhnet"],
        na_position="last",
    )
    for col in ("cargo_id", "unidade_mdl", "ocorrencia_inicio_id_rhnet", "ocorrencia_fim_id_rhnet"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    return df[COLUNAS_CARGOS_COMISSAO].reset_index(drop=True)


def mesclar_banco_com_delta(df_banco: pd.DataFrame, df_delta: pd.DataFrame) -> pd.DataFrame:
    """
    Parte do snapshot completo do banco e aplica o delta do scrape do dia.
    Chave de atualização: ocorrencia_inicio_id_rhnet (mesma do upsert).
    Linhas novas do delta são acrescentadas; linhas existentes são substituídas.
    """
    if df_delta.empty:
        return df_banco

    if df_banco.empty:
        return df_delta[COLUNAS_CARGOS_COMISSAO].reset_index(drop=True)

    df_resultado = df_banco.copy()
    chaves_existentes = set(
        df_resultado["ocorrencia_inicio_id_rhnet"].dropna().astype(int).tolist()
    )

    linhas_novas = []
    for _, row in df_delta.iterrows():
        chave = row.get("ocorrencia_inicio_id_rhnet")
        if chave is None or (isinstance(chave, float) and pd.isna(chave)):
            linhas_novas.append(row)
            continue

        chave_int = int(chave)
        if chave_int in chaves_existentes:
            mask = df_resultado["ocorrencia_inicio_id_rhnet"] == chave_int
            for col in COLUNAS_CARGOS_COMISSAO:
                df_resultado.loc[mask, col] = row[col]
        else:
            linhas_novas.append(row)
            chaves_existentes.add(chave_int)

    if linhas_novas:
        df_novas = pd.DataFrame(linhas_novas)
        df_resultado = pd.concat([df_resultado, df_novas], ignore_index=True)

    df_resultado = df_resultado.sort_values(
        ["vinculo_id", "data_inicio", "ocorrencia_inicio_id_rhnet"],
        na_position="last",
    ).reset_index(drop=True)

    logging.info(
        "Excel mesclado: %s do banco + %s do delta = %s total",
        len(df_banco),
        len(df_delta),
        len(df_resultado),
    )
    return df_resultado[COLUNAS_CARGOS_COMISSAO].reset_index(drop=True)


def salvar_excel(df_periodos: pd.DataFrame) -> None:
    """Grava PATH_CARGOS_COMISSAO; o arquivo deve estar fechado."""
    if df_periodos.empty:
        logging.warning("Nenhum período para salvar em %s", PATH_CARGOS_COMISSAO)
        return

    os.makedirs(os.path.dirname(PATH_CARGOS_COMISSAO), exist_ok=True)
    try:
        df_saida = df_periodos[COLUNAS_CARGOS_COMISSAO].copy()
        df_saida["vinculo_efetivo"] = df_saida["vinculo_efetivo"].astype("boolean")
        df_saida.to_excel(PATH_CARGOS_COMISSAO, index=False)
    except PermissionError as e:
        msg = (
            f"Não foi possível gravar '{PATH_CARGOS_COMISSAO}': o arquivo está em uso. "
            "Feche o arquivo e execute novamente."
        )
        logging.error(msg)
        raise PermissionError(msg) from e

    logging.info("Salvo %s períodos em %s", len(df_periodos), PATH_CARGOS_COMISSAO)


# ---------------------------------------------------------------------------
# Entrada principal
# ---------------------------------------------------------------------------


def buscar_cargos_comissionados() -> dict:
    from app.config.config import create_context

    app = create_context()

    with app.app_context():
        usar_leitura_suja()
        todos_periodos = buscar_todos_periodos_comissao()
        df_banco_completo = montar_df_completo_do_banco(todos_periodos)

        fila = montar_fila()
        # fila = montar_fila(VINCULO_ID_TESTE)  # Para testar com um único vínculo

        nada_para_processar = not fila["periodos_abertos"] and not fila["investiduras_novas"]
        if nada_para_processar:
            logging.info("Nenhuma alteração no RHNet; gravando snapshot do banco.")
            salvar_excel(df_banco_completo)
            return {
                "message": "Nenhuma alteração no RHNet.",
                "periodos_abertos": len(fila["periodos_abertos"]),
                "investiduras_novas": 0,
                "exoneracoes": 0,
                "periodos_gerados": len(df_banco_completo),
            }

        # Períodos abertos: os dados da investidura já estão no banco — sem scrape de investidura
        df_abertos = montar_df_de_periodos_abertos(fila["periodos_abertos"])

        # Investiduras novas + exonerações pendentes: scrape no RHNet
        tem_scrape = fila["investiduras_novas"] or fila["exoneracoes"]
        resultados_scrape = (
            scrape_lote(fila["investiduras_novas"], fila["exoneracoes"])
            if tem_scrape
            else []
        )

        # Delta do dia: pareamento só do que foi processado no scrape
        df_inv = montar_df_investiduras(df_abertos, montar_df_de_scrape(resultados_scrape))
        df_exo = montar_df_exoneracoes(resultados_scrape)
        df_delta = parear_investiduras_exoneracoes(df_inv, df_exo)

        # Excel = snapshot completo do banco + alterações do scrape
        df_excel = mesclar_banco_com_delta(df_banco_completo, df_delta)
        salvar_excel(df_excel)

        logging.info(
            "Concluído: periodos_abertos=%s investiduras_novas=%s exonerações=%s periodos_gerados=%s",
            len(fila["periodos_abertos"]),
            len(fila["investiduras_novas"]),
            len(fila["exoneracoes"]),
            len(df_excel),
        )

        return {
            "message": "Concluído.",
            "periodos_abertos": len(fila["periodos_abertos"]),
            "investiduras_novas": len(fila["investiduras_novas"]),
            "exoneracoes": len(fila["exoneracoes"]),
            "periodos_gerados": len(df_excel),
        }


if __name__ == "__main__":
    resultado = buscar_cargos_comissionados()
    print(resultado)
