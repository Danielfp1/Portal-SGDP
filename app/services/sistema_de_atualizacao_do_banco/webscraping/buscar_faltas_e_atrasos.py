# =================================================================================================================================================================
# Imports
# =================================================================================================================================

# Imports padrões
import logging
import os
import re
import shutil
import tempfile
import time
from collections import defaultdict
from datetime import date, datetime

# Imports de terceiros
import pandas as pd
from selenium.webdriver.common.by import By
from sqlalchemy import func
from sqlalchemy.orm import aliased

# Imports locais
from app.config.config import db
from app.models.base.Cargo import Cargo
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.models.base.Modulacao import Modulacao
from app.models.base.Servidor import Servidor
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_relatorio_de_faltas.FaltasDataLimite import FaltasDataLimite
from app.models.sistema_de_relatorio_de_faltas.FaltasVinculo import FaltasVinculo
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import (
    PATH_FALTAS_ATRASOS,
)
from app.utils.expresso_utils import realizar_login_portal_antigo_with_credentials
from app.utils.selenium_utils import *
from app.utils.sfr_utils import *

# =================================================================================================================================================================
# Funções Auxiliares — Webscraping / Download
# =================================================================================================================================

def _obter_mes_ano_consulta() -> tuple[int, int]:
    """
    Define o mês/ano a ser consultado no SFR:
    - Busca a data limite salva em FaltasDataLimite.
    - Se hoje > data_limite, busca o maior FaltasVinculo.atualizado_em
      e retorna um mês à frente dessa data.
    - Caso contrário, retorna o mês e ano atuais.
    """
    hoje = date.today()

    registro_limite = FaltasDataLimite.query.order_by(FaltasDataLimite.id.desc()).first()
    if registro_limite and registro_limite.data_limite:
        try:
            data_limite = datetime.strptime(
                registro_limite.data_limite.strip(), "%d/%m/%Y"
            ).date()
        except ValueError:
            data_limite = None

        maior_mes = db.session.query(
            func.max(FaltasVinculo.mes_referencia)
        ).scalar()

        mes_str, ano_str = maior_mes.strip().split("/")
        mes, ano = int(mes_str), int(ano_str)

        if hoje > data_limite:
            # Atualiza a data limite para o dia 05 do mês seguinte ao da data_limite encontrada
            prox_mes_limite = data_limite.month + 1
            prox_ano_limite = data_limite.year
            if prox_mes_limite > 12:
                prox_mes_limite = 1
                prox_ano_limite += 1

            nova_data_limite = f"05/{prox_mes_limite:02d}/{prox_ano_limite}"
            try:
                registro_limite.data_limite = nova_data_limite
                db.session.commit()
                logging.info(f"Data limite atualizada para {nova_data_limite}.")
            except Exception:
                db.session.rollback()
                raise

            # Avança o mês de consulta em 1 mês
            mes += 1
            if mes > 12:
                mes = 1
                ano += 1

        return mes, ano

def _aguardar_novo_download(
    pasta_download: str,
    arquivos_antes: set[str],
    driver=None,
    timeout: int = 120,
) -> dict:
    """
    Aguarda um novo arquivo aparecer na pasta de downloads e terminar de baixar
    (sem extensões temporárias .crdownload / .tmp / .part do Chrome).
    Se `driver` for informado, também verifica alertas exibidos durante a espera.
    """
    inicio = time.time()

    while time.time() - inicio < timeout:
        if driver is not None and alert_is_present(driver):
            alerta = driver.switch_to.alert
            texto = alerta.text
            alerta.accept()
            return {"observacao": texto}

        if not os.path.isdir(pasta_download):
            time.sleep(0.5)
            continue

        arquivos_atuais = set(os.listdir(pasta_download))
        novos = arquivos_atuais - arquivos_antes

        concluidos = [
            f for f in novos
            if not f.endswith((".crdownload", ".tmp", ".part"))
        ]

        if concluidos:
            caminho_arquivo = os.path.join(pasta_download, concluidos[0])
            if os.path.getsize(caminho_arquivo) > 0:
                return {"arquivo": caminho_arquivo}

        time.sleep(0.5)

    raise TimeoutError(
        f"Nenhum download foi concluído em {timeout} segundos na pasta {pasta_download}."
    )


def _baixar_faltas_e_atrasos(pasta_download: str) -> dict:
    """
    Acessa o SFR, solicita o relatório consolidado em XLS e aguarda o download.
    """
    with iniciar_chrome(download_path=pasta_download) as driver:
        realizar_login_portal_antigo_with_credentials(
            driver,
            os.getenv("USUARIO_RHNET_SUPERINTENDENTE_SGDP"),
            os.getenv("SENHA_RHNET_SUPERINTENDENTE_SGDP"),
        )

        acessar_sfr(driver, "Portal")

        mes, ano = _obter_mes_ano_consulta()

        driver.switch_to.default_content()
        click_on_invisible_element(
            driver,
            (By.XPATH, '//*[text()="Emitir Faltas e Atrasos Consolidado"]'),
        )
        switch_to_frame(driver, (By.NAME, "principal"))

        arquivos_antes = (
            set(os.listdir(pasta_download)) if os.path.isdir(pasta_download) else set()
        )

        send_keys(driver, (By.ID, "formulario:campoData"), f"{mes}/{ano}")
        click(driver, (By.XPATH, "//input[@value='xls']"))
        click(driver, (By.ID, "formulario:botaoConsultar"))

        return _aguardar_novo_download(
            pasta_download,
            arquivos_antes,
            driver=driver,
            timeout=120,
        )


def _verificar_vinculos_duplicados(cpf_list: list[str]) -> dict:
    """
    Consulta no SFR (via Selenium) qual vínculo está ativo para os CPFs
    que permaneceram empatados após a verificação pelo banco e cargo.
    """
    if not cpf_list:
        return {}

    with iniciar_chrome() as driver:
        try:
            realizar_login_portal_antigo_with_credentials(
                driver,
                os.getenv("USUARIO_RHNET_SUPERINTENDENTE_SGDP"),
                os.getenv("SENHA_RHNET_SUPERINTENDENTE_SGDP"),
            )

            acessar_sfr(driver, "Portal")

            hoje = datetime.today()
            vinculos_ativos = defaultdict(dict)

            for cpf in cpf_list:
                response = buscar_dados_sfr(driver, cpf=cpf)
                cargos = response.get("cargos") or []

                for cargo in cargos:
                    termino = cargo.get("termino")
                    if (
                        not termino
                        or datetime.strptime(termino, "%d/%m/%Y") >= hoje
                    ):
                        match = re.search(r"\((\d+)", cargo.get("cargo") or "")
                        if match:
                            vinculos_ativos[cpf]["vinculo_ativo"] = int(match.group(1))

            return vinculos_ativos

        except Exception as e:
            logging.error(f"Erro ao verificar vínculos duplicados no SFR: {str(e)}")
            return {}


# =================================================================================================================================================================
# Funções Auxiliares — Processamento e Banco de Dados
# =================================================================================================================================================================

def _calcular_mes_referencia_date(mes_ref: str) -> date | None:
    if not mes_ref or "/" not in mes_ref:
        return None
    try:
        mes_str, ano_str = mes_ref.strip().split("/")
        return date(year=int(ano_str), month=int(mes_str), day=1)
    except (ValueError, TypeError):
        return None


def _normalizar_espacos(texto: str) -> str:
    """Remove espaços nas pontas e reduz múltiplos espaços/quebras internos a um único espaço."""
    if not texto or pd.isna(texto):
        return ""
    return " ".join(str(texto).split())


def _resolver_unidade_efetiva(
    dados: dict, mes_ref: date
) -> tuple[bool, int | None, str | None, int | None]:
    """
    Determina se o registro possui modulação ativa; caso contrário, faz fallback
    para Vinculo.unidade_id.
    Retorna: (apto, unidade_id, unidade_nome, coord_id)
    """
    mod_fim = date.fromisoformat(dados["mod_data_fim"]) if dados.get("mod_data_fim") else None
    mod_ret = (
        date.fromisoformat(dados["mod_data_retirada"])
        if dados.get("mod_data_retirada")
        else None
    )

    modulacao_ativa = (
        dados.get("modulacao_id") is not None
        and (mod_fim is None or mod_fim > mes_ref)
        and (mod_ret is None or mod_ret > mes_ref)
    )

    if modulacao_ativa and dados.get("mod_unidade_id") is not None:
        return (
            True,
            dados["mod_unidade_id"],
            dados["mod_unidade_nome"],
            dados["mod_coord_id"],
        )

    if dados.get("vinc_unidade_id") is not None:
        return (
            True,
            dados["vinc_unidade_id"],
            dados["vinc_unidade_nome"],
            dados["vinc_coord_id"],
        )

    return False, None, None, None


def _buscar_vinculos_servidor_unidade(
    cpf: str,
    unidade_planilha: str,
    mapa_servidores_banco: dict,
    mapa_vinculos_ativos_por_cpf: dict,
    mes_ref: date,
    diagnostico_cpf_banco: dict,
) -> tuple[list, bool, bool]:
    chave_exata = (cpf, unidade_planilha)
    exatos = mapa_servidores_banco.get(chave_exata, [])
    if exatos:
        return exatos, False, False

    if len(unidade_planilha) >= 30:
        candidatos_por_unidade = defaultdict(list)
        for dados in diagnostico_cpf_banco.get(cpf, []):
            vinc_fim = (
                date.fromisoformat(dados["vinculo_data_fim"])
                if dados.get("vinculo_data_fim")
                else None
            )
            vinculo_ativo = dados.get("vinculo_id") is not None and (
                vinc_fim is None or vinc_fim > mes_ref
            )
            if not vinculo_ativo:
                continue

            apto, u_id, u_nome, _ = _resolver_unidade_efetiva(dados, mes_ref)
            if not apto or u_id is None:
                continue

            nome_banco_norm = _normalizar_espacos(u_nome)
            if nome_banco_norm.startswith(unidade_planilha):
                if not any(
                    v["vinculo_id"] == dados["vinculo_id"]
                    for v in candidatos_por_unidade[nome_banco_norm]
                ):
                    candidatos_por_unidade[nome_banco_norm].append(dados)

        if len(candidatos_por_unidade) == 1:
            unica_unidade_encontrada = next(iter(candidatos_por_unidade.values()))
            return unica_unidade_encontrada, True, False

    vinculos_cpf = mapa_vinculos_ativos_por_cpf.get(cpf, [])
    if vinculos_cpf:
        return vinculos_cpf, False, True

    return [], False, False


def _consultar_vinculos_banco(cpfs: list[str]) -> list[dict]:
    """
    Consulta vínculos e modulações diretamente no banco de dados em lotes de 500 CPFs.
    """
    cpfs_limpos = list({str(c).strip() for c in (cpfs or []) if c})
    if not cpfs_limpos:
        return []

    UnidadeMod = aliased(Unidade)
    CoordMod = aliased(CoordenacaoRegional)
    UnidadeVinc = aliased(Unidade)
    CoordVinc = aliased(CoordenacaoRegional)

    query_base = (
        Servidor.query.outerjoin(Servidor.vinculos)
        .outerjoin(Vinculo.cargo)
        .outerjoin(Vinculo.modulacoes)
        .outerjoin(UnidadeMod, Modulacao.unidade_id == UnidadeMod.id)
        .outerjoin(CoordMod, UnidadeMod.coordenacao_regional_id == CoordMod.id)
        .outerjoin(UnidadeVinc, Vinculo.unidade_id == UnidadeVinc.id)
        .outerjoin(CoordVinc, UnidadeVinc.coordenacao_regional_id == CoordVinc.id)
        .with_entities(
            Servidor.id.label("servidor_id"),
            Servidor.nome.label("servidor_nome"),
            Servidor.cpf.label("servidor_cpf"),
            Vinculo.id.label("vinculo_id"),
            Vinculo.vinculo.label("vinculo_num"),
            Vinculo.data_fim.label("vinculo_data_fim"),
            Cargo.descricao.label("cargo_descricao"),
            Modulacao.id.label("modulacao_id"),
            Modulacao.data_fim.label("mod_data_fim"),
            Modulacao.data_retirada.label("mod_data_retirada"),
            UnidadeMod.id.label("mod_unidade_id"),
            UnidadeMod.nome_folha.label("mod_unidade_nome"),
            CoordMod.id.label("mod_coord_id"),
            UnidadeVinc.id.label("vinc_unidade_id"),
            UnidadeVinc.nome_folha.label("vinc_unidade_nome"),
            CoordVinc.id.label("vinc_coord_id"),
        )
    )

    resultados = []
    tamanho_lote = 500
    for i in range(0, len(cpfs_limpos), tamanho_lote):
        lote_cpfs = cpfs_limpos[i : i + tamanho_lote]
        resultados.extend(query_base.where(Servidor.cpf.in_(lote_cpfs)).all())

    return [
        {
            "servidor_id": r.servidor_id,
            "servidor_nome": r.servidor_nome,
            "servidor_cpf": r.servidor_cpf.strip() if r.servidor_cpf else "",
            "vinculo_id": r.vinculo_id,
            "vinculo_num": r.vinculo_num,
            "vinculo_data_fim": r.vinculo_data_fim.isoformat() if r.vinculo_data_fim else None,
            "cargo_descricao": r.cargo_descricao,
            "modulacao_id": r.modulacao_id,
            "mod_data_fim": r.mod_data_fim.isoformat() if r.mod_data_fim else None,
            "mod_data_retirada": r.mod_data_retirada.isoformat() if r.mod_data_retirada else None,
            "mod_unidade_id": r.mod_unidade_id,
            "mod_unidade_nome": r.mod_unidade_nome,
            "mod_coord_id": r.mod_coord_id,
            "vinc_unidade_id": r.vinc_unidade_id,
            "vinc_unidade_nome": r.vinc_unidade_nome,
            "vinc_coord_id": r.vinc_coord_id,
        }
        for r in resultados
    ]


def _salvar_faltas_banco(mes_referencia: str, registros_processados: list[dict]) -> dict:
    """
    Persiste os registros em FaltasVinculo:
    - 1ª carga do mês: grava apenas com primeiro_registro=True.
    - 2ª+ carga do mês: mantém registros iniciais (True) intactos e sincroniza
      apenas os registros atuais (False), removendo os abonados.
    """
    ja_existe_inicial = (
        FaltasVinculo.query.filter_by(
            mes_referencia=mes_referencia,
            primeiro_registro=True,
        ).first()
        is not None
    )

    eh_primeira_carga_mes = not ja_existe_inicial
    inseridos = 0
    atualizados = 0
    removidos = 0

    try:
        if eh_primeira_carga_mes:
            for item in registros_processados:
                db.session.add(
                    FaltasVinculo(
                        vinculo_id=int(item["vinculo_id"]),
                        unidade_id=int(item["unidade_id"]),
                        mes_referencia=mes_referencia,
                        primeiro_registro=True,
                        atraso=str(item.get("atraso") or "**:**"),
                        falta=int(item.get("faltas") or 0),
                    )
                )
                inseridos += 1
        else:
            registros_atuais_banco = FaltasVinculo.query.filter_by(
                mes_referencia=mes_referencia,
                primeiro_registro=False,
            ).all()
            mapa_registros_banco = {
                (reg.vinculo_id, reg.unidade_id): reg
                for reg in registros_atuais_banco
            }

            chaves_presentes_planilha = set()

            for item in registros_processados:
                vinculo_id = int(item["vinculo_id"])
                unidade_id = int(item["unidade_id"])
                atraso_str = str(item.get("atraso") or "**:**")
                faltas_int = int(item.get("faltas") or 0)

                chave_vu = (vinculo_id, unidade_id)
                chaves_presentes_planilha.add(chave_vu)

                registro_existente = mapa_registros_banco.get(chave_vu)
                if registro_existente:
                    registro_existente.atraso = atraso_str
                    registro_existente.falta = faltas_int
                    atualizados += 1
                else:
                    db.session.add(
                        FaltasVinculo(
                            vinculo_id=vinculo_id,
                            unidade_id=unidade_id,
                            mes_referencia=mes_referencia,
                            primeiro_registro=False,
                            atraso=atraso_str,
                            falta=faltas_int,
                        )
                    )
                    inseridos += 1

            for chave_banco, reg_banco in mapa_registros_banco.items():
                if chave_banco not in chaves_presentes_planilha:
                    db.session.delete(reg_banco)
                    removidos += 1

        db.session.commit()

        return {
            "mes_referencia": mes_referencia,
            "primeiro_registro_mes": eh_primeira_carga_mes,
            "registros_inseridos": inseridos,
            "registros_atualizados": atualizados,
            "registros_removidos_abono": removidos,
        }

    except Exception:
        db.session.rollback()
        raise


def _processar_e_atualizar_faltas(caminho_arquivo: str) -> dict:
    """
    Lê a planilha .xls baixada, cruza com os vínculos no banco, desempata
    múltiplos vínculos via SFR (Selenium) e salva diretamente em FaltasVinculo.
    """
    # 1. Busca mês de referência
    df_topo = pd.read_excel(caminho_arquivo, engine="xlrd", nrows=0)
    mes_referencia = str(df_topo.columns[1]).strip()
    mes_referencia_date = _calcular_mes_referencia_date(mes_referencia)

    if not mes_referencia_date:
        raise ValueError(f"Mês de referência inválido na planilha: {mes_referencia}")

    # 2. Lê e limpa os dados da planilha
    df = pd.read_excel(caminho_arquivo, engine="xlrd", skiprows=1, dtype={"CPF": str})
    df = df.dropna(subset=["CPF"]).copy()

    df["CPF"] = df["CPF"].str.strip()
    df["Unidade"] = df["Unidade"].apply(_normalizar_espacos)

    cpfs_unicos = df["CPF"].unique().tolist()

    # 3. Consulta todos os vínculos diretamente no banco
    resultados_completos = _consultar_vinculos_banco(cpfs_unicos)

    mapa_servidores_banco = defaultdict(list)
    mapa_vinculos_ativos_por_cpf = defaultdict(list)
    diagnostico_cpf_banco = defaultdict(list)
    linhas_por_vinculo = defaultdict(list)

    for dados in resultados_completos:
        cpf_limpo = dados["servidor_cpf"].strip()
        diagnostico_cpf_banco[cpf_limpo].append(dados)

        vinc_data_fim = (
            date.fromisoformat(dados["vinculo_data_fim"])
            if dados.get("vinculo_data_fim")
            else None
        )
        vinculo_ativo = dados.get("vinculo_id") is not None and (
            vinc_data_fim is None or vinc_data_fim > mes_referencia_date
        )
        if vinculo_ativo:
            linhas_por_vinculo[dados["vinculo_id"]].append(dados)

    for _, registros_vinculo in linhas_por_vinculo.items():
        mods_ativas_vinc = []
        for r in registros_vinculo:
            if r.get("modulacao_id") is None or r.get("mod_unidade_id") is None:
                continue
            mod_fim = date.fromisoformat(r["mod_data_fim"]) if r.get("mod_data_fim") else None
            mod_ret = (
                date.fromisoformat(r["mod_data_retirada"])
                if r.get("mod_data_retirada")
                else None
            )
            if (mod_fim is None or mod_fim > mes_referencia_date) and (
                mod_ret is None or mod_ret > mes_referencia_date
            ):
                mods_ativas_vinc.append(r)

        registros_escolhidos = (
            mods_ativas_vinc if mods_ativas_vinc else [registros_vinculo[0]]
        )

        for dados in registros_escolhidos:
            apto, u_id, u_nome, _ = _resolver_unidade_efetiva(dados, mes_referencia_date)
            if apto and u_id is not None:
                cpf_limpo = dados["servidor_cpf"].strip()
                chave = (cpf_limpo, _normalizar_espacos(u_nome))
                if not any(
                    v["vinculo_id"] == dados["vinculo_id"]
                    for v in mapa_servidores_banco[chave]
                ):
                    mapa_servidores_banco[chave].append(dados)

                if not any(
                    v["vinculo_id"] == dados["vinculo_id"]
                    for v in mapa_vinculos_ativos_por_cpf[cpf_limpo]
                ):
                    mapa_vinculos_ativos_por_cpf[cpf_limpo].append(dados)

    itens_resolvidos = []
    itens_pendentes_sfr = []
    cpfs_para_verificar_sfr = set()

    # Passagem 1: Triagem e separação dos casos com 2+ vínculos
    for linha in df.itertuples(index=False):
        atraso_str = str(linha.Atraso).strip() if pd.notna(linha.Atraso) else "**:**"
        faltas_int = int(linha.Faltas) if pd.notna(linha.Faltas) else 0
        cargo_planilha_norm = _normalizar_espacos(getattr(linha, "Cargo", "")).upper()

        dados_servidor, _, _ = _buscar_vinculos_servidor_unidade(
            cpf=linha.CPF,
            unidade_planilha=linha.Unidade,
            mapa_servidores_banco=mapa_servidores_banco,
            mapa_vinculos_ativos_por_cpf=mapa_vinculos_ativos_por_cpf,
            mes_ref=mes_referencia_date,
            diagnostico_cpf_banco=diagnostico_cpf_banco,
        )

        if not dados_servidor:
            continue

        if len(dados_servidor) > 1:
            cargos_vinculos = [
                _normalizar_espacos(d.get("cargo_descricao")).upper()
                for d in dados_servidor
            ]
            cargos_distintos = len(set(cargos_vinculos)) > 1
            vinculos_cargo_correspondente = [
                d
                for d in dados_servidor
                if _normalizar_espacos(d.get("cargo_descricao")).upper()
                == cargo_planilha_norm
            ]

            if cargos_distintos and len(vinculos_cargo_correspondente) == 1:
                dados_servidor = vinculos_cargo_correspondente
            else:
                cpfs_para_verificar_sfr.add(linha.CPF)
                itens_pendentes_sfr.append({
                    "cpf": linha.CPF,
                    "atraso_str": atraso_str,
                    "faltas_int": faltas_int,
                    "candidatos": dados_servidor,
                })
                continue

        itens_resolvidos.append({
            "atraso_str": atraso_str,
            "faltas_int": faltas_int,
            "dados": dados_servidor[0],
        })

    # Consulta em lote no SFR para vínculos duplicados
    if cpfs_para_verificar_sfr:
        logging.info(
            f"Verificando {len(cpfs_para_verificar_sfr)} CPF(s) com múltiplos vínculos no SFR."
        )
        resultado_sfr = _verificar_vinculos_duplicados(list(cpfs_para_verificar_sfr))

        for item in itens_pendentes_sfr:
            candidatos = item["candidatos"]
            info_sfr = resultado_sfr.get(item["cpf"], {})
            vinculo_ativo_sfr = info_sfr.get("vinculo_ativo")

            if vinculo_ativo_sfr is not None:
                matches_sfr = [
                    d
                    for d in candidatos
                    if d.get("vinculo_num") is not None
                    and int(d["vinculo_num"]) == int(vinculo_ativo_sfr)
                ]
                if len(matches_sfr) == 1:
                    itens_resolvidos.append({
                        "atraso_str": item["atraso_str"],
                        "faltas_int": item["faltas_int"],
                        "dados": matches_sfr[0],
                    })

    # Passagem 2: Consolida separadamente por (vinculo_id, unidade_id)
    registros_consolidados = {}
    for item in itens_resolvidos:
        dados = item["dados"]
        _, u_id, _, coord_id = _resolver_unidade_efetiva(dados, mes_referencia_date)

        if u_id is None:
            continue

        chave_vinculo_unidade = (dados["vinculo_id"], u_id)
        registros_consolidados[chave_vinculo_unidade] = {
            "servidor_id": dados["servidor_id"],
            "vinculo_id": dados["vinculo_id"],
            "unidade_id": u_id,
            "coordenacao_regional_id": coord_id,
            "atraso": item["atraso_str"],
            "faltas": item["faltas_int"],
        }

    # 4. Grava diretamente no banco
    return _salvar_faltas_banco(mes_referencia, list(registros_consolidados.values()))


# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def buscar_faltas_e_atrasos() -> dict:
    """
    Baixa o relatório consolidado de faltas e atrasos no SFR, salva em
    PATH_FALTAS_ATRASOS, processa os dados, desempata vínculos duplicados
    e atualiza diretamente a tabela FaltasVinculo no banco.

    Returns:
        dict: Mensagem de sucesso e resumo da atualização.
    """
    logging.info("Extraindo faltas e atrasos consolidados.")

    with tempfile.TemporaryDirectory() as pasta_temp:
        resultado_download = _baixar_faltas_e_atrasos(pasta_temp)

        if "observacao" in resultado_download:
            raise Exception(
                f"Alerta no portal ao consultar faltas e atrasos: {resultado_download['observacao']}"
            )

        arquivo_baixado = resultado_download["arquivo"]

        os.makedirs(os.path.dirname(PATH_FALTAS_ATRASOS), exist_ok=True)
        shutil.move(arquivo_baixado, PATH_FALTAS_ATRASOS)

    logging.info("Processando planilha e atualizando banco de dados...")
    resumo = _processar_e_atualizar_faltas(PATH_FALTAS_ATRASOS)

    logging.info(
        "Faltas e atrasos atualizados com sucesso | "
        f"Mês: {resumo['mes_referencia']} | "
        f"Inseridos: {resumo['registros_inseridos']} | "
        f"Atualizados: {resumo['registros_atualizados']} | "
        f"Removidos: {resumo['registros_removidos_abono']}"
    )

    return {
        "message": (
            f"Faltas e atrasos atualizados com sucesso "
            f"(Inseridos: {resumo['registros_inseridos']}, "
            f"Atualizados: {resumo['registros_atualizados']}, "
            f"Removidos: {resumo['registros_removidos_abono']})."
        ),
        "ultima_atualizacao": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "resumo": resumo,
    }