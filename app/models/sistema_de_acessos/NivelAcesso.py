# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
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
    from app.models.sistema_de_acessos.Acesso import Acesso
    from app.models.sistema_de_acessos.PerfilAcesso import PerfilAcesso

# =================================================================================================================================================================
# Model de NivelAcesso
# =================================================================================================================================================================

class NivelAcesso(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_ACESSOS_NIVEIS_ACESSOS'

    # Define as colunas da tabela
    id:                 Mapped[int] = mapped_column(primary_key=True)
    nivel:              Mapped[int] = mapped_column() # Nível de acesso do usuário.
    descricao:          Mapped[str] = mapped_column(String(255)) # Descrição do nível de acesso.
    atualizado_em:      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:          Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    acessos:            Mapped[List["Acesso"]] = db.relationship('Acesso', back_populates='nivel_acesso')
    perfis:             Mapped[List["PerfilAcesso"]] = db.relationship('PerfilAcesso', back_populates='nivel_acesso')