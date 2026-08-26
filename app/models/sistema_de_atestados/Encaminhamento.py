# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db
    
# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Unidade import Unidade
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_atestados.EncaminhamentoVinculo import EncaminhamentoVinculo

# =================================================================================================================================================================
# Model de SGDP_SISTEMA_ATESTADOS_ENCAMINHAMENTOS
# =================================================================================================================================================================

class Encaminhamento(db.Model):
    # Nome da tabela no banco dados
    __tablename__ = "SGDP_SISTEMA_ATESTADOS_ENCAMINHAMENTOS"

    # Colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    nivel_analise:              Mapped[int] = mapped_column(nullable=True)   # Define o nível de análise do atestado com base na unidade de lotação (0 - Sem análise, 1 - Análise Coordenação, 2 - Análise Gerência, 3 - Análise Superintendência, 4 - Análise da Folha)
    unidade_lotacao_id:         Mapped[int] = mapped_column(db.ForeignKey("SGDP_UNIDADES.id"), unique=True)  # Unidade de origem do atestado (nível_análise e vinculo_chefia_id se referem à unidade de lotação)
    unidade_superior_id:        Mapped[int] = mapped_column(db.ForeignKey("SGDP_UNIDADES.id"), nullable=True)  # Unidade de destino do atestado.
    vinculo_chefia_id:          Mapped[int] = mapped_column(db.ForeignKey("SGDP_VINCULOS.id"), nullable=True)  # Vínculo do servidor chefia da unidade de lotação (é o responsável por fazer a análise dos atestados, de acordo com o nível de análise da unidade, e encaminhá-los para a unidade superior)
    editado_manualmente:        Mapped[bool] = mapped_column(default=False) # Define se o encaminhamento foi criado/editado manualmente (True) ou se foi gerado automaticamente (False). Se essa coluna for True, o encaminhamento não será afetado por scripts de atualização automática dos encaminhamentos

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    unidade_lotacao:            Mapped["Unidade"] = db.relationship("Unidade", foreign_keys=[unidade_lotacao_id], back_populates="encaminhamento_lotacao")
    unidade_superior:           Mapped["Unidade"] = db.relationship("Unidade", foreign_keys=[unidade_superior_id], back_populates="encaminhamento_superior")
    vinculo_chefia:             Mapped["Vinculo"] = db.relationship("Vinculo", back_populates="encaminhamento")
    encaminhamento_vinculos:    Mapped[List["EncaminhamentoVinculo"]] = db.relationship("EncaminhamentoVinculo", back_populates="encaminhamento")