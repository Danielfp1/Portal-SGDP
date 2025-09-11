# Imports padrão
import os
import logging
import calendar
import locale
import time
from datetime import datetime, timezone
from dateutil import parser

# Imports de terceiros

# Imports locais
from app.config.requests import requests_session
from app.utils.log_utils import registrar_log
from app.utils.sei_API_utils import requisicao_consultar_documento, requisicao_consultar_processo, requisicao_reabrir_processo, requisicao_incluir_despacho, requisicao_incluir_documento_bloco, enviar_processo_analise

def gerar_concessao(data):
    """
    Função para gerar pareceres técnicos com base nos dados fornecidos.
    """
    # Define a localidade para português do Brasil
    locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')

    # Variável do dia atual
    hoje = datetime.now()
    mes = hoje.month
    ano = hoje.year
    dia = hoje.day
    
    # Se dia for maior que 24 leva em consideração a referência do prox mês
    if dia >= 20:
        if mes == 12:
            # Tratativa para aumentar o ano
            mes = 1
            ano += 1
        
        mes += 1

    # Define o nome do mês 
    mes = calendar.month_name[mes]

    for processo in data["data"]:
        # Inicia a variável
        dateObjReconhecimento = None
        
        try:
            # Caso já tenha feito passa para o próximo
            if processo.get('respostaConcessao') and "sucesso" in processo['respostaConcessao']:
                continue

            # Define algumas variáveis
            dateObjConclusao = parser.parse(processo['dataConclusaoGraduacao']) # Converte a data que vem da requisição

            # Verifica o tipo do diploma
            if processo['tipoDiploma'] == 'estrangeiro':
                estrangeiro = True
                dateObjReconhecimento = parser.parse(processo['dataReconhecimentoGraduacao'])

            # Verifica a porcentagem para definir valores
            if processo['porcentagem'] == '40%':
                titulo = 'mestrado'
                titulo2 = 'MESTRADO'
                porcentagem = "40% (quarenta por cento)"
            else:
                titulo = 'Doutorado'
                titulo2 = 'DOUTORADO'

                if processo['porcentagem'] == '10%':
                    porcentagem = "10% (dez por cento)"
                else:
                    porcentagem = "50% (cinquenta por cento)"
            
            # Verifica se o tem mais de um vínculo
            if len(processo['vinculos']) > 1:
                # Verifica se tem cargos diferentes e define o valor cargo
                if processo['vinculos'][0]['cargo'] == processo['vinculos'][1]['cargo']:
                    cargo = processo['vinculos'][0]['cargo']
                else:
                    cargo = processo['vinculos'][0]['cargo'] + " e " + processo['vinculos'][1]['cargo']

                # Deifine o valor vinculo
                vinculo = str(processo['vinculos'][0]['vinculo']) + " e " +  str(processo['vinculos'][1]['vinculo'])
            else:
                vinculo = processo['vinculos'][0]['vinculo']
                cargo = processo['vinculos'][0]['cargo']
                
                
            # ID da Comissão Especial de Avaliação de Títulos e Requisitos: SEDUC/CEAT-23073 
            # ID da SUPVF: 12482 !!! DEIXAR SUPVF POR ENQUANTO !!!
            idUnidade = '12482'
            
            # Verifica se o processo está aberto
            response_consultar = requisicao_consultar_processo(idUnidade, processo['processo'], SinRetornarUnidadesProcedimentoAberto='S')
            aberto = False
             
            try:
                response_consultar_data = response_consultar.json()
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
            
            # Pega o corpo do assunto
            assunto = get_cabecalho(processo, titulo2, dateObjConclusao, dateObjReconhecimento= dateObjReconhecimento if dateObjReconhecimento else None)

            # Lê o conteúdo do arquivo HTML e armazena em 'corpoTexto'
            with open(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\templates-sei\corpoTexto_Concessao-Gratificacao.html", "r", encoding="utf-8") as f:
                corpoTexto = f.read()

            # Tira as quebras de linha (\n) da string
            corpoTexto = corpoTexto.replace("\n", "")
            
            # Gera uma tag a para o link do requerimento
            response_requerimento = requisicao_consultar_documento(idUnidade, processo['documentoRequerimento'])
            response_requerimento_data = response_requerimento.json()
            if response_requerimento_data['status'] == "error":
                raise Exception("Erro: Não foi possível obter o link do documento de requerimento no SEI.")
            link_requerimento = response_requerimento_data['data']['LinkAcesso']
            tag_requerimento = f'<a target="_blank" rel="noopener noreferrer" href="{link_requerimento}">{processo['documentoRequerimento']}</a>'

            # Substitui os dados pessoais
            corpoTextoProcessado = corpoTexto.replace("@nome@", processo['nome'])
            corpoTextoProcessado = corpoTextoProcessado.replace("@CPF@", processo['cpf'])
            corpoTextoProcessado = corpoTextoProcessado.replace("@vinculo@", str(vinculo))
            corpoTextoProcessado = corpoTextoProcessado.replace("@titulo@", titulo)
            corpoTextoProcessado = corpoTextoProcessado.replace("@cargo@", cargo)
            corpoTextoProcessado = corpoTextoProcessado.replace("@porcentagem@", porcentagem)
            corpoTextoProcessado = corpoTextoProcessado.replace("@link_requerimento@", tag_requerimento)

            if processo['decisao'] == "contraria":
                string_paragrafo_final = '<p class="Texto_Justificado_Recuo_Primeira_Linha">Ademais, encaminhem-se os autos à Coordenação Regional de Educação de Goiânia, a fim de cientificar o(a) servidor(a) do teor do Parecer Técnico <b>SEDUC/SUPVF-12482 Nº @num_parecer@/2025</b> (@link_parecer@) e do Despacho atual. E,  à Supervisão de Cadastro Ativo e Inativo - SUCA, para que os eventos: @link_requerimento@, @link_parecer@ e evento atual,  constantes no processo, sejam anexados aos assentamentos funcionais do(a) servidor(a) em epígrafe, via Sistema Gerenciador Eletrônico de Documentos - GED.</p><p class="Texto_Justificado_Recuo_Primeira_Linha">Por fim, ressalta-se que a ciência acima mencionada deverá ser materializada por meio da assinatura do(a) interessado(a) ou de seu procurador (a), devidamente datada, na qual fique evidenciada, de forma inequívoca, a sua notificação, conforme orientação da Procuradoria-Geral do Estado.</p><p class="Texto_Justificado_Recuo_Primeira_Linha">Após o ciente do(a) servidor(a), favor concluir o processo.</p>'
                corpoTextoProcessado = corpoTextoProcessado.replace("@paragrafo_final@", string_paragrafo_final)
                corpoTextoProcessado = corpoTextoProcessado.replace(", a partir de <b>01 de @mes_ref@ de @ano_ref@</b>.", ".")
                corpoTextoProcessado = corpoTextoProcessado.replace("deferimento", "<b>indeferimento</b>")
                corpoTextoProcessado = corpoTextoProcessado.replace("@resposta_comissao@", " não ")
                
                # Busca o link do documento de requerimento via API:            
                response_requerimento = requisicao_consultar_documento(idUnidade, processo['documentoRequerimento'])
                response_requerimento_data = response_requerimento.json()
                if response_requerimento_data['status'] == "error":
                    raise Exception("Não foi possível obter o link do requerimento.")
                link_requerimento = response_requerimento_data['data']['LinkAcesso']
                tag_requerimento = f'<a target="_blank" rel="noopener noreferrer" href="{link_requerimento}">{processo['documentoRequerimento']}</a>'
            
                # Busca os dados do documento de parecer via API:            
                response_parecer = requisicao_consultar_documento(23073, processo['documentoParecer'])
                response_parecer_data = response_parecer.json()
                if response_parecer_data['status'] == "error":
                    raise Exception("Não foi possível obter os dados do parecer.")
                numero_parecer = response_parecer_data['data']['Numero']
                link_parecer = response_parecer_data['data']['LinkAcesso']
                tag_parecer = f'<a target="_blank" rel="noopener noreferrer" href="{link_parecer}">{processo['documentoParecer']}</a>'

                # Substitui os placeholders de links
                corpoTextoProcessado = corpoTextoProcessado.replace("@num_parecer@", numero_parecer)
                corpoTextoProcessado = corpoTextoProcessado.replace("@link_parecer@", tag_parecer)
                corpoTextoProcessado = corpoTextoProcessado.replace("@link_requerimento@", tag_requerimento)
                
            else:
                string_paragrafo_final = '<p class="Texto_Justificado_Recuo_Primeira_Linha">Ademais, encaminhe-se à Superintendência de Gestão e Desenvolvimento de Pessoas - SGDP, para providências necessárias.</p><p class="Texto_Justificado_Recuo_Primeira_Linha">Após atendimento, encaminhem-se os autos à unidade de lotação do (a) servidor (a) para cientificá-lo (a) do deferimento de sua solicitação, bem como à Supervisão de Cadastros Ativos e Inativos - SUCA, para que este documento, seja anexado aos assentamentos funcionais do(a) servidor(a) em epígrafe, via sistema Gerenciador Eletrônico de Documentos - GED.</p><p class="Texto_Justificado_Recuo_Primeira_Linha">Posteriormente, concluam-se.</p>'
                corpoTextoProcessado = corpoTextoProcessado.replace("@paragrafo_final@", string_paragrafo_final)
                corpoTextoProcessado = corpoTextoProcessado.replace("@resposta_comissao@", " ")
                corpoTextoProcessado = corpoTextoProcessado.replace("@mes_ref@", mes.encode('latin1').decode('utf-8'))
                corpoTextoProcessado = corpoTextoProcessado.replace("@ano_ref@", str(ano))

            # Troca a frase contida no documento
            if processo['porcentagem'] == "10%":
                corpoTextoProcessado = corpoTextoProcessado.replace("@", "uma vez que já possui implementado aos proventos atuais, 40% (quarenta por cento), totalizando assim, 50% (cinquenta por cento),")
            else:
                corpoTextoProcessado = corpoTextoProcessado.replace("@", "")
            
            # Chama a API do SEI
            # Insere o concessão no SEI
            response_incluir = requisicao_incluir_despacho(idUnidade, processo['processo'], processo['nome'], assunto, corpoTextoProcessado, "", "Concessão inserida via API")
            try:
                response_incluir_data = response_incluir.json()
                status_incluir = response_incluir_data.get("status", "").lower()

                if status_incluir in ["success", "sucesso"]:
                    idDocumento = response_incluir_data['data']['DocumentoFormatado']
                    # Atualiza o registro com o status de sucesso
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
            # Gratificação de Formação Avançada - Concessão Bloco - 1450448
            idBloco = '1450448'
            
            response_incluir_bloco = requisicao_incluir_documento_bloco(idUnidade, idBloco, idDocumento)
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
                
                # Se já tiver o parecer, tenta enviar para análise
                if processo['respostaParecer']:
                    if enviar_processo_analise(processo['id'], processo['processo']):
                        registrar_log("info", f'O processo {processo} de ID {id} foi encaminhado para análise.')
                
            except Exception as e:
                atualizar_registro(processo['id'], processo['processo'], f"Ocorreu um erro ao inserir documento no bloco: {e}")
                continue
        
        except Exception as e:
            # Atualiza o registro informando o erro ocorrido
            atualizar_registro(processo['id'], processo['processo'], f"Erro ao gerar documento: {e}")

            # Continua para o próximo registro
            continue

    # Devolve a resposta para o back
    return {"status": "success", "message": "Automação concluida com sucesso!"} 
    


def atualizar_registro(id: str, processo: str, resposta_sei_concessao: str, documentoConcessao: str = None):
    try:
        # Faz a requisição para a API informando a resposta da automação
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/resposta_automacao', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "resposta_sei": resposta_sei_concessao,
            "automacao": "concessao",
            "documentoConcessao": documentoConcessao
        })

        # Pega a resposta da requisição
        data = response.json()
        
        # Verifica se deu certo
        if(data['status'] == "error"):
            logging.error(f'{data["message"]} - {data["traceback"]}')
            return False
        
        # Registra o log 
        if "sucesso" in resposta_sei_concessao:
            registrar_log('info', f'Foi gerado a concessão do processo {processo} de ID {id}.')

        return True
            
    except Exception as e:
        return False
    
    
def get_cabecalho(processo, titulo2, dateObjConclusao, dateObjReconhecimento = None):
    """
    Constroi o corpo do assunto em HTML
    """
    
    # Pega o modelo html do assunto
    with open(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\templates-sei\assunto_Concessao-Gratificacao.html", "r", encoding="utf-8") as f:
        assunto = f.read()

    # Tira as quebras de linha (\n) da string
    assunto = assunto.replace("\n", "")
    
    # Substituição dos placeholders
    assuntoProcessado = assunto.replace("@processo@", str(processo['processo']))
    assuntoProcessado = assuntoProcessado.replace("@nome@", str(processo['nome']))
    assuntoProcessado = assuntoProcessado.replace("@cpf@", str(processo['cpf']))
    assuntoProcessado = assuntoProcessado.replace("@cargo@", str(processo['vinculos'][0]['cargo']))
    assuntoProcessado = assuntoProcessado.replace("@vinculo@", str(processo['vinculos'][0]['vinculo']))
    assuntoProcessado = assuntoProcessado.replace("@lotacao@", str(processo['vinculos'][0]['unidade']))
    assuntoProcessado = assuntoProcessado.replace("@mdl@", str(processo['vinculos'][0]['mdl']))

    if len(processo['vinculos']) > 1:
        # Preenche as informações secundárias
        assuntoProcessado = assuntoProcessado.replace("@cargo_secundario@", str(processo['vinculos'][1]['cargo']))
        assuntoProcessado = assuntoProcessado.replace("@vinculo_secundario@", str(processo['vinculos'][1]['vinculo']))
        assuntoProcessado = assuntoProcessado.replace("@lotacao_secundaria@", str(processo['vinculos'][1]['unidade']))
        assuntoProcessado = assuntoProcessado.replace("@mdl_secundario@", str(processo['vinculos'][1]['mdl']))
    else:
        # Retira os campos secundários se não forem necessários
        assuntoProcessado = assuntoProcessado.replace('<p class="Texto_Justificado_Esp15">CARGO SECUNDÁRIO: <b>@cargo_secundario@ - @vinculo_secundario@</b></p>', "")
        assuntoProcessado = assuntoProcessado.replace('<p class="Texto_Justificado_Esp15">LOTAÇÃO SECUNDÁRIA: <b>@lotacao_secundaria@ - SEI: @mdl_secundario@</b></p>', "")
    
    assuntoProcessado = assuntoProcessado.replace("@instituicao@", str(processo['instituicao'].upper()))
    assuntoProcessado = assuntoProcessado.replace("@titulo2@", titulo2)
    assuntoProcessado = assuntoProcessado.replace("@curso@", str(processo['curso'].upper()))
    assuntoProcessado = assuntoProcessado.replace("@data_conclusao@", dateObjConclusao.strftime('%d/%m/%Y'))
    # Insere data da validação apenas se houver
    if dateObjReconhecimento:
        assuntoProcessado = assuntoProcessado.replace("@data_validacao@", dateObjReconhecimento.strftime('%d/%m/%Y'))
    else:
        assuntoProcessado = assuntoProcessado.replace('<p class="Texto_Justificado_Esp15">DATA DA VALIDAÇÃO: <b>@data_validacao@</b></p>', "")

    return assuntoProcessado