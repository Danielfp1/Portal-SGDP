import traceback
import math
import os
import requests
from datetime import datetime
from sqlalchemy import or_, func 
from app.config.db import db
from app.config.requests import requests_session 

# Models
from app.models.base.ProcessosSEI import ProcessosSEI
from app.models.base.Servidor import Servidor
from app.models.base.Unidade import Unidade
from app.models.base.Vinculo import Vinculo
from app.models.base.Modulacao import Modulacao
from app.models.sistema_de_cadastro_de_processos.AssuntoUnidade import AssuntoUnidade

def _obter_sigla_sei_por_nome(nome_servidor, lista_sub_unidades):
    """
    Helper: Busca a Sigla SEI comparando o nome do servidor.
    Itera sobre TODAS as unidades vinculadas até encontrar o usuário.
    """
    try:
        nome_limpo = nome_servidor.strip().upper()

        # Itera sobre cada sub_unidade encontrada (ex: 'SEDUC/CLAP-18754', 'SEDUC/GEVAN-11158'...)
        for sub in lista_sub_unidades:
            
            # 1. Extrair ID da Unidade atual
            id_unidade_sei = None
            if "-" in sub:
                try:
                    part = sub.split("-")[-1]
                    if part.isdigit():
                        id_unidade_sei = part
                except:
                    continue
            
            if not id_unidade_sei:
                continue # Pula se não conseguir extrair ID desta unidade

            # 2. Chamada API para esta unidade específica
            api_url = "https://sgdp.educacao.go.gov.br/api/sei_api/listar_usuarios"
            
            payload = {
                "IdUnidade": id_unidade_sei,
                "IdUsuario": ''
            }

            # print(f"DEBUG: Consultando unidade SEI {id_unidade_sei} ({sub})...") # Descomente para ver cada tentativa
            try:
                response = requests_session.post(api_url, json=payload, timeout=5) # Timeout curto para não travar se forem muitas
                
                if response.ok:
                    data = response.json()
                    if data.get("status") == "success" and data.get("data"):
                        lista_usuarios = data["data"]
                        
                        # 3. Comparação
                        for usuario in lista_usuarios:
                            nome_sei = usuario.get("Nome", "").strip().upper()
                            sigla = usuario.get("Sigla")
                            
                            if nome_sei == nome_limpo:
                                return sigla # Retorna assim que encontrar!
            except Exception as req_err:
                print(f"DEBUG: Erro ao consultar unidade {id_unidade_sei}: {req_err}")
                continue

        print("DEBUG: Percorreu todas as unidades e não encontrou o usuário.")     
        return None

    except Exception as e:
        print(f"Erro ao buscar sigla SEI: {str(e)}")
        return None

    except Exception as e:
        print(f"Erro ao buscar sigla SEI: {str(e)}")
        return None

def listar_processos_por_unidade_e_atribuicao(servidor_id, page=1, per_page=15, search_query=None):
    """
    Lista processos filtrando por Unidade e Atribuição (Sigla SEI),
    apenas da DATA MAIS RECENTE disponível.
    """
    try:
        session = db.session
        
        # ======================================================================
        # 1. DADOS DO SERVIDOR (Nome e Unidade)
        # ======================================================================
        servidor = Servidor.query.get(servidor_id)
        if not servidor:
            return {"status": "error", "message": "Servidor não encontrado."}

        vinculo = Vinculo.query.filter(
            Vinculo.servidor_id == servidor_id, 
            or_(Vinculo.data_fim.is_(None), Vinculo.data_fim > datetime.now().date())
        ).first()

        if not vinculo:
            return {"status": "error", "message": "Servidor sem vínculo ativo."}

        unidade_obj = Unidade.query\
            .join(Modulacao, Modulacao.unidade_id == Unidade.id)\
            .filter(Modulacao.vinculo_id == vinculo.id)\
            .filter(or_(
                Modulacao.data_fim.is_(None), 
                Modulacao.data_fim > datetime.now().date()
            ))\
            .order_by(Modulacao.data_inicio.desc())\
            .first()

        if not unidade_obj:
            return {"status": "error", "message": "Servidor sem lotação (modulação) ativa definida."}

        # ======================================================================
        # 2. BUSCAR CÓDIGOS DAS UNIDADES
        # ======================================================================
        sub_unidades_query = session.query(AssuntoUnidade.sub_unidade)\
            .filter(AssuntoUnidade.unidade_id == unidade_obj.id)\
            .distinct()\
            .all()
        
        lista_codigos_sei = [row.sub_unidade for row in sub_unidades_query if row.sub_unidade]

        if not lista_codigos_sei:
            return {"status": "error", "message": f"Nenhuma unidade SEI vinculada à unidade {unidade_obj.nome_folha}."}

        # ======================================================================
        # 3. DESCOBRIR A SIGLA SEI (ATRIBUIÇÃO)
        # ======================================================================
        sigla_atribuicao = _obter_sigla_sei_por_nome(servidor.nome, lista_codigos_sei)

        # ======================================================================
        # 4. QUERY NA TABELA ProcessosSEI (COM FILTRO DE DATA)
        # ======================================================================
        
        # CHANGE 3: Find the most recent date in the table to avoid duplicates
        data_recente = session.query(func.max(ProcessosSEI.data)).scalar()
        
        if not data_recente:
            return {"status": "success", "processos": {"items": [], "total": 0, "pages": 0, "current_page": page}}

        query = session.query(ProcessosSEI)

        # CHANGE 4: Filter by the most recent date
        query = query.filter(ProcessosSEI.data == data_recente)

        # Filtro 1: Unidade
        query = query.filter(ProcessosSEI.unidade.in_(lista_codigos_sei))

        # Filtro 2: Atribuição
        if sigla_atribuicao:
            query = query.filter(ProcessosSEI.atribuicao == sigla_atribuicao)
        
        # Filtro de Busca
        if search_query:
            search = f"%{search_query}%"
            query = query.filter(or_(
                ProcessosSEI.processo.ilike(search),
                ProcessosSEI.interessados.ilike(search),
                ProcessosSEI.tipo.ilike(search),
                ProcessosSEI.observacao.ilike(search)
            ))

        # Ordenação e Paginação
        query = query.order_by(ProcessosSEI.data.desc())

        total = query.count()
        pages = math.ceil(total / per_page)
        
        if page < 1: page = 1
        if page > pages and pages > 0: page = pages

        offset = (page - 1) * per_page
        items_rows = query.offset(offset).limit(per_page).all()

        # Formatação
        items = []
        for row in items_rows:
            items.append({
                "processo_id": row.id, 
                "data_autuacao": row.data.strftime('%d/%m/%Y') if row.data else "-",
                "sub_unidade": row.unidade,
                "descricao": row.tipo,
                "numero_processo": row.processo,
                "interessados": row.interessados,
                "marcadores": row.marcadores,
                "observacao": row.observacao or ""
            })

        return {
            "status": "success",
            "processos": {
                "items": items,
                "total": total,
                "pages": pages,
                "current_page": page
            }
        }

    except Exception as e:
        error_msg = f"Erro ao listar processos: {str(e)}"
        print(traceback.format_exc())
        return {"status": "error", "message": error_msg}