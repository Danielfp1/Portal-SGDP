from sqlalchemy.orm import Mapped, mapped_column
from datetime import date

from app.config.db import db

class Cargo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_CARGOS'

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    descricao:              Mapped[str]
    cargos_grupos_id:       Mapped[int] = mapped_column(db.ForeignKey('SGDP_CARGOS_GRUPOS.id'))
    estrutura_salarial:     Mapped[str]
    jornada_de_trabalho:    Mapped[str]
    simbolo:                Mapped[str]
    data_de_extincao:       Mapped[date]
