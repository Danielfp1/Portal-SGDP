# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

# Imports padrões
import json
import traceback
import logging
import sys
import os

# Imports de terceiros
from sqlalchemy import or_, func, and_
from sqlalchemy.orm import aliased, joinedload, selectinload, contains_eager
import pandas as pd
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from collections import defaultdict
from datetime import date
from sqlalchemy import or_

# Imports locais
from app.config.config import db
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Servidor import Servidor
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.models.base.Cargo import Cargo
from app.models.sistema_de_relatorio_de_faltas.FaltasVinculo import FaltasVinculo

def obter_dados_dashboard_faltas(coordencao_id=None) -> dict:
    """
        Busca os dados de faltas do mês de referência vigente e prepara
        as agregações para gráficos, filtros em cascata e listagem de servidores.
    """
    try:
      
        primeiro_registro = FaltasVinculo.query.order_by(
          FaltasVinculo.atualizado_em.desc()
        ).first()

        if not primeiro_registro:
          return {
              "mes_referencia": None,
              "mes_referencia_corte": None,
              "coordenacao_filtrada_id": coordencao_id,
              "resumo": {
                  "total_faltas": 0,
                  "servidores_com_falta": 0,
                  "total_registros": 0,
                  "total_unidades": 0,
              },
              "grafico_coordenacoes": [],
              "grafico_unidades": [],
              "coordenacoes": [],
              "registros": [],
          }

        mes_referencia = primeiro_registro.mes_referencia
        mes_referencia_corte = _calcular_mes_corte(mes_referencia)
        hoje = date.today()

        filtros = [
            FaltasVinculo.mes_referencia == mes_referencia,
            or_(Vinculo.data_fim == None, Vinculo.data_fim > hoje),
            or_(Modulacao.data_fim == None, Modulacao.data_fim > hoje),
            or_(Modulacao.data_retirada == None, Modulacao.data_retirada > hoje),
        ]

        if coordencao_id is not None:
          filtros.append(CoordenacaoRegional.id == coordencao_id)

        dados_faltas = (
            FaltasVinculo.query.join(FaltasVinculo.vinculo)
            .join(Vinculo.servidor)
            .outerjoin(Vinculo.cargo)
            .outerjoin(Vinculo.modulacoes)
            .join(Modulacao.unidade)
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
                Unidade.nome_folha.label("unidade_nome"),
                Unidade.mdl.label("unidade_mdl"),
                Unidade.inep.label("unidade_inep"),
                CoordenacaoRegional.id.label("coordenacao_regional_id"),
                CoordenacaoRegional.nome.label("coordenacao_regional_nome"),
            )
            .distinct()
            .all()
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

          # Identifica Sede (inep nulo/vazio) vs Escola (inep preenchido)
          eh_sede = row.unidade_inep is None or str(row.unidade_inep).strip() == ""

          total_faltas_geral += qtd_falta
          if qtd_falta > 0:
            servidores_com_falta += 1

          # Agrega por Coordenação Regional
          coord = agg_coordenacao[row.coordenacao_regional_id]
          coord["id"] = row.coordenacao_regional_id
          coord["nome"] = row.coordenacao_regional_nome
          coord["total_faltas"] += qtd_falta
          if qtd_falta > 0:
            coord["qtd_servidores"] += 1

          # Agrega por Unidade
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

          # Monta hierarquia Coordenação -> Unidades e sinaliza presença de Sede/Escolas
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
            "coordenacao_filtrada_id": coordencao_id,
            "resumo": {
                "total_faltas": total_faltas_geral,
                "servidores_com_falta": servidores_com_falta,
                "total_registros": len(registros),
                "total_unidades": len(agg_unidade),
            },
            "grafico_coordenacoes": grafico_coordenacoes,
            "grafico_unidades": grafico_unidades,
            "coordenacoes": coordenacoes_lista,
            "registros": registros,
        }

    except Exception as e:
       print(str(e))

def _atraso_para_minutos(atraso_str: str) -> int:
  """Converte 'HH:MM' em minutos inteiros para permitir ordenação e métricas."""
  if not atraso_str or ":" not in atraso_str or "*" in atraso_str:
    return 0
  try:
    horas, minutos = map(int, atraso_str.strip().split(":"))
    return horas * 60 + minutos
  except ValueError:
    return 0

def _calcular_mes_corte(mes_ref: str):
  """Recebe 'MM/YYYY' e retorna 'MM/YYYY' referente a 2 meses depois."""
  if not mes_ref or "/" not in mes_ref:
    return None
  try:
    mes_str, ano_str = mes_ref.strip().split("/")
    mes = int(mes_str)
    ano = int(ano_str)

    mes_corte = mes + 3
    ano_corte = ano
    if mes_corte > 12:
      mes_corte -= 12
      ano_corte += 1

    return f"05/{mes_corte:02d}/{ano_corte}"
  except (ValueError, TypeError):
    return None

def atualiza_tabela_service(caminho_arquivo: str) -> pd.DataFrame:
    """
    Função que será chamada diariamente pela rotina que extrai a planilha de relatório de faltas do SFR.
    Ao atualizar a tabela principal de faltas, a tabela histórico também é atualizada para manter registrado o progresso de abono de faltas.
    """

    try:

        # Busca mês referencia
        df_topo = pd.read_excel(caminho_arquivo, engine="xlrd", nrows=0)
        mes_referencia = str(df_topo.columns[1]).strip()

        df = pd.read_excel(caminho_arquivo, engine="xlrd", skiprows=1, dtype={"CPF": str})

        # Remove linhas vazias
        df = df.dropna(subset=["CPF"]).copy()

        # Limpa espaços no cpf e nome das unidades
        df["CPF"] = df["CPF"].str.strip()
        df["Unidade"] = df["Unidade"].astype(str).str.strip()

        servidores_agrupados = {}
        servidores_2_vinculos = {}

        hoje = date.today()

        for linha in df.itertuples(index=False):
            # Tratamento preventivo para atraso e faltas
            atraso_str = (str(linha.Atraso).strip() if pd.notna(linha.Atraso) else "**:**")
            faltas_int = int(linha.Faltas) if pd.notna(linha.Faltas) else 0
    
            dados_servidor = (
                Servidor.query
                .join(Servidor.vinculos)
                .outerjoin(Vinculo.cargo)
                .outerjoin(Vinculo.modulacoes)
                .join(Modulacao.unidade)
                .join(Unidade.coordenacao_regional)
                .where(
                    Servidor.cpf == linha.CPF,
                    Unidade.nome_folha == linha.Unidade,
                    or_(Vinculo.data_fim == None, Vinculo.data_fim > hoje),
                    or_(Modulacao.data_fim == None, Modulacao.data_fim > hoje),
                    or_(Modulacao.data_retirada == None, Modulacao.data_retirada > hoje)
                )
                .with_entities(
                    Servidor.id.label("servidor_id"),
                    Servidor.nome.label("servidor_nome"),
                    Servidor.cpf.label("servidor_cpf"),
                    Vinculo.id.label("vinculo_id"),
                    Vinculo.vinculo.label("vinculo_num"),
                    Cargo.descricao.label("cargo_descricao"),
                    Unidade.nome_folha.label("unidade_nome"),
                    Unidade.mdl.label("unidade_mdl"),
                    CoordenacaoRegional.id.label("coordenacao_regional_id"),
                    CoordenacaoRegional.nome.label("coordenacao_regional_nome")
                )
            ).all()

            for dados in dados_servidor:
                vinculo_info = {
                    "vinculo_id": dados.vinculo_id,
                    "vinculo_num": dados.vinculo_num,
                    "cargo_descricao": dados.cargo_descricao,
                    "unidade_nome": dados.unidade_nome,
                    "unidade_mdl": dados.unidade_mdl,
                    "coordenacao_regional_id": dados.coordenacao_regional_id,
                    "coordenacao_regional_nome": dados.coordenacao_regional_nome,
                    "atraso": atraso_str,
                    "faltas": faltas_int,
                }


                if dados.servidor_id not in (servidores_agrupados):
                    servidores_agrupados[dados.servidor_id] = {
                        "servidor_nome": dados.servidor_nome,
                        "servidor_cpf": dados.servidor_cpf,
                        "vinculos": {}
                    }

                if len(servidores_agrupados[dados.servidor_id]["vinculos"]) > 0:

                    if dados.servidor_id not in servidores_2_vinculos:
                        servidores_2_vinculos[dados.servidor_id] = {
                            "servidor_nome": dados.servidor_nome,
                            "servidor_cpf": dados.servidor_cpf,
                            "mes_referencia": mes_referencia,
                            "vinculos": list(servidores_agrupados[dados.servidor_id]["vinculos"].values()),
                        }

                    servidores_2_vinculos[dados.servidor_id]["vinculos"].append(vinculo_info)

                if dados.vinculo_id not in servidores_agrupados[dados.servidor_id]["vinculos"]:
                    servidores_agrupados[dados.servidor_id]["vinculos"][dados.vinculo_id] = vinculo_info

        inseridos = 0
        atualizados = 0

        for servidor_id, info_servidor in servidores_agrupados.items():
          for vinculo_id, dados_vinculo in info_servidor["vinculos"].items():
            registro_existente = FaltasVinculo.query.filter_by(
                vinculo_id=vinculo_id, mes_referencia=mes_referencia
            ).first()

            if registro_existente:
              registro_existente.atraso = dados_vinculo["atraso"]
              registro_existente.falta = dados_vinculo["faltas"]
              atualizados += 1
            else:
              novo_registro = FaltasVinculo(
                  vinculo_id=vinculo_id,
                  mes_referencia=mes_referencia,
                  atraso=dados_vinculo["atraso"],
                  falta=dados_vinculo["faltas"],
              )
              db.session.add(novo_registro)
              inseridos += 1

        db.session.commit()

        # Salva o arquivo à parte para verificação de servidores com 2+ vínculos na mesma unidade
        caminho_auditoria = None
        if servidores_2_vinculos:
          pasta_base = os.path.dirname(caminho_arquivo)
          ref_limpa = mes_referencia.replace("/", "-")
          data_execucao = datetime.now().strftime("%Y%m%d_%H%M%S")
          nome_arquivo_auditoria = (
              f"auditoria_2_vinculos_{ref_limpa}_{data_execucao}.json"
          )
          caminho_auditoria = os.path.join(pasta_base, nome_arquivo_auditoria)

          with open(caminho_auditoria, "w", encoding="utf-8") as f:
            json.dump(
                list(servidores_2_vinculos.values()),
                f,
                ensure_ascii=False,
                indent=4,
            )

        return {
            "status": "sucesso",
            "mes_referencia": mes_referencia,
            "registros_inseridos": inseridos,
            "registros_atualizados": atualizados,
            "total_servidores_2_vinculos": len(servidores_2_vinculos),
            "arquivo_auditoria": caminho_auditoria,
        }

    except Exception as e:
        db.session.rollback()
        raise RuntimeError(f"Erro ao atualizar tabela de faltas: {str(e)}") from e