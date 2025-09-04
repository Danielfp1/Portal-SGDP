# Imports padrão
import os
import logging
import calendar
import locale
from datetime import datetime
from pathlib import Path
import time

# Imports de terceiro
from selenium.webdriver.common.by import By

# Imports locais
from app.config.requests import requests_session
from app.utils.formatacoes_utils import formatar_data_referencia
from app.utils.log_utils import registrar_log
from app.utils.selenium_utils import iniciar_chrome, switch_to_frame, click, find, click_on_invisible_element
from app.utils.sei_utils import realizar_login_with_credentials, trocar_unidade, verificar_por_aviso, assinar_documento, enviar_processo, link_documento, salvar_documento_pdf
from app.services.sistema_de_gratificacao_de_formacao_avancada.print_contracheque import tirar_print
from app.utils.sei_API_utils import requisicao_consultar_documento, requisicao_consultar_processo, requisicao_reabrir_processo, requisicao_incluir_anexo, requisicao_incluir_despacho


def gerar_despacho_sei(data):
    """
    Função para gerar despachos finais SEI com base nos dados fornecidos.
    """
    # Caminha para salvar o os documentos e prints
    caminho = r"Z:\SUPGDP\SISTEMA_SGDP\GRAT_FORMACAO_AVANCADA"   

    # Define a localidade para português do Brasil
    locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')
    
    # Inicia a lista de unidades
    unidades = []

    # Variável do dia atual
    hoje = datetime.now()
    mes = hoje.month
    ano = hoje.year
    dia = hoje.day

    # Se dia for maior que 24 leva em consideração a referência do prox mês
    if dia >= 24:
        if mes == 12:
            # Tratativa para aumentar o ano
            mes = 1
            ano += 1
        
        mes += 1

    # Define o nome do mês 
    mes = calendar.month_name[mes]
    
    # Define a unidade responsável pela inserção do documento
    idUnidade = "15916"
    
    # Inicia a instânia do driver (usa depois pra assinar e baixar)
    with iniciar_chrome() as driver:
        
        # Realiza o login no sei
        realizar_login_with_credentials(driver, os.getenv("USUARIO_SEI_SUPERINTENDENTE_SGDP"), os.getenv("SENHA_SEI_SUPERINTENDENTE_SGDP"))

        # Aguarda um momento
        time.sleep(1)
        
        # Fecha o aviso e tenta novamente
        verificar_por_aviso(driver)

        # Verifica a unidade e se necessário faz a troca
        if not driver.find_element(By.ID, "lnkInfraUnidade").get_attribute("textContent") == "SEDUC/SGDP-15916":
            trocar_unidade(driver, "SEDUC/SGDP-15916")

        for processo in data["data"]:
            
            # Controle dos prints
            tirarPrint = False
            vinculosPrint = []

            try:
                # Caso já tenha feito passa para o próximo
                if processo.get('respostaComunicado') and "sucesso" in processo['respostaComunicado']:
                    continue
                
                # Define algumas variáveis
                # Verifica a porcentagem para definir valores
                if processo['porcentagem'] == '40%':
                    titulo = 'mestrado'
                    porcentagem = "40% (quarenta por cento)"
                else:
                    titulo = 'Doutorado'
                    porcentagem = "50% (cinquenta por cento)"
                
                # Verifica se o tem mais de um vínculo
                if len(processo['vinculos']) > 1:
                    # Verifica se tem cargos diferentes e define o valor cargo
                    if processo['vinculos'][0]['cargo'] == processo['vinculos'][1]['cargo']:
                        cargo = processo['vinculos'][0]['cargo']
                    else:
                        cargo = processo['vinculos'][0]['cargo'] + " e " + processo['vinculos'][1]['cargo']

                    # Verifica se tem mais de uma lotação e define as unidades 
                    if processo['vinculos'][0]['mdl_superior'] == processo['vinculos'][1]['mdl_superior']:
                        unidades = [f'{processo['vinculos'][0]['mdl_superior']:05}']
                    else:
                        unidades = [f'{processo['vinculos'][0]['mdl_superior']:05}', f'{processo['vinculos'][1]['mdl_superior']:05}']
                    
                    # Define o vínculo
                    vinculo = str(processo['vinculos'][0]['vinculo']) + " e " +  str(processo['vinculos'][1]['vinculo'])
                    
                else:
                    # Se só tem um vínculo, define o valor
                    vinculo = processo['vinculos'][0]['vinculo']
                    cargo = processo['vinculos'][0]['cargo']
                    unidades = [f'{processo['vinculos'][0]['mdl_superior']:05}']

                # Verifica se o processo está aberto
                response_consultar = requisicao_consultar_processo(idUnidade, processo['processo'], SinRetornarUnidadesProcedimentoAberto='S')
                aberto = False
                
                try:
                    response_consultar_data = response_consultar.json()
                    link_processo = response_consultar_data['data']['LinkAcesso']
                    for unidade in response_consultar_data['data']['UnidadesProcedimentoAberto']:
                        if str(idUnidade) == unidade['Unidade']['IdUnidade']:
                            aberto = True
                            break
                        
                    # Se não está aberto, ele reabre na unidade
                    if not aberto:
                        requisicao_reabrir_processo(idUnidade, processo['processo'])
                            
                except Exception as e:
                    atualizar_registro(processo['id'], processo['processo'],  f"Falha ao reabrir processo o SEI: {e}")
                    continue
                
                # Busca o link do documento de requerimento via API:            
                response_requerimento = requisicao_consultar_documento(idUnidade, processo['documentoRequerimento'])
                response_requerimento_data = response_requerimento.json()
                if not response_requerimento_data['data']:
                    raise Exception("Erro: Não foi possível obter o link do documento de concessao no SEI.")
                link_requerimento = response_requerimento_data['data']['LinkAcesso']
                tag_requerimento = f'<a target="_blank" rel="noopener noreferrer" href="{link_requerimento}">{processo['documentoRequerimento']}</a>'
                
                
                #=======================================================================================================
                # 
                if processo['decisao'] == "favoravel":
                    
                    # Percorre os vinculos
                    for vinculo in processo['vinculos']:
                        # Verifica se já possui o print para fazer a inclusão na arvore
                        if not os.path.exists(Path(rf"{caminho}\CONTRACHEQUES\{processo['referenciaPagamento']}\{processo['nome']}_{vinculo['vinculo']}.jpeg")):
                            # Adiciona o vinculo na lista
                            vinculosPrint.append({'nome': processo['nome'], 'cpf': processo['cpf'], 'vinculo': vinculo['vinculo'], 'ref_pagamento': processo['referenciaPagamento'], 'porcentagem': processo['porcentagem']})
                            tirarPrint = True

                    # Verifica se tem necessidade de tirar o print
                    if(tirarPrint): 
                        tirar_print(vinculosPrint)

                    for vinculo in processo['vinculos']:
                        # Recebe o mês de referência formatado
                        mes_ref = formatar_data_referencia(processo['referenciaPagamento'])
                        
                        # Insere o print do contracheque no processo
                        nomeArvore = f"Ocorrência Gratificação - {vinculo['vinculo']} - {mes_ref}"
                        caminhoArquivo = rf"{caminho}\CONTRACHEQUES\{processo['referenciaPagamento']}\{processo['nome']}_{vinculo['vinculo']}.jpeg"
                        
                        # Acessa o processo 
                        driver.get(link_processo)
                        
                        # Vai para o conteúdo padrão do navegador
                        driver.switch_to.default_content()
                        link_print = link_documento(driver, nome_documento=nomeArvore, exception=False)
                        
                        if not link_print:                    
                            resposta_anexo = requisicao_incluir_anexo(idUnidade, "R", processo['processo'], '14184', 'print_contracheque.jpg', nomeArvore,caminhoArquivo)
                            
                            resposta_anexo_data = resposta_anexo.json()
                            status_incluir_anexo = resposta_anexo_data.get("status", "").lower()
                            
                            # Se não der certo
                            if status_incluir_anexo not in ["success", "sucesso"]:
                                mensagem_erro = resposta_anexo_data.get("message", "Erro ao incluir print no processo.")
                                atualizar_registro(processo['id'], processo['processo'], mensagem_erro)
                                raise Exception(f"Erro ao incluir print no processo: {mensagem_erro}")
                            
                     # Lê o conteúdo do arquivo HTML e armazena em 'corpoTexto'
                    with open(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\templates-sei\corpoTexto_Despacho_Final-Gratificacao.html", "r", encoding="utf-8") as f:
                        corpoTexto = f.read()
                        
                    # Tira as quebras de linha (\n) da string
                    corpoTextoProcessado = corpoTexto.replace("\n", "")
                    
                    # Substitui os placeholders
                    corpoTextoProcessado = corpoTexto.replace("@nome@", processo['nome'])
                    corpoTextoProcessado = corpoTextoProcessado.replace("@cpf@", processo['cpf'])
                    corpoTextoProcessado = corpoTextoProcessado.replace("@cargo@", cargo)
                    corpoTextoProcessado = corpoTextoProcessado.replace("@link_requerimento@", tag_requerimento)
                    corpoTextoProcessado = corpoTextoProcessado.replace("@titulo@", titulo)
                    corpoTextoProcessado = corpoTextoProcessado.replace("@porcentagem@", porcentagem)
                    corpoTextoProcessado = corpoTextoProcessado.replace("@mes_ref@", mes_ref)
                    corpoTextoProcessado = corpoTextoProcessado.replace("@nome_unidade_superior@", processo['vinculos'][0]['nome_unidade_superior'])
                
                
                #===========================================================================================================
                # Se o processo for contrario,busca os documentos de concessao e parecer, e monta o despacho final contrario     
                else:            
                
                    # Busca os dados do documento de concessao via API:            
                    response_concessao = requisicao_consultar_documento(12482, processo['documentoConcessao'])
                    response_concessao_data = response_concessao.json()
                    if not response_concessao_data['data']:
                        raise Exception("Erro: Não foi possível obter os dados do documento de concessao no SEI.")
                    numero_concessao = response_concessao_data['data']['Numero']
                    link_concessao = response_concessao_data['data']['LinkAcesso']
                    tag_concessao = f'<a target="_blank" rel="noopener noreferrer" href="{link_concessao}">{processo['documentoConcessao']}</a>'
                    
                    # Busca os dados do documento de parecer via API:            
                    response_parecer = requisicao_consultar_documento(23073, processo['documentoParecer'])
                    response_parecer_data = response_parecer.json()
                    if not response_parecer_data['data']:
                        raise Exception("Erro: Não foi possível obter os dados do documento de parecer no SEI.")
                    numero_parecer = response_parecer_data['data']['Numero']
                    link_parecer = response_parecer_data['data']['LinkAcesso']
                    tag_parecer = f'<a target="_blank" rel="noopener noreferrer" href="{link_parecer}">{processo['documentoParecer']}</a>'
                    
                    # Lê o conteúdo do arquivo HTML para caso CONTRARIO e armazena em 'corpoTexto'
                    with open(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\templates-sei\corpoTexto_Despacho_Final-Gratificacao_Contrario.html", "r", encoding="utf-8") as f:
                        corpoTexto = f.read()
                        
                    # Tira as quebras de linha (\n) da string
                    corpoTextoProcessado = corpoTexto.replace("\n", "")
                    
                    # Substitui os placeholders
                    corpoTextoProcessado = corpoTextoProcessado.replace("@num_parecer@", numero_parecer)
                    corpoTextoProcessado = corpoTextoProcessado.replace("@link_parecer@", tag_parecer)
                    corpoTextoProcessado = corpoTextoProcessado.replace("@num_concessao@", numero_concessao)
                    corpoTextoProcessado = corpoTextoProcessado.replace("@link_concessao@", tag_concessao)
                    corpoTextoProcessado = corpoTextoProcessado.replace("@link_requerimento@", tag_requerimento)
                
                #=====================================================================================
                # Seta o campo de assunto e chama a API do SEI para incluir o despacho correspondente
                assunto = '<p class="Texto_Alinhado_Esquerda"> <b>Assunto: Gratificação de Formação Avançada</b></p>'
                response_incluir = requisicao_incluir_despacho(idUnidade, processo['processo'], processo['nome'], assunto, corpoTextoProcessado, "")
                try:
                    response_incluir_data = response_incluir.json()
                    status_incluir = response_incluir_data.get("status", "").lower()

                    if status_incluir in ["success", "sucesso"]:
                        continuar = atualizar_registro(
                            processo['id'],
                            processo['processo'],
                            "Documento gerado com sucesso"
                        )
                        link_despacho = response_incluir_data['data']['LinkAcesso']
                        if not continuar:
                            return {"status": "error", "message": "Erro ao atualizar registro na API"}
                    else:
                        mensagem_erro = response_incluir_data.get("message", "Erro ao incluir despacho no SEI.")
                        atualizar_registro(processo['id'], processo['processo'],  mensagem_erro)
                        continue
                except Exception as e:
                    atualizar_registro(processo['id'], processo['processo'], f"Ocorreu um erro ao inserir despacho no SEI: {mensagem_erro}")
                    continue
            
                # Acessa o processo 
                driver.get(link_despacho)
                
                # Vai para o conteúdo padrão do navegador
                driver.switch_to.default_content()
                
                # Assina o documento
                if processo['decisao'] == "favoravel":
                    assinar_documento(driver, "Superintendente", os.getenv("USUARIO_SEI_SUPERINTENDENTE_SGDP"), os.getenv("SENHA_SEI_SUPERINTENDENTE_SGDP"))
                else:
                    #botar a assinatura da Isaura e da Jaqueline aqui
                    pass

                # Define o caminho que será armazenado os despachos
                caminhoDespachos = os.path.join(caminho, "DESPACHOS", processo['referenciaPagamento'])
                
                driver.get(link_despacho)
                driver.switch_to.default_content()

                # Verifica e cria o diretório se não existir
                os.makedirs(caminhoDespachos, exist_ok=True)

                # Salva o PDF de concessão na devida pasta
                salvar_documento_pdf(driver, processo['documentoConcessao'], rf"{caminhoDespachos}\{processo['nome']}_{processo['cpf']}.pdf")

                # Se a unidade superior for o gabinete, encaminha para a lotação:
                if '00405' in unidades:
                    unidades.remove('00405')
                    unidades.append(processo['vinculos'][0]['mdl'])
                
                # Encaminha o processo para as demais unidades
                unidades.append('SEDUC/SUCA-06627')
                unidades.append('SEDUC/GEFOP-11159')
                
                enviar_processo(driver, unidades)

                # Atualiza o registro com o status de sucesso
                continuar = atualizar_registro(processo['id'], processo['processo'], "Documento gerado com sucesso")

                if not continuar:
                    return {"status": "error", "message": "Erro ao atualizar registro na API"}
                    
                
            except Exception as e:
                # Atualiza o registro informando o erro ocorrido
                atualizar_registro(processo['id'], processo['processo'], "Não foi possível gerar documento. Verificar processo e caso necessário gerar novamente.")
                
                # Continua para o próximo registro
                continue

    # Devolve a resposta para o back
    return {"status": "success", "message": "Automação concluida com sucesso!"}


def atualizar_registro(id: str, processo: str, resposta_comunicado: str):
    try:
        # Faz a requisição para a API informando a resposta da automação
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/resposta_automacao', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "resposta_sei": resposta_comunicado,
            "automacao": "comunicado"
        })

        # Pega a resposta da requisição
        data = response.json()
        
        # Verifica se deu certo
        if(data['status'] == "error"):
            logging.error(f'{data["message"]} - {data["traceback"]}')
            return False
        
        # Registra o log
        if "sucesso" in resposta_comunicado:
            registrar_log('info', f'Foi gerado o parecer do processo {processo} de ID {id}.')

        return True
            
    except Exception as e:
        return False
