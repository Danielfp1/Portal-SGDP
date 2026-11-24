# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

# Imports de terceiros
from sqlalchemy import or_
import pandas as pd
from datetime import date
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
from app.models.sistema_de_relatorio_de_faltas.HistoricoFaltas import HistoricoFaltas

def obter_dados_dashboard_faltas_service(coordencao_id=None) -> dict:
  """
    Busca os dados de faltas e histórico do maior mês de referência disponível
    na tabela e prepara as agregações para gráficos, filtros e listagem.
    """
  retorno_vazio = {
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
      "historico_coordenacoes": [],
      "coordenacoes": [],
      "registros": [],
  }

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
    if coordencao_id is not None:
      filtros_historico.append(
          HistoricoFaltas.coordenacao_regional_id == coordencao_id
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
        "coordenacao_filtrada_id": coordencao_id,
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

def atualiza_tabela_service(caminho_arquivo: str) -> dict:
  """
    Função chamada diariamente pela rotina que extrai a planilha de relatório de faltas do SFR.
    Atualiza a tabela FaltasVinculo (inserindo, atualizando e removendo registros 100% abonados)
    e registra o consolidado por coordenação na tabela HistoricoFaltas.
  """
  try:
    # 1. Busca mês de referência
    df_topo = pd.read_excel(caminho_arquivo, engine="xlrd", nrows=0)
    mes_referencia = str(df_topo.columns[1]).strip()

    # 2. Verifica antes da carga se já existe algum registro para este mês de referência
    primeiro_registro = not (
        FaltasVinculo.query.filter_by(mes_referencia=mes_referencia).first()
        is not None
    )

    # 3. Lê e limpa os dados da planilha
    df = pd.read_excel(
        caminho_arquivo, engine="xlrd", skiprows=1, dtype={"CPF": str}
    )
    df = df.dropna(subset=["CPF"]).copy()

    df["CPF"] = df["CPF"].str.strip()
    df["Unidade"] = df["Unidade"].astype(str).str.strip()

    servidores_agrupados = {}
    hoje = date.today()

    for linha in df.itertuples(index=False):
      atraso_str = (
          str(linha.Atraso).strip() if pd.notna(linha.Atraso) else "**:**"
      )
      faltas_int = int(linha.Faltas) if pd.notna(linha.Faltas) else 0

      dados_servidor = (
          Servidor.query.join(Servidor.vinculos)
          .outerjoin(Vinculo.cargo)
          .outerjoin(Vinculo.modulacoes)
          .join(Modulacao.unidade)
          .join(Unidade.coordenacao_regional)
          .where(
              Servidor.cpf == linha.CPF,
              Unidade.nome_folha == linha.Unidade,
              or_(Vinculo.data_fim == None, Vinculo.data_fim > hoje),
              or_(Modulacao.data_fim == None, Modulacao.data_fim > hoje),
              or_(
                  Modulacao.data_retirada == None,
                  Modulacao.data_retirada > hoje,
              ),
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
              CoordenacaoRegional.nome.label("coordenacao_regional_nome"),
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

        if dados.servidor_id not in servidores_agrupados:
          servidores_agrupados[dados.servidor_id] = {
              "servidor_nome": dados.servidor_nome,
              "servidor_cpf": dados.servidor_cpf,
              "vinculos": {},
          }

        if (
            dados.vinculo_id
            not in servidores_agrupados[dados.servidor_id]["vinculos"]
        ):
          servidores_agrupados[dados.servidor_id]["vinculos"][
              dados.vinculo_id
          ] = vinculo_info

    # 4. Sincroniza FaltasVinculo (Insere, Atualiza e Remove quem teve abono total)
    registros_existentes_mes = FaltasVinculo.query.filter_by(
        mes_referencia=mes_referencia
    ).all()
    mapa_registros_banco = {
        reg.vinculo_id: reg for reg in registros_existentes_mes
    }

    vinculos_presentes_planilha = set()
    inseridos = 0
    atualizados = 0
    removidos = 0

    for servidor_id, info_servidor in servidores_agrupados.items():
      for vinculo_id, dados_vinculo in info_servidor["vinculos"].items():
        vinculos_presentes_planilha.add(vinculo_id)
        registro_existente = mapa_registros_banco.get(vinculo_id)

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

    # Apaga registros de vínculos que estavam no banco para este mês mas não vieram mais na planilha (abonados)
    for vinculo_id_banco, reg_banco in mapa_registros_banco.items():
      if vinculo_id_banco not in vinculos_presentes_planilha:
        db.session.delete(reg_banco)
        removidos += 1

    # 5. Agrega atrasos, faltas e servidores únicos (geral, com atraso e com falta) por Coordenação Regional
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
      for vinculo_id, dados_vinculo in info_servidor["vinculos"].items():
        coord_id = dados_vinculo["coordenacao_regional_id"]
        min_atraso = _atraso_para_minutos(dados_vinculo["atraso"])
        qtd_falta = int(dados_vinculo["faltas"] or 0)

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
          agregado_coordenacoes[coord_id]["servidores_ids"].add(servidor_id)

    # 6. Atualiza a tabela HistoricoFaltas conforme o estágio da carga no mês
    if primeiro_registro:
      # Primeira carga do mês: cria o retrato inicial com primeiro_registro = True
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
      # Cargas subsequentes: cria ou atualiza o registro comparativo com primeiro_registro = False
      # Inclui também coordenações que tinham histórico no mês mas zeraram após abonos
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
          historico_atual.num_servidores_atraso = servidores_atraso_somados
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

    db.session.commit()

    return {
        "status": "sucesso",
        "mes_referencia": mes_referencia,
        "primeiro_registro_mes": primeiro_registro,
        "registros_inseridos": inseridos,
        "registros_atualizados": atualizados,
        "registros_removidos_abono": removidos,
    }

  except Exception as e:
    db.session.rollback()
    raise RuntimeError(f"Erro ao atualizar tabela de faltas: {str(e)}") from e