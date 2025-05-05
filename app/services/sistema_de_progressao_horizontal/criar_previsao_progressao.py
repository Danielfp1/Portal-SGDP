import os
from app.config.requests import requests_session
from flask import render_template
import pandas as pd
from datetime import datetime

def criar_previsao_progressao (funcoes, data_inicial, data_final):
    try:
        df_estendido_combined = pd.DataFrame()
        df_padronizado_combined = pd.DataFrame()
        current_date = datetime.strptime(data_inicial, "%Y-%m-%d")
        end_date = datetime.strptime(data_final, "%Y-%m-%d")
        
        while current_date <= end_date:
            month_str = current_date.strftime("%Y-%m-%d")

            response = requests_session.get(
                f"{os.getenv('API_BASE_URL')}/api/sistema_de_progressao_horizontal/buscar_progressoes_mensais/{month_str}"
            )

            try:
                response.raise_for_status()
                json = response.json()

                professores = json['data']['professores']
                df_estendido = pd.DataFrame(professores)
                df_estendido = df_estendido[df_estendido['tipo_prof'].isin(funcoes)]
                df_estendido = df_estendido[['id', 'cpf', 'nome', 'vinculo', 'data_inicio', 'data_ultima_progressao', 'tipo_prof', 'referencia']]
                df_estendido['data_analise'] = current_date.strftime("%d/%m/%Y")

                df_padronizado = df_estendido[['cpf', 'vinculo', 'nome']].copy()
                tipo_prof_map = {
                    1: "P-I",  2: "P-II", 3: "P-III",
                    4: "P-IV", 5: "PA-A", 6: "PA-B",
                    7: "PA-C", 8: "PA-D", 9: "AAE-T",
                    10: "AAE-A",
                }

                df_padronizado['cargo'] = df_estendido['tipo_prof'].map(tipo_prof_map)
                df_padronizado['referencia_atual'] = df_estendido['referencia']
                df_padronizado['nova_referencia'] = df_estendido['referencia'].apply(lambda x: chr(ord(x) + 1))
                df_padronizado['mes_analise'] = current_date.strftime("%m/%Y")

                df_estendido_combined = pd.concat([df_estendido_combined, df_estendido])
                df_padronizado_combined = pd.concat([df_padronizado_combined, df_padronizado])

            except Exception as e:
                print(f"Error processing month {month_str}: {e}")
                continue

            if current_date.month == 12:
                current_date = current_date.replace(year=current_date.year +1, month=1)
            else:
                current_date = current_date.replace(month=current_date.month + 1)

        if not df_estendido_combined.empty:
            try:
                caminho_arquivo = os.path.expanduser(r'~/Desktop/RelatorioEstendidoPH_Periodo.xlsx')
                df_estendido_combined.to_excel(caminho_arquivo, index=False)
                
                caminho_arquivo = os.path.expanduser(r'~/Desktop/ProgHorizontal_Periodo.xlsx')
                df_padronizado_combined.to_excel(caminho_arquivo, index=False)
            except Exception as e:
                print(f"Error saving files: {e}")
                raise
            
    except Exception as e:
        print(f"Error in criar_previsao_progressao: {e}")
        raise