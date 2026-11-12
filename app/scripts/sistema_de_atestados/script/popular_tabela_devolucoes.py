# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import shutil
import traceback
import logging
import sys
import math
import base64
import time

# Imports de terceiros
from werkzeug.security import generate_password_hash
from sqlalchemy import or_, func, case, and_, Date, text, extract, literal_column, bindparam, exists, func
from sqlalchemy.orm import aliased, joinedload, selectinload, contains_eager
from datetime import date, datetime, timedelta
from collections import OrderedDict, defaultdict
from pathlib import Path
import unicodedata

sys.path.append(
    os.path.join(os.path.dirname(__file__), "../../../..")
)  # Altera o path para importar módulos locais

# Imports locais
from app.config.db import db
from flask_login import current_user
from app.models.sistema_de_acessos.Usuario import Usuario
from app.models.sistema_de_acessos.Acesso import Acesso
from app.models.sistema_de_acessos.NivelAcesso import NivelAcesso
from app.models.sistema_de_acessos.Sistema import Sistema
from app.models.sistema_de_atestados.Encaminhamento import Encaminhamento
from app.models.sistema_de_atestados.EncaminhamentoVinculo import EncaminhamentoVinculo
from app.models.sistema_de_atestados.EncaminhamentoExcecao import EncaminhamentoExcecao
from app.models.sistema_de_atestados.SolicitacaoAtestado import SolicitacaoAtestado
from app.models.sistema_de_atestados.SolicitacaoVinculo import SolicitacaoVinculo
from app.models.sistema_de_atestados.Justificativa import Justificativa
from app.models.sistema_de_atestados.CadastroTerceirizado import CadastroTerceirizado
from app.models.sistema_de_atestados.Devolucao import Devolucao
from app.models.sistema_de_atestados.DevolucaoAtestado import DevolucaoAtestado
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.models.base.Funcao import Funcao
from app.models.base.Modulacao import Modulacao
from app.models.base.Cargo import Cargo
from app.models.base.CargoGrupo import CargoGrupo
from app.models.base.Contato import Contato
from app.models.base.Referencia import Referencia
from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Rubrica import Rubrica
from app.models.base.RubricaGrupo import RubricaGrupo
from app.models.base.RubricaVinculo import RubricaVinculo
from app.models.base.Referencia import Referencia

def buscar_rubricas_service():
    """
    Busca servidores DA CENTRALIZADA E FLORESCER que tem atestados de horas que acumulam uma ou mais jornada diária para desconto de rubricas.
    """

    try:
        ano_referencia = date.today().year

        RUBRICAS_ALVO = [
            "GRAT. DED. PLENA INTEGRAL - GDPI - LEI 21.316/2022",
            "GRAT. ESTIMULO EFETIVA REGENCIA DE CLASSE - GEERC",
            "GRAT. COORDENACAO PEDAGOGICA - GRATCP",
            "AUX. ALIMENTACAO - SEDUC - AUT.",
            "AUX. LOCOMOCAO - SEDUC/PM - LEI 23.167"
        ]

        modulacao_valida = exists().where(
            and_(
                Modulacao.vinculo_id == Vinculo.id,
                or_(
                    Modulacao.data_retirada.is_(None),
                    Modulacao.data_retirada > func.current_date() # ou datetime.now().date()
                ),
                # Unidade movida para dentro da subquery para evitar produto cartesiano
                Modulacao.unidade_id == Unidade.id,
                Unidade.coordenacao_regional_id.in_([1, 2])
            )
        )

        atestados_query = (
            db.session.query(
                Vinculo.id.label("vinculo_id"),
                Vinculo.vinculo,
                Vinculo.ch_mensal.label("carga_horaria"),
                Servidor.nome,
                Servidor.cpf,
                SolicitacaoAtestado.id.label("atestado_id"),
                SolicitacaoAtestado.data_inicio,
                extract('month', SolicitacaoAtestado.data_inicio).label("mes"),
                extract('year', SolicitacaoAtestado.data_inicio).label("ano"),
                SolicitacaoAtestado.tempo_de_atestado,
                SolicitacaoAtestado.minutos,
                Referencia.id.label("referencia")
            )
            .select_from(SolicitacaoAtestado)
            .join(SolicitacaoVinculo, SolicitacaoAtestado.id == SolicitacaoVinculo.solicitacao_id)
            .outerjoin(Referencia, and_(Referencia.ano == extract('year', SolicitacaoAtestado.data_inicio), Referencia.mes == extract('month', SolicitacaoAtestado.data_inicio)))
            .join(Vinculo, SolicitacaoVinculo.vinculo_id == Vinculo.id)
            .join(Servidor, Vinculo.servidor_id == Servidor.id)
            .filter(
                SolicitacaoAtestado.tipo_periodo == "horas",
                SolicitacaoAtestado.status == "RHNet",
                extract('year', SolicitacaoAtestado.data_inicio) == ano_referencia,
                or_(Vinculo.data_fim.is_(None), Vinculo.data_fim > datetime.now().date()),
                modulacao_valida
            )
            .order_by(Vinculo.id, SolicitacaoAtestado.data_inicio)
            .all()
        )

        if not atestados_query:
            return {
                "status": "success",
                "message": "Nenhum atestado encontrado no período.",
                "data": {}
            }

        CHUNK_SIZE = 2000

        vinculo_ids = list({item.vinculo_id for item in atestados_query})

        rubricas_query = []

        for i in range(0, len(vinculo_ids), CHUNK_SIZE):
            chunk = vinculo_ids[i:i + CHUNK_SIZE]

            sub_query = (
                RubricaVinculo.query
                .join(Rubrica, RubricaVinculo.rubrica_id == Rubrica.id)
                .join(Referencia, RubricaVinculo.referencia_id == Referencia.id)
                .filter(
                    RubricaVinculo.vinculo_id.in_(chunk),
                    Referencia.ano == ano_referencia,
                    Rubrica.nome_abreviado.in_(RUBRICAS_ALVO)
                )
                .with_entities(
                    RubricaVinculo.vinculo_id,
                    Referencia.mes,
                    Referencia.ano,
                    Rubrica.nome_abreviado,
                    RubricaVinculo.valor
                )
                .order_by(Rubrica.nome_abreviado)
                .all()
            )
            
            rubricas_query.extend(sub_query)

        valores_gdpi = [225, 300, 350, 375, 500, 1125, 1500, 1875, 2500]
        valores_geerc = [66.67, 133.33, 200, 266.67, 333.33, 400, 466.67, 533.33, 600, 666.67, 733.33, 800, 866.67, 933.33, 1000, 1066.67, 1133.33, 1200, 1266.67, 1333.33, 1400, 1466.67, 1533.33, 1600, 1666.67, 1733.33, 1800, 1866.67, 1933.33, 2000]
        valores_gratcp = [630, 945, 1260]

        rubricas_map = defaultdict(dict)
        for r in rubricas_query:

            valor_rubrica = r.valor

            if r.nome_abreviado in ("AUX. ALIMENTACAO - SEDUC - AUT.", "AUX. LOCOMOCAO - SEDUC/PM - LEI 23.167"):
                valor_rubrica = 500

            if r.nome_abreviado == "GRAT. DED. PLENA INTEGRAL - GDPI - LEI 21.316/2022":
                if r.valor not in valores_gdpi:
                    for valor in valores_gdpi:
                        if valor >= r.valor:
                            valor_rubrica = valor
                            break

            if r.nome_abreviado == "GRAT. ESTIMULO EFETIVA REGENCIA DE CLASSE - GEERC":
                if r.valor not in valores_geerc:
                    for valor in valores_geerc:
                        if valor >= r.valor:
                            valor_rubrica = valor
                            break

            if r.nome_abreviado == "GRAT. COORDENACAO PEDAGOGICA - GRATCP":
                if r.valor not in valores_gratcp:
                    for valor in valores_gratcp:
                        if valor >= r.valor:
                            valor_rubrica = valor
                            break

            rubricas_map[(r.vinculo_id, f"{r.mes}/{r.ano}")][r.nome_abreviado] = {"valor_rubrica": valor_rubrica}

        vinculos_agrupados = {}

        for item in atestados_query:
            v_id = item.vinculo_id
            mes_ano = f"{item.mes}/{item.ano}"

            if v_id not in vinculos_agrupados:

                vinculos_agrupados[v_id] = {
                    "vinculo_id": v_id,
                    "vinculo": item.vinculo,
                    "carga_horaria": item.carga_horaria,
                    "carga_horaria_diaria": (item.carga_horaria / 25) if item.carga_horaria else 8,
                    "devolucoes": {},
                    "atestados_incompletos": {}
                }

            horas_puras = item.tempo_de_atestado or 0
            minutos_puros = item.minutos or 0
            minutos_totais = (horas_puras * 60) + minutos_puros

            horas_disponiveis_decimais = minutos_totais / 60.0
            horas_restantes_total = 0

            for atestado_id, atestado in vinculos_agrupados[v_id]["atestados_incompletos"].items():
                horas_restantes_total += atestado["horas_restantes"]

            horas_restantes_total += horas_disponiveis_decimais

            num_jornadas = int(horas_restantes_total // vinculos_agrupados[v_id]["carga_horaria_diaria"])

            if num_jornadas >= 1:

                if mes_ano not in vinculos_agrupados[v_id]["devolucoes"]:

                    vinculos_agrupados[v_id]["devolucoes"][mes_ano] = {
                        "referencia": item.referencia,
                        "numero_de_jornadas_completas": num_jornadas,
                        "rubricas": {},
                        "atestados": {}
                    }

                    vinculos_agrupados[v_id]["devolucoes"][mes_ano]["rubricas"] = rubricas_map.get((v_id, mes_ano), {})

                else:
                    vinculos_agrupados[v_id]["devolucoes"][mes_ano]["numero_de_jornadas_completas"] += num_jornadas

                lista_ids = []
                for atestado_id, atestado in vinculos_agrupados[v_id]["atestados_incompletos"].items():

                    if atestado_id not in vinculos_agrupados[v_id]["devolucoes"][mes_ano]["atestados"]:

                        vinculos_agrupados[v_id]["devolucoes"][mes_ano]["atestados"][atestado_id] = {
                            "data_inicio": atestado["data_inicio"],
                            "atestado_completo": True,
                            "horas_contabilizadas": int(atestado["horas_restantes"]),
                            "minutos_contabilizados": round((atestado["horas_restantes"] % 1)*60)
                        }

                    else:
                        vinculos_agrupados[v_id]["devolucoes"][mes_ano]["atestados"][atestado_id]["atestado_completo"] = True

                        atestado["horas_restantes"] += (vinculos_agrupados[v_id]["devolucoes"][mes_ano]["atestados"][atestado_id]["minutos_contabilizados"] / 60)

                        vinculos_agrupados[v_id]["devolucoes"][mes_ano]["atestados"][atestado_id]["horas_contabilizadas"] += int(atestado["horas_restantes"])
                        vinculos_agrupados[v_id]["devolucoes"][mes_ano]["atestados"][atestado_id]["minutos_contabilizados"] = round((atestado["horas_restantes"] % 1)*60)

                    lista_ids.append(atestado_id)

                for atestado_id in lista_ids:
                    vinculos_agrupados[v_id]["atestados_incompletos"].pop(atestado_id, None)

                # Atualiza horas_total com as horas decimais restantes
                horas_restantes = horas_restantes_total % vinculos_agrupados[v_id]["carga_horaria_diaria"]

                if horas_restantes > 0:

                    vinculos_agrupados[v_id]["devolucoes"][mes_ano]["atestados"][item.atestado_id] = {
                        "data_inicio":  item.data_inicio.strftime("%d/%m/%Y") if item.data_inicio else None,
                        "atestado_completo":  False,
                        "horas_contabilizadas":  (minutos_totais - (horas_restantes * 60))//60,
                        "minutos_contabilizados":  round((minutos_totais - (horas_restantes * 60))%60)
                    }

                    vinculos_agrupados[v_id]["atestados_incompletos"][item.atestado_id] = {
                        "data_inicio": item.data_inicio.strftime("%d/%m/%Y") if item.data_inicio else None,
                        "horas_restantes": horas_restantes
                    }
                    
                else:
                    vinculos_agrupados[v_id]["devolucoes"][mes_ano]["atestados"][item.atestado_id] = {
                        "data_inicio":  item.data_inicio.strftime("%d/%m/%Y") if item.data_inicio else None,
                        "atestado_completo":  True,
                        "horas_contabilizadas":  horas_puras,
                        "minutos_contabilizados":  minutos_puros
                    }

            else:
                vinculos_agrupados[v_id]["atestados_incompletos"][item.atestado_id] = {
                    "data_inicio": item.data_inicio.strftime("%d/%m/%Y") if item.data_inicio else None,
                    "horas_restantes": horas_disponiveis_decimais
                }

        for v_id, vinculo in vinculos_agrupados.items():
            for _, devolucoes in vinculo["devolucoes"].items():

                devolucao = Devolucao()
                
                devolucao.vinculo_id = v_id
                devolucao.referencia_id = devolucoes["referencia"]
                devolucao.detalhes_devolucao = {
                    "numero_de_jornadas_abonadas": devolucoes["numero_de_jornadas_completas"],
                    "rubricas": devolucoes["rubricas"],
                    "status_lancamento": "aguardando"
                }

                db.session.add(devolucao)
                db.session.flush()

                for atestado_id, atestado in devolucoes["atestados"].items():

                    devolucao_atestado = DevolucaoAtestado()

                    devolucao_atestado.devolucao_id = devolucao.id
                    devolucao_atestado.atestado_id = atestado_id
                    devolucao_atestado.horas_contabilizadas = atestado["horas_contabilizadas"]
                    devolucao_atestado.minutos_contabilizados = atestado["minutos_contabilizados"]
                    devolucao_atestado.atestado_completo = atestado["atestado_completo"]

                    db.session.add(devolucao_atestado)

            db.session.commit()

        return {
            "status": "success",
            "message": "Dados das rubricas aguardando lançamento de devolução carregados com sucesso.",
            "data": vinculos_agrupados
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Erro ao buscar rubricas aguardando lançamento de devolução: {str(e)}",
            "traceback": traceback.format_exc(),
        }

if __name__ == "__main__":

    from app.config.config import create_context

    app = create_context()

    with app.app_context():
        retorno = buscar_rubricas_service()