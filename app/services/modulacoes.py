from flask_login import current_user

from app.models.Servidor import Servidor
from app.models.Vinculo import Vinculo
from app.models.Modulacao import Modulacao
from app.models.Funcao import Funcao
from app.models.Unidade import Unidade
from app.models.CoordenacaoRegional import CoordenacaoRegional
from app.models.Municipio import Municipio

def get_modulacoes():
    """
    Obtém as modulações do usuário atual, incluindo informações de vínculos, funções e unidades.

    Returns:
        list: Lista de modulações formatadas com informações detalhadas.
    """
    
    # Buscar todos os vínculos do servidor logado
    vinculos = Vinculo.query \
        .filter(Vinculo.servidor_id == current_user.id) \
        .all()
    
    # Buscar modulações, vinculando-as com diversas tabelas para trazer informações detalhadas
    modulacoes = Modulacao.query \
        .join(Vinculo, Modulacao.vinculo_id == Vinculo.id) \
        .join(Servidor, Vinculo.servidor_id == Servidor.id) \
        .join(Funcao, Modulacao.funcao_id == Funcao.id) \
        .join(Unidade, Modulacao.unidade_id == Unidade.id) \
        .join(CoordenacaoRegional, Unidade.coordenacao_regional_id == CoordenacaoRegional.id) \
        .join(Municipio, Unidade.municipio_id == Municipio.id) \
        .filter(Vinculo.servidor_id == current_user.id) \
        .with_entities(
            Vinculo.vinculo,
            Funcao.id.label("funcao_id"),
            Funcao.descricao.label("funcao_descricao"),
            CoordenacaoRegional.nome.label("unidade_coordenacao_regional"),
            Municipio.nome.label("unidade_municipio"),
            Unidade.mdl.label("unidade_mdl"),
            Unidade.inep.label("unidade_inep"),
            Unidade.nome_analitico.label("unidade_nome"),
            Unidade.caracteristica.label("unidade_caracteristica"),
            Modulacao.carga_horaria
        ) \
        .all()

    # Formatar os resultados em uma lista de dicionários
    modulacoes_formatadas = [
        {
            "vinculo": modulacao.vinculo,
            "funcao": {
                "id": modulacao.funcao_id,
                "descricao": modulacao.funcao_descricao
            },
            "unidade": {
                "coordenacao_regional": modulacao.unidade_coordenacao_regional,
                "municipio": modulacao.unidade_municipio,
                "mdl": modulacao.unidade_mdl,
                "inep": modulacao.unidade_inep,
                "nome": modulacao.unidade_nome,
                "caracteristica": modulacao.unidade_caracteristica
            },
            "carga_horaria": modulacao.carga_horaria
        }
        for modulacao in modulacoes
    ]

    return modulacoes_formatadas
