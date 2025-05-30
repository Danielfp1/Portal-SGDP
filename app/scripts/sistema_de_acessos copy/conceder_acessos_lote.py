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
from sqlalchemy import func, or_

# Imports locais
from app.config.config import create_context
from app.config.db import db
from app.models.sistema_processo_seletivo_simplificado.ProcessoSeletivo import ProcessoSeletivo
from app.models.base.Municipio import Municipio
from app.models.sistema_processo_seletivo_simplificado.Inscricao import Inscricao
from app.utils.formatacoes_utils import remover_caracteres_especiais
from app.models.sistema_processo_seletivo_simplificado.Regiao import Regiao
from app.models.base.Funcao import Funcao
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.models.base.Modulacao import Modulacao
from app.models.sistema_de_acessos.Usuario import Usuario
from app.models.sistema_de_acessos.Sistema import Sistema
from app.models.sistema_de_acessos.NivelAcesso import NivelAcesso
from app.services.sistema_de_acessos.sistema_de_acessos import conceder_acesso_to_usuario
from app.models.sistema_de_acessos.Acesso import Acesso
from app.models.base.Unidade import Unidade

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

        # Busca o id do sistema
        sistema_id = Sistema.query.filter(Sistema.nome == "Sistema de Férias Coletivas").first().id
        nivel_acesso_id = NivelAcesso.query.filter(NivelAcesso.descricao == "Usuário").first().id

        # Busca todos os servidores na unidade especificada
        # servidores = Servidor.query\
        #     .join(Vinculo, Vinculo.servidor_id == Servidor.id)\
        #     .join(Modulacao, Modulacao.vinculo_id == Vinculo.id)\
        #     .join(Unidade, Unidade.id == Modulacao.unidade_id)\
        #     .join(Usuario, Usuario.servidor_id == Servidor.id)\
        #     .filter(
        #         Unidade.mdl == 10994,
        #         Modulacao.data_aparicao <= datetime.now(), or_(Modulacao.data_retirada.is_(None), Modulacao.data_retirada > datetime.now())).all()

        # Busca todos os servidores na função 
        servidores = Servidor.query\
            .join(Vinculo, Vinculo.servidor_id == Servidor.id)\
            .join(Modulacao, Modulacao.vinculo_id == Vinculo.id)\
            .join(Funcao, Funcao.id == Modulacao.funcao_id)\
            .join(Unidade, Unidade.id == Modulacao.unidade_id)\
            .join(Usuario, Usuario.servidor_id == Servidor.id)\
            .filter(
                Funcao.id == 80,
                Modulacao.data_aparicao <= datetime.now(), or_(Modulacao.data_retirada.is_(None), Modulacao.data_retirada > datetime.now())).all()

        # Concede acesso aos servidores que ainda não possuem acesso
        print(len(servidores))
        for servidor in servidores:
            acesso = Usuario.query\
                .join(Acesso, Acesso.usuario_id == Usuario.id)\
                .filter(Usuario.servidor_id == servidor.id, Acesso.sistema_id == sistema_id)\
                .first()
            if not acesso:
                result = conceder_acesso_to_usuario(servidor.cpf, sistema_id, nivel_acesso_id)
                print(f"{servidor.nome} - {servidor.cpf} - {result['message']}")

