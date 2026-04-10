# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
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
    pass

# =================================================================================================================================================================
# Model de ProcessosSEI
# =================================================================================================================================================================

class ProcessosSEI(db.Model):

    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_PROCESSOS_SEI'

    # Define as colunas da tabela
    id:                         Mapped[int] = mapped_column(primary_key=True)
    data:                       Mapped[Optional[date]] = mapped_column()
    unidade:                    Mapped[Optional[str]] = mapped_column()
    processo:                   Mapped[str] = mapped_column()
    
    # Campos da visualização detalhada do SEI
    atribuicao:                 Mapped[Optional[str]] = mapped_column()
    anotacao:                   Mapped[Optional[str]] = mapped_column()
    tipo:                       Mapped[Optional[str]] = mapped_column()
    especificacao:              Mapped[Optional[str]] = mapped_column()
    prioridade:                 Mapped[Optional[str]] = mapped_column()
    interessados:               Mapped[Optional[str]] = mapped_column()
    observacao:                 Mapped[Optional[str]] = mapped_column()
    controle_de_prazo:          Mapped[Optional[str]] = mapped_column()
    para_devolver:              Mapped[Optional[str]] = mapped_column()
    aguardando_retorno:         Mapped[Optional[str]] = mapped_column()
    ultima_movimentacao:        Mapped[Optional[int]] = mapped_column() 
    marcadores:                 Mapped[Optional[str]] = mapped_column()
    
    # Informações via api sei: https://sgdp.educacao.go.gov.br/api/sei_api/consultar_procedimento
    data_autuacao:              Mapped[Optional[date]] = mapped_column() # "AndamentoGeracao": {..., "DataHora": "08/10/2024 10:34:51", ...}
    data_envio:                 Mapped[Optional[date]] = mapped_column() # "UltimoAndamento": {..., "DataHora": "16/12/2025 17:11:34", ...}
    unidade_envio:              Mapped[Optional[str]] = mapped_column() # "UltimoAndamento": {..., "Sigla": "SEDUC/SGDP-15916", ...}
    situacao:                   Mapped[Optional[str]] = mapped_column() # "Situacao": "Excluído", "Concluído".   

    # Coluna equivalente a data_envio que será preenchida caso a data_envio esteja inválida.
    data_envio_preenchida:      Mapped[Optional[date]] = mapped_column() # Data de envio preenchida manualmente, caso a data_envio esteja ausente ou seja inválida.

    atualizado_em:              Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                  Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================
