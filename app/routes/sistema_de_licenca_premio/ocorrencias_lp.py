# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import json
import logging
import os
import traceback
from datetime import datetime

from flask import flash, jsonify, render_template, request, send_file, session, url_for
from werkzeug.utils import secure_filename

from app.routes.sistema_de_licenca_premio.sistema_de_licenca_premio import sistema_de_licenca_premio_blueprint
from app.services.sistema_de_licenca_premio.cadastrar_ocorrencia_lp_rhnet import cadastrar_ocorrencia_lp_rhnet_service
from app.services.sistema_de_licenca_premio.webscrap_salis_lp import executar_webscrap_salis_individual_service
from app.services.sistema_de_licenca_premio.ocorrencias_lp import (
    buscar_dados_ranking_service,
    buscar_pdf_service,
    cadastrar_ocorrencia_manual_gevan_service,
    concluir_gefop_service,
    enviar_servidor_gefop_service,
    excluir_ocorrencia_manual_gevan_service,
    gerenciar_lock,
    get_ocorrencias_manuais_vinculo_service,
    get_ocorrencias_validadas_vinculo_service,
    marcar_sem_ocorrencias_service,
    validar_ocorrencia_vinculo_service,
    verificar_servidor_gevan_service,
)
from app.utils.acessos_utils import acesso_requerido, login_requerido
from app.utils.formatacoes_utils import formatar_cpf
from app.utils.pywebview_utils import abrir_janela_pdf
from ...services.sistema_de_licenca_premio.bot_ocorrencias_rhnet import portal_atualizar_ocorrencias_individual_service


def _normalizar_termo_busca_cpf(query: str | None) -> str | None:
    """Se a busca for um CPF (11 dígitos, com ou sem pontuação), formata como 000.000.000-00."""
    if not query:
        return query
    termo_limpo = query.strip()
    apenas_digitos = "".join(filter(str.isdigit, termo_limpo))
    if len(apenas_digitos) == 11 and all(c.isdigit() or c in ".- " for c in termo_limpo):
        return formatar_cpf(apenas_digitos)
    return termo_limpo


# Página GEVAN
@sistema_de_licenca_premio_blueprint.route("/cadastrar_ocorrencia_gevan", methods=["GET"])
@login_requerido()
def cadastrar_ocorrencia_gevan():
    # 1. Captura parâmetros da URL
    query = request.args.get("query", default=None, type=str)
    cre_id = request.args.get("cre_id", default=None, type=str)
    cargo = request.args.get("cargo", default=None, type=str)
    page = request.args.get("page", default=1, type=int)
    sort = request.args.get("sort", default="posicao_rank", type=str)
    order = request.args.get("order", default="asc", type=str)

    status_lock = request.args.get("status_lock", default="todos")
    usuario_id_logado = session.get("usuario", {}).get("id")

    # CORREÇÃO: A chave foi alterada de "termo_busca" para "termo"
    payload = {
        "termo": _normalizar_termo_busca_cpf(query),
        "apenas_verificados": False,
        "sort_column": sort,
        "sort_order": order,
        "cre_id": cre_id,
        "cargo": cargo,
        "usuario_id_logado": usuario_id_logado,
        "status_lock": status_lock,
        "page": page
    }

    # 2. Busca na API só a página pedida, já filtrada e ordenada
    resultado = buscar_dados_ranking_service(payload)

    return render_template(
        "sistema_de_licenca_premio/cadastrar_ocorrencia_gevan/cadastrar_ocorrencia_gevan.html",
        hide_btn_voltar=True,
        dados=resultado.get("data", []),
        total=resultado.get("total", 0),
        paginas=resultado.get("pages", 1),
        pagina_atual=resultado.get("page", page),
        query=query,
        cres=resultado.get("cres", []),
        cargos=resultado.get("cargos", []),
        selected_cre=cre_id,
        selected_cargo=cargo,
        sort_column=sort,
        sort_order=order,
        usuario_id_logado=usuario_id_logado,
        status_lock=status_lock
    )

# @sistema_de_licenca_premio_blueprint.route("get_ocorrencias_vinculo", methods=["POST"])
# @login_requerido()
# @acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista")
# def portal_get_ocorrencias_vinculo():
#     try:
#         data = request.get_json()
        
#         # Chama a API
#         response = get_ocorrencias_vinculo_service(data)
#         try:
#             return jsonify(response.json()), response.status_code
#         except:
#             return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
#     except Exception as e:
#         return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/verificar_servidor_gevan", methods=["POST"])
@login_requerido()
def verificar_servidor_gevan():
    try:
        data = request.get_json()
        
        # Chama a API
        response = verificar_servidor_gevan_service(data)
        try:
            return jsonify(response.json()), response.status_code
        except:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# Repositório dos pdfs temporários
BASE_PATH_PDFS = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Licença-Prêmio\pdfs_gevan"

@sistema_de_licenca_premio_blueprint.route("/cadastrar_ocorrencia_manual_gevan", methods=["POST"])
@login_requerido()
def cadastrar_ocorrencia_manual_gevan():
    try:
        vinculo_id = request.form.get("vinculo_id")
        ocorrencias_json = request.form.get("ocorrencias")
        usuario_id = session.get("usuario", {}).get("id")

        if not vinculo_id or not ocorrencias_json:
            return jsonify({"status": "error", "message": "Dados incompletos"}), 400

        ocorrencias = json.loads(ocorrencias_json)
        
        pasta_vinculo = os.path.join(BASE_PATH_PDFS, str(vinculo_id))
        if not os.path.exists(pasta_vinculo):
            os.makedirs(pasta_vinculo)

        # O LOOP DEVE ENVOLVER TODA A LÓGICA DE ARQUIVO
        for oc in ocorrencias:
            idx = oc.get('temp_index') # Aqui oc é definido pelo loop
            
            # Buscamos o arquivo usando o índice que veio do JS
            chave_arquivo = f'arquivo_pdf_{idx}'
            arquivo = request.files.get(chave_arquivo)
            
            if arquivo:
                nome_seguro = secure_filename(arquivo.filename)
                timestamp = datetime.now().strftime('%Y%m%d%H%M%S%f')
                nome_final = f"{timestamp}_{nome_seguro}"
                caminho_final_no_z = os.path.join(pasta_vinculo, nome_final)
                
                arquivo.save(caminho_final_no_z)
                
                # Injetamos o caminho no dicionário da ocorrência atual
                oc['caminho_pdf_individual'] = caminho_final_no_z
            else:
                oc.pop('caminho_pdf_individual', None)

        # Agora enviamos a lista 'ocorrencias' (que já contém os caminhos injetados) para a API
        payload = {
            "vinculo_id": vinculo_id,
            "ocorrencias": ocorrencias,
            "usuario_id": usuario_id
        }
        
        response = cadastrar_ocorrencia_manual_gevan_service(payload)
        return jsonify(response.json()), response.status_code

    except Exception as e:
        # Se o erro 'oc' aparecer aqui no log, é porque ele falhou dentro do loop
        print(f"Erro no processamento: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500
    
@sistema_de_licenca_premio_blueprint.route("/enviar_servidor_gefop", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista")
def enviar_servidor_gefop():
    try:
        data = request.get_json()
        
        # Chama a API
        response = enviar_servidor_gefop_service(data)
        try:
            return jsonify(response.json()), response.status_code
        except:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/controle_lock_vinculo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista")
def controle_lock_vinculo():
    try:
        data = request.get_json()
        
        # Uso do .get() para evitar KeyError caso a sessão expire ou mude
        data['usuario_id'] = session.get("usuario", {}).get("id")
        data['usuario_nome'] = session.get("servidor", {}).get("nome")

        if not data['usuario_id']:
            return jsonify({"status": "error", "message": "Sessão expirada. Faça login novamente."}), 401

        response = gerenciar_lock(data)
        
        # Tenta extrair o JSON da resposta da API
        try:
            api_data = response.json()
        except:
            # Se a API retornar algo que não é JSON (como um erro 405 ou 500 bruto)
            return jsonify({"status": "error", "message": f"Erro na API ({response.status_code})"}), response.status_code

        return jsonify(api_data), response.status_code

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/excluir_ocorrencia_manual_gevan", methods=["POST"])
@login_requerido()
def excluir_ocorrencia_manual_gevan():
    try:
        data = request.get_json()
        ocorrencia_id = data.get("id")
        usuario_id = session.get("usuario", {}).get("id")

        if not ocorrencia_id:
            return jsonify({"status": "error", "message": "ID da ocorrência não fornecido"}), 400

        payload = {
            "id": ocorrencia_id,
            "usuario_id": usuario_id
        }
        
        # Dispara o service que faz o request para a sua API
        response = excluir_ocorrencia_manual_gevan_service(payload) 
        return jsonify(response.json()), response.status_code

    except Exception as e:
        print(f"Erro ao excluir ocorrência: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

# Sem Ocorrências
@sistema_de_licenca_premio_blueprint.route("/marcar_sem_ocorrencias", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista")
def marcar_sem_ocorrencias():
    try:
        data = request.get_json()

        # Chama a API
        response = marcar_sem_ocorrencias_service(data)
        
        try:
            return jsonify(response.json()), response.status_code
        except Exception as e:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
            
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# Página GEFOP
@sistema_de_licenca_premio_blueprint.route("/cadastrar_ocorrencia_gefop", methods=["GET"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista 2")
def cadastrar_ocorrencia_gefop():
    # 1. Captura parâmetros da URL
    query = request.args.get("query", default=None, type=str)
    cre_id = request.args.get("cre_id", default=None, type=str)
    page = request.args.get("page", default=1, type=int)
    sort = request.args.get("sort", default="posicao_rank", type=str)
    order = request.args.get("order", default="asc", type=str)

    usuario_id_logado = session.get("usuario", {}).get("id")

    payload = {
        "termo": _normalizar_termo_busca_cpf(query),
        "apenas_verificados": True,  # Diferencial da página GEFOP
        "sort_column": sort,
        "sort_order": order,
        "cre_id": cre_id,
        "usuario_id_logado": usuario_id_logado,
        "page": page,
    }

    # 2. Busca na API só a página pedida, já filtrada e ordenada
    try:
        resultado = buscar_dados_ranking_service(payload)
    except Exception:
        resultado = {"status": "error"}

    if resultado.get("status") != "success":
        flash(resultado.get("message") or "Erro ao buscar os servidores verificados.", "error")

    return render_template(
        "sistema_de_licenca_premio/cadastrar_ocorrencia_gefop/cadastrar_ocorrencia_gefop.html",
        hide_btn_voltar=True,
        dados=resultado.get("data", []),
        total=resultado.get("total", 0),
        paginas=resultado.get("pages", 1),
        pagina_atual=resultado.get("page", page),
        query=query,
        cres=resultado.get("cres", []),
        selected_cre=cre_id,
        sort_column=sort,
        sort_order=order,
        usuario_id_logado=usuario_id_logado
    )

@sistema_de_licenca_premio_blueprint.route("/get_ocorrencias_manuais_vinculo", methods=["POST"])
@login_requerido()
def portal_get_ocorrencias_manuais_vinculo():
    try:
        data = request.get_json()
        
        # Chama a API
        response = get_ocorrencias_manuais_vinculo_service(data)
        try:
            return jsonify(response.json()), response.status_code
        except:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/cadastrar_ocorrencia_lp_rhnet", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista 2")
def portal_cadastrar_ocorrencia_lp_rhnet():
    try:
        data = request.get_json()
        
        # O serviço agora retorna um DICT diretamente
        resultado = cadastrar_ocorrencia_lp_rhnet_service(data)
        
        if not resultado:
            return jsonify({"status": "error", "message": "Erro desconhecido no serviço Selenium"}), 500

        return jsonify(resultado), 200

    except Exception as e:
        logging.error('Erro ao cadastrar as ocorrências no RHNet: ' + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "message": "Erro ao cadastrar as ocorrências no RHNet."}), 500

@sistema_de_licenca_premio_blueprint.route("/ver_pdf_gevan/<int:id_afastamento>")
@login_requerido()
def ver_pdf_gevan(id_afastamento):
    try:
        response = buscar_pdf_service(id_afastamento)
        if response.status_code != 200:
            return "Erro ao localizar metadados do arquivo", 404
        
        dados = response.json()
        caminho_no_servidor = dados.get('caminho')

        if not caminho_no_servidor or not os.path.exists(caminho_no_servidor):
            return "Arquivo físico não encontrado no diretório do Portal.", 404

        return send_file(
            caminho_no_servidor,
            mimetype='application/pdf',
            as_attachment=False
        )
    except Exception as e:
        return f"Erro interno: {str(e)}", 500

@sistema_de_licenca_premio_blueprint.route("/abrir_janela_pdf_gevan/<int:id_afastamento>", methods=["POST"])
@login_requerido()
def abrir_janela_pdf_gevan(id_afastamento):
    """
    Abre o PDF da GEVAN (rota ver_pdf_gevan) numa janela própria do PyWebView, que pode ir para outro monitor.
    Usada pela GEFOP e pela GEVAN no Portal instalado; no navegador o JavaScript abre um popup.

    Returns:
        JSON: "aberta" é False quando não existe janela do PyWebView (navegador).
    """

    try:
        url = url_for("sistema_de_licenca_premio.ver_pdf_gevan", id_afastamento=id_afastamento, _external=True)

        if not abrir_janela_pdf(url):
            return jsonify({"status": "error", "aberta": False, "message": "A janela do PDF só abre no Portal instalado."}), 200

        return jsonify({"status": "success", "aberta": True}), 200

    except Exception as e:
        logging.error('Erro ao abrir a janela do PDF: ' + str(e) + '\n' + traceback.format_exc())
        return jsonify({"status": "error", "aberta": False, "message": "Não foi possível abrir a janela do PDF."}), 500

@sistema_de_licenca_premio_blueprint.route("/concluir_gefop")
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista 2")
def concluir_gefop():
    try:
        data = request.get_json()
        
        # Chama a API
        response = concluir_gefop_service(data)
        try:
            return jsonify(response.json()), response.status_code
        except:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/get_ocorrencias_validadas_vinculo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista 2")
def portal_get_ocorrencias_validadas_vinculo():
    try:
        data = request.get_json()
        
        # Chama a API
        response = get_ocorrencias_validadas_vinculo_service(data)
        try:
            return jsonify(response.json()), response.status_code
        except:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@sistema_de_licenca_premio_blueprint.route("/validar_ocorrencia_vinculo", methods=["POST"])
@login_requerido()
@acesso_requerido(sistema="Sistema de Licença Prêmio", descricao_nivel_minimo="Analista 2")
def portal_validar_ocorrencia_vinculo():
    try:
        data = request.get_json()
        
        # Chama a API
        response = validar_ocorrencia_vinculo_service(data)
        try:
            return jsonify(response.json()), response.status_code
        except:
            return jsonify({"status": "error", "message": "Erro na resposta da API"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@sistema_de_licenca_premio_blueprint.route("/executar_bot_salis_individual", methods=["POST"])
@login_requerido()
def portal_executar_bot_salis_individual():
    try:
        data = request.get_json() or {}
        cpf = data.get("cpf")
        vinculo_id = data.get("vinculo_id")
        usuario_id = session.get("usuario", {}).get("id") or 15

        if not cpf:
            return jsonify({"status": "error", "message": "CPF do servidor não informado."}), 400

        resultado = executar_webscrap_salis_individual_service(
            cpf=cpf,
            vinculo_id=int(vinculo_id) if vinculo_id else None,
            usuario_id=int(usuario_id),
        )

        status_code = 200 if resultado.get("status") in ("success", "warning") else 500
        return jsonify(resultado), status_code

    except Exception as e:
        logging.error("Erro ao executar robô SALIS individual: " + str(e) + "\n" + traceback.format_exc())
        return jsonify({"status": "error", "message": f"Erro ao executar robô SALIS: {str(e)}"}), 500


@sistema_de_licenca_premio_blueprint.route("/portal_executar_bot_rhnet_individual", methods=["POST"])
@login_requerido()
def portal_executar_bot_rhnet_individual():
    if request.method == "POST":
        request_data = request.get_json()
        cpf_servidor = request_data.get("cpf_servidor")
        vinculo_servidor = request_data.get("vinculo_servidor")

        response = portal_atualizar_ocorrencias_individual_service(cpf_servidor=cpf_servidor, vinculo_servidor=vinculo_servidor)

    else:
        return {"status": "error", "message": "Apenas requisições \"POST\" são permitidas para essa requisição.", "data": ""}, 405
    if response.get("status") != "success":
        return response, 500
    return response, 200
