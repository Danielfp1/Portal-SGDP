# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_contratos.inclusao.Contrato import Contrato

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class ContratoStatus(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CONTRATOS_INCLUSAO_CONTRATO_STATUS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    status:                         Mapped[str] = mapped_column(String(50)) # Status da contratação. Exemplo: Em análise, Documentação faltando, Incluido em folha.....
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    contratos:                   Mapped[List["Contrato"]] = db.relationship("Contrato", back_populates='status')
