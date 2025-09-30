# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular as novas tabelas do sistema de FCS."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..'))

# Imports locais
from app.config.db import db
from app.config.config import create_context
from app.models.sistema_de_fcs import Especifica, Geral, Historico_Vaga, Ramificada, Vaga, sistema_de_fcs_geral, sistema_de_fcs_ramificado, sistema_de_fcs_servidores, sistema_de_fcs_unificado, sistema_de_fcs_vagas

def resetar_tabela(nome_tabela):
    app = create_context()
    with app.app_context():
        tabelas = {
            "Geral": Geral,
            "Especifica": Especifica,
            "Vaga": Vaga,
            "Historico_Vaga": Historico_Vaga,
            "Ramificada": Ramificada
        }

        if nome_tabela == "todas":
            db.session.query(Historico_Vaga).delete()
            db.session.query(Vaga).delete()
            db.session.query(Ramificada).delete()
            db.session.query(Especifica).delete()
            db.session.query(Geral).delete()
            db.session.commit()
            print("Todas as tabelas resetadas com sucesso!")
        elif nome_tabela in tabelas:
            db.session.query(tabelas[nome_tabela]).delete()
            db.session.commit()
            print(f"Tabela {nome_tabela} resetada com sucesso!")
        else:
            print("Tabela não reconhecida.")


def importar_tabela(nome_tabela):
    app = create_context()
    with app.app_context():
        if nome_tabela == "Geral":
            registros = [
                Geral(nome="Centralizada", tabela_referente="TABELA 1", qtde_esperada_vagas=203, valor_total_esperado=298444.00, status_ativa=True),
                Geral(nome="Administrativo Educacional", tabela_referente="TABELA 2", qtde_esperada_vagas=50, valor_total_esperado=98000.00, status_ativa=True),
                Geral(nome="Assessor/Inspetor/Supervisor", tabela_referente="TABELA 3", qtde_esperada_vagas=212, valor_total_esperado=459884.50, status_ativa=True),
                Geral(nome="Gestor Escolar", tabela_referente="TABELA 4", qtde_esperada_vagas=728, valor_total_esperado=2370000.00, status_ativa=True),
                Geral(nome="Secretário e CAF", tabela_referente="TABELA 5 + 14", qtde_esperada_vagas=1345, valor_total_esperado=2479675.00, status_ativa=True),
                Geral(nome="Gestor Escolar CEPI", tabela_referente="TABELA 6", qtde_esperada_vagas=271, valor_total_esperado=927500.00, status_ativa=True),
                Geral(nome="Secretário e CAF CEPI", tabela_referente="TABELA 7 + 13", qtde_esperada_vagas=563, valor_total_esperado=1164900.00, status_ativa=True),
                Geral(nome="Mediação Tecnológica", tabela_referente="TABELA 8", qtde_esperada_vagas=5, valor_total_esperado=12000.00, status_ativa=True),
                Geral(nome="Gestor/Assessor/Tutor", tabela_referente="TABELA 9", qtde_esperada_vagas=522, valor_total_esperado=1058000.00, status_ativa=True),
                Geral(nome="Agrocolégio Estadual Maguito Vilela", tabela_referente="TABELA 10", qtde_esperada_vagas=9, valor_total_esperado=11500.00, status_ativa=True),
                Geral(nome="Centro de Atendimento Educacional Florescer", tabela_referente="TABELA 11", qtde_esperada_vagas=7, valor_total_esperado=12500.00, status_ativa=True),
                Geral(nome="Centro de Estudo e Pesquisa Ciranda de Arte", tabela_referente="TABELA 12", qtde_esperada_vagas=2, valor_total_esperado=4500.00, status_ativa=True),
                Geral(nome="Complemento de Vencimento", tabela_referente="", qtde_esperada_vagas=0, valor_total_esperado=0.00, status_ativa=True),
                Geral(nome="Dedicação Plena e Integral", tabela_referente="DECRETO 10784", qtde_esperada_vagas=13891, valor_total_esperado=20136925.00, status_ativa=True),
                Geral(nome="Sistema Estruturador das Redes de Gestão", tabela_referente="", qtde_esperada_vagas=52, valor_total_esperado=79500.00, status_ativa=True),
                Geral(nome="Assessor Contábil", tabela_referente="", qtde_esperada_vagas=2, valor_total_esperado=2000.00, status_ativa=True),
                Geral(nome="Redes de Gestão", tabela_referente="", qtde_esperada_vagas=14, valor_total_esperado=33500.00, status_ativa=True),
                Geral(nome="Poder Executivo", tabela_referente="", qtde_esperada_vagas=33, valor_total_esperado=50930.00, status_ativa=True)
            ]
            db.session.add_all(registros)
            db.session.commit()
            print("Tabela Geral populada com sucesso!")
        else:
            print(f"Importação da tabela {nome_tabela} ainda não implementada.")


if __name__ == "__main__":
    print("O que você deseja fazer?")
    print("1 - Resetar tabela")
    print("2 - Importar tabela")
    opcao = input("Escolha (1/2): ")

    if opcao == "1":
        tabela = input("Qual tabela deseja resetar? (Geral/Especifica/Vaga/Historico_Vaga/Ramificada/todas): ")
        resetar_tabela(tabela)
    elif opcao == "2":
        tabela = input("Qual tabela deseja importar? (Geral/Especifica/Vaga/Historico_Vaga/Ramificada): ")
        importar_tabela(tabela)
    else:
        print("Opção inválida")
