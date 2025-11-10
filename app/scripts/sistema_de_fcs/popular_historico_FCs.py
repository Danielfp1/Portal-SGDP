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


def normalize(texto: str):
    if not texto:
        return ""
    return unicodedata.normalize("NFKD", texto).encode("ASCII", "ignore").decode("ASCII").upper()

def gerar_historico_basico():
    app = create_context()
    with app.app_context():
        # busca tudo
        detalhes = db.session.query(Detalhes).all()

        total = len(detalhes)
        ignorados = 0
        sem_tipada = 0
        sem_rubrica = 0
        criados = 0
        casos_sem_tipada = []
        casos_sem_rubrica = []

        for det in detalhes:
            nome_fc = normalize(det.detalhe_nome_fc)
            nome_tipo_ocorrencia = normalize(det.detalhe_nome_tipo_ocorrencia)
            
            # busca RubricaVinculo correspondente
            rubrica_vinculo = (
                db.session.query(RubricaVinculo)
                .filter_by(rubrica_id=det.detalhe_cod_rubrica)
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
                
                
            # --- CASO ESPECIAL: SECAFs e GEs ---
            if "SECRETARIO ESCOLAR E COORDENADOR ADMINISTRATIVO FINANCEIRO" in nome_tipo_ocorrencia or "GESTOR ESCOLAR" in nome_tipo_ocorrencia:
                base_encontrada = (
                    db.session.query(Base)
                    .join(Modulacao, Base.id == Modulacao.base_id)
                    .filter(
                        Base.id_mes_referencia == det.id_mes_referencia,
                        Base.id_rubrica == det.detalhe_cod_rubrica,
                        Modulacao.vinculo_id == det.ocorrencia.vinculo_id
                    )
                    .first()
                )
                if not base_encontrada:
                    print(f"Nenhuma base correspondente encontrada para detalhe {det.id}")
                    continue
                tipologia = base_encontrada.tipologia
                if not tipologia:
                    print(f"Base {base_encontrada.id} sem tipologia definida para detalhe {det.id}")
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
                    local = "CEPI"
                
                obs_buscada = f"{classe}{tipo}{local} - {tipologia}"
                
                tipada = (
                    db.session.query(Tipada)
                    .filter(Tipada.obs.ilike(f"%{obs_buscada}%"))
                    .first()
                )
                
                continue

            # --- CASO ESPECIAL: FCCRE ---
            elif "FCCRE" in nome_tipo_ocorrencia:
                # pega todas as tipadas com o mesmo cod_fc
                tipadas_possiveis = (
                    db.session.query(Tipada)
                    .filter_by(cod_fc=det.cod_fc)
                    .all()
                )

                # extrai o número final do campo obs
                nivel_fc = str(det.detalhe_nivel_fc).strip() if det.detalhe_nivel_fc else None
                tipada = None

                if nivel_fc and tipadas_possiveis:
                    for t in tipadas_possiveis:
                        obs = (t.obs or "").strip()
                        if obs and obs[-1] == nivel_fc:
                            tipada = t
                            break

                if not tipada:
                    sem_tipada += 1
                    casos_sem_tipada.append({
                        "id_detalhes": det.id,
                        "cod_fc": det.cod_fc,
                        "nome_fc": nome_fc,
                        "rubrica": det.detalhe_cod_rubrica,
                        "tipo_ocorrencia": nome_tipo_ocorrencia,
                        "nivel_fc": det.detalhe_nivel_fc,
                        "msg": "Nenhuma tipada FCCRE compatível encontrada"
                    })
                    continue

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


            # cria registro de histórico
            historico = Historico_FCs(
                id_detalhes=det.id,
                id_base=None,
                id_rubrica_vinculo=rubrica_vinculo.id if rubrica_vinculo else None,
                id_geral=tipada.id_geral,
                id_tipada=tipada.id,
                id_variavel=None,
                criado_em=datetime.now(),
                atualizado_em=datetime.now(),
            )

            print_historico = {
                "id_detalhes": det.id,
                "id_rubrica_vinculo": rubrica_vinculo.id if rubrica_vinculo else None,
                "id_geral": tipada.geral.nome,
                "id_tipada": tipada.descricao,
            }

            print(f"Criando histórico: {print_historico}")
            criados += 1

            # db.session.add(historico)

        # db.session.commit()

        print("\n===== RESUMO =====")
        print(f"Total de Detalhes processados: {total}")
        print(f"Ignorados por nome: {ignorados}")
        print(f"Sem Tipada correspondente: {sem_tipada}")
        print(f"Sem Rubrica correspondente: {sem_rubrica}")
        print(f"Históricos prontos para inserção: {criados}")
        print("==================\n")
        if casos_sem_tipada:
            print("---- Casos SEM TIPADA ----")
            for c in casos_sem_tipada:
                print(c)
            print("--------------------------\n")

        if casos_sem_rubrica:
            print("---- Casos SEM RUBRICA ----")
            for c in casos_sem_rubrica:
                print(c)
            print("----------------------------\n")


if __name__ == "__main__":
    print("Populano fiote pera ai")
    gerar_historico_basico()