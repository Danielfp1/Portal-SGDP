from flask_wtf import FlaskForm
from markupsafe import Markup
from wtforms import SubmitField, FormField, validators, IntegerField, DateField, StringField, SelectField, FloatField, BooleanField, EmailField, FileField, FieldList
from wtforms.validators import ValidationError
from flask_wtf.file import FileRequired, FileAllowed

from ._campos_calcular_progressao_page import (
    NIVEIS,
    TITULACOES,
    ISSN,
    ISBN,
    EVENTOS_CIENTIFICOS,
    PATENTE_CULTIVAR,
    AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS
)




class Buscar_servidor(FlaskForm):
    buscar_field = StringField(
        label="Pesquisar Servidor",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "form-control",
            "style": "width: 500px;",
            "placeholder": "Digite o CPF ou Vínculo do servidor",
            "aria-label": "Digite o CPF ou Vínculo do servidor para pesquisar um servidor específico."
        }
    )
    submit_busca_btn = SubmitField(
        label="Buscar",
        render_kw={
            "class": "btn btn-primary bg-custom-green-1 border-0",
            "aria-label": "Clique para buscar o servidor."
        }
    )


class Docs_dados_servidor_chefia(FlaskForm):
    nome_completo_servidor = StringField(
        label="Nome completo:",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o nome completo do servidor."
        }
    )
    cpf_servidor = StringField(
        label="CPF:",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o CPF do servidor."
        }
    )
    cargo_efetivo_servidor = StringField(
        label="Cargo efetivo:",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o cargo efetivo do servidor."
        }
    )
    cod_vinculo_cargo_servidor = StringField(
        label="Cód. do vínculo do cargo efetivo:",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o código do vínculo do cargo efetivo do servidor."
        }
    )
    nivel_atual_servidor = SelectField(
        label="Classe/Nível atual:",
        choices=NIVEIS,
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o nível atual do servidor."
        }
    )
    orgao_origem_servidor = StringField(
        label="Órgão de origem:",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o órgão de origem do servidor."
        }
    )
    orgao_lotacao_servidor = StringField(
        label="Órgão de lotação:",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o órgão de lotação do servidor."
        }
    )
    unidade_lotacao_servidor = StringField(
        label="Unidade de lotação",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite a unidade de lotação do servidor."
        }
    )
    telefone_servidor = StringField(
        label="Telefone:",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o telefone do servidor."
        }
    )
    e_mail_servidor = EmailField(
        label="E-mail:",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o e-mail do servidor."
        }
    )
    aposentadoria_especial_servidor = SelectField(
        label="Possui direito à aposentadoria especial?",
        choices=["Não possui direito à aposentadoria especial", "Possui direito à aposentadoria especial"],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Selecione se o servidor possui direito a aposentadoria especial."
        }
    )
    vinculo_servidor = IntegerField(
        label="Vínculo",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Vínculo do servidor.",
            "readonly": True
        }
    )
    nome_completo_chefia = StringField(
        label="Nome completo:",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o nome completo do chefe imediato do servidor."
        }
    )
    cpf_chefia = StringField(
        label="CPF:",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o CPF do chefe imediato do servidor."
        }
    )
    telefone_chefia = StringField(
        label="Telefone:",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o telefone do chefe imediato do servidor."
        }
    )
    e_mail_chefia = EmailField(
        label="E-mail:",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o e-mail do chefe imediato do servidor."
        }
    )


class List_docs_aperfeicoamentos(FlaskForm):
    aperfeicoamento_acao_educacional = StringField(
        label="Ação Educacional",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite a ação educacional do aperfeiçoamento."
        }
    )
    aperfeicoamento_tipo = SelectField(
        label="Tipo",
        choices=("Alinhamento", "Conferência", "Congresso", "Curso", "Encontro", "Exposição", "Fórum", "Mediação", "Oficina", "Palestra", "Roda de conversa", "Seminário", "Simpósio", "Treinamento", "Viagem de estudo ou workshop"),
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o tipo do aperfeiçoamento."
        }
    )
    aperfeicoamento_modalidade = SelectField(
        label="Modalidade",
        choices=("Presencial", "Educação à distância - EaD", "Híbrido"),
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite a modalidade do aperfeiçoamento."
        }
    )
    aperfeicoamento_carga_horaria = IntegerField(
        label="Carga horária (Em horas)",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite a carga horária (em horas) do aperfeiçoamento."
        }
    )
    aperfeicoamento_instituicao = StringField(
        label="Instituição",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite a instituição do aperfeiçoamento."
        }
    )
    aperfeicoamento_dt_conclusao = DateField(
        label="Data de conclusão",
        format="%d-%m-%Y",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite a data de conclusão do aperfeiçoamento."
        }
    )
    aperfeicoamento_comprovante = FileField(
        label="Comprovante",
        validators=[
            FileRequired(),
            FileAllowed(["jpg", "png", "pdf"], "Apenas imagens ou PDFs são permitidos.")
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "display: none",
            "aria-label": "Envie o arquivo de comprovante do aperfeiçoamento."
        }
    )


class Docs_aperfeicoamento_servidor(FlaskForm):
    dados_servidor_chefia = FormField(Docs_dados_servidor_chefia)
    list_docs_aperfeicoamentos = FieldList(FormField(List_docs_aperfeicoamentos), min_entries=2)


class List_docs_titulacoes(FlaskForm):
    titulacao_tipo = SelectField(
        label="Tipo do título",
        choices=[
            (TITULACOES[0], "Graduação de nível superior"), 
            (TITULACOES[1], "Especialização"),
            (TITULACOES[2], "Mestrado"),
            (TITULACOES[3], "Doutorado")
        ],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "selecione o tipo da títulação."
        }
    )
    titulacao_nome = StringField(
        label="Nome do título",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o nome do título."
        }
    )
    titulacao_instituicao = StringField(
        label="Instituição de ensino",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite a instituição de ensino"
        }
    )
    titulacao_carga_horaria = IntegerField(
        label="Carga horária (Em horas)",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite a carga horária da titulação."
        }
    )
    titulacao_area_conhecimento = StringField(
        label="Área do conhecimento",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite a área do conhecimento da titulaçao conforme Conselho Nacional de Desenvolvimento Científico e Tecnológico - CNPq"
        }       
    )
    titulacao_relacao_atribuicoes = StringField(
        label="Relação com atribuições",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite a relação com atribuições."
        }       
    )
    titulacao_dt_conclusao = DateField(
        label="Data de conclusão",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite a data de conclusão do título."
        }       
    )
    titulacao_bool_utilizado = SelectField(
        label="Título já utilizado?",
        choices=[
            (False, "Não utilizado previamente"),
            (True, "Utilizado previamente"),
        ],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium; margin-left: 10px;",
            "aria-label": "Selecione se o título já foi utilizado previamente."
        }       
    )
    titulacao_comprovante = FileField(
        label="Comprovante",
        validators=[
            FileRequired(),
            FileAllowed(["jpg", "png", "pdf"], "Apenas imagens ou PDFs são permitidos.")
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "display: none",
            "aria-label": "Envie o arquivo de comprovante da títulação."
        }
    )


class Docs_titulacao_geral(FlaskForm):
    dados_servidor_chefia = FormField(Docs_dados_servidor_chefia)
    list_docs_titulacoes = FieldList(FormField(List_docs_titulacoes), min_entries=2)


class List_docs_assuncoes_unicas_issn(FlaskForm):
    issn_tipo = SelectField(
        label="Tipo",
        choices=[
            (ISSN[0], "Não indexado em base de dados"),
            (ISSN[1], "Indexados em base de dados reconhecidos nacional ou internacionalmente")
        ],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
        }
    )
    issn_titulo_obra = StringField(
        label="Título da obra",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    issn_nome_periodico = StringField(
        label="Nome do periódico",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    issn_issn = StringField(
        label="ISSN",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    issn_relacao_atribuicoes = StringField(
        label="Relação com atribuições",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    issn_dt_pub = DateField(
        label="Data de publicação",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    issn_comprovante = FileField(
        label="Comprovante",
        validators=[
            FileRequired(),
            FileAllowed(["jpg", "png", "pdf"], "Apenas imagens ou PDFs são permitidos.")
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "display: none",
            "aria-label": "Envie o arquivo de comprovante do ISSN."
        }
    )


class List_docs_assuncoes_unicas_isbn(FlaskForm):
    isbn_tipo = SelectField(
        label="Tipo",
        choices=ISBN,
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
        }
    )
    isbn_titulo_obra = StringField(
        label="Título da obra",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    isbn_editora = StringField(
        label="Editora",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    isbn_isbn = StringField(
        label="ISBN",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    isbn_relacao_atribuicoes = StringField(
        label="Relação com atribuições",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    isbn_dt_pub = DateField(
        label="Data de publicação",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    isbn_comprovante = FileField(
        label="Comprovante",
        validators=[
            FileRequired(),
            FileAllowed(["jpg", "png", "pdf"], "Apenas imagens ou PDFs são permitidos.")
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "display: none",
        }
    )


class List_docs_assuncoes_unicas_eventos(FlaskForm):
    eventos_abrangencia = SelectField(
        label="Abrangência",
        choices=EVENTOS_CIENTIFICOS,
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
        }
    )
    eventos_titulo_obra = StringField(
        label="Título da obra",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    eventos_nome_evento = StringField(
        label="Nome do evento",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    eventos_relacao_atribuicoes = StringField(
        label="Relação com atribuições",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    eventos_dt_aprovacao = DateField(
        label="Data da aprovação",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    eventos_comprovante = FileField(
        label="Comprovante",
        validators=[
            FileRequired(),
            FileAllowed(["jpg", "png", "pdf"], "Apenas imagens ou PDFs são permitidos.")
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "display: none",
        }
    )


class List_docs_assuncoes_unicas_cultivares(FlaskForm):
    cultivares_tipo = SelectField(
        label="Tipo",
        choices=[
            (PATENTE_CULTIVAR[0] , "Patente"),
            (PATENTE_CULTIVAR[1], "Cultivar")
        ],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
        }
    )
    cultivares_descricao = StringField(
        label="Descrição",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    cultivares_orgao_registrador = StringField(
        label="Órgão registrador",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    cultivares_num_registro = StringField(
        label="Nº do registro (INPI ou RNC)",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    cultivares_relacao_atribuicoes = StringField(
        label="Relação com atribuições",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    cultivares_dt_registro = DateField(
        label="Data do registro",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    cultivares_comprovante = FileField(
        label="Comprovante",
        validators=[
            FileRequired(),
            FileAllowed(["jpg", "png", "pdf"], "Apenas imagens ou PDFs são permitidos.")
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "display: none",
        }
    )


class List_docs_assuncoes_unicas_doutoral(FlaskForm):
    doutoral_titulo_estagio = StringField(
        label="Título do estágio pós-doutoral",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    doutoral_descricao = StringField(
        label="Descrição do projeto de pesquisa",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    doutoral_edital = StringField(
        label="Edital",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    doutoral_carga_horaria = IntegerField(
        label="Carga horária",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    doutoral_dt_inicio = DateField(
        label="Data de início",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    doutoral_dt_fim = DateField(
        label="Data de fim",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    doutoral_duracao = IntegerField(
        label="Duração (Em meses)",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    doutoral_comprovante = FileField(
        label="Comprovante",
        validators=[
            FileRequired(),
            FileAllowed(["jpg", "png", "pdf"], "Apenas imagens ou PDFs são permitidos.")
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "display: none",
        }
    )


class Docs_assuncoes_unicas(FlaskForm):
    dados_servidor_chefia = FormField(Docs_dados_servidor_chefia)
    list_docs_assuncoes_unicas_issn = FieldList(FormField(List_docs_assuncoes_unicas_issn), min_entries=2)
    list_docs_assuncoes_unicas_isbn = FieldList(FormField(List_docs_assuncoes_unicas_isbn), min_entries=2)
    list_docs_assuncoes_unicas_eventos = FieldList(FormField(List_docs_assuncoes_unicas_eventos), min_entries=2)
    list_docs_assuncoes_unicas_cultivares = FieldList(FormField(List_docs_assuncoes_unicas_cultivares), min_entries=2)
    list_docs_assuncoes_unicas_doutoral = FieldList(FormField(List_docs_assuncoes_unicas_doutoral), min_entries=2)


class List_docs_assuncoes_mensais_agente_contratacao(FlaskForm):
    agente_processo_sei = StringField(
        label="Processo SEI",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )   
    agente_obj = StringField(
        label="Objeto",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    agente_faixa = SelectField(
        label="Faixa",
        choices=AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS,
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
        }
    )
    agente_portaria_designacao = StringField(
        label="Portaria de designação",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    agente_periodo = IntegerField(
        label="Período no mês",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    agente_fcrg_grg = SelectField(
        label="Designado com FCRG ou GRG da REDECON?",
        choices=[
            (True, "Sim"),
            (False, "Não")
        ],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium; margin-left: 10px;",
        }
    )
    agente_comprovante = FileField(
        label="Comprovante",
        validators=[
            FileRequired(),
            FileAllowed(["jpg", "png", "pdf"], "Apenas imagens ou PDFs são permitidos.")
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "display: none",
        }
    )


class List_docs_assuncoes_mensais_gestor_fiscal(FlaskForm):
    gestor_processo_sei = StringField(
        label="Processo SEI",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    gestor_obj = StringField(
        label="Objeto",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    gestor_nivel_complexidade = SelectField(
        label="Nível de complexidade",
        choices=[
            ("Baixa: Fornecimento contínuo de bens ou itens de pronta entrega, dos quais não decorram obrigações futuras", "I - Baixa"),
            ("Média: Prestação de serviços contínuos sem dedicação exclusiva de mão de obra e locações de imóveis ou serviços não contínuos", "II - Média"),
            ("Alta: Prestação de serviços com dedicação exclusiva de mão de obra e obras e serviços de engenharia", "III - Alta")
        ],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
        }
    )
    gestor_nivel_qt = SelectField(
        label="Nível de quantidade",
        choices=[
            ("Baixa: até 9 processos", "Até 9 processos"),
            ("Média: de 10 a 19 processos", "De 10 a 19 processos"),
            ("Alta: 20 ou mais processos", "20 ou mais processos")
        ],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
        }
    )
    gestor_faixa = SelectField(
        label="Faixa",
        choices=[
            ("V: Baixa complexidade com baixa quantidade", AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS[0]),
            ("IV: Baixa complexidade com alta ou média quantidade", AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS[1]),
            ("III: Média complexidade com baixa quantidade", AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS[2]),
            ("II: média complexidade com alta ou média quantidade", AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS[3]),
            ("I: Alta complexidade, independente da quantidade", AGENTE_CONTRATACAO_GESTOR_FISCAL_CONVENIOS[4]),
        ],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
        }
    )
    gestor_portaria_designacao = StringField(
        label="Portaria de designação",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    gestor_periodo = IntegerField(
        label="Período no mês",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    gestor_fcrg_grg = SelectField(
        label="Designado com FCRG ou GRG da REDECON?",
        choices=[
            (True, "Sim"),
            (False, "Não")
        ],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium; margin-left: 10px;",
        }
    )
    gestor_comprovante = FileField(
        label="Comprovante",
        validators=[
            FileRequired(),
            FileAllowed(["jpg", "png", "pdf"], "Apenas imagens ou PDFs são permitidos.")
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "display: none",
        }
    )


class Docs_assuncoes_mensais_agente_gestor(FlaskForm):
    dados_servidor_chefia = FormField(Docs_dados_servidor_chefia)
    list_docs_assuncoes_mensais_agente_contratacao = FieldList(FormField(List_docs_assuncoes_mensais_agente_contratacao), min_entries=2)
    list_docs_assuncoes_mensais_gestor_fiscal = FieldList(FormField(List_docs_assuncoes_mensais_gestor_fiscal), min_entries=2)


class List_docs_assuncoes_mensais_fcs_grats(FlaskForm):
    fcs_grats_tipo = SelectField(
        label="Tipo",
        choices=[
            "Cargo em comissão",
            "Função comissionada",
            "Função gratificada",
            "Função designada"
        ],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
        }
    )
    fcs_grats_simbolo = StringField( # Em teoria SelectField; Na prática ficaria extenso demais para jogar como Select
        label="Símbolo ou valor",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    fcs_grats_portaria = StringField(
        label="Portaria de designação",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    fcs_grats_dt_inicio = DateField(
        label="Data de início",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    fcs_grats_dt_fim = DateField(
        label="Data de fim",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    fcs_grats_comprovante = FileField(
        label="Comprovante",
        validators=[
            FileRequired(),
            FileAllowed(["jpg", "png", "pdf"], "Apenas imagens ou PDFs são permitidos.")
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "display: none",
        }
    )


class List_docs_assuncoes_mensais_conselho(FlaskForm):
    conselho_tipo = SelectField(
        label="Tipo",
        choices=[
            ("I - Conselho: órgão colegiado, de instância consultiva ou deliberativa, para atuação específica na área definida pela lei ou pelo decreto que o instituiu", "I - Conselho"),
            ("II - Comitê: grupo de membros ou servidores previamente designados, constituído para elaborar estudos, promover discussões e articulações, apresentar propostas e projetos e realizar monitoramentos de determinados temas", "II - Comitê"),
            ("III - Câmara técnica: grupo de membros ou servidores previamente designados, com conhecimentos especializados, reunidos para realizar estudos, pareceres e proposições de melhorias em temáticas delimitadas, em caráter consultivo", "III - Câmara técnica"),
            ("IV - Comissão: grupo de membros ou servidores designados para realizar estudos e acompanhar determinados assuntos ou temas, além de fornecer subsídios técnicos à formulação, à avaliação e à implementação de políticas e deliberar, quando houver expressa delegação, sobre os assuntos a ela atribuídos", "IV - Comissão"),
            ("V - Grupo de trabalho: grupo de membros ou servidores designados para a realização de tarefa específica, por período predeterminado", "V - Grupo de trabalho"),
        ],
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-select",
            "style": "text-align: left; font-size: medium;",
        }
    )
    conselho_objeto = StringField(
        label="Objeto",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    conselho_portaria = StringField(
        label="Portaria de designação",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    conselho_dt_inicio = DateField(
        label="Data de início",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    conselho_dt_fim = DateField(
        label="Data de fim",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    conselho_comprovante = FileField(
        label="Comprovante",
        validators=[
            FileRequired(),
            FileAllowed(["jpg", "png", "pdf"], "Apenas imagens ou PDFs são permitidos.")
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "display: none",
        }
    )


class List_docs_assuncoes_mensais_prioritaria(FlaskForm):
    prioritaria_descricao = StringField(
        label="Descrição",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    prioritaria_portaria = StringField(
        label="Portaria de designação",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    prioritaria_dt_inicio = DateField(
        label="Data de início",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    prioritaria_dt_fim = DateField(
        label="Data de fim",
        format="%d-%m-%Y",
        validators=[
            validators.DataRequired()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
        }
    )
    prioritaria_comprovante = FileField(
        label="Comprovante",
        validators=[
            FileRequired(),
            FileAllowed(["jpg", "png", "pdf"], "Apenas imagens ou PDFs são permitidos.")
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "display: none",
        }
    )


class Docs_assuncoes_mensais_fcs_grats_conselho_prioritaria(FlaskForm):
    dados_servidor_chefia = FormField(Docs_dados_servidor_chefia)
    list_docs_assuncoes_mensais_fcs_grats = FieldList(FormField(List_docs_assuncoes_mensais_fcs_grats), min_entries=2)
    list_docs_assuncoes_mensais_conselho = FieldList(FormField(List_docs_assuncoes_mensais_conselho), min_entries=2)
    list_docs_assuncoes_mensais_prioritaria = FieldList(FormField(List_docs_assuncoes_mensais_prioritaria), min_entries=2)