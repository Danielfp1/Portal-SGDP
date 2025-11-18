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
from sqlalchemy import text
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

def encontrar_geral(det):
    # normaliza e deixa minúsculo
    nome = normalize(det.detalhe_nome_tipo_ocorrencia).lower()

    if any(p in nome for p in ["centralizada", "grat-cent"]):
        geral_id = 1
    elif "fcae" in nome:
        geral_id = 2
    elif any(p in nome for p in ["fccre", "aped", "afin", "iesc", "sae", "sad"]):
        geral_id = 3
    elif "gestor escolar - unidades parciais" in nome:
        geral_id = 4
    elif "secretario escolar e coordenador administrativo financeiro - unidades parciais" in nome:
        geral_id = 5
    elif "gestor escolar dos centros de ensino em periodo integral" in nome:
        geral_id = 6
    elif any(p in nome for p in["secretario escolar e coordenador administrativo financeiro dos dos centros de ensino em periodo integral", "secretario escolar e coordenador administrativo financeiro dos centros de ensino em periodo integral"]):
        geral_id = 7
    elif "mediacao tecnologica" in nome:
        geral_id = 8
    elif any(p in nome for p in ["gratgp", "gratapcre", "gratapcent", "gratte", "assessoramento pedagogico"]):
        geral_id = 9
    elif "fceagro" in nome:
        geral_id = 10
    elif "fceflor" in nome:
        geral_id = 11
    elif "fcececa" in nome:
        geral_id = 12
    # nao tem 13 pq nao tem complemento de vencimento
    elif "gdpi" in nome:
        geral_id = 14
    elif "gratificacao do sistema estruturador das redes de gestao" in nome:
        geral_id = 15
    # tbm n tem 16
    elif "funcao comissionada do sistema estruturador das redes de gestao" in nome:
        geral_id = 17
    elif "fcpe" in nome:
        geral_id = 18
    else:
        geral_id = 20 # id "SEM GERAL"

    return geral_id


# ================================
# SCRIPTS
# ================================

def corrigir_rubricas_vinculo():
    app = create_context()
    with app.app_context():
        print("Limpando coluna id_rubrica_vinculo...")
        db.session.execute(text("UPDATE SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_HISTORICO_FCS SET id_rubrica_vinculo = NULL"))
        db.session.commit()

        print("Buscando históricos...")
        historicos = db.session.query(Historico_FCs).all()
        total = len(historicos)
        atualizados = 0
        nao_encontrados = 0

        for i, hist in enumerate(historicos, start=1):
            det = Detalhes.query.get(hist.id_detalhes)
            if not det:
                print(f"[{i}/{total}] ERRO: Detalhes {hist.id_detalhes} não encontrado")
                nao_encontrados += 1
                continue

            # Query melhorada
            rubrica_vinculo = (
                db.session.query(RubricaVinculo)
                .filter(
                    RubricaVinculo.rubrica_id == det.detalhe_cod_rubrica,
                    RubricaVinculo.referencia_id == det.referencia_id,
                    RubricaVinculo.vinculo_id == det.ocorrencia.vinculo_id,
                )
                .first()
            )

            if not rubrica_vinculo:
                print(f"[{i}/{total}] Rubrica correta não encontrada para Detalhes {det.id}")
                nao_encontrados += 1
                continue

            hist.id_rubrica_vinculo = rubrica_vinculo.id
            atualizados += 1

            if i % 500 == 0:
                db.session.commit()
                print(f"--- Commit parcial ({i}/{total}) ---")

        db.session.commit()
    print("\n===== RESUMO =====")
    print(f"Total processados: {total}")
    print(f"Atualizados corretamente: {atualizados}")
    print(f"Não encontrados: {nao_encontrados}")
    print("====================\n")


def gerar_historico_basico():
    app = create_context()
    with app.app_context():

        # acrescenta no log anterior
        open(LOG_PATH, "a").close()
        log("=== INICIANDO EXECUÇÃO ===\n")

        detalhes = db.session.query(Detalhes).all()

        total = len(detalhes)
        sem_tipada = 0
        sem_rubrica = 0
        sem_base = 0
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
                    referencia_id=det.referencia_id,
                    vinculo_id=det.ocorrencia.vinculo_id,
                )
                .first()
            )
            
            id_rubrica_vinculo = rubrica_vinculo.id if rubrica_vinculo else None
            
            if not rubrica_vinculo:
                sem_rubrica += 1
                casos_sem_rubrica.append({
                    "id_detalhes": det.id,
                    "cod_fc": det.cod_fc,
                    "nome_fc": nome_fc,
                    "rubrica": det.detalhe_cod_rubrica,
                    "tipo_ocorrencia": nome_tipo_ocorrencia,
                })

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
                    sem_base += 1
                    casos_sem_base.append({
                        "id_detalhes": det.id,
                        "cod_fc": det.cod_fc,
                        "nome_fc": nome_fc,
                        "rubrica": det.detalhe_cod_rubrica,
                        "tipo_ocorrencia": nome_tipo_ocorrencia,
                        "nivel_fc": det.detalhe_nivel_fc
                    })
                else:
                    tipologia = base_encontrada.tipologia
                    if tipologia:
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
            
            id_tipada = tipada.id if tipada else 213 # id "SEM TIPADA"
            id_geral = tipada.id_geral if tipada else encontrar_geral(det)

            # ========================
            # 4) CRIAÇÃO DO HISTÓRICO
            # ========================

            historico = Historico_FCs(
                id_detalhes=det.id,
                id_rubrica_vinculo=id_rubrica_vinculo,
                id_geral=id_geral,
                id_tipada=id_tipada,
                id_variavel=None,
                criado_em=datetime.now(),
                atualizado_em=datetime.now(),
            )

            log(f"[{i}/{total}] Criando histórico:", {
                "id_detalhes": det.id,
                "id_rubrica_vinculo": id_rubrica_vinculo,
                "nome_geral": tipada.geral.nome if tipada else f"sem nome_geral, id_geral: {id_geral}",
                "nome_tipada": tipada.descricao if tipada else f"sem nome_tipada, id_tipada: {id_tipada}",
            })

            db.session.add(historico)
            criados += 1

        db.session.commit()

        # ========================
        # RESUMO
        # ========================

        log("\n===== RESUMO =====")
        log(f"Total de Detalhes processados: {total}")
        log(f"Históricos já existentes (duplicados): {duplicados}")
        log(f"Sem Tipada correspondente: {sem_tipada}")
        log(f"Sem Rubrica correspondente: {sem_rubrica}")
        log(f"Sem Base correspondente (casos especiais): {sem_base}")
        log(f"Históricos prontos para inserção: {criados}")
        log("==================\n")

        if casos_sem_tipada:
            log("---- Casos SEM TIPADA ----")
            for c in casos_sem_tipada:
                log(c)
            log("----------------------------\n")

        if casos_sem_rubrica:
            log("---- Casos SEM RUBRICA ----")
            for c in casos_sem_rubrica:
                log(c)
            log("----------------------------\n")
        
        if casos_sem_base:
            log("---- Casos SEM BASE ----")
            for c in casos_sem_base:
                log(c)
            log("----------------------------\n")

        log("=== EXECUÇÃO FINALIZADA ===")


# ================================
# MAIN
# ================================

if __name__ == "__main__":
    log("Populano fiote pera ai")
    #corrigir_rubricas_vinculo()
    gerar_historico_basico()