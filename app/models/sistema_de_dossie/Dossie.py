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
    from app.models.sistema_de_dossie.DossieAuditoria import DossieAuditoria

# =================================================================================================================================================================
# Model de Dossie
# =================================================================================================================================================================

class Dossie(db.Model):
    # Define o nome da tabela no banco dados
    __tablename__ = "SGDP_SISTEMA_DOSSIE_DOSSIES"

    # Define as colunas da tabela
    id:                Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    data_admissao:     Mapped[date] = mapped_column()                                                       # data de admissão no estado.
    dossie:            Mapped[str] = mapped_column(String(15))                                              # Número da pasta do dossiê.
    nome_pessoa:       Mapped[str] = mapped_column(String(255))                                             # Nomre do servidor, nos sistemas de tela preta.
    numr_cpf:          Mapped[str] = mapped_column(String(15))                                              # Número do CPF, estão como no tela preta tipo int().
    pesq_cpf:          Mapped[str] = mapped_column(String(15))                                              # Número do CPF para consulta 11 caract, e zeros a esquerda.
    excluir:           Mapped[bool] = mapped_column()                                                       # Flag, para marcar solicitação de exclusão, não são excluidos de fato.
    mae:               Mapped[str] = mapped_column(String(255))                                             # Campo reservado para o nome da mãe, inicialmente veio em branco.
    ataulizado_em:     Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now())    # Data e hora da última atualização do registro.
    criado_em:         Mapped[datetime] = mapped_column(default=datetime.now())                             # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    dossie_auditoria: Mapped[List["DossieAuditoria"]] = db.relationship("DossieAuditoria", back_populates='dossie')