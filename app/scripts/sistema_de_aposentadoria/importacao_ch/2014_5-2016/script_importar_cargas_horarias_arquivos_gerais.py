# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para buscar vínculos ainda não encontrados na nossa base de dados."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import sys
from datetime import datetime
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.utils.formatacoes_utils import formatar_cpf
from app.models.base.Vinculo import Vinculo
from app.models.base.Unidade import Unidade
from app.models.base.Servidor import Servidor
from app.models.base.Cargo import Cargo
from app.models.base.Referencia import Referencia
from app.models.sistema_de_aposentadoria.CargaHorariaReferencia import CargaHorariaReferencia

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

def formatar_arquivo(filepath):
    """Formata o arquivo csv para garantir que todas as colunas estejam no formato correto."""

    # Lê a planilha
    df = pd.read_excel(filepath, dtype="str")

    # Renomeia as colunas
    df = df.rename(columns={
        "REFERENCIA": "referencia",
        "IDEN VÍNCULO": "vinculo",
        "CPF": "cpf",
        "NOME SERVIDOR": "nome",
        "DATA NASCIMENTO": "data_nascimento",
        "SEXO DO SERVIDOR": "sexo",
        "RG": "rg",
        "GRAU INSTRUÇÃO SERVIDOR": "escolaridade",
        "NOME MAE": "nome_mae",
        "EMAIL": "email",
        "EMAIL 2": "email_2",
        "DDD": "ddd",
        "TELEFONE": "telefone",
        "TELEFONE 2": "telefone_2",
        "TIPO LOGRADOURO": "tipo_logradouro",
        "NOME LOGRADOURO": "nome_logradouro",
        "INFORMAÇÃO COMPLEMENTAR": "informacao_complementar",
        "NUM. IMÓVEL": "numero_imovel",
        "QUADRA": "quadra",
        "LOTE": "lote",
        "BAIRRO": "bairro",
        "MUNICÍPIO": "municipio",
        "UF": "uf",
        "CEP": "cep",
        "DESC SIT ESP VINCULO": "situacao_vinculo",
        "DESC CARGO EFETIVO": "cargo",
        "DATA EXERCÍCIO CARGO EFETIVO": "data_exercicio_cargo_efetivo",
        "DATA EXCLUSÃO CARGO EFETIVO": "data_exclusao_cargo_efetivo",
        "DESC CARGO COMISSIONADO": "cargo_comissionado",
        "DATA EXERCÍCIO CARGO COMISSIONADO": "data_exercicio_cargo_comissionado",
        "DATA EXCLUSÃO CARGO COMISSIONADO": "data_exclusao_cargo_comissionado",
        "DESC CARGO CONTRATO TEMPORÁRIO": "cargo_contrato_temporario",
        "DATA EXERCÍCIO CARGO CONTRATO TEMPORÁRIO": "data_exercicio_cargo_contrato_temporario",
        "DATA EXCLUSÃO CARGO CONTRATO TEMPORÁRIO": "data_exclusao_cargo_contrato_temporario",
        "UNID ADM DE LOTAÇÃO": "unidade",
        "MUNICÍPIO LOTAÇÃO": "municipio_unidade",
        "CH CÁLCULO": "ch_mensal",
        "NÍVEL SALARIAL CARGO EFETIVO": "letra",
        "R100046VENCIMENTO EFETIVO": "vencimento",
        "R100046": "vencimento",
        "COD GRUPO CARGO EFETIVO": "cod_grupo_cargo_efetivo",
    })

    # Substitui os valores nulos por None
    df = df.replace({pd.NA: None, '': None, "-": None})
    
    # Converte as datas para o formato correto
    df['referencia'] = df['referencia'].apply(lambda x: x.zfill(6) if x else x)

    # Formata o vencimento
    # df['vencimento'] = df['vencimento'].str.replace('.', '').str.replace(',', '.')
    df['vencimento'] = pd.to_numeric(df['vencimento'], errors='raise')

    return df


if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        filepaths = [
            r"Z:\SUPGDP\ASSESSORIA SUPGDP\Gleydson\Professores2016.xlsx",
            r"Z:\SUPGDP\ASSESSORIA SUPGDP\Gleydson\Professores2015.xlsx",
            r"Z:\SUPGDP\ASSESSORIA SUPGDP\Gleydson\Professores2014.xlsx"
        ]
        
        for filepath in filepaths:

            # Lê a planilha
            logging.info(f"Lendo arquivo: {filepath}.")
            df = formatar_arquivo(filepath)

            # Itera sobre as linhas da planilha
            for i in df.index:

                try:
                    
                    # Pega os dados da linha
                    referencia = df.at[i, 'referencia']
                    vinculo = df.at[i, 'vinculo']
                    cargo = df.at[i, 'cargo']
                    ch = df.at[i, 'ch_mensal']
                    cpf = formatar_cpf(df.at[i, 'cpf'])
                    letra = df.at[i, 'letra']
                    vencimento = df.at[i, 'vencimento']
                    
                    # Ignora cargos de ACERTO
                    if "ACERTO" in cargo.upper() or "84" in cargo:
                        continue
                    
                    # Busca a referência na base de dados
                    ano = int(referencia[2:])
                    mes = int(referencia[:2])
                    referencia_db = Referencia.query.filter(Referencia.mes == mes, Referencia.ano == ano).first()
                    if not referencia_db:
                        referencia_db = Referencia(mes=mes, ano=ano, comparativos_de_diferencas ='15', comparativos='15', bloqueios='15', entrega_tesouro='15', fechamento_real=f'{ano}-{mes:02d}-15', fechamento_frequencia=f'{ano}-{mes:02d}-05')
                        db.session.add(referencia_db)
                        db.session.commit()
                        logging.info(f"Referência {referencia_db.mes}/{referencia_db.ano} criada na base de dados.")
                    
                    # Busca o cargo
                    cargo_db = Cargo.query.filter(Cargo.descricao == cargo).first()
                    if not cargo_db:
                        raise Exception(f"Cargo {cargo} não encontrado na base de dados.")
                    
                    # Busca o servidor na base de dados
                    servidor_db = Servidor.query.filter(Servidor.cpf == cpf).first()
                    if not servidor_db:
                        continue
                        
                    # Busca o vínculo na base de dados
                    vinculo_db = Vinculo.query.filter(Vinculo.vinculo == vinculo).first()
                    if not vinculo_db:
                        continue
                    
                    # Cria o registro de carga horária, se não existir
                    ch_db = CargaHorariaReferencia.query.filter(CargaHorariaReferencia.vinculo_id == vinculo_db.id, CargaHorariaReferencia.referencia_id == referencia_db.id).first()
                    if not ch_db:
                        ch_db = CargaHorariaReferencia(vinculo_id=vinculo_db.id, 
                                                       referencia_id=referencia_db.id, 
                                                       ch=ch,
                                                       letra=letra,
                                                       vencimento=vencimento,
                                                       cargo_id=cargo_db.id)
                        db.session.add(ch_db)
                        db.session.commit()
                        logging.info(f"Carga horária do vínculo {vinculo} para a referência {referencia_db.mes}/{referencia_db.ano} criada na base de dados.")

                except Exception as e:

                    # Envia os erros para um arquivo
                    logging.error(f"Erro ao importar vínculo {vinculo} do arquivo {filepath}: {e}")
                    db.session.rollback()
                    with open(r"erros_importacao_vinculos.csv", "a") as f:
                        f.write(f"{filepath};{cpf};{vinculo};{cargo};{ch};{e}\n")
                    continue

        logging.info("Importação de cargas horárias finalizada com sucesso.")