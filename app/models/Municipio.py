from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

class Municipio(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_MUNICIPIOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    nome:                       Mapped[str]
    coordenacao_regional_id:    Mapped[int] = mapped_column(db.ForeignKey('SGDP_COORDENACOES_REGIONAIS.id'))
