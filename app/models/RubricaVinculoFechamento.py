from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

class RubricaVinculoFechamento(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_RUBRICAS_VINCULOS_FECHAMENTO'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    referencia_id:      Mapped[int] = mapped_column(db.ForeignKey('SGDP_REFERENCIAS.id'))
    vinculo_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'))
    rubrica_id:         Mapped[int] = mapped_column(db.ForeignKey('SGDP_RUBRICAS.id'))