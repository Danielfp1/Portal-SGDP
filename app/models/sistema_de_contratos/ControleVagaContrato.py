# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String, and_, or_
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db
from app.models.sistema_de_contratos.VagaContrato import VagaContrato
from app.models.sistema_de_contratos.QuantitativoCargoContrato import QuantitativoCargoContrato
from app.models.base.Cargo import Cargo

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_contratos.VagaContrato import VagaContrato
    from app.models.sistema_de_contratos.inclusao.Contrato import Contrato

# =================================================================================================================================================================
# Model de ControleVaga
# =================================================================================================================================================================

class ControleVagaContrato(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CONTRATOS_CONTROLE_VAGAS'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True) # Chave de identificação da tabela 
    vaga_id:                    Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_CONTRATOS_VAGAS.id')) # Chave estrangeira que corresponde a vaga ocupada
    contrato_id:                Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_CONTRATOS_INCLUSAO_CONTRATOS.id')) # Chave estrangeira que corresponde ao contrato que ocupa
    data_inicio:                Mapped[date] = mapped_column() # Data referente ao inicio da ocupação da vaga
    data_fim:                   Mapped[Optional[date]] = mapped_column() # Data referente ao fim da ocupação da vaga
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.


# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vaga:          Mapped["VagaContrato"] = db.relationship("VagaContrato", back_populates="controle_vaga")
    contrato:      Mapped["Contrato"] = db.relationship("Contrato", back_populates="controle_vaga")

    @staticmethod
    def vagas_disponiveis(cargo_id: int, unidade_id: Optional[int] = None):
        """Retorna uma query de vagas disponíveis para um cargo (e opcionalmente para uma unidade)."""

        from app.models.sistema_de_contratos.VagaContrato import VagaContrato
        from app.models.sistema_de_contratos.QuantitativoCargoContrato import QuantitativoCargoContrato
        from app.models.base.Cargo import Cargo

        hoje = datetime.now().date()
        ocupacao_ativa = or_(ControleVagaContrato.data_fim.is_(None), ControleVagaContrato.data_fim > hoje)

        query = VagaContrato.query\
            .join(QuantitativoCargoContrato, QuantitativoCargoContrato.id == VagaContrato.quantitativo_id)\
            .join(Cargo, Cargo.id == QuantitativoCargoContrato.cargo_id)\
            .outerjoin(
                ControleVagaContrato,
                and_(
                    ControleVagaContrato.vaga_id == VagaContrato.id,
                    ocupacao_ativa,
                ),
            )\
            .filter(
                VagaContrato.extinta == False,
                Cargo.id == cargo_id,
                ControleVagaContrato.id.is_(None),
            )

        if unidade_id is not None:
            query = query.filter(VagaContrato.unidade_id == unidade_id)

        return query