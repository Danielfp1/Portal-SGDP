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
from app.utils.sei_API_utils import requisicao_incluir_parecer

# Imports de terceiro

def normalizar_texto(texto):
    return unicodedata.normalize("NFKD", texto).encode("ASCII", "ignore").decode("utf-8").lower()

def gerar_parecer(data):
    """
    Função para gerar pareceres técnicos com base nos dados fornecidos.
    """
    try:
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
                if "educacao" in areaConhecimento or "ensino" in areaConhecimento:
                    novoModelo = True
                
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
                
                assunto = '<p class="Texto_Alinhado_Esquerda"> <b>Assunto: Gratificação de Formação Avançada</b></p>'
                # Lê o conteúdo do arquivo HTML e armazena em 'corpoTexto'
                with open(r"Z:\SUPGDP\SISTEMA_SGDP\Enzo\RECURSOS PORTAL\templates-sei\corpoTexto_Parecer-Gratificacao.html", "r", encoding="utf-8") as f:
                    corpoTexto = f.read()

                
                # Tira as quebras de linha (\n) da string
                corpoTexto = corpoTexto.replace("\n", "")
                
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
                corpoTextoProcessado = corpoTextoProcessado.replace('@decisao@', decisao)
                corpoTextoProcessado = corpoTextoProcessado.replace('@porcentagem@', porcentagem)
                corpoTextoProcessado = corpoTextoProcessado.replace('@data_reconhecimento@', dateObjReconhecimento.strftime('%d/%m/%Y') if dateObjReconhecimento else '')

                # Chama a API do SEI
                                    
                # ID da SUPVF = 12482
                response = requisicao_incluir_parecer(12482, processo['processo'], processo['nome'], assunto, corpoTextoProcessado)

                try:
                    response_data = response.json()
                    status_api = response_data.get("status", "").lower()

                    if status_api in ["success", "sucesso"]:
                        continuar = atualizar_registro(
                            processo['id'],
                            processo['processo'],
                            "Documento gerado com sucesso"
                        )
                        if not continuar:
                            return {"status": "error", "message": "Erro ao atualizar registro na API"}
                        # Continua o loop para o próximo registro
                    else:
                        mensagem_erro = response_data.get("message", "Erro desconhecido ao incluir documento no SEI.")
                        return {"status": "error", "message": mensagem_erro}

                except requests.exceptions.JSONDecodeError as e:
                    return {"status": "error", "message": f"Falha ao decodificar JSON da resposta do SEI: {e}"}
                except Exception as e:
                    return {"status": "error", "message": f"Ocorreu um erro inesperado: {e}"}

            except Exception as e:
                # Trate o erro de cada processo individualmente se desejar logar ou seguir para o próximo.
                continue  # Pula para o próximo processo

        # Se tudo ocorreu bem
        return {"status": "success", "message": "Automação concluída com sucesso!"}

    except Exception:
        return {"status": "error", "message": "Erro ao iniciar envio dos documentos, tente novamente..."}

    

def atualizar_registro(id: str, processo: str, resposta_sei_parecer: str):
    try:
        # Faz a requisição para a API informando a resposta da automação
        response = requests_session.post(f'{os.getenv("API_BASE_URL")}/api/sistema_de_gratificacao_de_formacao_avancada/resposta_automacao', headers={"Content-Type": "application/json"}, json={
            "id": id,
            "resposta_sei": resposta_sei_parecer,
            "automacao": "parecer"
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
