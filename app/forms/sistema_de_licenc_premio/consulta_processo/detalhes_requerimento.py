from flask_wtf import FlaskForm
from wtforms import FormField, validators, IntegerField, DateField, StringField, SelectField, BooleanField, FieldList, HiddenField
from wtforms.validators import ValidationError

from ..config import STATUS_REQUERIMENTO
from ....services.sistema_de_licenca_premio.sistema_de_licenca_premio import read_analistas_requerimento_service

class Detalhes_requerimento_consulta(FlaskForm):
    ANALISTAS = [(analista[0], analista[1]) for analista in read_analistas_requerimento_service()["data"]]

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
    nro_processo_requerimento = HiddenField(
        label="hidden_field",
        validators=[
            validators.input_required()
        ]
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
    status_requerimento = SelectField(
        label="Status",
        choices=STATUS_REQUERIMENTO,
        validators=[
            validators.input_required()
        ]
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
        label="Evento do requerimento",
        validators=[
            validators.input_required()
        ]
    )
    evento_ficha_analise = IntegerField(
        label="Evento da ficha de análise",
        validators=[
            validators.optional()
        ]
    )
    evento_despacho_suplic = IntegerField(
        label="Evento do Despacho da SUPLIC",
        validators=[
            validators.optional()
        ]
    )
    evento_despacho_corset = IntegerField(
        label="Evento do Despacho da CORSET",
        validators=[
            validators.optional()
        ]
    )
    evento_despacho_gemos = IntegerField(
        label="Evento do Despacho da GEMOS",
        validators=[
            validators.optional()
        ]
    )
    evento_despacho_modulacao = IntegerField(
        label="Evento do relatório da modulação",
        validators=[
            validators.optional()
        ]
    )    
    evento_despacho_concessorio = IntegerField(
        label="Evento do Despacho concessório",
        validators=[
            validators.optional()
        ]
    )
    evento_despacho_indeferido = IntegerField(
        label="Evento do Despacho de indeferimento",
        validators=[
            validators.optional()
        ]
    )
    analista_id = SelectField(
        label="Analista atribuído",
        choices=ANALISTAS,
        validators=[
            validators.input_required()
        ]
    )
