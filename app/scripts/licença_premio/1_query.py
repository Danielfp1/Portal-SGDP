# Imports de terceiros
import pyodbc
import pandas as pd
from flask import jsonify
from datetime import date
from sqlalchemy import create_engine, and_, or_
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.db import db
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.models.base.Ocorrencia import Ocorrencia  # Assumindo que existe este model
from app.config.config import create_context

class TratamentoLicencaPremioORM:
    def __init__(self, access_path, db_session):
        self.access_path = access_path
        self.db = db_session  # Sessão do SQLAlchemy
        self.conn_access = None
        
    def conectar_access(self):
        """Conecta ao MS Access"""
        try:
            conn_string = (
                f"DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};"
                f"DBQ={self.access_path};"
            )
            
            self.conn_access = pyodbc.connect(conn_string)
            print(" Conectado ao MS Access com sucesso!")
            return True
            
        except Exception as e:
            print(f" Erro ao conectar MS Access: {e}")
            return False
    
    def buscar_vinculos_sql_server(self):
        """
        Busca vínculos ATIVOS e SEM APOSENTADORIA POR INVALIDEZ do SQL Server usando SQLAlchemy ORM
        """
        try:
            #  TIPOS DE OCORRÊNCIA PARA EXCLUIR (Aposentadoria por Invalidez)
            tipos_aposentadoria_invalidez = [
                "Afastamento - Servidor Aposentado por Invalidez Definitiva ou por Tempo Determinado",
                "Aposentadoria por Invalidez - Integral - Com paridade",
                "Aposentadoria por Invalidez - Integral - Sem paridade",
                "Aposentadoria por Invalidez - Proporcional - Com paridade",
                "Aposentadoria por Invalidez - Proporcional - Sem paridade",
                "Previdência Complementar do Estado de Goiás - PREVCOM - Cobertura Adicional por Invalidez"
            ]
            
            print(" Buscando vínculos ativos e sem aposentadoria por invalidez...")
            
            #  SUBQUERY: Vínculos com aposentadoria por invalidez (para excluir)
            subquery_invalidez = self.db.query(
                Ocorrencia.vinculo_id
            ).filter(
                Ocorrencia.tipo_de_ocorrencia.in_(tipos_aposentadoria_invalidez)
            ).distinct().subquery()
            
            #  QUERY PRINCIPAL: Vínculos ativos SEM aposentadoria por invalidez
            query = self.db.query(
                Servidor.cpf,
                Vinculo.id.label('vinculo_id'),
                Vinculo.data_inicio,
                Vinculo.data_fim
            ).join(
                Vinculo, Servidor.id == Vinculo.servidor_id
            ).filter(
                and_(
                    #  Apenas CPFs válidos
                    Servidor.cpf.isnot(None),
                    #  Apenas vínculos ativos (data_fim is null)
                    Vinculo.data_fim.is_(None),
                    #  Excluir vínculos com aposentadoria por invalidez
                    ~Vinculo.id.in_(subquery_invalidez)
                )
            ).order_by(
                Servidor.cpf, 
                Vinculo.data_inicio.desc(), 
                Vinculo.id.desc()
            )
            
            # Executar query
            resultados = query.all()
            
            print(f" Total de vínculos encontrados (antes do filtro por CPF): {len(resultados)}")
            
            # Converter para DataFrame e pegar apenas o primeiro (mais recente) por CPF
            data = []
            cpfs_processados = set()
            
            for resultado in resultados:
                if resultado.cpf not in cpfs_processados:
                    data.append({
                        'cpf': resultado.cpf,
                        'vinculo_id': resultado.vinculo_id,
                        'data_inicio': resultado.data_inicio,
                        'data_fim': resultado.data_fim
                    })
                    cpfs_processados.add(resultado.cpf)
            
            df_vinculos = pd.DataFrame(data)
            
            print(f" Vínculos ativos carregados: {len(df_vinculos)}")
            print(f" CPFs únicos processados: {len(cpfs_processados)}")
            
            return df_vinculos
            
        except Exception as e:
            print(f" Erro ao buscar vínculos SQL Server: {e}")
            return None
    
    def buscar_vinculos_alternativos(self):
        """
        Método alternativo com filtros mais específicos
        """
        try:
            from sqlalchemy import func, not_
            
            print(" Usando método alternativo com filtros específicos...")
            
            # Tipos de aposentadoria por invalidez para excluir
            tipos_aposentadoria_invalidez = [
                "Afastamento - Servidor Aposentado por Invalidez Definitiva ou por Tempo Determinado",
                "Aposentadoria por Invalidez - Integral - Com paridade",
                "Aposentadoria por Invalidez - Integral - Sem paridade",
                "Aposentadoria por Invalidez - Proporcional - Com paridade", 
                "Aposentadoria por Invalidez - Proporcional - Sem paridade",
                "Previdência Complementar do Estado de Goiás - PREVCOM - Cobertura Adicional por Invalidez"
            ]
            
            # Primeiro, busca todos os vínculos ativos
            vinculos_ativos = self.db.query(
                Servidor.cpf,
                Vinculo.id.label('vinculo_id'),
                Vinculo.data_inicio,
                Vinculo.data_fim
            ).join(
                Vinculo, Servidor.id == Vinculo.servidor_id
            ).filter(
                and_(
                    Servidor.cpf.isnot(None),
                    Vinculo.data_fim.is_(None)  # Apenas vínculos ativos
                )
            ).all()
            
            print(f" Vínculos ativos encontrados: {len(vinculos_ativos)}")
            
            # Busca vínculos com aposentadoria por invalidez
            vinculos_com_invalidez = self.db.query(
                Ocorrencia.vinculo_id
            ).filter(
                Ocorrencia.tipo_de_ocorrencia.in_(tipos_aposentadoria_invalidez)
            ).distinct().all()
            
            vinculos_invalidez_ids = {v.vinculo_id for v in vinculos_com_invalidez}
            
            print(f" Vínculos com aposentadoria por invalidez: {len(vinculos_invalidez_ids)}")
            
            # Filtra vínculos ativos SEM aposentadoria por invalidez
            vinculos_validos = []
            cpfs_processados = set()
            
            for vinculo in vinculos_ativos:
                # Verifica se o vínculo NÃO tem aposentadoria por invalidez
                if vinculo.vinculo_id not in vinculos_invalidez_ids:
                    # Pega apenas um vínculo por CPF (o mais recente)
                    if vinculo.cpf not in cpfs_processados:
                        vinculos_validos.append({
                            'cpf': vinculo.cpf,
                            'vinculo_id': vinculo.vinculo_id,
                            'data_inicio': vinculo.data_inicio,
                            'data_fim': vinculo.data_fim
                        })
                        cpfs_processados.add(vinculo.cpf)
            
            df_vinculos = pd.DataFrame(vinculos_validos)
            
            print(f" Vínculos válidos (ativos + sem invalidez): {len(df_vinculos)}")
            print(f" CPFs únicos processados: {len(cpfs_processados)}")
            
            return df_vinculos
            
        except Exception as e:
            print(f" Erro ao buscar vínculos alternativos: {e}")
            return None
    
    def validar_vinculos_encontrados(self, df_vinculos):
        """
        Valida os vínculos encontrados e gera estatísticas
        """
        try:
            print("\n VALIDANDO VÍNCULOS ENCONTRADOS...")
            
            # Estatísticas básicas
            total_vinculos = len(df_vinculos)
            print(f" Total de vínculos válidos: {total_vinculos}")
            
            # Verifica se há vínculos com data_fim não nula (não deveria haver)
            vinculos_com_data_fim = df_vinculos[df_vinculos['data_fim'].notna()]
            if len(vinculos_com_data_fim) > 0:
                print(f"⚠️ ATENÇÃO: {len(vinculos_com_data_fim)} vínculos com data_fim não nula!")
                print("   Estes vínculos podem não estar ativos:")
                for _, vinculo in vinculos_com_data_fim.head(5).iterrows():
                    print(f"   - CPF: {vinculo['cpf']}, Vínculo: {vinculo['vinculo_id']}, Data Fim: {vinculo['data_fim']}")
            
            # Verifica duplicatas de CPF (não deveria haver)
            cpfs_duplicados = df_vinculos[df_vinculos.duplicated(subset=['cpf'], keep=False)]
            if len(cpfs_duplicados) > 0:
                print(f"⚠️ ATENÇÃO: {len(cpfs_duplicados)} CPFs duplicados encontrados!")
                print("   Primeiros 5 CPFs duplicados:")
                for cpf in cpfs_duplicados['cpf'].unique()[:5]:
                    print(f"   - CPF: {cpf}")
            
            # Estatísticas por período
            if 'data_inicio' in df_vinculos.columns:
                df_vinculos['data_inicio'] = pd.to_datetime(df_vinculos['data_inicio'])
                vinculos_por_ano = df_vinculos.groupby(df_vinculos['data_inicio'].dt.year).size()
                print(f" Vínculos por ano de início:")
                for ano, count in vinculos_por_ano.tail(5).items():
                    print(f"   - {ano}: {count} vínculos")
            
            print(" Validação concluída!\n")
            
        except Exception as e:
            print(f" Erro na validação: {e}")
    
    def buscar_tabela_access(self, nome_tabela):
        """Busca tabela do MS Access"""
        try:
            query = f"SELECT * FROM {nome_tabela}"
            df = pd.read_sql(query, self.conn_access)
            
            print(f" Carregada tabela {nome_tabela} - {len(df)} registros")
            return df
            
        except Exception as e:
            print(f" Erro ao carregar tabela {nome_tabela}: {e}")
            return None
    
    def corrigir_vinculos_nulos(self, df_tabela, coluna_cpf, coluna_vinculo, df_vinculos_corretos):
        """Corrige vínculos nulos usando CPF como chave e adiciona coluna Obs"""
        try:
            # Estatísticas antes da correção
            total_registros = len(df_tabela)
            nulos_antes = df_tabela[coluna_vinculo].isna().sum()
            
            print(f" Registros totais: {total_registros}")
            print(f" Vínculos nulos antes: {nulos_antes}")
            
            # Faz merge com vínculos corretos
            df_corrigido = df_tabela.merge(
                df_vinculos_corretos[['cpf', 'vinculo_id']],  # Apenas colunas necessárias
                left_on=coluna_cpf, 
                right_on='cpf', 
                how='left',
                suffixes=('', '_correto')
            )
            
            #  CRIA A COLUNA OBS BASEADA NA DISPONIBILIDADE DO VÍNCULO
            df_corrigido['Obs'] = df_corrigido.apply(
                lambda row: 'Sim' if pd.notna(row['vinculo_id']) else 'Não', 
                axis=1
            )
            
            #  LÓGICA ESPECÍFICA PARA OBS
            # Se o vínculo original estava nulo E foi encontrado um vínculo correto = "Sim"
            # Se o vínculo original estava nulo E NÃO foi encontrado um vínculo correto = "Não"
            # Se o vínculo original já existia = "Sim" (não precisava de correção)
            mask_nulo_original = df_tabela[coluna_vinculo].isna()
            
            for idx, row in df_corrigido.iterrows():
                era_nulo = mask_nulo_original.iloc[idx] if idx < len(mask_nulo_original) else False
                
                if not era_nulo:
                    # Vínculo original já existia
                    df_corrigido.loc[idx, 'Obs'] = 'Sim'
                else:
                    # Vínculo original era nulo
                    if pd.notna(row['vinculo_id']):
                        df_corrigido.loc[idx, 'Obs'] = 'Sim'
                    else:
                        df_corrigido.loc[idx, 'Obs'] = 'Não'
            
            # Corrige vínculos nulos
            mask_nulo = df_corrigido[coluna_vinculo].isna()
            df_corrigido.loc[mask_nulo, coluna_vinculo] = df_corrigido.loc[mask_nulo, 'vinculo_id']
            
            # Remove apenas as colunas auxiliares do merge (mantém Obs)
            df_corrigido = df_corrigido.drop(columns=['cpf', 'vinculo_id'], errors='ignore')
            
            # Estatísticas após correção
            nulos_depois = df_corrigido[coluna_vinculo].isna().sum()
            corrigidos = nulos_antes - nulos_depois
            
            #  ESTATÍSTICAS DA COLUNA OBS
            obs_sim = (df_corrigido['Obs'] == 'Sim').sum()
            obs_nao = (df_corrigido['Obs'] == 'Não').sum()
            
            print(f" Vínculos corrigidos: {corrigidos}")
            print(f" Vínculos nulos restantes: {nulos_depois}")
            print(f" Vínculos encontrados (Obs = Sim): {obs_sim}")
            print(f" Vínculos não encontrados (Obs = Não): {obs_nao}")
            
            return df_corrigido, {
                'total_registros': total_registros,
                'nulos_antes': nulos_antes,
                'nulos_depois': nulos_depois,
                'corrigidos': corrigidos,
                'obs_sim': obs_sim,
                'obs_nao': obs_nao
            }
            
        except Exception as e:
            print(f" Erro ao corrigir vínculos: {e}")
            return None, None
    
    def salvar_tabela_corrigida(self, df, nome_tabela, destino='csv'):
        """Salva tabela corrigida"""
        try:
            if destino == 'csv':
                arquivo = f"{nome_tabela}_corrigida.csv"
                df.to_csv(arquivo, index=False, encoding='utf-8-sig')
                print(f" Tabela salva em: {arquivo}")
                
            elif destino == 'excel':
                arquivo = f"{nome_tabela}_corrigida.xlsx"
                df.to_excel(arquivo, index=False)
                print(f" Tabela salva em: {arquivo}")
                
            return True
            
        except Exception as e:
            print(f" Erro ao salvar tabela: {e}")
            return False
    
    def processar_todas_tabelas(self):
        """Processa todas as tabelas problemáticas"""
        try:
            # Conecta ao Access
            if not self.conectar_access():
                return False
            
            # Busca vínculos corretos do SQL Server usando ORM
            print(" Buscando vínculos ativos e sem aposentadoria por invalidez...")
            df_vinculos = self.buscar_vinculos_sql_server()
            
            if df_vinculos is None:
                print(" Tentando método alternativo...")
                df_vinculos = self.buscar_vinculos_alternativos()
                if df_vinculos is None:
                    return False
            
            # Valida os vínculos encontrados
            self.validar_vinculos_encontrados(df_vinculos)
            
            # Configuração das tabelas para correção
            tabelas_config = [
                {
                    'nome': 'TODOS_AFASTAMENTOS',
                    'coluna_cpf': 'CPF',
                    'coluna_vinculo': 'IDEN_VÍNCULO'
                },
                {
                    'nome': 'LICENCA_PREMIO',
                    'coluna_cpf': 'CPF',
                    'coluna_vinculo': 'VINCULO'
                },
                {
                    'nome': 'AVERBACAO',
                    'coluna_cpf': 'CPF',
                    'coluna_vinculo': 'IDEN_VÍNCULO'
                }
            ]
            
            # Processa cada tabela
            relatorio_geral = {}
            
            for config in tabelas_config:
                print(f"\n Processando tabela: {config['nome']}")
                
                # Carrega tabela do Access
                df_tabela = self.buscar_tabela_access(config['nome'])
                if df_tabela is None:
                    continue
                
                # Corrige vínculos nulos
                df_corrigido, estatisticas = self.corrigir_vinculos_nulos(
                    df_tabela,
                    config['coluna_cpf'],
                    config['coluna_vinculo'],
                    df_vinculos
                )
                
                if df_corrigido is not None:
                    # Salva tabela corrigida
                    self.salvar_tabela_corrigida(df_corrigido, config['nome'], 'csv')
                    self.salvar_tabela_corrigida(df_corrigido, config['nome'], 'excel')
                    
                    # Adiciona ao relatório
                    relatorio_geral[config['nome']] = estatisticas
            
            # Gera relatório final
            self.gerar_relatorio_final(relatorio_geral)
            
            return True
            
        except Exception as e:
            print(f" Erro no processamento: {e}")
            return False
        
        finally:
            # Fecha conexão Access
            if self.conn_access:
                self.conn_access.close()
    
    def gerar_relatorio_final(self, relatorio):
        """Gera relatório final das correções"""
        print("\n" + "="*70)
        print(" RELATÓRIO FINAL DE CORREÇÕES")
        print(" Filtros aplicados: Vínculos ATIVOS + SEM aposentadoria por invalidez")
        print("="*70)
        
        total_corrigidos = 0
        total_obs_sim = 0
        total_obs_nao = 0
        
        for tabela, stats in relatorio.items():
            print(f"\n {tabela}:")
            print(f"   • Total de registros: {stats['total_registros']}")
            print(f"   • Vínculos nulos antes: {stats['nulos_antes']}")
            print(f"   • Vínculos nulos depois: {stats['nulos_depois']}")
            print(f"   • Vínculos corrigidos: {stats['corrigidos']}")
            print(f"   • Vínculos encontrados (Obs = Sim): {stats['obs_sim']}")
            print(f"   • Vínculos não encontrados (Obs = Não): {stats['obs_nao']}")
            
            total_corrigidos += stats['corrigidos']
            total_obs_sim += stats['obs_sim']
            total_obs_nao += stats['obs_nao']
        
        print(f"\n RESUMO GERAL:")
        print(f"   • Total de vínculos corrigidos: {total_corrigidos}")
        print(f"   • Total de vínculos encontrados: {total_obs_sim}")
        print(f"   • Total de vínculos não encontrados: {total_obs_nao}")
        print(f"   • Taxa de sucesso: {round((total_obs_sim / (total_obs_sim + total_obs_nao)) * 100, 2)}%")
        
        print(f"\n CRITÉRIOS DE FILTRO APLICADOS:")
        print(f"   • Vínculos ativos (data_fim IS NULL)")
        print(f"   • Excluídos aposentados por invalidez")
        print(f"   • Apenas um vínculo por CPF (mais recente)")
        print("="*70)
        
        # Salva relatório em arquivo
        df_relatorio = pd.DataFrame.from_dict(relatorio, orient='index')
        df_relatorio.to_csv('relatorio_correcoes.csv', index=True)
        print(" Relatório salvo em: relatorio_correcoes.csv")


# FUNÇÃO PRINCIPAL PARA INTEGRAR COM SEU SISTEMA
def corrigir_vinculos_licenca_premio():
    """
    Função principal para corrigir vínculos nulos nas tabelas de licença-prêmio
    """
    try:
        # Caminho do arquivo Access
        access_path = r"Z:\SUPGDP\SISTEMA_SGDP\Samuel\ALTERADOS\CÁLCULO LICENÇA PRÊMIO.accdb"
        
        # Cria instância do tratamento
        tratamento = TratamentoLicencaPremioORM(access_path, db.session)
        
        print(" Iniciando tratamento dos dados...")
        print(" Aplicando filtros: Vínculos ATIVOS + SEM aposentadoria por invalidez")
        success = tratamento.processar_todas_tabelas()
        
        if success:
            print(" Tratamento concluído com sucesso!")
            return jsonify({
                "status": "success",
                "message": "Vínculos corrigidos com sucesso! Filtros aplicados: ativos + sem aposentadoria por invalidez",
                "filtros_aplicados": {
                    "vinculos_ativos": "data_fim IS NULL",
                    "excluidos_aposentadoria_invalidez": True,
                    "um_vinculo_por_cpf": "mais recente"
                },
                "arquivos_gerados": [
                    "TODOS_AFASTAMENTOS_corrigida.csv",
                    "LICENCA_PREMIO_corrigida.csv", 
                    "AVERBACAO_corrigida.csv",
                    "relatorio_correcoes.csv"
                ],
                "observacoes": {
                    "coluna_obs": "Indica se o vínculo foi encontrado (Sim) ou não (Não)",
                    "qualidade_dados": "Apenas vínculos ativos e sem aposentadoria por invalidez"
                }
            })
        else:
            return jsonify({
                "status": "error",
                "message": "Falha no tratamento dos dados."
            }), 500
            
    except Exception as e:
        print(f" Erro na função principal: {e}")
        return jsonify({
            "status": "error",
            "message": f"Erro ao corrigir vínculos: {str(e)}"
        }), 500

if __name__ == "__main__":

    # Inicialização
    driver = None
    app = create_context()

    # Cria o contexto do app
    with app.app_context():
        corrigir_vinculos_licenca_premio()