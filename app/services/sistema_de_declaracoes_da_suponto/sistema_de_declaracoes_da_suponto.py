# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import traceback

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for

# Imports locais
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log

################################################################################################################################################################################################
# Serviços
################################################################################################################################################################################################

def inserir_declaracao_service(numero_processo, cpf_servidor, email):
    """
    Serviço para inserir uma declaração.
    """

    print("numero_processo: ", numero_processo)
    print("cpf_servidor: ", cpf_servidor)
    print("email: ", email)

    return {"status": "success", "message": "Declaração inserida com sucesso."}

def buscar_periodos_service(cpf_servidor):
    """
    Serviço para buscar os períodos de uma declaração.
    """
    
    return {"status": "success", "message": "Períodos encontrados com sucesso.", "periodos": [{"vinculo": "Vínculo 1", "cargo": "Cargo 1", "data_inicio": "2024-01-01", "data_fim": "2024-01-01"}, {"vinculo": "Vínculo 2", "cargo": "Cargo 2", "data_inicio": "2024-01-01", "data_fim": "2024-01-01"}]}