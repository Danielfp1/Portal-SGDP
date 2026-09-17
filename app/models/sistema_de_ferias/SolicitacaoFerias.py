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
    from app.models.base.Vinculo import Vinculo
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.base.Referencia import Referencia

# =================================================================================================================================================================
# Model de Solicitação de Férias
# =================================================================================================================================================================

class SolicitacaoFerias(db.Model):
    #  Define o nome da tabela no banco de dados
    __tablename__ = "SGDP_SISTEMA_FERIAS_FERIAS"
    

    # Define as colunas da tabela
    id:                                 Mapped[int]  =  mapped_column(primary_key=True)
    processo:                           Mapped[str]  =  mapped_column(String(15)) # Número de processo relacionado ao pedido de férias.
    vinculo_id:                         Mapped[int]  =  mapped_column(db.ForeignKey("SGDP_VINCULOS.id")) # Indica a qual vinculo id o pedido está relacionado.
    inicio_aquisitivo:                  Mapped[date] =  mapped_column() # Indica o inicio do período aquisitivo do vinculo id relacionado ao pedido.
    fim_aquisitivo:                     Mapped[date] =  mapped_column() # Indica o fim do período aquisitivo do vinculo id relacionado ao pedido.
    inicio_gozo:                        Mapped[date] =  mapped_column() # Indica o inicio do período de gozo das ferias relacionado ao pedido.
    fim_gozo:                           Mapped[date] =  mapped_column() # Indica o fim do período de gozo das ferias relacionado ao pedido.
    dias:                               Mapped[int]  =  mapped_column() # Indica a quantidade de dias gozados nas ferias
    parcela:                            Mapped[str]  =  mapped_column(String(15)) # Indica a parcela atual do pedido
    status:                             Mapped[str]  =  mapped_column() # Indica o status do pedido
    observacao:                         Mapped[Optional[str]] = mapped_column(String(255)) # Observações feitas pelo analista.
    usuario_id:                         Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id")) # Id referente ao usuário que fez o cadastro.
    referencia_id:                      Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id")) # Indica a referência do pedido de férias.
    documento_sei:                      Mapped[Optional[int]] = mapped_column() # Número do documento no SEI relacionado ao pedido de férias.
    automacoes:                         Mapped[Optional[dict]] = mapped_column(db.JSON) # Armazena os dados das automações do pedido de férias.
    atualizado_em:                      Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                          Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    
# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:           Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='ferias_solicitadas')
    usuario:           Mapped["Usuario"] = db.relationship("Usuario", back_populates='ferias_cadastradas')
    referencia:        Mapped["Referencia"] = db.relationship("Referencia", back_populates='ferias_lancadas')