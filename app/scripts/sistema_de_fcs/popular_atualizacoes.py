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

from app.config.db import db
from app.config.config import create_context
from app.models.sistema_de_fcs.AtualizacoesTabelas import AtualizacoesTabelas

def popular_atualizacoes_tabelas():
    app = create_context()
    with app.app_context():
        registros = [
            {
                "nome_tabela": "Coluna Detalhes na Ocorrencia",
                "descricao": "Atualização da coluna Detalhes na ocorrência."
            },
            {
                "nome_tabela": "Tabela Detalhes",
                "descricao": "Atualização e sincronização da tabela Detalhes."
            },
            {
                "nome_tabela": "Tabela Base",
                "descricao": "Atualização da tabela Base utilizada nos casos SECAF / GE."
            },
            {
                "nome_tabela": "Tabela Historico",
                "descricao": "Geração e atualização da tabela Histórico de FCs."
            }
        ]

        inseridos = 0

        for reg in registros:
            existe = (
                AtualizacoesTabelas.query
                .filter_by(nome_tabela=reg["nome_tabela"])
                .first()
            )

            if existe:
                print(f"Já existe: {reg['nome_tabela']}")
                continue

            novo = AtualizacoesTabelas(
                nome_tabela=reg["nome_tabela"],
                descricao=reg["descricao"]
            )

            db.session.add(novo)
            inseridos += 1
            print(f"Inserido: {reg['nome_tabela']}")

        if inseridos > 0:
            db.session.commit()
            print(f"\n{inseridos} registros inseridos com sucesso.")
        else:
            print("\nNenhum registro novo para inserir.")

if __name__ == "__main__":
    popular_atualizacoes_tabelas()
