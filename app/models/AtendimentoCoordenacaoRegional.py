from sqlalchemy.orm import Mapped, mapped_column
from datetime import time

from app.config.db import db

class AtendimentoCoordenacaoRegional(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_ATENDIMENTOS_COORDENACOES_REGIONAIS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    coordenacao_regional_id:    Mapped[int] = mapped_column(db.ForeignKey('SGDP_COORDENACOES_REGIONAIS.id'))
    horario:                    Mapped[time]
    vagas:                      Mapped[int]