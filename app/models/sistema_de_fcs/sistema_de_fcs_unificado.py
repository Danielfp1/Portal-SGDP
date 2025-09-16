from typing import Optional, List, Optional, TYPE_CHECKING
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from sqlalchemy.sql.sqltypes import Boolean, Integer
from app.config.db import db
from datetime import datetime, date

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_fcs.sistema_de_fcs_ramificado import FCsGeral
    from app.models.sistema_de_fcs.sistema_de_fcs_vagas import FCsVagas


# =================================================================================================================================================================
# Model de FCs Servidores
# =================================================================================================================================================================
    # caracteristica:             Mapped[str] = mapped_column(String(50)) # Detalhar ramificações do tipo da FC

class FCsUnificado(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_DE_FCS_UNIFICADO'

    # Define as colunas da tabela
    # Identificação
    id:                         Mapped[int] = mapped_column(primary_key=True)
    descricao:                  Mapped[str] = mapped_column(String(200)) # Nome da FC/Grat
    simbolo:                    Mapped[str] = mapped_column(String(50)) # Porte/Tipologia 
    tabela_origem:              Mapped[str] = mapped_column(String(50)) # TABELA 1, TABELA 2, etc.

    # Quantidades
    qtd_total:                  Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # Soma das colunas qtd_utilizada_fc|qtd_utilizada_grat + qtd_livre

    data_movimentacao:          Mapped[Optional[date]] = mapped_column() # Data da movimentação
    data_de_termino:            Mapped[Optional[date]] = mapped_column() # Data de término da FC
    caracteristica_geral:       Mapped[Optional[str]] = mapped_column(String(100), nullable=True) # Característica geral da FC
    ordem:                      Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # Ordem de exibição no sistema     
    lotacao:                    Mapped[Optional[str]] = mapped_column(String(100), nullable=True) # Lotação vinculada à FC                 
    
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
    
    fcs_geral:            Mapped[List["FCsGeral"]] = db.relationship("FCsGeral")
    vagas:                Mapped[List["FCsVagas"]] = db.relationship("FCsVagas", back_populates='id_fc_unificado')

