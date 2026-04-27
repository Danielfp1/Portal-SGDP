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
    from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
    from app.models.sistema_de_acessos.Usuario import Usuario

# =================================================================================================================================================================
# Model de VinculosFeriasColetivas
# =================================================================================================================================================================

class AnalisesFeriasColetivas(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FERIAS_COLETIVAS_ANALISES_FERIAS_COLETIVAS"
    

    # Define as colunas da tabela
    id:                                 Mapped[int] = mapped_column(primary_key=True)
    ferias_id:                          Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FERIAS_COLETIVAS_VINCULOS_FERIAS_COLETIVAS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    usuario_id:                         Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    analisado_por:                      Mapped[str] = mapped_column(String(50)) # Indica se de onde veio essa análise.
    analise:                            Mapped[bool] = mapped_column(server_default=db.false()) # Indica se o vínculo foi analisado positivamente para a participação na Férias Coletivas na primeira análise pela CENTRALIZADA.
    justificativa:                      Mapped[Optional[str]] = mapped_column(String(255)) # Justificativa para a não análise positiva do vínculo para a participação na Férias Coletivas (CENTRALIZADA).
    atualizado_em:                      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                          Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
   
# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    ferias:            Mapped["VinculosFeriasColetivas"] = db.relationship("VinculosFeriasColetivas", back_populates='analises_ferias')
    usuario:           Mapped["Usuario"] = db.relationship("Usuario", back_populates='ferias_coletivas')
