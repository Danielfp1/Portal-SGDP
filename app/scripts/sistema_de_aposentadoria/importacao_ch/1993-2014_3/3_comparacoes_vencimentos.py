# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para ler os PDFs de fichas financeiras baixados do RHNet e calcular a carga horária dos servidores."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import sys
import os
import logging
import tkinter as tk
from ttkthemes import ThemedTk

# Imports de terceiros
import pandas as pd
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.config import db
from app.config.config import create_context
from app.models.base.Servidor import Servidor
from app.models.base.Vinculo import Vinculo
from app.models.base.Referencia import Referencia
from app.models.sistema_de_aposentadoria.CargaHorariaReferencia import CargaHorariaReferencia
from Calculo_CH import * 
import Calculo_CH

# =================================================================================================================================================================
# Constantes
# =================================================================================================================================================================

EXCEL_FILE_PATH = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Aposentadoria\Importação CH\Método Felipe\Planilhas\VENCIMENTOS MAGISTÉRIO_1993-2014.xlsx"
Calculo_CH.EXCEL_FILE_PATH = EXCEL_FILE_PATH 

# Caminho do Excel Auxiliar para 04/2014
AUXILIAR_04_2014_PATH = r"C:\Users\70462036103\Documents\vencimento_04_2024.xlsx"

# =================================================================================================================================================================
# Execução Principal
# =================================================================================================================================================================

if __name__ == "__main__":
    
    # --- CONFIGURAÇÃO DE FILTRO POR TERMINAL ---
    print("="*60)
    print(" CONFIGURAÇÃO DE EXECUÇÃO DISTRIBUÍDA")
    print("="*60)
    print("Digite o número inicial do CPF que este terminal deve processar.")
    print("Exemplo: Digite '1' para processar CPFs começando com 1 (100..., 159...).")
    print("Deixe vazio e aperte ENTER para processar TUDO.")
    
    filtro_inicial = input("Inicial do CPF: ").strip()
    
    if filtro_inicial:
        print(f"--> Este terminal processará APENAS CPFs iniciando com '{filtro_inicial}'")
    else:
        print("--> Este terminal processará TODOS os registros.")
    print("="*60)
    time.sleep(2) # Pausa para leitura
    # -------------------------------------------

    # Cria o contexto da aplicação
    app = create_context()
    with app.app_context():
        
        # Verifica arquivos essenciais
        if EXCEL_FILE_PATH is None or not os.path.exists(EXCEL_FILE_PATH):
            logging.error(f"Arquivo Excel base não encontrado: {EXCEL_FILE_PATH}")
            sys.exit(1)
            
        if not os.path.exists(AUXILIAR_04_2014_PATH):
            logging.error(f"Arquivo Auxiliar 04/2014 não encontrado: {AUXILIAR_04_2014_PATH}")
            sys.exit(1)

        # --- CARREGAMENTO DO EXCEL AUXILIAR (04/2014) ---
        logging.info("Carregando planilha auxiliar de 04/2014...")
        try:
            # Lê o Excel garantindo que CPF e Vínculo sejam strings para comparação correta
            df_auxiliar = pd.read_excel(AUXILIAR_04_2014_PATH, dtype={'CPF': str, 'CD FICHA FIN': str})
            
            logging.info(f"Planilha auxiliar carregada com {len(df_auxiliar)} registros.")
        except Exception as e:
            logging.error(f"Erro ao ler planilha auxiliar: {e}")
            sys.exit(1)
        # ------------------------------------------------

        # Inicializa a interface gráfica oculta para a Calculadora
        try:
            root = ThemedTk(theme="vista")
        except Exception:
            root = tk.Tk()
        root.withdraw() # Esconde a janela principal
        
        calculadora = CalculadoraCHApp(root)
        Calculo_CH.EXCEL_FILE_PATH = EXCEL_FILE_PATH 
        
        # Lê o excel com os cpfs e vínculos para processamento
        input_excel = r"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Aposentadoria\Importação CH\Método Felipe\Planilhas\PROFESSORES ATIVOS.xlsx"
        
        if not os.path.exists(input_excel):
            logging.error(f"Arquivo de entrada não encontrado: {input_excel}")
            sys.exit(1)

        df = pd.read_excel(input_excel, dtype=str)
        
        # --- APLICAÇÃO DO FILTRO ---
        if filtro_inicial:
            # Filtra o DataFrame mantendo apenas CPFs que começam com o dígito escolhido
            # O str[0] pega o primeiro caractere da coluna 'cpf'
            df = df[df['cpf'].str.startswith(filtro_inicial)]
            
            if df.empty:
                logging.warning(f"Nenhum registro encontrado começando com '{filtro_inicial}'. Encerrando.")
                sys.exit(0)
                
            logging.info(f"Filtro aplicado. Processando {len(df)} registros iniciados por '{filtro_inicial}'.")
        # ---------------------------

        for index in df.index:
            
            # Lê os dados da linha
            cpf = df.at[index, 'cpf']
            vinculo = df.at[index, 'vinculo']
            
            # Limpeza básica do CPF vindo do input para garantir match
            cpf_limpo = cpf.replace('.', '').replace('-', '').strip()
            vinculo_limpo = str(int(vinculo)) if vinculo.isdigit() else vinculo
            
            logging.info(f"--- Processando CPF: {cpf} | Vínculo: {vinculo} ---")
            
            # Busca o servidor e vínculo no banco de dados
            servidor = Servidor.query.filter_by(cpf=cpf).first()
            if not servidor:
                logging.warning(f"Servidor com CPF {cpf} não encontrado no banco de dados. Pulando...")
                continue
            
            vinculo_obj = Vinculo.query.filter_by(
                servidor_id=servidor.id,
                vinculo=int(vinculo) if vinculo.isdigit() else None
            ).first()
            
            if not vinculo_obj:
                logging.warning(f"Vínculo {vinculo} do servidor {cpf} não encontrado. Pulando...")
                continue

            # =================================================================================
            # PARTE 1: PROCESSAMENTO DO PDF (1993 até 03/2014)
            # =================================================================================
            ja_processado = CargaHorariaReferencia.query.filter_by(
                vinculo_id=vinculo_obj.id,
                referencia_id=382
            ).first()

            if ja_processado:
                logging.info(f"Vínculo {vinculo} já possui dados em 04/2014 (Ref 382). Pulando processamento do PDF.")
                continue  # Pula para o próximo CPF/Vínculo no loop principal
            # --------

            # Define o caminho do PDF
            pdf_path = rf"Z:\SUPGDP\SISTEMA_SGDP\PORTAL SGDP\RECURSOS\documentos\Sistema de Aposentadoria\Importação CH\Método Felipe\Fichas Financeiras\{cpf}_{vinculo}.pdf"
            
            if os.path.exists(pdf_path):
                # Calcula a CH usando a Calculadora
                ch_data = calculadora.parse_pdf(pdf_path)

                # Processa e salva os dados
                if ch_data and all(k in ch_data for k in ['Number', 'Date', 'Vencimento', 'Letra']):
                    
                    raw_letras = ch_data.get('Letra', [None] * len(ch_data['Number']))
                    
                    processed_letras = []
                    current_fill_value = None
                    first_valid_letra = next((l for l in raw_letras if l is not None), None)
                    current_fill_value = first_valid_letra
                    
                    for l in raw_letras:
                        if l is not None:
                            current_fill_value = l
                        processed_letras.append(current_fill_value)
                    
                    for ch_number_str, date_str, vencimento_valor, letra_pdf in zip(ch_data['Number'], ch_data['Date'], ch_data['Vencimento'], processed_letras):
                        try:
                            # Parse da data (MM/YYYY)
                            date_parts = date_str.split('/')
                            if len(date_parts) != 2:
                                continue
                            mes = int(date_parts[0])
                            ano = int(date_parts[1])
                            
                            # --- FILTRO DE SEGURANÇA: IGNORAR 04/2014 OU SUPERIOR DO PDF ---
                            if ano > 2014 or (ano == 2014 and mes >= 4):
                                continue
                            # ---------------------------------------------------------------

                            # Busca ou cria a Referência
                            referencia = Referencia.query.filter_by(mes=mes, ano=ano).first()
                            if not referencia:
                                referencia = Referencia(mes=mes, ano=ano)
                                db.session.add(referencia)
                                db.session.flush()
                            
                            # Trata o valor da CH
                            try:
                                ch_valor = float(ch_number_str)
                            except (ValueError, TypeError):
                                ch_valor = 0.0
                            
                            if ch_valor == 157:
                                ch_valor = 157.5
                            
                            letra_final = letra_pdf
                            cargo = vinculo_obj.cargo if vinculo_obj.cargo_id else None
                            
                            registro_existente = CargaHorariaReferencia.query.filter_by(
                                referencia_id=referencia.id,
                                vinculo_id=vinculo_obj.id
                            ).first()
                            
                            if registro_existente:
                                registro_existente.ch = ch_valor
                                registro_existente.cargo_id = cargo.id if cargo else None
                                registro_existente.letra = letra_final 
                                registro_existente.vencimento = vencimento_valor
                            else:
                                novo_registro = CargaHorariaReferencia(
                                    referencia_id=referencia.id,
                                    vinculo_id=vinculo_obj.id,
                                    ch=ch_valor,
                                    cargo_id=cargo.id if cargo else None,
                                    letra=letra_final, 
                                    vencimento=vencimento_valor
                                )
                                db.session.add(novo_registro)
                            
                            db.session.commit()
                        
                        except Exception as e:
                            db.session.rollback()
                            logging.error(f"Erro ao salvar item {date_str} para {cpf}: {e}")
            else:
                logging.warning(f"PDF não encontrado: {pdf_path}. Pulando etapa PDF.")

            # =================================================================================
            # PARTE 2: INSERÇÃO ESPECÍFICA DE 04/2014 VIA EXCEL AUXILIAR
            # =================================================================================
            
            try:
                # Filtra o DataFrame auxiliar pelo CPF e Vínculo atuais
                # Ajuste os nomes das colunas 'CPF' e 'VINCULO' conforme seu Excel real
                registro_aux = df_auxiliar[
                    (df_auxiliar['CPF'] == cpf) & 
                    (df_auxiliar['CD FICHA FIN'] == vinculo_limpo)
                ]

                if not registro_aux.empty:
                    linha_aux = registro_aux.iloc[0]
                    
                    # Extração dos dados conforme solicitado
                    # Referencia_id = 382 (04/2014)
                    ref_id_04_2014 = 382
                    
                    # Coluna "JT" -> Carga Horária
                    ch_aux = linha_aux.get('JT', 0.0)
                    try:
                        ch_aux = float(ch_aux)
                        if ch_aux == 157: ch_aux = 157.5
                    except:
                        ch_aux = 0.0

                    # Coluna "REF" -> Letra
                    letra_aux = linha_aux.get('REF', None)
                    if pd.isna(letra_aux): letra_aux = None
                    else: letra_aux = str(letra_aux).strip()

                    # Coluna "R100046VENCIMENTO EFETIVO" -> Vencimento
                    vencimento_aux = linha_aux.get('R100046VENCIMENTO EFETIVO', 0.0)
                    try:
                        vencimento_aux = float(vencimento_aux)
                    except:
                        vencimento_aux = 0.0
                    
                    # Dados do Cargo (já temos do objeto vinculo)
                    cargo = vinculo_obj.cargo if vinculo_obj.cargo_id else None

                    # Gravação no Banco
                    registro_existente_aux = CargaHorariaReferencia.query.filter_by(
                        referencia_id=ref_id_04_2014,
                        vinculo_id=vinculo_obj.id
                    ).first()

                    if registro_existente_aux:
                        registro_existente_aux.ch = ch_aux
                        registro_existente_aux.cargo_id = cargo.id if cargo else None
                        registro_existente_aux.letra = letra_aux
                        registro_existente_aux.vencimento = vencimento_aux
                        logging.info(f"Atualizando via Excel Auxiliar: 04/2014 | CH: {ch_aux} | Letra: {letra_aux} | Venc: {vencimento_aux}")
                    else:
                        novo_registro_aux = CargaHorariaReferencia(
                            referencia_id=ref_id_04_2014,
                            vinculo_id=vinculo_obj.id,
                            ch=ch_aux,
                            cargo_id=cargo.id if cargo else None,
                            letra=letra_aux,
                            vencimento=vencimento_aux
                        )
                        db.session.add(novo_registro_aux)
                        logging.info(f"Criando via Excel Auxiliar: 04/2014 | CH: {ch_aux} | Letra: {letra_aux} | Venc: {vencimento_aux}")

                    db.session.commit()
                else:
                    logging.warning(f"Dados de 04/2014 não encontrados no Excel Auxiliar para CPF {cpf} Vínculo {vinculo}.")

            except Exception as e:
                db.session.rollback()
                logging.error(f"Erro ao processar Excel Auxiliar para {cpf}: {e}")

        logging.info("Processamento concluído.")