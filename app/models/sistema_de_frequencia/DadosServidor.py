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
    from app.models.base.Servidor import Servidor

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class DadosServidor(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FREQUENCIA_DADOS_SERVIDOR"

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    servidor_id:                    Mapped[int] = mapped_column(db.ForeignKey("SGDP_SERVIDORES.id")) # Id referente ao servidor provido da tabela SGDP_SERVIDORES.
    situacao_funcional:             Mapped[Optional[str]] = mapped_column(String(255)) # Campo da aba de Dados do Servidor.  
    regime:                         Mapped[Optional[str]] = mapped_column(String(255)) # Campo da aba de Dados do Servidor.  
    tipo:                           Mapped[Optional[str]] = mapped_column(String(255)) # Campo da aba de Dados do Servidor.  
    cargos:                         Mapped[Optional[dict]] = mapped_column(db.JSON)    # Campo da aba de Dados do Servidor.
    lotacoes:                       Mapped[Optional[dict]] = mapped_column(db.JSON)    # Campo da aba de Dados do Servidor.
    ch_diaria:                      Mapped[Optional[str]] = mapped_column(String(255)) # Campo da aba de Dados do Servidor.
    ch_semanal:                     Mapped[Optional[str]] = mapped_column(String(255)) # Campo da aba de Dados do Servidor.
    nivel_de_acesso:                Mapped[Optional[str]] = mapped_column(String(255)) # Campo da aba de Dados do Servidor.
    perfil_para_ocorrencia:         Mapped[Optional[str]] = mapped_column(String(255)) # Campo da aba de Dados do Servidor.
    dispensa_de_ponto:              Mapped[Optional[str]] = mapped_column(String(255)) # Campo da aba de Dados do Servidor.
    maquinas_de_ponto:              Mapped[Optional[dict]] = mapped_column(db.JSON)    # Campo da aba de Dados do Servidor.
    tabelas:                        Mapped[Optional[dict]] = mapped_column(db.JSON)    # Campo da aba de Dados do Servidor.
    observacao:                     Mapped[Optional[str]] = mapped_column(String(255)) # Observações. Ex.: Aviso sobre servidor lotado em outro órgão no SFR.
    outros_dados:                   Mapped[Optional[dict]] = mapped_column(db.JSON)    # Escala dos vigias, detalhes da dispensa de ponto, etc.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:                       Mapped["Servidor"] = db.relationship("Servidor", back_populates='dados_servidor')

# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================
    
    @property
    def ultimo_cargo(self) -> dict | None:
        """
        Retorna o último cargo ativo do servidor no SFR.
        """

        if not self.cargos:
            return None
        
        if type(self.cargos[0]) is dict:
            return self.cargos[0]
        
        if type(self.cargos[0]) is list:
            return self.cargos[0][0]
        
        if self.cargos[0] is None:
            return None
        
        raise ValueError("Formato de cargo desconhecido.")