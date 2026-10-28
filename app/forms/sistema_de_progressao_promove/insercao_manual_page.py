import re
import datetime
from abc import ABCMeta

from flask_wtf import FlaskForm
from markupsafe import Markup
from wtforms import SubmitField, FormField, validators, IntegerField, DateField, StringField, SelectField, FloatField, BooleanField, MonthField, FieldList
from wtforms.validators import ValidationError
from wtforms.form import FormMeta

from ._campos_calcular_progressao_page import *


def formatar_dt_fim(string):
    if string != "Em curso":
        return str(datetime.date.fromisoformat(string))
    return "Em curso"


def validar_dt_fim(form, field):
    if field.data.strip() == "Em curso" or re.match(r"^\d{4}-\d{2}-\d{2}$", str(datetime.date.fromisoformat(str(field.data).strip()))):
        return True
    raise ValidationError("Não foi possível validar que a data de fim do acelerador foi marcada como \"Em curso\" ou segue o formato ISO (YYYY-mm-dd).")


class Agente_qtd_processos(FlaskForm):
    qtd = IntegerField()


class Quantia_acelerador(FlaskForm):
    # ---- Aperfeiçoamentos / Titulações ---- #
    aperfeicoamentos = IntegerField(
        label="Aperfeiçoamentos"
    )
    titulacoes = IntegerField(
        label="Titulações acadêmicas"
    )
    # ---- Assunções mensais - Geral ---- #
    cargo_em_comissao = IntegerField(
        label="Cargos em comissão"
    )
    fcs_grats = IntegerField(
        label="FCs/GRATs"
    )
    funcao_designada = IntegerField(
        label="Função designada"
    )
    prioritarias = IntegerField(
        label="Atuação prioritária"
    )
    conselhos_comites = IntegerField(
        label="Conselhos/Comitês/Câmara"
    )
    # ---- Atuações únicas ---- #
    publicacoes_issn = IntegerField(
        label="Pub. ISSN"
    )
    publicacoes_isbn = IntegerField(
        label="Pub. ISBN"
    )
    publicacoes_eventos = IntegerField(
        label="Pub. em eventos"
    )
    publicacoes_patente_cultivar = IntegerField(
        label="Patente/Cultivar"
    )
    estagio_pos_doutoral = IntegerField(
        label="Pós-doutoral"
    )
    # Agente de contratação
    qtd_agente_contratacao = FieldList(IntegerField(
        label="Quantidade de processos"
    ), min_entries=1)
    qtd_gestor_fiscal = FieldList(IntegerField(
        label="Quantidade de processos"
    ), min_entries=1)



class FlaskFormABCMeta(FormMeta, ABCMeta):
    pass


class anexos_servidor_chefia(FlaskForm, metaclass=FlaskFormABCMeta):
    id = IntegerField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    situacao = StringField(
        default="Incluso",
        render_kw={
            "hidden": True,
            "readonly": True
        }
    ) # Sempre "Incluso"
    pontuacao = FloatField(
        default=0.0,
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )

    anexo = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    documento_formatado_anexo = StringField(
        label="Nro. comprovante"
    )
    id_documento_anexo = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    link_acesso_anexo = StringField(
        label="Link comprovante"
    )
    anexo_sei_criado = StringField(
        default="True",
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    dt_inclusao_sei_anexo = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    dt_inclusao_sei = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )

    form_origem_servidor = StringField(
        label="Nro. doc servidor"
    )
    link_acesso_origem_servidor = StringField(
        label="Link doc servidor"
    )
    id_origem_servidor = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    dt_inclusao_sei_servidor = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )

    validacao_chefia = BooleanField(
        label="Validação chefia",
        default=True
    )
    justificativa_chefia = StringField()
    id_origem_chefia = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    form_origem_chefia = StringField(
        label="Nro. doc chefia"
    )
    link_acesso_origem_chefia = StringField(
        label="Link doc chefia"
    )
    dt_validacao_chefia = DateField(
        label="Dt. assinatura chefia"
    )
    dt_inclusao_sei_chefia = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )


class Aperfeicoamentos(anexos_servidor_chefia): # {"aperfeicoamentos": {"pontuacao_rotal": 0, "aperfeicoamentos": {{0}, {1}, {2}}}}
    dt_conclusao = DateField(
        label="Data de conclusão",
        validators=[
            validators.data_required()
        ]
    )
    carga_horaria = FloatField(
        label="Carga Horária",
        validators=[
            validators.data_required()
        ]
    )
    tipo_capacitacao = SelectField(
        label="Tipo da Atividade de Capacitação",
        choices=APERFEICOAMENTOS
    )
    modalidade = SelectField(
        label="Modalidade",
        choices=["Presencial", "Educação à distância - EAD", "Híbrido"],
        validators=[
            validators.data_required()
        ]
    )
    acao_educacional = StringField(
        label="Ação Educacional",
        validators=[
            validators.data_required()
        ]
    )
    instituicao = StringField(
        label="Instituição",
        validators=[
            validators.data_required()
        ]
    )


class Lista_aperfeicoamentos(FlaskForm):
    aperfeicoamentos = FieldList(FormField(Aperfeicoamentos))


class Titulacoes(anexos_servidor_chefia): # {"titulacoes_academicas": {"pontuacao_total": 0, "titulacoes": {{0}, {1}, {2}}}}
    dt_conclusao = DateField(
        label="Data de conclusão",
        validators=[
            validators.data_required()
        ]
    )
    tipo_titulacao = SelectField(
        label="Tipo de Titulação",
        choices=TITULACOES,
        validators=[
            validators.data_required()
        ]
    )
    nome_titulo = StringField(
        label="Nome tituação",
        validators=[
            validators.data_required()
        ]
    )
    instituicao = StringField(
        label="Instituição",
        validators=[
            validators.data_required()
        ]
    )
    area_conhecimento = StringField(
        label="Área do conhecimento",
        validators=[
            validators.data_required()
        ]
    )
    relacao_atribuicoes = StringField(
        label="Relação com atribuições",
        validators=[
            validators.data_required()
        ]
    )
    carga_horaria = FloatField(
        validators=[
            validators.data_required()
        ]
    )
    usado = SelectField(
        label="Utilizado previamente?",
        choices=["Não utilizado previamente", "Utilizado previamente"],
        validators=[
            validators.data_required()
        ]
    ) # "Utilizado previamente" ou "Não utilizado previamente"

    validacao_csef = BooleanField(
        label="Validação CSEF",
        default=True
    )
    justificativa_csef = StringField(
        label="Justificativa CSEF",
        validators=[
            validators.data_required()
        ]
    )
    form_origem_csef = StringField(
        label="Nro. doc CSEF",
        validators=[
            validators.data_required()
        ]
    )
    dt_validacao_csef = DateField(
        label="Dt. assinatura CSEF",
        validators=[
            validators.data_required()
        ]
    )
    id_origem_csef = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    link_acesso_origem_csef = StringField(
        label="Link doc CSEF",
        validators=[
            validators.data_required()
        ]
    )
    dt_inclusao_csef = StringField(
        render_kw={
            "hidden": True,
            "readonly": True,
        },
    )
    dt_inclusao_sei_csef = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )


class Lista_titulacoes(FlaskForm):
    titulacoes = FieldList(FormField(Titulacoes))


class Cargos_em_comissao(anexos_servidor_chefia):
    simbolo = SelectField(
        label="Simbolo",
        choices=sorted(CARGO_EM_COMISSAO),
        validators=[
            validators.data_required()
        ]
    )
    dt_inicio = DateField(
        label="Data de início",
        validators=[
            validators.data_required()
        ]
    )
    dt_fim = StringField(
        label="Data de fim",
        validators=[
            validators.data_required(),
            validar_dt_fim
        ],
        filters=[formatar_dt_fim]
    )
    sem_dt_fim = StringField(
        label="Não preencher",
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    dt_inicio_considerada = DateField(
        label="Não preencher",
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    portaria = StringField(
        label="Portaria",
        validators=[
            validators.data_required()
        ]
    )
    

class Fcs_grats(anexos_servidor_chefia):
    simbolo = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        },
        validators=[
            validators.data_required()
        ]
    )
    valor = SelectField(
        label="Valor",
        choices=FCS_GRATS,
        render_kw={
            "aria-label": "Selecione o valor da função comissionada ou gratificada recebida pelo servidor."
        },
        validators=[
            validators.data_required()
        ]
    )
    dt_inicio = DateField(
        label="Data de início",
        validators=[
            validators.data_required()
        ]
    )
    dt_fim = StringField(
        label="Data de fim",
        validators=[
            validators.data_required(),
            validar_dt_fim
        ],
        filters=[formatar_dt_fim]
    )
    sem_dt_fim = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    dt_inicio_considerada = DateField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    tipo = SelectField(
        label="Tipo",
        choices=["Função Comissionada", "Função Gratificada"],
        validators=[
            validators.data_required()
        ]
    )
    portaria = StringField(
        label="Portaria",
        validators=[
            validators.data_required()
        ]
    )


class Funcao_designada(anexos_servidor_chefia):
    selecione= StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        },
        validators=[
            validators.data_required()
        ],
        default="Houve exercício"
    )
    dt_inicio = DateField(
        label="Data de início",
        validators=[
            validators.data_required()
        ]
    )
    dt_fim = StringField(
        label="Data de fim",
        validators=[
            validators.data_required(),
            validar_dt_fim
        ],
        filters=[formatar_dt_fim]
    )
    sem_dt_fim = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    dt_inicio_considerada = DateField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    valor = StringField(
        label="Simbolo ou Valor",
        validators=[
            validators.data_required()
        ]
    )
    portaria = StringField(
        label="Portaria",
        validators=[
            validators.data_required()
        ]
    )


class Conselhos_comites(anexos_servidor_chefia): # "conselhos_comites" {"pontuacao_total": 0 , "atuacoes": {0}, {1}, {2}}
    selecione = StringField(
        render_kw={
            "hidden": True,
            "readonly": False
        },
        validators=[
            validators.data_required()
        ],
        default="Houve exercício"
    )
    dt_inicio = DateField(
        label="Data de início",
        validators=[
            validators.data_required()
        ]
    )
    dt_fim = StringField(
        label="Data de fim",
        validators=[
            validators.data_required(),
            validar_dt_fim
        ],
        filters=[formatar_dt_fim]
    )
    sem_dt_fim = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    dt_inicio_considerada = DateField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    tipo = SelectField(
        label="Tipo",
        choices=("Conselho", "Comitê", "Câmara técnica", "Comissão", "Grupo de Trabalho"),
        validators=[
            validators.data_required()
        ]
    )
    objeto = StringField(
        label="Objeto",
        validators=[
            validators.data_required()
        ]
    )
    portaria = StringField(
        label="Portaria",
        validators=[
            validators.data_required()
        ]
    )


class Prioritarias(anexos_servidor_chefia):
    selecione = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        },
        validators=[
            validators.data_required()
        ],
        default="Houve exercício"
    )
    dt_inicio = DateField(
        label="Data de início",
        validators=[
            validators.data_required()
        ]
    )
    dt_fim = StringField(
        label="Data de fim",
        validators=[
            validators.data_required(),
            validar_dt_fim
        ],
        filters=[formatar_dt_fim]
    )
    sem_dt_fim = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    dt_inicio_considerada = DateField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    descricao = StringField(
        label="Descrição",
        validators=[
            validators.data_required()
        ]
    )
    portaria = StringField(
        label="Portaria",
        validators=[
            validators.data_required()
        ]
    )


class Mensais_geral(FlaskForm):
    cargo_em_comissao = FieldList(FormField(Cargos_em_comissao))
    fcs_grats = FieldList(FormField(Fcs_grats))
    funcao_designada = FieldList(FormField(Funcao_designada))
    prioritarias = FieldList(FormField(Prioritarias))
    conselhos_comites = FieldList(FormField(Conselhos_comites))


class Publicacoes_issn(anexos_servidor_chefia):
    faixa = SelectField(
        label="Faixa",
        choices=ISSN,
        validators=[
            validators.data_required()
        ]
    )
    titulo = StringField(
        label="Título da obra",
        validators=[
            validators.data_required()
        ]
    )
    periodico = StringField(
        label="Nome do periódico",
        validators=[
            validators.data_required()
        ]
    )
    numero = StringField(
        label="ISSN",
        validators=[
            validators.data_required()
        ]
    )
    relacao = StringField(
        label="Relação com atribuições",
        validators=[
            validators.data_required()
        ]
    )
    dt_publicacao = DateField(
        label="Data da publicação",
        validators=[
            validators.data_required()
        ]
    )
    validacao_csef = BooleanField(
        label="Validação comissão",
        default=True
    )
    justificativa_csef = StringField(
        label="Justificativa comissão",
        validators=[
            validators.data_required()
        ]
    )
    form_origem_csef = StringField(
        label="Nro. doc comissão",
        validators=[
            validators.data_required()
        ]
    )
    dt_validacao_csef = DateField(
        label="Dt. assinatura comissão",
        validators=[
            validators.data_required()
        ]
    )
    id_origem_csef = StringField(
        render_kw={
            "readonly": True,
            "hidden": True
        }
    )
    link_acesso_origem_csef = StringField(
        label="Link doc comissão",
        validators=[
            validators.data_required()
        ]
    )
    dt_inclusao_csef = StringField(
        render_kw={
            "readonly": True,
            "hidden": True
        }
    )
    dt_inclusao_sei_csef = StringField(
        render_kw={
            "readonly": True,
            "hidden": True
        }
    )


class Publicacoes_isbn(anexos_servidor_chefia):
    faixa = SelectField(
        label="Faixa",
        choices=ISBN,
        validators=[
            validators.data_required()
        ]
    )
    titulo = StringField(
        label="Título da obra",
        validators=[
            validators.data_required()
        ]
    )
    editora = StringField(
        label="Editora",
        validators=[
            validators.data_required()
        ]
    )
    numero = StringField(
        label="ISBN",
        validators=[
            validators.data_required()
        ]
    )
    relacao = StringField(
        label="Relação com atribuições",
        validators=[
            validators.data_required()
        ]
    )
    dt_publicacao = DateField(
        label="Data de publicação",
        validators=[
            validators.data_required()
        ]
    )
    validacao_csef = BooleanField(
        label="Validação comissão",
        default=True
    )
    justificativa_csef = StringField(
        label="Justificativa comissão",
        validators=[
            validators.data_required()
        ]
    )
    form_origem_csef = StringField(
        label="Nro. doc comissão",
        validators=[
            validators.data_required()
        ]
    )
    dt_validacao_csef = DateField(
        label="Dt. assinatura comissão"
    )
    id_origem_csef = StringField(
        render_kw={
            "readonly": True,
            "hidden": True
        }
    )
    link_acesso_origem_csef = StringField(
        label="Link doc comissão",
        validators=[
            validators.data_required()
        ]
    )
    dt_inclusao_csef = StringField(
        render_kw={
            "readonly": True,
            "hidden": True
        }
    )
    dt_inclusao_sei_csef = StringField(
        render_kw={
            "readonly": True,
            "hidden": True
        }
    )


class Publicacoes_eventos(anexos_servidor_chefia):
    faixa = SelectField(
        label="Faixa",
        choices=EVENTOS_CIENTIFICOS,
        validators=[
            validators.data_required()
        ]
    )
    titulo = StringField(
        label="Título da obra",
        validators=[
            validators.data_required()
        ]
    )
    nome = StringField(
        label="Nome do evento",
        validators=[
            validators.data_required()
        ]
    )
    relacao = StringField(
        label="Relação com atribuições",
        validators=[
            validators.data_required()
        ]
    )
    dt_aprovacao = DateField(
        label="Data de aprovação",
        validators=[
            validators.data_required()
        ]
    )
    validacao_csef = BooleanField(
        label="Validação comissão",
        default=True
    )
    justificativa_csef = StringField(
        label="Justificativa comissão",
        validators=[
            validators.data_required()
        ]
    )
    form_origem_csef = StringField(
        label="Nro. doc comissão",
        validators=[
            validators.data_required()
        ]
    )
    dt_validacao_csef = DateField(
        label="Dt. assinatura comissão",
        validators=[
            validators.data_required()
        ]
    )
    id_origem_csef = StringField(
        render_kw={
            "readonly": True,
            "hidden": True
        }
    )
    link_acesso_origem_csef = StringField(
        label="Link doc comissão",
        validators=[
            validators.data_required()
        ]
    )
    dt_inclusao_csef = StringField(
        render_kw={
            "readonly": True,
            "hidden": True
        }
    )
    dt_inclusao_sei_csef = StringField(
        render_kw={
            "readonly": True,
            "hidden": True
        }
    )


class Publicacoes_patente_cultivar(anexos_servidor_chefia):
    faixa = SelectField(
        label="Tipo",
        choices=PATENTE_CULTIVAR,
        validators=[
            validators.data_required()
        ]
    )
    descricao = StringField(
        label="Descrição",
        validators=[
            validators.data_required()
        ]
    )
    orgao_registrador = StringField(
        label="Órgão registrador",
        validators=[
            validators.data_required()
        ]
    )
    registro = StringField(
        label="Número do registro",
        validators=[
            validators.data_required()
        ]
    )
    relacao = StringField(
        label="Relação com atribuições",
        validators=[
            validators.data_required()
        ]
    )
    dt_registro = DateField(
        label="Data do registro",
        validators=[
            validators.data_required()
        ]
    )
    validacao_csef = BooleanField(
        label="Validação comissão",
        default=True
    )
    justificativa_csef = StringField(
        label="Justificativa comissão",
        validators=[
            validators.data_required()
        ]
    )
    form_origem_csef = StringField(
        label="Nro. doc comissão",
        validators=[
            validators.data_required()
        ]
    )
    dt_validacao_csef = DateField(
        label="Dt. assinatura comissão",
        validators=[
            validators.data_required()
        ]
    )
    id_origem_csef = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    link_acesso_origem_csef = StringField(
        label="Link doc comissão",
        validators=[
            validators.data_required()
        ]
    )
    dt_inclusao_csef = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    dt_inclusao_sei_csef = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )


class Estagio_pos_doutoral(anexos_servidor_chefia):
    faixa = SelectField(
        label="Faixa",
        choices=POS_DOUTORAL_NO_ORGAO,
        validators=[
            validators.data_required()
        ]
    )
    titulo = StringField(
        label="Título da obra",
        validators=[
            validators.data_required()
        ]
    )
    descricao = StringField(
        label="Descrição",
        validators=[
            validators.data_required()
        ]
    )
    edital = StringField(
        label="Edital",
        validators=[
            validators.data_required()
        ]
    )
    carga_horaria = FloatField(
        label="Carga horária",
        validators=[
            validators.data_required()
        ]
    )
    dt_inicio = DateField(
        label="Data de início",
        validators=[
            validators.data_required()
        ]
    )
    dt_fim = StringField(
        label="Data de fim",
        validators=[
            validators.data_required(),
            validar_dt_fim
        ],
        filters=[formatar_dt_fim]
    )
    duracao = IntegerField(
        label="Duração",
        validators=[
            validators.data_required()
        ]
    )
    validacao_csef = BooleanField(
        label="Validação comissão",
        default=True
    )
    justificativa_csef = StringField(
        label="Justificativa comissão",
        validators=[
            validators.data_required()
        ]
    )
    form_origem_csef = StringField(
        label="Nro. doc comissão",
        validators=[
            validators.data_required()
        ]
    )
    dt_validacao_csef = DateField(
        label="Dt. assinatura comissão",
        validators=[
            validators.data_required()
        ]
    )
    id_origem_csef = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    link_acesso_origem_csef = StringField(
        "Link doc comissão",
        validators=[
            validators.data_required()
        ]
    )
    dt_inclusao_csef = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        },
    )
    dt_inclusao_sei_csef = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )


class Processos_atuados_agente(FlaskForm):
    processo = IntegerField(
        label="Processo SEI",
        validators=[
            validators.data_required()
        ]
    )
    objeto = StringField(
        validators=[
            validators.data_required()
        ]
    )
    portaria = StringField(
        label="Portaria",
        validators=[
            validators.data_required()
        ]
    )
    anexo = StringField(
        render_kw={
            "hidden": True
        }
    )
    id_documento_anexo = IntegerField(
        validators=[
            validators.optional()
        ],
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    documento_formatado_anexo = IntegerField(
        label="Nro. comprovante",
        validators=[
            validators.data_required()
        ]
    )
    link_acesso_anexo = StringField(
        label="Link comprovante"
    )
    anexo_sei_criado = StringField(
        default="True",
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    dt_inclusao_sei_anexo = DateField(
        validators=[
            validators.optional()
        ],
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    validacao_chefia = BooleanField(
        label="Validação chefia",
        default=True
    )
    justificativa_chefia = StringField(
        validators=[
            validators.data_required()
        ]
    )
    dt_validacao_chefia = DateField(
        label="Dt. assinatura chefia",
        validators=[
            validators.optional()
        ]
    )


class Processos_atuados_gestor(FlaskForm):
    processo = IntegerField(
        label="Nro. Processo",
        validators=[
            validators.data_required()
        ]
    )
    objeto = StringField(
        validators=[
            validators.data_required()
        ]
    )
    portaria = StringField(
        validators=[
            validators.data_required()
        ]
    )
    nivel_complexidade = StringField(
        validators=[
            validators.data_required()
        ]
    )
    anexo = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    id_documento_anexo = IntegerField(
        validators=[
            validators.optional()
        ],
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    documento_formatado_anexo = IntegerField(
        label="Nro. comprovante",
        validators=[
            validators.data_required()
        ]
    )
    link_acesso_anexo = StringField(
        label="Link comprovante"
    )
    anexo_sei_criado = StringField(
        default="True",
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    dt_inclusao_sei_anexo = DateField(
        label="Data de início",
        validators=[
            validators.optional()
        ],
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    validacao_chefia = BooleanField(
        label="Validação chefia",
        default=True
    )
    justificativa_chefia = StringField(
        validators=[
            validators.data_required()
        ]
    )
    dt_validacao_chefia = DateField(
        label="Data de início",
        validators=[
            validators.optional()
        ]
    )


class Agente_contratacao(anexos_servidor_chefia):
    qt_processos = IntegerField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    processos_atuados = FieldList(FormField(Processos_atuados_agente))
    faixa = SelectField(
        label="Faixa",
        choices=["I", "II", "III", "IV", "V"],
        validators=[
            validators.data_required()
        ]
    )
    designado = SelectField(
        label="FCRG ou GRG da Redecon?",
        choices=[("checked", "Sim"), ("", "Não")],
        validators=[
            validators.data_required()
        ]
    )
    periodo = IntegerField(
        label="Período no mês",
        validators=[
            validators.data_required()
        ]
    )


class Gestor_fiscal(anexos_servidor_chefia):
    qt_processos = IntegerField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    faixa = SelectField(
        label="Faixa",
        choices=["I", "II", "III", "IV", "V"],
        validators=[
            validators.data_required()
        ]
    )
    periodo = IntegerField(
        validators=[
            validators.data_required()
        ]
    )
    processos_atuados = FieldList(FormField(Processos_atuados_gestor))
    designado = SelectField(
        label="FCRG ou GRG da Redecon?",
        choices=[("checked", "Sim"), ("", "Não")],
        validators=[
            validators.data_required()
        ]
    )
    nivel_qtd = StringField(
        validators=[
            validators.data_required()
        ]
    )


class Atuacoes_unicas(FlaskForm):
    publicacoes_issn = FieldList(FormField(Publicacoes_issn))
    publicacoes_isbn = FieldList(FormField(Publicacoes_isbn))
    publicacoes_eventos = FieldList(FormField(Publicacoes_eventos))
    publicacoes_patente_cultivar = FieldList(FormField(Publicacoes_patente_cultivar))
    estagio_pos_doutoral = FieldList(FormField(Estagio_pos_doutoral))


class Contratos_convenios(FlaskForm):
    agente_contratacao = FieldList(FormField(Agente_contratacao))
    gestor_fiscal = FieldList(FormField(Gestor_fiscal))


class Servidor(FlaskForm):
    nome_servidor = StringField(
        label="Nome do servidor",
        validators=[
            validators.data_required()
        ]
    )
    cpf_servidor = StringField(
        label="CPF do servidor",
        validators=[
            validators.data_required()
        ]
    )
    cargo_efetivo = StringField(
        label="Cargo efetivo do servidor",
        validators=[
            validators.data_required()
        ]
    )
    vinculo_servidor = StringField(
        label="Vinculo",
        validators=[
            validators.data_required()
        ]
    )
    nivel_atual = StringField(
        label="Nível atual",
        validators=[
            validators.data_required()
        ]
    )
    orgao_origem = StringField(
        label="Órgão de origem",
        validators=[
            validators.data_required()
        ]
    )
    orgao_lotacao = StringField(
        label="Órgão de lotação",
        validators=[
            validators.data_required()
        ]
    )
    unidade_lotacao = StringField(
        label="Unidade de lotação",
        validators=[
            validators.data_required()
        ]
    )
    telefone = StringField(
        label="Telefone",
        validators=[
            validators.data_required()
        ]
    )
    e_mail = StringField(
        label="E-mail",
        validators=[
            validators.data_required()
        ]
    )
    aposentadoria_especial = BooleanField(
        label="Aposentadoria especial?",
        validators=[
            validators.optional()
        ]
    )


class Afastamentos(FlaskForm):
    id = IntegerField(
        render_kw={
            "hidden": True,
            "readonly": True
        },
        validators=[
            validators.optional()
        ]       
    )
    dt_inicio = DateField(
        label="Data de início",
        validators=[
            validators.optional()
        ]
    )
    dt_fim = DateField(
        label="Data de fim",
        validators=[
            validators.optional()
        ]
    )
    total_dias = IntegerField(
        label="Total de dias",
        validators=[
            validators.Optional()
        ]
    )
    tipo_afastamento = SelectField(     # ref: https://www.jusbrasil.com.br/legislacao/3012441593/lei-23241-25-go
        label="Tipo do Afastamento",        # Art. 5º
        choices=AFASTAMENTOS,
        validators=[
            validators.Optional()
        ]
    )
    situacao = StringField(
        default="Incluso",
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )


class Efetivo_exercicio(FlaskForm):
    dt_inicio_pontos = DateField(
        validators=[
            validators.data_required()
        ]
    )
    dt_fim_pontos = DateField(
        validators=[
            validators.data_required()
        ]
    )
    processo = IntegerField(
        label="Número do processo",
        validators=[
            validators.data_required()
        ]
    )
    afastamentos_nao_considerados_efetivo_exercicio = FieldList(FormField(Afastamentos), min_entries=1)


class Chefia(FlaskForm):
    nome_chefia = StringField(
        label="Nome da chefia",
        validators=[
            validators.data_required()
        ]
    )
    cpf_chefia = StringField(
        label="CPF da chefia",
        validators=[
            validators.data_required()
        ]
    )
    telefone = StringField(
        label="Telefone da chefia",
        validators=[
            validators.data_required()
        ]
    )
    e_mail = StringField(
        label="E-mail da chefia",
        validators=[
            validators.data_required()
        ]
    )
