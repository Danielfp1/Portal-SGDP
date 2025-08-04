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
    from app.models.base.Vinculo import Vinculo

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Ocorrencia(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_OCORRENCIAS"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:                     Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    identificador:                  Mapped[Optional[str]] = mapped_column(String(30)) # Identificador da ocorrência registrado na tabela de consultar ocorrências.
    rubrica:                        Mapped[Optional[str]] = mapped_column(String(30)) # Rubrica da ocorrência registrada na tabela de consultar ocorrências.
    tipo_de_ocorrencia:             Mapped[Optional[str]] = mapped_column(String(255)) # Tipo de ocorrência registrada na tabela de consultar ocorrências.
    grupo_de_ocorrencia:            Mapped[Optional[str]] = mapped_column(String(255)) # Grupo de ocorrência registrada na tabela de consultar ocorrências.
    data_da_transacao:              Mapped[Optional[date]] = mapped_column() # Data de transação registrada na tabela de consultar ocorrências.
    data_de_inicio:                 Mapped[Optional[date]] = mapped_column() # Data de início registrada na tabela de consultar ocorrências.
    data_de_termino:                Mapped[Optional[date]] = mapped_column() # Data de término registrada na tabela de consultar ocorrências.
    data_de_invalidacao:            Mapped[Optional[date]] = mapped_column() # Data de invalidacao registrada na tabela de consultar ocorrências.
    dados_da_invalidacao:           Mapped[Optional[str]] = mapped_column(String(30)) # Dados da invalidacao registrada na tabela de consultar ocorrências.
    observacao:                     Mapped[Optional[str]] = mapped_column(String(255)) # Observação da ocorrência registrada na tabela de consultar ocorrências.
    detalhes:                       Mapped[Optional[dict]] = mapped_column(db.JSON) # Dados da consulta interna da ocorrência.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='ocorrencias')
