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
    from app.models.sistema_de_ferias_coletivas.AnalisesFeriasColetivas import AnalisesFeriasColetivas

# =================================================================================================================================================================
# Model de VinculosFeriasColetivas
# =================================================================================================================================================================

class VinculosFeriasColetivas(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FERIAS_COLETIVAS_VINCULOS_FERIAS_COLETIVAS"

    # Define as colunas da tabela
    id:                                 Mapped[int] = mapped_column(primary_key=True)
    ano:                                Mapped[int] = mapped_column() # Id referente ao ano a que as férias se referem.
    vinculo_id:                         Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    analise_inicial:                    Mapped[bool] = mapped_column(server_default=db.false()) # Indica se o vínculo foi analisado positivamente para a participação na Férias Coletivas na primeira análise pela CENTRALIZADA.
    analise_cre:                        Mapped[bool] = mapped_column(server_default=db.false()) # Indica se o vínculo foi analisado positivamente para a participação na Férias Coletivas na segunda análise pela CRE.
    analise_final:                      Mapped[bool] = mapped_column(server_default=db.false()) # Indica se o vínculo foi analisado positivamente para a participação na Férias Coletivas na última análise se houver discrepância entre as análises.
    gozo_antecipado:                    Mapped[bool] = mapped_column(server_default=db.false()) # Indica se o vínculo vai gozar as férias sem receber 1/3.
    status:                             Mapped[Optional[str]] = mapped_column(String(255),default="PENDENTE CRE", server_default="PENDENTE CRE") # Usado para indicar o status do vínculo na Férias Coletivas. Os status possíveis são: PENDENTE CRE, APROVADO, REPROVADO, PENDENTE GEFOP.
    justificativa:                      Mapped[Optional[str]] = mapped_column(String(255)) # Justificativa para a não aprovação do vínculo para a participação na Férias Coletivas (CENTRALIZADA).
    ultima_verificacao_afastamentos:    Mapped[Optional[datetime]] = mapped_column(default=datetime.now) # Data e hora da última verificação de afastamentos do vínculo.
    atualizado_em:                      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                          Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='vinculos_ferias_coletivas')
    analises_ferias:    Mapped[List["AnalisesFeriasColetivas"]] = db.relationship("AnalisesFeriasColetivas", back_populates='ferias')
