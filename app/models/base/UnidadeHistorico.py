# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Unidade import Unidade
    from app.models.base.CoordenacaoRegional import CoordenacaoRegional
    from app.models.base.Municipio import Municipio

# =================================================================================================================================================================
# Model de UnidadeHistorico
# =================================================================================================================================================================

class UnidadeHistorico(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_UNIDADES_HISTORICO'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    unidade_id:                 Mapped[int] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id')) # Chave estrangeira para a tabela de unidades
    coordenacao_regional_id:    Mapped[int] = mapped_column(db.ForeignKey('SGDP_COORDENACOES_REGIONAIS.id')) # Chave estrangeira para a tabela de coordenações regionais
    municipio_id:               Mapped[int] = mapped_column(db.ForeignKey('SGDP_MUNICIPIOS.id')) # Chave estrangeira para a tabela de municípios
    mdl:                        Mapped[int] = mapped_column(unique=True) # Número único relacionado ao SEI de cada unidade.
    inep:                       Mapped[Optional[int]] = mapped_column(unique=True) # Código relacionado apenas às unidades escolares.
    nome_folha:                 Mapped[str] = mapped_column(String(255)) # Nome da unidade no RHNet.
    nome_analitico:             Mapped[str] = mapped_column(String(255)) # Nome da unidade no arquivo analítico.
    caracteristica:             Mapped[Optional[str]] = mapped_column(String(100)) # Característica da unidade. Exemplo: CEPI 9h, CEPI 7h, etc.
    tipo:                       Mapped[Optional[str]] = mapped_column(String(100)) # Tipo da escola no Escola Estrutura.xlsx do Goiás 360.
    unidade_superior:           Mapped[Optional[int]] = mapped_column() # MDL da unidade superior.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    unidade:                    Mapped["Unidade"] = db.relationship("Unidade", back_populates='historico')
    coordenacao_regional:       Mapped["CoordenacaoRegional"] = db.relationship("CoordenacaoRegional", back_populates='unidades_historico')
    municipio:                  Mapped["Municipio"] = db.relationship("Municipio", back_populates='unidades_historico')