from flask_wtf import FlaskForm
from markupsafe import Markup
from wtforms import SubmitField, FormField, validators, IntegerField, DateField, StringField, SelectField, FloatField, BooleanField, MonthField, FieldList, HiddenField
from wtforms.validators import ValidationError

class Quinquenios(FlaskForm):
    class Meta:
        csrf = False

    ordem_quinquenio = IntegerField(
        label="Ordem",
        validators=[
            validators.input_required()
        ],
        render_kw={
            "readonly": True
        }
    )
    inicio = DateField(
        label="Data de ínicio",
        validators=[
            validators.input_required()
        ],
        render_kw={
            "readonly": True
        }
    )
    fim = DateField(
        label="Data de fim",
        validators=[
            validators.input_required()
        ],
        render_kw={
            "readonly": True
        }
    )
    status_q = SelectField(
        label="Status",
        choices=("ADQUIRIDO", "SUSPENSO - ADQUIRIDO", "INTERROMPIDO", "ADQUIRIDO - DOBRO"),
        validators=[
            validators.input_required()
        ],
        render_kw={
            "readonly": True
        }
    )
    justificativa = StringField(
        label="Observação",
        validators=[
            validators.optional()
        ],
        render_kw={
            "readonly": True
        }
    )
    usufruido = BooleanField(
        label="Usufruída?",
        validators=[
            validators.optional()
        ],
        render_kw={
            "readonly": True,
            "hidden": True
        }
    )


class Detalhes_requerimento(FlaskForm):
    id_requerimento = IntegerField(
        label="Id do processo",
        validators=[
            validators.input_required()
        ],
        render_kw={
            "hidden": True,
            "readonly": True
        }
    )
    nome_servidor = StringField(
        label="Nome do servidor",
        validators=[
            validators.input_required()
        ],
        render_kw={
            "readonly": True
        }
    )
    cpf_servidor = StringField(
        label="CPF do servidor",
        validators=[
            validators.input_required()
        ],
        render_kw={
            "readonly": True
        }
    )
    vinculo_servidor = IntegerField(
        label="Vínculo do servidor",
        validators=[
            validators.input_required()
        ],
        render_kw={
            "readonly": True
        }
    )
    cargo_servidor = StringField(
        label="Cargo do servidor",
        validators=[
            validators.input_required()
        ],
        render_kw={
            "readonly": True
        }
    )
    funcao_servidor = StringField(
        label="Função do servidor",
        validators=[
            validators.input_required()
        ],
        render_kw={
            "readonly": True
        }
    )
    status_requerimento = StringField(
        label="Status",
        validators=[
            validators.input_required()
        ],
        render_kw={
            "readonly": True
        }
    )
    dt_inicio_gozo = DateField(
        label="Data de início do gozo",
        validators=[
            validators.input_required()
        ]
    )
    qt_meses_gozo = IntegerField(
        label="Qtd. de meses de gozo",
        validators=[
            validators.input_required()
        ]
    )
    evento_requerimento_lp = IntegerField(
        label="Evento de requerimento",
        validators=[
            validators.input_required()
        ]
    )
    evento_ficha_analise = IntegerField(
        label="Evento da ficha de análise",
        validators=[
            validators.input_required()
        ]
    )
    evento_despacho_concessorio = HiddenField(
        label="hidden_form",
        validators=[
            validators.input_required()
        ],
        render_kw={
            "readonly": True,
            "hidden": True
        }
    )
    blocos_assinaturas = SelectField(
        label="Bloco de assinatura",
        choices=[(1954785, "5 - Professor (Gerente e Secretária)"), (1954786, "6 - Professor (Gerente e Secretária)"), (1954806, "7 - Administrativo (Gerente e Secretária)"), (1954788, "8 - Administrativo (Gerente e Secretária)")],
        validators=[
            validators.input_required()
        ]
    )
    quinquenios = FieldList(FormField(Quinquenios), min_entries=0)
