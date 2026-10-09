"""
Leitura de SGDP_SISTEMA_ACESSOS_PERFIS.

O Portal consulta esta tabela para montar o select, nomear a coluna
e recusar um nível que o sistema não lista. Sistema sem linha continua
na escada genérica de SGDP_SISTEMA_ACESSOS_NIVEIS_ACESSOS.
"""

from sqlalchemy import and_, func

from app.models.sistema_de_acessos.Acesso import Acesso
from app.models.sistema_de_acessos.NivelAcesso import NivelAcesso
from app.models.sistema_de_acessos.PerfilAcesso import PerfilAcesso


def _sistema_id_int(sistema_id):
    try:
        return int(sistema_id)
    except (TypeError, ValueError):
        return None


def listar_perfis_do_sistema(sistema_id) -> list[dict]:
    """
    Perfis de um sistema, ordenados pelo id do nível.
    Lista vazia quando o sistema não tem linha.
    """
    sistema_id_int = _sistema_id_int(sistema_id)
    if sistema_id_int is None:
        return []

    linhas = (
        PerfilAcesso.query
        .filter(PerfilAcesso.sistema_id == sistema_id_int)
        .order_by(PerfilAcesso.nivel_acesso_id.asc())
        .all()
    )
    return [
        {"id": linha.nivel_acesso_id, "rotulo": linha.rotulo}
        for linha in linhas
    ]


def listar_perfis_agrupados() -> dict[str, list[dict]]:
    """Mapa sistema_id → perfis, para o modal reconstruir o select sem nova ida ao banco."""
    linhas = (
        PerfilAcesso.query
        .order_by(PerfilAcesso.sistema_id.asc(), PerfilAcesso.nivel_acesso_id.asc())
        .all()
    )
    agrupados: dict[str, list[dict]] = {}
    for linha in linhas:
        chave = str(linha.sistema_id)
        agrupados.setdefault(chave, []).append({
            "id": linha.nivel_acesso_id,
            "rotulo": linha.rotulo,
        })
    return agrupados


def rotulo_do_nivel(sistema_id, nivel_acesso_id) -> str | None:
    """Rótulo do par sistema + nível. None quando não há linha."""
    sistema_id_int = _sistema_id_int(sistema_id)
    try:
        nivel_id = int(nivel_acesso_id)
    except (TypeError, ValueError):
        return None
    if sistema_id_int is None:
        return None

    perfil = (
        PerfilAcesso.query
        .filter(
            PerfilAcesso.sistema_id == sistema_id_int,
            PerfilAcesso.nivel_acesso_id == nivel_id,
        )
        .first()
    )
    if not perfil:
        return None
    return perfil.rotulo


def nivel_pode_ser_gravado(sistema_id, nivel_acesso_id) -> bool:
    """
    Sistema com ao menos um perfil: só aceita um id dessa lista.
    Sistema sem linha: qualquer id, como antes.
    """
    perfis = listar_perfis_do_sistema(sistema_id)
    if not perfis:
        return True
    try:
        nivel_id = int(nivel_acesso_id)
    except (TypeError, ValueError):
        return False
    return any(perfil["id"] == nivel_id for perfil in perfis)


def aplicar_join_perfil(query):
    """Liga o acesso ao perfil do mesmo sistema e do mesmo nível, se existir."""
    return query.outerjoin(
        PerfilAcesso,
        and_(
            PerfilAcesso.sistema_id == Acesso.sistema_id,
            PerfilAcesso.nivel_acesso_id == Acesso.nivel_acesso_id,
        ),
    )


def nome_do_nivel_na_listagem():
    """Rótulo do perfil quando existe; senão a descrição global do nível."""
    return func.coalesce(PerfilAcesso.rotulo, NivelAcesso.descricao)
