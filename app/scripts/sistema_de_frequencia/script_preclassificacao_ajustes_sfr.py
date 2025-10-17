# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
from datetime import datetime
import logging
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports de terceiros
import pandas as pd
from operator import or_
from sqlalchemy.orm.attributes import flag_modified

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.base.Unidade import Unidade
from app.models.sistema_de_frequencia.DadosServidor import DadosServidor
from app.models.sistema_de_frequencia.PendenciaSFR import PendenciaSFR
from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.utils.formatacoes_utils import remover_caracteres_especiais
from app.models.sistema_processo_seletivo_simplificado.Regiao import Regiao
from app.models.sistema_processo_seletivo_simplificado.Convocacao import Convocacao
from app.models.sistema_processo_seletivo_simplificado.Solicitacao import Solicitacao
from app.utils.sfr_utils import sugerir_dados_para_insercao_no_sfr

# =================================================================================================================================================================
# Script
# =================================================================================================================================================================


def ultimo_cargo(dados_sfr: DadosServidor) -> dict | None:
    """
    Retorna o último cargo ativo do servidor no SFR.
    """

    if not dados_sfr.cargos:
        return None
    
    if type(dados_sfr.cargos[0]) is dict:
        return dados_sfr.cargos[0]
    
    if type(dados_sfr.cargos[0]) is list:
        return dados_sfr.cargos[0][0]
    
    if dados_sfr.cargos[0] is None:
        return None
    
    raise ValueError("Formato de cargo desconhecido.")


if __name__ == "__main__":

    # Cria um contexto do Flask para accessar o banco de dados
    app = create_context()
    with app.app_context():

        # Lê os dados com o Pandas
        pendencias = PendenciaSFR.query.filter(PendenciaSFR.status == 'Pendente').all()
        
        # Itera sobre os dados
        for pendencia in pendencias:

            # Consulta os dados do servidor no SFR
            dados_sfr = DadosServidor.query.filter(DadosServidor.servidor_id == pendencia.servidor.id).first()
            if not dados_sfr:
                continue

            lotacao_sfr = dados_sfr.lotacoes[0] if dados_sfr.lotacoes else None
            cargo_sfr = ultimo_cargo(dados_sfr)
            dispensa_sfr = dados_sfr.dispensa_de_ponto
            ch_sfr = dados_sfr.ch_diaria

            # Busca a sugestão de dados para o servidor
            sugestao = sugerir_dados_para_insercao_no_sfr(pendencia=pendencia)
            if sugestao.get("data_de_inicio"):
                sugestao["data_de_inicio"] = datetime.strptime(sugestao["data_de_inicio"], "%d/%m/%Y").strftime("%Y-%m-%d")
            if sugestao.get("data_de_termino"):
                sugestao["data_de_termino"] = datetime.strptime(sugestao["data_de_termino"], "%d/%m/%Y").strftime("%Y-%m-%d")
            if not sugestao.get("maquinas_de_ponto"):
                continue

            # Compara os dados do SFR com a modulação
            if pendencia.tipo == "Inclusão":

                # Verifica se precisa incluir um novo cargo
                if not cargo_sfr or "Vinculo/Cargo inativado no RHNet" in cargo_sfr.get('cargo', ''):
                    flag_modified(pendencia, "dados")
                    pendencia.dados["sugestao"] = sugestao
                    pendencia.status = "Pendente de execução"
                    pendencia.save()
                    logging.info(f"Alterando pendência {pendencia.id} - {pendencia.servidor.cpf} - {pendencia.tipo}")
                    continue
                
                # Verifica se precisa alterar a lotação
                lotacao_sugestao = sugestao['lotacao'].split(' - ')[0] if sugestao.get('lotacao') else None
                nome_folha = Unidade.query.filter(Unidade.mdl == lotacao_sugestao).first().nome_folha if lotacao_sugestao else "NÃO ENCONTRADO"
                if nome_folha not in lotacao_sfr["unidade"]:
                    flag_modified(pendencia, "dados")
                    pendencia.dados["sugestao"] = sugestao
                    pendencia.status = "Pendente de execução"
                    pendencia.save()
                    logging.info(f"Alterando pendência {pendencia.id} - {pendencia.servidor.cpf} - {pendencia.tipo}")
                    continue

                # Verifica se precisa alterar a carga horária
                if dados_sfr.ch_diaria != sugestao["carga_horaria_diaria"]:
                    flag_modified(pendencia, "dados")
                    pendencia.dados["sugestao"] = sugestao
                    pendencia.status = "Pendente de execução"
                    pendencia.save()
                    logging.info(f"Alterando pendência {pendencia.id} - {pendencia.servidor.cpf} - {pendencia.tipo}")
                    continue

                # Verifica se precisa alterar a dispensa de ponto
                if dispensa_sfr != sugestao["dispensa_de_ponto"]:
                    flag_modified(pendencia, "dados")
                    pendencia.dados["sugestao"] = sugestao
                    pendencia.status = "Pendente de execução"
                    pendencia.save()
                    logging.info(f"Alterando pendência {pendencia.id} - {pendencia.servidor.cpf} - {pendencia.tipo}")
                    continue

                # Verifica se o cargo, a carga horária, a lotação e a dispensa permaneceram iguais
                dispensa_sfr = True if dispensa_sfr else False
                if sugestao["cargo"] in cargo_sfr['cargo']  and nome_folha in lotacao_sfr["unidade"] and dados_sfr.ch_diaria == sugestao["carga_horaria_diaria"] and dispensa_sfr == sugestao["dispensa_de_ponto"]:
                    flag_modified(pendencia, "dados")
                    pendencia.dados["sugestao"] = sugestao
                    pendencia.status = "Concluído"
                    pendencia.save()
                    logging.info(f"Concluindo pendência {pendencia.id} - {pendencia.servidor.cpf} - {pendencia.tipo}")
                    continue

            elif pendencia.tipo == "Exclusão":
                if dados_sfr.situacao_funcional == "Ativo" and sugestao.get("data_de_termino"):
                    flag_modified(pendencia, "dados")
                    pendencia.dados["sugestao"] = sugestao
                    pendencia.status = "Pendente de execução"
                    pendencia.save()
                    logging.info(f"Alterando pendência {pendencia.id} - {pendencia.servidor.cpf} - {pendencia.tipo}")
                    continue

            elif pendencia.tipo == "Alteração de carga horária":
                if dados_sfr.ch_diaria != sugestao["carga_horaria_diaria"]:
                    flag_modified(pendencia, "dados")
                    pendencia.dados["sugestao"] = sugestao
                    pendencia.status = "Pendente de execução"
                    pendencia.save()
                    logging.info(f"Alterando pendência {pendencia.id} - {pendencia.servidor.cpf} - {pendencia.tipo}")
                    continue

                else:
                    flag_modified(pendencia, "dados")
                    pendencia.dados["sugestao"] = sugestao
                    pendencia.status = "Concluído"
                    pendencia.save()
                    logging.info(f"Concluindo pendência {pendencia.id} - {pendencia.servidor.cpf} - {pendencia.tipo}")
                    continue