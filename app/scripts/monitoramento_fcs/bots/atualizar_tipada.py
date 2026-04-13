import time
import logging

from selenium.webdriver.common.by import By
from typing import Generator

from ....utils.selenium_utils import iniciar_chrome, click_on_invisible_element, send_keys, get_table_data, click, switch_to_frame, get_input
from ....utils.expresso_utils import realizar_login_portal_antigo

# ============================================================================================
# NOTAS:
#   As tabelas presentes no RHNet não possuem qualquer tipo de identificador único.
#   Portando, são utlizados XPATH relativo ao HTML da página para localizar as tabelas.
#
#   Os time.sleep são necessários para não dar overload do website do RHNET.
#   Caso sejam removidos, a página eventualmente não consegue acompanhar a velocidade do Selenium e falha em encontrar elementos.
# ============================================================================================

# Lista de FCs e GRATs diferenciadas por porte. São consideradas como NÂO possuindo variação.
FCS_COM_PORTE = ("240", "241", "242", "243", "244")
# Lista dos simbolos de FCs e GRATs que não são utilizadas.
NAO_UTILIZADAS = ("FCE", "FCEPI - 2A", "FCEPI - 2B", "FCEPI - 2C", "FCEPI - 3A", "FCEPI - 3B", "FCEPI - 3C", "FCEPI - 1A", "FCEPI - 1B", "FCEPI - 1C", "FCEPI", "FCEPI - 1A", "FCEPI - 1B", "FCEPI - 1C", "FCEPI 2A", "FCEPI 2B", "FCEPI 2C", "ART", "AUX. LOCOMOCAO - SEDUC/PM")

driver = None


def iniciar_nav():
    """
    Inicia o webdriver no Chrome utilizando o portal antigo (Portal Goiás), caso o driver não esteja inicializado. Depois, e em casos que o driver já está inicializado, navega para a aba de Função Comissionada / Gratificação do RHNet.

    Args:

    Returns:
        driver (WebDriver): Instância do WebDriver.
    """
    global driver

    if not driver:
        try:
            driver = iniciar_chrome()
        except Exception as e:
            logging.error("Erro ao inicializar o driver de navegação. Erro: \"iniciar_nav\", {e}")
            raise

    realizar_login_portal_antigo(driver)
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="RHNet"]'))
    driver.switch_to.default_content()
    switch_to_frame(driver, (By.NAME, "principal"))
    click_on_invisible_element(driver, (By.XPATH, '//*[text()="Função Comissionada / Gratificação"]'))
    time.sleep(0.25)

    return driver


def buscar_fcs_grat() -> list:
    """
    Extrai os códigos das FCs e GRATs, separando-nos em quais possuem variáveis, não possuem variáveis e inativas. As FCs e GRATs que são diferenciadas por porte são consideradas como NÂO possuindo variação.

    Args:

    Returns:
        list[str]: Três listas de códigos de FCs e GRATs. lista_01 = fcs_sem_var; lista_02 = fcs_com_var; lista_03 = fcs_inativas. l1 = [cod, ..., cod]; l2 = [(cod, descricao, simbolo), ..., (cod, descricao, simbolo)]; l3 = [cod, ..., cod]
    """
    global NAO_UTILIZADAS
    global driver

    if driver:
        driver.quit()
        driver = None
        driver = iniciar_nav()
    elif not driver:
        try:
            driver = iniciar_nav()
        except Exception as e:
            logging.error("Erro ao inicializar o driver de navegação. Erro: \"buscar_fcs_grat\", {e}")
            raise

    click(driver, (By.XPATH, "//*[text()=\"Status\"]"))
    # Busca todas as FCs e GRATs presentes na tabela, ordenado de Ativo -> Inativo
    fcs_grat = get_table_data(driver, (By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table"))

    fcs_sem_var = [
        fcs[1]
        for fcs in fcs_grat
        if fcs and (fcs[5] != "Inativo") and (fcs[3] not in NAO_UTILIZADAS) and ("SECAF" not in fcs[3]) and ("EGE" not in fcs[3])
    ]
    fcs_com_var = [
        (fcs[1], fcs[2], fcs[3])
        for fcs in fcs_grat
        if fcs and (fcs[5] != "Inativo") and (fcs[3] not in NAO_UTILIZADAS) and (("SECAF" in fcs[3]) or ("EGE" in fcs[3]))
    ]
    fcs_inativas = [
        fcs[1]
        for fcs in fcs_grat
        if fcs and fcs[5] == "Inativo"
    ]
    return fcs_sem_var, fcs_com_var, fcs_inativas

 
def detalhar_fcs_grats(fcs_sem_var: list, detalhar_com_var = False, index = 0) -> list:
    """
    Consulta os detalhes de cada FCs e GRATs passadas. Devem ser FCs e GRATs que não possuem variáveis, passadas uma lista de seus respectivos códigos. As FCs e GRATs que são diferenciadas por porte são consideradas como NÂO possuindo variação.

    Args:
        fcs_sem_var (list[str]): Lista de codigos das FCs e GRATs a serem detalhadas.
        detalhar_com_var (bool): Se as FCs enviadas possuem variação ou não. Se possuírem ao invés de retornar os detalhes das FCs e GRATs retorna todas os valores e cargos de todas as tipologias. Falso por padrão.
        index (int): Index da tipologia. Por padrão sempre será "0", buscando o primeiro e único detalhes da FCs e GRATs — se não possuir variação. Caso passado uma FC e GRAT que possui variação especificar o index detalhará a FC e GRAT da tipologia correspondente ao index (a tipologia será sempre o index + 1 -> index 3 = tipologia 4).

    Returns:
        list[dict]: Lista das FCs e GRATs detalhadas.\n
        Retorno com detalhar_com_var == True: [['', '2024/01', 'Tipologia: 01', '1.100,00', 'FCEGE - FIXO', 'FCEGE'], ..., ['str vazia', 'data', 'tipologia', 'valor', 'descricao', 'simbolo']], [['', 'SEDUC', 'T01', '0', '20', '1', '0', '21'], ... ['str vazia', 'orgão', 'nivel salarial', 'vagas extintas', 'vagas livres', 'vagas ocupadas', 'vagas bloqueadas', 'total']].\n
        Retorno com detalhar_com_var == False: [{"descricao": descricao, "simbolo": simbolo, "cod_fc": cod_fc, "qtde_vagas": qtde_vagas, "valor_total": valor_total, "possui_variavel": True/False, "status_inativa": True/False}, ..., {...}].
    """

    # Lista de FCs e GRATs que possuem diferenciação por porte. Essas NÂO são consideradas como possuindo variação.
    global FCS_COM_PORTE
    global driver
    fcs_detalhadas = list()

    if not driver:
        try:
            driver = iniciar_nav()
        except Exception as e:
            logging.error("Erro ao inicializar o driver de navegação. Erro: \"detalhar_fcs_grats\", {e}")
            raise


    for fcs in fcs_sem_var:
        # Loop para caso o webdriver falhe
        continuar = 0
        while continuar < 5:
            try:
                # Filtra pelo cod da FCs e consulta
                time.sleep(0.25)
                send_keys(driver, (By.NAME, "filtroGridRh"), fcs)
                time.sleep(0.25)
                click(driver, (By.NAME, "selRegistro"))
                click(driver, (By.XPATH, "/html/body/form/center/input"))
                time.sleep(0.25)

                # =============================================================================================
                # Busca o valor da fc (Manutenção de Valores FC)
                # =============================================================================================
                janela_original = driver.current_window_handle
                click(driver, (By.LINK_TEXT, "Manutenção de Valores FC"))

                # Muda para o outro contexto
                for _ in driver.window_handles:
                    if _ != janela_original:
                        driver.switch_to.window(_)
                        break
                driver.switch_to.default_content()

                # Obtem todos os dados de todas as tabelas
                while not driver.find_element(By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table"):
                    time.sleep(1)
                tables = driver.find_elements(By.TAG_NAME, "table")
                # Pega os dados apenas da quarta tabela (a que possui os valores)
                valor_table = driver.execute_script("return Array.from(arguments[0].querySelectorAll('tr')).map(row => Array.from(row.querySelectorAll('td')).map(cell => cell.innerText))", tables[3])
                # O primeiro item da lista é sempre uma lista vazia
                valor_table.pop(0)

                # Fecha a janela de "Manutenção de Valores FC"
                driver.close()

                # Retorna para a página de consulta
                driver.switch_to.window(janela_original)
                driver.switch_to.default_content()
                switch_to_frame(driver, (By.NAME, "principal"))

                # Se a tabela de valores possuir mais de uma diferenciação e não são as classificadas por porte vai para a próxima FCs
                if (len(valor_table) > 2) and (fcs not in FCS_COM_PORTE) and (detalhar_com_var == False):
                    print(f"")
                    logging.error(f"FCs/GRATs inesperada; possui variáveis: {fcs}")
                    click(driver, (By.XPATH, "/html/body/form/center/input[3]"))
                    break
                # =============================================================================================
                # Busca a qt. vagas da FCs (Manutenção de Vagas FC)
                # =============================================================================================
                janela_original = driver.current_window_handle
                click(driver, (By.LINK_TEXT, "Manutenção de Vagas FC"))
                time.sleep(0.5)

                # Muda para o outro contexto
                for _ in driver.window_handles:
                    if _ != janela_original:
                        driver.switch_to.window(_)
                        break
                driver.switch_to.default_content()
                janela_qt_vagas = driver.current_window_handle
                click(driver, (By.NAME, "consOrgao"))
                time.sleep(0.5)

                # Muda para a janela de seleção de Orgão
                for _ in driver.window_handles:
                    if _ != janela_original and _ != janela_qt_vagas:
                        driver.switch_to.window(_)
                        break
                # Filtra pela SEDUC
                send_keys(driver, (By.NAME, "filtroGridRh"), "309")
                click(driver, (By.NAME, "selRegistro"))
                click(driver, (By.NAME, "OK"))

                # Retorna para a janela de visualização de vagas
                driver.switch_to.window(janela_qt_vagas)
                driver.switch_to.default_content()
                click(driver, (By.ID, "Pesquisar"))

                # Obtem todos os dados de todas as tabelas
                while not driver.find_element(By.XPATH, "/html/body/form/div/div[2]/div/div[2]/table"):
                    time.sleep(1)
                tables = driver.find_elements(By.TAG_NAME, "table")
                # Pega os dados apenas da quarta tabela (a que possui as vagas)
                vagas_table = driver.execute_script("return Array.from(arguments[0].querySelectorAll('tr')).map(row => Array.from(row.querySelectorAll('td')).map(cell => cell.innerText))", tables[3])
                # O primeiro item da lista é sempre uma lista vazia
                vagas_table.pop(0)
                driver.close()

                # Retorna para a página de consulta
                driver.switch_to.window(janela_original)
                driver.switch_to.default_content()
                switch_to_frame(driver, (By.NAME, "principal"))
                # =============================================================================================
                # =============================================================================================
                # Busca a descrição e código da FCs na página de consulta
                descricao = get_input(driver, (By.NAME, "txtDescricao"))
                simbolo = get_input(driver, (By.NAME, "txtSimbolo"))

                # =============================================================================================
                # FCs e GRATs que possuem diferenciação
                # =============================================================================================
                # Se for para detalhar FCs e GRATs com variações retorna a lista dos valores e das vagas de todas as tipologias
                if detalhar_com_var:
                    click(driver, (By.XPATH, "/html/body/form/center/input[3]"))
                    for valor in valor_table:
                        valor.append(descricao)
                        valor.append(simbolo)
                    return valor_table, vagas_table
                # =============================================================================================

                # Continua para a próxima linha de valores/vagas de possuírem diferenciação (por porte)
                while index < len(valor_table):
                    valor = valor_table[index][3]
                    vagas = vagas_table[index][7]
                    # Salva na lista de retorno
                    fcs_detalhadas.append({
                        "descricao": descricao,
                        "simbolo": simbolo,
                        "cod_fc": fcs,
                        "qtde_vagas": vagas,
                        "valor_total": valor,
                        # Adiciona o campo observação se for alguma FCs e GRATs com diferenciação por porte
                        # Todas sem diferenciações possuem obs Null no banco de dados
                        "obs": simbolo+" "+valor_table[index][2].upper() if fcs in FCS_COM_PORTE else None,
                        # Apenas FCs e GRATs com diferenciação por porte possuem variável, enquanto consideradas "sem variável"
                        "possui_variavel": False if simbolo not in FCS_COM_PORTE else True,
                        "status_inativa": False
                    })
                    # Continua o loop se for FCs que possuem diferenciações (fixas)
                    index = index + 1
                # Botão "OK" — retorna a página de FCs e GRATs gerais
                click(driver, (By.XPATH, "/html/body/form/center/input[3]"))
                # Reseta o index para a próxima FCs e GRATs
                index = 0
                # Vai para a próxima FCs e GRATs caso todo o código rode sem erros
                continuar = 5
            except Exception as e:
                # Se o driver falhar reinicia a instância do webdriver; reinicia até 5 vezes, na mesma FC, antes de lançar um erro
                # O webdriver falha em encontrar elementos após estar rodando continuamente por muito tempo
                continuar = continuar + 1
                driver.quit()
                driver = None
                driver = iniciar_nav()
                if continuar == 5:
                    logging.error(f"Erro na execução: detalhar_fcs_grats, {continuar} tentativas, {e}")
                    driver.quit()
                    raise
    # Retorna a lista de FCs e GRATs passada detalhada
    return fcs_detalhadas


def detalhar_fcs_com_var(fcs_com_var: list) -> Generator[tuple, None, None]:
    """
    Consulta os detalhes de cada FCs e GRATs passadas. Devem ser FCs e GRATs que não possuem variáveis, passadas uma lista de seus respectivos códigos. As FCs e GRATs que são diferenciadas por porte são consideradas como NÂO possuindo variação.

    Args:
        fcs_com_var (list[tuple]): Lista de FCs e GRATs que possuem variação (incluso as fixas e variações). [('326', 'FCEGE - FIXO', 'FCEGE'), ..., ('cod', 'descrição', 'simbolo')]

    Yields:
        Generator[tuple, None, None] (tuple[dict]): Tupla com o dado da FCs/GRATs fixa e as todas variáveis de uma tipologia. Cada iteração devolve a próxima tipologia, ao esgotar passa para a próxima FCs/Grats da lista passada. tipada_variaveis = ({'descricao': 'FCEGE - FIXO', 'simbolo': 'FCEGE', 'cod_fc': '326', 'qtde_vagas': '21', 'valor_total': '2200.0', 'obs': 'FCEGE - 1', 'possui_variavel': 1, 'status_inativa': 0}, {'variacao': 'VAR - 1', 'valor_variavel': '900,00', 'obs': 'FCEGE - VAR - 1'}, ..., {...})
    """
    global driver

    if not driver:
        try:
            driver = iniciar_nav()
        except Exception as e:
            logging.error("Erro ao inicializar o driver de navegação. Erro: \"detalhar_fcs_com_var\", {e}")
            raise

    # Dicionário {fixa: [variaveis], ...}
    # Exemplo:
    #   fcs_com_var = {
    #       326: ['327', '328', '329'],
    #       ...
    #       330: ['331', '332', '333']
    #   }
    fcs_com_var = {
        fc[0]: [
            (fcs[0], fcs[1])
            for fcs in fcs_com_var
            if fcs[0] != fc[0] and fcs[2] == fc[2] or (
                # Algumas FCs e GRATs não possuem o mesmo simbolo (minoria), então:
                # Se e apenas se a lista de variáveis ficaria em branco compara substituindo o "FIXO" por "VAR"
                # NÃO comparar em casos que não ficaria em branco, ou adiciona variáveis em FCs e GRATs incorretas
                fc[2].replace("FIXO", "VAR") in fcs[2] and not [
                    f[0]
                    for f in fcs_com_var
                    if f[0] != fc[0] and f[2] == fc[2]
                    ]
                )
        ]
        for fc in fcs_com_var
        if "FIXO" in fc[1]
    }

    # Loopa em cada código de FCs e GRATs fixas, que possuem seu correspondente códigos de variáveis
    # fixa = '326'; variaveis = [('327', 'GCEGE - VAR -1'), ..., ('cod', 'descrição')]
    for fixa, variaveis in fcs_com_var.items():
        tipada_variaveis = dict()
        tipadas_valores, tipadas_vagas = detalhar_fcs_grats([fixa], True)
        zipped = zip(tipadas_valores, tipadas_vagas)

        # Busca todos os valores e vagas de cada variável e armazena em um dicionário com chave da descrição da variável
        # tipada_variaveis = {'FCEGE - VAR - 1': ([valores], [vagas]), ..., 'FCEGE - VAR - 3': ([...], [...])}
        for variavel in variaveis:
            variaveis_valores, variaveis_vagas = detalhar_fcs_grats([variavel[0]], True)
            tipada_variaveis[variavel[1]] = (variaveis_valores, variaveis_vagas)
            
        # Detalha todas as tipologias de todas as variáveis
        # 'FCEGE - VAR - 1': [{'variacao': 'VAR - 1', 'valor_variavel': '900,00', 'obs': 'FCEGE - VAR - 1'}, ..., {'variacao': 'variacao', 'valor_variavel': 'valor da tipada em questão', 'obs': 'simbolo - variação - tipologia'}]
        todas_tipologias_variaveis = dict()
        for k, v in tipada_variaveis.items():
            # v[0] -> lista dos valores de todas as tipologias
            # v[1] -> lista das vagas de todas as tipologias
            index = 0
            variaveis_detalhadas = list()
            # Os replaces são para formatar o texto em um padrão
            # Caso não esteja no padrão gera "index out of bound"
            while index < len(v[0]):
                variaveis_detalhadas.append({
                    "variacao": k[-7:].replace(" ", "").replace("-", " - "),
                    "valor_variavel": v[0][index][3],
                    "obs": v[0][index][4].replace(" ", "").replace("-", " - "),
                })
                index = index + 1
            todas_tipologias_variaveis[v[0][index-1][4].replace(" ", "").replace("-", " - ")] = variaveis_detalhadas

        tipologia = 0
        for tipada_fixa in zipped:
            # Mapeamento para buscar os dados de cada variação de uma tipologia específica
            var_1 = [k for k in todas_tipologias_variaveis if k.endswith("VAR - 1")][0]
            var_2 = [k for k in todas_tipologias_variaveis if k.endswith("VAR - 2")][0]
            var_3 = [k for k in todas_tipologias_variaveis if k.endswith("VAR - 3")][0]
            # Fixa + variável de maior valor (var 3, última tipologia)
            valor_total = float(tipada_fixa[0][3].replace(".", "").replace(",", ".")) + float(todas_tipologias_variaveis[var_3][tipologia]["valor_variavel"].replace(".", "").replace(",", "."))
            # (FCs/GRATs fixa (tipologia x), VAR-1 (tipologia x), VAR-2 (tipologia x), VAR-3 (tipologia x))
            # Tipologia (x) é o valor do index + 1. Index 0 = Tipologia 1; ...; Index 29 = Tipologia 30
            tipadas_variaveis = ({
                "descricao": tipada_fixa[0][4],
                "simbolo": tipada_fixa[0][5],
                "cod_fc": fixa,
                "qtde_vagas": tipada_fixa[1][7],
                "valor_total": valor_total,
                "obs": f"{tipada_fixa[0][5]} - {tipologia+1}",
                "possui_variavel": True,
                "status_inativa": False,
                "tipologia": tipologia+1
            }, todas_tipologias_variaveis[var_1][tipologia], todas_tipologias_variaveis[var_2][tipologia], todas_tipologias_variaveis[var_3][tipologia])

            tipologia = tipologia + 1
            yield tipadas_variaveis