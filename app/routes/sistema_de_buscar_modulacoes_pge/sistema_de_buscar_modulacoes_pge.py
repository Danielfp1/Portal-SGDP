# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import logging
import os
import traceback

# Imports de terceiros
from flask import Blueprint, flash, jsonify, redirect, request, render_template, session, url_for, send_file
from datetime import date
from flask import render_template, session
from app.config.requests import requests_session

# Imports locais
from app.utils.acessos_utils import get_nivel_acesso_usuario, acesso_requerido, login_requerido
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.services.sistema_de_buscar_modulacoes_pge.sistema_de_buscar_modulacoes_pge import consultar_vinculos_rhnet, baixar_modulacoes, criar_declaracao_service, consultar_modulacoes
from app.models.base.Funcao import Funcao

################################################################################################################################################################################################
# Blueprint
################################################################################################################################################################################################

sistema_de_buscar_modulacoes_pge_blueprint = Blueprint('sistema_de_buscar_modulacoes_pge', __name__)

################################################################################################################################################################################################
# Rotas
################################################################################################################################################################################################

@sistema_de_buscar_modulacoes_pge_blueprint.route("/")
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações PGE", descricao_nivel_minimo="Usuário")
def home_page():
    """
    Rota para a página inicial do Sistema de Buscar Modulações PGE.

    - / (GET) - Rota para a página inicial do Sistema de Buscar Modulações PGE.

    Returns:
        render_template: Template HTML da página inicial do Sistema de Buscar Modulações PGE.
    """
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")

    # Renderiza a página
    return render_template("sistema_de_buscar_modulacoes_pge/home/criar_declaracao.html", hide_btn_voltar=True, nivel_acesso=nivel_acesso)

@sistema_de_buscar_modulacoes_pge_blueprint.route("/buscar_modulacoes_pge")
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações PGE", descricao_nivel_minimo="Usuário")
def buscar_modulacoes_pge():
    """
    Rota para a página inicial do Sistema de Buscar Modulações PGE.

    - / (GET) - Rota para a página inicial do Sistema de Buscar Modulações PGE.

    Returns:
        render_template: Template HTML da página inicial do Sistema de Buscar Modulações PGE.
    """
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")
    # Busca os dados da URL
    cpf = request.args.get("cpf", default="", type=str) # Apenas para retornar o CPF já preenchido quando recarregar a página

    # Renderiza a página
    return render_template("sistema_de_buscar_modulacoes_pge/home/buscar_modulacoes_pge.html", cpf=cpf, hide_btn_voltar=True, nivel_acesso=nivel_acesso)

@sistema_de_buscar_modulacoes_pge_blueprint.route("/buscar_vinculos", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações PGE", descricao_nivel_minimo="Usuário")
def buscar_vinculos():
    """
    Rota para buscar vínculos.
    """

    # Busca os dados 
    cpf = request.json.get("cpf")

    # Busca os vínculos do servidor
    vinculos = consultar_vinculos_rhnet(cpf)

    # Retorna os vínculos
    return jsonify(vinculos)


@sistema_de_buscar_modulacoes_pge_blueprint.route("/buscar_modulacoes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações PGE", descricao_nivel_minimo="Usuário")
def buscar_modulacoes():
    """
    Rota para fazer download das modulações.
    """

    # Busca os dados
    vínculos = request.json.get("vínculos")

    # Faz o download das modulações
    filename = baixar_modulacoes(vínculos)

    # Retorna o sucesso
    return jsonify({"status": "success", "message": "Modulações baixadas com sucesso.", "filename": filename})


@sistema_de_buscar_modulacoes_pge_blueprint.route("/download_modulacoes", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações PGE", descricao_nivel_minimo="Usuário")
def download_modulacoes():
    """
    Rota para fazer o download das modulações encontradas.
    """

    # Busca os dados
    filename = request.form.get("filename")

    # Faz o download das modulações
    return send_file(filename, as_attachment=True)

# @sistema_de_buscar_modulacoes_pge_blueprint.route("/criar_declaracao")
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Buscar Modulações PGE", descricao_nivel_minimo="Usuário")
# def criar_declaracao():
#     """
#     Rota para a página para criar declaração no SEI via API do Sistema de Buscar Modulações PGE.

#     - / (GET) - Rota para a página inicial do Sistema de Declarações da SUPONTO.

#     Returns:
#         render_template: Template HTML da página inicial do Sistema de Buscar Modulações PGE.
#     """
#     nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")
#     # Busca os dados da URL
#     cpf = request.args.get("cpf", default="", type=str) # Apenas para retornar o CPF já preenchido quando recarregar a página

#     # Renderiza a página
#     return render_template("sistema_de_buscar_modulacoes_pge/home/criar_declaracao.html", cpf=cpf, hide_btn_voltar=True, nivel_acesso=nivel_acesso)

@sistema_de_buscar_modulacoes_pge_blueprint.route("/criar_declaracao")
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações PGE", descricao_nivel_minimo="Usuário")
def criar_declaracao():
    """
    Rota para a página para criar declaração no SEI via API do Sistema de Buscar Modulações PGE.
    - / (GET) - Rota para a página inicial do Sistema de Declarações da SUPONTO.
    Returns:
    render_template: Template HTML da página inicial do Sistema de Buscar Modulações PGE.
    """
    nivel_acesso = get_nivel_acesso_usuario("Sistema de Progressão Horizontal")
    # Busca os dados da URL
    cpf = request.args.get("cpf", default="", type=str) # Apenas para retornar o CPF já preenchido quando recarregar a página
    # Renderiza a página
    return render_template("sistema_de_buscar_modulacoes_pge/home/criar_declaracao.html", cpf=cpf, hide_btn_voltar=True, nivel_acesso=nivel_acesso)

@sistema_de_buscar_modulacoes_pge_blueprint.route("/criar_declaracao_action", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações PGE", descricao_nivel_minimo="Usuário")
def criar_declaracao_action():
    """
    Rota para criar declaração com dados completos
    """
    try:
        dados = request.get_json()
        
        nome_usuario_logado = obter_nome_usuario_logado()
        print(f"[DEBUG] Usuário logado: {nome_usuario_logado}")

        # ADICIONAR: Debug detalhado dos dados recebidos
        print(f"[DEBUG] === DEBUG DADOS RECEBIDOS NA ROTA ===")
        print(f"[DEBUG] Dados completos: {dados}")
        
        info_gerais = dados.get('informacoes_gerais', {})
        vinculos_automaticos = dados.get('vinculos_automaticos', [])
        vinculos_manuais = dados.get('vinculos_manuais', [])
        total_vinculos = dados.get('total_vinculos', 0)
        
        # ADICIONAR: Debug específico dos vínculos e funções
        print(f"[DEBUG] Info gerais: {info_gerais}")
        print(f"[DEBUG] Total vínculos automáticos: {len(vinculos_automaticos)}")
        print(f"[DEBUG] Total vínculos manuais: {len(vinculos_manuais)}")
        
        # DEBUG VÍNCULOS AUTOMÁTICOS
        for i, vinculo in enumerate(vinculos_automaticos):
            print(f"[DEBUG] Vínculo automático {i + 1}:")
            print(f"  - Número: {vinculo.get('vinculo')}")
            print(f"  - Tipo: {vinculo.get('tipo')}")
            print(f"  - Múltiplas funções: {vinculo.get('multiplas_funcoes')}")
            print(f"  - Total funções: {vinculo.get('total_funcoes')}")
            print(f"  - Array funcoes: {vinculo.get('funcoes')}")
            
            if vinculo.get('funcoes'):
                for j, funcao in enumerate(vinculo['funcoes']):
                    print(f"    Função {j + 1}:")
                    print(f"      - cod_funcao: '{funcao.get('cod_funcao', 'VAZIO')}'")
                    print(f"      - descricao_funcao: '{funcao.get('descricao_funcao', 'VAZIO')}'")
                    print(f"      - funcao_index: {funcao.get('funcao_index')}")
            else:
                print(f"    [ERRO] Nenhuma função no array!")
        
        # DEBUG VÍNCULOS MANUAIS
        for i, vinculo in enumerate(vinculos_manuais):
            print(f"[DEBUG] Vínculo manual {i + 1}:")
            print(f"  - Número: {vinculo.get('vinculo')}")
            print(f"  - Tipo: {vinculo.get('tipo')}")
            print(f"  - Período: {vinculo.get('periodo')}")
            print(f"  - Múltiplas funções: {vinculo.get('multiplas_funcoes')}")
            print(f"  - Total funções: {vinculo.get('total_funcoes')}")
            print(f"  - Array funcoes: {vinculo.get('funcoes')}")
            
            if vinculo.get('funcoes'):
                for j, funcao in enumerate(vinculo['funcoes']):
                    print(f"    Função {j + 1}:")
                    print(f"      - cod_funcao: '{funcao.get('cod_funcao', 'VAZIO')}'")
                    print(f"      - descricao_funcao: '{funcao.get('descricao_funcao', 'VAZIO')}'")
                    print(f"      - funcao_index: {funcao.get('funcao_index')}")
            else:
                print(f"    [ERRO] Nenhuma função no array!")
        
        # RESTO DA VALIDAÇÃO (manter como está)
        cpf = info_gerais.get('cpf', '').strip()
        nome_servidor = info_gerais.get('nome_servidor', '').strip()
        numero_processo = info_gerais.get('numero_processo', '').strip()
        id_unidade = info_gerais.get('id_unidade', '').strip()
        
        if not cpf or not nome_servidor:
            return jsonify({
                "status": "error",
                "message": "CPF e nome do servidor são obrigatórios"
            }), 400
        
        if not numero_processo:
            return jsonify({
                "status": "error",
                "message": "Número do processo é obrigatório"
            }), 400
        
        if len(numero_processo) != 15 or not numero_processo.isdigit():
            return jsonify({
                "status": "error",
                "message": "Número do processo deve ter exatamente 15 dígitos numéricos"
            }), 400
            
        if not id_unidade or not id_unidade.isdigit():
            return jsonify({
                "status": "error",
                "message": "ID da unidade é obrigatório e deve ser numérico"
            }), 400
        
        if total_vinculos == 0:
            return jsonify({
                "status": "error",
                "message": "É necessário ter pelo menos um vínculo para gerar a declaração"
            }), 400
        
        registrar_log("INFO", f"Iniciando geração de declaração para CPF: {cpf} - Processo: {numero_processo}")
        
        print(f"[DEBUG] Chamando service com dados completos...")
        print(f"[DEBUG] Dados que serão enviados: {dados}")
        
        resultado = criar_declaracao_service(dados,nome_usuario_logado)

        registrar_log("INFO", f"Declaração criada com sucesso - ID Documento: {resultado.get('id_documento', 'N/A')}")
        
        return jsonify({
            "status": "success", 
            "message": f"Declaração criada com sucesso no processo {numero_processo}!",
            "dados_processados": {
                "cpf": cpf,
                "nome": nome_servidor,
                "processo": numero_processo,
                "id_unidade": id_unidade,
                "total_vinculos": total_vinculos,
                "vinculos_automaticos": len(vinculos_automaticos),
                "vinculos_manuais": len(vinculos_manuais),
                "id_documento": resultado.get('id_documento'),
                "numero_documento": resultado.get('numero_documento')
            }
        })
        
    except Exception as e:
        error_msg = str(e)
        registrar_log("ERROR", f"Erro ao criar declaração: {error_msg}")
        print(f"[ERRO] Erro completo: {error_msg}")
        print(f"[ERRO] Traceback: {traceback.format_exc()}")
        
        return jsonify({
            "status": "error",
            "message": f"Erro ao criar declaração: {error_msg}"
        }), 500

def obter_nome_usuario_logado():
    """
    Obtém o nome completo do usuário logado
    """
    try:
        # OPÇÃO 1: Via session servidor
        if session.get("servidor") and session["servidor"].get("nome"):
            return session["servidor"]["nome"]
        
        # OPÇÃO 2: Via session usuario (se armazenado diferente)
        if session.get("usuario") and session["usuario"].get("nome"):
            return session["usuario"]["nome"]
            
        # OPÇÃO 3: Se tiver CPF na session, buscar via API
        if session.get("servidor") and session["servidor"].get("cpf"):
            cpf = session["servidor"]["cpf"]
            return buscar_nome_por_cpf(cpf)
            
        return "Usuário não identificado"
        
    except Exception as e:
        print(f"[ERRO] Erro ao obter nome do usuário: {str(e)}")
        return "Erro ao obter nome"
    
def buscar_nome_por_cpf(cpf):
    """
    Busca nome do servidor via API usando CPF
    """
    try:
        # Usar a mesma API que você já tem
        api_url = f"{os.getenv('API_BASE_URL')}/api/servidor/buscar_por_cpf"
        
        response = requests_session.get(
            api_url,
            params={"cpf": cpf}
        )
        
        if response.ok:
            data = response.json()
            if data.get("status") == "success" and data.get("servidor"):
                return data["servidor"].get("nome", "Nome não encontrado")
        
        return "Nome não encontrado"
        
    except Exception as e:
        print(f"[ERRO] Erro ao buscar nome por CPF: {str(e)}")
        return "Erro ao buscar nome"

def processar_vinculos_para_declaracao(vinculos_automaticos, vinculos_manuais):
    """
    Processa os vínculos automáticos e manuais para o formato esperado pela declaração
    """
    vinculos_processados = []
    
    # PROCESSAR VÍNCULOS AUTOMÁTICOS
    for vinculo in vinculos_automaticos:
        vinculo_processado = {
            'vinculo': vinculo.get('vinculo', ''),
            'cargo': vinculo.get('cargo', ''),
            'codigo_funcao': vinculo.get('cod_funcao', ''),
            'descricao_funcao': vinculo.get('descricao_funcao', ''),
            'data_inicio': vinculo.get('data_inicio', ''),
            'data_fim': vinculo.get('data_fim', ''),
            'periodo_formatado': vinculo.get('periodo', ''),
            'tipo': 'automatico'
        }
        vinculos_processados.append(vinculo_processado)
    
    # PROCESSAR VÍNCULOS MANUAIS
    for vinculo in vinculos_manuais:
        # Para vínculos manuais, precisamos parsear o período se necessário
        periodo = vinculo.get('periodo', '')
        data_inicio, data_fim = parsear_periodo_manual(periodo)
        
        vinculo_processado = {
            'vinculo': vinculo.get('vinculo', ''),
            'cargo': 'Vínculo Manual',  # Vínculos manuais não têm cargo específico
            'codigo_funcao': vinculo.get('cod_funcao', ''),
            'descricao_funcao': vinculo.get('descricao_funcao', ''),
            'data_inicio': data_inicio,
            'data_fim': data_fim,
            'periodo_formatado': periodo,
            'tipo': 'manual'
        }
        vinculos_processados.append(vinculo_processado)
    
    return vinculos_processados

def parsear_periodo_manual(periodo_str):
    """
    Tenta parsear o período manual no formato "01/01/2025 a 31/12/2025"
    Retorna tupla (data_inicio, data_fim)
    """
    try:
        if ' a ' in periodo_str:
            partes = periodo_str.split(' a ')
            data_inicio = partes[0].strip()
            data_fim = partes[1].strip() if len(partes) > 1 and partes[1].strip().lower() != 'atual' else ''
            return data_inicio, data_fim
        else:
            return periodo_str.strip(), ''
    except:
        return '', ''

@sistema_de_buscar_modulacoes_pge_blueprint.route("/buscar_funcoes", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações PGE", descricao_nivel_minimo="Usuário")
def buscar_funcoes():
    """
    Rota para buscar todas as funções da tabela SGDP_FUNÇÕES usando SQLAlchemy ORM
    """
    try:
        # Magistério
        query = Funcao.query.filter(Funcao.classificacao!='Administrativo')

        # Buscar TODAS as funções (incluindo inativas)
        funcoes_query = query.order_by(Funcao.id).all()

        # Converter para lista de dicionários
        funcoes = []
        for funcao in funcoes_query:
            # Verificar se a função está ativa
            is_ativa = True
            if funcao.data_fim_da_vigencia:
                from datetime import date
                is_ativa = funcao.data_fim_da_vigencia >= date.today()
            
            funcoes.append({
                'id': funcao.id,
                'descricao': funcao.descricao,
                'classificacao': funcao.classificacao,
                'ativa': is_ativa,
                'data_inicio_vigencia': funcao.data_inicio_da_vigencia.strftime('%d/%m/%Y') if funcao.data_inicio_da_vigencia else None,
                'data_fim_vigencia': funcao.data_fim_da_vigencia.strftime('%d/%m/%Y') if funcao.data_fim_da_vigencia else None
            })
        
        registrar_log("INFO", f"Busca de funções realizada com sucesso. {len(funcoes)} funções encontradas.")
        
        return jsonify({
            "status": "success",
            "funcoes": funcoes,
            "total": len(funcoes),
            "filtro": "Exceto Administrativo",
        })
        
    except Exception as e:
        registrar_log("ERROR", f"Erro ao buscar funções: {str(e)}")
        return jsonify({
            "status": "error",
            "message": f"Erro ao buscar funções: {str(e)}"
        }), 500


@sistema_de_buscar_modulacoes_pge_blueprint.route("/consultar_modulacoes_periodo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Buscar Modulações PGE", descricao_nivel_minimo="Usuário")
def consultar_modulacoes_periodo():
    """
    Rota para consultar modulações (com opção de teste)
    """
    try:
        print("[DEBUG] === DEBUG ROTA CONSULTAR MODULAÇÕES ===")
        
        dados = request.get_json()
        vinculo = dados.get('vinculo')
        
        if not vinculo:
            return jsonify({
                "status": "error",
                "message": "Dados do vínculo não fornecidos"
            }), 400
        
        print(f"[DEBUG] Vínculo: {vinculo}")
        
        vinculos_lista = [vinculo]
        
        # ESCOLHER: teste ou real
        # Para teste, descomente a linha abaixo:
        # funcoes_encontradas = testar_service_simplificado(vinculos_lista)
        
        # Para execução real:
        funcoes_encontradas = consultar_modulacoes(vinculos_lista)
        
        print(f"[DEBUG] Resultado: {funcoes_encontradas}")
        
        if isinstance(funcoes_encontradas, list):
            if len(funcoes_encontradas) > 0:
                return jsonify({
                    "status": "success",
                    "message": f"{len(funcoes_encontradas)} funções encontradas!",
                    "num_funcoes": len(funcoes_encontradas),
                    "funcoes": funcoes_encontradas,
                    "vinculo_original": vinculo
                })
            else:
                return jsonify({
                    "status": "warning", 
                    "message": "Nenhuma modulação encontrada para este período",
                    "num_funcoes": 0,
                    "funcoes": []
                })
        else:
            raise Exception(f"Formato de retorno inesperado: {type(funcoes_encontradas)}")
            
    except Exception as e:
        error_msg = str(e)
        print(f"[ERRO] ERRO: {error_msg}")
        import traceback
        print(f"[ERRO] Traceback: {traceback.format_exc()}")
        
        return jsonify({
            "status": "error",
            "message": f"Erro: {error_msg}"
        }), 500