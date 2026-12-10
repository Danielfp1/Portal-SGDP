from flask_wtf import FlaskForm
from wtforms import FormField, validators, IntegerField, DateField, StringField, SelectField, BooleanField, FieldList, HiddenField
from wtforms.validators import ValidationError

from .blocos_assinaturas import BLOCOS_ORIGEM, BLOCOS_ASSINATURAS, BLOCOS_VALIDOS

class Quinquenios(FlaskForm):
    class Meta:
        csrf = False

    id_quinquenio = HiddenField(
        label="id",
        validators=[
            validators.input_required()
        ],
        render_kw={
            "readonly": True
        }
    )
    ordem_quinquenio = StringField(
        label="Ordem",
        validators=[
            validators.input_required()
        ]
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
        choices=BLOCOS_ORIGEM+[bloco for bloco in BLOCOS_ASSINATURAS if bloco[0] != 0],
        validators=[
            validators.input_required()
        ]
    )
    quinquenios = FieldList(FormField(Quinquenios), min_entries=0)
