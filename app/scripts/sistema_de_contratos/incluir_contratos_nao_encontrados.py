# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para incluir os contratos temporários que estão no relatório do RHNet que não foram encontrados no banco de dados."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import re
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func
from selenium.webdriver.common.by import By

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.models.base.Cargo import Cargo
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.selenium_utils import click, click_on_invisible_element, iniciar_chrome, switch_to_frame, click, send_keys, select_option
from app.utils.expresso_utils import realizar_login_with_credentials

# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================

if __name__ == "__main__":
    arquivo = r"C:\Users\02379883130\Downloads\relContratoTemporario.xlsx"
    planilha = "CONTRATOS TEMPORÁRIOS ATIVOS"
    primeira_linha = 5
    col_cpf = 0
    col_nome = 1
    col_cargo = 2
    col_data_exercicio = 3
    col_data_fim_contrato = 4
    col_unidade_superior = 5
    col_unidade_lotacao = 6

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Abre o arquivo
        workbook = openpyxl.load_workbook(arquivo, read_only=True)
        worksheet = workbook[planilha]

        # Inicia o driver
        driver = iniciar_chrome()
        realizar_login_with_credentials(driver, os.getenv('EXPRESSO_USER'), os.getenv('EXPRESSO_PASS'))

        # Entra no RHNet
        click(driver, (By.XPATH ,'//*[text()="RHNet"]'))

        # Muda para o frame principal
        switch_to_frame(driver, (By.NAME, "principal"))

        # Obtem o valor das células
        for row in worksheet.iter_rows(min_row=primeira_linha):

            # Ignora as ultimas linhas de resumo
            if not row[col_cpf].value:
                break

            # Verifica se o vínculo não existe no banco
            vinculo = Vinculo.query\
                .join(Servidor, Servidor.id == Vinculo.servidor_id)\
                .join(Cargo, Cargo.id == Vinculo.cargo_id)\
                .filter(Servidor.cpf == formatar_cpf(row[col_cpf].value))\
                .filter(func.date_format(Vinculo.data_inicio, "%d/%m/%Y") == row[col_data_exercicio].value).first()
            
            # Busca o vínculo no RHNet caso não encontre no banco
            if not vinculo:
                
                # Navega até a página de consulta de ocorrências
                click_on_invisible_element(driver, (By.XPATH, '(//*[text()="Consulta Ocorrências"])'))

                # Consulta o CPF
                send_keys(driver, (By.NAME, 'CPF'), formatar_cpf(row[col_cpf].value))
                click(driver, (By.NAME, 'Consultar'))

                # Seleciona os vínculos ativos e busca pela data de início na string do vínculo
                select_option(driver, (By.NAME, 'status'), 'Ativado')

                # Verifica se o vínculo foi encontrado nos vínculos ativos ou desativados
                try:
                    select_option(driver, (By.NAME, 'codVinculo'), row[col_data_exercicio].value, retries=1, verbose=False)
                    ativo = True
                except:
                    select_option(driver, (By.NAME, 'status'), 'Desativado')
                    select_option(driver, (By.NAME, 'codVinculo'), row[col_data_exercicio].value, retries=1)
                    ativo = False

                # Busca o texto da option selecionada
                texto = driver.find_element(By.XPATH, f'//option[contains(text(),"{row[col_data_exercicio].value}")]').text

                # Extrai o número do vínculo entre []
                numero_vinculo = re.search(r'\[(\d+)\]', texto).group(1)

                # # Consulta o vínculo
                # click(driver, (By.NAME, 'Consultar'))

                # # Inicializa as variáveis
                # data_inclusao = None
                # data_exclusao = None

                # # Percorre a tabela de ocorrências para buscar as datas de inclusao e exclusão
                # table_data = get_table_data(driver, (By.XPATH, '/html/body/form/center/div/div[2]/div/div[2]/table/tbody'))
                # for table_row in table_data:

                #     # Captura a primeira data de inclusão
                #     if not data_inclusao and 'Inclusão' in table_row[4]:
                #         data_inclusao = table_row[5]

                #     # Captura a última data de exclusão se o vínculo estiver desativado
                #     if not data_exclusao and not ativo and 'Exclusao' in table_row[4]:
                #         data_exclusao = table_row[5]

                # # Busca o vínculo do servidor pela opção de vínculo
                # vinculo_option = find_by_value(driver, row[col_data_exercicio].value)

                # Cria o servidor se não existir
                servidor = Servidor.query.filter(Servidor.cpf == formatar_cpf(row[col_cpf].value)).first()
                if not servidor:
                    servidor = Servidor(cpf=formatar_cpf(row[col_cpf].value), nome=row[col_nome].value)
                    db.session.add(servidor)

                # Cria o vínculo
                db.session.add(Vinculo(
                    vinculo=numero_vinculo,
                    servidor_id=servidor.id,
                    cargo_id=Cargo.query.filter(Cargo.descricao == row[col_cargo].value).first().id,
                    situacao_vinculo='Contratado Temporário',
                    data_inicio=datetime.strptime(row[col_data_exercicio].value, "%d/%m/%Y").strftime("%Y-%m-%d"),
                    data_fim=datetime.strptime(row[col_data_fim_contrato].value, "%d/%m/%Y").strftime("%Y-%m-%d") if row[col_data_fim_contrato].value else None))
                
                print(f"Vínculo incluído {numero_vinculo} para o servidor {row[col_nome].value} - {formatar_cpf(row[col_cpf].value)}.")

        # Fecha o arquivo
        workbook.close()

        # Commita as alterações no banco de dados
        db.session.commit()