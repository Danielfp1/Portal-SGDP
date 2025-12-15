# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import logging
import traceback

# Imports de terceiros
from flask import flash, redirect, request, url_for, render_template, session, jsonify

# Imports locais
from app.config.requests import requests_session
from app.models.base.Servidor import Servidor
from app.models.base.Endereco import Endereco
from app.models.base.Contato import Contato

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def buscar_dados_pessoais(cpf):
    """
    Função para buscar dados pessoais de acordo com o CPF
    """
    try:
        # Busca o servidor pelo CPF informado
        query = Servidor.query.filter(Servidor.cpf == cpf).first()

        # Caso não encontre o servidor
        if not query:
            return {"status": "success", "message": "Servidor não encontrado."}
        
        # Armazena o primeiro endereco encontrado
        endereco = query.enderecos[0]

        # Armazena todos os contatos encontrados
        contatos = query.contatos

        # Monta o dicionário com os dados pessoais
        dados_pessoais = {
            "nome": query.nome,
            "cpf": query.cpf,
            "sexo": query.sexo,
            "rg": query.rg,
            "data_nascimento": query.data_nascimento.strftime("%d/%m/%Y"),
            "endereco": {
                "logradouro": endereco.logradouro,
                "numero": endereco.numero,
                "bairro": endereco.bairro,
                "cidade": endereco.cidade,
                "estado": endereco.estado
            },
            "contatos": [{"tipo": contato.tipo_contato, "contato": contato.contato} for contato in contatos]
        }
        
        # Retorna os dados encontrados
        return {"status": "success", "message": "Dados pessoais encontrados com sucesso", "data": dados_pessoais}
    except Exception as e:
        
        logging.error(f"Erro ao buscar dados pessoais: {str(e)}")
        return {"status": "error", "message": "Erro ao buscar dados pessoais"}

    # Faz a requisição para a API
    response = requests_session.get(f"{os.getenv('API_URL')}/sistema_de_inclusao/buscar_dados_pessoais/{cpf}")

    # Retorna os dados da requisição
    return response.json()
    