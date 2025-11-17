# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular o historico de FCS."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
import unicodedata

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

# Imports locais
from app.config.db import db
from app.config.config import create_context
from app.models.sistema_de_fcs.Historico_FCs import Historico_FCs
from app.models.base.RubricaVinculo import RubricaVinculo
from app.models.base.Modulacao import Modulacao
from app.models.sistema_de_fcs.Detalhes import Detalhes
from app.models.sistema_de_fcs.Tipada import Tipada
from app.models.sistema_de_fcs.Variavel import Variavel
from app.models.sistema_de_fcs.Base import Base


# ================================
# LOG EM ARQUIVO
# ================================

LOG_PATH = "historico_log.txt"

def log(*args):
    """Escreve logs em arquivo e também exibe na tela."""
    texto = " ".join(str(a) for a in args)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(texto + "\n")
    print(texto)


# ================================
# UTILS
# ================================

def normalize(texto: str):
    if not texto:
        return ""
    return unicodedata.normalize("NFKD", texto).encode("ASCII", "ignore").decode("ASCII").upper()


# ================================
# SCRIPT
# ================================

def gerar_historico_basico():
    app = create_context()
    with app.app_context():

        # limpa log anterior
        open(LOG_PATH, "w").close()
        log("=== INICIANDO EXECUÇÃO ===\n")

        detalhes = db.session.query(Detalhes).all()

        total = len(detalhes)
        sem_tipada = 0
        sem_rubrica = 0
        criados = 0
        duplicados = 0
        casos_sem_tipada = []
        casos_sem_rubrica = []
        casos_sem_base = []

        for i, det in enumerate(detalhes, start=1):

            nome_fc = normalize(det.detalhe_nome_fc)
            nome_tipo_ocorrencia = normalize(det.detalhe_nome_tipo_ocorrencia)

            # ========================
            # EVITAR DUPLICAÇÃO
            # ========================

            historico_existente = (
                db.session.query(Historico_FCs)
                .filter_by(id_detalhes=det.id)
                .first()
            )

            if historico_existente:
                duplicados += 1
                log(f"[{i}/{total}] IGNORADO (já tem histórico): Detalhe {det.id}")
                continue

            # ========================
            # 2) RUBRICA_VINCULO
            # ========================

            rubrica_vinculo = (
                db.session.query(RubricaVinculo)
                .filter_by(
                    rubrica_id=det.detalhe_cod_rubrica,
                    referencia_id=det.referencia_id
                )
                .first()
            )

            if not rubrica_vinculo:
                sem_rubrica += 1
                casos_sem_rubrica.append({
                    "id_detalhes": det.id,
                    "cod_fc": det.cod_fc,
                    "nome_fc": nome_fc,
                    "rubrica": det.detalhe_cod_rubrica,
                    "tipo_ocorrencia": nome_tipo_ocorrencia,
                })
                continue

            # ========================
            # 3) TIPADA (com todos os casos especiais)
            # ========================

            tipada = None

            # --- CASO SECAFs e GEs ---
            if ("SECRETARIO ESCOLAR E COORDENADOR ADMINISTRATIVO FINANCEIRO" in nome_tipo_ocorrencia or "GESTOR ESCOLAR" in nome_tipo_ocorrencia):
                base_encontrada = (
                    db.session.query(Base)
                    .join(Modulacao, Base.modulacao_id == Modulacao.id)
                    .filter(
                        Base.referencia_id == det.referencia_id,
                        Base.rubrica == det.detalhe_cod_rubrica,
                        Modulacao.vinculo_id == det.ocorrencia.vinculo_id
                    )
                    .first()
                )
                if not base_encontrada:
                    casos_sem_base.append({
                        "id_detalhes": det.id,
                        "cod_fc": det.cod_fc,
                        "nome_fc": nome_fc,
                        "rubrica": det.detalhe_cod_rubrica,
                        "tipo_ocorrencia": nome_tipo_ocorrencia,
                        "nivel_fc": det.detalhe_nivel_fc
                    })
                    continue

                tipologia = base_encontrada.tipologia
                if not tipologia:
                    continue

                if "GRATIFICACAO EDUCACIONAL" in nome_tipo_ocorrencia:
                    classe = "GRAT"
                elif "FUNCAO COMISSIONADA" in nome_tipo_ocorrencia:
                    classe = "FCE"

                if "SECRETARIO" in nome_tipo_ocorrencia:
                    tipo = "SECAF"
                elif "GESTOR" in nome_tipo_ocorrencia:
                    tipo = "GE"

                if "UNIDADES PARCIAIS" in nome_tipo_ocorrencia:
                    local = ""
                elif "CENTROS DE ENSINO EM PERIODO INTEGRAL" in nome_tipo_ocorrencia:
                    local = "-CEPI"

                obs_buscada = f"{classe}{tipo}{local} - {tipologia}"

                tipada = (
                    db.session.query(Tipada)
                    .filter(Tipada.obs.ilike(f"%{obs_buscada}%"))
                    .first()
                )

            # --- CASO FCCRE ---
            elif "FCCRE" in nome_tipo_ocorrencia:
                nivel_fc = str(det.detalhe_nivel_fc).strip() if det.detalhe_nivel_fc else None
                tipadas_possiveis = (
                    db.session.query(Tipada)
                    .filter_by(cod_fc=det.cod_fc)
                    .all()
                )

                for t in tipadas_possiveis:
                    obs = (t.obs or "").strip()
                    if obs and obs.endswith(nivel_fc):
                        tipada = t
                        break

            # --- CASO NORMAL ---
            else:
                tipada = db.session.query(Tipada).filter_by(cod_fc=det.cod_fc).first()

            if not tipada:
                sem_tipada += 1
                casos_sem_tipada.append({
                    "id_detalhes": det.id,
                    "cod_fc": det.cod_fc,
                    "nome_fc": nome_fc,
                    "rubrica": det.detalhe_cod_rubrica,
                    "tipo_ocorrencia": nome_tipo_ocorrencia,
                })
                continue

            # ========================
            # 4) CRIAÇÃO DO HISTÓRICO
            # ========================

            historico = Historico_FCs(
                id_detalhes=det.id,
                id_rubrica_vinculo=rubrica_vinculo.id,
                id_geral=tipada.id_geral,
                id_tipada=tipada.id,
                id_variavel=None,
                criado_em=datetime.now(),
                atualizado_em=datetime.now(),
            )

            log(f"[{i}/{total}] Criando histórico:", {
                "id_detalhes": det.id,
                "id_rubrica_vinculo": rubrica_vinculo.id,
                "nome_geral": tipada.geral.nome,
                "nome_tipada": tipada.descricao
            })

            # db.session.add(historico)
            criados += 1

        # db.session.commit()

        # ========================
        # RESUMO
        # ========================

        log("\n===== RESUMO =====")
        log(f"Total de Detalhes processados: {total}")
        log(f"Históricos já existentes (duplicados): {duplicados}")
        log(f"Sem Tipada correspondente: {sem_tipada}")
        log(f"Sem Rubrica correspondente: {sem_rubrica}")
        log(f"Históricos prontos para inserção: {criados}")
        log("==================\n")

        if casos_sem_tipada:
            log("---- Casos SEM TIPADA ----")
            for c in casos_sem_tipada:
                log(c)
            log("--------------------------\n")

        if casos_sem_rubrica:
            log("---- Casos SEM RUBRICA ----")
            for c in casos_sem_rubrica:
                log(c)
            log("----------------------------\n")

        log("=== EXECUÇÃO FINALIZADA ===")


# ================================
# MAIN
# ================================

if __name__ == "__main__":
    log("Populano fiote pera ai")
    gerar_historico_basico()