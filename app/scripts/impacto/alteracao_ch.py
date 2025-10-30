# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

# Imports padrões
import sys
import os
import datetime

# Imports de terceiros
import pandas as pd
from sqlalchemy import or_, func

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.config import db
from app.config.config import create_context
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Aula import Aula
from app.models.base.Funcao import Funcao
from app.models.base.Rubrica import Rubrica
from app.models.base.RubricaVinculo import RubricaVinculo

def servidores_contratar_preenchido():
    """
    Impacto sobre a alteração de carga horária dos professores
    """

    # Inicia uma lista com as funções dos professores
    funcoes_prof = ("Regência de 1ª Fase", "Regência de 2ª Fase e Ensino Médio", "Regência de 1ª e 2ª Fase")

    # Cria uma sub consulta com os vinculos ativos
    sub_vinculos_ativos = (
        Vinculo.query\
        .with_entities(Vinculo.id)\
        .filter(or_(Vinculo.data_fim.is_(None), Vinculo.data_fim > func.now()))\
        .subquery()
    )

    # Busca a modulacao de todos os vinculos ativos que possuem função de professor
    modulacoes_ativas = (db.session.query(
                func.sum(Aula.carga_horaria_aulas).label("soma_ch"),
                Aula.vinculo_id
            )\
        .join(Funcao, Aula.funcao_id == Funcao.id)\
        .filter(Aula.vinculo_id.in_(sub_vinculos_ativos))\
        .filter(Funcao.classificacao.in_(funcoes_prof))\
        .filter(Aula.data_retirada.is_(None))\
        .group_by(Aula.vinculo_id)\
        .subquery())

    # Agrupa a carga horária e conta quantos professores fazem tal carga horária
    quantidade_prof_por_ch = (
        db.session.query(
            modulacoes_ativas.c.soma_ch,
            func.count(modulacoes_ativas.c.vinculo_id)
        )
        .group_by(modulacoes_ativas.c.soma_ch)
        .all()
    )

    # Busca o número que será usado para transformar no novo modelo
    multiplicador = 30/32
    contratacoes_necessarias = []
    total_prof = 0

    # Calculo de quantas contratações serão necessárias
    for ch, qtd in quantidade_prof_por_ch:

        if ch >= 16 and ch <= 32:
            # Coloca em uma variavel a qtd de aulas total
            total_aulas = ch * qtd

            # Quantidade de servidores necessário a partir da nova carga horária
            novo_ch = round(ch * multiplicador)

            # Diferença de professores
            prof_a_contratar = (total_aulas / novo_ch) - qtd

            # Acrescenta na lista a contratação daquela carga horária
            contratacoes_necessarias.append({
                "carga_horaria_antiga": ch,
                "carga_horaria_nova": novo_ch,
                "total_prof": qtd,
                "diff_prof": prof_a_contratar
            })

    # Percorre a lista somando a qtd de professores á serem contratados
    for ch in contratacoes_necessarias:
        total_prof += ch['diff_prof']
        print(f"A CH de {ch['carga_horaria_antiga']} aulas \nPossui {ch['total_prof']} servidores \nPrecisa de {ch['diff_prof']} \nPassarão a dar {ch['carga_horaria_nova']} aulas \n-----------------------------------------")

    # Printa o resultado da quantidade de profs a serem contratados
    print(f'O total de professores a serem contratados é de: {round(total_prof)}')

    return contratacoes_necessarias

def servidores_contratar_vago(df):
    """
    Busca as aulas vagas atuais e faz o cálculo de quantos professores serão necessários para suprir no novo modelo
    """

    # Converte a coluna em número antes de somar
    df["CH Semanal"] = pd.to_numeric(df['CH Semanal'], errors="coerce")

    # Filtra a planilha e busca somente as aulas que não possuem modulação
    filtro = df[(df["CPF SERVIDOR"].isna()) | (df['CPF SERVIDOR'] == "              ")]

    # Soma todos os valores da coluna CH SEMANAL
    aulas_total = filtro['CH Semanal'].sum()

    # Qtd de servidores para suprir o deficit
    qtd_servidores_contratar_novo = round((aulas_total / 30))
    qtd_servidores_contratar_atual = round((aulas_total / 32))


    return qtd_servidores_contratar_novo, qtd_servidores_contratar_atual

def buscar_aulas_sem_mdl(df):
    """
    Função utilizada para buscar as aulas sem modulação de cada df
    """

    # Pega a qtd de aulas sem mdl
    deficits_caracteristica = df[(df['CPF SERVIDOR'] == "") & ((df['INTEGRAL'] == "Sim") | (df['INTEGRAL'] == "") & ())]
    deficits_caracteristica = int(pd.to_numeric(deficits_caracteristica['CH Semanal'], errors='coerce').sum())
    return deficits_caracteristica

def buscar_qtd_aulas_escola(df):
    """
    Função usada para contabilizar a qtd de aulas por escola
    """
    # Aplica filtros para aparecerem somente as aulas
    df_filtrado = df[
        (df['TIPO CH'] == "Aula") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") &
        ()
    ]

    # Agrupa pela turmas e salva o tamanho da lista
    qtd_turma = len(df_filtrado['CÓDIGO TURMA'].unique().tolist())

    return qtd_turma

def buscar_qtd_turmas_escola(df, integral=False):
    """
    Função usada para contabilizar a qtd de turmas por escola
    """
    # Aplica filtros para aparecerem somente as aulas
    df_filtrado = df[
        (df['TIPO CH'] == "Aula") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA") &
        (df['CÓDIGO TURMA'].notna()) &
        (~df['DISCIPLINA'].str.contains("ELETIVA", case=False, na=False)) &
        (~df['RELATÓRIO'].str.contains("REAGRUPAMENTO", case=False, na=False)) &
        (df['SÉRIE'].notna()) &
        (df['SÉRIE'] != "") &
        (df['RELATÓRIO'] != "ATIVIDADE COMPLEMENTAR") &
        (df['RELATÓRIO'] != "COMPLEMENTAÇÃO OUTROS") &
        (df['RELATÓRIO'] != "AEE") &
        (df['RELATÓRIO'] != "REFORÇO DA APRENDIZAGEM")
    ]

    if integral:
        df_filtrado = df_filtrado[(df_filtrado['INTEGRAL'] == "Sim")]

    # Agrupa pela turmas e salva o tamanho da lista
    lista_turma = df_filtrado['CÓDIGO TURMA'].unique().tolist()
    qtd_turma = len(lista_turma)

    return qtd_turma, lista_turma

def aulas_matriz_turma(df, integral=False):
    """
    Função usada para descobrir a matriz de aulas de uma turma
    """

    # Filtra as aulas que são desejadas
    filtro_aulas = df[
        (df['DISCIPLINA'] != "CURSOS FIC") &
        (df['TIPO CH'] == "Aula") &
        (df['SUBSTITUIÇÃO'] == "Não") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA") &
        (~df['DISCIPLINA'].str.contains("ELETIVA", case=False, na=False)) &
        (df['RELATÓRIO'] != "REFORÇO DA APRENDIZAGEM")
    ]
    # (~df['DISCIPLINA'].str.contains("ELETIVA", case=False, na=False)) &


    if integral:
        filtro_aulas = filtro_aulas[(filtro_aulas['INTEGRAL'] == "Sim")]

    # Converte o número
    matriz_turma = int(pd.to_numeric(filtro_aulas['CH Semanal'], errors='coerce').sum())
    return matriz_turma

def buscar_prof_escola(df, escola, municipio, caracteristica, integral=False):
    """
    Função utilizada para buscar a qtd de prof de acordo com a escola
    """

    # Aplica os filtros necessários para pegar os prof desejados
    filtro_prof = df[
        (df['TIPO CH'] == "Aula") &
        (df['SUBSTITUIÇÃO'] == "Não") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA") &
        (df['RELATÓRIO'] != "COMPLEMENTAÇÃO OUTROS")
    ]

    # Filtra pela integral
    if integral:
        filtro_prof = filtro_prof[(filtro_prof['INTEGRAL'] == "Sim")]

    # Faz o agrupamento de todos os prof com suas ch
    ch_servidores = filtro_prof.groupby(['VÍNCULO', 'INTEGRAL'])['CH SERVIDOR'].sum()

    # Converte em um data frame
    df_servidores = ch_servidores.reset_index()

    # Cria colunas e acrescenta o valor do inep e municipio
    df_servidores['INEP'] = escola
    df_servidores['MUNICÍPIO'] = municipio
    df_servidores['CARACTERÍSTICA'] = caracteristica

    return df_servidores, len(df_servidores)

def qtd_servidores_disciplinas(df, municipio, escola, caracteristica):
    """
    Busca a qtd de servidores daquela escola que ministra aquela disciplina
    """

    # Separa as aulas de cada disciplina e conta qtd de servidores
    filtro = df[
        (df['TIPO CH'] == "Aula") &
        (df['SUBSTITUIÇÃO'] == "Não") &
        (df['DISCIPLINA'] != "CURSOS FIC") &
        (df['CPF SERVIDOR'] != "") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA")
    ]

    # Cria uma tabela cruzada
    tabela_final = (
        filtro.pivot_table(
            index='DISCIPLINA',
            columns='SITUAÇÃO DO VÍNCULO',
            values=['VÍNCULO', 'CH SERVIDOR'],
            aggfunc={'VÍNCULO':'nunique', 'CH SERVIDOR': 'sum'},
            fill_value=0
        )
        .reset_index()
    )

    # Achatar colunas do MultiIndex alterando o nome
    tabela_final.columns = [
        f"{col[0].replace(' ' , '_')}_{col[1].replace(' ', '_').replace('\xa0', '_')}" if col[1] else col[0]
        for col in tabela_final.columns.to_flat_index()
    ]

    # Acrescenta algumas colunas com valores necessários
    tabela_final['MUNICIPIO'] = municipio
    tabela_final['INEP'] = escola
    tabela_final['CARACTERÍSTICA'] = caracteristica
    # tabela_final['TOTAL_PROF'] = tabela_final[['VÍNCULO_CARGO_EFETIVO', 'VÍNCULO_CONTRATO_TEMPORÁRIO']].sum(axis=1, numeric_only=True)

    # Separa as aulas de cada disciplina e conta a qtd de deficits
    filtro_sem_mdl = df[
        (df['TIPO CH'] == "Aula") &
        (df['SUBSTITUIÇÃO'] == "Não") &
        (df['DISCIPLINA'] != "CURSOS FIC") &
        (df['CPF SERVIDOR'] == "") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA")
    ]

    # Cria uma tabela com a qtd de aulas
    groupby_sem_mdl = filtro_sem_mdl.groupby(['DISCIPLINA', 'INTEGRAL'])['CH Semanal'].sum()

    # Transforma devolta em um df
    tabela_final_sem_mdl = groupby_sem_mdl.reset_index()

    # Acrescenta algumas colunas com valores necessários
    tabela_final_sem_mdl['MUNICIPIO'] = municipio
    tabela_final_sem_mdl['INEP'] = escola
    tabela_final_sem_mdl['CARACTERÍSTICA'] = caracteristica

    # Soma a qtd de aulas que estão vagas
    qtd_aulas_vagas = int(tabela_final_sem_mdl['CH Semanal'].sum())

    return tabela_final, tabela_final_sem_mdl, qtd_aulas_vagas

def calcular_24(df, inep, municipio, caracteristica):
    """
    Calcula a nova ch dos servidores e cálcula o deficit
    """
    # Pega o fator de multiplicação
    multiplicador = 30/32
    contratacoes_necessarias = []
    total_deficit_gerado = 0

    # Pega o DF e agrupa por ch somada e faz a conversão
    filtro_prof = df[
        (df['TIPO CH'] == "Aula") &
        (df['SUBSTITUIÇÃO'] == "Não") &
        (df['CPF SERVIDOR'] != "") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA")
    ]



def calcular_nova_ch(df, inep, municipio, caracteristica):
    """
    Calcula a nova ch dos servidores e cálcula o deficit
    """
    # Pega o fator de multiplicação
    multiplicador = 30/32
    contratacoes_necessarias = []
    total_deficit_gerado = 0

    # Pega o DF e agrupa por ch somada e faz a conversão
    filtro_prof = df[
        (df['TIPO CH'] == "Aula") &
        (df['SUBSTITUIÇÃO'] == "Não") &
        (df['CPF SERVIDOR'] != "") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") &
        (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA")
    ]

    # Agrupa os vinculos e soma a CH
    ch_servidores = filtro_prof.groupby('VÍNCULO')['CH SERVIDOR'].sum()

    # Faz a contagem de quantos servidores cada ch tem
    contagem_ch = ch_servidores.value_counts()

    # Transforma em um DF e nomeia as colunas
    contagem_ch = contagem_ch.reset_index()
    contagem_ch.columns = ['CARGA_HORARIA', 'QTD_PROFESSORES']

    for _, row in contagem_ch.iterrows():
        ch = row['CARGA_HORARIA']
        qtd = row['QTD_PROFESSORES']

        # Total de aulas ministradas atualmente por essa categoria
        total_aulas = ch * qtd

        # Nova carga horária aplicada (ex: 32 → 30)
        # novo_ch = round(ch * multiplicador)
        novo_ch = int(ch * multiplicador)

        # Quantidade total de professores necessários com a nova regra
        total_prof_necessario = total_aulas / novo_ch

        # Quantidade de deficit gerado
        deficit_gerado = (ch - novo_ch) * qtd

        # Diferença: quantos faltam contratar
        prof_a_contratar = total_prof_necessario - qtd

        contratacoes_necessarias.append({
            "CH_ANTIGA": ch,
            "CH_NOVA": novo_ch,
            "TOTAL_PROF": qtd,
            "TOTAL_PROF_COM_CH_NOVA": total_prof_necessario,
            "PROF_A_CONTRATAR": prof_a_contratar,
            "DEFICIT_GERADO": deficit_gerado
        })

    # Transforma em DataFrame para analisar melhor
    df_contratacoes = pd.DataFrame(contratacoes_necessarias)
    df_contratacoes['INEP'] = inep
    df_contratacoes['MUNICIPIO'] = municipio
    df_contratacoes['CARACTERISTICA'] = caracteristica

    if not df_contratacoes.empty:
        # Busca a quantidade total de deficits gerados na escola
        total_deficit_gerado = int(df_contratacoes['DEFICIT_GERADO'].sum())

    return df_contratacoes, total_deficit_gerado

def deficit_gerado(df, df_servidores, escola, caracteristica):
    # Define variáveis
    deficits_gerados = []

    # Pega os vínculos dos servidores
    vinculos = df_servidores['VÍNCULO'].unique().tolist()

    # Percorre os vínculos
    for vinculo in vinculos:
        # Define variáveis
        nome_escola = []
        flag_outra_escola = False
        deficit_prof = 0
        nome_escola_final = ""
        funcao_administrativa = False

        if int(vinculo) == 250220:
            print("a")

        # Filtra a aula do vínculo
        filtro_deficit = df[
            (df['SUBSTITUIÇÃO'] == "Não") &
            (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") &
            (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA") &
            (df['VÍNCULO'] == vinculo)
        ].copy()

        # Trata a coluna integral
        filtro_deficit['INTEGRAL'] = filtro_deficit['INTEGRAL'].fillna('Não informado')
        filtro_deficit['INTEGRAL'] = filtro_deficit['INTEGRAL'].replace('', 'Não Informado')

        # Agrupar pela Escola, Integral, Nome da Escola e soma CH
        groupby_aulas = (filtro_deficit.groupby(['CÓDIGO MEC', 'TIPO CH', 'INTEGRAL', 'LOTAÇÃO'], as_index=False)['CH SERVIDOR'].sum())
        groupby_aulas.reset_index()

        # Verifica se o professor possui função administrativa
        if not groupby_aulas[(groupby_aulas['TIPO CH'] == 'Hora')].empty:
            funcao_administrativa = True

        # Filtra somente as aulas
        groupby_aulas = groupby_aulas[groupby_aulas['TIPO CH'] == "Aula"]

        # Verifica se o professor é integral
        if not groupby_aulas[(groupby_aulas['INTEGRAL'] == "Sim")].empty:

            # Pegar aulas integrais
            aulas_integrais = groupby_aulas[(groupby_aulas['INTEGRAL'] == "Sim")]['CH SERVIDOR'].sum()

            # Filtrar as aulas não integrais
            groupby_aulas = groupby_aulas[((groupby_aulas['INTEGRAL'] == "Não") | (groupby_aulas['INTEGRAL'] == "Não Informado") ) & (groupby_aulas['TIPO CH'] == "Aula")]

            # Verificar se o df está vazio
            if groupby_aulas.empty:
                continue

            # Percorre e soma as aulas
            for _, row in groupby_aulas.iterrows():
                deficit_prof += row['CH SERVIDOR']
                nome_escola.append(row['LOTAÇÃO'])

        # nome_escola = list(dict.fromkeys(nome_escola))

        # Concatena o nome das escolas
        if len(nome_escola) >= 2:
            nome_escola_final = ", ".join(nome_escola)
            flag_outra_escola = True
        elif len(nome_escola) == 1:
            nome_escola_final = nome_escola[0]

        # Salva o déficit gerado
        deficits_gerados.append({
            "VÍNCULO": vinculo,
            "CARACTERÍSTICA": caracteristica,
            "ESCOLAS": nome_escola_final,
            "DEFICIT_GERADO": deficit_prof,
            "AULAS INTEGRAIS": aulas_integrais,
            "ORIGEM_INTEGRAL": escola,
            "OUTRA ESCOLA": flag_outra_escola,
            'FUNÇÃO ADMINISTRATIVA': funcao_administrativa
        })


    return pd.DataFrame(deficits_gerados)

def reajuste_integrais(df):

    caracteristicas = [
        "Tempo Integral Misto - 7h e parcial",
        "Tempo Integral - 7h"
    ]

    df_caracteristicas = df[df['CARACTERÍSTICA'].isin(caracteristicas)].copy()

    # Corrigi as colunas 'CPF SERVIDOR' e 'INTEGRAL' retirando os espaços exessivos
    df_caracteristicas['CPF SERVIDOR'] = df_caracteristicas['CPF SERVIDOR'].astype(str).str.strip()
    df_caracteristicas['INTEGRAL'] = df_caracteristicas['INTEGRAL'].astype(str).str.strip()
    df_caracteristicas['CÓDIGO DA FUNÇÃO'] = df_caracteristicas['CÓDIGO DA FUNÇÃO'].astype(str).str.strip()
    df_caracteristicas['SÉRIE'] = df_caracteristicas['SÉRIE'].astype(str).str.strip()
    df_caracteristicas["CH Semanal"] = pd.to_numeric(df_caracteristicas["CH Semanal"], errors="coerce").fillna(0)

    # Cria uma lista vazia
    lista_caracteristicas = []
    lista_escola = []
    lista_municipios = []

    # Cria um df vazio para juntar os servidores
    df_servidores_total = pd.DataFrame(columns=["VÍNCULO", "CH SERVIDOR", "INEP", "MUNICÍPIO", "CARACTERÍSTICA", "INTEGRAL"])
    df_deficits = pd.DataFrame(columns=["DISCIPLINA", "INTEGRAL", "CH Semanal", "MUNICIPIO", "INEP", "CARACTERÍSTICA"])
    df_qtd_servidor_por_disciplina_total = pd.DataFrame(columns=["DISCIPLINA", "CH_SERVIDOR_CARGO_EFETIVO", "CH_SERVIDOR_CONTRATO_TEMPORÁRIO", "VÍNCULO_CARGO_EFETIVO", "VÍNCULO_CONTRATO_TEMPORÁRIO", "MUNICIPIO", "INEP", "CARACTERÍSTICA"])
    df_deficit_gerados = pd.DataFrame(columns=["VÍNCULO","CARACTERÍSTICA", "ESCOLAS", "DEFICIT_GERADO", "AULAS INTEGRAIS", "ORIGEM_INTEGRAL", "OUTRA ESCOLA", "FUNÇÃO ADMINISTRATIVA"])
    # df_qtd_servidor_por_disciplina_total = pd.DataFrame(columns=["DISCIPLINA", "CH_SERVIDOR_CARGO_EFETIVO", "CH_SERVIDOR_CONTRATO_TEMPORÁRIO", "VÍNCULO_CARGO_EFETIVO", "VÍNCULO_CONTRATO_TEMPORÁRIO", "MUNICÍPIO", "INEP", "CARACTERÍSTICA"])

    # Percorre a lista de características
    for caracteristica in caracteristicas:
        # Define algumas variáveis
        total_prof_caracteristica = 0
        total_escolas_caracteristica = 0
        aulas_total_municipio = 0

        # Filtra pela característica
        filtro_caracteristica = df_caracteristicas[df_caracteristicas['CARACTERÍSTICA'] == caracteristica].copy()

        # Pega os municípios
        municipios = filtro_caracteristica['MUNICÍPIO'].unique().tolist()

        # Percorre os municipios
        for municipio in municipios:
            # Inicia as variaveis
            aulas_total_municipio = 0
            total_prof_municipio = 0
            total_deficit_municipio = 0
            total_deficit_gerado_municipio = 0

            # Filtra o df pelo municipio e caracteristica
            df_municipio = filtro_caracteristica[filtro_caracteristica['MUNICÍPIO'] == municipio]

            # Pega as escolas e coloca em uma lista
            escolas = df_municipio['CÓDIGO MEC'].unique().tolist()
            total_escolas_municipio = len(escolas)
            total_escolas_caracteristica += total_escolas_municipio

            # Percorre as escolas
            for escola in escolas:
                # Define algumas variáveis
                aulas_matriz_escola = 0

                # Filtra pela escola
                filtro_escola = df_municipio[df_municipio['CÓDIGO MEC'] == escola]

                # Busca a qtd de pessoas por disciplinas junto com a qtd de vagas
                df_qtd_prof_por_disciplina, df_qtd_horas_por_disciplina_deficit, qtd_deficit_por_escola = qtd_servidores_disciplinas(filtro_escola, municipio, escola, caracteristica)
                total_deficit_municipio += qtd_deficit_por_escola

                # Busca a qtd de prof
                df_servidores_escola, qtd_prof_por_escola = buscar_prof_escola(filtro_escola, escola, municipio, caracteristica, integral=True)
                total_prof_caracteristica += qtd_prof_por_escola
                total_prof_municipio += qtd_prof_por_escola

                df_deficit_gerado = deficit_gerado(df, df_servidores_escola, filtro_escola['LOTAÇÃO'].iloc[0], caracteristica)

                # Concatena os dados de cada escola no df total de cada um
                df_servidores_total = pd.concat([df_servidores_total, df_servidores_escola])
                df_qtd_servidor_por_disciplina_total = pd.concat([df_qtd_servidor_por_disciplina_total, df_qtd_prof_por_disciplina])
                df_deficits = pd.concat([df_deficits, df_qtd_horas_por_disciplina_deficit])
                df_deficit_gerados = pd.concat([df_deficit_gerados, df_deficit_gerado])

                # Busca a qtd de turmas
                qtd_turmas, lista_turma = buscar_qtd_turmas_escola(filtro_escola, integral=True)

                for turma in lista_turma:
                    # Filtra pela turma
                    filtro_turma = filtro_escola[filtro_escola['CÓDIGO TURMA'] == turma]

                    # Soma a qtd de aulas matriz da turma
                    aulas_matriz_escola += aulas_matriz_turma(filtro_turma, integral=True)

                # Cria um dicionário com as informações das escolas
                dicionario_escola = {
                    "caracteristica": caracteristica,
                    "municipio": municipio,
                    "escola": filtro_escola['LOTAÇÃO'].iloc[0],
                    "inep": escola,
                    "matriz_escola": aulas_matriz_escola,
                    "qtd_prof": qtd_prof_por_escola,
                    "qtd_turma": qtd_turmas,
                    "deficit": qtd_deficit_por_escola
                }

                # Acrescenta a escola em uma lista
                lista_escola.append(dicionario_escola)

                # Soma total das aulas por escola
                aulas_total_municipio += aulas_matriz_escola

                # Soma total de deficits gerados

            # Cria um dicionário de municipio
            dicionario_municipio = {
                "caracterisitica": caracteristica,
                "municipio": municipio,
                "total_escolas": total_escolas_municipio,
                "total_prof": total_prof_municipio,
                "aulas_deficit": total_deficit_municipio,
                "aulas_matriz":aulas_total_municipio,
            }

            # Acrescenta o dicionario na lista de municipios
            lista_municipios.append(dicionario_municipio)



    # Cria um DF com os dados dos Municipios
    df_resumo_municipio = pd.DataFrame([
        {
            "caracteristica": m['caracterisitica'],
            "municipio": m["municipio"],
            "total_escolas": m["total_escolas"],
            "total_prof": m["total_prof"],
            "aulas_deficit": m["aulas_deficit"],
            "aulas_matriz:":m["aulas_matriz"],
        }
        for m in lista_municipios
    ])

    # Cria um DF com os dados das escolas
    df_resumo_escolas = pd.DataFrame([
        {
            "caracteristica": e['caracteristica'],
            "municipio": e["municipio"],
            "escola": e["escola"],
            "inep": e["inep"],
            "matriz_escola": e["matriz_escola"],
            "qtd_prof": e["qtd_prof"],
            "qtd_turma": e["qtd_turma"],
            "deficit": e["deficit"],
        }
        for e in lista_escola
    ])



    with pd.ExcelWriter("relatorio_teste_arredondamento_baixo.xlsx") as writer:
        df_qtd_servidor_por_disciplina_total.to_excel(writer, sheet_name="qtd_servidor_por_disciplina")
        df_deficits.to_excel(writer, sheet_name="deficits")
        df_servidores_total.to_excel(writer, sheet_name="servidores_modulados")
        df_resumo_municipio.to_excel(writer, sheet_name="resumo_municipio")
        df_resumo_escolas.to_excel(writer, sheet_name="resumo_escolas")
        df_deficit_gerados.to_excel(writer, sheet_name="nova_ch")

    print("Finalizou")


def reajuste_todas_caracteristicas(df):
    """
    Agrupa por caracteristica e o novo modelo de 30 aulas
    """
    # Lista de características que nos interessam
    caracteristicas = [
        "Escola Especial com Escolarização",
        "NAEE",
        "Tempo Integral - duplo 7h",
        "Tempo Integral Misto - 7h e parcial",
        "Não se aplica",
        "Escola Militar",
        "Tempo Integral - 9h",
        "Escola Militar/Integral",
        "Tempo Integral - 7h",
        "Escola Tempo Integral"
    ]



    # Filtra pela características que nos interessam
    df_caracteristicas = df[df['CARACTERÍSTICA'].isin(caracteristicas)].copy()

    # Corrigi as colunas 'CPF SERVIDOR' e 'INTEGRAL' retirando os espaços exessivos
    df_caracteristicas['CPF SERVIDOR'] = df_caracteristicas['CPF SERVIDOR'].astype(str).str.strip()
    df_caracteristicas['INTEGRAL'] = df_caracteristicas['INTEGRAL'].astype(str).str.strip()
    df_caracteristicas['CÓDIGO DA FUNÇÃO'] = df_caracteristicas['CÓDIGO DA FUNÇÃO'].astype(str).str.strip()
    df_caracteristicas['SÉRIE'] = df_caracteristicas['SÉRIE'].astype(str).str.strip()
    df_caracteristicas["CH Semanal"] = pd.to_numeric(df_caracteristicas["CH Semanal"], errors="coerce").fillna(0)

    # Cria uma lista vazia
    lista_caracteristicas = []
    lista_escola = []
    lista_municipios = []

    # Cria um df vazio para juntar os servidores
    df_servidores_total = pd.DataFrame(columns=["VÍNCULO", "CH SERVIDOR", "INEP", "MUNICÍPIO", "CARACTERÍSTICA", "INTEGRAL"])
    df_deficits = pd.DataFrame(columns=["DISCIPLINA", "INTEGRAL", "CH Semanal", "MUNICIPIO", "INEP", "CARACTERÍSTICA"])
    df_qtd_servidor_por_disciplina_total = pd.DataFrame(columns=["DISCIPLINA", "CH_SERVIDOR_CARGO_EFETIVO", "CH_SERVIDOR_CONTRATO_TEMPORÁRIO", "VÍNCULO_CARGO_EFETIVO", "VÍNCULO_CONTRATO_TEMPORÁRIO", "MUNICIPIO", "INEP", "CARACTERÍSTICA"])
    df_deficit_gerado = pd.DataFrame()
    # df_qtd_servidor_por_disciplina_total = pd.DataFrame(columns=["DISCIPLINA", "CH_SERVIDOR_CARGO_EFETIVO", "CH_SERVIDOR_CONTRATO_TEMPORÁRIO", "VÍNCULO_CARGO_EFETIVO", "VÍNCULO_CONTRATO_TEMPORÁRIO", "MUNICÍPIO", "INEP", "CARACTERÍSTICA"])

    # Percorre a lista de características
    for caracteristica in caracteristicas:
        # Define algumas variáveis
        total_prof_caracteristica = 0
        total_escolas_caracteristica = 0
        aulas_total_municipio = 0

        # Filtra pela característica
        filtro_caracteristica = df_caracteristicas[df_caracteristicas['CARACTERÍSTICA'] == caracteristica].copy()

        # Pega os municípios
        municipios = filtro_caracteristica['MUNICÍPIO'].unique().tolist()

        # Percorre os municipios
        for municipio in municipios:
            # Inicia as variaveis
            aulas_total_municipio = 0
            total_prof_municipio = 0
            total_deficit_municipio = 0
            total_deficit_gerado_municipio = 0

            # Filtra o df pelo municipio e caracteristica
            df_municipio = filtro_caracteristica[filtro_caracteristica['MUNICÍPIO'] == municipio]

            # Pega as escolas e coloca em uma lista
            escolas = df_municipio['CÓDIGO MEC'].unique().tolist()
            total_escolas_municipio = len(escolas)
            total_escolas_caracteristica += total_escolas_municipio

            # Percorre as escolas
            for escola in escolas:
                # Define algumas variáveis
                aulas_matriz_escola = 0

                # Filtra pela escola
                filtro_escola = df_municipio[df_municipio['CÓDIGO MEC'] == escola]

                # Busca a qtd de pessoas por disciplinas junto com a qtd de vagas
                df_qtd_prof_por_disciplina, df_qtd_horas_por_disciplina_deficit, qtd_deficit_por_escola = qtd_servidores_disciplinas(filtro_escola, municipio, escola, caracteristica)
                total_deficit_municipio += qtd_deficit_por_escola

                # Busca a qtd de prof
                df_servidores_escola, qtd_prof_por_escola = buscar_prof_escola(filtro_escola, escola, municipio, caracteristica)
                total_prof_caracteristica += qtd_prof_por_escola
                total_prof_municipio += qtd_prof_por_escola

                # Calcula o impacto sobre a escola
                df_deficit_gerado_escola_detalhado, total_deficit_gerado = calcular_nova_ch(filtro_escola, escola, municipio, caracteristica)

                # Concatena os dados de cada escola no df total de cada um
                df_servidores_total = pd.concat([df_servidores_total, df_servidores_escola])
                df_qtd_servidor_por_disciplina_total = pd.concat([df_qtd_servidor_por_disciplina_total, df_qtd_prof_por_disciplina])
                df_deficits = pd.concat([df_deficits, df_qtd_horas_por_disciplina_deficit])
                df_deficit_gerado = pd.concat([df_deficit_gerado, df_deficit_gerado_escola_detalhado])

                # Busca a qtd de turmas
                qtd_turmas, lista_turma = buscar_qtd_turmas_escola(filtro_escola)

                for turma in lista_turma:
                    # Filtra pela turma
                    filtro_turma = filtro_escola[filtro_escola['CÓDIGO TURMA'] == turma]

                    # Soma a qtd de aulas matriz da turma
                    aulas_matriz_escola += aulas_matriz_turma(filtro_turma)

                # Cria um dicionário com as informações das escolas
                dicionario_escola = {
                    "caracteristica": caracteristica,
                    "municipio": municipio,
                    "escola": filtro_escola['LOTAÇÃO'].iloc[0],
                    "inep": escola,
                    "matriz_escola": aulas_matriz_escola,
                    "qtd_prof": qtd_prof_por_escola,
                    "qtd_turma": qtd_turmas,
                    "deficit": qtd_deficit_por_escola,
                    "deficit_gerado": total_deficit_gerado
                }

                # Acrescenta a escola em uma lista
                lista_escola.append(dicionario_escola)

                # Soma total das aulas por escola
                aulas_total_municipio += aulas_matriz_escola

                # Soma total de deficits gerados
                total_deficit_gerado_municipio += total_deficit_gerado

            # Cria um dicionário de municipio
            dicionario_municipio = {
                "caracterisitica": caracteristica,
                "municipio": municipio,
                "total_escolas": total_escolas_municipio,
                "total_prof": total_prof_municipio,
                "aulas_deficit": total_deficit_municipio,
                "aulas_matriz":aulas_total_municipio,
                "deficit_gerado": total_deficit_gerado_municipio
            }

            # Acrescenta o dicionario na lista de municipios
            lista_municipios.append(dicionario_municipio)



    # Cria um DF com os dados dos Municipios
    df_resumo_municipio = pd.DataFrame([
        {
            "caracteristica": m['caracterisitica'],
            "municipio": m["municipio"],
            "total_escolas": m["total_escolas"],
            "total_prof": m["total_prof"],
            "aulas_deficit": m["aulas_deficit"],
            "aulas_matriz:":m["aulas_matriz"],
            "deficit_gerado": m["deficit_gerado"]
        }
        for m in lista_municipios
    ])

    # Cria um DF com os dados das escolas
    df_resumo_escolas = pd.DataFrame([
        {
            "caracteristica": e['caracteristica'],
            "municipio": e["municipio"],
            "escola": e["escola"],
            "inep": e["inep"],
            "matriz_escola": e["matriz_escola"],
            "qtd_prof": e["qtd_prof"],
            "qtd_turma": e["qtd_turma"],
            "deficit": e["deficit"],
            "deficit_gerado": e["deficit_gerado"]
        }
        for e in lista_escola
    ])

    with pd.ExcelWriter("relatorio_teste_arredondamento_baixo.xlsx") as writer:
        df_qtd_servidor_por_disciplina_total.to_excel(writer, sheet_name="qtd_servidor_por_disciplina")
        df_deficits.to_excel(writer, sheet_name="deficits")
        df_servidores_total.to_excel(writer, sheet_name="servidores_modulados")
        df_resumo_municipio.to_excel(writer, sheet_name="resumo_municipio")
        df_resumo_escolas.to_excel(writer, sheet_name="resumo_escolas")
        df_deficit_gerado.to_excel(writer, sheet_name="nova_ch")

    print("Finalizou")

def servidores_cepi_7h_24_32(df):
    """
    Busca as escolas CEPI de 7hrs e converte de 24 aulas -> 32 aulas
    """

    # Filtra pela características que nos interessam
    df_filtrados = df[df['CARACTERÍSTICA'].isin(["Tempo Integral - 7h", "Tempo Integral Misto - 7h e parcial"])]

    # Cria uma lista das escolas que aparecem no filtro
    caracteristicas = df_filtrados['CARACTERÍSTICA'].unique().tolist()

    # Cria uma lista vazia
    caracteristicas_lista = []
    deficits = []
    servidores_lista = []

    # Percorre a lista de características
    for caracteristica in caracteristicas:
        # Define algumas variáveis
        cepis = []
        lotacoes_deficit = []
        turma_caracteristica = 0
        prof_caracteristica = 0
        prof_caracteristica_8 = 0
        prof_caracteristica_outros = 0
        novo_prof_carcteristica = 0
        total_deficit = 0
        total_aulas_caracteristica = 0
        total_aulas_24 = 0
        total_aulas_8 = 0
        total_aulas_outros = 0

        # Filtra o df pela característica
        filtrados = df_filtrados[df_filtrados['CARACTERÍSTICA'] == caracteristica].copy()

        # Corrigi as colunas 'CPF SERVIDOR' e 'INTEGRAL' retirando os espaços exessivos
        filtrados['CPF SERVIDOR'] = filtrados['CPF SERVIDOR'].astype(str).str.strip()
        filtrados['INTEGRAL'] = filtrados['INTEGRAL'].astype(str).str.strip()
        filtrados['CÓDIGO DA FUNÇÃO'] = filtrados['CÓDIGO DA FUNÇÃO'].astype(str).str.strip()
        filtrados['SÉRIE'] = filtrados['SÉRIE'].astype(str).str.strip()

        # Pega a qtd de aulas sem mdl
        deficits_caracteristica = filtrados[(filtrados['CPF SERVIDOR'] == "") & ((filtrados['INTEGRAL'] == "Sim") | (filtrados['INTEGRAL'] == "" ))]
        deficits_caracteristica = int(pd.to_numeric(deficits_caracteristica['CH Semanal'], errors='coerce').sum())

        # Soma a qtd de aulas por caracteristica
        total_aulas_caracteristica = filtrados[(filtrados['TIPO CH'] == "Aula") & ((filtrados['INTEGRAL'] == "Sim") | (filtrados['INTEGRAL'] == "" )) & (filtrados['SUBSTITUIÇÃO'] == "Não" ) & (filtrados['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") & (filtrados['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA") & (filtrados['RELATÓRIO'] != "REFORÇO DA APRENDIZAGEM") & ((filtrados['CÓDIGO DA FUNÇÃO'] == "036") | (filtrados['CÓDIGO DA FUNÇÃO'] == ""))]
        total_aulas_caracteristica = int(pd.to_numeric(total_aulas_caracteristica['CH Semanal'], errors='coerce').sum())

        filtro_turma_eletiva = filtrados[filtrados['DISCIPLINA'].str.contains("ELETIVA", case=False, na=False) & ((filtrados['INTEGRAL'] == "Sim") | (filtrados['INTEGRAL'] == "")) & (filtrados['TIPO CH'] == "Aula") & (filtrados['SUBSTITUIÇÃO'] == "Não" )]
        qtd_turmas_eletivas = len(filtro_turma_eletiva['CÓDIGO TURMA'].unique().tolist())
        total_aula_eletiva = int(pd.to_numeric(filtro_turma_eletiva['CH Semanal'], errors='coerce').sum())
        filtro_turma_eletiva_sem_mdl = filtro_turma_eletiva[filtro_turma_eletiva['CPF SERVIDOR'] == ""]
        total_aula_eletiva_sem_mdl = int(pd.to_numeric(filtro_turma_eletiva_sem_mdl['CH Semanal'], errors='coerce').sum())

        # Pega as escolas e coloca em uma lista
        escolas = filtrados['CÓDIGO MEC'].unique().tolist()
        qtd_escolas = len(escolas)

        # Percorre as escolas
        for escola in escolas:
            # Filtra pela escola
            filtro_escola = filtrados[filtrados['CÓDIGO MEC'] == escola]

            # Filtra as turmas
            filtro_turma = filtro_escola[~filtro_escola['DISCIPLINA'].str.contains("ELETIVA", case=False, na=False) & (filtro_escola['INTEGRAL'] == "Sim") & (filtro_escola['TIPO CH'] == "Aula") & (filtro_escola['SÉRIE'].notna()) & (filtro_escola['SÉRIE'] != "")]

            # Pega a qtd de turmas daquela escola
            qtd_turmas = len(filtro_turma['CÓDIGO TURMA'].unique().tolist())
            turma_caracteristica += qtd_turmas

            # Separa somente os servidores desejados e aulas
            servidores = filtro_escola[((filtro_escola['INTEGRAL'] == "Sim") | (filtro_escola['INTEGRAL'] == "" )) & (filtro_escola['TIPO CH'] == "Aula") & (filtro_escola['SUBSTITUIÇÃO'] == "Não") & (filtro_escola['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") & (filtro_escola['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA")]

            # Agrupa os CPFs
            ch_servidores = servidores.groupby('VÍNCULO')['CH SERVIDOR'].sum()

            # Converte em data frame
            df_ch = ch_servidores.reset_index()

            df_servidores = df_ch # Cria uma cópia para fazer uma verificação
            df_servidores['LOTAÇÃO'] = escola
            df_servidores['CARACTERÍSTICA'] = caracteristica
            servidores_lista.append(df_servidores)

            # Guarda o total de servidores por escola
            qtd_prof_total = len(df_ch)

            # Soma o tatal de aulas do colégio
            total_aulas = int(servidores[~servidores['DISCIPLINA'].str.contains("ELETIVA", case=False, na=False)]['CH SERVIDOR'].sum())
            total_aulas += (qtd_turmas * 2) # Para incluir as aulas eletivas

            # Filtra o DF para buscar somente os registros com menos de 8 aulas
            df_ch_outros = df_ch[df_ch['CH SERVIDOR'] < 8.0]

            # Filtra o DF para buscar somente os de 8 aulas
            df_ch_8 = df_ch[df_ch['CH SERVIDOR'] == 8.0]

            # Filtra o DF para buscar somente os de 24 aulas
            df_ch = df_ch[df_ch['CH SERVIDOR'] == 24.0]

            # Soma o tatal de aulas do colégio de acordo com a qtd de aulas
            qtd_aulas = int(df_ch['CH SERVIDOR'].sum())
            total_aulas_24 += qtd_aulas
            qtd_aulas_8 = int(df_ch_8['CH SERVIDOR'].sum())
            total_aulas_8 += qtd_aulas_8
            qtd_aulas_outros = int(df_ch_outros['CH SERVIDOR'].sum())
            total_aulas_outros += qtd_aulas_outros

            # Busca lista de profs e qtd
            prof_atual_outros = df_ch_outros['VÍNCULO'].unique().tolist()
            qtd_prof_outros = len(prof_atual_outros)
            prof_caracteristica_outros += qtd_prof_outros

            # Busca lista de profs e qtd
            prof_atual_8 = df_ch_8['VÍNCULO'].unique().tolist()
            qtd_prof_8 = len(prof_atual_8)
            prof_caracteristica_8 += qtd_prof_8

            # Busca lista de profs e qtd
            prof_atual = df_ch['VÍNCULO'].unique().tolist()
            qtd_prof = len(prof_atual)
            prof_caracteristica += qtd_prof

            # Cálcula a nova quantidade de professores
            prof_necessario = round(qtd_aulas / 32)
            novo_prof_carcteristica += prof_necessario

            # Cria uma lista para armazenar as aulas que ficará com deficit
            aulas_deficit = []

            # Percorre os servidores que possuem 24 aulas buscando os deficits gerados
            for prof in prof_atual:
                flag = False
                qtd_aulas_deficit = 0

                # Busca na mdl as aulas desse prof
                aulas_prof = df[(df['VÍNCULO'] == prof) & (df['TIPO CH'] == "Aula") & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA") & (df['CÓDIGO DA FUNÇÃO'] != "366")]

                # Agrupa pelo colégio
                ch_escolas = aulas_prof.groupby('CÓDIGO MEC')['CH SERVIDOR'].sum()
                ch_escolas = ch_escolas.reset_index()

                # Verifica se é na mesma escola
                if len(ch_escolas) == 1:
                    if ch_escolas.iloc[0]['CH SERVIDOR'] > 24:
                        qtd_aulas_deficit = int(ch_escolas.iloc[0]['CH SERVIDOR']) - 24
                else:
                    # Percorre a lista de
                    for index, row in ch_escolas.iterrows():
                        if not row['CH SERVIDOR'] == 24:
                            # Qtd de aulas que ficaram com deficit por conta da carga horária
                            qtd_aulas_deficit = int(row['CH SERVIDOR'])

                            if not row['CÓDIGO MEC'] == escola:
                                # Flag que define escola diferente de complemento de ch
                                flag = True
                                break

                # Acumula as aulas deficit
                total_deficit += qtd_aulas_deficit

                # Cria uma lista de todas as escolas que sofrem com o deficit
                escolas_deficit = aulas_prof['LOTAÇÃO'].unique().tolist()

                if qtd_aulas_deficit > 0:
                    # Guarda em um dicionário as informações do deficit
                    informacoes_deficit = {
                        "cpf_servidor": aulas_prof.iloc[0]['CPF SERVIDOR'],
                        "vinculo": aulas_prof.iloc[0]['VÍNCULO'],
                        "nome_servidor":  aulas_prof.iloc[0]['NOME SERVIDOR'],
                        "qtd_aulas": qtd_aulas_deficit,
                        "escolas": escolas_deficit,
                        "escola_origem": escola,
                        "ch_integral": "24",
                        "outra_escola": flag
                    }

                    # Inclui informações na lista
                    aulas_deficit.append(informacoes_deficit)

            # Percorre a lista de professores
            for prof in prof_atual_8:
                flag = False
                qtd_aulas_deficit = 0

                # Busca na mdl as aulas desse prof
                aulas_prof = df[(df['VÍNCULO'] == prof) & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA")]
                horas_prof = aulas_prof[aulas_prof['TIPO CH'] == "Hora"]

                # Agrupa pelo colégio
                ch_prof = aulas_prof.groupby('INTEGRAL')['CH SERVIDOR'].sum()

                horas_total = horas_prof['CH SERVIDOR'].sum()
                if horas_total == 20.0:
                    if "Não" in ch_prof.index:
                        qtd_aulas_deficit = ch_prof.get("Não")
                # else:
                #     print("oi")

                # Acumula as aulas deficit
                total_deficit += qtd_aulas_deficit

                # Cria uma lista de todas as escolas que sofrem com o deficit
                escolas_deficit = aulas_prof['LOTAÇÃO'].unique().tolist()

                if qtd_aulas_deficit > 0:
                    # Guarda em um dicionário as informações do deficit
                    informacoes_deficit = {
                        "cpf_servidor": aulas_prof.iloc[0]['CPF SERVIDOR'],
                        "vinculo": aulas_prof.iloc[0]['VÍNCULO'],
                        "nome_servidor":  aulas_prof.iloc[0]['NOME SERVIDOR'],
                        "qtd_aulas": qtd_aulas_deficit,
                        "escolas": escolas_deficit,
                        "escola_origem": escola,
                        "ch_integral": "8",
                        "outra_escola": flag
                    }

                    # Inclui informações na lista
                    aulas_deficit.append(informacoes_deficit)

            # Percorre a lista de professores
            for prof in prof_atual_outros:
                flag = False
                qtd_aulas_deficit = 0

                # Busca na mdl as aulas desse prof
                aulas_prof = df[(df['VÍNCULO'] == prof) & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA")]
                horas_prof = aulas_prof[aulas_prof['TIPO CH'] == "Hora"]

                # Agrupa pelo colégio
                ch_prof = aulas_prof.groupby('INTEGRAL')['CH SERVIDOR'].sum()

                horas_total = horas_prof['CH SERVIDOR'].sum()
                if horas_total == 20.0:
                    if "Não" in ch_prof.index:
                        qtd_aulas_deficit = ch_prof.get("Não")
                # else:
                #     print("oi")

                # Acumula as aulas deficit
                total_deficit += qtd_aulas_deficit

                # Cria uma lista de todas as escolas que sofrem com o deficit
                escolas_deficit = aulas_prof['LOTAÇÃO'].unique().tolist()

                if qtd_aulas_deficit > 0:
                    # Guarda em um dicionário as informações do deficit
                    informacoes_deficit = {
                        "cpf_servidor": aulas_prof.iloc[0]['CPF SERVIDOR'],
                        "vinculo": aulas_prof.iloc[0]['VÍNCULO'],
                        "nome_servidor":  aulas_prof.iloc[0]['NOME SERVIDOR'],
                        "qtd_aulas": qtd_aulas_deficit,
                        "escolas": escolas_deficit,
                        "escola_origem": escola,
                        "ch_integral": ch_prof.get("Sim"),
                        "outra_escola": flag
                    }

                    # Inclui informações na lista
                    aulas_deficit.append(informacoes_deficit)

            # Guarda as informaçãoes do CEPI
            informacoes_cepi = {
                "lotacao": escola,
                "total_aulas": total_aulas,
                "total_turma": qtd_turmas,
                "total_prof": qtd_prof_total,
                "total_prof_24_aulas": qtd_prof,
                "total_prof_8_aulas": qtd_prof_8,
                "prof_necessarios": prof_necessario,
                "qtd_diminuida": qtd_prof - prof_necessario
            }

            # Acresenta na lista as informações do CEPI
            cepis.append(informacoes_cepi)
            lotacoes_deficit.extend(aulas_deficit)

        # Guarda as informações de cada característica
        informacoes_caracteristica = {
            "caracteristica": caracteristica,
            "cepis": cepis,
            "qtd_escolas": qtd_escolas,
            "total_aulas": total_aulas_caracteristica,
            "turmas": turma_caracteristica,
            "qtd_turmas_eletivas": qtd_turmas_eletivas,
            "qtd_prof_8aulas": prof_caracteristica_8,
            "qtd_aulas_prof_8aulas": total_aulas_8,
            "qtd_prof_24aulas": prof_caracteristica,
            "qtd_aulas_prof_24aulas": total_aulas_24,
            "qtd_prof_32aulas": novo_prof_carcteristica,
            "diferenca": prof_caracteristica - novo_prof_carcteristica,
            "aulas_sem_mdl": deficits_caracteristica,
            "total_aula_eletiva": total_aula_eletiva,
            "total_aula_eletiva_sem_mdl": total_aula_eletiva_sem_mdl
        }

        info_deficit = {
            "caracteristica": caracteristica,
            "total_deficit": total_deficit,
            "servidores": lotacoes_deficit
        }

        caracteristicas_lista.append(informacoes_caracteristica)
        deficits.append(info_deficit)

    df_servidores_resultado = pd.concat(servidores_lista, ignore_index=True)
    df_servidores_resultado.to_excel("servidores_teste.xlsx", index=False)

    # --- Resumo por característica
    df_resumo = pd.DataFrame([
        {
            "caracteristica": c["caracteristica"],
            "qtd_escolas": c["qtd_escolas"],
            "turmas_gerais": c["turmas"],
            "turmas_eletivas": c["qtd_turmas_eletivas"],
            "total_aulas": c["total_aulas"],
            "qtd_prof_8aulas": c["qtd_prof_8aulas"],
            "qtd_aulas_prof_8aulas": c["qtd_aulas_prof_8aulas"],
            "qtd_prof_24aulas": c["qtd_prof_24aulas"],
            "qtd_aulas_prof_24aulas": c["qtd_aulas_prof_24aulas"],
            "qtd_prof_32aulas": c["qtd_prof_32aulas"],
            "diferenca": c["diferenca"],
            "total_aula_sem_mdl": c["aulas_sem_mdl"],
            "total_aula_eletiva": c["total_aula_eletiva"],
            "total_aula_eletiva_sem_mdl": c["total_aula_eletiva_sem_mdl"]
        }
        for c in caracteristicas_lista
    ])

    # --- Detalhamento por CEPI
    df_cepis = pd.DataFrame([
        {
            "caracteristica": c["caracteristica"],
            **cepi
        }
        for c in caracteristicas_lista
        for cepi in c["cepis"]
    ])

    # --- Déficits (resumo por característica)
    df_deficits = pd.DataFrame([
        {
            "caracteristica": d["caracteristica"],
            "total_deficit": d["total_deficit"],
            "qtd_servidores": len(d["servidores"])
        }
        for d in deficits
    ])

    # --- Déficits detalhados (por professor/escola)
    df_deficits_detalhe = pd.DataFrame([
        {
            "caracteristica": d["caracteristica"],
            **deficit
        }
        for d in deficits
        for deficit in d["servidores"]
    ])

    # Exporta para Excel com múltiplas abas
    with pd.ExcelWriter("relatorio_cepi_teste.xlsx") as writer:
        df_resumo.to_excel(writer, sheet_name="Resumo", index=False)
        df_cepis.to_excel(writer, sheet_name="Detalhamento", index=False)
        df_deficits.to_excel(writer, sheet_name="Déficit (Resumo)", index=False)
        df_deficits_detalhe.to_excel(writer, sheet_name="Déficit (Detalhado)", index=False)

def servidores_cepi_7h_24_30(df):
    """
    Busca as escolas CEPI de 7hrs e converte de 24 aulas -> 30 aulas
    """

    # Filtra pela características que nos interessam
    df_filtrados = df[df['CARACTERÍSTICA'].isin(["Tempo Integral - 7h", "Tempo Integral Misto - 7h e parcial"])]

    # Cria uma lista das escolas que aparecem no filtro
    caracteristicas = df_filtrados['CARACTERÍSTICA'].unique().tolist()

    # Cria uma lista vazia
    caracteristicas_lista = []
    deficits = []
    servidores_lista = []

    # Percorre a lista de características
    for caracteristica in caracteristicas:
        # Define algumas variáveis
        cepis = []
        lotacoes_deficit = []
        turma_caracteristica = 0
        prof_caracteristica = 0
        prof_caracteristica_8 = 0
        prof_caracteristica_outros = 0
        novo_prof_carcteristica = 0
        total_deficit = 0
        total_aulas_caracteristica = 0
        total_aulas_24 = 0
        total_aulas_8 = 0
        total_aulas_outros = 0

        # Filtra o df pela característica
        filtrados = df_filtrados[df_filtrados['CARACTERÍSTICA'] == caracteristica].copy()

        # Corrigi as colunas 'CPF SERVIDOR' e 'INTEGRAL' retirando os espaços exessivos
        filtrados['CPF SERVIDOR'] = filtrados['CPF SERVIDOR'].astype(str).str.strip()
        filtrados['INTEGRAL'] = filtrados['INTEGRAL'].astype(str).str.strip()
        filtrados['CÓDIGO DA FUNÇÃO'] = filtrados['CÓDIGO DA FUNÇÃO'].astype(str).str.strip()
        filtrados['SÉRIE'] = filtrados['SÉRIE'].astype(str).str.strip()

        # Pega a qtd de aulas sem mdl
        deficits_caracteristica = filtrados[(filtrados['CPF SERVIDOR'] == "") & ((filtrados['INTEGRAL'] == "Sim") | (filtrados['INTEGRAL'] == "" ))]
        deficits_caracteristica = int(pd.to_numeric(deficits_caracteristica['CH Semanal'], errors='coerce').sum())

        # Soma a qtd de aulas por caracteristica
        total_aulas_caracteristica = filtrados[(filtrados['TIPO CH'] == "Aula") & ((filtrados['INTEGRAL'] == "Sim") | (filtrados['INTEGRAL'] == "" )) & (filtrados['SUBSTITUIÇÃO'] == "Não" ) & (filtrados['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") & (filtrados['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA") & (filtrados['RELATÓRIO'] != "REFORÇO DA APRENDIZAGEM") & ((filtrados['CÓDIGO DA FUNÇÃO'] == "036") | (filtrados['CÓDIGO DA FUNÇÃO'] == ""))]
        total_aulas_caracteristica = int(pd.to_numeric(total_aulas_caracteristica['CH Semanal'], errors='coerce').sum())

        filtro_turma_eletiva = filtrados[filtrados['DISCIPLINA'].str.contains("ELETIVA", case=False, na=False) & ((filtrados['INTEGRAL'] == "Sim") | (filtrados['INTEGRAL'] == "")) & (filtrados['TIPO CH'] == "Aula") & (filtrados['SUBSTITUIÇÃO'] == "Não" )]
        qtd_turmas_eletivas = len(filtro_turma_eletiva['CÓDIGO TURMA'].unique().tolist())
        total_aula_eletiva = int(pd.to_numeric(filtro_turma_eletiva['CH Semanal'], errors='coerce').sum())
        filtro_turma_eletiva_sem_mdl = filtro_turma_eletiva[filtro_turma_eletiva['CPF SERVIDOR'] == ""]
        total_aula_eletiva_sem_mdl = int(pd.to_numeric(filtro_turma_eletiva_sem_mdl['CH Semanal'], errors='coerce').sum())

        # Pega as escolas e coloca em uma lista
        escolas = filtrados['CÓDIGO MEC'].unique().tolist()
        qtd_escolas = len(escolas)

        # Percorre as escolas
        for escola in escolas:
            # Filtra pela escola
            filtro_escola = filtrados[filtrados['CÓDIGO MEC'] == escola]

            # Filtra as turmas
            filtro_turma = filtro_escola[~filtro_escola['DISCIPLINA'].str.contains("ELETIVA", case=False, na=False) & (filtro_escola['INTEGRAL'] == "Não") & (filtro_escola['TIPO CH'] == "Aula") & (filtro_escola['SÉRIE'].notna()) & (filtro_escola['SÉRIE'] != "") & (filtro_escola['SÉRIE'] != "Ativ. Complementar")]

            # Pega a qtd de turmas daquela escola
            qtd_turmas = len(filtro_turma['CÓDIGO TURMA'].unique().tolist())
            turma_caracteristica += qtd_turmas

            # Separa somente os servidores desejados e aulas
            servidores = filtro_escola[((filtro_escola['INTEGRAL'] == "Não") | (filtro_escola['INTEGRAL'] == "" )) & (filtro_escola['TIPO CH'] == "Aula") & (filtro_escola['SUBSTITUIÇÃO'] == "Não") & (filtro_escola['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") & (filtro_escola['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA")]

            # Agrupa os CPFs
            ch_servidores = servidores.groupby('VÍNCULO')['CH SERVIDOR'].sum()

            # Converte em data frame
            df_ch = ch_servidores.reset_index()

            df_servidores = df_ch # Cria uma cópia para fazer uma verificação
            df_servidores['LOTAÇÃO'] = escola
            df_servidores['CARACTERÍSTICA'] = caracteristica
            servidores_lista.append(df_servidores)

            # Guarda o total de servidores por escola
            qtd_prof_total = len(df_ch)

            # Soma o tatal de aulas do colégio
            total_aulas = int(servidores[~servidores['DISCIPLINA'].str.contains("ELETIVA", case=False, na=False)]['CH SERVIDOR'].sum())
            total_aulas += (qtd_turmas * 2) # Para incluir as aulas eletivas

            # Filtra o DF para buscar somente os registros com menos de 8 aulas
            df_ch_outros = df_ch[df_ch['CH SERVIDOR'] < 8.0]

            # Filtra o DF para buscar somente os de 8 aulas
            df_ch_8 = df_ch[df_ch['CH SERVIDOR'] == 8.0]

            # Filtra o DF para buscar somente os de 24 aulas
            df_ch = df_ch[df_ch['CH SERVIDOR'] == 24.0]

            # Soma o tatal de aulas do colégio de acordo com a qtd de aulas
            qtd_aulas = int(df_ch['CH SERVIDOR'].sum())
            total_aulas_24 += qtd_aulas
            qtd_aulas_8 = int(df_ch_8['CH SERVIDOR'].sum())
            total_aulas_8 += qtd_aulas_8
            qtd_aulas_outros = int(df_ch_outros['CH SERVIDOR'].sum())
            total_aulas_outros += qtd_aulas_outros

            # Busca lista de profs e qtd
            prof_atual_outros = df_ch_outros['VÍNCULO'].unique().tolist()
            qtd_prof_outros = len(prof_atual_outros)
            prof_caracteristica_outros += qtd_prof_outros

            # Busca lista de profs e qtd
            prof_atual_8 = df_ch_8['VÍNCULO'].unique().tolist()
            qtd_prof_8 = len(prof_atual_8)
            prof_caracteristica_8 += qtd_prof_8

            # Busca lista de profs e qtd
            prof_atual = df_ch['VÍNCULO'].unique().tolist()
            qtd_prof = len(prof_atual)
            prof_caracteristica += qtd_prof

            # Cálcula a nova quantidade de professores
            prof_necessario = round(qtd_aulas / 30)
            novo_prof_carcteristica += prof_necessario

            # Cria uma lista para armazenar as aulas que ficará com deficit
            aulas_deficit = []

            # Percorre os servidores que possuem 24 aulas buscando os deficits gerados
            for prof in prof_atual:
                flag = False
                qtd_aulas_deficit = 0

                # Busca na mdl as aulas desse prof
                aulas_prof = df[(df['VÍNCULO'] == prof) & (df['TIPO CH'] == "Aula") & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA") & (df['CÓDIGO DA FUNÇÃO'] != "366")]

                # Agrupa pelo colégio
                ch_escolas = aulas_prof.groupby('CÓDIGO MEC')['CH SERVIDOR'].sum()
                ch_escolas = ch_escolas.reset_index()

                # Verifica se é na mesma escola
                if len(ch_escolas) == 1:
                    if ch_escolas.iloc[0]['CH SERVIDOR'] > 24:
                        qtd_aulas_deficit = int(ch_escolas.iloc[0]['CH SERVIDOR']) - 24
                else:
                    # Percorre a lista de
                    for index, row in ch_escolas.iterrows():
                        if not row['CH SERVIDOR'] == 24:
                            # Qtd de aulas que ficaram com deficit por conta da carga horária
                            qtd_aulas_deficit = int(row['CH SERVIDOR'])

                            if not row['CÓDIGO MEC'] == escola:
                                # Flag que define escola diferente de complemento de ch
                                flag = True
                                break

                # Acumula as aulas deficit
                total_deficit += qtd_aulas_deficit

                # Cria uma lista de todas as escolas que sofrem com o deficit
                escolas_deficit = aulas_prof['LOTAÇÃO'].unique().tolist()

                if qtd_aulas_deficit > 0:
                    # Guarda em um dicionário as informações do deficit
                    informacoes_deficit = {
                        "cpf_servidor": aulas_prof.iloc[0]['CPF SERVIDOR'],
                        "vinculo": aulas_prof.iloc[0]['VÍNCULO'],
                        "nome_servidor":  aulas_prof.iloc[0]['NOME SERVIDOR'],
                        "qtd_aulas": qtd_aulas_deficit,
                        "escolas": escolas_deficit,
                        "escola_origem": escola,
                        "ch_integral": "24",
                        "outra_escola": flag
                    }

                    # Inclui informações na lista
                    aulas_deficit.append(informacoes_deficit)

            # Percorre a lista de professores
            for prof in prof_atual_8:
                flag = False
                qtd_aulas_deficit = 0

                # Busca na mdl as aulas desse prof
                aulas_prof = df[(df['VÍNCULO'] == prof) & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA")]
                horas_prof = aulas_prof[aulas_prof['TIPO CH'] == "Hora"]

                # Agrupa pelo colégio
                ch_prof = aulas_prof.groupby('INTEGRAL')['CH SERVIDOR'].sum()

                horas_total = horas_prof['CH SERVIDOR'].sum()
                if horas_total == 20.0:
                    if "Não" in ch_prof.index:
                        qtd_aulas_deficit = ch_prof.get("Não")
                # else:
                #     print("oi")

                # Acumula as aulas deficit
                total_deficit += qtd_aulas_deficit

                # Cria uma lista de todas as escolas que sofrem com o deficit
                escolas_deficit = aulas_prof['LOTAÇÃO'].unique().tolist()

                if qtd_aulas_deficit > 0:
                    # Guarda em um dicionário as informações do deficit
                    informacoes_deficit = {
                        "cpf_servidor": aulas_prof.iloc[0]['CPF SERVIDOR'],
                        "vinculo": aulas_prof.iloc[0]['VÍNCULO'],
                        "nome_servidor":  aulas_prof.iloc[0]['NOME SERVIDOR'],
                        "qtd_aulas": qtd_aulas_deficit,
                        "escolas": escolas_deficit,
                        "escola_origem": escola,
                        "ch_integral": "8",
                        "outra_escola": flag
                    }

                    # Inclui informações na lista
                    aulas_deficit.append(informacoes_deficit)

            # Percorre a lista de professores
            for prof in prof_atual_outros:
                flag = False
                qtd_aulas_deficit = 0

                # Busca na mdl as aulas desse prof
                aulas_prof = df[(df['VÍNCULO'] == prof) & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA")]
                horas_prof = aulas_prof[aulas_prof['TIPO CH'] == "Hora"]

                # Agrupa pelo colégio
                ch_prof = aulas_prof.groupby('INTEGRAL')['CH SERVIDOR'].sum()

                horas_total = horas_prof['CH SERVIDOR'].sum()
                if horas_total == 20.0:
                    if "Não" in ch_prof.index:
                        qtd_aulas_deficit = ch_prof.get("Não")
                # else:
                #     print("oi")

                # Acumula as aulas deficit
                total_deficit += qtd_aulas_deficit

                # Cria uma lista de todas as escolas que sofrem com o deficit
                escolas_deficit = aulas_prof['LOTAÇÃO'].unique().tolist()

                if qtd_aulas_deficit > 0:
                    # Guarda em um dicionário as informações do deficit
                    informacoes_deficit = {
                        "cpf_servidor": aulas_prof.iloc[0]['CPF SERVIDOR'],
                        "vinculo": aulas_prof.iloc[0]['VÍNCULO'],
                        "nome_servidor":  aulas_prof.iloc[0]['NOME SERVIDOR'],
                        "qtd_aulas": qtd_aulas_deficit,
                        "escolas": escolas_deficit,
                        "escola_origem": escola,
                        "ch_integral": ch_prof.get("Sim"),
                        "outra_escola": flag
                    }

                    # Inclui informações na lista
                    aulas_deficit.append(informacoes_deficit)

            # Guarda as informaçãoes do CEPI
            informacoes_cepi = {
                "lotacao": escola,
                "total_aulas": total_aulas,
                "total_turma": qtd_turmas,
                "total_prof": qtd_prof_total,
                "total_prof_24_aulas": qtd_prof,
                "total_prof_8_aulas": qtd_prof_8,
                "prof_necessarios": prof_necessario,
                "qtd_diminuida": qtd_prof - prof_necessario
            }

            # Acresenta na lista as informações do CEPI
            cepis.append(informacoes_cepi)
            lotacoes_deficit.extend(aulas_deficit)

        # Guarda as informações de cada característica
        informacoes_caracteristica = {
            "caracteristica": caracteristica,
            "cepis": cepis,
            "qtd_escolas": qtd_escolas,
            "total_aulas": total_aulas_caracteristica,
            "turmas": turma_caracteristica,
            "qtd_turmas_eletivas": qtd_turmas_eletivas,
            "qtd_prof_8aulas": prof_caracteristica_8,
            "qtd_aulas_prof_8aulas": total_aulas_8,
            "qtd_prof_24aulas": prof_caracteristica,
            "qtd_aulas_prof_24aulas": total_aulas_24,
            "qtd_prof_32aulas": novo_prof_carcteristica,
            "diferenca": prof_caracteristica - novo_prof_carcteristica,
            "aulas_sem_mdl": deficits_caracteristica,
            "total_aula_eletiva": total_aula_eletiva,
            "total_aula_eletiva_sem_mdl": total_aula_eletiva_sem_mdl
        }

        info_deficit = {
            "caracteristica": caracteristica,
            "total_deficit": total_deficit,
            "servidores": lotacoes_deficit
        }

        caracteristicas_lista.append(informacoes_caracteristica)
        deficits.append(info_deficit)

    df_servidores_resultado = pd.concat(servidores_lista, ignore_index=True)
    df_servidores_resultado.to_excel("servidores_teste.xlsx", index=False)

    # --- Resumo por característica
    df_resumo = pd.DataFrame([
        {
            "caracteristica": c["caracteristica"],
            "qtd_escolas": c["qtd_escolas"],
            "turmas_gerais": c["turmas"],
            "turmas_eletivas": c["qtd_turmas_eletivas"],
            "total_aulas": c["total_aulas"],
            "qtd_prof_8aulas": c["qtd_prof_8aulas"],
            "qtd_aulas_prof_8aulas": c["qtd_aulas_prof_8aulas"],
            "qtd_prof_24aulas": c["qtd_prof_24aulas"],
            "qtd_aulas_prof_24aulas": c["qtd_aulas_prof_24aulas"],
            "qtd_prof_32aulas": c["qtd_prof_32aulas"],
            "diferenca": c["diferenca"],
            "total_aula_sem_mdl": c["aulas_sem_mdl"],
            "total_aula_eletiva": c["total_aula_eletiva"],
            "total_aula_eletiva_sem_mdl": c["total_aula_eletiva_sem_mdl"]
        }
        for c in caracteristicas_lista
    ])

    # --- Detalhamento por CEPI
    df_cepis = pd.DataFrame([
        {
            "caracteristica": c["caracteristica"],
            **cepi
        }
        for c in caracteristicas_lista
        for cepi in c["cepis"]
    ])

    # --- Déficits (resumo por característica)
    df_deficits = pd.DataFrame([
        {
            "caracteristica": d["caracteristica"],
            "total_deficit": d["total_deficit"],
            "qtd_servidores": len(d["servidores"])
        }
        for d in deficits
    ])

    # --- Déficits detalhados (por professor/escola)
    df_deficits_detalhe = pd.DataFrame([
        {
            "caracteristica": d["caracteristica"],
            **deficit
        }
        for d in deficits
        for deficit in d["servidores"]
    ])

    # Exporta para Excel com múltiplas abas
    with pd.ExcelWriter("relatorio_cepi_teste.xlsx") as writer:
        df_resumo.to_excel(writer, sheet_name="Resumo", index=False)
        df_cepis.to_excel(writer, sheet_name="Detalhamento", index=False)
        df_deficits.to_excel(writer, sheet_name="Déficit (Resumo)", index=False)
        df_deficits_detalhe.to_excel(writer, sheet_name="Déficit (Detalhado)", index=False)

def servidores_24_com_complementacao(df):
    """
    Busca as escolas CEPI de 7hrs e converte de 24 aulas -> 32 aulas
    """
    # Define o fator de multiplicação
    multiplicador = 24/32

    # Define as funções de professor
    funcoes_prof = ("Regência de 1ª Fase", "Regência de 2ª Fase e Ensino Médio", "Regência de 1ª e 2ª Fase")

    # Filtra pela características que nos interessam
    df_filtrados = df[df['CARACTERÍSTICA'].isin(["Tempo Integral - 7h", "Tempo Integral Misto - 7h e parcial"])]

    # Cria uma lista das escolas que aparecem no filtro
    caracteristicas = df_filtrados['CARACTERÍSTICA'].unique().tolist()

     # Cria uma lista para armazenar as aulas que ficará com deficit
    servidores_complementacao = []

    # Percorre a lista de características
    for caracteristica in caracteristicas:
        # Define algumas variáveis
        cepis = []
        escolas_deficit = []
        turma_caracteristica = 0
        prof_caracteristica = 0
        novo_prof_carcteristica = 0
        total_deficit = 0

        # Filtra o df pela característica
        filtrados = df_filtrados[df_filtrados['CARACTERÍSTICA'] == caracteristica]

        # Pega as escolas e coloca em uma lista
        escolas = filtrados['LOTAÇÃO'].unique().tolist()

        # Percorre as escolas
        for escola in escolas:
            # Filtra pela escola
            filtro_escola = filtrados[filtrados['LOTAÇÃO'] == escola]

            # Pega a qtd de turmas daquela escola
            qtd_turmas = len(filtro_escola['CÓDIGO TURMA'].unique().tolist())
            turma_caracteristica += qtd_turmas

            # Separa somente os servidores desejados e aulas
            servidores = filtro_escola[(filtro_escola['INTEGRAL'] == "Sim") & (filtro_escola['TIPO CH'] == "Aula")]

            # Agrupa os CPFs
            ch_servidores = servidores.groupby('CPF SERVIDOR')['CH SERVIDOR'].sum()

            # Converte em data frame
            df_ch = ch_servidores.reset_index()

            # Guarda o total de servidores por escola
            qtd_prof_total = len(df_ch)

            # Filtra o DF para buscar somente os de 24 aulas
            df_ch = df_ch[df_ch['CH SERVIDOR'] == 24.0]

            # Soma o tatal de aulas do colégio
            qtd_aulas = int(df_ch['CH SERVIDOR'].sum())

            # Busca lista de profs e qtd
            prof_atual = df_ch['CPF SERVIDOR'].unique().tolist()
            qtd_prof = len(prof_atual)
            prof_caracteristica += qtd_prof

            # Cálcula a nova quantidade de professores
            prof_necessario = round(qtd_aulas / 30)
            novo_prof_carcteristica += prof_necessario

            for prof in prof_atual:
                flag = False

                # Busca na mdl as aulas desse prof
                aulas_prof = df[(df['CPF SERVIDOR'] == prof) & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE REGÊNCIA") & (df['RELATÓRIO'] != "GRATIFICAÇÃO DE COORDENAÇÃO PEDAGÓGICA") & (df['TIPO CH'] == "Aula")]

                # Qtd de aulas que ficaram com deficit por conta da carga horária
                qtd_aulas_deficit = int(aulas_prof['CH SERVIDOR'].sum())
                total_deficit += qtd_aulas_deficit

                # Cria uma lista de todas as escolas que sofrem com o deficit
                escolas_deficit = aulas_prof['LOTAÇÃO'].unique().tolist()
                if len(escolas_deficit) > 1:
                    flag = True

                if qtd_aulas_deficit:
                    # Guarda em um dicionário as informações do deficit
                    informacoes_deficit = {
                        "cpf_servidor": aulas_prof.iloc[0]['CPF SERVIDOR'],
                        "nome_servidor":  aulas_prof.iloc[0]['NOME SERVIDOR'],
                        "qtd_aulas": qtd_aulas_deficit,
                        "escolas_deficit": escolas_deficit,
                        "escola_origem": escola,
                        "mais_de_uma_escola": flag
                    }

                    # Inclui informações na lista
                    servidores_complementacao.append(informacoes_deficit)

                else:
                    aulas_prof = df[(df['CPF SERVIDOR'] == prof)]

            # --- Resumo por característica
            df_servidores_complementacao = pd.DataFrame([
                {
                    "CPF_SERVIDOR": c["cpf_servidor"],
                    "NOME_SERVIDOR": c["nome_servidor"],
                    "QTD_AULAS": c["qtd_aulas"],
                    "ESCOLAS": c["escolas_deficit"],
                    "ESCOLA_ORIGEM": c["escola_origem"],
                    "MAIS_DE_UMA_ESCOLA": c["mais_de_uma_escola"]
                }
                for c in servidores_complementacao
            ])

            # Exporta para Excel com múltiplas abas
            with pd.ExcelWriter("relatorio_servidores_complementacao.xlsx") as writer:
                df_servidores_complementacao.to_excel(writer, sheet_name="Resumo", index=False)

def deficit_cepis(df):
    # Filtra pela características que nos interessam
    df_filtrados = df[df['CARACTERÍSTICA'].isin(["Tempo Integral - 7h", "Tempo Integral Misto - 7h e parcial"])]

    # Cria uma lista das escolas que aparecem no filtro
    caracteristicas = df_filtrados['CARACTERÍSTICA'].unique().tolist()

if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():
        # Pega a data do dia
        hoje = datetime.date.today()

        # Busca as aulas que estão em deficit
        # df = pd.read_excel(fr"Z:\SUPGDP\ASSESSORIA SUPGDP\C H Matriz x Moduladas - Analitico\{hoje.strftime('%Y')}\{hoje.strftime('%m')}\C H Matriz x Moduladas - Analitico {hoje.strftime('%d-%m-%Y')}.xlsx")
        df = pd.read_excel(fr"Z:\SUPGDP\ASSESSORIA SUPGDP\C H Matriz x Moduladas - Analitico\2025\10\C H Matriz x Moduladas - Analitico 17-10-2025.xlsx")

        # servidores_24_com_complementacao(df)
        # servidores_cepi_7h_24_32(df) # 24/32
        # servidores_cepi_7h_24_30(df) # 24/30

        reajuste_todas_caracteristicas(df) # 32 / 30
        # reajuste_integrais(df)
        # # Informções das contratações necessárias
        # contratacoes_necessarias_preenchido = servidores_contratar_preenchido()

        # # Busca a qtd de servidores que será necessário contratar com aulas vagas
        # qtd_contratar_vago_novo, qtd_contratar_vago_atual = servidores_contratar_vago(df)