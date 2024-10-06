from sqlalchemy.orm import Mapped, mapped_column

from app.config.db import db

class Unidade(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_UNIDADES'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    coordenacao_regional_id:    Mapped[int] = mapped_column(db.ForeignKey('SGDP_COORDENACOES_REGIONAIS.id'))
    municipio_id:               Mapped[int] = mapped_column(db.ForeignKey('SGDP_MUNICIPIOS.id'))
    mdl:                        Mapped[str]
    inep:                       Mapped[str]
    nome_folha:                 Mapped[str]
    nome_analitico:             Mapped[str]
    caracteristica:             Mapped[str]
    tipo:                       Mapped[str]
    unidade_superior_id:        Mapped[int] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id'))
