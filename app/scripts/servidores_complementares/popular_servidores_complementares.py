import os
import pandas as pd
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))
from app.config.config import create_context
from app.config.db import db
from app.models.base.Vinculo import Vinculo
from app.models.servidores_complementares.servidores_complementares import ServidorComplementar

# FALSE: SÓ MOSTRA O QUE SERIA CADASTRADO | TRUE: GRAVA NO BANCO
GRAVAR = False


def tratar_texto(valor):
    """
    Função que remove os espaços do texto
    e troca célula vazia por None
    """
    if pd.isna(valor) or not str(valor).strip():
        return None

    return str(valor).strip()


def cadastrar_servidor(dados_servidor):
    """
    Função que cadastra somente o servidor que não tem
    o vinculo na tabela Vinculo e que ainda não foi cadastrado
    """
    try:
        # COMPLETA O CPF COM OS ZEROS À ESQUERDA E FORMATA: XXX.XXX.XXX-XX
        cpf = str(dados_servidor["cpf"]).replace(".", "").replace("-", "").strip().zfill(11)
        cpf = f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"

        vinculo = None if pd.isna(dados_servidor["vinculo"]) else int(dados_servidor["vinculo"])

        # SEM O NÚMERO DO VÍNCULO NÃO DÁ PARA COMPARAR COM A TABELA VINCULO
        if vinculo is None:
            return "SEM VINCULO"

        # SE O VÍNCULO JÁ ESTÁ NA TABELA VINCULO, NÃO CADASTRA
        vinculo_banco = Vinculo.query.filter(Vinculo.vinculo == vinculo).first()

        if vinculo_banco:
            return "JA TEM VINCULO"

        # VERIFICA SE O SERVIDOR JÁ ESTÁ CADASTRADO EM SERVIDORES COMPLEMENTARES
        servidor = ServidorComplementar.query.filter(
            ServidorComplementar.cpf == cpf,
            ServidorComplementar.vinculo == vinculo
        ).first()

        if servidor:
            return "JA EXISTE"

        # CASO O SERVIDOR NÃO EXISTA, MONTA O CADASTRO
        novo_servidor = ServidorComplementar(
            cpf = cpf,
            nome = tratar_texto(dados_servidor["nome"]),
            vinculo = vinculo,
            situacao_funcional = tratar_texto(dados_servidor["situacao_funcional"]),
            orgao_origem = tratar_texto(dados_servidor["orgao_origem"]),
            orgao_lotacao = tratar_texto(dados_servidor["orgao_lotacao"]),
            cargo = tratar_texto(dados_servidor["cargo"]),
            data_inicio_exercicio = (
                None
                if pd.isna(dados_servidor["data_inicio_exercicio"])
                else pd.to_datetime(dados_servidor["data_inicio_exercicio"]).date()
            ),
        )

        if not GRAVAR:
            return "SIMULADO"

        # ADICIONA O NOVO SERVIDOR E SALVA NO BANCO
        db.session.add(novo_servidor)
        db.session.commit()

        return "CADASTRADO"
    except Exception as e:
        db.session.rollback()
        print(f"Erro ao cadastrar Servidor Complementar: {e}")
        return "ERRO"


app = create_context()
with app.app_context():

    # CAMINHO DO ARQUIVO EXCEL
    excel_servidores = r"C:\Users\70382902157\Desktop\POPULAR TABELA DADOS CESSAO\SERVIDORES COMPLEMENTARES\SGDP_SERVIDORES_COMPLEMENTARES.xlsx"

    # LER O EXCEL (CPF COMO TEXTO PARA NÃO PERDER OS ZEROS À ESQUERDA)
    df_servidores = pd.read_excel(excel_servidores, dtype={"cpf": str})

    totais = {"CADASTRADO": 0, "SIMULADO": 0, "JA TEM VINCULO": 0, "JA EXISTE": 0, "SEM VINCULO": 0, "ERRO": 0}

    # PERCORRE CADA SERVIDOR DA PLANILHA
    for index, row in df_servidores.iterrows():

        resultado = cadastrar_servidor(row)
        totais[resultado] += 1

        print(f"{row['nome']} - vínculo {row['vinculo']}: {resultado}")

    # RESUMO
    print(f"\nTotal na planilha: {len(df_servidores)}")
    for resultado, total in totais.items():
        print(f"{resultado}: {total}")

    if not GRAVAR:
        print("Nada foi gravado. Para gravar, mude GRAVAR para True.")
