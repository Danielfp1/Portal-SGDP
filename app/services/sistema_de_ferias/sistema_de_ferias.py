# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
from datetime import datetime, timedelta
import os
import logging
import traceback
from urllib import response

# Imports de terceiros
from flask import flash, redirect, request, url_for, render_template, session, jsonify
from sqlalchemy import cast, Date, desc, func

# Imports locais
from app.config.db import db
from app.config.requests import requests_session
from app.models.base.Cargo import Cargo
from app.models.base.Ferias import Ferias
from app.models.base.Servidor import Servidor
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.base.ProcessosSEI import ProcessosSEI
from app.models.sistema_de_ferias.SolicitacaoFerias import SolicitacaoFerias

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def buscar_processos_sei():
    """
    Service que faz a busca dos processos que estão na SUFOP
    """
    # Busca a data mais recente de criação dos processos na tabela ProcessosSEI
    data_mais_recente = ProcessosSEI.query.filter(ProcessosSEI.unidade == "SEDUC/SUFOP-06630").order_by(ProcessosSEI.criado_em.desc()).first()
    
    # Busca as solicitações que estão ativas
    solicitacoes_ativas = SolicitacaoFerias.query.with_entities(SolicitacaoFerias.processo).filter(SolicitacaoFerias.status == "Ativo").scalar_subquery()
    
    # Busca os processos que estão na SUFOP, com a data mais recente e que não estão nas solicitações ativas
    processos = ProcessosSEI.query.filter(ProcessosSEI.unidade == "SEDUC/SUFOP-06630", ProcessosSEI.criado_em == data_mais_recente.criado_em, ProcessosSEI.processo.notin_(solicitacoes_ativas)).all()
    
    processo = [
        {
            "processo": processo.processo,
            "interessado": processo.interessados if processo.interessados else "-",
            "data": processo.data.strftime("%d/%m/%Y"),
        } for processo in processos
    ]
    
    return {"processos": processo, "quantidade": len(processo), "status": "success", "message": "Processos buscados com sucesso."}

# def buscar_dados_pelo_cpf():
    """
    Service que faz a busca dos dados do servidor pelo CPF
    """
    try:
        # if not cpf:
        #     return {"status": "error", "message": "CPF não foi informado."}

        # # Busca o vínculo no banco de dados pelo CPF recebido
        # vinculos = Vinculo.query.join(Servidor).filter(Servidor.cpf == cpf).all()
        
        # if not vinculos:
        #     return {"status": "error", "message": "Servidor não encontrado."}
        
        resultados = (
                db.session.query(
                    Vinculo.vinculo.label("vinculo"),
                    Servidor.cpf.label("cpf"),
                    Servidor.nome.label("nome"),
                    Cargo.descricao.label("cargo"),
                    Unidade.nome_folha.label("lotacao"),
                    Ferias.inicio_aquisitivo.label("inicio_aquisitivo"),
                    Ferias.fim_aquisitivo.label("fim_aquisitivo"),
                    Ferias.inicio_gozo.label("inicio_gozo"),
                    Ferias.fim_gozo.label("fim_gozo"),
                    Ferias.parcela.label("parcela"),
                )
                .join(Servidor, Vinculo.servidor_id == Servidor.id)
                .join(Cargo, Vinculo.cargo_id == Cargo.id)
                .join(Ferias, Vinculo.id == Ferias.vinculo_id)
                .join(Unidade, Vinculo.unidade_id == Unidade.id)
                .order_by(desc(Ferias.fim_aquisitivo))
                .all()
            )
        
        data = {"servidores": [dict(row._mapping) for row in resultados]}
        
        return {
            "status": "success",
            "message": "Dados do servidor encontrados com sucesso.",
            "dados_servidor": data,
        }
    
    except Exception as e:
        logging.error(f"Erro ao buscar dados do servidor pelo CPF: {e}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro interno ao buscar dados do servidor."}
    
def buscar_dados_ferias_por_processo_service(processo):
    """ 
    Busca as informações do vinculo de acordo com o numero do processo
    """
    try:
        response = requests_session.get(
            f"{os.getenv('API_BASE_URL')}/api/sistema_de_ferias/buscar_dados_ferias_por_processo",
            params={"processo": processo},
        )
    
        response.raise_for_status()
        # Armazena os dados da resposta
        data = response.json()
        
        # Return the parsed data
        return data
    
    except Exception as e:
        logging.error(f"Erro ao buscar ocorrências por vínculo: {str(e)}\n{traceback.format_exc()}")
        return {"status": "error", "message": "Erro ao buscar dados do modal."}, 500