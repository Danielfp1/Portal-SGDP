from abc import ABCMeta

from flask_wtf import FlaskForm
from markupsafe import Markup
from wtforms import SubmitField, FormField, validators, IntegerField, DateField, StringField, SelectField, FloatField, BooleanField, MonthField, FieldList
from wtforms.validators import ValidationError
from wtforms.form import FormMeta

from ._campos_calcular_progressao_page import *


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
        label="Data de conclusão"
    )
    carga_horaria = FloatField(
        label="Carga Horária"
    )
    tipo_capacitacao = SelectField(
        label="Tipo da Atividade de Capacitação",
        choices=APERFEICOAMENTOS
    )
    modalidade = SelectField(
        label="Modalidade",
        choices=["Presencial", "Educação à distância - EAD", "Híbrido"]
    )
    acao_educacional = StringField(
        label="Ação Educacional"
    )
    instituicao = StringField(
        label="Instituição"
    )


class Lista_aperfeicoamentos(FlaskForm):
    aperfeicoamentos = FieldList(FormField(Aperfeicoamentos))


class Titulacoes(anexos_servidor_chefia): # {"titulacoes_academicas": {"pontuacao_total": 0, "titulacoes": {{0}, {1}, {2}}}}
    dt_conclusao = DateField(
        label="Data de conclusão"
    )
    tipo_titulacao = SelectField(
        label="Tipo de Titulação",
        choices=TITULACOES,
        validators=[
            validators.Optional()
        ]
    )
    nome_titulo = StringField()
    instituicao = StringField()
    area_conhecimento = StringField()
    relacao_atribuicoes = StringField()
    carga_horaria = FloatField()
    usado = SelectField(
        label="Utilizado previamente?",
        choices=["Não utilizado previamente", "Utilizado previamente"]
    ) # "Utilizado previamente" ou "Não utilizado previamente"

    validacao_csef = BooleanField(
        label="Validação CSEF",
        default=True
    )
    justificativa_csef = StringField(
        label="Justificativa CSEF"
    )
    form_origem_csef = StringField(
        label="Nro. doc CSEF"
    )
    dt_validacao_csef = DateField(
        label="Dt. assinatura CSEF"
    )
    id_origem_csef = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    link_acesso_origem_csef = StringField(
        label="Link doc CSEF"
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


class Lista_titulacoes(FlaskForm):
    titulacoes = FieldList(FormField(Titulacoes))


class Cargos_em_comissao(anexos_servidor_chefia):
    simbolo = SelectField(
        label="Simbolo",
        choices=sorted(CARGO_EM_COMISSAO)
    )
    dt_inicio = DateField(
        label="Data de início"
    )
    dt_fim = DateField(
        label="Data de fim"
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
        label="Portaria"
    )
    

class Fcs_grats(anexos_servidor_chefia):
    simbolo = StringField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    valor = SelectField(
        label="Valor",
        choices=FCS_GRATS,
        render_kw={
            "aria-label": "Selecione o valor da função comissionada ou gratificada recebida pelo servidor."
        },
        validators=[
            validators.Optional()
        ]
    )
    dt_inicio = DateField()
    dt_fim = DateField()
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
        choices=["Função Comissionada", "Função Gratificada"]
    )
    portaria = StringField()


class Funcao_designada(anexos_servidor_chefia):
    selecione= SelectField(
        label="Selecione",
        choices=FUNCAO_DESIGNADA,
        render_kw={
            "aria-label": "Selecione se houve exercício de funcao designada executado pelo servidor.",
            "hidden": True,
            "readonly": True
        },
        validators=[
            validators.Optional()
        ]
    )
    dt_inicio = DateField()
    dt_fim = DateField()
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
        label="Simbolo ou Valor"
    )
    portaria = StringField()


class Conselhos_comites(anexos_servidor_chefia): # "conselhos_comites" {"pontuacao_total": 0 , "atuacoes": {0}, {1}, {2}}
    selecione = SelectField(
        label="Selecione",
        choices=CONSELHO_COMITE_CAMARA_COMISSAO_GRUPO,
        render_kw={
            "aria-label": "Selecione se houve exercício de atuação em conselho executado pelo servidor.",
            "hidden": True,
            "readonly": False
        },
        validators=[
            validators.Optional()
        ]
    )
    dt_inicio = DateField()
    dt_fim = DateField()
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
    tipo = StringField()
    objeto = StringField()
    portaria = StringField()


class Prioritarias(anexos_servidor_chefia):
    selecione = SelectField(
        label="Selecione",
        choices=PRIORITARIA,
        render_kw={
            "hidden": True,
            "readonly": True
        },
        validators=[
            validators.Optional()
        ]
    )
    dt_inicio = DateField()
    dt_fim = DateField()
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
    descricao = StringField()
    portaria = StringField()


class Mensais_geral(FlaskForm):
    cargo_em_comissao = FieldList(FormField(Cargos_em_comissao))
    fcs_grats = FieldList(FormField(Fcs_grats))
    funcao_designada = FieldList(FormField(Funcao_designada))
    prioritarias = FieldList(FormField(Prioritarias))
    conselhos_comites = FieldList(FormField(Conselhos_comites))


class Publicacoes_issn(anexos_servidor_chefia):
    faixa = SelectField()
    titulo = StringField()
    periodico = StringField()
    numero = StringField()
    relacao = StringField()
    dt_publicacao = DateField()
    validacao_csef = BooleanField()
    justificativa_csef = StringField()
    form_origem_csef = StringField()
    dt_validacao_csef = StringField()
    id_origem_csef = StringField()
    link_acesso_origem_csef = StringField()
    dt_inclusao_csef = StringField()
    dt_inclusao_sei_csef = StringField()


class Publicacoes_isbn(anexos_servidor_chefia):
    faixa = SelectField()
    titulo = StringField()
    editora = StringField()
    numero = StringField()
    relacao = StringField()
    dt_publicacao = DateField()
    validacao_csef = BooleanField()
    justificativa_csef = StringField()
    form_origem_csef = StringField()
    dt_validacao_csef = StringField()
    id_origem_csef = StringField()
    link_acesso_origem_csef = StringField()
    dt_inclusao_csef = StringField()
    dt_inclusao_sei_csef = StringField()


class Publicacoes_eventos(anexos_servidor_chefia):
    faixa = SelectField()
    titulo = StringField()
    nome = StringField()
    relacao = StringField()
    dt_aprovacao = StringField()
    validacao_csef = BooleanField()
    justificativa_csef = StringField()
    form_origem_csef = StringField()
    dt_validacao_csef = StringField()
    id_origem_csef = StringField()
    link_acesso_origem_csef = StringField()
    dt_inclusao_csef = StringField()
    dt_inclusao_sei_csef = StringField()


class Publicacoes_patente_cultivar(anexos_servidor_chefia):
    faixa = SelectField()
    descricao = StringField()
    orgao_registrador = StringField()
    registro = StringField()
    relacao = StringField()
    dt_registro = StringField()
    validacao_csef = BooleanField()
    justificativa_csef = StringField()
    form_origem_csef = StringField()
    dt_validacao_csef = StringField()
    id_origem_csef = StringField()
    link_acesso_origem_csef = StringField()
    dt_inclusao_csef = StringField()
    dt_inclusao_sei_csef = StringField()


class Estagio_pos_doutoral(anexos_servidor_chefia):
    faixa = SelectField()
    titulo = StringField()
    descricao = StringField()
    edital = StringField()
    carga_horaria = FloatField()
    dt_inicio = DateField()
    dt_fim = DateField()
    duracao = IntegerField()
    validacao_csef = BooleanField()
    justificativa_csef = StringField()
    form_origem_csef = StringField()
    dt_validacao_csef = StringField()
    id_origem_csef = StringField()
    link_acesso_origem_csef = StringField()
    dt_inclusao_csef = StringField()
    dt_inclusao_sei_csef = StringField()


class Atuacoes_unicas(FlaskForm):
    publicacoes_issn = FieldList(FormField(Publicacoes_issn))
    publicacoes_isbn = FieldList(FormField(Publicacoes_isbn))
    publicacoes_eventos = FieldList(FormField(Publicacoes_eventos))
    publicacoes_patente_cultivar = FieldList(FormField(Publicacoes_patente_cultivar))
    estagio_pos_doutoral = FieldList(FormField(Estagio_pos_doutoral))


class Servidor(FlaskForm):
    nome_servidor = StringField(
        label="Nome do servidor"
    )
    cpf_servidor = StringField(
        label="CPF do servidor"
    )
    cargo_efetivo = StringField(
        label="Cargo efetivo do servidor"
    )
    vinculo_servidor = StringField(
        label="Vinculo",
        validators=[
            validators.data_required()
        ]
    )
    nivel_atual = StringField(
        label="Nível atual"
    )
    orgao_origem = StringField(
        label="Órgão de origem"
    )
    orgao_lotacao = StringField(
        label="Órgão de lotação"
    )
    unidade_lotacao = StringField(
        label="Unidade de lotação"
    )
    telefone = StringField(
        label="Telefone"
    )
    e_mail = StringField(
        label="E-mail"
    )
    aposentadoria_especial = BooleanField(
        label="Aposentadoria especial?"
    )


class Afastamentos(FlaskForm):
    id = IntegerField(
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    dt_inicio = DateField()
    dt_fim = DateField()
    total_dias = IntegerField()
    tipo_afastamento = SelectField(     # ref: https://www.jusbrasil.com.br/legislacao/3012441593/lei-23241-25-go
        label="Tipo do Afastamento",        # Art. 5º
        choices=AFASTAMENTOS,           # To-do: Ver como relacionar a tabela de afastamentos adicionados com o Form, criarum form de list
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
    nome_chefia = StringField()
    cpf_chefia = StringField()
    telefone = StringField()
    e_mail = StringField()