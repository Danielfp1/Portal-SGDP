# Imports padrões
import os
import sys
import re
from sqlalchemy import text

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

# Imports locais
from app.config.db import db
from app.config.config import create_context
from app.models.sistema_de_fcs.Historico_FCs import Historico_FCs
from app.models.base.RubricaVinculo import RubricaVinculo
from app.models.sistema_de_fcs.Detalhes import Detalhes
from app.models.sistema_de_fcs.Tipada import Tipada
from app.models.sistema_de_fcs.Variavel import Variavel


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


def corrigir_variaveis():
    app = create_context()
    with app.app_context():

        print("Limpando coluna id_variavel...")
        db.session.execute(
            text("UPDATE SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_HISTORICO_FCS SET id_variavel = NULL")
        )
        db.session.commit()

        print("Buscando históricos...")
        historicos = db.session.query(Historico_FCs).all()
        total = len(historicos)
        atualizados = 0
        ignorados = 0
        sem_tipada = 0
        sem_variavel = 0

        for i, hist in enumerate(historicos, start=1):

            det = Detalhes.query.get(hist.id_detalhes)
            if not det:
                print(f"[{i}/{total}] ERRO: Detalhes {hist.id_detalhes} não encontrado")
                ignorados += 1
                continue

            nome = det.detalhe_nome_tipo_ocorrencia.lower()

            # Só processa se tiver "variável"
            if "variável" not in nome and "variavel" not in nome:
                continue

            # Extrair o número da variável
            match = re.search(r"vari[aá]vel\s*(\d+)", nome)
            if not match:
                print(f"[{i}/{total}] Não consegui extrair número da variável para Detalhes {det.id}")
                ignorados += 1
                continue

            numero_variavel = match.group(1)
            variacao = f"VAR {numero_variavel}"

            # Buscar Tipada já associada no histórico
            tipada = Tipada.query.get(hist.id_tipada)
            if not tipada:
                print(f"[{i}/{total}] Tipada não encontrada para histórico {hist.id}")
                sem_tipada += 1
                continue

            # Buscar a Variável associada à Tipada
            variavel = (
                db.session.query(Variavel)
                .filter(
                    Variavel.id_tipada == tipada.id,
                    Variavel.variacao == variacao
                )
                .first()
            )

            if not variavel:
                print(
                    f"[{i}/{total}] Variável {numero_variavel} não encontrada "
                    f"para Tipada {tipada.id} (hist {hist.id})"
                )
                sem_variavel += 1
                continue
            else:
                print(
                    f"Inserindo variável {variavel.id} para "
                    f"Tipada {tipada.id} (hist {hist.id})"
                )

            # Atualiza
            hist.id_variavel = variavel.id
            atualizados += 1

            # Commit parcial pra evitar travar
            if i % 500 == 0:
                db.session.commit()
                print(f"--- Commit parcial ({i}/{total}) ---")

        db.session.commit()

    print("\n===== RESUMO =====")
    print(f"Total processados: {total}")
    print(f"Atualizados com sucesso: {atualizados}")
    print(f"Ignorados (sem ocorrência variável): {ignorados}")
    print(f"Sem Tipada: {sem_tipada}")
    print(f"Variável não encontrada: {sem_variavel}")
    print("====================\n")


# ================================
# MAIN
# ================================

if __name__ == "__main__":
    #corrigir_rubricas_vinculo()
    #corrigir_variaveis()