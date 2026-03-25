from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, Integer, Boolean, Float, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, date
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Ocorrencia import Ocorrencia

# =================================================================================================================================================================
# Model de Entidade Geral do Sistema de FCs e Gratificações
# =================================================================================================================================================================

class OcorrenciaParaAtualizar(db.Model):
    # Nome da tabela no banco
    __tablename__ = 'SGDP_SISTEMA_DE_FCS_E_GRATIFICACOES_OCORRENCIAS_PARA_ATUALIZAR'

    # PK
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Dados
    id_ocorrencia: Mapped[int] = mapped_column(db.ForeignKey("SGDP_OCORRENCIAS.id"), nullable=False)
    data_ocorrencia: Mapped[Optional[date]] = mapped_column(Date, nullable=True, default=date.today)
    status: Mapped[str] = mapped_column(String(50), nullable=False, server_default="PENDENTE")
    status_detalhes: Mapped[str] = mapped_column(String(50), nullable=False, server_default="PENDENTE")
    erro_detalhes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Controle
    atualizado_em: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)
    criado_em: Mapped[datetime] = mapped_column(default=datetime.now)

# =================================================================================================================================================================
# Relacionamentos
# =================================================================================================================================================================
    
    ocorrencia: Mapped["Ocorrencia"] = db.relationship("Ocorrencia")