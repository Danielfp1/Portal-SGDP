from sqlalchemy import func
from sqlalchemy.orm import aliased

from app.config.config import db
from app.models.base.Cargo import Cargo
from app.models.base.CoordenacaoRegional import CoordenacaoRegional
from app.models.base.Funcao import Funcao
from app.models.base.Modulacao import Modulacao
from app.models.base.Referencia import Referencia
from app.models.base.Servidor import Servidor
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_cadastro_de_processos.ProcessosGoiasprev import ProcessosGoiasprev
from app.models.sistema_de_cadastro_de_processos.TabelaSuperintendente import TabelaSuperintendente


def _formatar_data(dt):
    if not dt:
        return None
    if hasattr(dt, "strftime"):
        return dt.strftime("%d/%m/%Y")
    return str(dt)


def obter_cre_usuario_logado(servidor_id=None, session_modulacao=None):
    """
    Identifica a CRE (Coordenação Regional de Educação) do usuário logado.
    Consulta primeiro a Modulação ativa/mais recente do servidor no banco,
    com fallback para a Unidade do Vínculo e, por fim, para a sessão.
    """
    if servidor_id:
        try:
            row_mod = (
                db.session.query(
                    CoordenacaoRegional.id.label("cre_id"),
                    CoordenacaoRegional.nome.label("cre_nome"),
                )
                .select_from(Modulacao)
                .join(Vinculo, Modulacao.vinculo_id == Vinculo.id)
                .join(Unidade, Modulacao.unidade_id == Unidade.id)
                .join(CoordenacaoRegional, Unidade.coordenacao_regional_id == CoordenacaoRegional.id)
                .filter(Vinculo.servidor_id == servidor_id)
                .order_by(
                    Modulacao.data_retirada.is_(None).desc(),
                    Modulacao.data_fim.is_(None).desc(),
                    Modulacao.id.desc(),
                )
                .first()
            )
            if row_mod and (row_mod.cre_id or row_mod.cre_nome):
                return {
                    "cre_id": row_mod.cre_id,
                    "cre_nome": (row_mod.cre_nome or "").strip() or None,
                }

            row_vinc = (
                db.session.query(
                    CoordenacaoRegional.id.label("cre_id"),
                    CoordenacaoRegional.nome.label("cre_nome"),
                )
                .select_from(Vinculo)
                .join(Unidade, Vinculo.unidade_id == Unidade.id)
                .join(CoordenacaoRegional, Unidade.coordenacao_regional_id == CoordenacaoRegional.id)
                .filter(Vinculo.servidor_id == servidor_id)
                .order_by(Vinculo.id.desc())
                .first()
            )
            if row_vinc and (row_vinc.cre_id or row_vinc.cre_nome):
                return {
                    "cre_id": row_vinc.cre_id,
                    "cre_nome": (row_vinc.cre_nome or "").strip() or None,
                }
        except Exception as e:
            print(f"[RelatorioGoiasprev] Erro ao consultar CRE do servidor {servidor_id}: {e}")

    if isinstance(session_modulacao, dict):
        unidade_sess = session_modulacao.get("unidade") or {}
        if isinstance(unidade_sess, dict):
            cre_obj = unidade_sess.get("coordenacao_regional") or {}
            cre_id = unidade_sess.get("coordenacao_regional_id") or (
                cre_obj.get("id") if isinstance(cre_obj, dict) else None
            )
            cre_nome = (
                cre_obj.get("nome")
                if isinstance(cre_obj, dict)
                else (cre_obj if isinstance(cre_obj, str) else None)
            )
            if cre_id or cre_nome:
                return {
                    "cre_id": cre_id,
                    "cre_nome": (cre_nome or "").strip() or None,
                }

    return {"cre_id": None, "cre_nome": None}


def buscar_dados_relatorio_goiasprev(
    servidor_id=None,
    is_desenvolvedor=False,
    referencia_id=None,
    session_modulacao=None,
):
    """
    Busca os processos na TabelaSuperintendente com:
      - unidade == 'gefop'
      - status in ('enviado_goiasprev', 'enviado_goiaspre')
    Retornando as colunas:
      PROCESSO, SERVIDOR, CPF, VÍNCULO, CARGO, CRE, LOTAÇÃO, FUNÇÃO
    Se o usuário não for Desenvolvedor (for Usuário), filtra apenas os registros
    da CRE correspondente ao usuário logado.
    """
    cre_usuario = obter_cre_usuario_logado(
        servidor_id=servidor_id,
        session_modulacao=session_modulacao,
    )

    if not is_desenvolvedor and not cre_usuario.get("cre_id") and not cre_usuario.get("cre_nome"):
        return []

    UnidadeVinculo = aliased(Unidade)
    CREVinculo = aliased(CoordenacaoRegional)

    query = (
        db.session.query(
            TabelaSuperintendente.id.label("superintendente_id"),
            TabelaSuperintendente.status.label("status"),
            TabelaSuperintendente.unidade.label("unidade_superintendente"),
            ProcessosGoiasprev.id.label("processo_gp_id"),
            ProcessosGoiasprev.processo.label("processo"),
            ProcessosGoiasprev.portaria.label("portaria"),
            ProcessosGoiasprev.data_publicacao.label("data_publicacao"),
            ProcessosGoiasprev.referencia_id.label("referencia_id"),
            Referencia.mes.label("ref_mes"),
            Referencia.ano.label("ref_ano"),
            Vinculo.id.label("vinculo_id"),
            Vinculo.vinculo.label("vinculo_matricula"),
            Servidor.id.label("servidor_id"),
            Servidor.nome.label("servidor_nome"),
            Servidor.cpf.label("cpf"),
            Cargo.descricao.label("cargo_descricao"),
            UnidadeVinculo.nome_analitico.label("vinc_nome_analitico"),
            UnidadeVinculo.nome_folha.label("vinc_nome_folha"),
            CREVinculo.id.label("vinc_cre_id"),
            CREVinculo.nome.label("vinc_cre_nome"),
        )
        .select_from(TabelaSuperintendente)
        .join(ProcessosGoiasprev, TabelaSuperintendente.processo_gp_id == ProcessosGoiasprev.id)
        .join(Vinculo, ProcessosGoiasprev.vinculo_id == Vinculo.id)
        .join(Servidor, Vinculo.servidor_id == Servidor.id)
        .outerjoin(Cargo, Vinculo.cargo_id == Cargo.id)
        .outerjoin(Referencia, ProcessosGoiasprev.referencia_id == Referencia.id)
        .outerjoin(UnidadeVinculo, Vinculo.unidade_id == UnidadeVinculo.id)
        .outerjoin(CREVinculo, UnidadeVinculo.coordenacao_regional_id == CREVinculo.id)
        .filter(
            func.lower(func.trim(TabelaSuperintendente.unidade)) == "gefop",
            func.lower(func.trim(TabelaSuperintendente.status)).in_(
                ["enviado_goiasprev", "enviado_goiaspre"]
            ),
        )
    )

    if referencia_id:
        try:
            query = query.filter(ProcessosGoiasprev.referencia_id == int(referencia_id))
        except (ValueError, TypeError):
            pass

    rows = query.order_by(TabelaSuperintendente.id.desc()).all()
    if not rows:
        return []

    vinculo_ids = list({r.vinculo_id for r in rows if r.vinculo_id is not None})
    modulacao_por_vinculo = {}

    if vinculo_ids:
        mod_rows = (
            db.session.query(
                Modulacao.id.label("modulacao_id"),
                Modulacao.vinculo_id.label("vinculo_id"),
                Modulacao.data_retirada.label("data_retirada"),
                Modulacao.data_fim.label("data_fim"),
                Funcao.descricao.label("funcao_descricao"),
                Unidade.nome_analitico.label("unidade_nome_analitico"),
                Unidade.nome_folha.label("unidade_nome_folha"),
                CoordenacaoRegional.id.label("cre_id"),
                CoordenacaoRegional.nome.label("cre_nome"),
            )
            .select_from(Modulacao)
            .outerjoin(Funcao, Modulacao.funcao_id == Funcao.id)
            .outerjoin(Unidade, Modulacao.unidade_id == Unidade.id)
            .outerjoin(CoordenacaoRegional, Unidade.coordenacao_regional_id == CoordenacaoRegional.id)
            .filter(Modulacao.vinculo_id.in_(vinculo_ids))
            .order_by(
                Modulacao.vinculo_id.asc(),
                Modulacao.data_retirada.is_(None).desc(),
                Modulacao.data_fim.is_(None).desc(),
                Modulacao.id.desc(),
            )
            .all()
        )
        for m in mod_rows:
            if m.vinculo_id not in modulacao_por_vinculo:
                modulacao_por_vinculo[m.vinculo_id] = m

    user_cre_id = cre_usuario.get("cre_id")
    user_cre_nome = (cre_usuario.get("cre_nome") or "").strip().lower()

    resultados = []
    for r in rows:
        mod = modulacao_por_vinculo.get(r.vinculo_id)

        cre_id = (mod.cre_id if mod and mod.cre_id is not None else r.vinc_cre_id)
        cre_nome = (
            (mod.cre_nome if mod and mod.cre_nome else None)
            or r.vinc_cre_nome
            or "-"
        )
        lotacao = (
            (mod.unidade_nome_analitico if mod and mod.unidade_nome_analitico else None)
            or (mod.unidade_nome_folha if mod and mod.unidade_nome_folha else None)
            or r.vinc_nome_analitico
            or r.vinc_nome_folha
            or "-"
        )
        funcao = (mod.funcao_descricao if mod and mod.funcao_descricao else None) or "-"
        cargo = r.cargo_descricao or "-"

        if not is_desenvolvedor:
            match_id = user_cre_id is not None and cre_id is not None and int(user_cre_id) == int(cre_id)
            match_nome = bool(user_cre_nome) and cre_nome.strip().lower() == user_cre_nome
            if not (match_id or match_nome):
                continue

        referencia_str = None
        if r.ref_mes is not None and r.ref_ano is not None:
            try:
                referencia_str = f"{int(r.ref_mes):02d}/{int(r.ref_ano)}"
            except (ValueError, TypeError):
                referencia_str = f"{r.ref_mes}/{r.ref_ano}"

        resultados.append(
            {
                "id": r.processo_gp_id,
                "superintendente_id": r.superintendente_id,
                "processo_gp_id": r.processo_gp_id,
                "processo": r.processo or "-",
                "servidor": r.servidor_nome or "-",
                "nome": r.servidor_nome or "-",
                "cpf": r.cpf or "-",
                "vinculo": r.vinculo_matricula if r.vinculo_matricula is not None else "-",
                "matricula": r.vinculo_matricula if r.vinculo_matricula is not None else "-",
                "cargo": cargo,
                "cre": cre_nome,
                "cre_id": cre_id,
                "lotacao": lotacao,
                "funcao": funcao,
                "portaria": r.portaria or "-",
                "data_publicacao": _formatar_data(r.data_publicacao) or "-",
                "referencia_id": r.referencia_id,
                "referencia": referencia_str or "-",
                "status": r.status or "enviado_goiasprev",
            }
        )

    return resultados
