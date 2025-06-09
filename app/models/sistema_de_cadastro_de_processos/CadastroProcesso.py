# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Servidor import Servidor
    from app.models.sistema_de_cadastro_de_processos.AssuntoUnidade import AssuntoUnidade
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_declaracoes_da_suponto.DeclaracaoSUPONTO import DeclaracaoSUPONTO

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class CadastroProcesso(db.Model):
    
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_CADASTRO_PROCESSOS_PROCESSOS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    numero_processo:                Mapped[str] = mapped_column(String(20)) # Número do processo.
    assunto_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_CADASTRO_PROCESSOS_ASSUNTOS.id')) # Id do assunto relacionado ao processo.
    data_autuacao:                  Mapped[date] = mapped_column() # Data de autuação do processo.
    servidor_id:                    Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id')) # Id do vínculo do servidor relacionado ao processo.
    vinculo_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Id do vínculo do servidor relacionado ao processo.
    servidor_externo:               Mapped[bool] = mapped_column(server_default=db.false()) # Indica se o servidor é da SEDUC ou não.
    cpf_servidor_externo:           Mapped[Optional[str]] = mapped_column(String(14)) # CPF do servidor externo.
    nome_servidor_externo:          Mapped[Optional[str]] = mapped_column(String(255)) # Nome do servidor externo.
    observacao:                     Mapped[Optional[str]] = mapped_column(String(255)) # Observação sobre o processo.
    excluido:                       Mapped[bool] = mapped_column(server_default=db.false()) # Indica se o registro foi excluído.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                       Mapped['Servidor'] = db.relationship('Servidor', back_populates='processos') # Relacionamento com a tabela SGDP_SERVIDORES.
    vinculo:                        Mapped['Vinculo'] = db.relationship('Vinculo', back_populates='processos') # Relacionamento com a tabela SGDP_VINCULOS.
    assunto:                        Mapped['AssuntoUnidade'] = db.relationship('AssuntoUnidade', back_populates='processos') # Relacionamento com a tabela SGDP_SISTEMA_CADASTRO_PROCESSOS_ASSUNTOS.
    declaracoes_suponto:            Mapped['DeclaracaoSUPONTO'] = db.relationship('DeclaracaoSUPONTO', back_populates='processo') # Relacionamento com a tabela SGDP_SISTEMA_DECLARACOES_SUPONTO_DECLARACOES.
