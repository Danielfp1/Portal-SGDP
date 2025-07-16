from app.services.sistema_de_progressao_horizontal.bots.estrutura_salarial import vencimentos_professores, rubricas, tipo_prof_map
import pandas as pd
from datetime import datetime
import os
import time
from sqlalchemy import text

# 🔧 CORRIGIR assinatura e implementação
def menu_impacto(engine, tipo_calculos=None):
    inicio = time.perf_counter()
    Registros = pd.read_excel(r"C:\\Users\\70462036103\\Desktop\\RelatorioEstendidoPH.xlsx", engine="openpyxl") 
    
    # 🔧 Usar parâmetro ou valor padrão (processar todos)
    if tipo_calculos is None:
        # Por padrão, processar todos os tipos
        x, y = 1, 11  # Todos os cargos
        print("📊 Processando todos os tipos de cargo (padrão)")
    else:
        x, y = tipo_calculos
        print(f"📊 Processando cargos do tipo {tipo_calculos}")
    
    #definir os DataFrames que usaremos
    df_final = pd.DataFrame(columns=["Cargo", "Quantidade", "Reajuste", "Patronal", "Custo"])
    df_estendido = pd.DataFrame(columns=["Cargo", "Vinculo", "Razao"] + 
                            [str(r) + "_previo" for r in rubricas] + 
                            [str(r) + "_novo" for r in rubricas] + 
                            ["Reajuste", "Patronal", "Custo"])
    mes_atual = datetime.now().month
    ano_atual = datetime.now().year

    for i in range(x,y):
        cont = 0
        # busca será realizada cargo por cargo
        Registro_filtrado = Registros[Registros["tipo_prof"] == i]
        
        # 🔧 Pular se não há registros para este cargo
        if Registro_filtrado.empty:
            print(f"📋 Cargo {i}: Nenhum registro encontrado - pulando")
            continue
            
        linha_cargo = {"Cargo": f"{tipo_prof_map.get(i)}"}
        reajuste_total = 0
        patronal_total = 0
        custo_total = 0
        registros_nulos = 0
        
        print(f"📋 Processando Cargo {i}: {len(Registro_filtrado)} registros")
        
        for registro in Registro_filtrado.itertuples():
            nova_linha = {"Cargo": f"{tipo_prof_map.get(i)}", "Vinculo": f"{str(registro.vinculo)}"}
            # pego a razao do servidor, caso nao encontre o vencimento suponho que esteja fora da folha
            razao_servidor =  calculo_razao_impacto (engine, registro, i, ano_atual, mes_atual)
            # nao encontrei vencimento
            if razao_servidor == -1:
                # vai ficar tudo zerado e passo para o proximo servidor
                df_estendido.loc[len(df_estendido)] = nova_linha
                registros_nulos += 1
                cont+=1
                print (f"CARGO {i} - {cont} de {len(Registro_filtrado)}")
                continue
            # se encontrou valor na rubrica
            nova_linha["Razao"] = round(razao_servidor, 4)
            reajuste = 0
            valores_rubricas = busca_rubricas_em_massa(rubricas, registro, engine, ano_atual, mes_atual)
            if not valores_rubricas:
                # vai ficar tudo zerado e passo para o proximo servidor
                df_estendido.loc[len(df_estendido)] = nova_linha
                registros_nulos += 1
                cont+=1
                print (f"CARGO {i} - {cont} de {len(Registro_filtrado)}")
                continue
            for rubrica, valor_rubrica in valores_rubricas.items():
                nova_linha[f"{rubrica}_previo"] = round(valor_rubrica, 2)
                nova_linha[f"{rubrica}_novo"] = round(valor_rubrica * razao_servidor, 2)
                reajuste += (valor_rubrica * razao_servidor) - valor_rubrica
            nova_linha["Reajuste"] = round(reajuste, 2)
            reajuste_total += reajuste
            # calculo do patronal -> baseado na data início
            if datetime.strptime(registro.data_inicio, "%d/%m/%Y") < datetime.strptime("06/07/2017", "%d/%m/%Y"):
                patronal = round(reajuste * 0.42, 2)
            else:
                patronal = round(reajuste * 0.27735, 2)
            nova_linha["Patronal"] = round(patronal, 2)
            patronal_total += patronal
            # calculo total -> Soma patronal + reajuste
            nova_linha["Custo"] = round(patronal + reajuste, 2)
            custo_total += patronal + reajuste        
            df_estendido.loc[len(df_estendido)] = nova_linha
            nova_linha = {}
            cont+=1
            print (f"CARGO {i} - {cont} de {len(Registro_filtrado)}")
        # apos rodar todos os servidores do cargo, inserir os valores na tabela final
        linha_cargo["Quantidade"] = len(Registro_filtrado) - registros_nulos
        linha_cargo["Reajuste"] = round(reajuste_total, 2)
        linha_cargo["Patronal"] = round(patronal_total, 2)
        linha_cargo["Custo"] = round(custo_total, 2)                
        df_final.loc[len(df_final)] = linha_cargo
        linha_cargo = {}
        
    # Substituindo todos os NaN por 0
    df_estendido.fillna(0, inplace=True)
    df_final.fillna(0, inplace=True)
    soma_qnt = df_final["Quantidade"].sum()
    soma_rjt = df_final["Reajuste"].sum()
    soma_pat = df_final["Patronal"].sum()
    soma_cst = df_final["Custo"].sum()
    df_final.loc[len(df_final)] = {"Cargo": "Total", "Quantidade": soma_qnt, "Reajuste": soma_rjt, "Patronal": soma_pat, "Custo": soma_cst,}
    
    #Criando a planilha
    try:
        caminho_arquivo = os.path.expanduser(r'~/Desktop/ImpactoEstendido.xlsx')
        df_estendido.to_excel(caminho_arquivo, index=False)
        print(f"✅ Planilha estendida salva: {caminho_arquivo}")
    except Exception as e:
        print(f"❌ Error saving ImpactoEstendido.xlsx: {e}")
        
    try:
        caminho_arquivo = os.path.expanduser(r'~/Desktop/ImpactoResumo.xlsx')
        df_final.to_excel(caminho_arquivo, index=False)
        print(f"✅ Planilha resumo salva: {caminho_arquivo}")
    except Exception as e:
        print(f"❌ Error saving ImpactoResumo.xlsx: {e}")
        
    fim = time.perf_counter()
    tempo_total = fim - inicio
    # Convertendo para minutos e segundos
    minutos = int(tempo_total // 60)
    segundos = tempo_total % 60

    print(f"\n⏱️ Tempo total de execução: {minutos} minutos e {segundos:.2f} segundos")

def menu_manual():
    """Função para uso manual no terminal"""
    print("---------- CALCULO IMPACTO ----------")
    while (True):
        print("\n")
        print("   1. Professores")
        print("   2. Agente Administrativo Tecnico")
        print("   3. Agente Administrativo Apoio")
        valor = input("\nDigite uma opcao: ")
        try:
            valor = int(valor)  # Convertendo para inteiro
        except ValueError:
            print("Por favor, digite um número válido!")
            continue
        if valor == 1:
            return 1, 9
        elif valor == 2:
            return 9, 10
        elif valor == 3:
            return 10, 11
        else:
            print("Opção inválida! Tente novamente.")

def calculo_razao_impacto (engine, registro, cargo, ano, mes):
    # Os unicos cargos  que tem variacao no pagamento são P-III e P-IV
    if cargo != 3 and cargo != 4 and cargo != 9:
        razao = 1
    else:
        # definindo os parametros, pegar do mes atual e do vinculo recebido
        params = {
            "vinculo": str(registro.vinculo),
            "mes": mes,
            "ano": ano,
        }
        # Selecionando o valor da rubrica 100046 (Vencimento Efetivo)
        sql = """
            SELECT 
                valor
            FROM 
                SGDP_RUBRICAS_VINCULOS
            JOIN 
                SGDP_VINCULOS ON SGDP_RUBRICAS_VINCULOS.vinculo_id = SGDP_VINCULOS.id
            JOIN
                SGDP_REFERENCIAS ON SGDP_RUBRICAS_VINCULOS.referencia_id = SGDP_REFERENCIAS.id
            WHERE
                SGDP_RUBRICAS_VINCULOS.rubrica_id = 100046
            AND
                SGDP_VINCULOS.vinculo = :vinculo
            AND
                SGDP_REFERENCIAS.mes = :mes
            AND
                SGDP_REFERENCIAS.ano = :ano
        """
        busca_valor = pd.read_sql(text(sql), params=params, con=engine)
        # Se o valor que voltou nao for nulo, seleciono ele, caso contrario retorno -1
        if not busca_valor.empty:
            vencimento = busca_valor["valor"].iloc[0] 
        else: 
            #print(f"Erro ao encontrar vencimento (vinc.: {params["vinculo"]})")
            return -1
        # Pegando do dicionario o valor 
        vencimento_ref_atual = vencimentos_professores[cargo][registro.referencia]
        vencimento_ref_proxima = vencimentos_professores[cargo][chr(ord(registro.referencia) + 1)]
        # verificar se ele recebe menos que o vencimento padrao (nao trabalha as 40 horas)
        if vencimento != vencimento_ref_atual:
            # Se receber, para calcular a razao primeiro adequo a quanto ele recebe (No valor da referencia atual e da proxima)
            razao_vencimento = vencimento/vencimento_ref_atual
            razao = (vencimento_ref_proxima * razao_vencimento)/(vencimento_ref_atual * razao_vencimento)
        else:
            razao = vencimento_ref_proxima/vencimento_ref_atual
    return razao

def busca_rubricas_em_massa (rubricas, registro, engine, ano, mes):
    # Definindo os parametros -> Rubrica e vinculo recebidos e referencia atual
    params = {
        "vinculo": str(registro.vinculo),
        "mes": mes,
        "ano": ano,
    }
    # Pegando o valor da rubrica
    sql = f"""
        SELECT 
            SGDP_RUBRICAS_VINCULOS.rubrica_id, 
             SGDP_RUBRICAS_VINCULOS.valor
        FROM 
            SGDP_RUBRICAS_VINCULOS
        JOIN 
            SGDP_VINCULOS ON SGDP_RUBRICAS_VINCULOS.vinculo_id = SGDP_VINCULOS.id
        JOIN
            SGDP_REFERENCIAS ON SGDP_RUBRICAS_VINCULOS.referencia_id = SGDP_REFERENCIAS.id
        WHERE
            SGDP_RUBRICAS_VINCULOS.rubrica_id IN ({", ".join(map(str, rubricas))})
        AND
            SGDP_VINCULOS.vinculo = :vinculo
        AND
            SGDP_REFERENCIAS.mes = :mes
        AND
            SGDP_REFERENCIAS.ano = :ano
    """
    resultados = pd.read_sql(text(sql), params=params, con=engine)
    return dict(zip(resultados["rubrica_id"], resultados["valor"])) if not resultados.empty else {}