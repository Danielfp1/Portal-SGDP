import logging
import sys
import os

from pathlib import Path
from sqlalchemy import text
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

from app.models.base.Ocorrencia import Ocorrencia
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.config.config import db
from app.config.config import create_context

def modelar_dados(nro_portaria: str, caminho_saida):
    """
    Função responsável por buscar e montar os dados para geração da planilha modelo
    """
    linhas = []

    query = (
        """
            SELECT
                v.vinculo, s.cpf, pp.proximo_nivel, pp.dt_portaria, s.nome
            FROM
                SGDP_SISTEMA_PROGRESSAO_PROMOVE_PROGRESSOES pp
                join SGDP_SISTEMA_PROGRESSAO_PROMOVE_PROCESSOS pc on pc.id = pp.processo_id
                join SGDP_VINCULOS v on v.id = pc.vinculo_id
                join SGDP_SERVIDORES s on s.id = v.servidor_id
            WHERE
                pp.portaria = :placeholder_nro_portaria
        """
    )
    query = db.session.execute(text(query), {
        "placeholder_nro_portaria": int(nro_portaria)
    }).fetchall()
    lista_progressoes = [(progressao[0], progressao[1], progressao[2], progressao[3], progressao[4]) for progressao in query]
    lista_progressoes = sorted(lista_progressoes, key=lambda item: (item[2], item[4]))

    db.session.rollback()
    del query

    for progressao in lista_progressoes:
        ocorrencia_movimentacao = (
            Ocorrencia.query
            .with_hint(Ocorrencia, "WITH (NOLOCK)")
            .join(Vinculo, Vinculo.id == Ocorrencia.vinculo_id)
            .join(Servidor, Servidor.id == Vinculo.servidor_id)
            .filter(
                Ocorrencia.grupo_de_ocorrencia == "Movimentacao Funcional",
                Vinculo.vinculo == progressao[0],
                Ocorrencia.data_de_invalidacao.is_(None)
            ).order_by(Ocorrencia.data_de_inicio.desc()).first()
        )
        dt_enquadramento = ocorrencia_movimentacao.data_de_inicio.strftime("%d%m%Y") if ocorrencia_movimentacao else ""
        db.session.rollback()

        dt_inicio_ocorrencia = progressao[3].date().replace(day=1).replace(month=progressao[3].date().month + 1).strftime("%d%m%Y") if progressao[3].date().month + 1 <= 12 else progressao[3].date().replace(day=1).replace(month=1).strftime("%d%m%Y")
        dt_obtencao_pontuacao = progressao[3].date().replace(day=1).strftime("%d%m%Y")

        # Define os valores das colunas
        linhas.append({
            "Órgão (9)": "000000006",
            "Código do Vínculo (8)": str(progressao[0]).zfill(8),
            "CPF (11)": str(progressao[1]).replace(".", "").replace("-", ""),
            "Data Início Ocorrência (8)": dt_inicio_ocorrencia,
            "Tipo Ocorrência (4)": "0864",
            "Tipo Diploma Legal (2)": "08",
            "Número Diploma Legal (30)": str(nro_portaria).zfill(30),
            "Data Publicação Diploma Legal (8)": progressao[3].date().strftime("%d%m%Y"),
            "Data Vigência Diploma Legal (8)": dt_inicio_ocorrencia,
            "Data Enquadramento (8)": dt_enquadramento,
            "Código do Grupo Cargo (3)": "019",
            "Código Cargo (6)": "003677",
            "Referência 1 (4)": f"   {str(progressao[2]).strip()}",
            "Referência 2 (4)": "",
            "Referência 3 (4)": "",
            "Seql Atividade Função (5))": "",
            "Identificador do órgão de origem onde deve ser buscada a nova vaga a ser ocupada no cargo novo (9)": "",
            "Data direito à evolução funcional (8)": dt_obtencao_pontuacao,
            "nome_servidor": str(progressao[4])
        })

    df_saida = pd.DataFrame(linhas)
    df_saida.to_excel(caminho_saida, index=False, engine='openpyxl')
    logging.info(f"Planilha gerada em {caminho_saida} com {len(df_saida)} linhas.")


if __name__ == "__main__":

    # Configura o ambiente
    app = create_context()
    with app.app_context():
        nro_portaria = "7549"
        modelar_dados(nro_portaria=nro_portaria, caminho_saida=rf"...\planilha_sead_{nro_portaria}.xlsx")
