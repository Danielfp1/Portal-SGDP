# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime
import logging

# Imports de terceiros
import pandas as pd

# Imports locais
from app.config.db import db
from app.models.base.Servidor import Servidor
from app.models.base.Endereco import Endereco
from app.models.base.Contato import Contato
from app.services.sistema_de_atualizacao_do_banco.page_info.page_info import PATH_SERVIDORES_FOLHA, PATH_SERVIDORES_ANALITICO
from app.utils.db_utils import set_ultima_atualizacao
from app.utils.pandas_utils import return_updates, update_to_html

# =================================================================================================================================================================
# Funções auxiliares
# =================================================================================================================================================================

def _obter_dados_banco():
    """Obtém os dados do banco de dados."""

    # Query para obter os dados dos servidores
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
    df = pd.read_sql(query, con=db.engine, dtype="str")

    # Adiciona a fonte
    df["source"] = "banco"

    # Retorna o DataFrame
    return df


def _obter_dados_datasource():
    """Obtém os dados extraídos das fontes de dados."""
    
    # Carregando os DataFrames
    df_folha = pd.read_excel(PATH_SERVIDORES_FOLHA, dtype="str")
    df_analitico = pd.read_excel(PATH_SERVIDORES_ANALITICO, dtype="str")

    # Adiciona a fonte dos dados
    df_folha["source"] = "folha"
    df_analitico["source"] = "analitico"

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

    # Remove os dados que estão apenas no banco e sumiram do analítico/folha
    diff = diff[diff["merge"] != "left_only"]

    # Retorna as diferenças
    return diff


def _atualizar_dados(diff):
    """Atualiza as funções no banco de dados de acordo com as diferenças."""

    # Lista para armazenar os novos servidores
    novos_servidores = []

    # Ignora os registros que estão no banco, mas sumiram da folha
    diff = diff[diff["merge"] != "left_only"]

    # Itera sobre as diferenças
    for row in diff.itertuples():

        # Verifica se a função ainda não existe no banco de dados
        if row.merge == "right_only":

            # Cria um registro a ser adicionado ao banco de dados
            servidor = _adicionar_novo_registro(row)
            novos_servidores.append(servidor)

        # Verifica se a função já existe no banco de dados, mas foi modificada
        elif row.merge == "both" and row.data_nascimento_folha is not None:

            # Atualiza o registro
            _atualizar_registro(row)

        # Verifica se já existe no banco, mas os dados vieram do analítico
        elif row.merge == "both" and row.data_nascimento_folha is None:

            # Remove da tabela de diferenças para não mostrar nos resultados
            diff.drop(row.Index, inplace=True)

    # Adiciona os novos servidores ao banco de dados
    db.session.add_all(novos_servidores)

    # Envia as alterações para o banco de dados
    db.session.commit()


def _adicionar_novo_registro(row: pd.Series) -> Servidor:
    """Adiciona um novo registro ao banco de dados."""

    # Cria o servidor
    servidor = Servidor(cpf=row.cpf, nome=row.nome_folha, data_nascimento=row.data_nascimento_folha, sexo=row.sexo_folha, rg=row.rg_folha, escolaridade=row.escolaridade_folha, nome_mae=row.nome_mae_folha)
    
    # Cria o endereço
    endereco = Endereco(tipo_logradouro=row.tipo_logradouro_folha, nome_logradouro=row.nome_logradouro_folha, informacao_complementar=row.informacao_complementar_folha, numero_imovel=row.numero_imovel_folha, quadra=row.quadra_folha, lote=row.lote_folha, bairro=row.bairro_folha, municipio=row.municipio_folha, uf=row.uf_folha, cep=row.cep_folha)
    servidor.enderecos.append(endereco)

    # Cria os contatos
    if row.email_folha:
        email = Contato(contato=row.email_folha, tipo_contato="E-mail primário")
        servidor.contatos.append(email)
    if row.email_2_folha:
        email_2 = Contato(contato=row.email_2_folha, tipo_contato="E-mail secundário")
        servidor.contatos.append(email_2)
    if row.telefone_folha:
        telefone = Contato(contato=row.telefone_folha, tipo_contato="Telefone primário")
        servidor.contatos.append(telefone)
    if row.telefone_2_folha:
        telefone_2 = Contato(contato=row.telefone_2_folha, tipo_contato="Telefone secundário")
        servidor.contatos.append(telefone_2)

    # Retorna o servidor
    return servidor


def _atualizar_registro(row: pd.Series) -> None:
    """Atualiza um registro no banco de dados."""

    # Procura o servidor no banco de dados
    servidor = Servidor.query.filter(Servidor.cpf == row.cpf).first()

    # Atualiza os dados do servidor
    servidor.nome = row.nome_folha
    servidor.data_nascimento = row.data_nascimento_folha
    servidor.sexo = row.sexo_folha
    servidor.rg = row.rg_folha
    servidor.escolaridade = row.escolaridade_folha
    servidor.nome_mae = row.nome_mae_folha

    # Atualiza os dados do endereço
    if servidor.enderecos:
        servidor.enderecos[0].tipo_logradouro = row.tipo_logradouro_folha
        servidor.enderecos[0].nome_logradouro = row.nome_logradouro_folha
        servidor.enderecos[0].informacao_complementar = row.informacao_complementar_folha
        servidor.enderecos[0].numero_imovel = row.numero_imovel_folha
        servidor.enderecos[0].quadra = row.quadra_folha
        servidor.enderecos[0].lote = row.lote_folha
        servidor.enderecos[0].bairro = row.bairro_folha
        servidor.enderecos[0].municipio = row.municipio_folha
        servidor.enderecos[0].uf = row.uf_folha
        servidor.enderecos[0].cep = row.cep_folha

    # Cria um novo endereço caso não exista
    else:
        endereco = Endereco(tipo_logradouro=row.tipo_logradouro_folha, nome_logradouro=row.nome_logradouro_folha, informacao_complementar=row.informacao_complementar_folha, numero_imovel=row.numero_imovel_folha, quadra=row.quadra_folha, lote=row.lote_folha, bairro=row.bairro_folha, municipio=row.municipio_folha, uf=row.uf_folha, cep=row.cep_folha)
        servidor.enderecos.append(endereco)

    # Atualiza os dados dos contatos
    if servidor.contatos:

        # Cria um dicionário com os contatos do servidor registrados no banco
        contatos = {contato.tipo_contato: contato for contato in servidor.contatos}

        # Cria um dicionário com os tipos de contatos
        tipos_contatos = {"E-mail primário": row.email_folha, "E-mail secundário": row.email_2_folha, "Telefone primário": row.telefone_folha, "Telefone secundário": row.telefone_2_folha}

        # Atualiza os contatos correspondentes
        for tipo_contato, contato in tipos_contatos.items():

            # Atualiza o contato se existir
            if contatos.get(tipo_contato):
                if contato:
                    contatos[tipo_contato].contato = contato
                else:
                    db.session.delete(contatos[tipo_contato])

            # Cria um novo contato caso não exista
            else:
                novo_contato = Contato(contato=contato, tipo_contato=tipo_contato)
                servidor.contatos.append(novo_contato)

    # Cria os contatos caso não existam
    else:

        # Verifica por None antes de criar o contato
        if row.email_folha:
            email = Contato(contato=row.email_folha, tipo_contato="E-mail primário")
            servidor.contatos.append(email)
        if row.email_2_folha:
            email_2 = Contato(contato=row.email_2_folha, tipo_contato="E-mail secundário")
            servidor.contatos.append(email_2)
        if row.telefone_folha:
            telefone = Contato(contato=row.telefone_folha, tipo_contato="Telefone primário")
            servidor.contatos.append(telefone)
        if row.telefone_2_folha:
            telefone_2 = Contato(contato=row.telefone_2_folha, tipo_contato="Telefone secundário")
            servidor.contatos.append(telefone_2)


# =================================================================================================================================================================
# Função principal
# =================================================================================================================================================================


def atualizar_servidores():
    """
    Função para atualizar os servidores no banco de dados.

    Returns:
        dict: Dicionário com as alterações encontradas e registros que devem ser verificados.
    """

    logging.info("Carregando dados de servidores.")
    df_banco = _obter_dados_banco()
    df_folha = _obter_dados_datasource()

    logging.info("Corrigindo as inconsistências de servidores.")
    diff = _calcular_diferencas(df_banco, df_folha)
    _atualizar_dados(diff)
    set_ultima_atualizacao("SGDP_SERVIDORES")

    logging.info("Atualização finalizada.")
    return {
        "html": update_to_html(diff, "cpf", ("_banco", "_folha"), ["cpf", "nome", "data_nascimento", "sexo", "rg", "escolaridade", "nome_mae", "email", "email_2", "telefone", "telefone_2", "tipo_logradouro", "nome_logradouro", "informacao_complementar", "numero_imovel", "quadra", "lote", "bairro", "municipio", "uf", "cep"], "merge"),
        "ultima_atualizacao": datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    }