# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, date
from typing import TYPE_CHECKING, Optional

# Imports de terceiros
from sqlalchemy import String, func
from sqlalchemy.orm import Mapped, mapped_column

# Imports locais
from app.config.db import db

# =================================================================================================================================================================
# Type para o mapping de colunas
# =================================================================================================================================================================

if TYPE_CHECKING:
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Funcao import Funcao
    from app.models.base.Unidade import Unidade

# =================================================================================================================================================================
# Model de Aula
# =================================================================================================================================================================

class Aula(db.Model):
    # Define o nome da tabela no banco de dados
    __tablename__ = 'SGDP_AULAS'

    # Define as colunas da tabela
    id:                             Mapped[int] = mapped_column(primary_key=True)
    vinculo_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_VINCULOS.id')) # Chave estrangeira para a tabela de Vinculos.
    funcao_id:                      Mapped[int] = mapped_column(db.ForeignKey('SGDP_FUNCOES.id')) # Chave estrangeira para a tabela de Funcoes.
    unidade_id:                     Mapped[int] = mapped_column(db.ForeignKey('SGDP_UNIDADES.id')) # Chave estrangeira para a tabela de Unidades.
    codigo_composicao:              Mapped[Optional[int]] = mapped_column()
    composicao:                     Mapped[Optional[str]] = mapped_column(String(255)) # Coluna curso no MDL. Ensino Fundamental Especial II - Anos Iniciais, Educação Especial de Jovens e Adultos - 3ª Etapa.
    serie:                          Mapped[Optional[str]] = mapped_column(String(255)) # Série da aula. 1º, 2º, 3º.
    codigo_turma:                   Mapped[Optional[int]] = mapped_column()
    turma:                          Mapped[Optional[str]] = mapped_column(String(255)) # Turma da aula. 2A, 2B, 2C.
    turno:                          Mapped[Optional[str]] = mapped_column(String(255)) # Turno da aula. Matutino, Vespertino, Noturno.
    integral:                       Mapped[Optional[str]] = mapped_column(String(255)) # Flag para indicar aulas do período integral. Tipo Turma no MDL.
    semestral:                      Mapped[Optional[str]] = mapped_column(String(255)) # Flag para indicar aulas semestrais.
    codigo_disciplina:              Mapped[Optional[int]] = mapped_column() 
    disciplina:                     Mapped[Optional[str]] = mapped_column(String(100)) # Disciplina da aula. Matemática, história, geografia.
    base_matriz:                    Mapped[Optional[str]] = mapped_column(String(255)) # Base da matriz curricular. Base Nacional Comum, Parte Diversificada.
    codigo_area_do_conhecimento:    Mapped[Optional[int]] = mapped_column()
    area_do_conhecimento:           Mapped[Optional[str]] = mapped_column(String(255)) # Área de conhecimento da disciplina. Linguagens, Matemática, Ciências Humanas.
    carga_horaria_matriz:           Mapped[Optional[int]] = mapped_column() # Carga horária da matriz curricular.
    carga_horaria_aulas:            Mapped[Optional[int]] = mapped_column() # Carga horária semanal da aula em hora-aula.
    carga_horaria_horas:            Mapped[float] = mapped_column(nullable=False) # Carga horária semanal da aula em hora-relógio.
    substituicao:                   Mapped[Optional[str]] = mapped_column(String(255)) # Flag ou comentário para indicar aula de substituição.
    fase:                           Mapped[Optional[str]] = mapped_column(String(255)) # Fase da aula. Ensino Fundamental, Ensino Médio.
    ensino_modalidade:              Mapped[Optional[str]] = mapped_column(String(255)) # Ensino Regular, Educação Especial, Educação de Jovens e Adultos, etc.
    ensino_nivel:                   Mapped[Optional[str]] = mapped_column(String(255)) # Nível do ensino. Ensino Fundamental, Ensino Médio, Educação Infantil, etc.
    data_inicio:                    Mapped[Optional[date]] = mapped_column() # Data de início da modulação mostrada no analítico. Não recomendado de uso para cálculos pelos motivos indicados na data_fim.
    data_fim:                       Mapped[Optional[date]] = mapped_column() # Data de fim da modulação. Não é possível detectar a data de fim da modulação dos servidores administrativos de forma precisa, pois a modulação desaparece do analítico quando é finalizada.
    data_aparicao:                  Mapped[date] = mapped_column(default=datetime.now(), server_default=func.now()) # Data que a nova modulação foi detectada no analítico.
    data_retirada:                  Mapped[Optional[date]] = mapped_column() # Data que a modulação sumiu do analítico, indicando que foi finalizada, mas não é necessariamente igual à data_fim.
    atualizado_em:                  Mapped[datetime] = mapped_column(default=datetime.now(), onupdate=datetime.now()) # Data e hora da última atualização do registro.
    criado_em:                      Mapped[datetime] = mapped_column(default=datetime.now()) # Data e hora da criação do registro.

# =================================================================================================================================================================
# Relacionamentos com as outras tabelas
# =================================================================================================================================================================

    vinculo:                        Mapped["Vinculo"] = db.relationship("Vinculo", back_populates='aulas')
    funcao:                         Mapped["Funcao"] = db.relationship("Funcao", back_populates='aulas')
    unidade:                        Mapped["Unidade"] = db.relationship("Unidade", back_populates='aulas')