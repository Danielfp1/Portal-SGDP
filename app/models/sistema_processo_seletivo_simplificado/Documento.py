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
    inscricao_id:                   Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES.id')) # Id referente à inscrição provida da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES.
    tipo:                           Mapped[str] = mapped_column(String(50)) # Tipo do documento. Exemplo: Diploma, Certificado, Declaração.
    numero_documento:               Mapped[str] = mapped_column(String(20)) # Número do documento no SEI.
    flag_validacao:                 Mapped[bool] = mapped_column(default=False) # Flag para indicar se o documento foi validado.
    observacao:                     Mapped[Optional[str]] = mapped_column(String(255)) # Observação quanto à validação do documento.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    inscricao:                      Mapped["Inscricao"] = db.relationship("Inscricao", back_populates='documentos')
    convocacao:                     Mapped["Convocacao"] = db.relationship("Convocacao", back_populates='documento')