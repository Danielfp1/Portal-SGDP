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
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Servidor import Servidor
    from app.models.base.Referencia import Referencia
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.sistema_de_cadastro_de_processos.TabelaSuperintendente import TabelaSuperintendente

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class ProcessosPGE(db.Model):
    
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_PROCESSOS_PGE'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    servidor_id:                    Mapped[Optional[int]] = mapped_column(db.ForeignKey('SGDP_SERVIDORES.id')) # Id referente ao vínculo provido da tabela SGDP_VINCULOS.
    processo:                       Mapped[int] = mapped_column(String(255)) # Número do processo.
    autos_judiciais:                Mapped[Optional[int]] = mapped_column(String(1000)) # Data de autuação do processo.
    referencia_id:                  Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_REFERENCIAS.id"))
    usuario_id:                     Mapped[Optional[int]] = mapped_column(db.ForeignKey("SGDP_SISTEMA_ACESSOS_USUARIOS.id"))
    observacao:                     Mapped[Optional[str]] = mapped_column(String(255)) # Observação a respeito do registro
    periodo:                        Mapped[Optional[str]] = mapped_column(String(255)) # Período de Análise
    evento_oficio:                  Mapped[Optional[int]] = mapped_column(String(15)) # Número de evento gerado via serviço API SEI.
    evento_decisao_judicial:        Mapped[Optional[int]] = mapped_column(String(15)) # Número de evento gerado via serviço API SEI.
    verificado_pge:                 Mapped[Optional[int]] = mapped_column(String(1)) # 0 Verificar, 1 Cadastrado Via Api, 2 Cadastrado Manualmente.
    usuario_ciente:                 Mapped[Optional[str]] = mapped_column(String(1000)) # Registra o usuario_id do usuário que marcou ciência do processo novo.
    verificado_sgdp:                Mapped[Optional[int]] = mapped_column(String(1)) # 0 Verificar, 1 Verificado.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    prazo_solicitacao:              Mapped[Optional[str]] = mapped_column(String(255)) # Prazo para solicitação de informações adicionais.
    nome_servidor:                  Mapped[Optional[str]] = mapped_column(String(255)) # Nome do servidor vinculado ao processo.
    lotacao_servidor:               Mapped[Optional[str]] = mapped_column(String(255)) # Lotação do servidor vinculado ao processo.
    cpf_servidor:                   Mapped[Optional[str]] = mapped_column(String(14)) # CPF do servidor.
    criado_pge:                     Mapped[Optional[str]] = mapped_column(String(1)) # 0 Não, 1 Sim. Indica se o processo foi criado via API PGE.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    servidor:           Mapped["Servidor"] = db.relationship("Servidor", back_populates='processo_pge')
    referencia:         Mapped["Referencia"] = db.relationship("Referencia")
    usuario:            Mapped['Usuario'] = db.relationship("Usuario", back_populates='')