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
    from app.models.base.Modulacao import Modulacao
    from app.models.base.Aula import Aula
    from app.models.base.FuncaoHistorico import FuncaoHistorico
    from app.models.sistema_de_inclusao.Inclusao import Inclusao
    from app.models.sistema_de_contratos.inclusao.Contrato import Contrato
    from app.models.sistema_de_gestao_de_riscos.Alocacao import Alocacao
    from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao
    from app.models.base.CHMatriz import CHMatriz

# =================================================================================================================================================================
# Model de Funcao
# =================================================================================================================================================================

class Funcao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_FUNCOES'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True) # Código da função. Consulte em MDL > Manter Funções.
    descricao:                  Mapped[str] = mapped_column(String(100)) # Descrição da função. Consulte em MDL > Manter Funções.
    classificacao:              Mapped[str] = mapped_column(String(50)) # Classificação da função. Consulte em MDL > Manter Funções.
    data_inicio_da_vigencia:    Mapped[date] = mapped_column() # Data de início da vigência da função. Consulte em MDL > Manter Funções.
    data_fim_da_vigencia:       Mapped[Optional[date]] = mapped_column() # Data de fim da vigência da função. Consulte em MDL > Manter Funções.
    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    modulacoes:                 Mapped[List["Modulacao"]] = db.relationship("Modulacao", back_populates='funcao')
    aulas:                      Mapped[List["Aula"]] = db.relationship("Aula", back_populates='funcao')
    contratos:                  Mapped[List["Contrato"]] = db.relationship("Contrato", back_populates='funcao')
    alocacoes:                  Mapped[List["Alocacao"]] = db.relationship("Alocacao", back_populates='funcao')
    solicitacoes:               Mapped[List["Solicitacao"]] = db.relationship("Solicitacao", back_populates='funcao')
    historico:                  Mapped[List["FuncaoHistorico"]] = db.relationship("FuncaoHistorico", back_populates='funcao')
    modulacoes_matriz:          Mapped[List["CHMatriz"]] = db.relationship("CHMatriz", back_populates="funcao")