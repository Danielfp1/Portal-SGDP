# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    pass

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Ajuste(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_GESTAO_DE_RISCOS_AJUSTES"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    tipo_ajuste:                    Mapped[str] = mapped_column(String(30)) # Tipo de ajuste, ex.: "Inclusão", "Exclusão", "Alteração".
    detalhes_ocorrencia:            Mapped[dict] = mapped_column(db.JSON) # Dados da consulta interna da ocorrência.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
