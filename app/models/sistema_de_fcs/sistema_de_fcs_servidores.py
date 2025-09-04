from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from sqlalchemy.sql.sqltypes import Boolean
from app.config.db import db
from datetime import datetime, date

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_fcs.sistema_de_fcs_ramificado import FCsRamificadas
    from app.models.base.RubricaVinculo import RubricaVinculo
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_fcs.sistema_de_fcs_vagas import FCsVagas
    from app.models.base.Cargo import Cargo
    from app.models.base.CargoGrupo import CargoGrupo
    from app.models.base.Funcao import Funcao
    from app.models.base.Unidade import Unidade

# =================================================================================================================================================================
# Model de FCs Servidores
# =================================================================================================================================================================

class FCsServidor(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_DE_FCS_SERVIDORES'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    cpf:                        Mapped[Optional[str]] = mapped_column(String(15))
    nome:                       Mapped[Optional[str]] = mapped_column(String(14))
    vinculo_id:                 Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    fc_id:                      Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_RAMIFICADO.id")) # Id referente a FC do vínculo relacionado.
    rubrica_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_RUBRICAS_VINCULOS.id")) # Rubrica do vinculo
    data_inicio:                Mapped[Optional[date]] = mapped_column() # Data de início da FC no vínculo
    data_fim:                   Mapped[Optional[date]] = mapped_column() # Data de término da FC no vínculo
    vaga_id:                    Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_DE_FCS_VAGAS.id")) # Vaga associada ao vínculo
    cargo_id:                   Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_CARGOS.id')) 
    cargogrupo_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_CARGOS_GRUPOS.id'))
    funcao_id:                  Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_FUNCOES.id'))
    unidade_id:                 Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id'))
    substituicao_vinculo_id:    Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id'))
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# # =================================================================================================================================================================

# # Goiastec não fica Gratificação
    
    cargo:                      Mapped["Cargo"] = db.relationship("Cargo")
    tipo_cargo:                 Mapped["CargoGrupo"] = db.relationship("CargoGrupo")
    funcao:                     Mapped["Funcao"] = db.relationship("Funcao")
    unidade:                    Mapped["Unidade"] = db.relationship("Unidade")
    fc_ramificada:              Mapped["FCsRamificadas"] = db.relationship("FCsRamificadas", back_populates='fcs_servidores')
    rubrica_vinculo:            Mapped["RubricaVinculo"] = db.relationship("RubricaVinculo", back_populates='fcs_servidores')
    vinculo:                    Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='fcs_servidores', foreign_keys=[vinculo_id])
    substituicao_vinculo:       Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='fcs_substituicao', foreign_keys=[substituicao_vinculo_id])
    vaga:                       Mapped["FCsVagas"] = db.relationship("FCsVagas", back_populates='vagas_fcs')