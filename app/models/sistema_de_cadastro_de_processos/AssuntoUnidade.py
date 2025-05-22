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
    from app.models.base.Unidade import Unidade
    from app.models.sistema_de_cadastro_de_processos.CadastroProcesso import CadastroProcesso

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class AssuntoUnidade(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CADASTRO_PROCESSOS_ASSUNTOS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    unidade_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id')) # Id da unidade que o servidor está modulado.
    sub_unidade:                    Mapped[str] = mapped_column(String(100)) # Subunidade criadas no SEI que não possuem pessoas moduladas, mas recebem processos.
    descricao:                      Mapped[str] = mapped_column(String(255)) # Assunto do processo.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    unidade:                        Mapped['Unidade'] = db.relationship('Unidade', back_populates='assuntos') # Relacionamento com a tabela SGDP_UNIDADES.
    processos:                      Mapped[List['CadastroProcesso']] = db.relationship('CadastroProcesso', back_populates='assunto') # Relacionamento com a tabela SGDP_SISTEMA_CADASTRO_PROCESSOS_PROCESSOS.