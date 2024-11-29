# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from typing import TYPE_CHECKING, List
from datetime import date

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
    from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Documento(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_DOCUMENTOS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    inscricao_id:                   Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES.id'))
    tipo:                           Mapped[str]
    numero_documento:               Mapped[str]
    flag_validacao:                 Mapped[bool]
    observacao:                     Mapped[str]

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    inscricao:                      Mapped["Inscricao"] = db.relationship("Inscricao", back_populates='documentos')
    convocacao:                     Mapped["Convocacao"] = db.relationship("Convocacao", back_populates='documento')