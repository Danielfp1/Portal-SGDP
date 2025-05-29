# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from typing import TYPE_CHECKING, List, Optional
from datetime import date, datetime

# Imports de terceiros
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
    from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
    from app.models.sistema_processo_seletivo_simplificado.Regiao import Regiao
    from app.models.base.Servidor import Servidor

# =================================================================================================================================================================
# Model de CargoGrupo
# =================================================================================================================================================================

class Inscricao(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    inscricao:                      Mapped[int] = mapped_column() # Incrição do candidato no processo seletivo.
    processo_id:                    Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_PROCESSOS.id'))
    regiao_id:                      Mapped[int] = mapped_column(db.ForeignKey('SGDP_SISTEMA_PROCESSO_SELETIVO_REGIOES.id')) # Id referente à região provida da tabela SGDP_SISTEMA_PROCESSO_SELETIVO_REGIOES.
    disciplina:                     Mapped[str] = mapped_column(String(100)) # Disciplina que o candidato se inscreveu.
    cpf:                            Mapped[str] = mapped_column(String(14)) # CPF do candidato.
    nome:                           Mapped[str] = mapped_column(String(100)) # Nome do candidato.
    nome_mae:                       Mapped[str] = mapped_column(String(100)) # Nome da mãe do candidato.
    sexo:                           Mapped[str] = mapped_column(String(20)) # Sexo do candidato.
    rg:                             Mapped[str] = mapped_column(String(20)) # RG do candidato.
    email:                          Mapped[Optional[str]] = mapped_column(String(100)) # E-mail do candidato.
    telefone_residencial:           Mapped[Optional[str]] = mapped_column(String(20)) # Telefone residencial do candidato.
    telefone_celular:               Mapped[Optional[str]] = mapped_column(String(20)) # Telefone celular do candidato.
    data_nascimento:                Mapped[date] = mapped_column() # Data de nascimento do candidato é utilizada como critério de desempate.
    tipo_formacao:                  Mapped[Optional[str]] = mapped_column(String(50)) # Tipo de formação do candidato. Exemplo: Licenciatura, Bacharelado.
    pontuacao_formacao:             Mapped[Optional[float]] = mapped_column() # Pontuação da formação do candidato.
    pontuacao_curso_complementar:   Mapped[Optional[float]] = mapped_column() # Pontuação do curso complementar do candidato.
    pontuacao_experiencia:          Mapped[Optional[float]] = mapped_column() # Pontuação da experiência do candidato.
    pontuacao_total:                Mapped[Optional[float]] = mapped_column() # Pontuação total do candidato.
    posicao_ampla_concorrencia:     Mapped[Optional[int]] = mapped_column() # Posição do candidato na ampla concorrência.
    posicao_cota_pcds:              Mapped[Optional[int]] = mapped_column() # Posição do candidato no sistema de cotas para PCDs.
    posicao_cota_rf:                Mapped[Optional[int]] = mapped_column() # Posição do candidato no sistema de cotas para RF.
    situacao:                       Mapped[Optional[str]] = mapped_column(String(100)) # Situação da inscrição. Exemplo: Habilitado(a) ou NULL.
    processo_administrativo:        Mapped[Optional[bool]] = mapped_column() # Flag para: "4.4 Não possuir histórico de processo administrativo comum junto ao Sistema Eletrônico de Informações - SEI, que coadune com condutas tipificadas pelo art. 202, da Lei n.º 20.756, de 28 de janeiro de 2020."
    flag_nao_retornar_banco:        Mapped[Optional[bool]] = mapped_column() # Flag que marca que o candidato não deve retornar ao banco de habilitados após a entrevista.
    flag_sub_judice:                Mapped[Optional[bool]] = mapped_column() # Flag que marca que a inscrição foi alterada sub judice.
    flag_apto:                      Mapped[Optional[bool]] = mapped_column() # Flag que marca que a ação foi removida do sub judice.
    flag_inapto:                    Mapped[Optional[bool]] = mapped_column() # Flag que marca que a ação foi removida
    observacao:                     Mapped[Optional[str]] = mapped_column(String(100)) # Observação sobre a marcação das flags.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    processo_seletivo:              Mapped["ProcessoSeletivo"] = db.relationship("ProcessoSeletivo", back_populates='inscricoes')
    regiao:                         Mapped["Regiao"] = db.relationship("Regiao", back_populates='inscricoes')
    convocacoes:                    Mapped[List["Convocacao"]] = db.relationship("Convocacao", back_populates='inscricao')
