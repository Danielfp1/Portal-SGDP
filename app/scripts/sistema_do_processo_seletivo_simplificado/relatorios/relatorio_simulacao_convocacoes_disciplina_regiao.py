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
import logging
import traceback
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import openpyxl
from sqlalchemy import func
import pandas as pd
import openpyxl

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.utils.formatacoes_utils import remover_caracteres_especiais
from app.models.sistema_processo_seletivo_simplificado.Regiao import Regiao
from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao

# =================================================================================================================================================================
# Variáveis globais de controle
# =================================================================================================================================================================

simulacoes = []
simulacoes_dict = []

# =================================================================================================================================================================
# Funções a serem testadas
# =================================================================================================================================================================


def _verificar_disponibilidade_inscricoes(inscricoes: list) -> Inscricao:
    """ Filtra as inscrições que não estão disponíveis """

    inscricao_selecionada = None
    for inscricao in inscricoes:

        # Busca a última convocação
        ultima_convocacao = Convocacao.query.filter(Convocacao.inscricao_id == inscricao.id).order_by(Convocacao.data_convocacao.desc()).first()

# =================================================================================================================================================================
# Simulação
# =================================================================================================================================================================

        if inscricao in simulacoes:
            continue

# =================================================================================================================================================================
# Simulação
# =================================================================================================================================================================

        # Verifica se possui convocações
        if not ultima_convocacao:
            inscricao_selecionada = inscricao
            break

        # Verifica se a última convocação foi recusada ou ainda está em aberto
        if ultima_convocacao.status.status not in ["Aprovado na entrevista", "Licença médica, paternidade ou maternidade"]:
            continue

        # Verifica se possui licença médica em aberto
        if ultima_convocacao.status.status == "Licença médica, paternidade ou maternidade" and ultima_convocacao.data_fim_impedimento < datetime.now().date():
            inscricao_selecionada = inscricao
            break

        # Verifica se a convocação ainda está em aberto (ainda não foi incluída na folha)
        if not ultima_convocacao.vinculo_id:
            continue

        # Verifica se o vínculo da última convocação ainda está em aberto
        if not ultima_convocacao.vinculo.data_fim or ultima_convocacao.vinculo.data_fim > datetime.now():
            continue

        inscricao_selecionada = inscricao
        break

    return inscricao_selecionada


def selecionar_inscricao_service(processo_id: int, regiao: str, disciplina: str) -> dict:
    """
    Seleciona uma inscrição de um processo seletivo simplificado de acordo com a ordem de classificação na ampla concorrência e no sistema de cotas.
    
    Args:
        processo_id (int): ID do processo seletivo simplificado.
        regiao (str): Município da inscrição.
        disciplina (str): Disciplina da inscrição.

    Returns:
        dict: Dicionário com a mensagem de retorno e o status da operação.
    """

    try:

        # Busca o id do município no banco
        regiao_id = Regiao.query.filter(Regiao.regiao == regiao).first().id

        # Verifica a quantidade de convocações no município e disciplina para a cota de PCDs e recém-formados
        qtd_convocacoes = Convocacao.query\
            .join(Inscricao, Inscricao.id == Convocacao.inscricao_id)\
            .join(ProcessoSeletivo, ProcessoSeletivo.id == Inscricao.processo_id)\
            .filter(ProcessoSeletivo.id == processo_id,
                    Inscricao.regiao_id == regiao_id,
                    Inscricao.disciplina == disciplina).count()

# =================================================================================================================================================================
# Simulação
# =================================================================================================================================================================

        qtd_convocacoes_producao = qtd_convocacoes
        qtd_convocacoes += len(simulacoes)

# =================================================================================================================================================================
# Simulação
# =================================================================================================================================================================

        # Inicia a query de busca das inscrições
        query_inscricoes = Inscricao.query\
            .join(ProcessoSeletivo, ProcessoSeletivo.id == Inscricao.processo_id)\
            .join(Regiao, Regiao.id == Inscricao.regiao_id)\
            .filter(ProcessoSeletivo.id == processo_id,
                    Inscricao.situacao == "Habilitado(a)",
                    Inscricao.regiao_id == regiao_id,
                    Inscricao.disciplina == disciplina,
                    Inscricao.processo_administrativo.is_(None))
        
        # Verifica se é necessário convocar um candidato da cota de PCDs
        inscricoes = None
        inscricao_selecionada = None
        modalidade = None
        if qtd_convocacoes == 4 or (qtd_convocacoes > 10 and (qtd_convocacoes - 10) % 20 == 19):
            inscricoes = query_inscricoes.filter(Inscricao.posicao_cota_pcds.isnot(None)).order_by(Inscricao.posicao_cota_pcds.asc()).all()
            inscricao_selecionada = _verificar_disponibilidade_inscricoes(inscricoes)
            modalidade = "Pessoa com Deficiência"

            # Se acabar as inscrições de PCDs, busca as inscrições de recém-formados
            if not inscricao_selecionada:
                inscricoes = query_inscricoes.filter(Inscricao.posicao_cota_rf.isnot(None)).order_by(Inscricao.posicao_cota_rf.asc()).all()
                inscricao_selecionada = _verificar_disponibilidade_inscricoes(inscricoes)
                modalidade = "Recém-formado"

        # Verifica se é necessário convocar um candidato da cota de recém-formados
        elif qtd_convocacoes == 5 or (qtd_convocacoes > 10 and (qtd_convocacoes - 10) % 20 == 0):

            # Verifica se um recém formado já foi chamado na vaga de PCDs
            inscricao_ultima_convocacao = Inscricao.query\
                .join(Convocacao, Convocacao.inscricao_id == Inscricao.id)\
                .filter(Inscricao.processo_id == processo_id,
                        Inscricao.regiao_id == regiao_id,
                        Inscricao.disciplina == disciplina)\
                .order_by(Convocacao.data_convocacao.desc()).first()
            
# =================================================================================================================================================================
# Simulação
# =================================================================================================================================================================

            inscricao_ultima_convocacao = simulacoes[-1] if simulacoes else inscricao_ultima_convocacao

# =================================================================================================================================================================
# Simulação
# =================================================================================================================================================================

            if not inscricao_ultima_convocacao.posicao_cota_rf:
                inscricoes = query_inscricoes.filter(Inscricao.posicao_cota_rf.isnot(None)).order_by(Inscricao.posicao_cota_rf.asc()).all()
                inscricao_selecionada = _verificar_disponibilidade_inscricoes(inscricoes)
                modalidade = "Recém-formado"

        # Se ainda não tiver selecionado uma inscrição, busca as inscrições da ampla concorrência
        if not inscricao_selecionada:
            inscricoes = query_inscricoes.filter(Inscricao.posicao_ampla_concorrencia.isnot(None)).order_by(Inscricao.posicao_ampla_concorrencia.asc()).all()
            inscricao_selecionada = _verificar_disponibilidade_inscricoes(inscricoes)
            modalidade = "Ampla Concorrência"

            # Se acabar as inscrições de ampla concorrência, verifica se há inscrições restantes no sistema de cotas
            if not inscricao_selecionada:
                inscricoes = query_inscricoes.filter(Inscricao.posicao_cota_pcds.isnot(None)).order_by(Inscricao.posicao_cota_pcds.asc()).all()
                inscricao_selecionada = _verificar_disponibilidade_inscricoes(inscricoes)
                modalidade = "Pessoa com Deficiência"

            if not inscricao_selecionada:
                inscricoes = query_inscricoes.filter(Inscricao.posicao_cota_rf.isnot(None)).order_by(Inscricao.posicao_cota_rf.asc()).all()
                inscricao_selecionada = _verificar_disponibilidade_inscricoes(inscricoes)
                modalidade = "Recém-formado"

        # Verifica se uma inscrição foi selecionada
        if not inscricao_selecionada:
            return {"message": "Não há inscrições que atendam aos critérios de seleção.", "status": "success", "traceback": None}, 200

# =================================================================================================================================================================
# Simulação
# =================================================================================================================================================================

        simulacoes_dict.append({'inscricao': inscricao_selecionada.inscricao, 
                                'nome': inscricao_selecionada.nome, 
                                'posicao_ac': inscricao_selecionada.posicao_ampla_concorrencia, 
                                'posicao_pcd': inscricao_selecionada.posicao_cota_pcds, 
                                'posicao_rf': inscricao_selecionada.posicao_cota_rf, 
                                'ordem_convocacao': qtd_convocacoes + 1, 
                                'modalidade': modalidade})
        simulacoes.append(inscricao_selecionada)

# =================================================================================================================================================================
# Simulação
# =================================================================================================================================================================

        # Retorna a resposta
        return {
            "status": "success",
            "message": "Inscrição selecionada com sucesso.", 
            "data": {
                "id": inscricao_selecionada.id,
                "inscricao": inscricao_selecionada.inscricao,
                "posicao_ampla_concorrencia": inscricao_selecionada.posicao_ampla_concorrencia,
                "posicao_cota_pcds": inscricao_selecionada.posicao_cota_pcds,
                "posicao_cota_rf": inscricao_selecionada.posicao_cota_rf,
                "modalidade": modalidade
            }
        }, 200
    
    except Exception as e:

        # Loga o erro
        logging.error("Erro ao selecionar uma inscrição: " + str(e) + "\n" + traceback.format_exc())

        # Retorna o resultado
        return {"message": "Erro ao selecionar inscrição.", "status": "error", "traceback": traceback.format_exc()}, 500


# =================================================================================================================================================================
# Script
# =================================================================================================================================================================

if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():
        
        # Simula a cadeia de convocações até acabar os candidatos da região e disciplina, mas sem criar a convocação no ambiente de produção
        processo_id = 2
        regiao = "GOIÂNIA/GO"
        disciplina = "Pedagogia"
        while True:
            resultado = selecionar_inscricao_service(processo_id, regiao, disciplina)
            if resultado[0]["message"] == 'Não há inscrições que atendam aos critérios de seleção.':
                break
            print(resultado[0]["data"])

        # Exporta os resultados para uma planilha
        lista = [inscricao for inscricao in simulacoes_dict]
        df = pd.DataFrame(lista)
        df.to_excel("convocacoes_simuladas.xlsx", index=False)