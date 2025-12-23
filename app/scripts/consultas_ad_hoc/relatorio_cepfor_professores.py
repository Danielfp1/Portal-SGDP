# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script de exemplo de como utilizar o XLWINGS para manipular tabelas do Excel."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
import unicodedata
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func
import pandas as pd
import xlwings as xw
import numpy as np
from sqlalchemy import or_

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.base.Servidor import Servidor
from app.models.base.Contato import Contato
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.base.Funcao import Funcao
from app.models.base.Unidade import Unidade

from app.utils.formatacoes_utils import formatar_cpf

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Abre a planilha
        df_escolas = pd.read_excel(r"C:\Users\02379883130\Downloads\Elegíveis_GO.xlsx", sheet_name='GO', dtype=str)

        # Itera sobre as linhas
        i = 1
        df_dados = pd.DataFrame(columns=['municipio', 'inep', 'escola', 'categoria', 'nome', 'cpf'])
        for i in df_escolas.index:
            
            # Pega os dados da escola
            uf = df_escolas.at[i, 'UF']
            municipio = df_escolas.at[i, 'Município']
            inep = df_escolas.at[i, 'Código Escola']
            escola = df_escolas.at[i, 'Nome da escola']
            categoria = df_escolas.at[i, 'Categoria']
            dependencia = df_escolas.at[i, 'Dependência']
            
            # Verifica se a escola aparece repetida e junta as categorias com /
            categorias = df_escolas[df_escolas['Código Escola'] == inep]['Categoria'].unique()
            categoria = ' / '.join(categorias)
            
            # Busca os professores da escola
            servidores = Servidor.query\
                .join(Vinculo, Vinculo.servidor_id == Servidor.id)\
                .join(Modulacao, Modulacao.vinculo_id == Vinculo.id)\
                .join(Unidade, Unidade.id == Vinculo.unidade_id)\
                .join(Funcao, Funcao.id == Modulacao.funcao_id)\
                .filter(Unidade.inep == inep,
                        Funcao.id == 36,
                        Modulacao.data_retirada.is_(None))\
                .distinct(Servidor.id).all()
            for servidor in servidores:
                df_dados = pd.concat([df_dados, pd.DataFrame([{
                    'municipio': municipio,
                    'inep': inep,
                    'escola': escola,
                    'categoria': categoria,
                    'nome': servidor.nome,
                    'cpf': servidor.cpf
                }])], ignore_index=True)
                
        # Formata os CPFS sem traços e pontos
        def formatar_cpf(cpf):
            cpf = ''.join(filter(str.isdigit, str(cpf)))
            return cpf.zfill(11)
        df_dados['cpf'] = df_dados['cpf'].apply(formatar_cpf)
        
        # Remove acentos dos nomes
        def remover_acentos(x):
            if pd.isna(x):
                return x
            x = str(x)
            return ''.join(
                c for c in unicodedata.normalize('NFKD', x)
                if not unicodedata.combining(c)
            )
        df_dados['municipio'] = df_dados['municipio'].apply(remover_acentos)
                
        # Salva o resultado
        df_dados.to_excel(r"C:\Users\02379883130\Downloads\relatorio.xlsx", index=False)