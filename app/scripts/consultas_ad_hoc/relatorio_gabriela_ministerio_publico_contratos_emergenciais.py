# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar informações sobre contratos emergenciais reprovados no PSS para o MP."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func
import pandas as pd
import xlwings as xw

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.utils.mdl_utils import *
from app.utils.selenium_utils import *
from app.utils.formatacoes_utils import *
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================


def consultar_modulacao_servidor(driver: webdriver, cpf: str, vinculo: str) -> None:
    """
    Consulta a modulação de um servidor no sistema MDL (Modulação) usando o CPF fornecido.
    """

    # Navega para a página de consulta
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))

    while True:

        try:

            # Consulta o vínculo
            reload_checker = driver.find_element(By.ID, "cphFuncionalidade_gdvLotacao")
            break

        except NoSuchElementException:

            # Verifica se houve erro na consulta
            if driver.find_element(By.XPATH, '//*[text()="500 Internal Server Error"]'):
                driver.get("https://modulacao.educacao.go.gov.br")
                click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))
                continue

            # Se não foi erro de servidor, lança a exceção
            raise

    send_keys(driver, (By.ID, "cphFuncionalidade_txtServidor_TxtCodigo"), cpf)
    click(driver, (By.XPATH,"//*[text()='Secretaria de Estado da Educação']")) # Clica na lupa para tirar foco do CPF e pesquisar
    select_option(driver, (By.NAME, "ctl00$cphFuncionalidade$ddlVinculo"), option_value=vinculo)
    click(driver, (By.ID, "cphFuncionalidade_btnListar"))
    time.sleep(2)
    WebDriverWait(driver, 10).until(EC.staleness_of(reload_checker))

    # Coleta os dados da página
    data = {}

    while True:
        try:

            # Busca os cargos
            cargo = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvCargo"))
            for row in cargo[1:]:

                # Verifica se há cargos
                if row[0] == 'Nenhum cargo encontrado.':
                    data["cargo"] = None
                    continue

                # Adiciona os dados do cargo
                data["cargo"] = {
                    "vinculo": row[0],
                    "cargo": row[1],
                    "data_inicio": row[2],
                    "data_fim": row[3]
                }
                break
            break

        except NoSuchElementException:

            try:

                # Verifica se houve erro de servidor
                if driver.find_elements(By.XPATH, r"//*[contains(text(),'Server Error')]"):

                    # Navega para a página de consulta
                    driver.get("https://modulacao.educacao.go.gov.br/ConsultarModulacaoServidor.aspx")
                    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Consultar Modulação Servidor"]'))

                    # Consulta o vínculo
                    reload_checker = driver.find_element(By.ID, "cphFuncionalidade_gdvLotacao")
                    send_keys(driver, (By.ID, "cphFuncionalidade_txtServidor_TxtCodigo"), cpf)
                    click(driver, (By.XPATH,"//*[text()='Secretaria de Estado da Educação']")) # Clica na lupa para tirar foco do CPF e pesquisar
                    select_option(driver, (By.NAME, "ctl00$cphFuncionalidade$ddlVinculo"), option_value=vinculo)
                    click(driver, (By.ID, "cphFuncionalidade_btnListar"))
                    time.sleep(2)
                    WebDriverWait(driver, 10).until(EC.staleness_of(reload_checker))
                    continue

            except:
                pass

            # Se não foi erro de servidor, lança a exceção
            raise

    # Verifica as ocorrências
    ocorrencias = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvAfastamentos"))
    data["ocorrencias"] = []
    for row in ocorrencias[1:]:

        # Verifica se não há afastamentos
        if row[0] == "Nenhum afastamento encontrado.":
            data["ocorrencias"] = None
            break

        # Adiciona os dados da ocorrência
        data["ocorrencias"].append({
            "origem": row[0],
            "vinculo": row[1],
            "ocorrencia": row[2],
            "inicio": row[3],
            "fim": row[4],
        })

    # Busca a lotação
    lotacoes = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvLotacao"))
    data["lotacoes"] = []
    for row in lotacoes[1:]:
        
        # Verifica se a lotação está vazia
        if row[0] == "Nenhuma modulação encontrada.":
            data["lotacoes"] = None
            break

        # Adiciona os dados da lotação
        lotacao = {
            "unidade": row[1],
            "inep": row[2],
            "tipo_unidade": row[3],
            "tipo_lotacao": row[4],
            "porte_tipo": row[5],
            "data_inicial": row[6],
            "data_final": row[7],
            "data_modulacao": row[8]
        }
        data["lotacoes"].append(lotacao)
        
    # Busca as funções administrativas
    data["funcoes_adm_mag"] = []
    if len(remove_implicit_wait_for(driver, driver.find_elements, By.ID, "cphFuncionalidade_gdvModAdmEscolaMagisterio")) > 0:
        funcoes_adm = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvModAdmEscolaMagisterio"))
        for row in funcoes_adm[1:]:

            # Linha de resumo
            if row[0] == '\xa0':
                continue

            # Linha de detalhes
            funcao = {
                "funcao": row[1],
                "unidade": row[2],
                "ch_semanal": row[3],
                "turno": row[4],
                "tipo_ch": row[5],
                "data_inicial": row[6],
                "data_final": row[7],
                "data_modulacao": row[11]
            }
            data["funcoes_adm_mag"].append(funcao)

    if len(remove_implicit_wait_for(driver, driver.find_elements, By.ID, "cphFuncionalidade_gdvModAdmEscolaMagisterioRegencia")) > 0:
        funcoes_adm = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvModAdmEscolaMagisterioRegencia"))
        for row in funcoes_adm[1:]:

            # Linha de resumo
            if row[0] == '\xa0':
                continue

            # Linha de detalhes
            funcao = {
                "funcao": row[1],
                "unidade": row[2],
                "curso": row[3],
                "serie": row[4],
                "turma": row[5],
                "caracteristica": row[6],
                "turno": row[7],
                "ch_semanal": row[8],
                "tipo_ch": row[9],
                "data_inicial": row[10],
                "data_final": row[11],
                "data_modulacao": row[12]
            }
            data["funcoes_adm_mag"].append(funcao)

    # Busca as funções de regência
    data["funcoes_regencia"] = []
    if len(remove_implicit_wait_for(driver, driver.find_elements, By.ID, "cphFuncionalidade_gdvModRegencia")) > 0:
        funcoes_regencia = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvModRegencia"))
        for row in funcoes_regencia[1:]:

            # Linha de resumo
            if row[0] == '\xa0':
                continue

            # Linha de detalhes
            funcao = {
                "funcao": row[1],
                "curso": row[2],
                "serie": row[3],
                "turma": row[4],
                "tipo_turma": row[5],
                "turno": row[6],
                "unidade": row[7],
                "disciplina": {
                    "codigo": row[8],
                    "nome": driver.find_element(By.XPATH, f"//span[text()='{row[8]}']").get_attribute("title")
                    },
                "ch": row[9],
                "tipo_ch": row[10],
                "substituicao": row[11],
                "data_inicial": row[12],
                "data_final": row[13],
                "data_modulacao": row[14]
            }
            data["funcoes_regencia"].append(funcao)

    # Busca os reagrupamentos
    data["funcoes_reagrupamento"] = []
    if len(remove_implicit_wait_for(driver, driver.find_elements, By.ID, "cphFuncionalidade_gdvReagrupamento")) > 0:
        funcoes_reagrupamento = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvReagrupamento"))
        for row in funcoes_reagrupamento[1:]:

            # Linha de resumo
            if row[0] == '\xa0':
                continue

            # Linha de detalhes
            funcao = {
                "funcao": row[1],
                "unidade": row[2],
                "disciplina": row[3],
                "curso": row[4],
                "serie": row[5],
                "turma": row[6],
                "turno": row[7],
                "semestre": row[8],
                "ch": row[9],
                "tipo_ch": row[10],
                "substituicao": row[11],
                "data_inicial": row[12],
                "data_final": row[13],
                "data_modulacao": row[14]
            }
            data["funcoes_reagrupamento"].append(funcao)

    # Busca as funções de programas
    data["funcoes_programas"] = []
    if len(remove_implicit_wait_for(driver, driver.find_elements, By.ID, "cphFuncionalidade_gdvComplemento")) > 0:
        funcoes_programas = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvComplemento"))
        for row in funcoes_programas[1:]:

            # Linha de resumo
            if row[0] == '\xa0':
                continue

            # Linha de detalhes
            funcao = {
                "funcao": row[1],
                "projeto": row[2],
                "unidade": row[3],
                "ch_semanal": row[4],
                "tipo_ch": row[5],
                "substituicao": row[6],
                "data_inicial": row[7],
                "data_final": row[8],
                "data_modulacao": row[9]
            }
            data["funcoes_programas"].append(funcao)

    # Busca o resumo da modulação
    resumo = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvResumoModulacao"))
    data["resumo"] = []
    for row in resumo[1:]:
        
        # Linhas de resumo
        if row[0] == '\xa0':
            continue

        if row[0] == 'Nenhum resumo disponível.':
            data["resumo"] = None
            continue

        # Adiciona os dados do resumo
        data["resumo"].append({
            "modulacao": row[0],
            "tipo": row[1],
            "integral": row[2],
            "parcial": row[3],
            "total": row[4],
            "observacao": None,
        })

    # Busca o comparativo com o RHNet
    comparativo = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvComparativo"))
    if comparativo[2][0] == 'Nenhum comparativo encontrado.':
        data["comparativo"] = None
    else:
        data["comparativo"] = {
            "RHNET": {
                "lotacao": comparativo[3][0],
                "ch_mensal": comparativo[3][1],
                "subst": comparativo[3][2],
                "ad_noturno": comparativo[3][3],
                "gdpi": comparativo[3][4],
                "reg": comparativo[3][5],
                "fcf": comparativo[3][6],
                "fcv": comparativo[3][7],
                "fcm": comparativo[3][8],
            },
            "MDL": {
                "lotacao": comparativo[3][0],
                "ch_mensal": comparativo[3][1],
                "subst": comparativo[3][2],
                "ad_noturno": comparativo[3][3],
                "gdpi": comparativo[3][4],
                "reg": comparativo[3][5],
                "fcf": comparativo[3][6],
                "fcv": comparativo[3][7],
                "fcm": comparativo[3][8],
            }
        }

    # Busca o comparativo com o RHNet
    comparativo = get_table_data(driver, (By.ID, "cphFuncionalidade_gdvComparativo"))
    if comparativo[2][0] == 'Nenhum comparativo encontrado.':
        data["comparativo"] = None
    else:
        data["comparativo"] = {
            "RHNET": {
                "lotacao": comparativo[3][0],
                "ch_mensal": comparativo[3][1],
                "subst": comparativo[3][2],
                "ad_noturno": comparativo[3][3],
                "gdpi": comparativo[3][4],
                "reg": comparativo[3][5],
                "fcf": comparativo[3][6],
                "fcv": comparativo[3][7],
                "fcm": comparativo[3][8],
            },
            "MDL": {
                "lotacao": comparativo[3][0],
                "ch_mensal": comparativo[3][1],
                "subst": comparativo[3][2],
                "ad_noturno": comparativo[3][3],
                "gdpi": comparativo[3][4],
                "reg": comparativo[3][5],
                "fcf": comparativo[3][6],
                "fcv": comparativo[3][7],
                "fcm": comparativo[3][8],
            }
        }

    # Retorna os dados
    return data


if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Exporta os contratos emergenciais para um DataFrame
        df = pd.read_sql("""
                        SELECT 
                        cr.nome AS coordenacao_regional,
                        u.nome_folha AS lotacao,
                        c.descricao AS cargo,
                        s.cpf,
                        s.nome,
                        v.vinculo,
                        v.data_inicio,
                        v.data_fim,
                        i.inscricao AS numero_inscricao,   
                        i.situacao AS situacao_pss                     
                        FROM SGDP_SERVIDORES s
                        INNER JOIN SGDP_VINCULOS v ON s.id = v.servidor_id
                        INNER JOIN SGDP_UNIDADES u ON v.unidade_id = u.id
                        INNER JOIN SGDP_COORDENACOES_REGIONAIS cr ON u.coordenacao_regional_id = cr.id
                        INNER JOIN SGDP_CARGOS c ON v.cargo_id = c.id
                        INNER JOIN SGDP_CARGOS_GRUPOS cg ON c.cargos_grupos_id = cg.id
                        LEFT JOIN SGDP_SISTEMA_PROCESSO_SELETIVO_INSCRICOES i ON s.cpf = i.cpf
                        WHERE cg.tipo = 'Contrato Temporario'
                        AND c.descricao = 'C. Temporário - Professor Nível Superior - Dec. 9.853 - SEDUC'
                        AND YEAR(v.data_inicio) = 2025 AND MONTH(v.data_inicio) > 7
                        """, db.engine, dtype={'vinculo': 'Int64', 'numero_inscricao': 'Int64'})
        
        # Verifica se já foram reprovados no PSS
        for i in df.index:
            
            # Consulta a situação no PSS
            if df.at[i, 'numero_inscricao'] is not None:
                
                # Busca a inscrição no banco de dados
                situacao = None
                numero_inscricao = df.at[i, 'numero_inscricao'].item() if not pd.isna(df.at[i, 'numero_inscricao']) else None
                inscricao = Inscricao.query.filter(Inscricao.inscricao == numero_inscricao).first()
                ultima_convocacao = inscricao.convocacoes[-1] if inscricao and inscricao.convocacoes else None
                
                # Define a situação conforme a inscrição e convocações
                if inscricao and inscricao.situacao == 'Habilitado(a)':
                    situacao = inscricao.convocacoes[-1].status.status if inscricao.convocacoes else 'Habilitado(a) sem convocações'
                elif inscricao and inscricao.situacao != 'Habilitado(a)':
                    situacao = inscricao.situacao if inscricao.situacao else 'Não habilitado(a)'
                else:
                    situacao = 'Não inscrito(a) no PSS'
                
                # Atualiza a situação no DataFrame
                if situacao == 'Aprovado na entrevista':
                    df.drop(i, inplace=True)
                else:
                    df.at[i, 'situacao_pss'] = situacao
                
            else:
                
                # Não inscrito no PSS
                df.at[i, 'situacao_pss'] = 'Não inscrito(a) no PSS'

        # Exporta para Excel
        df.to_excel("relatorio.xlsx", index=False)
                    
        # Completa a informação da disciplina na planilha
        book = xw.Book("relatorio.xlsx")
        sheet = book.sheets[0]
        i = 1
        sheet.range(f'K{i}').value = 'disciplina_modulado'
        driver = iniciar_chrome()
        realizar_login(driver)
        while True:
            i += 1

            # Sai após o último
            if not sheet.range(f'A{i}').value:
                break

            # Ignora linhas já preenchidas
            if sheet.range(f'K{i}').value:
                continue

            try:
                
                # Busca a lotação
                modulacoes = consultar_modulacao_servidor(driver, sheet.range(f'D{i}').value, int(sheet.range(f'F{i}').value))
            
                # Soma as cargas horárias por disciplina
                disciplinas = {}
                for funcao in modulacoes['funcoes_regencia']:
                    nome = funcao['disciplina']['nome']
                    ch = int(funcao['ch'])
                    if nome in disciplinas:
                        disciplinas[nome]['ch'] += ch
                    else:
                        disciplinas[nome] = {
                            'codigo': funcao['disciplina']['codigo'],
                            'nome': funcao['disciplina']['nome'],
                            'ch': ch
                        }
                        
                # Busca a disciplina com maior carga horária
                disciplina = max(disciplinas.values(), key=lambda d: d['ch'], default=None)['nome']
            
            except Exception as e:
                disciplina = str(e)
            
            # Preenche a célula
            sheet.range(f'K{i}').value = disciplina if disciplina else 'Não encontrada' 
            sheet.range(f'L{i}').value = mascarar_cpf(sheet.range(f'D{i}').value)