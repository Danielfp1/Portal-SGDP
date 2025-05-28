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
    from app.models.base.Cargo import Cargo

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class CargoGrupo(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_CARGOS_GRUPOS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True) # Código do grupo de cargos. Consultar no RHNET > Cadastro > Cargo.
    descricao:                      Mapped[str] = mapped_column(String(80)) # Descrição do grupo de cargos. Consultar no RHNET > Cadastro > Cargo.
    tipo:                           Mapped[str] = mapped_column(String(50)) # Tipo do grupo de cargos. Consultar no RHNET > Cadastro > Cargo.
    categoria_trabalhador:          Mapped[str] = mapped_column(String(255)) # Categoria do trabalhador. Consultar no RHNET > Cadastro > Cargo.
    unidade_de_pagamento:           Mapped[str] = mapped_column(String(50)) # Unidade de pagamento. Consultar no RHNET > Cadastro > Cargo.
    tipo_de_contrato_de_trabalho:   Mapped[str] = mapped_column(String(80)) # Tipo de contrato de trabalho. Consultar no RHNET > Cadastro > Cargo.
    regime_previdencia:             Mapped[str] = mapped_column(String(50)) # Regime previdenciário. Consultar no RHNET > Cadastro > Cargo.
    status:                         Mapped[str] = mapped_column(String(15)) # Status do grupo de cargos. Consultar no RHNET > Cadastro > Cargo.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    cargos:                         Mapped[List["Cargo"]] = db.relationship("Cargo", back_populates='cargo_grupo')