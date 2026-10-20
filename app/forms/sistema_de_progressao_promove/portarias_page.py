from flask_wtf import FlaskForm
from markupsafe import Markup
from wtforms import SubmitField, FormField, validators, IntegerField, DateField, StringField, SelectField, FloatField, BooleanField, MonthField, FieldList
from wtforms.validators import ValidationError
from wtforms.form import FormMeta



class Portaria_progressao(FlaskForm):
    nro_processo = IntegerField(
        label="Nro. do Processo:",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label": "Número do processo onde a Portaria será gerada pelo sistema."
        }
    )
    id_unidade = SelectField(
        label="Unidade:",
        choices=[("23850", "SEDUC/CSEF")],
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label": "Número da unidade onde a Portaria será gerada pelo sistema."
        }
    )
    numero_portaria = IntegerField(
        label="Nro. da Portaria:",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label": "Número da Portaria que será gerada pelo sistema."
        }
    )
    dt_implementacao = DateField(
        label="Dt. de Implementação",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label": "Data de implementação dos efeitos financeiros das progressões inseridas na portaria."
        }
    )
    gerar_progressao = SubmitField(
        label="Gerar Portaria",
        validators=[
            validators.data_required()
        ],
        render_kw={
            "aria-label":"Botão de geração da Portaria."
        }
    )
