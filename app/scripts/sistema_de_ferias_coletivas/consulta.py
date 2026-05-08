# # =================================================================================================================================================================
# # Imports
# # =================================================================================================================================================================

# Imports padrões
from datetime import datetime
from dateutil.relativedelta import relativedelta
import traceback
import logging
import sys
import os

# Imports de terceiros
from sqlalchemy import or_, func, and_
from sqlalchemy.orm import aliased
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.config import db
from app.config.config import create_context
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Municipio import Municipio
from app.models.base.Servidor import Servidor
from app.models.sistema_de_ferias_coletivas.VinculosFeriasColetivas import VinculosFeriasColetivas
from app.models.sistema_de_ferias_coletivas.AnalisesFeriasColetivas import AnalisesFeriasColetivas
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Cargo import Cargo
from app.models.base.Funcao import Funcao

def consulta_ferias_coletivas_andamento_unidade():

    status = "PENDENTE CRE"

    consulta = VinculosFeriasColetivas.query\
    .join(Vinculo, Vinculo.id == VinculosFeriasColetivas.vinculo_id)\
    .join(Servidor, Servidor.id == Vinculo.servidor_id)\
    .outerjoin(Modulacao, Modulacao.vinculo_id == VinculosFeriasColetivas.vinculo_id)\
    .join(Unidade, Unidade.id == Modulacao.unidade_id)\
    .join(CoordenacaoRegional, CoordenacaoRegional.id == Unidade.coordenacao_regional_id)\
    .with_entities(
        CoordenacaoRegional.nome.label("regional"),
        Unidade.nome_analitico,
        Servidor.nome.label("nome"),
        Servidor.cpf.label("cpf")
    )\
    .filter(VinculosFeriasColetivas.status == status)\
    .group_by(CoordenacaoRegional.nome, Unidade.nome_analitico, Servidor.nome, Servidor.cpf)\
    .all()
    
    print("---------------------------------------------------------------------------------------------------------")
    print(status)
    
    # Convertendo para DataFrame
    df = pd.DataFrame(consulta, columns=["Regional", "Unidade", "Servidor", "CPF"])

    # Exportando para Excel
    caminho_arquivo = r"C:\Users\06343161171\Desktop\ferias_coletivas_andamento.xlsx"
    df.to_excel(caminho_arquivo, index=False)

    print(f"Planilha salva em: {caminho_arquivo}")

def consulta_ferias_coletivas():

    status = "PENDENTE CRE"

    consulta = VinculosFeriasColetivas.query\
    .join(Vinculo, Vinculo.id == VinculosFeriasColetivas.vinculo_id)\
    .join(Servidor, Servidor.id == Vinculo.servidor_id)\
    .outerjoin(Modulacao, Modulacao.vinculo_id == VinculosFeriasColetivas.vinculo_id)\
    .join(Unidade, Unidade.id == Modulacao.unidade_id)\
    .join(CoordenacaoRegional, CoordenacaoRegional.id == Unidade.coordenacao_regional_id)\
    .with_entities(
        CoordenacaoRegional.nome.label("regional"),
        Unidade.nome_analitico,
        Servidor.nome.label("nome"),
        Servidor.cpf.label("cpf")
    )\
    .filter(VinculosFeriasColetivas.status == status)\
    .group_by(CoordenacaoRegional.nome, Unidade.nome_analitico, Servidor.nome, Servidor.cpf)\
    .all()
    
    print("---------------------------------------------------------------------------------------------------------")
    print(status)
    
    # Convertendo para DataFrame
    df = pd.DataFrame(consulta, columns=["Regional", "Unidade", "Servidor", "CPF"])

    # Exportando para Excel
    caminho_arquivo = r"C:\Users\06343161171\Desktop\ferias_coletivas_andamento.xlsx"
    df.to_excel(caminho_arquivo, index=False)

    print(f"Planilha salva em: {caminho_arquivo}")

def consulta_ferias_coletivas_andamento_geral():
    status = "ANALISADO"

    consulta = VinculosFeriasColetivas.query\
    .join(Modulacao, Modulacao.vinculo_id == VinculosFeriasColetivas.vinculo_id)\
    .join(Unidade, Unidade.id == Modulacao.unidade_id)\
    .join(CoordenacaoRegional, CoordenacaoRegional.id == Unidade.coordenacao_regional_id)\
    .with_entities(CoordenacaoRegional.nome, func.count(VinculosFeriasColetivas.vinculo_id).label("qtd"))\
    .filter(VinculosFeriasColetivas.status == status)\
    .group_by(CoordenacaoRegional.nome)\
    .order_by(CoordenacaoRegional.nome.asc())\
    .all()

    print(status)
    
    for cre in consulta:
        
        print(f"{cre.nome} - {cre.qtd}")

    status = "PENDENTE CRE"

    consulta = VinculosFeriasColetivas.query\
    .join(Modulacao, Modulacao.vinculo_id == VinculosFeriasColetivas.vinculo_id)\
    .join(Unidade, Unidade.id == Modulacao.unidade_id)\
    .join(CoordenacaoRegional, CoordenacaoRegional.id == Unidade.coordenacao_regional_id)\
    .with_entities(CoordenacaoRegional.nome, func.count(VinculosFeriasColetivas.vinculo_id).label("qtd"))\
    .filter(VinculosFeriasColetivas.status == status)\
    .group_by(CoordenacaoRegional.nome)\
    .order_by(CoordenacaoRegional.nome.asc())\
    .all()
    
    print("---------------------------------------------------------------------------------------------------------")
    print(status)
    
    for cre in consulta:
        
        print(f"{cre.nome} - {cre.qtd}")

def consulta_ferias_coletivas_andamento_unidade():

    status = "PENDENTE CRE"

    consulta = VinculosFeriasColetivas.query\
    .join(Vinculo, Vinculo.id == VinculosFeriasColetivas.vinculo_id)\
    .join(Servidor, Servidor.id == Vinculo.servidor_id)\
    .with_entities(
        Servidor.nome.label("nome"),
        Servidor.cpf.label("cpf"),
        Vinculo.vinculo.label("vinculo")
    )\
    .filter(VinculosFeriasColetivas.status == status)\
    .group_by(CoordenacaoRegional.nome, Unidade.nome_analitico, Servidor.nome, Servidor.cpf)\
    .all()
    
    print("---------------------------------------------------------------------------------------------------------")
    print(status)
    
    # Convertendo para DataFrame
    df = pd.DataFrame(consulta, columns=["Regional", "Unidade", "Servidor", "CPF"])

    # Exportando para Excel
    caminho_arquivo = r"C:\Users\06343161171\Desktop\ferias_coletivas_andamento.xlsx"
    df.to_excel(caminho_arquivo, index=False)

    print(f"Planilha salva em: {caminho_arquivo}")

def arquivo_final_txt(folha_ref, ano):
    """
    Consulta usada para exportar para um arquivo txt o resultado da análise das férias coletivas de acordo com o ano de ref
    """

    vinculos = VinculosFeriasColetivas.query\
        .join(Vinculo, Vinculo.id == VinculosFeriasColetivas.vinculo_id)\
        .filter(
            VinculosFeriasColetivas.status == "ANALISADO",
            VinculosFeriasColetivas.analise_final == 1,
            VinculosFeriasColetivas.ano == ano
        ).all()
    
    cont = 1

    with open(r"C:\Users\06343161171\Desktop\seduc_ferias_coletivas_2025.txt", 'w', encoding='utf-8') as f:
        for vinculo in vinculos:
            if cont == 1:
                linha = f"{cont};000000006;{folha_ref};{datetime.now().date().strftime('%d/%m/%Y')}\n"
            else:
                linha  = f"2;{vinculo.vinculo.vinculo:08d};S\n"
            
            f.write(linha)
            cont += 1
        
        linha = f"9;{cont:09}"
        f.write(linha)

def contratos_ferias_coletivas():
    """
    Consulta usada para verificar quem são os contratos de férias coletivas que não possui periodo aquisitivo
    """
    # Funções aptas para férias coletivas
    funcoes_aptas = [
            4, 10, 31, 32, 35, 36, 38, 43, 44, 47, 48, 49, 53, 56, 57, 60, 63, 64, 66, 67, 83, 84, 87, 98, 99, 100,
            104, 105, 106, 109, 113, 130, 131, 132, 140, 147, 148, 149, 151, 152, 153, 154, 157, 174, 305, 307,
            310, 311, 312, 314, 315, 316, 317, 318, 319, 320, 321, 323, 324, 332, 336, 337, 338, 339, 340, 341,
            342, 343, 346, 347, 348, 350, 351, 353, 356, 366, 367, 396, 397, 398, 401, 422, 425, 431, 439, 441,
            443, 461, 464, 465, 466, 468, 507, 512, 516, 518, 519, 523, 526, 527, 529, 532, 535, 540, 541, 542,
            548, 549, 550, 551, 552, 553, 554, 562, 564, 565, 566, 577, 584, 585, 588, 589, 602, 604, 609, 610,
            611, 612, 614, 617, 619, 620, 621, 623, 626, 628, 631, 658, 662, 664, 666, 677, 686, 688, 689, 692,
            693, 694, 700, 703, 704, 705, 706, 708, 709, 711, 714, 716, 717, 720, 722, 726, 729, 730, 747, 687,
            190, 173, 181, 357, 738, 172, 739, 747
        ]

    # Data limite para periodo aquisitivo incompleto
    date = datetime(2024, 7, 2)
    
    # Busca os vinculos de contratos que não possuem periodo aquisitivo completo
    vinculos = Vinculo.query\
        .outerjoin(Modulacao, Modulacao.vinculo_id == Vinculo.id)\
        .join(Unidade, Unidade.id == Vinculo.unidade_id)\
        .join(Servidor, Servidor.id == Vinculo.servidor_id)\
        .filter(
            Vinculo.situacao_vinculo == "Contratado Temporário",
            Vinculo.data_inicio >= date,
            or_(Vinculo.data_fim.is_(None), Vinculo.data_fim >= datetime.now().date())
        ).all()
    
    relatorio = []

    # Percorre os vinculos encontrados
    for vinculo in vinculos:
        # Inicia a variavel para verificar se a função é apta
        funcao_apta = "Não tem direito"

        # Verifica se o vinculo possui modulação ativa
        if vinculo.modulacoes_ativas:
            # Percorre as modulações ativas do vinculo
            for mdl in vinculo.modulacoes_ativas:
                # Verifica se o vinculo possui função apta para férias coletivas
                if mdl.funcao_id in funcoes_aptas:
                    funcao_apta = "Tem direito"
        else:
            funcao_apta = "Não tem mdl"
        
        relatorio.append(
            {
                "Vinculo": vinculo.vinculo,
                "Nome": vinculo.servidor.nome,
                "CPF": vinculo.servidor.cpf,
                "Lotação": vinculo.unidade.nome_analitico,
                "data_inicio": vinculo.data_inicio.strftime('%d/%m/%Y'),
                "Obs": funcao_apta
            }
        )

    df = pd.DataFrame(relatorio)
    df.to_excel(r"C:\Users\06343161171\Desktop\contratos_feriascoletivas_sem_aquisitivo.xlsx", index=False)

    print("Reltório gerado com sucesso!")


def exportar_tabela_ferias_coletivas():
    """
    Exporta a tabela de férias coletivas para um arquivo Excel.
    """

    vinculos = VinculosFeriasColetivas.query\
        .join(Vinculo, Vinculo.id == VinculosFeriasColetivas.vinculo_id)\
        .join(Servidor, Servidor.id == Vinculo.servidor_id)\
        .join(Unidade, Unidade.id == Vinculo.unidade_id)\
        .with_entities(
            Vinculo.vinculo,
            Servidor.nome.label("nome"),
            Servidor.cpf.label("cpf"),
            Vinculo.data_inicio.label("data_inicio"),
            Vinculo.data_fim.label("data_fim"),
            Unidade.nome_analitico.label("lotação"),
            VinculosFeriasColetivas.analise_final.label("analise_final")
        ).all()
    
    # Cria um DataFrame a partir dos dados consultados
    df = pd.DataFrame(vinculos, columns=["Vinculo", "Nome", "CPF", "Data Inicio", "Data Fim", "Lotação", "Análise Final"])

    # Exporta o DataFrame para um arquivo Excel
    df.to_excel(r"C:\Users\06343161171\Desktop\vinculos_ferias_coletivas.xlsx", index=False)

    # Imprime uma mensagem de sucesso
    print("Tabela de férias coletivas exportada com sucesso para vinculos_ferias_coletivas.xlsx")

def servidores_ferias_com_afastamentos():
    """
    Consulta usada para verificar os servidores que estão com ferias coletivas e com afastamentos
    """

    # Licenças que não interferem nas férias coletivas
    licencas_aprimoramento = [
        "Licença para Aprimoramento Profissional e Participação em Curso de Pós-Graduação - Lei 13.909",
        "Licença para Aprimoramento Profissional - Lei 13.909 - Decisão Judicial",
    ]

    # Aliases para a tabela OCORRENCIAS
    ocorrencia1 = aliased(Ocorrencia)
    ocorrencia2 = aliased(Ocorrencia)

    # Consulta
    query = (
        db.session.query(
            Servidor.cpf.label("CPF"),
            Vinculo.vinculo.label("Vinculo"),
            Vinculo.situacao_vinculo.label("Tipo"),
            Unidade.nome_analitico.label("Lotação"),
            CoordenacaoRegional.nome.label("CRE"),
            ocorrencia1.identificador.label("Id Férias"),
            ocorrencia1.data_de_inicio.label("Inicio Férias"),
            ocorrencia1.data_de_termino.label("Fim Férias"),
            ocorrencia2.identificador.label("Id Afastamento"),
            ocorrencia2.data_de_inicio.label("Inicio Afastamento"),
            ocorrencia2.data_de_termino.label("Fim Afastamento"),
        )
        .join(Vinculo, Vinculo.id == ocorrencia1.vinculo_id)
        .join(Servidor, Servidor.id == Vinculo.servidor_id)
        .join(Unidade, Unidade.id == Vinculo.unidade_id)
        .join(CoordenacaoRegional, CoordenacaoRegional.id == Unidade.coordenacao_regional_id)
        .join(ocorrencia2, ocorrencia1.vinculo_id == ocorrencia2.vinculo_id)
        .filter(
            ocorrencia1.tipo_de_ocorrencia.like("Férias%"),
            ocorrencia1.tipo_de_ocorrencia.not_like("%Indenizadas%"),
            ocorrencia1.identificador != ocorrencia2.identificador,
            ocorrencia1.data_de_inicio <= ocorrencia2.data_de_termino,
            ocorrencia1.data_de_termino >= ocorrencia2.data_de_inicio,
            ocorrencia1.data_de_invalidacao == None,
            ocorrencia2.data_de_invalidacao == None,
            ocorrencia2.grupo_de_ocorrencia == "Afastamento",
            ocorrencia1.data_de_termino >= datetime.now().date(),
            ocorrencia2.tipo_de_ocorrencia.not_in(licencas_aprimoramento)
        )
    )

    df = pd.read_sql(query.statement, con=db.engine, dtype="str")

    df.to_excel(r"C:\Users\06343161171\Desktop\FériasParaProrrogar.xlsx", index=False)


if __name__ == "__main__":

    # Cria o contexto do app
    app = create_context()

    with app.app_context():
        
        servidores_ferias_com_afastamentos()