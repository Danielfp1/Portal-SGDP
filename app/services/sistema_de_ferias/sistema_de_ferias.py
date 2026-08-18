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

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def buscar_processos_sei():
    """
    Service que faz a busca dos processos que estão na SUFOP
    """
    
    processos = ProcessosSEI.query.filter(ProcessosSEI.unidade == "SEDUC/SUFOP-06630", cast(ProcessosSEI.criado_em, Date) == '2026-08-13').all()

