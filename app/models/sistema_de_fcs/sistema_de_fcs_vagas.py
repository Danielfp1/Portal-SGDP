# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String, or_
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db
from app.models.sistema_de_fcs.sistema_de_fcs_ramificado import FCsRamificadas
from app.models.base.Cargo import Cargo
from app.models.sistema_de_fcs.sistema_de_fcs_servidores import FCsServidor
from app.models.sistema_de_fcs.sistema_de_fcs_geral import FCsGeral
from app.models.sistema_de_fcs.sistema_de_fcs_unificado import FCsUnificado

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.CoordenacaoRegional import CoordenacaoRegional
    from app.models.base.Unidade import Unidade

# =================================================================================================================================================================
# Model de Cargo
# =================================================================================================================================================================

class FCsVagas(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_DE_FCS_VAGAS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    # fc_ramificado_id:           Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_SISTEMA_DE_FCS_RAMIFICADO.id'))
    fc_unificado_id:            Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_SISTEMA_DE_FCS_UNIFICADO.id'))
    # coordenacao_regional_id:    Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_COORDENACOES_REGIONAIS.id'))
    # unidade_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id'))
    # cargo_id:                   Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_CARGOS.id'))
    natureza:                   Mapped[Optional[str]] = mapped_column(String(50)) # Origem da fc/grat
    observacao:                 Mapped[Optional[str]] = mapped_column(String(100))
    extinta:                    Mapped[bool] = mapped_column(server_default=db.false()) # Indica se a vaga foi extinta.

    # servidor_id:                


    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    # coordenacao_regional:       Mapped["CoordenacaoRegional"] = db.relationship("CoordenacaoRegional")
    # unidade:                    Mapped["Unidade"] = db.relationship("Unidade")
    # id_cargo:                   Mapped["Cargo"] = db.relationship("Cargo")
    # id_fc_ramificada:           Mapped[List["FCsRamificadas"]] = db.relationship("FCsRamificadas")
    id_fc_unificado:            Mapped["FCsUnificado"] = db.relationship("FCsUnificado")
    vagas_fcs:                  Mapped[List["FCsServidor"]] = db.relationship("FCsServidor", back_populates='vaga')

# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================

    @property
    def esta_ocupada(self) -> bool:
        """Retorna um boolean indicando se a vaga está disponível."""
        
        fc_ativa = FCsServidor.query\
            .filter(FCsServidor.vaga_id == self.id, 
                or_(FCsServidor.data_fim.is_(None), FCsServidor.data_fim > datetime.now))\
            .first()

        if fc_ativa:
            return True
        
        return False
    
            # .join(FCsGeral, FCsGeral.id == FCsUnificado.fc_id)\
    @staticmethod
    def vagas_disponiveis(fc_ramificada_id: int) -> List["FCsVagas"]:
        """Retorna uma lista de vagas disponíveis para serem utilizadas em uma FC/Grat."""
        return FCsVagas.query\
            .join(FCsUnificado, FCsUnificado.id == FCsVagas.fc_unificado_id)\
            .join(FCsGeral, FCsGeral.fc_unificada_id == FCsUnificado.id) \
            .join(FCsRamificadas, FCsRamificadas.fc_id == FCsGeral.id) \
            .outerjoin(FCsServidor, FCsServidor.vaga_id == FCsVagas.id)\
            .filter(
                FCsVagas.extinta == False,
                FCsRamificadas.id == fc_ramificada_id,
                or_(FCsServidor.id.is_(None), FCsServidor.data_fim < datetime.now.date())).all()
                
            # .join(FCsGeral, FCsGeral.id == FCsUnificado.fc_id)\
    @staticmethod
    def vagas_existentes(fc_ramificada_id: int) -> List["FCsVagas"]:
        """Retorna uma lista de todas as vagas não extintas de uma FC."""
        return FCsVagas.query\
            .join(FCsUnificado, FCsUnificado.id == FCsVagas.fc_unificado_id)\
            .join(FCsGeral, FCsGeral.fc_unificada_id == FCsUnificado.id) \
            .join(FCsRamificadas, FCsRamificadas.fc_id == FCsGeral.id) \
            .outerjoin(FCsServidor, FCsServidor.vaga_id == FCsVagas.id)\
            .filter(FCsVagas.extinta == False, FCsRamificadas.id == fc_ramificada_id).all()
    
            # .join(FCsGeral, FCsGeral.id == FCsUnificado.fc_id)\
    @staticmethod
    def vagas_extintas(fc_ramificada_id: int) -> List["FCsVagas"]:
        """Retorna uma lista de todas as vagas extintas de uma FC/Grat."""
        return FCsVagas.query\
            .join(FCsUnificado, FCsUnificado.id == FCsVagas.fc_unificado_id)\
            .join(FCsGeral, FCsGeral.fc_unificada_id == FCsUnificado.id) \
            .join(FCsRamificadas, FCsRamificadas.fc_id == FCsGeral.id) \
            .outerjoin(FCsServidor, FCsServidor.vaga_id == FCsVagas.id)\
            .filter(FCsVagas.extinta == True, FCsRamificadas.id == fc_ramificada_id).all()