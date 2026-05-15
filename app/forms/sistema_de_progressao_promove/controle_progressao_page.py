from flask_wtf import FlaskForm
from markupsafe import Markup
from wtforms import SubmitField, FormField, validators, IntegerField, DateField, StringField, SelectField, FloatField, BooleanField, EmailField, FileField
from wtforms.validators import ValidationError
from flask_wtf.file import FileRequired, FileAllowed

from ._campos_calcular_progressao_page import NIVEIS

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


class Docs_aperfeicoamento_servidor(FlaskForm):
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
        label="Código do vínculo do cargo efetivo:",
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
            "class": "m-1 form-control",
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
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Selecione se o servidor possui direito a aposentadoria especial."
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

    aperfeicoamento_acao_educacional = StringField(
        label="Tipo",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite a ação educacional do aperfeiçoamento."
        }
    )

    aperfeicoamento_tipo = StringField(
        label="Ação Educacional",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-control",
            "style": "text-align: left; font-size: medium;",
            "aria-label": "Digite o tipo do aperfeiçoamento."
        }
    )

    aperfeicoamento_modalidade = StringField(
        label="Modalidade",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "class": "m-1 form-control",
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