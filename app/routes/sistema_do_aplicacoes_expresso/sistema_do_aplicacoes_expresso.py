import pandas as pd

from flask_wtf import FlaskForm
from wtforms import FileField, SubmitField
from wtforms.validators import DataRequired
from flask_wtf.file import FileAllowed, FileRequired
from flask import Blueprint, render_template, request, flash

from ...utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from ...services.sistema_do_aplicacoes_expresso.bot_actions.aprimoramento_continuado_1271 import iniciar_bot_pagamento_especial
from ...templates.sistema_do_aplicacoes_expresso.cadastro_pagamento_especial.forms.home_forms import Pagamento_especial

sistema_do_aplicacoes_expresso = Blueprint("sistema_do_aplicacoes_expresso", __name__)

@sistema_do_aplicacoes_expresso.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gestão de Riscos", descricao_nivel_minimo="Desenvolvedor")
def home_page():
    """
    Rota para a página inicial do sistema do Aplicações Expresso.
    """

    # Renderiza a página
    return render_template("sistema_do_aplicacoes_expresso/home/home.html", hide_btn_voltar=True)



@sistema_do_aplicacoes_expresso.route("/cadastro_pagamento_especial", methods=["GET", "POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Gestão de Riscos", descricao_nivel_minimo="Desenvolvedor")
def cadastro_pagamento_especial():
    pagamento_especial = Pagamento_especial()

    if request.method == "POST":
        validar_form_status, validar_form_erros = Pagamento_especial.validate_pagamento_especial(pagamento_especial)
        if validar_form_status != True:
            flash(f"{validar_form_erros}", "error")
        else:
            num_diario_oficial = pagamento_especial.diario_oficial.numero_diario.data
            data_pub_diario = pagamento_especial.diario_oficial.data_pub_diario.raw_data
            data_pub_diario = data_pub_diario[0][8:] + data_pub_diario[0][5:7] + data_pub_diario[0][0:4]
            file = pagamento_especial.excel_file.file.data

            pDADO_df = pd.read_excel(file, sheet_name="pDADO", dtype=str)
            pDADO_df_filtered = pDADO_df.query("envio_rhnet == 'ENVIAR'")
            
            inicio_da_folha = "01032026"
            iniciar_bot_pagamento_especial(pDADO_df_filtered, num_diario_oficial, inicio_da_folha, data_pub_diario)

    return render_template("sistema_do_aplicacoes_expresso/cadastro_pagamento_especial/cadastro_pagamento_especial.html",
                           pagamento_especial=pagamento_especial)



@sistema_do_aplicacoes_expresso.route("/iniciar_bot")
@login_requerido()
@acesso_requerido(sistema="Sistema de Gestão de Riscos", descricao_nivel_minimo="Desenvolvedor")
def iniciar_bot_page():
    """ 
    Nota: Estava arri,amdp de dar upload do arquivo para o sistema, para conseguir lê-lo usando o pandas
    - - -
    Parei em algum lugar em pegar o arquivo do HTML e abrir-lo
    """

    #arquivo_excel = Excel_file()


    #if "file_xlsx" not in request.files:
        #return {"status": "error", "message": "Nenhum arquivo selecionado."}, 400

    return render_template("<h1>Bot.</h1>")