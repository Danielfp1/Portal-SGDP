# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy import String, Boolean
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
    from app.models.base.Referencia import Referencia
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_cadastro_de_processos.TabelaSuperintendente import TabelaSuperintendente

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class ProcessosGoiasprev(db.Model):
    
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_PROCESSOS_GOIASPREV'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    processo:                       Mapped[int] = mapped_column(String(255)) # Número do processo.
    data_publicacao:                Mapped[date] = mapped_column() # Data de autuação do processo.
    portaria:                       Mapped[str] = mapped_column(String(255)) # Observação sobre o processo.
    referencia_id:                  Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id"))
    usuario_id:                     Mapped[int] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id"))
    paralisado:                     Mapped[bool] = mapped_column(server_default=db.false()) # Coluna para controlar se o processo está devido ou não
    observacao:                     Mapped[Optional[str]] = mapped_column(String(255)) # Observação a respeito do registro
    classficacao:                   Mapped[Optional[str]] = mapped_column(String(20), server_default='A inserir') # Classificação da aposentadoria (Invalidez, Incapacidade, Compulsória, Voluntária e Judicial)
    data_retroativa:                Mapped[Optional[date]] = mapped_column() # Data de retroativa da
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    evento_portaria:                Mapped[Optional[int]] = mapped_column(String(15)) # Número de evento gerado via serviço API SEI.
    verificado_goiasprev:           Mapped[Optional[int]] = mapped_column(String(1)) # 0 Verificar, 1 Cadastrado Via Api, 2 Cadastrado Manualmente.
    processo_novo:                  Mapped[bool] = mapped_column(server_default=db.false()) # 0 Verifiquei que é novo, 1 É novo.
    usuario_ciente:                 Mapped[Optional[str]] = mapped_column(String(1000)) # Registra o usuario_id do usuário que marcou ciência do processo novo.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:            Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='processo_goiasprev')
    referencia:         Mapped["Referencia"] = db.relationship("Referencia")
    usuario:            Mapped['Usuario'] = db.relationship("Usuario", back_populates='')
    processo_superintendente: Mapped["TabelaSuperintendente"] = db.relationship("TabelaSuperintendente", back_populates='processo_gp')