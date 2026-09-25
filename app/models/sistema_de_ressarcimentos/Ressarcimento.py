# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy import String, Text, Integer, Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_ressarcimentos.RessarcimentoValores import RessarcimentoValores
    from app.models.sistema_de_ressarcimentos.DadosCessao import DadosCessao
    from app.models.base.Referencia import Referencia
    from app.models.sistema_de_acessos.Usuario import Usuario
    
# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Ressarcimento(db.Model):
    # Definir o nome da tabela no banco de dados
    __tablename__= "SGDP_SISTEMA_RESSARCIMENTOS_RESSARCIMENTOS"
    
    __table_args__ = (
        UniqueConstraint(
            "cessao_id",
            "referencia_id",
            name="uq_ressarcimento_cessao_referencia"
        ),
    )
    
    # Define as colunas da tabela
    id: Mapped[int] = mapped_column(primary_key=True)
    cessao_id: Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_RESSARCIMENTOS_DADOS_CESSAO.id"), nullable=False)
    referencia_id: Mapped[int] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id"),nullable=False)
    # usuario_id: Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id"),nullable=False) # Verificar se deu certo, depois
    observacao: Mapped[str] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(30))
    data_pagamento: Mapped[date] = mapped_column(nullable=True)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)
    atualizado_em: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    
    # =================================================================================================================================================================
    # Relacionamentos com as outras tabelas
    # =================================================================================================================================================================

    valores: Mapped[List["RessarcimentoValores"]] = db.relationship("RessarcimentoValores",
        back_populates="ressarcimento", 
        cascade="all, delete-orphan"                               
    )
    
    cessao: Mapped["DadosCessao"] = db.relationship("DadosCessao")
    
    referencia: Mapped["Referencia"] = db.relationship("Referencia", back_populates = 'ressarcimentos')

    