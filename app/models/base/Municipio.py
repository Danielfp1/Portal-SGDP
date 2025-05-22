# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from typing import TYPE_CHECKING, List, Optional
from datetime import datetime

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.CoordenacaoRegional import CoordenacaoRegional
    from app.models.base.Unidade import Unidade
    from app.models.base.UnidadeHistorico import UnidadeHistorico
    from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao
    from app.models.sistema_processo_seletivo_simplificado.Regiao import Regiao

# =================================================================================================================================================================
# Model de Municipio
# =================================================================================================================================================================

class Municipio(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_MUNICIPIOS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    nome:                       Mapped[str] = mapped_column(String(255), unique=True) # Nome do município.
    nome_rhnet:                 Mapped[Optional[str]] = mapped_column(String(255), unique=True) # Nome do município no sistema RHNet.
    coordenacao_regional_id:    Mapped[int] = mapped_column(db.ForeignKey('SGDP_COORDENACOES_REGIONAIS.id')) # Id referente à coordenação regional provida da tabela SGDP_COORDENACOES_REGIONAIS.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    coordenacao_regional:       Mapped["CoordenacaoRegional"] = db.relationship("CoordenacaoRegional", back_populates='municipios')
    unidades:                   Mapped[List["Unidade"]] = db.relationship("Unidade", back_populates='municipio')
    unidades_historico:         Mapped[List["UnidadeHistorico"]] = db.relationship("UnidadeHistorico", back_populates='municipio')
    regioes:                    Mapped[List["Regiao"]] = db.relationship("Regiao", back_populates='municipio')