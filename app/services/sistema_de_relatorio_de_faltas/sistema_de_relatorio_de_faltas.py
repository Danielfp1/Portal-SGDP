# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

# Imports padrão
import json
import os
import tempfile
import threading
import time
import uuid
from collections import defaultdict
from datetime import date
from io import BytesIO
import unicodedata

# Imports de terceiros
import pandas as pd
from sqlalchemy import func, or_
from sqlalchemy.orm import aliased

# Imports locais
from app.config.config import db
from app.models.base.Cargo import Cargo
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.models.base.Modulacao import Modulacao
from app.models.base.Servidor import Servidor
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_relatorio_de_faltas.FaltasVinculo import FaltasVinculo
from app.models.sistema_de_relatorio_de_faltas.HistoricoFaltas import HistoricoFaltas
from app.services.sistema_de_relatorio_de_faltas.verificar_vinculos_duplicados import (
    verificar_vinculos_duplicados,
)

# ==================================================================================================================================================================
# Services
# ==================================================================================================================================================================

def obter_dados_dashboard_faltas_service(
    coordenacoes_ids: list[int] | None = None,
) -> dict:
    """
    Busca os dados de faltas e histórico do maior mês de referência disponível
    na tabela e prepara as agregações para gráficos, filtros e listagem.
    """
    coordenacao_unica_id = (
        coordenacoes_ids[0]
        if (coordenacoes_ids is not None and len(coordenacoes_ids) == 1)
        else None
    )

    retorno_vazio = {
        "mes_referencia": None,
        "mes_referencia_corte": None,
        "coordenacao_filtrada_id": coordenacao_unica_id,
        "coordenacoes_restritas": coordenacoes_ids is not None,
        "resumo": {
            "total_faltas": 0,
            "servidores_com_falta": 0,
            "total_registros": 0,
            "total_unidades": 0,
        },
        "grafico_coordenacoes": [],
        "grafico_unidades": [],
        "historico_coordenacoes": [],
        "coordenacoes": [],
        "registros": [],
    }

    if coordenacoes_ids is not None and len(coordenacoes_ids) == 0:
        return retorno_vazio

    try:
        meses_disponiveis = (
            FaltasVinculo.query.with_entities(FaltasVinculo.mes_referencia)
            .distinct()
            .all()
        )

        mes_referencia = max(
            (m.mes_referencia for m in meses_disponiveis if m.mes_referencia),
            key=_chave_ordenacao_mes,
            default=None,
        )

        if not mes_referencia:
            return retorno_vazio

        mes_referencia_corte = _calcular_mes_corte(mes_referencia)
        mes_referencia_date = _calcular_mes_referencia_date(mes_referencia)

        filtros = [
            FaltasVinculo.mes_referencia == mes_referencia,
            or_(Vinculo.data_fim == None, Vinculo.data_fim > mes_referencia_date),
        ]

        if coordenacoes_ids is not None:
            filtros.append(CoordenacaoRegional.id.in_(coordenacoes_ids))

        # Faz o join diretamente pela unidade salva em FaltasVinculo (com fallback para Vinculo.unidade_id se nulo)
        unidade_join_cond = (
            func.coalesce(FaltasVinculo.unidade_id, Vinculo.unidade_id) == Unidade.id
        )

        dados_faltas = (
            FaltasVinculo.query.join(FaltasVinculo.vinculo)
            .join(Vinculo.servidor)
            .outerjoin(Vinculo.cargo)
            .join(Unidade, unidade_join_cond)
            .join(Unidade.coordenacao_regional)
            .where(*filtros)
            .with_entities(
                FaltasVinculo.id.label("falta_vinculo_id"),
                FaltasVinculo.atraso.label("atraso"),
                FaltasVinculo.falta.label("falta"),
                Servidor.nome.label("servidor_nome"),
                Servidor.cpf.label("servidor_cpf"),
                Vinculo.vinculo.label("vinculo_num"),
                Cargo.descricao.label("cargo_descricao"),
                Unidade.id.label("unidade_id"),
                Unidade.nome_analitico.label("unidade_nome"),
                Unidade.mdl.label("unidade_mdl"),
                Unidade.inep.label("unidade_inep"),
                CoordenacaoRegional.id.label("coordenacao_regional_id"),
                CoordenacaoRegional.nome.label("coordenacao_regional_nome"),
            )
            .distinct()
            .all()
        )

        filtros_historico = [HistoricoFaltas.mes_referencia == mes_referencia]
        if coordenacoes_ids is not None:
            filtros_historico.append(
                HistoricoFaltas.coordenacao_regional_id.in_(coordenacoes_ids)
            )

        dados_historico = (
            HistoricoFaltas.query.join(HistoricoFaltas.coordenacao_regional)
            .where(*filtros_historico)
            .with_entities(
                HistoricoFaltas.coordenacao_regional_id.label("coordenacao_id"),
                CoordenacaoRegional.nome.label("coordenacao_nome"),
                HistoricoFaltas.primeiro_registro.label("primeiro_registro"),
                HistoricoFaltas.atraso.label("atraso"),
                HistoricoFaltas.falta.label("falta"),
                HistoricoFaltas.num_servidores.label("num_servidores"),
                HistoricoFaltas.num_servidores_atraso.label(
                    "num_servidores_atraso"
                ),
                HistoricoFaltas.num_servidores_falta.label("num_servidores_falta"),
            )
            .all()
        )

        mapa_historico = {}
        for h in dados_historico:
            cid = h.coordenacao_id
            if cid not in mapa_historico:
                mapa_historico[cid] = {
                    "coordenacao_id": cid,
                    "coordenacao_nome": h.coordenacao_nome,
                    "inicial": None,
                    "atual": None,
                }

            atraso_limpo = (
                h.atraso.strip() if (h.atraso and "*" not in h.atraso) else "00:00"
            )
            min_atraso = _atraso_para_minutos(atraso_limpo)

            bloco = {
                "falta": int(h.falta or 0),
                "atraso": atraso_limpo,
                "atraso_minutos": min_atraso,
                "atraso_horas": round(min_atraso / 60, 2),
                "num_servidores": int(h.num_servidores or 0),
                "num_servidores_atraso": int(h.num_servidores_atraso or 0),
                "num_servidores_falta": int(h.num_servidores_falta or 0),
            }

            if h.primeiro_registro:
                mapa_historico[cid]["inicial"] = bloco
            else:
                mapa_historico[cid]["atual"] = bloco

        historico_coordenacoes = []
        bloco_zerado = {
            "falta": 0,
            "atraso": "00:00",
            "atraso_minutos": 0,
            "atraso_horas": 0.0,
            "num_servidores": 0,
            "num_servidores_atraso": 0,
            "num_servidores_falta": 0,
        }

        for item in mapa_historico.values():
            # Se houve apenas a 1ª carga no mês, espelha o inicial no atual
            if item["inicial"] is None and item["atual"] is not None:
                item["inicial"] = dict(item["atual"])
            elif item["atual"] is None and item["inicial"] is not None:
                item["atual"] = dict(item["inicial"])
            elif item["inicial"] is None and item["atual"] is None:
                item["inicial"] = dict(bloco_zerado)
                item["atual"] = dict(bloco_zerado)

            historico_coordenacoes.append(item)

        historico_coordenacoes.sort(
            key=lambda x: (x["inicial"]["falta"], x["atual"]["falta"]),
            reverse=True,
        )

        agg_coordenacao = defaultdict(
            lambda: {"id": None, "nome": "", "total_faltas": 0, "qtd_servidores": 0}
        )

        agg_unidade = defaultdict(
            lambda: {
                "id": None,
                "nome": "",
                "mdl": "",
                "eh_sede": False,
                "coordenacao_id": None,
                "coordenacao_nome": "",
                "total_faltas": 0,
                "qtd_servidores": 0,
            }
        )
        mapa_coordenacoes = {}

        registros = []
        total_faltas_geral = 0
        servidores_com_falta = 0

        for row in dados_faltas:
            qtd_falta = int(row.falta or 0)
            atraso_str = row.atraso or "00:00"
            atraso_min = _atraso_para_minutos(atraso_str)
            eh_sede = row.unidade_inep is None or str(row.unidade_inep).strip() == ""

            total_faltas_geral += qtd_falta
            if qtd_falta > 0:
                servidores_com_falta += 1

            coord = agg_coordenacao[row.coordenacao_regional_id]
            coord["id"] = row.coordenacao_regional_id
            coord["nome"] = row.coordenacao_regional_nome
            coord["total_faltas"] += qtd_falta
            if qtd_falta > 0:
                coord["qtd_servidores"] += 1

            unid = agg_unidade[row.unidade_id]
            unid["id"] = row.unidade_id
            unid["nome"] = row.unidade_nome
            unid["mdl"] = row.unidade_mdl or ""
            unid["eh_sede"] = eh_sede
            unid["coordenacao_id"] = row.coordenacao_regional_id
            unid["coordenacao_nome"] = row.coordenacao_regional_nome
            unid["total_faltas"] += qtd_falta
            if qtd_falta > 0:
                unid["qtd_servidores"] += 1

            if row.coordenacao_regional_id not in mapa_coordenacoes:
                mapa_coordenacoes[row.coordenacao_regional_id] = {
                    "id": row.coordenacao_regional_id,
                    "nome": row.coordenacao_regional_nome,
                    "tem_sede": False,
                    "tem_escolas": False,
                    "unidades": {},
                }

            if eh_sede:
                mapa_coordenacoes[row.coordenacao_regional_id]["tem_sede"] = True
            else:
                mapa_coordenacoes[row.coordenacao_regional_id]["tem_escolas"] = True

            mapa_coordenacoes[row.coordenacao_regional_id]["unidades"][
                row.unidade_id
            ] = {
                "id": row.unidade_id,
                "nome": row.unidade_nome,
                "mdl": row.unidade_mdl or "",
                "eh_sede": eh_sede,
            }

            registros.append({
                "servidor_nome": row.servidor_nome,
                "servidor_cpf": row.servidor_cpf,
                "vinculo_num": row.vinculo_num,
                "cargo_descricao": row.cargo_descricao or "Não informado",
                "unidade_id": row.unidade_id,
                "unidade_nome": row.unidade_nome,
                "unidade_mdl": row.unidade_mdl or "",
                "eh_sede": eh_sede,
                "coordenacao_regional_id": row.coordenacao_regional_id,
                "coordenacao_regional_nome": row.coordenacao_regional_nome,
                "atraso": atraso_str,
                "atraso_minutos": atraso_min,
                "falta": qtd_falta,
            })

        grafico_coordenacoes = sorted(
            agg_coordenacao.values(), key=lambda x: x["total_faltas"], reverse=True
        )
        grafico_unidades = sorted(
            agg_unidade.values(), key=lambda x: x["total_faltas"], reverse=True
        )

        coordenacoes_lista = []
        for coord_data in sorted(
            mapa_coordenacoes.values(), key=lambda x: x["nome"]
        ):
            unidades_ordenadas = sorted(
                coord_data["unidades"].values(), key=lambda u: u["nome"]
            )
            coordenacoes_lista.append({
                "id": coord_data["id"],
                "nome": coord_data["nome"],
                "tem_sede": coord_data["tem_sede"],
                "tem_escolas": coord_data["tem_escolas"],
                "unidades": unidades_ordenadas,
            })

        return {
            "mes_referencia": mes_referencia,
            "mes_referencia_corte": mes_referencia_corte,
            "coordenacao_filtrada_id": coordenacao_unica_id,
            "coordenacoes_restritas": coordenacoes_ids is not None,
            "resumo": {
                "total_faltas": total_faltas_geral,
                "servidores_com_falta": servidores_com_falta,
                "total_registros": len(registros),
                "total_unidades": len(agg_unidade),
            },
            "grafico_coordenacoes": grafico_coordenacoes,
            "grafico_unidades": grafico_unidades,
            "historico_coordenacoes": historico_coordenacoes,
            "coordenacoes": coordenacoes_lista,
            "registros": registros,
        }

    except Exception as e:
        print(f"Erro ao obter dados do dashboard de faltas: {str(e)}")
        return retorno_vazio


def _chave_ordenacao_mes(mes_ref: str) -> tuple[int, int]:
    """Converte 'MM/YYYY' em (ano, mes) para ordenação cronológica correta."""
    if not mes_ref or "/" not in mes_ref:
        return (0, 0)
    try:
        mes_str, ano_str = mes_ref.strip().split("/")
        return (int(ano_str), int(mes_str))
    except (ValueError, TypeError):
        return (0, 0)


# ==================================================================================================================================================================
# Funções Auxiliares
# ==================================================================================================================================================================


def _atraso_para_minutos(atraso_str: str) -> int:
    """Converte 'HH:MM' em minutos inteiros para permitir ordenação e métricas."""
    if not atraso_str or ":" not in atraso_str or "*" in atraso_str:
        return 0
    try:
        horas, minutos = map(int, atraso_str.strip().split(":"))
        return horas * 60 + minutos
    except ValueError:
        return 0


def _minutos_para_atraso(total_minutos: int) -> str:
    """Converte minutos inteiros de volta para o formato 'HH:MM' (ex: 646 -> '10:46')."""
    if not total_minutos or total_minutos <= 0:
        return "00:00"
    horas = total_minutos // 60
    minutos = total_minutos % 60
    return f"{horas:02d}:{minutos:02d}"


def _calcular_mes_corte(mes_ref: str):
    """Recebe 'MM/YYYY' e retorna 'MM/YYYY' referente a 2 meses depois."""
    if not mes_ref or "/" not in mes_ref:
        return None
    try:
        mes_str, ano_str = mes_ref.strip().split("/")
        mes = int(mes_str)
        ano = int(ano_str)

        mes_corte = mes + 2
        ano_corte = ano
        if mes_corte > 12:
            mes_corte -= 12
            ano_corte += 1

        return f"05/{mes_corte:02d}/{ano_corte}"
    except (ValueError, TypeError):
        return None


def _calcular_mes_referencia_date(mes_ref: str):
    if not mes_ref or "/" not in mes_ref:
        return None
    try:
        mes_str, ano_str = mes_ref.strip().split("/")
        mes = int(mes_str)
        ano = int(ano_str)

        mes_date = date.today()
        mes_date = mes_date.replace(year=ano, month=mes, day=1)

        return mes_date
    except (ValueError, TypeError):
        return None


def _normalizar_espacos(texto: str) -> str:
    """Remove espaços nas pontas e reduz múltiplos espaços/quebras internos a um único espaço."""
    if not texto or pd.isna(texto):
        return ""
    return " ".join(str(texto).split())


def _resolver_unidade_efetiva(
    dados, mes_ref: date
) -> tuple[bool, int | None, str | None, str | None, int | None, str | None, str]:
    """
    Determina se o registro possui modulação ativa; caso contrário, faz fallback para Vinculo.unidade_id.
    Retorna: (apto, unidade_id, unidade_nome, unidade_mdl, coord_id, coord_nome, origem_unidade)
    """
    modulacao_ativa = (
        dados.modulacao_id is not None
        and (dados.mod_data_fim is None or dados.mod_data_fim > mes_ref)
        and (dados.mod_data_retirada is None or dados.mod_data_retirada > mes_ref)
    )

    if modulacao_ativa and dados.mod_unidade_id is not None:
        return (
            True,
            dados.mod_unidade_id,
            dados.mod_unidade_nome,
            dados.mod_unidade_mdl,
            dados.mod_coord_id,
            dados.mod_coord_nome,
            "MODULACAO",
        )

    if dados.vinc_unidade_id is not None:
        return (
            True,
            dados.vinc_unidade_id,
            dados.vinc_unidade_nome,
            dados.vinc_unidade_mdl,
            dados.vinc_coord_id,
            dados.vinc_coord_nome,
            "VINCULO_FALLBACK",
        )

    return False, None, None, None, None, None, "SEM_UNIDADE"


def _buscar_vinculos_servidor_unidade(
    cpf: str,
    unidade_planilha: str,
    mapa_servidores_banco: dict,
    mapa_vinculos_ativos_por_cpf: dict,
    mes_ref: date,
    diagnostico_cpf_banco: dict,
) -> tuple[list, bool, bool]:
    """
    Busca vínculos aptos do servidor:
    1) Match exato por (CPF, Unidade normalizada)
    2) Fallback por prefixo (unidade truncada na planilha)
    3) Fallback geral por CPF: retorna todos os vínculos ativos do servidor mesmo em outra unidade
    Retorna: (lista_dados_servidor, houve_match_por_truncamento, houve_divergencia_unidade)
    """
    chave_exata = (cpf, unidade_planilha)
    exatos = mapa_servidores_banco.get(chave_exata, [])
    if exatos:
        return exatos, False, False

    # 2) Fallback por prefixo (ex: limite de 70 chars)
    if len(unidade_planilha) >= 30:
        candidatos_por_unidade = defaultdict(list)
        for dados in diagnostico_cpf_banco.get(cpf, []):
            vinculo_ativo = dados.vinculo_id is not None and (
                dados.vinculo_data_fim is None or dados.vinculo_data_fim > mes_ref
            )
            if not vinculo_ativo:
                continue

            apto, u_id, u_nome, _, _, _, _ = _resolver_unidade_efetiva(dados, mes_ref)
            if not apto or u_id is None:
                continue

            nome_banco_norm = _normalizar_espacos(u_nome)
            if nome_banco_norm.startswith(unidade_planilha):
                if not any(
                    v.vinculo_id == dados.vinculo_id
                    for v in candidatos_por_unidade[nome_banco_norm]
                ):
                    candidatos_por_unidade[nome_banco_norm].append(dados)

        if len(candidatos_por_unidade) == 1:
            unica_unidade_encontrada = next(iter(candidatos_por_unidade.values()))
            return unica_unidade_encontrada, True, False

    # 3) Fallback geral: busca os vínculos ativos do CPF mesmo que a unidade seja diferente
    vinculos_cpf = mapa_vinculos_ativos_por_cpf.get(cpf, [])
    if vinculos_cpf:
        return vinculos_cpf, False, True

    return [], False, False


# ==================================================================================================================================================================
# Atualização da Tabela
# ==================================================================================================================================================================


def atualizar_tabela_service(caminho_arquivo: str, job_id: str | None = None) -> dict:
    """
    Atualiza a tabela FaltasVinculo (separando registros por vinculo_id + unidade_id)
    e registra o consolidado por coordenação na tabela HistoricoFaltas.
    """
    try:
        verificar_cancelamento_job(job_id)
        atualizar_progresso_job(job_id, 5, "Lendo cabeçalho e mês de referência...")

        # 1. Busca mês de referência
        df_topo = pd.read_excel(caminho_arquivo, engine="xlrd", nrows=0)
        mes_referencia = str(df_topo.columns[1]).strip()

        # 2. Verifica antes da carga se já existe algum registro para este mês de referência
        primeiro_registro = not (
            FaltasVinculo.query.filter_by(mes_referencia=mes_referencia).first()
            is not None
        )

        verificar_cancelamento_job(job_id)
        atualizar_progresso_job(job_id, 12, "Carregando linhas da planilha...")

        # 3. Lê e limpa os dados da planilha
        df = pd.read_excel(
            caminho_arquivo, engine="xlrd", skiprows=1, dtype={"CPF": str}
        )
        df = df.dropna(subset=["CPF"]).copy()

        df["CPF"] = df["CPF"].str.strip()
        df["Unidade"] = df["Unidade"].apply(_normalizar_espacos)

        servidores_agrupados = {}
        mes_referencia_date = _calcular_mes_referencia_date(mes_referencia)

        cpfs_unicos = df["CPF"].unique().tolist()
        total_cpfs = len(cpfs_unicos)

        mapa_servidores_banco = defaultdict(list)
        mapa_vinculos_ativos_por_cpf = defaultdict(list)
        diagnostico_cpf_banco = defaultdict(list)

        UnidadeMod = aliased(Unidade)
        CoordMod = aliased(CoordenacaoRegional)
        UnidadeVinc = aliased(Unidade)
        CoordVinc = aliased(CoordenacaoRegional)

        tamanho_lote = 500
        for i in range(0, total_cpfs, tamanho_lote):
            verificar_cancelamento_job(job_id)

            lote_cpfs = cpfs_unicos[i : i + tamanho_lote]
            pct = 15 + int(
                (min(i + tamanho_lote, total_cpfs) / max(total_cpfs, 1)) * 30
            )
            atualizar_progresso_job(
                job_id,
                pct,
                f"Consultando vínculos no banco ({min(i + tamanho_lote, total_cpfs):,}/{total_cpfs:,} CPFs)...".replace(
                    ",", "."
                ),
            )

            resultados_completos_lote = (
                Servidor.query.outerjoin(Servidor.vinculos)
                .outerjoin(Vinculo.cargo)
                .outerjoin(Vinculo.modulacoes)
                .outerjoin(UnidadeMod, Modulacao.unidade_id == UnidadeMod.id)
                .outerjoin(CoordMod, UnidadeMod.coordenacao_regional_id == CoordMod.id)
                .outerjoin(UnidadeVinc, Vinculo.unidade_id == UnidadeVinc.id)
                .outerjoin(CoordVinc, UnidadeVinc.coordenacao_regional_id == CoordVinc.id)
                .where(Servidor.cpf.in_(lote_cpfs))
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
                    UnidadeMod.mdl.label("mod_unidade_mdl"),
                    CoordMod.id.label("mod_coord_id"),
                    CoordMod.nome.label("mod_coord_nome"),
                    UnidadeVinc.id.label("vinc_unidade_id"),
                    UnidadeVinc.nome_folha.label("vinc_unidade_nome"),
                    UnidadeVinc.mdl.label("vinc_unidade_mdl"),
                    CoordVinc.id.label("vinc_coord_id"),
                    CoordVinc.nome.label("vinc_coord_nome"),
                )
            ).all()

            linhas_por_vinculo = defaultdict(list)
            for dados in resultados_completos_lote:
                cpf_limpo = dados.servidor_cpf.strip()
                diagnostico_cpf_banco[cpf_limpo].append(dados)

                vinculo_ativo = dados.vinculo_id is not None and (
                    dados.vinculo_data_fim is None
                    or dados.vinculo_data_fim > mes_referencia_date
                )
                if vinculo_ativo:
                    linhas_por_vinculo[dados.vinculo_id].append(dados)

            for vinculo_id, registros_vinculo in linhas_por_vinculo.items():
                mods_ativas_vinc = [
                    r
                    for r in registros_vinculo
                    if r.modulacao_id is not None
                    and (r.mod_data_fim is None or r.mod_data_fim > mes_referencia_date)
                    and (
                        r.mod_data_retirada is None
                        or r.mod_data_retirada > mes_referencia_date
                    )
                    and r.mod_unidade_id is not None
                ]

                registros_escolhidos = (
                    mods_ativas_vinc if mods_ativas_vinc else [registros_vinculo[0]]
                )

                for dados in registros_escolhidos:
                    apto, u_id, u_nome, _, _, _, _ = _resolver_unidade_efetiva(
                        dados, mes_referencia_date
                    )
                    if apto and u_id is not None:
                        cpf_limpo = dados.servidor_cpf.strip()
                        chave = (cpf_limpo, _normalizar_espacos(u_nome))
                        if not any(
                            v.vinculo_id == dados.vinculo_id
                            for v in mapa_servidores_banco[chave]
                        ):
                            mapa_servidores_banco[chave].append(dados)

                        if not any(
                            v.vinculo_id == dados.vinculo_id
                            for v in mapa_vinculos_ativos_por_cpf[cpf_limpo]
                        ):
                            mapa_vinculos_ativos_por_cpf[cpf_limpo].append(dados)

        verificar_cancelamento_job(job_id)
        atualizar_progresso_job(
            job_id, 48, "Cruzando registros e identificando vínculos..."
        )

        itens_resolvidos = []
        itens_pendentes_sfr = []
        cpfs_para_verificar_sfr = set()

        # --- PASSAGEM 1: Triagem e separação dos casos com 2+ vínculos na mesma unidade ---
        total_linhas = len(df)
        for idx, linha in enumerate(df.itertuples(index=False), start=1):
            if idx % 1000 == 0:
                verificar_cancelamento_job(job_id)
                pct = 48 + int((idx / max(total_linhas, 1)) * 12)
                atualizar_progresso_job(
                    job_id,
                    pct,
                    f"Analisando registros ({idx:,}/{total_linhas:,})...".replace(
                        ",", "."
                    ),
                )

            atraso_str = (
                str(linha.Atraso).strip() if pd.notna(linha.Atraso) else "**:**"
            )
            faltas_int = int(linha.Faltas) if pd.notna(linha.Faltas) else 0
            cargo_planilha_norm = _normalizar_espacos(
                getattr(linha, "Cargo", "")
            ).upper()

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

            # Se houver 2 ou mais vínculos candidatos, tenta desempatar primeiro pelo cargo
            if len(dados_servidor) > 1:
                cargos_vinculos = [
                    _normalizar_espacos(d.cargo_descricao).upper()
                    for d in dados_servidor
                ]
                cargos_distintos = len(set(cargos_vinculos)) > 1
                vinculos_cargo_correspondente = [
                    d
                    for d in dados_servidor
                    if _normalizar_espacos(d.cargo_descricao).upper()
                    == cargo_planilha_norm
                ]

                if cargos_distintos and len(vinculos_cargo_correspondente) == 1:
                    dados_servidor = vinculos_cargo_correspondente
                else:
                    cpfs_para_verificar_sfr.add(linha.CPF)
                    itens_pendentes_sfr.append({
                        "linha": linha,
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

        # --- CONSULTA EM LOTE NO SFR PARA OS VÍNCULOS DUPLICADOS ---
        if cpfs_para_verificar_sfr:
            verificar_cancelamento_job(job_id)
            atualizar_progresso_job(
                job_id,
                62,
                f"Consultando {len(cpfs_para_verificar_sfr)} CPF(s) com múltiplos vínculos no SFR...",
            )

            resultado_sfr = (
                verificar_vinculos_duplicados(list(cpfs_para_verificar_sfr)) or {}
            )

            for item in itens_pendentes_sfr:
                linha = item["linha"]
                candidatos = item["candidatos"]

                info_sfr = resultado_sfr.get(linha.CPF, {})
                vinculo_ativo_sfr = info_sfr.get("vinculo_ativo")

                if vinculo_ativo_sfr is not None:
                    matches_sfr = [
                        d
                        for d in candidatos
                        if d.vinculo_num is not None
                        and int(d.vinculo_num) == int(vinculo_ativo_sfr)
                    ]
                    if len(matches_sfr) == 1:
                        itens_resolvidos.append({
                            "atraso_str": item["atraso_str"],
                            "faltas_int": item["faltas_int"],
                            "dados": matches_sfr[0],
                        })

        # --- PASSAGEM 2: Consolida separadamente por (vinculo_id, unidade_id) ---
        for item in itens_resolvidos:
            atraso_str = item["atraso_str"]
            faltas_int = item["faltas_int"]
            dados = item["dados"]

            _, u_id, u_nome, u_mdl, coord_id, coord_nome, _ = (
                _resolver_unidade_efetiva(dados, mes_referencia_date)
            )

            if u_id is None:
                continue

            chave_vinculo_unidade = (dados.vinculo_id, u_id)

            vinculo_unidade_info = {
                "vinculo_id": dados.vinculo_id,
                "vinculo_num": dados.vinculo_num,
                "cargo_descricao": dados.cargo_descricao,
                "unidade_id": u_id,
                "unidade_nome": u_nome,
                "unidade_mdl": u_mdl,
                "coordenacao_regional_id": coord_id,
                "coordenacao_regional_nome": coord_nome,
                "atraso": atraso_str,
                "faltas": faltas_int,
            }

            if dados.servidor_id not in servidores_agrupados:
                servidores_agrupados[dados.servidor_id] = {
                    "servidor_nome": dados.servidor_nome,
                    "servidor_cpf": dados.servidor_cpf,
                    "vinculos_unidades": {},
                }

            # Armazena separadamente por (vinculo_id, unidade_id) sem somar unidades diferentes
            servidores_agrupados[dados.servidor_id]["vinculos_unidades"][
                chave_vinculo_unidade
            ] = vinculo_unidade_info

        verificar_cancelamento_job(job_id)
        atualizar_progresso_job(
            job_id, 72, "Sincronizando faltas e abonos no banco de dados..."
        )

        # 4. Sincroniza FaltasVinculo usando a chave composta (vinculo_id, unidade_id)
        registros_existentes_mes = FaltasVinculo.query.filter_by(
            mes_referencia=mes_referencia
        ).all()
        mapa_registros_banco = {
            (reg.vinculo_id, reg.unidade_id): reg
            for reg in registros_existentes_mes
        }

        chaves_presentes_planilha = set()
        inseridos = 0
        atualizados = 0
        removidos = 0

        for contador_srv, (servidor_id, info_servidor) in enumerate(
            servidores_agrupados.items(), start=1
        ):
            if contador_srv % 500 == 0:
                verificar_cancelamento_job(job_id)

            for chave_vu, dados_vu in info_servidor["vinculos_unidades"].items():
                chaves_presentes_planilha.add(chave_vu)
                registro_existente = mapa_registros_banco.get(chave_vu)

                if registro_existente:
                    registro_existente.atraso = dados_vu["atraso"]
                    registro_existente.falta = dados_vu["faltas"]
                    atualizados += 1
                else:
                    novo_registro = FaltasVinculo(
                        vinculo_id=dados_vu["vinculo_id"],
                        unidade_id=dados_vu["unidade_id"],
                        mes_referencia=mes_referencia,
                        atraso=dados_vu["atraso"],
                        falta=dados_vu["faltas"],
                    )
                    db.session.add(novo_registro)
                    inseridos += 1

        verificar_cancelamento_job(job_id)

        # Apaga registros de (vinculo_id, unidade_id) que estavam no banco para este mês mas não vieram mais (abonados)
        for chave_banco, reg_banco in mapa_registros_banco.items():
            if chave_banco not in chaves_presentes_planilha:
                db.session.delete(reg_banco)
                removidos += 1

        verificar_cancelamento_job(job_id)
        atualizar_progresso_job(
            job_id, 88, "Consolidando histórico por Coordenação Regional..."
        )

        # 5. Agrega atrasos, faltas e servidores únicos por Coordenação Regional
        agregado_coordenacoes = defaultdict(
            lambda: {
                "atraso_minutos": 0,
                "falta": 0,
                "servidores_ids": set(),
                "servidores_atraso_ids": set(),
                "servidores_falta_ids": set(),
            }
        )

        for servidor_id, info_servidor in servidores_agrupados.items():
            for _, dados_vu in info_servidor["vinculos_unidades"].items():
                coord_id = dados_vu["coordenacao_regional_id"]
                if not coord_id:
                    continue

                min_atraso = _atraso_para_minutos(dados_vu["atraso"])
                qtd_falta = int(dados_vu["faltas"] or 0)

                agregado_coordenacoes[coord_id]["atraso_minutos"] += min_atraso
                agregado_coordenacoes[coord_id]["falta"] += qtd_falta

                if min_atraso > 0:
                    agregado_coordenacoes[coord_id]["servidores_atraso_ids"].add(
                        servidor_id
                    )

                if qtd_falta > 0:
                    agregado_coordenacoes[coord_id]["servidores_falta_ids"].add(
                        servidor_id
                    )

                if min_atraso > 0 or qtd_falta > 0:
                    agregado_coordenacoes[coord_id]["servidores_ids"].add(
                        servidor_id
                    )

        # 6. Atualiza a tabela HistoricoFaltas conforme o estágio da carga no mês
        if primeiro_registro:
            for coord_id, totais in agregado_coordenacoes.items():
                novo_historico_inicial = HistoricoFaltas(
                    coordenacao_regional_id=coord_id,
                    mes_referencia=mes_referencia,
                    primeiro_registro=True,
                    atraso=_minutos_para_atraso(totais["atraso_minutos"]),
                    falta=totais["falta"],
                    num_servidores=len(totais["servidores_ids"]),
                    num_servidores_atraso=len(totais["servidores_atraso_ids"]),
                    num_servidores_falta=len(totais["servidores_falta_ids"]),
                )
                db.session.add(novo_historico_inicial)
        else:
            coords_no_historico = {
                h.coordenacao_regional_id
                for h in HistoricoFaltas.query.filter_by(
                    mes_referencia=mes_referencia
                ).all()
            }
            todas_coordenacoes_ids = (
                set(agregado_coordenacoes.keys()) | coords_no_historico
            )

            for coord_id in todas_coordenacoes_ids:
                totais = agregado_coordenacoes.get(
                    coord_id,
                    {
                        "atraso_minutos": 0,
                        "falta": 0,
                        "servidores_ids": set(),
                        "servidores_atraso_ids": set(),
                        "servidores_falta_ids": set(),
                    },
                )
                atraso_somado = _minutos_para_atraso(totais["atraso_minutos"])
                falta_somada = totais["falta"]
                servidores_somados = len(totais["servidores_ids"])
                servidores_atraso_somados = len(totais["servidores_atraso_ids"])
                servidores_falta_somados = len(totais["servidores_falta_ids"])

                historico_atual = HistoricoFaltas.query.filter_by(
                    coordenacao_regional_id=coord_id,
                    mes_referencia=mes_referencia,
                    primeiro_registro=False,
                ).first()

                if historico_atual:
                    historico_atual.atraso = atraso_somado
                    historico_atual.falta = falta_somada
                    historico_atual.num_servidores = servidores_somados
                    historico_atual.num_servidores_atraso = (
                        servidores_atraso_somados
                    )
                    historico_atual.num_servidores_falta = servidores_falta_somados
                else:
                    novo_historico_atual = HistoricoFaltas(
                        coordenacao_regional_id=coord_id,
                        mes_referencia=mes_referencia,
                        primeiro_registro=False,
                        atraso=atraso_somado,
                        falta=falta_somada,
                        num_servidores=servidores_somados,
                        num_servidores_atraso=servidores_atraso_somados,
                        num_servidores_falta=servidores_falta_somados,
                    )
                    db.session.add(novo_historico_atual)

        # Último checkpoint imediatamente antes do commit definitivo
        verificar_cancelamento_job(job_id)
        atualizar_progresso_job(job_id, 96, "Gravando alterações no SQL Server...")

        db.session.commit()

        return {
            "status": "sucesso",
            "mes_referencia": mes_referencia,
            "primeiro_registro_mes": primeiro_registro,
            "registros_inseridos": inseridos,
            "registros_atualizados": atualizados,
            "registros_removidos_abono": removidos,
        }

    except AtualizacaoCanceladaException:
        db.session.rollback()
        raise

    except Exception as e:
        db.session.rollback()
        raise RuntimeError(f"Erro ao atualizar tabela de faltas: {str(e)}") from e


# ==================================================================================================================================================================
# Gerenciamento de Jobs em Background e Cancelamento
# ==================================================================================================================================================================


class AtualizacaoCanceladaException(Exception):
    """Exceção levantada quando o usuário interrompe a atualização em andamento."""

    pass


_JOBS_LOCK = threading.Lock()
_DIR_JOBS = os.path.join(tempfile.gettempdir(), "sfr_jobs_atualizacao")
os.makedirs(_DIR_JOBS, exist_ok=True)


def _caminho_job(job_id: str) -> str:
    # Evita path traversal garantindo apenas caracteres seguros
    seguro = "".join(c for c in job_id if c.isalnum() or c == "-")
    return os.path.join(_DIR_JOBS, f"{seguro}.json")


def _salvar_job_disco(job_id: str, dados: dict) -> None:
    destino = _caminho_job(job_id)
    tmp = f"{destino}.{threading.get_ident()}.tmp"

    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False)

    os.replace(tmp, destino)  # Operação atômica no Linux e Windows


def registrar_job_atualizacao(usuario_id: int) -> str:
    job_id = str(uuid.uuid4())
    dados = {
        "job_id": job_id,
        "usuario_id": usuario_id,
        "status": "processando",
        "progresso": 0,
        "mensagem": "Iniciando leitura da planilha...",
        "cancelar": False,
        "resultado": None,
        "erro": None,
        "atualizado_em": time.time(),
    }

    with _JOBS_LOCK:
        _salvar_job_disco(job_id, dados)

    return job_id


def obter_status_job(job_id: str) -> dict | None:
    caminho = _caminho_job(job_id)

    if not os.path.exists(caminho):
        return None

    try:
        with open(caminho, "r", encoding="utf-8") as f:
            return json.load(f)

    except (OSError, json.JSONDecodeError):
        return None


def atualizar_progresso_job(
    job_id: str | None, progresso: int, mensagem: str
) -> None:
    if not job_id:
        return

    with _JOBS_LOCK:
        job = obter_status_job(job_id)

        if job and job["status"] == "processando":
            job["progresso"] = max(0, min(100, int(progresso)))
            job["mensagem"] = mensagem
            job["atualizado_em"] = time.time()
            _salvar_job_disco(job_id, job)


def solicitar_cancelamento_job(job_id: str) -> bool:
    with _JOBS_LOCK:
        job = obter_status_job(job_id)

        if not job:
            return False

        if job["status"] == "processando":
            job["cancelar"] = True
            job["mensagem"] = "Cancelando operação e revertendo alterações no banco..."
            job["atualizado_em"] = time.time()
            _salvar_job_disco(job_id, job)
        return True


def verificar_cancelamento_job(job_id: str | None) -> None:
    if not job_id:
        return
    job = obter_status_job(job_id)

    if job and job.get("cancelar"):
        raise AtualizacaoCanceladaException(
            "A atualização da tabela de faltas foi interrompida pelo usuário."
        )


def _finalizar_job_disco(job_id: str, atualizacoes: dict) -> None:
    """Lê o estado atual do job no disco, aplica os campos finais e salva atomicamente."""
    with _JOBS_LOCK:
        job = obter_status_job(job_id) or {"job_id": job_id}
        job.update(atualizacoes)
        job["atualizado_em"] = time.time()
        _salvar_job_disco(job_id, job)


def executar_atualizacao_background(
    app, job_id: str, caminho_arquivo: str
) -> None:
    """Executa a atualização dentro do app_context do Flask e remove o arquivo temporário ao final."""
    with app.app_context():
        try:
            resultado = atualizar_tabela_service(caminho_arquivo, job_id=job_id)
            _finalizar_job_disco(
                job_id,
                {
                    "status": "concluido",
                    "progresso": 100,
                    "mensagem": "Atualização concluída com sucesso!",
                    "resultado": resultado,
                },
            )

        except AtualizacaoCanceladaException as e:
            _finalizar_job_disco(
                job_id,
                {
                    "status": "cancelado",
                    "mensagem": str(e),
                },
            )

        except Exception as e:
            _finalizar_job_disco(
                job_id,
                {
                    "status": "erro",
                    "erro": str(e),
                    "mensagem": f"Falha ao atualizar a planilha de faltas: {str(e)}",
                },
            )

        finally:
            db.session.remove()

            # Limpa os arquivos antigos para não acumular lixo no tmp
            for nome_arquivo in os.listdir(_DIR_JOBS):
                if not nome_arquivo.endswith(".json"):
                    continue
                caminho = os.path.join(_DIR_JOBS, nome_arquivo)

                if (time.time() - os.path.getmtime(caminho)) > 3600:
                    try:
                        os.remove(caminho)
                    except OSError:
                        pass

            if caminho_arquivo and os.path.exists(caminho_arquivo):
                try:
                    os.remove(caminho_arquivo)
                except OSError:
                    pass


# ==================================================================================================================================================================
# Exportar Dados
# ==================================================================================================================================================================

def gerar_excel_dashboard_faltas_service(coordenacoes_restritas_ids: list[int] | None = None, filtros_ui: dict | None = None) -> tuple[BytesIO, str]:
    """
    Reaproveita obter_dados_dashboard_faltas_service, aplica os mesmos filtros
    ativos na interface e gera um arquivo Excel (.xlsx) contendo o resumo dos
    filtros aplicados no topo seguido da tabela filtrada.
    """
    filtros_ui = filtros_ui or {}
    dados_bi = obter_dados_dashboard_faltas_service(coordenacoes_ids=coordenacoes_restritas_ids)

    mes_referencia = dados_bi.get("mes_referencia") or "Sem_Registros"
    registros = dados_bi.get("registros") or []

    coord_id = str(filtros_ui.get("coordenacao_id") or "").strip()
    modo_coord = str(filtros_ui.get("modo_coordenacao") or "todos").strip()
    unidade_id = str(filtros_ui.get("unidade_id") or "").strip()
    termo_busca = str(filtros_ui.get("busca") or "").strip()
    termo_norm = _normalizar_texto_busca(termo_busca)

    apenas_atraso = bool(filtros_ui.get("apenas_atraso"))
    apenas_falta = bool(filtros_ui.get("apenas_falta"))
    so_atraso = bool(filtros_ui.get("so_atraso"))
    so_falta = bool(filtros_ui.get("so_falta"))

    # 1. Filtra por localização e termo de busca (mesma lógica de baseFiltrados no JS)
    base_filtrados = []
    for r in registros:
        if coord_id and str(r.get("coordenacao_regional_id")) != coord_id:
            continue
        if modo_coord == "escolas" and r.get("eh_sede"):
            continue
        if modo_coord == "sede" and not r.get("eh_sede"):
            continue
        if unidade_id and str(r.get("unidade_id")) != unidade_id:
            continue

        if termo_busca:
            match_nome = termo_norm in _normalizar_texto_busca(r.get("servidor_nome"))
            match_cpf = termo_busca.lower() in str(r.get("servidor_cpf") or "").lower()
            match_vinculo = termo_busca.lower() in str(r.get("vinculo_num") or "").lower()
            if not (match_nome or match_cpf or match_vinculo):
                continue

        base_filtrados.append(r)

    # 2. Filtra por ocorrência de atraso/falta (mesma lógica de filtrados no JS)
    filtrados = []
    for r in base_filtrados:
        tem_atraso = (r.get("atraso_minutos") or 0) > 0
        tem_falta = (r.get("falta") or 0) > 0

        if so_atraso:
            if not (tem_atraso and not tem_falta):
                continue
        elif so_falta:
            if not (tem_falta and not tem_atraso):
                continue
        elif apenas_atraso and apenas_falta:
            if not (tem_atraso or tem_falta):
                continue
        elif apenas_atraso:
            if not tem_atraso:
                continue
        elif apenas_falta:
            if not tem_falta:
                continue

        filtrados.append(r)

    # Ordena alfabeticamente pelo nome do servidor (igual à tabela na tela)
    filtrados.sort(key=lambda r: _normalizar_texto_busca(r.get("servidor_nome")))

    # 3. Monta descrição legível dos filtros utilizados
    label_coord = str(filtros_ui.get("coordenacao_label") or "").strip()
    if not label_coord:
        if coord_id:
            coord_encontrada = next(
                (c for c in dados_bi.get("coordenacoes", []) if str(c["id"]) == coord_id),
                None,
            )
            label_coord = coord_encontrada["nome"] if coord_encontrada else f"ID {coord_id}"
        else:
            label_coord = "Todas as Coordenações"

    mapa_modos = {
        "todos": "Todas as unidades (Sede e Escolas)",
        "sede": "Somente Sede",
        "escolas": "Somente Escolas",
    }
    label_modo = mapa_modos.get(modo_coord, modo_coord)

    label_unidade = str(filtros_ui.get("unidade_label") or "").strip()
    if not label_unidade:
        label_unidade = "Todas as unidades" if not unidade_id else f"ID {unidade_id}"

    filtros_ocorrencia = []
    if so_atraso:
        filtros_ocorrencia.append("Somente servidores só com atraso")
    elif so_falta:
        filtros_ocorrencia.append("Somente servidores só com falta")
    else:
        if apenas_atraso:
            filtros_ocorrencia.append("Servidores com atrasos")
        if apenas_falta:
            filtros_ocorrencia.append("Servidores com faltas")
    texto_ocorrencia = ", ".join(filtros_ocorrencia) if filtros_ocorrencia else "Todos (com atraso ou falta)"

    total_faltas_exportadas = sum(int(r.get("falta") or 0) for r in filtrados)
    total_unidades_exportadas = len({r.get("unidade_id") for r in filtrados if r.get("unidade_id")})

    linhas_metadados = [
        ("Relatório", "Painel de Faltas e Atrasos (SFR)"),
        ("Mês de Referência Desconto", mes_referencia),
        ("Filtro — Coordenação Regional", label_coord),
        ("Filtro — Tipo de Unidade", label_modo),
        ("Filtro — Unidade", label_unidade),
        ("Filtro — Busca por Servidor", termo_busca if termo_busca else "Nenhum"),
        ("Filtro — Ocorrência", texto_ocorrencia),
        ("Total de Registros Exportados", len(filtrados)),
        ("Total de Unidades nos Registros", total_unidades_exportadas),
        ("Soma de Faltas nos Registros", total_faltas_exportadas),
    ]

    # 4. Monta o DataFrame da tabela principal
    linhas_tabela = [
        {
            "Coordenação Regional": r.get("coordenacao_regional_nome") or "",
            "MDL": r.get("unidade_mdl") or "",
            "Unidade": r.get("unidade_nome") or "",
            "Servidor": r.get("servidor_nome") or "",
            "CPF": r.get("servidor_cpf") or "",
            "Cargo": r.get("cargo_descricao") or "Não informado",
            "Vínculo": r.get("vinculo_num") if r.get("vinculo_num") is not None else "",
            "Atrasos": r.get("atraso") or "00:00",
            "Faltas": int(r.get("falta") or 0),
        }
        for r in filtrados
    ]

    colunas = [
        "Coordenação Regional",
        "MDL",
        "Unidade",
        "Servidor",
        "CPF",
        "Cargo",
        "Vínculo",
        "Atrasos",
        "Faltas",
    ]
    df_export = pd.DataFrame(linhas_tabela, columns=colunas)

    # 5. Gera o arquivo Excel com formatação via openpyxl
    output = BytesIO()
    linha_inicio_tabela = len(linhas_metadados) + 2  # 1-indexed no openpyxl (deixa 1 linha em branco)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_export.to_excel(
            writer,
            sheet_name="Relatorio_Faltas",
            index=False,
            startrow=linha_inicio_tabela - 1,
        )

        ws = writer.sheets["Relatorio_Faltas"]

        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

        thin_side = Side(style="thin", color="D0D7DE")
        borda = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

        fill_meta_label = PatternFill(start_color="F1F3F5", end_color="F1F3F5", fill_type="solid")
        fill_header = PatternFill(start_color="198754", end_color="198754", fill_type="solid")
        font_bold = Font(bold=True, color="212529")
        font_header = Font(bold=True, color="FFFFFF")

        # Escreve o bloco de filtros aplicados no topo da planilha
        for idx_meta, (chave, valor) in enumerate(linhas_metadados, start=1):
            cell_chave = ws.cell(row=idx_meta, column=1, value=chave)
            cell_valor = ws.cell(row=idx_meta, column=2, value=valor)

            cell_chave.font = font_bold
            cell_chave.fill = fill_meta_label
            cell_chave.border = borda
            cell_valor.border = borda
            cell_valor.alignment = Alignment(horizontal="left")

        # Estiliza o cabeçalho da tabela de dados
        for col_idx in range(1, len(colunas) + 1):
            cell = ws.cell(row=linha_inicio_tabela, column=col_idx)
            cell.fill = fill_header
            cell.font = font_header
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = borda

        # Formata células de dados (CPF como texto e alinhamentos)
        for row_idx in range(linha_inicio_tabela + 1, linha_inicio_tabela + 1 + len(df_export)):
            for col_idx in range(1, len(colunas) + 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.border = borda
                if col_idx in (2, 5, 7, 8, 9):  # MDL, CPF, Vínculo, Atrasos, Faltas
                    cell.alignment = Alignment(horizontal="center")
                if col_idx == 5:  # Garante preservação de zeros à esquerda no CPF
                    cell.number_format = "@"

        # Ajusta largura automática das colunas
        for col in ws.columns:
            col_letter = col[0].column_letter
            max_len = 0
            for cell in col:
                val_str = str(cell.value or "")
                if len(val_str) > max_len:
                    max_len = len(val_str)
            ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 55)

        ws.freeze_panes = f"A{linha_inicio_tabela + 1}"

    output.seek(0)
    mes_arquivo = mes_referencia.replace("/", "-")
    nome_arquivo = f"Relatorio_Faltas_{mes_arquivo}.xlsx"
    return output, nome_arquivo

def _normalizar_texto_busca(texto: str) -> str:
    """Remove acentos e converte para minúsculas (espelha normalizarTexto do JS)."""
    if not texto:
        return ""
    nfd = unicodedata.normalize("NFD", str(texto).strip())
    sem_acentos = "".join(c for c in nfd if unicodedata.category(c) != "Mn")
    return sem_acentos.lower()