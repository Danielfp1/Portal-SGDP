"""
Extrai períodos de cargo em comissão do RHNet e grava rhnet_cargos_comissao.xlsx.

Fluxo:
  1. Banco SGDP — ocorrências de investidura/exoneração (tipos LIKE abaixo)
  2. Selenium — detalhe de cada ocorrência na Consulta Ocorrências do RHNet
  3. Pandas — monta períodos (investidura + exoneração pareada) → Excel
  4. updates/cargos_comissionados.py — upsert em SGDP_CARGOS_COMISSOES
"""

# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

# Imports padrões
import logging
import os
import sys
import time
from datetime import date, datetime

sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..'))

# Imports de terceiros
import pandas as pd
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException

# Imports locais
from app.config.db import db
from app.utils.selenium_utils import iniciar_chrome, switch_to_window
from app.utils.expresso_utils import realizar_login_with_credentials
from app.utils.rhnet_utils import acessar_rhnet, switch_to_frame, click_on_invisible_element, send_keys, click
from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_CARGOS_COMISSAO


# ---------------------------------------------------------------------------
# Configuração e filtros
# ---------------------------------------------------------------------------

VINCULO_ID_TESTE = 16451
TAMANHO_LOTE_GRUPOS = 800
TIPO_INVESTIDURA = "Investidura em Cargo Público de Provimento em Comissão%"
TIPO_EXONERACAO = "Exoneração de Ofício%"
SUBSTRING_VINCULO_EFETIVO = "Vínculo Efetivo"


ORGAO_SEDUC = "309"

# Campos HTML (name=) lidos no popup de detalhe — só os usados no Excel/pareamento
CAMPOS_INVESTIDURA = [
    "orrhCodg",  # filtro SEDUC
    "txtSucessor",  # → cargo_id
    "txtCodigoUnAdmExerc",  # → unidade_id
    "dataExercicioDia",
    "dataExercicioMes",
    "dataExercicioAno",  # → data_inicio_detalhe
    "dataNomeacaoDia",
    "dataNomeacaoMes",
    "dataNomeacaoAno",  # → data_nomeacao_detalhe
]


CAMPOS_EXONERACAO = [
    "dataInicioDia",
    "dataInicioMes",
    "dataInicioAno",
]

COLUNAS_CARGOS_COMISSAO = [
    "vinculo_id",
    "cargo_id",
    "unidade_id",
    "vinculo_efetivo",
    "data_nomeacao",
    "data_inicio",
    "data_fim",
    "ocorrencia_inicio_id_rhnet",
    "ocorrencia_fim_id_rhnet",
]

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


# ---------------------------------------------------------------------------
# Navegação RHNet (Consulta Ocorrências)
# ---------------------------------------------------------------------------


def eh_efetivo(tipo_de_ocorrencia: str | None) -> bool:
    """True quando a investidura está vinculada a vínculo efetivo (texto do tipo no SGDP)."""
    if not tipo_de_ocorrencia:
        return False
    return SUBSTRING_VINCULO_EFETIVO in tipo_de_ocorrencia


def abrir_consulta_ocorrencias(driver) -> None:
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consulta Ocorrências"]'))


def preencher_cpf(driver, cpf: str) -> None:
    """Abre Consulta Ocorrências e preenche CPF (fallback JS se o campo estiver readonly)."""
    abrir_consulta_ocorrencias(driver)
    try:
        send_keys(driver, (By.NAME, "CPF"), cpf)
    except Exception:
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
    """Seleciona codVinculo (valor = Vinculo.vinculo no SGDP) e clica Consultar."""
    select_element = WebDriverWait(driver, 30).until(
        EC.presence_of_element_located((By.NAME, "codVinculo"))
    )

    if select_element.is_enabled():
        script = f"""
            try {{
                var select = arguments[0];
                var option = select.querySelector('option[value="{vinculo}"]');
                if (option) {{
                    select.value = "{vinculo}";
                    var events = ['change', 'input', 'click'];
                    events.forEach(function(eventType) {{
                        var event = new Event(eventType, {{ bubbles: true }});
                        select.dispatchEvent(event);
                    }});
                    return true;
                }}
                return false;
            }} catch (e) {{
                return false;
            }}
        """
        success = driver.execute_script(script, select_element)
        if not success:
            raise Exception(f"Vínculo {vinculo} não encontrado para CPF {cpf}")

    click(driver, (By.NAME, "Consultar"))


# ---------------------------------------------------------------------------
# Transformação: resultados brutos → períodos (investidura + exoneração)
# ---------------------------------------------------------------------------


def parse_data_br(valor):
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


def parse_int_safe(valor):
    if valor is None or valor == "" or (isinstance(valor, float) and pd.isna(valor)):
        return None
    try:
        return int(str(valor).strip().split(".")[0])
    except (ValueError, TypeError):
        return None


def cargo_id_da_exoneracao(detalhes_exo: dict) -> int | None:
    """2º segmento do value do select vinculo (ex.: 239788,1395,1719 -> 1395)."""
    if not detalhes_exo:
        return None
    valor = detalhes_exo.get("vinculo_vaga_value", "")
    partes = [p.strip() for p in str(valor).split(",") if p.strip()]
    if len(partes) < 2:
        return None
    return parse_int_safe(partes[1])


def data_referencia_exoneracao(row: dict):
    """Data fim da exoneração: prioriza listagem do banco (detalhe RHNet costuma repetir vaga/datas atuais)."""
    detalhes = row.get("detalhes") or {}
    return (
        parse_data_br(row.get("data_de_inicio"))
        or parse_data_br(row.get("data_da_transacao"))
        or parse_data_br(detalhes.get("data_fim_detalhe"))
    )


def montar_dataframe_investiduras(resultados_brutos: list[dict]) -> pd.DataFrame:
    """
    Uma linha por investidura com status=ok.
    Coluna auxiliar is_ultima_inv_vinculo: última investidura do vínculo (período pode ficar aberto).
    """
    linhas = []
    for row in resultados_brutos:
        if row.get("categoria") != "investidura" or row.get("status") != "ok":
            continue
        detalhes = row.get("detalhes") or {}
        linhas.append({
            "vinculo_id": row["vinculo_id"],
            "cargo_id": parse_int_safe(detalhes.get("txtSucessor")),
            "unidade_id": parse_int_safe(detalhes.get("txtCodigoUnAdmExerc")),
            "vinculo_efetivo": eh_efetivo(row.get("tipo_de_ocorrencia")),
            "data_nomeacao": parse_data_br(detalhes.get("data_nomeacao_detalhe")),
            "data_inicio": (
                parse_data_br(detalhes.get("data_inicio_detalhe"))
                or parse_data_br(row.get("data_de_inicio"))
            ),
            "ocorrencia_inicio_id_rhnet": row["ocorrencia_id"],
        })

    if not linhas:
        return pd.DataFrame(
            columns=[
                "vinculo_id", "cargo_id", "unidade_id", "vinculo_efetivo", "data_nomeacao",
                "data_inicio", "ocorrencia_inicio_id_rhnet", "is_ultima_inv_vinculo",
            ]
        )

    df = pd.DataFrame(linhas)
    df["vinculo_efetivo"] = df["vinculo_efetivo"].astype("boolean")
    df = df.sort_values(
        ["vinculo_id", "cargo_id", "data_inicio", "ocorrencia_inicio_id_rhnet"],
        na_position="last",
    )

    # Deduplicação: mesmo (vinculo_id, cargo_id, data_inicio) → mantém a de maior ocorrencia_inicio_id_rhnet
    df_desc = df.sort_values("ocorrencia_inicio_id_rhnet", ascending=False)
    df_dedup = df_desc.drop_duplicates(subset=["vinculo_id", "cargo_id", "data_inicio"], keep="first")
    duplicatas = len(df) - len(df_dedup)
    if duplicatas:
        removidas_ids = (
            df.loc[
                ~df["ocorrencia_inicio_id_rhnet"].isin(df_dedup["ocorrencia_inicio_id_rhnet"]),
                "ocorrencia_inicio_id_rhnet",
            ]
            .tolist()
        )
        logging.warning(
            "Removidas %s investidura(s) duplicada(s) (mesmo vinculo_id+cargo_id+data_inicio): ocorrencias=%s",
            duplicatas,
            removidas_ids,
        )
    df = df_dedup.sort_values(
        ["vinculo_id", "cargo_id", "data_inicio", "ocorrencia_inicio_id_rhnet"],
        na_position="last",
    )

    # Última investidura por vínculo: sem exoneração pareada → data_fim permanece nula (cargo em aberto)
    df["is_ultima_inv_vinculo"] = False
    idx_ultima = df.groupby("vinculo_id")["data_inicio"].idxmax()
    df.loc[idx_ultima, "is_ultima_inv_vinculo"] = True

    logging.info(
        "Investiduras: %s linhas | vinculos=%s",
        len(df),
        df["vinculo_id"].nunique(),
    )
    return df.reset_index(drop=True)


def montar_dataframe_exoneracoes(resultados_brutos: list[dict]) -> pd.DataFrame:
    """Uma linha por exoneração ok; usada=False marca exoneração já pareada com uma investidura."""
    linhas = []
    for row in resultados_brutos:
        if row.get("categoria") != "exoneracao" or row.get("status") != "ok":
            continue
        detalhes = row.get("detalhes") or {}
        cargo_id = cargo_id_da_exoneracao(detalhes)
        if cargo_id is None:
            logging.warning(
                "Exoneração sem cargo_id (2º segmento vinculo): ocorrencia=%s value=%s",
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
            columns=[
                "vinculo_id", "cargo_id", "data_fim", "ocorrencia_fim_id_rhnet",
                "vinculo_vaga_value", "usada",
            ]
        )

    df = pd.DataFrame(linhas)
    df = df.sort_values(
        ["vinculo_id", "cargo_id", "data_fim", "ocorrencia_fim_id_rhnet"],
        na_position="last",
    )
    df["usada"] = False

    logging.info(
        "Exonerações: %s linhas | vinculos=%s",
        len(df),
        df["vinculo_id"].nunique(),
    )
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

    # Janela superior: data_inicio da próxima investidura do mesmo (vinculo_id, cargo_id)
    df_inv["proximo_data_inicio"] = (
        df_inv.groupby(["vinculo_id", "cargo_id"], dropna=False)["data_inicio"]
        .shift(-1)
    )

    # Limite superior por ocorrencia_id: exoneração deve ter sido registrada antes da próxima investidura
    df_inv["proximo_ocorrencia_id"] = (
        df_inv.groupby(["vinculo_id", "cargo_id"], dropna=False)["ocorrencia_inicio_id_rhnet"]
        .shift(-1)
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
            if df_inv.at[idx, "is_ultima_inv_vinculo"] and exo_restantes.empty:
                logging.info(
                    "Aberto inv=%s cargo_id=%s (última investidura do vínculo, sem exoneração restante)",
                    df_inv.at[idx, "ocorrencia_inicio_id_rhnet"],
                    cargo_id,
                )
            elif not exo_restantes.empty:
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

        logging.info(
            "Pareado inv=%s exo=%s cargo_id=%s data_inicio=%s data_fim=%s",
            df_inv.at[idx, "ocorrencia_inicio_id_rhnet"],
            melhor["ocorrencia_fim_id_rhnet"],
            cargo_id,
            data_inicio,
            melhor["data_fim"],
        )

    df = df_inv.sort_values(
        ["vinculo_id", "data_inicio", "ocorrencia_inicio_id_rhnet"],
        na_position="last",
    )
    for col in ("cargo_id", "unidade_id", "ocorrencia_inicio_id_rhnet", "ocorrencia_fim_id_rhnet"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    return df[COLUNAS_CARGOS_COMISSAO].reset_index(drop=True)


def montar_periodos_dataframe(resultados_brutos: list[dict]) -> pd.DataFrame:
    """Orquestra investiduras → exonerações → pareamento; saída pronta para o Excel."""
    if not resultados_brutos:
        return pd.DataFrame(columns=COLUNAS_CARGOS_COMISSAO)

    df_inv = montar_dataframe_investiduras(resultados_brutos)
    df_exo = montar_dataframe_exoneracoes(resultados_brutos)
    return parear_investiduras_exoneracoes(df_inv, df_exo)


def salvar_periodos_comissao(df_periodos: pd.DataFrame) -> None:
    """Grava PATH_CARGOS_COMISSAO (page_info); arquivo deve estar fechado no Excel."""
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
            f"Não foi possível gravar '{PATH_CARGOS_COMISSAO}': o arquivo está em uso ou aberto "
            "(por exemplo, no Excel). Feche o arquivo e execute novamente."
        )
        logging.error(msg)
        raise PermissionError(msg) from e
    logging.info("Salvo %s períodos em %s", len(df_periodos), PATH_CARGOS_COMISSAO)


# ---------------------------------------------------------------------------
# Selenium: detalhe da ocorrência (popup / URL de exoneração)
# ---------------------------------------------------------------------------


def aceitar_alertas(driver, limite: int = 10) -> None:
    for _ in range(limite):
        try:
            alert = driver.switch_to.alert
            texto = alert.text
            alert.accept()
            logging.info("Alerta RHNet: %s", texto)
        except Exception:
            break


def aguardar_popup_fechar(driver, timeout: float = 2) -> None:
    try:
        WebDriverWait(driver, timeout).until(lambda d: len(d.window_handles) == 1)
    except Exception:
        pass


def clicar_ok_detalhe(driver) -> None:
    aceitar_alertas(driver)
    try:
        driver.execute_script(
            "if (document.Navegacao && document.Navegacao.ok) { document.Navegacao.ok.click(); }"
        )
    except Exception:
        pass


def get_element_value_safe(driver, name: str) -> str:
    try:
        elements = driver.find_elements(By.NAME, name)
        if not elements:
            return ""
        el = elements[0]
        return str(el.get_attribute("value") or el.text or "").strip()
    except Exception:
        return ""


def voltar_para_lista(driver, janela_lista: str) -> None:
    """Fecha popup de detalhe e restaura frame principal da grid de ocorrências."""
    if len(driver.window_handles) <= 1:
        driver.switch_to.window(janela_lista)
        driver.switch_to.default_content()
        switch_to_frame(driver, (By.NAME, "principal"))
        return

    for handle in driver.window_handles:
        if handle != janela_lista:
            driver.switch_to.window(handle)
            break

    clicar_ok_detalhe(driver)
    aguardar_popup_fechar(driver)

    if len(driver.window_handles) > 1:
        try:
            popup = next(h for h in driver.window_handles if h != janela_lista)
            driver.switch_to.window(popup)
            aceitar_alertas(driver)
            driver.execute_script("window.close();")
        except Exception:
            pass

    driver.switch_to.window(janela_lista)
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))


def montar_data(dia: str, mes: str, ano: str):
    if dia and mes and ano:
        return f"{dia.zfill(2)}/{mes.zfill(2)}/{ano}"
    return None


def get_select_value_safe(driver, name: str) -> str:
    try:
        elements = driver.find_elements(By.NAME, name)
        if not elements:
            return ""
        select = Select(elements[0])
        option = select.first_selected_option
        return str(option.get_attribute("value") or "").strip()
    except Exception:
        return ""


def coletar_campos_detalhe(driver, categoria: str) -> dict:
    """
    Lê CAMPOS_INVESTIDURA ou CAMPOS_EXONERACAO e monta chaves derivadas
    (*_detalhe) usadas em montar_dataframe_*.
    """
    driver.implicitly_wait(0)
    try:
        campos = CAMPOS_INVESTIDURA if categoria == "investidura" else CAMPOS_EXONERACAO
        dados = {}
        for campo in campos:
            valor = get_element_value_safe(driver, campo)
            if valor:
                dados[campo] = valor

        if categoria == "exoneracao":
            # value do select: "idVaga,cargo_id,..." — ver cargo_id_da_exoneracao
            vinculo_vaga_value = get_select_value_safe(driver, "vinculo")
            if vinculo_vaga_value:
                dados["vinculo_vaga_value"] = vinculo_vaga_value
            dados["data_fim_detalhe"] = montar_data(
                dados.get("dataInicioDia", ""),
                dados.get("dataInicioMes", ""),
                dados.get("dataInicioAno", ""),
            )
        else:
            dados["data_inicio_detalhe"] = montar_data(
                dados.get("dataExercicioDia", ""),
                dados.get("dataExercicioMes", ""),
                dados.get("dataExercicioAno", ""),
            )
            dados["data_nomeacao_detalhe"] = montar_data(
                dados.get("dataNomeacaoDia", ""),
                dados.get("dataNomeacaoMes", ""),
                dados.get("dataNomeacaoAno", ""),
            )

        return dados
    finally:
        driver.implicitly_wait(3)


RHNET_BASE_URL = "https://srh.go.gov.br/srh/servlet/control"


def extrair_detalhe_ocorrencia(driver, identificador: str, janela_lista: str, categoria: str, cpf: str = "") -> dict:
    """
    Abre o detalhe na grid (identificador = Ocorrencia.identificador no SGDP).
    Retorno: status (ok | orgao_invalido | erro), detalhes, erro.
    Exoneração: navega para MntOcorrenciaExclusao para expor o select vinculo.
    """
    id_str = str(identificador).strip()
    resultado = {
        "status": "erro",  # ok só após validação; investidura fora SEDUC → orgao_invalido
        "detalhes": None,
        "erro": None,
    }

    t0 = time.perf_counter()
    try:
        send_keys(driver, (By.NAME, "filtroGridRh"), id_str)
        time.sleep(0.3)

        xpath_radio = f"//input[@name='selRegistro' and @value='{id_str}']"
        xpath_linha = f"//tr[td[2][contains(text(), '{id_str}')]]/td[1]/input"

        if driver.find_elements(By.XPATH, xpath_radio):
            click(driver, (By.XPATH, xpath_radio))
        elif driver.find_elements(By.XPATH, xpath_linha):
            click(driver, (By.XPATH, xpath_linha))
        else:
            raise NoSuchElementException(f"Ocorrência {id_str} não encontrada na grid")

        click(driver, (By.XPATH, "/html/body/form/center/input[4]"))
        switch_to_window(driver, -1)
        aceitar_alertas(driver)

        # Tela padrão do popup não traz o select vinculo; URL direta com CPF carrega o formulário completo
        if categoria == "exoneracao" and cpf:
            url = (
                f"{RHNET_BASE_URL}?cmd=MntOcorrenciaExclusao&acao=C"
                f"&idOcorrencia={id_str}&CPF={cpf}"
            )
            driver.get(url)
            aceitar_alertas(driver)

        dados = coletar_campos_detalhe(driver, categoria)
        resultado["detalhes"] = dados

        if categoria == "investidura":
            orgao = dados.get("orrhCodg", "")
            if orgao and orgao != ORGAO_SEDUC:
                resultado["status"] = "orgao_invalido"
                logging.warning("Ident=%s órgão %s (esperado %s)", id_str, orgao, ORGAO_SEDUC)
            else:
                resultado["status"] = "ok"
                logging.info(
                    "Ident=%s ok | unidade_id=%s | cargo_id=%s",
                    id_str,
                    parse_int_safe(dados.get("txtCodigoUnAdmExerc")),
                    parse_int_safe(dados.get("txtSucessor")),
                )
        else:
            resultado["status"] = "ok"
            logging.info(
                "Ident=%s ok | data_fim=%s | cargo_id=%s | vinculo_value=%s",
                id_str,
                dados.get("data_fim_detalhe"),
                cargo_id_da_exoneracao(dados),
                dados.get("vinculo_vaga_value"),
            )

        logging.info("Ident=%s detalhe processado em %.2fs", id_str, time.perf_counter() - t0)

    except Exception as e:
        resultado["erro"] = str(e)
        resultado["status"] = "erro"
        logging.exception("Erro ao extrair detalhe da ocorrência %s", id_str)

    finally:
        try:
            voltar_para_lista(driver, janela_lista)
        except Exception as e:
            logging.exception("Erro ao voltar para lista de ocorrências: %s", e)

    return resultado


def buscar_ocorrencia_comissao(grupos):
    """
    Um login RHNet por lote; grupos = lista de {cpf, vinculo, ocorrencias}.
    Cada item de ocorrencias é mesclado com o retorno de extrair_detalhe_ocorrencia.
    """
    resultados = []
    driver = iniciar_chrome()

    try:
        realizar_login_with_credentials(driver,os.getenv("usuario_ExpressoGoiasPrev"),os.getenv("senha_ExpressoGoiasPrev"))
        acessar_rhnet(driver)

        for grupo in grupos:
            cpf = grupo["cpf"]
            vinculo = grupo["vinculo"]

            try:
                preencher_cpf(driver, cpf)
                click(driver, (By.NAME, "Consultar"))
                selecionar_vinculo_e_consultar(driver, cpf, vinculo)
                janela_lista = driver.current_window_handle

                for ocorrencia in grupo["ocorrencias"]:
                    identificador = ocorrencia["identificador"]
                    logging.info(
                        "Ocorrência %s | %s | transacao=%s",
                        identificador,
                        ocorrencia["categoria"],
                        ocorrencia["data_da_transacao"],
                    )
                    detalhe = extrair_detalhe_ocorrencia(
                        driver, identificador, janela_lista, ocorrencia["categoria"], cpf
                    )
                    resultados.append({**ocorrencia, **detalhe})

            except Exception as e:
                logging.exception("Erro no grupo cpf=%s vinculo=%s: %s", cpf, vinculo, e)
                continue

    finally:
        driver.quit()

    return resultados


# ---------------------------------------------------------------------------
# Consulta ao banco SGDP
# ---------------------------------------------------------------------------


def buscar_ocorrencias_por_tipo(vinculo_id: int = None, tipo_like: str = None, categoria: str = None) -> list[dict]:
    """Vínculos ativos (data_fim nulo), ocorrências não invalidadas, tipo LIKE informado."""
    q = (
        Ocorrencia.query
        .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)
        .join(Servidor, Servidor.id == Vinculo.servidor_id)
        .filter(
            Vinculo.data_fim.is_(None),
            Ocorrencia.data_de_invalidacao.is_(None),
            Ocorrencia.tipo_de_ocorrencia.like(tipo_like),
        )
    )

    if vinculo_id is not None:
        q = q.filter(Vinculo.id == vinculo_id)

    rows = q.order_by(Servidor.cpf, Vinculo.vinculo, Ocorrencia.data_da_transacao.asc()).all()
    
    resultado = []
    for ocorrencia in rows:
        vinculo = ocorrencia.vinculo
        servidor = vinculo.servidor
        resultado.append(ocorrencia_para_dict(ocorrencia, vinculo, servidor, categoria))

    logging.info("%s ocorrências de %s para vinculo_id=%s", len(resultado), categoria, vinculo_id)
    return resultado

def ocorrencia_para_dict(ocorrencia: Ocorrencia, vinculo: Vinculo, servidor: Servidor, categoria: str) -> dict:
    """Campos mínimos para scraping e pareamento; evite incluir colunas não usadas downstream."""
    return {
        "categoria": categoria,
        "ocorrencia_id": ocorrencia.id,
        "identificador": str(ocorrencia.identificador),
        "tipo_de_ocorrencia": ocorrencia.tipo_de_ocorrencia,
        "data_da_transacao": ocorrencia.data_da_transacao,
        "data_de_inicio": ocorrencia.data_de_inicio,
        "vinculo_id": vinculo.id,
        "vinculo": vinculo.vinculo,
        "cpf": servidor.cpf,
    }

def buscar_ocorrencias_investidura(vinculo_id: int = None) -> list[dict]:
    return buscar_ocorrencias_por_tipo(vinculo_id, TIPO_INVESTIDURA, "investidura")


def buscar_ocorrencias_exoneracao(vinculo_id: int = None) -> list[dict]:
    return buscar_ocorrencias_por_tipo(vinculo_id, TIPO_EXONERACAO, "exoneracao")


def montar_lista_ocorrencias(vinculo_id: int = None) -> list[dict]:
    lista = buscar_ocorrencias_investidura(vinculo_id) + buscar_ocorrencias_exoneracao(vinculo_id)
    logging.info("Fila total: %s ocorrências", len(lista))
    return lista


def agrupar_por_servidor(lista):
    """Agrupa ocorrências por (cpf, vinculo) para uma única sessão Consultar no RHNet."""
    grupos = {}
    for row in lista:
        chave = (row["cpf"], str(row["vinculo"]))
        if chave not in grupos:
            grupos[chave] = {"cpf": row["cpf"], "vinculo": str(row["vinculo"]), "ocorrencias": []}
        grupos[chave]["ocorrencias"].append(row)
    return list(grupos.values())


def buscar_cargos_comissionados() -> dict:
    from app.config.config import create_context

    # Cria o contexto do app
    app = create_context()

    with app.app_context():

        #fila = montar_lista_ocorrencias()                  # Todos os vínculos
        fila = montar_lista_ocorrencias(VINCULO_ID_TESTE)   # Só pegar dados de um vínculo

        grupos = agrupar_por_servidor(fila)
        logging.info("Grupos a processar: %s", len(grupos))

        t_inicio = time.perf_counter()
        resultados_brutos = []

        for i in range(0, len(grupos), TAMANHO_LOTE_GRUPOS):
            lote = grupos[i : i + TAMANHO_LOTE_GRUPOS]
            num_lote = i // TAMANHO_LOTE_GRUPOS + 1
            total_lotes = (len(grupos) + TAMANHO_LOTE_GRUPOS - 1) // TAMANHO_LOTE_GRUPOS
            logging.info("Lote %s/%s — %s grupos", num_lote, total_lotes, len(lote))

            resultados_brutos.extend(buscar_ocorrencia_comissao(lote))

        df_periodos = montar_periodos_dataframe(resultados_brutos)
        salvar_periodos_comissao(df_periodos)

        logging.info(
            "Processamento concluído: %s ocorrências → %s períodos em %.1fs",
            len(resultados_brutos),
            len(df_periodos),
            time.perf_counter() - t_inicio,
        )

    return {"message": "Dados buscados com sucesso.", "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    resultado = buscar_cargos_comissionados()
    print(resultado)
