# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

# Imports de terceiros
from sqlalchemy import String, CheckConstraint, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_progressao_promove.Progressao import Progressao

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================


class UnidadeComissionados(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_UNIDADES"
    __table_args__ = (
        UniqueConstraint("id_unidade_ref", name="UQ_FOLHA_COMISSIONADOS_UNID_ID_REF"),
        CheckConstraint("estrutura IN ('BASICA','COMPLEMENTAR')", name="CK_FOLHA_COMISSIONADOS_UNID_ESTRUTURA"),
    )

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    id_unidade_ref:         Mapped[int] = mapped_column()  # "id_unidade" da planilha de estrutura
    codigo_decreto:         Mapped[str] = mapped_column(String(20))  # Código da unidade no Decreto 10.218/2023 (ex.: 2.15.3.1)
    nome:                   Mapped[str] = mapped_column(String(255))  # Nome oficial da unidade
    sigla:                  Mapped[Optional[str]] = mapped_column(String(20))  # Sigla da unidade (ex.: SGDP)
    nivel:                  Mapped[int] = mapped_column()  # Nível hierárquico (1 = Gabinete do Secretário)
    estrutura:              Mapped[str] = mapped_column(String(20))  # BASICA | COMPLEMENTAR
    unidade_pai_id:         Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_FOLHA_PAGAMENTO_COMISSIONADOS_UNIDADES.id"))  # Unidade superior na hierarquia
    ordem:                  Mapped[Optional[int]] = mapped_column()  # Ordem de exibição dentro do nível
    possui_lotacao:         Mapped[bool] = mapped_column(default=True, server_default="1")  # False para unidades que só agrupam cargos (ids 9999x)
    unidade_base_id:        Mapped[Optional[int]] = mapped_column()  # Ponte futura com SGDP_UNIDADES.id (sem FK nesta fase)
    ativo:                  Mapped[bool] = mapped_column(default=True, server_default="1")  # Exclusão lógica
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now)  # Data e hora da criação do registro
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)  # Data e hora da última atualização
    criado_por_id:          Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que criou (nulo na importação)
    atualizado_por_id:      Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id"))  # Servidor que atualizou por último

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    unidade_pai:            Mapped[Optional["UnidadeComissionados"]] = relationship(back_populates="unidades_filhas", remote_side=[id])
    unidades_filhas:        Mapped[List["UnidadeComissionados"]] = relationship(back_populates="unidade_pai")

    