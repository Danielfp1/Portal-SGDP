# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import re
import uuid
import logging
import datetime
import traceback

# Imports de terceiros
from flask import session
from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

# Imports locais
from ....config.socketio import socketio
from ....utils.exceptions import ErroRealizarLoginSei
from ....utils.selenium_utils import iniciar_chrome, switch_to_frame
from ....utils.sei_utils import realizar_login, trocar_unidade, buscar_processo, abrir_arvore
from ..calcular_progressao.calcular_progressao_page import read_progressao_recente, read_servidor_nivel_salarial
from ..inserir_progressao_manual.inserir_progressao_manual_service import salvar_progressao_realizada_manual
from .extracao_documentos_service import NIVEIS, TIPOS_MAPEADOS, DOCUMENTOS_PRIORITARIOS, LISTAS_ATUACOES_UNICAS, identificar_documento, ler_documento, extrair_data_assinatura, extrair_dados_documentos_service

# =================================================================================================================================================================
# Constantes
# =================================================================================================================================================================

UNIDADE_SEI = "SEDUC/CSEF-23850"

STATUS_IMPORTACAO = ("AGUARDANDO ANÁLISE - COMISSÃO", "AGUARDANDO ASSINATURAS - COMISSÃO", "AGUARDANDO PORTARIA")
STATUS_PADRAO = "AGUARDANDO PORTARIA"
STATUS_ENCERRADOS = ("CONCLUIDO", "INDEFERIDA")

# Listas de itens da tela de inserção manual -> formulário (variável do template) que as contém
LISTAS_FORMULARIOS = {
    "aperfeicoamentos": "aperfeicoamentos",
    "titulacoes": "titulacoes",
    "cargo_em_comissao": "mensais_geral",
    "fcs_grats": "mensais_geral",
    "funcao_designada": "mensais_geral",
    "prioritarias": "mensais_geral",
    "conselhos_comites": "mensais_geral",
    "publicacoes_issn": "atuacoes_unicas",
    "publicacoes_isbn": "atuacoes_unicas",
    "publicacoes_eventos": "atuacoes_unicas",
    "publicacoes_patente_cultivar": "atuacoes_unicas",
    "estagio_pos_doutoral": "atuacoes_unicas",
}

# Rótulos dos botões de adicionar item na revisão
ROTULOS_LISTAS = {
    "aperfeicoamentos": "Aperfeiçoamento",
    "titulacoes": "Titulação",
    "cargo_em_comissao": "Cargo em comissão",
    "fcs_grats": "FC/GRAT",
    "funcao_designada": "Função designada",
    "prioritarias": "Atuação prioritária",
    "conselhos_comites": "Conselho/Comitê",
    "publicacoes_issn": "Pub. ISSN",
    "publicacoes_isbn": "Pub. ISBN",
    "publicacoes_eventos": "Pub. em eventos",
    "publicacoes_patente_cultivar": "Patente/Cultivar",
    "estagio_pos_doutoral": "Pós-doutoral",
}

# Mensais - Geral: chave da lista no formulário -> chave da lista no dados_documento
LISTAS_MENSAIS_GERAL = {
    "cargo_em_comissao": "cargos_em_comissao",
    "fcs_grats": "fcs_grats",
    "funcao_designada": "funcoes_designada",
    "prioritarias": "atuacoes",
    "conselhos_comites": "atuacoes",
}

# Aceleradores extraídos que a tela de inserção manual consegue gravar ("Mensais - Contratos" não tem formulário nela)
TIPOS_FORMULARIO = tuple(tipo for tipo in TIPOS_MAPEADOS if tipo != "Mensais - Contratos")

TEMPO_EXPIRACAO = datetime.timedelta(hours=4)

# Importações em andamento: token -> {"processo", "usuario_id", "criado_em", "documentos", "resultado", "avisos"}
# O HTML dos documentos fica só em memória (contém dados pessoais) e é descartado ao concluir ou expirar a importação.
IMPORTACOES = {}

# =================================================================================================================================================================
# Funções auxiliares - SEI
# =================================================================================================================================================================

def emitir_progresso(mensagem: str) -> None:
    """
    Envia uma mensagem de progresso da leitura dos documentos para a tela.
    """
    socketio.emit("importacao_promove_progresso", {"mensagem": mensagem})


def src_visualizacao(driver) -> str:
    """
    Retorna o src do iframe ifrVisualizacao (o driver deve estar no frame ifrConteudoVisualizacao).
    """
    return driver.find_element(By.ID, "ifrVisualizacao").get_attribute("src") or ""


def src_atual(driver) -> str:
    """
    Retorna o src atual do ifrVisualizacao a partir do frame da árvore, voltando para ela em seguida.
    """
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.ID, "ifrConteudoVisualizacao"))
    try:
        return src_visualizacao(driver)
    except NoSuchElementException:
        return ""
    finally:
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.ID, "ifrArvore"))


def capturar_html_documento(driver, id_documento: str, src_anterior: str, timeout: int = 30) -> str:
    """
    Aguarda o documento clicado na árvore carregar no ifrVisualizacao e retorna o HTML dele.
    Ao final, volta o foco para o frame da árvore (ifrArvore).
    """
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.ID, "ifrConteudoVisualizacao"))

    # Garante que o iframe já mostra o documento clicado, e não o anterior
    espera = WebDriverWait(driver, timeout, ignored_exceptions=(NoSuchElementException, StaleElementReferenceException))
    if id_documento:
        espera.until(lambda d: f"id_documento={id_documento}" in src_visualizacao(d))
    else:
        espera.until(lambda d: src_visualizacao(d) and src_visualizacao(d) != src_anterior)

    switch_to_frame(driver, (By.ID, "ifrVisualizacao"))
    WebDriverWait(driver, timeout).until(lambda d: d.execute_script("return document.readyState") == "complete")
    html = driver.page_source

    driver.switch_to.default_content()
    switch_to_frame(driver, (By.ID, "ifrArvore"))
    return html

# =================================================================================================================================================================
# Funções auxiliares - Cache das importações
# =================================================================================================================================================================

def limpar_importacoes_expiradas() -> None:
    """
    Remove do cache as importações iniciadas há mais tempo que TEMPO_EXPIRACAO.
    """
    agora = datetime.datetime.now()
    for token in [t for t, i in IMPORTACOES.items() if agora - i["criado_em"] > TEMPO_EXPIRACAO]:
        IMPORTACOES.pop(token, None)


def buscar_importacao_service(token: str) -> dict | None:
    """
    Retorna a importação em andamento do token, se ela existir e pertencer ao usuário logado.
    """
    limpar_importacoes_expiradas()
    importacao = IMPORTACOES.get(token or "")
    if importacao is None or importacao["usuario_id"] != session.get("usuario", {}).get("id"):
        return None
    return importacao


def descartar_importacao_service(token: str) -> None:
    """
    Remove a importação do cache.
    """
    IMPORTACOES.pop(token or "", None)

# =================================================================================================================================================================
# Funções auxiliares - Formulários
# =================================================================================================================================================================

def converter_item_formulario(item: dict) -> dict:
    """
    Converte um item extraído para os tipos dos campos do formulário: datas "AAAA-MM-DD" viram date
    e validações "True"/"False" viram booleanos.
    """
    convertido = {}
    for chave, valor in item.items():
        if chave.startswith("dt_") and isinstance(valor, str):
            try:
                valor = datetime.datetime.strptime(valor, "%Y-%m-%d").date() if valor else None
            except ValueError:
                valor = None
        elif chave.startswith("validacao_"):
            valor = valor in (True, "True")
        convertido[chave] = valor
    return convertido


def montar_dados_formularios(resultado: dict, processo: str) -> dict:
    """
    Monta os dados iniciais dos formulários da tela de inserção manual a partir do resultado da extração.
    Retorna {variável do template: dados do formulário}.
    """
    servidor = dict(resultado["dados_pessoais"].get("servidor", {}))
    chefia = dict(resultado["dados_pessoais"].get("chefia", {}))
    servidor["vinculo_servidor"] = re.sub(r"\D", "", servidor.get("vinculo_servidor", ""))
    servidor["aposentadoria_especial"] = servidor.get("aposentadoria_especial") == "Possui direito"
    servidor.pop("vinculo_efetivo", None)

    dados = {
        "servidor": servidor,
        "chefia": chefia,
        "aperfeicoamentos": {"aperfeicoamentos": []},
        "titulacoes": {"titulacoes": []},
        "mensais_geral": {lista: [] for lista in LISTAS_MENSAIS_GERAL},
        "atuacoes_unicas": {lista: [] for lista in LISTAS_ATUACOES_UNICAS},
        "efetivo_exercicio": {"processo": int(processo)},
    }

    for acelerador in resultado["aceleradores"]:
        dados_documento = acelerador["dados_documento"]
        match acelerador["tipo"]:
            case "Aperfeiçoamento" if dados_documento:
                dados["aperfeicoamentos"]["aperfeicoamentos"] = [converter_item_formulario(i) for i in dados_documento["aperfeicoamentos"]["aperfeicoamentos"]]
            case "Titulação Acadêmica" if dados_documento:
                dados["titulacoes"]["titulacoes"] = [converter_item_formulario(i) for i in dados_documento["titulacoes_academicas"]["titulacoes"]]
            case "Mensais - Geral":
                for lista, chave_documento in LISTAS_MENSAIS_GERAL.items():
                    if lista in dados_documento:
                        dados["mensais_geral"][lista] = [converter_item_formulario(i) for i in dados_documento[lista][chave_documento]]
            case "Atuações Únicas":
                for lista, chave_documento in LISTAS_ATUACOES_UNICAS.items():
                    if lista in dados_documento:
                        dados["atuacoes_unicas"][lista] = [converter_item_formulario(i) for i in dados_documento[lista][chave_documento]]

    return dados


def dados_aceleradores_importados(resultado: dict) -> dict:
    """
    Retorna os eventos e as datas de assinatura dos documentos de cada acelerador importado, no formato
    aceito por salvar_progressao_realizada_manual (parâmetro dados_aceleradores).
    """
    chaves = ("evento_servidor", "evento_chefia", "evento_comissao", "assinatura_servidor", "assinatura_chefia", "assinatura_comissao")
    return {a["tipo"]: {chave: a[chave] for chave in chaves} for a in resultado["aceleradores"]}

# =================================================================================================================================================================
# Funções auxiliares - Duplicidade
# =================================================================================================================================================================

def verificar_duplicidade_service(vinculo: str, nivel_atual: str) -> str | None:
    """
    Verifica se já existe uma solicitação de progressão do vínculo para o mesmo nível atual que ainda não foi
    encerrada (CONCLUIDO ou INDEFERIDA). Retorna a mensagem de bloqueio, ou None se a importação pode seguir.
    """
    if not str(vinculo or "").isdigit():
        return "Vínculo do servidor não informado ou inválido; não foi possível verificar se a solicitação já existe."
    if nivel_atual not in NIVEIS[:-1]:
        return f"Nível atual '{nivel_atual}' inválido ou já no último nível."

    proximo_nivel = NIVEIS[NIVEIS.index(nivel_atual) + 1]
    response = read_progressao_recente(vinculo=int(vinculo), nivel_atual=nivel_atual, proximo_nivel=proximo_nivel, ultima_concluida=False)
    if response.get("status") != "success":
        return "Não foi possível verificar se já existe uma solicitação de progressão para o nível."

    data = response.get("data")
    registros = data if isinstance(data, list) else [data] if data else []
    em_aberto = [r for r in registros if not (isinstance(r, dict) and str(r.get("status", "")).upper() in STATUS_ENCERRADOS)]
    if em_aberto:
        return f"Já existe uma solicitação de progressão do nível {nivel_atual} para {proximo_nivel} que não foi concluída nem indeferida para esse servidor."
    return None

# =================================================================================================================================================================
# Services
# =================================================================================================================================================================

def ler_documentos_sei_service(processo: str) -> dict:
    """
    Entra no SEI com as credenciais do usuário, abre o processo na unidade da CSEF e lê o HTML de todos os documentos
    "PROMOVE - ..." da árvore, guardando-os em memória para o usuário escolher quais importar.
    O progresso é enviado para a tela pelo evento "importacao_promove_progresso".
    """
    processo = re.sub(r"\D", "", processo or "")
    if not processo:
        return {"status": "error", "message": "Informe o número do processo."}

    documentos = []
    try:
        emitir_progresso("Iniciando o navegador...")
        with iniciar_chrome(headless=True) as driver:
            # No modo headless o "--start-maximized" não tem efeito; define o tamanho de uma tela Full HD
            driver.set_window_size(1920, 1080)

            emitir_progresso("Realizando login no SEI...")
            realizar_login(driver)

            emitir_progresso(f"Acessando a unidade {UNIDADE_SEI}...")
            try:
                trocar_unidade(driver, UNIDADE_SEI)
            except Exception:
                logging.error("Erro ao trocar de unidade no SEI: " + traceback.format_exc())
                return {"status": "error", "message": f"Não foi possível acessar a unidade {UNIDADE_SEI} no SEI. Verifique se você tem acesso a ela."}

            emitir_progresso(f"Buscando o processo {processo}...")
            try:
                buscar_processo(driver, processo)
            except Exception:
                logging.error("Erro ao buscar o processo no SEI: " + traceback.format_exc())
                return {"status": "error", "message": f"Não foi possível abrir o processo {processo} no SEI."}

            abrir_arvore(driver) # Abre as pastas da árvore e deixa o foco no ifrArvore
            driver.execute_script("document.body.style.zoom='50%'")

            # Lista os documentos PROMOVE da árvore antes de clicar (o clique pode recarregar os elementos)
            nos = []
            for elemento in driver.find_elements(By.CLASS_NAME, "infraArvoreNo"):
                achado = re.match(r"^(PROMOVE - .+?)\s*(\d{8,9})$", elemento.text.strip())
                if achado:
                    # O nó da árvore tem id "span<id_documento>"; usado para clicar e saber quando o documento carregou
                    id_elemento = elemento.get_attribute("id") or ""
                    nos.append((achado.group(1).strip(), achado.group(2), id_elemento, re.sub(r"\D", "", id_elemento)))

            if not nos:
                return {"status": "error", "message": f"Nenhum documento PROMOVE encontrado no processo {processo}."}

            for indice, (nome, evento, id_elemento, id_documento) in enumerate(nos, start=1):
                emitir_progresso(f"Lendo documento {indice} de {len(nos)}: {nome} ({evento})...")
                tipo, papel = identificar_documento(nome)
                documento = {"nome": nome, "evento": evento, "id_documento": id_documento, "tipo": tipo, "papel": papel, "html": "", "dt_assinatura": ""}

                # Documentos não reconhecidos são listados, mas não precisam ser abertos
                if tipo:
                    src_anterior = "" if id_documento else src_atual(driver)
                    localizador = (By.ID, id_elemento) if id_elemento else (By.XPATH, f"//*[contains(@class, 'infraArvoreNo') and contains(normalize-space(.), '{evento}')]")
                    driver.find_element(*localizador).click()
                    documento["html"] = capturar_html_documento(driver, id_documento, src_anterior)
                    documento["dt_assinatura"] = extrair_data_assinatura(ler_documento(documento["html"])["texto"])
                documentos.append(documento)

    except ErroRealizarLoginSei:
        return {"status": "error", "message": "Não foi possível realizar o login no SEI. Verifique suas credenciais."}
    except Exception as e:
        logging.error("Erro ao ler os documentos do processo no SEI: " + traceback.format_exc())
        return {"status": "error", "message": f"Não foi possível ler os documentos do processo no SEI: {e}"}

    limpar_importacoes_expiradas()
    token = uuid.uuid4().hex
    IMPORTACOES[token] = {
        "processo": processo,
        "usuario_id": session.get("usuario", {}).get("id"),
        "criado_em": datetime.datetime.now(),
        "documentos": documentos,
        "resultado": None,
        "avisos": [],
    }
    emitir_progresso("Documentos lidos com sucesso!")
    return {"status": "success", "message": "Documentos lidos com sucesso.", "token": token}


def agrupar_documentos_service(importacao: dict) -> dict:
    """
    Agrupa os documentos lidos para a tela de seleção.
    Retorna {"aceleradores": [{"tipo", "mapeado", "papeis": [{"papel", "documentos": [...]}]}], "nao_reconhecidos": [...]},
    com os documentos de cada papel do mais recente (maior evento) para o mais antigo.
    """
    aceleradores = []
    for tipo, (_, prioridade) in DOCUMENTOS_PRIORITARIOS.items():
        papeis = []
        for papel in ("Servidor", "Chefia", "Comissao"):
            docs = sorted((d for d in importacao["documentos"] if d["tipo"] == tipo and d["papel"] == papel), key=lambda d: int(d["evento"]), reverse=True)
            if docs:
                papeis.append({"papel": papel, "principal": papel in prioridade, "documentos": [{k: d[k] for k in ("nome", "evento", "dt_assinatura")} for d in docs]})
        if papeis:
            aceleradores.append({"tipo": tipo, "mapeado": tipo in TIPOS_FORMULARIO, "papeis": papeis})

    nao_reconhecidos = [{k: d[k] for k in ("nome", "evento")} for d in importacao["documentos"] if not d["tipo"]]
    return {"aceleradores": aceleradores, "nao_reconhecidos": nao_reconhecidos}


def extrair_importacao_service(token: str, eventos: list) -> dict:
    """
    Extrai os dados dos documentos escolhidos, verifica a duplicidade da solicitação e monta os dados iniciais
    dos formulários da revisão.
    """
    try:
        importacao = buscar_importacao_service(token)
        if importacao is None:
            return {"status": "error", "message": "Importação não encontrada ou expirada. Leia os documentos do processo novamente."}

        escolhidos = [d for d in importacao["documentos"] if d["tipo"] and d["evento"] in set(eventos)]
        if not escolhidos:
            return {"status": "error", "message": "Selecione ao menos um documento para importar."}

        # A tela usa um grupo de opções por tipo e papel; garante que não chegou mais de um documento do mesmo grupo
        grupos = [(d["tipo"], d["papel"]) for d in escolhidos]
        if len(grupos) != len(set(grupos)):
            return {"status": "error", "message": "Selecione no máximo um documento por acelerador e papel."}

        resultado = extrair_dados_documentos_service(escolhidos)
        avisos = list(resultado["avisos"])
        servidor = resultado["dados_pessoais"].get("servidor", {})
        vinculo = re.sub(r"\D", "", servidor.get("vinculo_servidor", ""))
        nivel_atual = resultado["nivel_atual"]

        if vinculo and nivel_atual:
            bloqueio = verificar_duplicidade_service(vinculo, nivel_atual)
            if bloqueio:
                return {"status": "error", "message": bloqueio}

            # O nível da solicitação é o do documento; a divergência com o nível salarial do sistema é só um aviso
            try:
                nivel_sistema = read_servidor_nivel_salarial(vinculo=int(vinculo))
                if nivel_sistema and nivel_sistema != nivel_atual:
                    avisos.append(f"O nível atual informado no documento ({nivel_atual}) é diferente do nível salarial do servidor no sistema ({nivel_sistema}).")
            except Exception:
                avisos.append("Não foi possível consultar o nível salarial do servidor no sistema para conferência.")
        else:
            avisos.append("Vínculo ou nível atual não encontrados no documento; a verificação de solicitação existente será feita ao salvar.")

        for tipo in DOCUMENTOS_PRIORITARIOS:
            if tipo not in TIPOS_FORMULARIO and any(d["tipo"] == tipo for d in escolhidos):
                avisos.append(f"{tipo}: acelerador não importado automaticamente; adicione os itens manualmente, se houver.")
        avisos = list(dict.fromkeys(avisos)) # Remove avisos repetidos mantendo a ordem

        importacao["resultado"] = resultado
        importacao["avisos"] = avisos
        return {"status": "success", "data": montar_dados_formularios(resultado, importacao["processo"])}

    except Exception as e:
        logging.error("Service error: extrair_importacao_service. Erro: " + traceback.format_exc())
        return {"status": "error", "message": f"Não foi possível extrair os dados dos documentos: {e}"}


def salvar_importacao_service(token: str, status: str, form_chefia: dict, form_servidor: dict, form_inserir_manual_titulacoes: dict, form_inserir_manual_mensais_geral: dict, form_inserir_manual_atuacoes_unicas: dict, form_inserir_manual_aperfeicoamentos: dict, form_efetivo_exercicio: dict) -> dict:
    """
    Grava a progressão revisada: verifica a duplicidade novamente e salva pelo mesmo serviço da inserção manual,
    com o status escolhido, o nível atual da solicitação, as validações marcadas e os eventos/assinaturas dos documentos.
    """
    try:
        importacao = buscar_importacao_service(token)
        if importacao is None:
            return {"status": "error", "message": "Importação não encontrada ou expirada. Leia os documentos do processo novamente."}
        if status not in STATUS_IMPORTACAO:
            return {"status": "error", "message": "Status inicial da solicitação inválido."}
        if str(form_efetivo_exercicio.get("processo")) != importacao["processo"]:
            return {"status": "error", "message": "O número do processo não corresponde ao processo importado."}

        vinculo = re.sub(r"\D", "", str(form_servidor.get("vinculo_servidor") or ""))
        nivel_atual = str(form_servidor.get("nivel_atual") or "").strip().upper()
        bloqueio = verificar_duplicidade_service(vinculo, nivel_atual)
        if bloqueio:
            return {"status": "error", "message": bloqueio}

        form_servidor["vinculo_servidor"] = vinculo
        form_servidor["nivel_atual"] = nivel_atual
        response = salvar_progressao_realizada_manual(
            form_chefia=form_chefia,
            form_servidor=form_servidor,
            form_inserir_manual_titulacoes=form_inserir_manual_titulacoes,
            form_inserir_manual_mensais_geral=form_inserir_manual_mensais_geral,
            form_inserir_manual_atuacoes_unicas=form_inserir_manual_atuacoes_unicas,
            form_inserir_manual_aperfeicoamentos=form_inserir_manual_aperfeicoamentos,
            form_efetivo_exercicio=form_efetivo_exercicio,
            status=status,
            nivel_atual_solicitacao=nivel_atual,
            manter_validacoes=True,
            dados_aceleradores=dados_aceleradores_importados(importacao["resultado"]),
            verificar_progressao_recente=False,
        )
        if response.get("status") == "success":
            descartar_importacao_service(token)
        return response

    except Exception as e:
        logging.error("Service error: salvar_importacao_service. Erro: " + traceback.format_exc())
        return {"status": "error", "message": f"Não foi possível salvar a progressão importada: {e}"}
