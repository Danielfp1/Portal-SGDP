# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular o historico de FCS."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import json
import os
import sys
import re
from datetime import datetime
from sqlalchemy import text
from sqlalchemy.orm import joinedload, load_only, scoped_session, sessionmaker

import unicodedata

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

# Imports locais
from app.config.db import db
from app.config.config import create_context
from app.models.sistema_de_fcs.Historico_FCs import Historico_FCs
from app.models.base.RubricaVinculo import RubricaVinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Ocorrencia import Ocorrencia
from app.models.sistema_de_fcs.Detalhes import Detalhes
from app.models.sistema_de_fcs.Tipada import Tipada
from app.models.sistema_de_fcs.Variavel import Variavel
from app.models.sistema_de_fcs.Base import Base
from app.models.sistema_de_fcs.Geral import Geral

# ================================
# UTILS
# ================================

ID_SEM_TIPADA = 213
LOG_PATH = "historico_log.txt"

def log(*args):
    """Escreve logs em arquivo e também exibe na tela."""
    texto = " ".join(str(a) for a in args)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(texto + "\n")
    print(texto)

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

def encontrar_variavel(tipada, nome_tipo_ocorrencia, variaveis_cache):
    if not tipada:
        return None

    nome = nome_tipo_ocorrencia.lower()

    match = re.search(r"vari[aá]vel\s*(\d+)", nome)
    if not match:
        return None  # Não possui variável

    numero_variavel = match.group(1)
    variacao = f"VAR {numero_variavel}"

    # busca na cache
    for v in variaveis_cache.get(tipada.id, []):
        if v.variacao == variacao:
            return v

    # se nao achou retorna None
    return None


# ================================
# SCRIPTS
# ================================

def gerar_historico_basico():
    app = create_context()
    with app.app_context():
        
        # session pra streaming de Detalhes
        streaming_session = db.session  
        check_session = db.scoped_session(sessionmaker(bind=db.engine))
        write_session = db.scoped_session(sessionmaker(bind=db.engine))

        # acrescenta no log anterior
        open(LOG_PATH, "a").close()
        log("=== INICIANDO EXECUÇÃO ===\n")
        
        # Nois carrega todas tipadas primeiro
        tipadas = streaming_session.query(Tipada).all()

        # organizar pelos jeitos que vao ser buscadas
        tipadas_por_cod = {}          # para casos padrão → lookup pelo cod_fc
        tipadas_por_obs = []          # para casos GE/SECAF → busca pela obs 

        for t in tipadas:
            # index send o cod_fc pra achar normal
            tipadas_por_cod.setdefault(t.cod_fc, []).append(t)

            # index sendo o obs pra SECAF/GE
            if t.obs:
                tipadas_por_obs.append(t)

        # carrega todas as variaveis e indexa pelo id da tipada correspondente
        variaveis = streaming_session.query(Variavel).all()
        variaveis_cache = {}

        for v in variaveis:
            variaveis_cache.setdefault(v.id_tipada, []).append(v)

        
        # agora sim carrega os detalhes pra processar
        detalhes_query = (
            streaming_session.query(Detalhes)
            .options(
                joinedload(Detalhes.ocorrencia).load_only(Ocorrencia.vinculo_id),
                joinedload(Detalhes.modulacao).load_only(Modulacao.unidade_id),
            )
            .order_by(Detalhes.id)
            # .all() # se nao for muita coisa mete all mesmo
            .yield_per(2000)
        )
        buffer = []  # pra fazer um bulk insert maneiro no final

        criados = 0
        duplicados = 0
        sem_rubrica = 0
        casos_sem_rubrica = []
        sem_base = 0
        casos_sem_base = [] 
        sem_tipada = 0
        casos_sem_tipada = []
        ge_secaf_sem_variavel = 0
        casos_ge_secaf_sem_variavel = []

        for i, det in enumerate(detalhes_query, start=1):

            nome_fc = normalize(det.detalhe_nome_fc)
            nome_tipo_ocorrencia = normalize(det.detalhe_nome_tipo_ocorrencia)

            # -------------------
            # EVITAR DUPLICAÇÃO
            # -------------------

            historico_existente = (
                check_session.query(Historico_FCs)
                .filter_by(id_detalhes=det.id)
                .first()
            )

            if historico_existente:
                duplicados += 1
                print(f"[{i}] - {det.id} duplicado")
                continue

            # -------------------
            # 2) RUBRICA_VINCULO
            # -------------------

            rubrica_vinculo = (
                check_session.query(RubricaVinculo)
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
                log(f"--------------------------- [{i}] sem rubrica_vinculo ---------------------------")

            # -------------------
            # 3) TIPADA (com todos os casos especiais)
            # -------------------
            id_geral = None
            id_tipada = None
            id_variavel = None
            tipada = None

            # --- CASO SECAFs e GEs ---
            if ("SECRETARIO ESCOLAR E COORDENADOR ADMINISTRATIVO FINANCEIRO" in nome_tipo_ocorrencia or "GESTOR ESCOLAR" in nome_tipo_ocorrencia):
                base_encontrada = (
                    check_session.query(Base)
                    .join(Modulacao, Base.modulacao_id == Modulacao.id)
                    .filter(
                        Base.referencia_id == det.referencia_id,
                        Base.rubrica == det.detalhe_cod_rubrica,
                        Modulacao.vinculo_id == det.ocorrencia.vinculo_id
                    )
                    .first()
                )
                if not base_encontrada:
                    # tenta achar outra pessoa na mesma unidade e referencia
                    base_encontrada = (
                        check_session.query(Base)
                        .join(Modulacao)
                        .filter(
                            Base.referencia_id == det.referencia_id,
                            Modulacao.unidade_id == det.modulacao.unidade_id,
                        )
                        .first()
                    )
                if not base_encontrada:
                    # se ainda sim nao achou aí fica com deus né
                    sem_base += 1
                    casos_sem_base.append({
                        "id_detalhes": det.id,
                        "cod_fc": det.cod_fc,
                        "nome_fc": nome_fc,
                        "rubrica": det.detalhe_cod_rubrica,
                        "tipo_ocorrencia": nome_tipo_ocorrencia,
                        "nivel_fc": det.detalhe_nivel_fc
                    })
                    log(f"--------------------------- [{i}] sem base encontrada ---------------------------")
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

                    for t in tipadas_por_obs:
                        if obs_buscada.lower() in (t.obs or "").lower():
                            tipada = t
                            break
                    
                    variavel = encontrar_variavel(tipada, nome_tipo_ocorrencia, variaveis_cache)
                    if variavel:
                        id_variavel = variavel.id
                    else:
                        ge_secaf_sem_variavel += 1
                        casos_ge_secaf_sem_variavel.append({
                            "id_detalhes": det.id,
                            "cod_fc": det.cod_fc,
                            "nome_fc": nome_fc,
                            "rubrica": det.detalhe_cod_rubrica,
                            "tipo_ocorrencia": nome_tipo_ocorrencia
                        })
                        id_variavel = None
                        log(f"--------------------------- [{i}] GE/SECAF sem variável ---------------------------")
                        

            # --- CASO FCCRE ---
            elif "FCCRE" in nome_tipo_ocorrencia:
                nivel_fc = str(det.detalhe_nivel_fc).strip() if det.detalhe_nivel_fc else None

                for t in tipadas_por_cod.get(det.cod_fc, []):
                    obs = (t.obs or "").strip()
                    if obs and obs.endswith(nivel_fc):
                        tipada = t
                        break

            # --- CASO NORMAL ---
            else:
                lista = tipadas_por_cod.get(det.cod_fc)
                tipada = lista[0] if lista else None
                

            if not tipada:
                sem_tipada += 1
                casos_sem_tipada.append({
                    "id_detalhes": det.id,
                    "cod_fc": det.cod_fc,
                    "nome_fc": nome_fc,
                    "rubrica": det.detalhe_cod_rubrica,
                    "tipo_ocorrencia": nome_tipo_ocorrencia,
                })
                log(f"--------------------------- [{i}] sem tipada ---------------------------")
            
            id_tipada = tipada.id if tipada else ID_SEM_TIPADA
            id_geral = tipada.id_geral if tipada else encontrar_geral(det)

            # ========================
            # 4) CRIAÇÃO DO HISTÓRICO
            # ========================

            historico = Historico_FCs(
                id_detalhes=det.id,
                id_rubrica_vinculo=id_rubrica_vinculo,
                id_geral=id_geral,
                id_tipada=id_tipada,
                id_variavel=id_variavel,
                criado_em=datetime.now(),
                atualizado_em=datetime.now(),
            )
            buffer.append(historico)
            criados += 1

            log(f"[{i}] Criando histórico:", {
                "id_detalhes": det.id,
                "id_rubrica_vinculo": id_rubrica_vinculo,
                "nome_tipada": tipada.descricao if tipada else f"sem nome_tipada, id_tipada: {id_tipada}"
            })

            if len(buffer) >= 2000:
                log("----------------------------------------------------------------")
                log(f"Inserindo batch de {len(buffer)} históricos ")
                log("----------------------------------------------------------------")
                
                write_session.bulk_save_objects(buffer)
                write_session.commit()
                buffer.clear()

        if buffer:
            log("----------------------------------------------------------------")
            log(f"Inserindo batch de {len(buffer)} históricos ")
            log("----------------------------------------------------------------")
            write_session.bulk_save_objects(buffer)
            write_session.commit()
            buffer.clear()
        
        # fecha as sessions 
        streaming_session.close()
        check_session.close()
        write_session.close()
        
        # ========================
        # RESUMO
        # ========================

        log("\n===== RESUMO =====")
        log(f"Históricos já existentes (duplicados): {duplicados}")
        log(f"Sem Tipada correspondente: {sem_tipada}")
        log(f"Sem Rubrica correspondente: {sem_rubrica}")
        log(f"Sem Base correspondente (casos especiais): {sem_base}")
        log(f"Registros inseridos: {criados}")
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
    gerar_historico_basico()