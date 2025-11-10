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
from app.models.sistema_de_inclusao.QuantitativoCargo import QuantitativoCargo
from app.models.sistema_de_inclusao.Inclusao import Inclusao
from app.models.base.Cargo import Cargo

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.CoordenacaoRegional import CoordenacaoRegional
    from app.models.base.Unidade import Unidade
    from app.models.sistema_de_contratos.ControleVaga import ControleVaga

# =================================================================================================================================================================
# Model de Cargo
# =================================================================================================================================================================

class Vaga(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CONTRATOS_VAGAS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True) # Chave de identificação
    quantitativo_id:            Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_SISTEMA_CONTRATOS_QUANTITATIVOS_CARGOS.id')) # Chave que relaciona as informações da vaga
    coordenacao_regional_id:    Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_COORDENACOES_REGIONAIS.id')) # Chave que guarda a unidade de pertencimento
    unidade_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id')) 
    observacao:                 Mapped[Optional[str]] = mapped_column(String(100))
    extinta:                    Mapped[bool] = mapped_column(server_default=db.false()) # Indica se a vaga foi extinta.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    unidade:                    Mapped["Unidade"] = db.relationship("Unidade")
    coordenacao_regional:       Mapped["CoordenacaoRegional"] = db.relationship("CoordenacaoRegional")
    quantitativo:               Mapped["QuantitativoCargo"] = db.relationship("QuantitativoCargo", back_populates='vagas')
    controle_vaga:              Mapped[List["ControleVaga"]] = db.relationship("ControleVaga", back_populates="vaga")

# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================

    @property
    def esta_ocupada(self) -> bool:
        """Retorna um boolean indicando se a vaga está disponível."""
        
        inclusao_ativa = Inclusao.query\
            .filter(Inclusao.vaga_id == self.id, 
                or_(Inclusao.data_fim.is_(None), Inclusao.data_fim > datetime.now))\
            .first()

        if inclusao_ativa:
            return True
        
        return False
    
    @staticmethod
    def vagas_disponiveis(cargo_id: int) -> List["Vaga"]:
        """Retorna uma lista de vagas disponíveis para serem utilizadas em uma inclusão."""
        return Vaga.query\
            .join(QuantitativoCargo, QuantitativoCargo.id == Vaga.quantitativo_id)\
            .join(Cargo, Cargo.id == QuantitativoCargo.cargo_id)\
            .outerjoin(Inclusao, Inclusao.vaga_id == Vaga.id)\
            .filter(
                Vaga.extinta == False,
                Cargo.id == cargo_id,
                or_(Inclusao.id.is_(None), Inclusao.data_fim < datetime.now.date()))
                
    @staticmethod
    def vagas_existentes(cargo_id: int) -> List["Vaga"]:
        """Retorna uma lista de todas as vagas não extintas de um cargo."""
        return Vaga.query\
            .join(QuantitativoCargo, QuantitativoCargo.id == Vaga.quantitativo_id)\
            .join(Cargo, Cargo.id == QuantitativoCargo.cargo_id)\
            .outerjoin(Inclusao, Inclusao.vaga_id == Vaga.id)\
            .filter(Vaga.extinta == False, Cargo.id == cargo_id) 
    
    @staticmethod
    def vagas_extintas(cargo_id: int) -> List["Vaga"]:
        """Retorna uma lista de todas as vagas extintas de um cargo."""
        return Vaga.query\
            .join(QuantitativoCargo, QuantitativoCargo.id == Vaga.quantitativo_id)\
            .join(Cargo, Cargo.id == QuantitativoCargo.cargo_id)\
            .outerjoin(Inclusao, Inclusao.vaga_id == Vaga.id)\
            .filter(Vaga.extinta == True, Cargo.id == cargo_id) 