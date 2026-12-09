import logging
import sys
import os

from pathlib import Path
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.config.config import db
from app.config.config import create_context

def modelar_dados(planilha_portaria: str, portaria: str, data_portaria: str, caminho_saida):
    """
    Função responsável por buscar e montar os dados para geração da planilha modelo
    """

    df_planilha = pd.read_excel(planilha_portaria, engine='openpyxl')
    linhas = []

    for i, row in df_planilha.iterrows():
        vinculo = str(row["VÍNCULO"])
        
        ocorrencia_movimentacao = (
            Ocorrencia.query
            .with_hint(Ocorrencia, "WITH (NOLOCK)")
            .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)
            .join(Servidor, Servidor.id == Vinculo.servidor_id)
            .filter(
                Ocorrencia.grupo_de_ocorrencia == "Movimentacao Funcional",
                Vinculo.vinculo == vinculo,
                Ocorrencia.data_de_invalidacao.is_(None)
            ).order_by(Ocorrencia.data_de_inicio.desc()).first()
        )

        if not ocorrencia_movimentacao:
            logging.error(f"Não foi possivel encontrar a data de enquadramento do servidor: {row['SERVIDOR']}.")
            raise Exception("Erro ao encontrar a data de enquadramento do serivdor.")

        # Define os valores das colunas
        linhas.append({
            "Órgão (9)": "000000006",
            "Código do Vínculo (8)": vinculo.zfill(8),
            "CPF (11)": str(ocorrencia_movimentacao.vinculo.servidor.cpf).replace(".", "").replace("-", ""),
            "Data Início Ocorrência (8)": row["DATA DE IMPLEMENTAÇÃO"].strftime("%d%m%Y"),
            "Tipo Ocorrência (4)": "0864",
            "Tipo Diploma Legal (2)": "08",
            "Número Diploma Legal (30)": portaria.zfill(30),
            "Data Publicação Diploma Legal (8)": data_portaria.replace("/", ""),
            "Data Vigência Diploma Legal (8)": row["DATA DE IMPLEMENTAÇÃO"].strftime("%d%m%Y"),
            "Data Enquadramento (8)": ocorrencia_movimentacao.data_de_inicio.strftime("%d%m%Y"),
            "Código do Grupo Cargo (3)": "019",
            "Código Cargo (6)": "003677",
            "Referência 1 (4)": row["NÍVEL PREVISTO"],
            "Referência 2 (4)": "",
            "Referência 3 (4)": "",
            "Seql Atividade Função (5))": "",
            "Identificador do órgão de origem onde deve ser buscada a nova vaga a ser ocupada no cargo novo (9)": "",
            "Data direito à evolução funcional (8)": row["DATA DE OBTENÇÃO DA PONTUAÇÃO"].strftime("%d%m%Y"),
        })

    df_saida = pd.DataFrame(linhas)
    df_saida.to_excel(caminho_saida, index=False, engine='openpyxl')
    logging.info(f"Planilha gerada em {caminho_saida} com {len(df_saida)} linhas.")


if __name__ == "__main__":

    # Configura o ambiente
    app = create_context()
    with app.app_context():

    #    modelar_dados(r"C:\Users\06343161171\Downloads\portaria 6556 de 28-09-2026.xlsx", "6556", "28/09/2026", r"C:\Users\06343161171\Desktop\PlanilhaSEAD-6556.xlsx")
       modelar_dados(r"C:\Users\06343161171\Downloads\portaria 6908 de 19-10-2026.xlsx", "6908", "19/10/2026", r"C:\Users\06343161171\Desktop\PlanilhaSEAD-6908.xlsx")
