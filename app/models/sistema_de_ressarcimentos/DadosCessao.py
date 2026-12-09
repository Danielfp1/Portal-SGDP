# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, List

# Imports de terceiros
from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_ressarcimentos.CessaoVinculos import CessaoVinculos
    from app.models.sistema_de_acessos.Usuario import Usuario
# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class DadosCessao(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_RESSARCIMENTOS_DADOS_CESSAO"

    # Define as colunas da tabela
    # IDENTIFICAÇÃO
    id:                             Mapped[int] = mapped_column(primary_key=True)
    tipo_cessao:                    Mapped[str] = mapped_column(String(15)) # Tipo do processo (entrada ou saída (ressarcimeto ou requerimento)).
  
    # PERÍODO DA CESSÃO
    data_inicio_cessao:             Mapped[date] = mapped_column() # Data de inicio da cessão
    data_fim_cessao:                Mapped[date] = mapped_column() # Data fim da cessão
    
    # ÓRGÃOS ENVOLVIDOS
    origem:                         Mapped[str] = mapped_column(String(255)) # Órgão de origem do servidor
    cessionario:                    Mapped[str] = mapped_column(String(255)) # Órgão que o servidor foi cedido
    onus:                           Mapped[str] = mapped_column(String(20)) # Situação da cessão
    
    # ATO DE CESSÃO
    ato:                            Mapped[str] = mapped_column(String(20)) # Tipo do documento (ato)
    ato_numero:                     Mapped[str] = mapped_column(String(50)) # Número do documento (ato)
    ato_data:                       Mapped[date] = mapped_column() # Data de realização do documento (ato)
    
    processo_cessao:                Mapped[str] = mapped_column(String(15)) # Número do processo da sessão
    processo_ressarcimento:         Mapped[str] = mapped_column(String(15), nullable=True) # Número do processo da situação de pagamento do ressarcimento
    
    # DIÁRIO OFICIAL
    numero_diario_oficial:          Mapped[str] = mapped_column(String(50)) # Número do diário oficial
    data_diario_oficial:            Mapped[date] = mapped_column() # Data do diário oficial
    observacao_diario_oficial:      Mapped[str] = mapped_column(Text, nullable=True) # Observação geral do diário oficial
    
    # RETORNO
    numero_ato_retorno:             Mapped[str] = mapped_column(String(255), nullable=True) # Número do ato
    ato_retorno:                    Mapped[str] = mapped_column(String(255), nullable=True) # Tipo de documento (retorno)
    data_ato_retorno:               Mapped[date] = mapped_column(nullable=True) # Data do documento (ato) de retorno
    data_retorno:                   Mapped[date] = mapped_column(nullable=True) # Data do retorno do servidor (encerra a cessão)
    processo_retorno:               Mapped[str] = mapped_column(String(255), nullable=True) # Número do processo de retorno
    
    # CASA CIVIL
    numero_casa_civil:              Mapped[str] = mapped_column(String(50), nullable=True) # Número de ofício da casa cívil
    data_casa_civil:                Mapped[date] = mapped_column(nullable=True) # Data casa cívil
    
    # DADOS FUNCIONAIS
    cargo_cadastro:                 Mapped[str] = mapped_column(String(100), nullable=True) # Cargo do servidor de entrada
    lotacao_cadastro:               Mapped[str] = mapped_column(String(100), nullable=True)
    
    data_publicacao_retorno:        Mapped[date] = mapped_column(nullable=True)
    tipo_publicacao_retorno:        Mapped[str] = mapped_column(String(50), nullable=True)
    numero_diario_retorno:          Mapped[str] = mapped_column(String(50), nullable=True)
    
    tipo_publicacao_cadastro:       Mapped[str] = mapped_column(String(50), nullable=True)
    
    # CONTROLE SISTEMA
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    


# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    cessao_vinculos:                Mapped[List["CessaoVinculos"]] = db.relationship("CessaoVinculos", back_populates='cessao')
