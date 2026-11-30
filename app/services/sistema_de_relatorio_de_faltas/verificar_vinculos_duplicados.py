from lib2to3.pgen2 import driver
import re
import os
from app.utils.expresso_utils import realizar_login_portal_antigo_with_credentials
from app.utils.selenium_utils import *

# Imports de terceiros
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime
from collections import defaultdict

# Imports locais
from app.utils.sfr_utils import *
from app.utils.selenium_utils import *
from app.utils.expresso_utils import realizar_login_portal_antigo_with_credentials

def verificar_vinculos_duplicados(cpf_list):

    with iniciar_chrome() as driver:

        try:
            realizar_login_portal_antigo_with_credentials(driver, os.getenv("USUARIO_RHNET_SUPERINTENDENTE_SGDP"), os.getenv("SENHA_RHNET_SUPERINTENDENTE_SGDP"))

            acessar_sfr(driver, "Portal")

            hoje = datetime.today()
            vinculos_ativos = defaultdict(dict)

            for cpf in cpf_list:
                response = buscar_dados_sfr(driver, cpf=cpf)

                cargos = response.get("cargos") or []

                for cargo in cargos:
                    if cargo["termino"] == '' or cargo["termino"] == None or datetime.strptime(cargo["termino"], "%d/%m/%Y") >= hoje:
                        vinculos_ativos[cpf]["vinculo_ativo"] =  int(re.search(r"\((\d+)", cargo["cargo"]).group(1))

            return vinculos_ativos

        except Exception as e:
            return {}