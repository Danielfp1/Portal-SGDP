# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para reordenar os ids de SGDP_FERIAS por vínculo e, dentro do vínculo, das férias mais antigas para as mais novas."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
from sqlalchemy import text

# Imports locais
from app.config.config import create_context
from app.config.db import db

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para acessar o banco de dados
    app = create_context()
    with app.app_context():

        # Conta as linhas antes de mexer, para conferir no fim
        linhas_antes = db.session.execute(text("SELECT COUNT(*) FROM SGDP_FERIAS;")).scalar()

        # Copia as férias para uma tabela à parte já numerando na ordem final. O MAXDOP 1 é o que garante que
        # o IDENTITY seja distribuído na ordem do ORDER BY
        db.session.execute(text("""
            SELECT IDENTITY(INT, 1, 1) AS id,
                   vinculo_id, inicio_aquisitivo, fim_aquisitivo, inicio_gozo, fim_gozo,
                   parcela, dias, tipo, processo, atualizado_em, criado_em
            INTO   SGDP_FERIAS_ORDENADA
            FROM   SGDP_FERIAS
            ORDER  BY vinculo_id, inicio_aquisitivo, parcela, inicio_gozo
            OPTION (MAXDOP 1);
        """))

        # Esvazia a tabela e devolve as férias com os ids na ordem nova
        db.session.execute(text("TRUNCATE TABLE SGDP_FERIAS;"))
        db.session.execute(text("""
            SET IDENTITY_INSERT SGDP_FERIAS ON;

            INSERT INTO SGDP_FERIAS (id, vinculo_id, inicio_aquisitivo, fim_aquisitivo, inicio_gozo,
                                     fim_gozo, parcela, dias, tipo, processo, atualizado_em, criado_em)
            SELECT id, vinculo_id, inicio_aquisitivo, fim_aquisitivo, inicio_gozo,
                   fim_gozo, parcela, dias, tipo, processo, atualizado_em, criado_em
            FROM   SGDP_FERIAS_ORDENADA
            ORDER  BY id;

            SET IDENTITY_INSERT SGDP_FERIAS OFF;
        """))

        # Remove a tabela à parte e confirma tudo de uma vez
        db.session.execute(text("DROP TABLE SGDP_FERIAS_ORDENADA;"))
        db.session.commit()

        # Confere o total e mostra o começo da tabela
        linhas_depois = db.session.execute(text("SELECT COUNT(*) FROM SGDP_FERIAS;")).scalar()
        print(f"Linhas antes: {linhas_antes} | Linhas depois: {linhas_depois}")
        for linha in db.session.execute(text("SELECT TOP 20 id, vinculo_id, inicio_aquisitivo, parcela, inicio_gozo, tipo, processo FROM SGDP_FERIAS ORDER BY id;")):
            print(linha)
