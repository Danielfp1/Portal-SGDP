# Imports padrão
import os
import requests
from datetime import datetime, timezone
from dateutil import parser
import logging
import unicodedata

# Imports locais
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.utils.sei_API_utils import requisicao_incluir_parecer, requisicao_consultar_processo, requisicao_reabrir_processo, requisicao_incluir_documento_bloco, requisicao_enviar_processo
from app.services.sistema_de_gratificacao_de_formacao_avancada.sistema_de_gratificacao_de_formacao_avancada import enviar_processo_analise_service

# Imports de terceiro

def normalizar_texto(texto):
    return unicodedata.normalize("NFKD", texto).encode("ASCII", "ignore").decode("utf-8").lower()

def gerar_parecer(data):
    """
    Função para gerar pareceres técnicos com base nos dados fornecidos.
    """
    educacao = ["educacao", "ensino"]
    educacao = [normalizar_texto(area) for area in educacao]

    for processo in data["data"]:
        try:
            # Pula processos já processados com sucesso
            if processo.get('respostaParecer') and "sucesso" in processo['respostaParecer'].lower():
                continue

            # Inicialização de variáveis principais
            dateObjReconhecimento = None     # Diploma nacional, normalmente None
            dateObjConclusao = parser.parse(processo['dataConclusaoGraduacao'])
            dataCorte = datetime(2024, 11, 11, tzinfo=timezone.utc)   # Data de publicação da nova lei
            novoModelo = False              # Modelo Antigo por padrão
            estrangeiro = False             # Nacional por padrão
            antesdepois = "anterior"
            areaConhecimento = normalizar_texto(processo['areaConhecimento'])

            # Ajustes de acordo com o tipo de diploma
            if processo['tipoDiploma'] == 'estrangeiro':
                estrangeiro = True
                dateObjReconhecimento = parser.parse(processo['dataReconhecimentoGraduacao'])

            # Áreas voltadas para educação/ensino
            if areaConhecimento in educacao:
                novoModelo = True
                educacao = "guarda relação com a área da educação"
            else:
                educacao = "guarda relação com a área de conhecimento e aprovação no concurso"
            
            # Definição do modelo e do "antes/depois" da legislação
            if estrangeiro:
                if dateObjReconhecimento > dataCorte:
                    novoModelo = True
                    antesdepois = "posterior"
            else:
                if dateObjConclusao > dataCorte:
                    novoModelo = True
                    antesdepois = "posterior"
            
            # Títulos e porcentagens
            if processo['porcentagem'] == '40%':
                titulo = 'Mestre(a)'
                titulo2 = 'Mestrado'
                porcentagem = "40% (quarenta por cento)"
            else:
                titulo = 'Doutor(a)'
                titulo2 = 'Doutorado'
                if processo['porcentagem'] == "10%":
                    porcentagem = "10%(dez por cento)"
                else:
                    porcentagem = "50% (cinquenta por cento)"
            
            # Decisão
            if processo['decisao'] == "favoravel":
                decisao = "favoravelmente"
                simnao = ""
            else:
                decisao = "contrariamente"
                simnao = "não"
            
            # ID da Comissão Especial de Avaliação de Títulos e Requisitos: SEDUC/CEAT-23073 
            # ID da SUPVF: 12482 !!! DEIXAR SUPVF POR ENQUANTO !!!
            idUnidade = '23073'
            unidades_enviar = []
            unidades_enviar.append(idUnidade)
            
            # Verifica se o processo está aberto
            response_consultar = requisicao_consultar_processo(idUnidade, processo['processo'], SinRetornarUnidadesProcedimentoAberto='S')
            aberto = False

            try:
                response_consultar_data = response_consultar.json()
                if response_consultar_data['status'] != 'error':
                    for unidade in response_consultar_data['data']['UnidadesProcedimentoAberto']:
                        if str(idUnidade) == unidade['Unidade']['IdUnidade']:
                            aberto = True
                            break
                    if not aberto:
                        response_reabrir = requisicao_reabrir_processo(idUnidade, processo['processo'])
                        response_reabrir_data = response_reabrir.json()
                        if response_reabrir_data['status'] == 'error':
                            if "não tramitou pela unidade" in response_reabrir_data['traceback']:
                                response_enviar = requisicao_enviar_processo(12482, processo['processo'], unidades_enviar)
                                response_enviar_data = response_enviar.json()
                                if response_enviar_data['status'] == 'error':
                                    raise Exception(f"Não foi possível tramitar processo na unidade {idUnidade}")

                # Tenta reabrir o processo se a unidade não estiver na lista de unidades abertas
                else:
                    if 'não possui acesso ao processo' in response_consultar_data['traceback']:
                        # Envia o processo da SUPFV para a CEAT:
                        response_enviar = requisicao_enviar_processo(12482, processo['processo'], unidades_enviar)
                        response_enviar_data = response_enviar.json()
                        if response_enviar_data['status'] == 'error':
                            raise Exception(f"Não foi possível enviar processo para a unidade {idUnidade}")
                    else:
                        raise Exception("Erro ao consultar processo via API")
                    
            except Exception as e:
                atualizar_registro(processo['id'], processo['processo'],  f"Falha ao reabrir processo no SEI: {e}")
                continue
            
            assunto = '<p class="Texto_Alinhado_Esquerda"> <b>Assunto: Gratificação de Formação Avançada</b></p>'
            # Lê o conteúdo do arquivo HTML e armazena em 'corpoTexto'
            with open(r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\templates-sei\corpoTexto_Parecer-Gratificacao.html", "r", encoding="utf-8") as f:
                corpoTexto = f.read()

            # Tira as quebras de linha (\n) da string
            corpoTexto = corpoTexto.replace("\n", "")
            while ("  " in corpoTexto):
                corpoTexto = corpoTexto.replace("  ", " ")
            
            # Remove trechos do texto conforme o modelo
            if novoModelo:
                trechos_remover = [
                    '<p class="Texto_Justificado_Recuo_Primeira_Linha">Portanto, manifesta-se @decisao@ à concessão da Gratificação de Formação Avançada, em nível de @titulo@, na razão de @porcentagem@ sobre o vencimento na referência ocupada pelo(a) servidor(a).</p>',
                    '<p class="Texto_Justificado_Recuo_Primeira_Linha">Nesse segmento, aplica-se o art. 3º, §1º, da Portaria n.º 594, de 03 de fevereiro de 2025 em que é aceito os diplomas de mestrado e doutorado nos moldes da Lei n.º 17.508, de 22 de dezembro de 2011, com certificado de conclusão até a data da publicação da Lei n.º 23.068, em 11 de novembro de 2024.</p>'
                    
                ]
            else:
                trechos_remover = [
                    '<p class="Texto_Justificado_Recuo_Primeira_Linha">Portanto, depreende-se que o título submetido à apreciação da Seduc, para fins de pleitear a Gratificação de Formação Avançada, <b>@simnao@ guarda relação com área da educação</b>,conforme estabelece a nova redação do artigo 63–D, da Lei n.º 13.909, de 25 de setembro de 2001, com alteração dada pela Lei n.º 23.068, de 11 de novembro de 2024, razão pela qual <b>manifesta-se @decisao@</b> à concessão da Gratificação de Formação Avançada, em nível de <b>@titulo@</b>, na razão de <b>@porcentagem@</b> sobre o vencimento na referência ocupada pelo(a) servidor(a).</p>'
                ]
            for trecho in trechos_remover:
                corpoTexto = corpoTexto.replace(trecho, "")

            if not estrangeiro:
                # Ajustes para diplomas nacionais
                corpoTexto = corpoTexto.replace("e o reconhecimento no Brasil em @data_reconhecimento@, ", "")
                corpoTexto = corpoTexto.replace("Carolina Bori", "Sucupira")
            
            # Substituição dos placeholders
            corpoTextoProcessado = corpoTexto.replace('@nome@', processo['nome'])
            corpoTextoProcessado = corpoTextoProcessado.replace('@CPF@', processo['cpf'])
            corpoTextoProcessado = corpoTextoProcessado.replace('@titulo@', titulo)
            corpoTextoProcessado = corpoTextoProcessado.replace('@nome_curso@', processo['curso'])
            corpoTextoProcessado = corpoTextoProcessado.replace('@programa_pos@', processo['programaPos'])
            corpoTextoProcessado = corpoTextoProcessado.replace('@titulo2@', titulo2)
            corpoTextoProcessado = corpoTextoProcessado.replace('@instituicao@', processo['instituicao'])
            corpoTextoProcessado = corpoTextoProcessado.replace('@area_conhecimento@', processo['areaConhecimento'])
            corpoTextoProcessado = corpoTextoProcessado.replace('@data_conclusao@', dateObjConclusao.strftime('%d/%m/%Y'))
            corpoTextoProcessado = corpoTextoProcessado.replace('@antesdepois@', antesdepois)
            corpoTextoProcessado = corpoTextoProcessado.replace('@simnao@', simnao)
            corpoTextoProcessado = corpoTextoProcessado.replace('@educacao@', educacao)
            corpoTextoProcessado = corpoTextoProcessado.replace('@decisao@', decisao)
            corpoTextoProcessado = corpoTextoProcessado.replace('@porcentagem@', porcentagem)
            corpoTextoProcessado = corpoTextoProcessado.replace('@data_reconhecimento@', dateObjReconhecimento.strftime('%d/%m/%Y') if dateObjReconhecimento else '')

            # Chama a API do SEI                         
            # Insere o parecer no SEI
            response_incluir = requisicao_incluir_parecer(idUnidade, processo['processo'], processo['nome'], assunto, corpoTextoProcessado)
            try:
                response_incluir_data = response_incluir.json()
                status_incluir = response_incluir_data.get("status", "").lower()

                if status_incluir in ["success", "sucesso"]:
                    idDocumento = response_incluir_data['data']['DocumentoFormatado']
                    continuar = atualizar_registro(
                        processo['id'],
                        processo['processo'],
                        "Documento gerado com sucesso",
                        idDocumento
                    )
                    if not continuar:
                        return {"status": "error", "message": "Erro ao atualizar registro na API"}
                else:
                    mensagem_erro = response_incluir_data.get("message", "Erro ao incluir documento no SEI.")
                    atualizar_registro(processo['id'], processo['processo'], mensagem_erro)
                    continue
            except Exception as e:
                atualizar_registro(processo['id'], processo['processo'], f"Ocorreu um erro ao inserir documento no SEI: {mensagem_erro}")
                continue
            
            # Inclui documento recém gerado no bloco
            # Gratificação de Formação Avançada - SUPFV: 1450436
            # Bloco de assinatura de pareceres: 1677109
            idBloco = '1677109'
            
            response_incluir_bloco = requisicao_incluir_documento_bloco(idUnidade, idBloco, idDocumento, "")
            
            try:
                response_incluir_bloco_data = response_incluir_bloco.json()
                status_incluir_bloco = response_incluir_bloco_data.get("status", "").lower()
                
                if status_incluir_bloco in ["success", "sucesso"]:
                    continuar = atualizar_registro(
                        processo['id'],
                        processo['processo'],
                        "Documento inserido no bloco com sucesso"
                    )
                    if not continuar:
                        return {"status": "error", "message": "Erro ao atualizar registro na API"}
                    
                else:
                    mensagem_erro = response_incluir_bloco_data.get("message", "Erro ao incluir documento no bloco.")
                    mensagem_erro = "Documento gerado; " + mensagem_erro
                    atualizar_registro(processo['id'], processo['processo'],  mensagem_erro)
                
                # Se já tiver a concessão, tenta enviar para análise
                if processo['respostaConcessao']:
                    if enviar_processo_analise_service(processo['id'], processo['processo']):
                        registrar_log("info", f'O processo {processo} de ID {id} foi encaminhado para análise.')
                
            except Exception as e:
                atualizar_registro(processo['id'], processo['processo'], f"Ocorreu um erro ao inserir documento no bloco: {e}")
                continue
            

        except Exception as e:
             # Atualiza o registro informando o erro ocorrido
            atualizar_registro(processo['id'], processo['processo'], "Não foi possível gerar documento. Verificar processo e caso necessário gerar novamente.")

            # Continua para o próximo registro
            continue

    # Se tudo ocorreu bem
    return {"status": "success", "message": "Automação concluída com sucesso!"}

    

def atualizar_registro(id: str, processo: str, resposta_sei_parecer: str, idDocumento: str = None):
    try:
        # Faz a requisição para a API informando a resposta da automação
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/resposta_automacao', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "resposta_sei": resposta_sei_parecer,
            "automacao": "parecer",
            "idDocumento": idDocumento
        })

        # Pega a resposta da requisição
        data = response.json()
        
        # Verifica se deu certo
        if(data['status'] == "error"):
            logging.error(f'{data["message"]} - {data["traceback"]}')
            return False
        
        # Registra o log 
        if "sucesso" in resposta_sei_parecer:
            registrar_log('info', f'Foi gerado o parecer do processo {processo} de ID {id}.')

        return True
            
    except Exception as e:
        pass
