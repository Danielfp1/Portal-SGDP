# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from typing import TYPE_CHECKING, List, Optional
from datetime import datetime, date

# Imports de terceiros
from sqlalchemy import String, or_
from sqlalchemy.orm import Mapped, mapped_column
from flask_login import UserMixin # Utilizado para o login do usuário no sistema web

# Imports locais
from app.config.db import db
from app.models.base.Vinculo import Vinculo

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_de_acessos.Usuario import Usuario
    from app.models.base.Endereco import Endereco
    from app.models.base.Contato import Contato
    from app.models.sistema_de_agendamentos.Agendamento import Agendamento
    from app.models.sistema_de_cadastro_de_processos.CadastroProcesso import CadastroProcesso
    from app.models.sistema_de_frequencia.DadosServidor import DadosServidor
    from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR
    from app.models.sistema_de_aposentadoria.Analista import Analista
    from app.models.base.Formacao import Formacao
    from app.models.base.UsuarioSei import UsuarioSei
    from app.models.sistema_de_cadastro_de_processos.ProcessosPGE import ProcessosPGE
    from app.models.sistema_de_atestados.CadastroTerceirizado import CadastroTerceirizado
    from app.models.sistema_de_progressao_promove.MembroComissao import MembroComissao

# =================================================================================================================================================================
# Model de Servidor
# =================================================================================================================================================================

class Servidor(db.Model, UserMixin):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SERVIDORES'

    # Define as colunas da tabela
    id:                     Mapped[int] = mapped_column(primary_key=True)
    cpf:                    Mapped[str] = mapped_column(String(14), unique=True) # CPF do servidor.
    nome:                   Mapped[str] = mapped_column(String(100)) # Nome do servidor.
    data_nascimento:        Mapped[Optional[date]] = mapped_column() # Data de nascimento do servidor.
    sexo:                   Mapped[Optional[str]] = mapped_column(String(1)) # Sexo do servidor. M ou F.
    rg:                     Mapped[Optional[str]] = mapped_column(String(20)) # Número do RG do servidor.
    escolaridade:           Mapped[Optional[str]] = mapped_column(String(150)) # Escolaridade do servidor.
    nome_mae:               Mapped[Optional[str]] = mapped_column(String(100)) # Nome da mãe do servidor.
    atualizado_em:          Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now) # Data e hora da última atualização do registro.
    criado_em:              Mapped[datetime] = mapped_column(default=datetime.now) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    usuario:                Mapped["Usuario"] = db.relationship("Usuario", back_populates='servidor')
    enderecos:              Mapped[List["Endereco"]] = db.relationship("Endereco", back_populates='servidor')
    contatos:               Mapped[List["Contato"]] = db.relationship("Contato", back_populates='servidor')
    vinculos:               Mapped[List["Vinculo"]] = db.relationship("Vinculo", back_populates='servidor')
    agendamentos:           Mapped[List["Agendamento"]] = db.relationship("Agendamento", back_populates='servidor')
    processos:              Mapped[List["CadastroProcesso"]] = db.relationship("CadastroProcesso", back_populates='servidor')
    dados_servidor:         Mapped["DadosServidor"] = db.relationship("DadosServidor", back_populates='servidor')
    pendencias_sfr:         Mapped[List["PendenciaSFR"]] = db.relationship("PendenciaSFR", back_populates='servidor')
    analistas:              Mapped[List["Analista"]] = db.relationship("Analista", back_populates='servidor')
    formacoes:              Mapped[List["Formacao"]] = db.relationship("Formacao", back_populates='servidor')
    usuarios_sei:           Mapped[List["UsuarioSei"]] = db.relationship("UsuarioSei", back_populates='servidor')
    processo_pge:           Mapped[List["ProcessosPGE"]] = db.relationship("ProcessosPGE", back_populates='servidor')
    cadastro_terceirizado:  Mapped["CadastroTerceirizado"] = db.relationship("CadastroTerceirizado", back_populates='servidor')
    membro_comissao:        Mapped["MembroComissao"] = db.relationship("MembroComissao", back_populates='servidor')


# =================================================================================================================================================================
# Métodos da classe
# =================================================================================================================================================================

    @property
    def vinculos_ativos(self) -> List["Vinculo"]:
        """Retorna os vínculos ativos do servidor."""
        return Vinculo.query.filter(Vinculo.servidor_id == self.id, or_(Vinculo.data_fim.is_(None), Vinculo.data_fim > datetime.now())).all()

    @property
    def vinculos_com_modulacoes_ativas(self) -> List["Vinculo"]:
        """Retorna os vínculos com modulações ativas do servidor."""
        return [vinculo for vinculo in self.vinculos_ativos if vinculo.modulacoes_ativas]