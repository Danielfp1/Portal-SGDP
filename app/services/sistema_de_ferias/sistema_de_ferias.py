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
from sqlalchemy import cast, Date, func

# Imports locais
from app.config.requests import requests_session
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