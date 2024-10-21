import logging
import pandas as pd

from app.config.db import db

from app.services.sistema_banco_de_dados.preprocessing.preprocessar_analitico import relative_path_servidores as path_servidores_analitico
from app.services.sistema_banco_de_dados.preprocessing.preprocessar_folha import relative_path_servidores as path_servidores_folha

from app.models.Servidor import Servidor
from app.models.Endereco import Endereco
from app.models.Contato import Contato

from app.utils.pandas_utils import return_updates, update_to_html

def _obter_dados_banco():
    """Obtém as funções do banco de dados."""
    query = """
        SELECT
            SGDP_SERVIDORES.cpf,
            SGDP_SERVIDORES.nome,
            SGDP_SERVIDORES.data_nascimento,
            SGDP_SERVIDORES.sexo,
            SGDP_SERVIDORES.rg,
            SGDP_SERVIDORES.escolaridade,
            SGDP_SERVIDORES.nome_mae,
            (SELECT SGDP_CONTATOS.contato FROM SGDP_CONTATOS WHERE SGDP_CONTATOS.servidor_id = SGDP_SERVIDORES.id AND tipo_contato = 'E-mail primário') AS email,
            (SELECT SGDP_CONTATOS.contato FROM SGDP_CONTATOS WHERE SGDP_CONTATOS.servidor_id = SGDP_SERVIDORES.id AND tipo_contato = 'E-mail secundário') AS email_2,
            (SELECT SGDP_CONTATOS.contato FROM SGDP_CONTATOS WHERE SGDP_CONTATOS.servidor_id = SGDP_SERVIDORES.id AND tipo_contato = 'Telefone primário') AS telefone,
            (SELECT SGDP_CONTATOS.contato FROM SGDP_CONTATOS WHERE SGDP_CONTATOS.servidor_id = SGDP_SERVIDORES.id AND tipo_contato = 'Telefone secundário') AS telefone_2,
            SGDP_ENDERECOS.tipo_logradouro,
            SGDP_ENDERECOS.nome_logradouro,
            SGDP_ENDERECOS.informacao_complementar,
            SGDP_ENDERECOS.numero_imovel,
            SGDP_ENDERECOS.quadra,
            SGDP_ENDERECOS.lote,
            SGDP_ENDERECOS.bairro,
            SGDP_ENDERECOS.municipio,
            SGDP_ENDERECOS.uf,
            SGDP_ENDERECOS.cep
        FROM 
            SGDP_SERVIDORES
        LEFT JOIN
            SGDP_ENDERECOS ON SGDP_SERVIDORES.id = SGDP_ENDERECOS.servidor_id;
        """
    return pd.read_sql(query, con=db.engine, dtype="str")


def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    
    # Carregando os DataFrames
    df_folha = pd.read_csv(path_servidores_folha, dtype="str")
    df_analitico = pd.read_csv(path_servidores_analitico, dtype="str")

    # Verificando os servidores modulados que não estão na folha
    apenas_no_analitico = df_analitico[df_analitico['cpf'].isin(set(df_analitico['cpf']) - set(df_folha['cpf']))]

    # Concatenando os DataFrames
    df_folha = pd.concat([df_folha, apenas_no_analitico], ignore_index=True)

    # Retornando o DataFrame
    return df_folha

def _calcular_diferencas(df_banco, df_folha):
    """Calcula as diferenças entre os DataFrames."""

    # Retorna as diferenças entre os DataFrames
    diff = return_updates(df_banco, df_folha, "cpf", ["nome", "data_nascimento", "sexo", "rg", "escolaridade", "nome_mae", "email", "email_2", "telefone", "telefone_2", "tipo_logradouro", "nome_logradouro", "informacao_complementar", "numero_imovel", "quadra", "lote", "bairro", "municipio", "uf", "cep"], ("_banco", "_folha"))

    # Substitui os valores nulos por None
    diff = diff.replace({pd.NA: None, '': None, "-": None})

    # Renomeia a coluna _merge para merge
    diff = diff.rename(columns={"_merge": "merge"})

    # Retorna as diferenças
    return diff


def _atualizar_funcoes(diff):
    """Atualiza as funções no banco de dados de acordo com as diferenças."""

    # Itera sobre as diferenças
    for row in diff.itertuples(index=False):

        # Verifica se a função ainda não existe no banco de dados
        if row.merge == "right_only":
            servidor = Servidor(
                cpf=row.cpf,
                nome=row.nome,
                data_nascimento=row.data_nascimento,
                sexo=row.sexo,
                rg=row.rg,
                escolaridade=row.escolaridade,
                nome_mae=row.nome_mae
            )
            endereco = Endereco(
                tipo_logradouro=row.tipo_logradouro,
                logradouro=row.logradouro,
                informacao_complementar=row.informacao_complementar,
                numero_imovel=row.numero_imovel,
                quadra=row.quadra,
                lote=row.lote,
                bairro=row.bairro,
                municipio=row.municipio,
                uf=row.uf,
                cep=row.cep
            )
            email = Contato(
                contato=row.email,
                tipo_contato="E-mail primário"
            )
            email_2 = Contato(
                contato=row.email_2,
                tipo_contato="E-mail secundário"
            )
            telefone = Contato(
                contato=row.telefone,
                tipo_contato="Telefone primário"
            )
            telefone_2 = Contato(
                contato=row.telefone_2,
                tipo_contato="Telefone secundário"
            )
            servidor.enderecos.append(endereco)
            servidor.contatos.append(email)
            servidor.contatos.append(email_2)
            servidor.contatos.append(telefone)
            servidor.contatos.append(telefone_2)
            db.session.add(servidor)

        # Verifica se a função já existe no banco de dados, mas foi modificada
        elif row.merge == "both" and row.data_nascimento is not None:
            servidor = Servidor.query.filter_by(cpf=row.cpf).first()
            servidor.nome = row.nome
            servidor.data_nascimento = row.data_nascimento
            servidor.sexo = row.sexo
            servidor.rg = row.rg
            servidor.escolaridade = row.escolaridade
            servidor.nome_mae = row.nome_mae
            servidor.enderecos[0].tipo_logradouro = row.tipo_logradouro
            servidor.enderecos[0].logradouro = row.logradouro
            servidor.enderecos[0].informacao_complementar = row.informacao_complementar
            servidor.enderecos[0].numero_imovel = row.numero_imovel
            servidor.enderecos[0].quadra = row.quadra
            servidor.enderecos[0].lote = row.lote
            servidor.enderecos[0].bairro = row.bairro
            servidor.enderecos[0].municipio = row.municipio
            servidor.enderecos[0].uf = row.uf
            servidor.enderecos[0].cep = row.cep
            servidor.contatos[0].contato = row.email
            servidor.contatos[1].contato = row.email_2
            servidor.contatos[2].contato = row.telefone
            servidor.contatos[3].contato = row.telefone_2

    # Envia as alterações para o banco de dados
    db.session.commit()


def atualizar_servidores():
    """
    Função para obter as funções do banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Obtendo as funções do banco de dados.")
    df_banco = _obter_dados_banco()

    logging.info("Obtendo as funções extraídas da modulação.")
    df_folha = _obter_dados_datasource()

    logging.info("Calculando as diferenças.")
    diff = _calcular_diferencas(df_banco, df_folha)

    logging.info("Corrigindo as inconsistências.")
    _atualizar_funcoes(diff)

    logging.info("Atualização das funções finalizada.")
    return {"html": update_to_html(diff, "cpf", ("_banco", "_folha"), ["cpf", "nome", "data_nascimento", "sexo", "rg", "escolaridade", "nome_mae", "email", "email_2", "telefone", "telefone_2", "tipo_logradouro", "nome_logradouro", "informacao_complementar", "numero_imovel", "quadra", "lote", "bairro", "municipio", "uf", "cep"], "merge")}