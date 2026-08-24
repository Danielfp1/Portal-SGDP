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
    from app.models.base.Servidor import Servidor
    from app.models.base.Vinculo import Vinculo
# =================================================================================================================================================================
# Model de Solicitação de Férias
# =================================================================================================================================================================

class ProcessosFerias(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FERIAS_PROCESSOS_FERIAS"
    

    # Define as colunas da tabela
    id:                                 Mapped[int]  =  mapped_column(primary_key=True)
    processo:                           Mapped[str]  =  mapped_column(String(15)) # Número de processo relacionado ao pedido de férias.
    servidor_id:                        Mapped[int]  =  mapped_column(db.ForeignKey("SGDP_SERVIDORES.id")) # Indica a qual servidor id o pedido está relacionado.
    vinculo:                            Mapped[bool] =  mapped_column(db.ForeignKey("SGDP_VINCULOS.vinculo")) # Indica se o pedido está vinculado a um servidor.
# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:           Mapped["Servidor"] = db.relationship("Servidor", back_populates='processos_ferias')
    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='processos_ferias')