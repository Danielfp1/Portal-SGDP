from sqlalchemy.orm import Mapped, mapped_column
from datetime import date

from app.config.db import db

class Modulacao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_MODULACOES_FECHAMENTO'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    referencia_id:      Mapped[int] = mapped_column(db.ForeignKey('SGDP_REFERENCIAS.id'))
    vinculo_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'))
    funcao_id:          Mapped[int] = mapped_column(db.ForeignKey('SGDP_FUNCOES.id'))
    unidade_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id'))
    data_inicio:        Mapped[date]
    data_fim:           Mapped[date]
    carga_horaria:      Mapped[int]
