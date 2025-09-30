from flask import Flask
from app.config.db import db
from app.models.sistema_de_fcs import Especifica, Geral, Historico_Vaga, Ramificada, Vaga, sistema_de_fcs_geral, sistema_de_fcs_ramificado, sistema_de_fcs_servidores, sistema_de_fcs_unificado, sistema_de_fcs_vagas

def create_app():
    """Cria uma instância mínima do Flask só pra rodar o db."""
    app = Flask(__name__)
    app.config.from_object("app.config.settings")  # aponta pras configs do seu projeto
    db.init_app(app)
    return app

def resetar_tabela(nome_tabela):
    app = create_app()
    with app.app_context():
        tabelas = {
            "Geral": Geral,
            "Especifica": Especifica,
            "Vaga": Vaga,
            "Historico_Vaga": Historico_Vaga,
            "Ramificada": Ramificada
        }

        if nome_tabela == "todas":
            # apagar todas na ordem correta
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
    app = create_app()
    with app.app_context():
        # Aqui você vai colocar a lógica de importação específica de cada tabela
        if nome_tabela == "Geral":
            registros = [
                Geral(nome="Centralizada", tabela_referente="TABELA 1", lotacao="Centralizada", qtde_esperada_vagas=203, valor_total_esperado=298444.00, status_ativa=True),
                Geral(nome="Administrativo Educacional", tabela_referente="TABELA 2", lotacao="Centralizada", qtde_esperada_vagas=50, valor_total_esperado=98000.00, status_ativa=True),
                Geral(nome="Assessor/Inspetor/Supervisor - CRE", tabela_referente="TABELA 3", lotacao="CRE", qtde_esperada_vagas=212, valor_total_esperado=459884.50, status_ativa=True),
                Geral(nome="Gestor Escolar", tabela_referente="TABELA 4", lotacao="Escola", qtde_esperada_vagas=728, valor_total_esperado=2370000.00, status_ativa=True),
                Geral(nome="Secretário e CAF", tabela_referente="TABELA 5", lotacao="Escola", qtde_esperada_vagas=858, valor_total_esperado=1585540.00, status_ativa=True),
                Geral(nome="Gestor Escolar CEPI", tabela_referente="TABELA 6", lotacao="Escola", qtde_esperada_vagas=271, valor_total_esperado=927500.00, status_ativa=True),
                Geral(nome="Secretário e CAF CEPI", tabela_referente="TABELA 7", lotacao="Escola", qtde_esperada_vagas=440, valor_total_esperado=903000.00, status_ativa=True),
                Geral(nome="Mediação Tecnológica", tabela_referente="TABELA 8", lotacao="Centralizada", qtde_esperada_vagas=5, valor_total_esperado=12000.00, status_ativa=True),
                Geral(nome="Mediação Tecnológica", tabela_referente="TABELA 9", lotacao="Centralizada", qtde_esperada_vagas=5, valor_total_esperado=12000.00, status_ativa=True),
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
