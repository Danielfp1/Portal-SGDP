# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular a tabela de inscrições do processo seletivo simplificado com os dados do arquivo Excel passado pela SEAD."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func, or_
import pandas as pd

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.utils.formatacoes_utils import remover_caracteres_especiais
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR
from app.utils.sfr_utils import sugerir_dados_para_insercao_no_sfr

# =================================================================================================================================================================
# Constantes a serem ajustadas
# =================================================================================================================================================================


# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Busca as pendências ocultadas
        pendencias = PendenciaSFR.query.filter(PendenciaSFR.status == "Ocultado").all()

        # Verifica o porquê de cada pendência ter sido ocultada
        motivos = []
        for pendencia in pendencias:

            # Verifica se o vínculo está ativo
            if pendencia.servidor.vinculos_com_modulacoes_ativas:
                motivo = "MODULADO"
                continue
                
            vinculo = Vinculo.query.filter(Vinculo.vinculo == pendencia.dados["vinculo"]).first()
            if vinculo and not vinculo.esta_ativo:
                motivo = "INATIVO"
                continue
                
            if not pendencia.servidor.dados_servidor:
                motivo = "SEM DADOS DO SFR"
                continue
                
            if not pendencia.servidor.vinculos_com_modulacoes_ativas:
                motivo = "NÃO MODULADO"

            # Adiciona o motivo à lista
            motivos.append({"ID": pendencia.id,
                            "Data da Solicitação": pendencia.criado_em.strftime("%d/%m/%Y"),
                            "Tipo": pendencia.tipo,
                            "CPF": pendencia.servidor.cpf, 
                            "Nome": pendencia.servidor.nome, 
                            "Vínculo": pendencia.dados.get("vinculo", ""),
                            "Motivo": motivo})
        
        # Exporta os motivos para um arquivo Excel
        df = pd.DataFrame(motivos)
        df.to_excel("relatorio.xlsx", index=False)
                
