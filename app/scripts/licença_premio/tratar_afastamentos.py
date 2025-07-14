# Imports de terceiros
import pyodbc
import pandas as pd
from flask import jsonify
from datetime import date
from sqlalchemy import create_engine
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

# Imports locais
from app.config.db import db
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.config.config import create_context
# 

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
        Busca vínculos do SQL Server usando SQLAlchemy ORM
        """
        try:
            # Query usando ORM - pega o vínculo mais recente por CPF
            query = self.db.query(
                Servidor.cpf,
                Vinculo.id.label('vinculo_id'),
                Vinculo.data_inicio
            ).join(
                Vinculo, Servidor.id == Vinculo.servidor_id
            ).filter(
                Servidor.cpf.isnot(None)
            ).order_by(
                Servidor.cpf, 
                Vinculo.data_inicio.desc(), 
                Vinculo.id.desc()
            )
            
            # Executar query
            resultados = query.all()
            
            # Converter para DataFrame e pegar apenas o primeiro (mais recente) por CPF
            data = []
            cpfs_processados = set()
            
            for resultado in resultados:
                if resultado.cpf not in cpfs_processados:
                    data.append({
                        'cpf': resultado.cpf,
                        'vinculo_id': resultado.vinculo_id
                    })
                    cpfs_processados.add(resultado.cpf)
            
            df_vinculos = pd.DataFrame(data)
            
            print(f" Carregados {len(df_vinculos)} vínculos do SQL Server")
            return df_vinculos
            
        except Exception as e:
            print(f" Erro ao buscar vínculos SQL Server: {e}")
            return None
    
    def buscar_vinculos_alternativos(self):
        """
        Método alternativo usando subquery para vinculos únicos por CPF
        """
        try:
            from sqlalchemy import func
            
            # Subquery para pegar o vínculo mais recente por CPF
            subquery = self.db.query(
                Servidor.cpf,
                func.max(Vinculo.id).label('max_vinculo_id')
            ).join(
                Vinculo, Servidor.id == Vinculo.servidor_id
            ).filter(
                Servidor.cpf.isnot(None)
            ).group_by(
                Servidor.cpf
            ).subquery()
            
            # Query principal
            query = self.db.query(
                Servidor.cpf,
                Vinculo.id.label('vinculo_id')
            ).join(
                Vinculo, Servidor.id == Vinculo.servidor_id
            ).join(
                subquery, 
                (Servidor.cpf == subquery.c.cpf) & 
                (Vinculo.id == subquery.c.max_vinculo_id)
            )
            
            resultados = query.all()
            
            df_vinculos = pd.DataFrame([{
                'cpf': r.cpf,
                'vinculo_id': r.vinculo_id
            } for r in resultados])
            
            print(f" Carregados {len(df_vinculos)} vínculos únicos do SQL Server")
            return df_vinculos
            
        except Exception as e:
            print(f" Erro ao buscar vínculos alternativos: {e}")
            return None
    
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
                df_vinculos_corretos, 
                left_on=coluna_cpf, 
                right_on='cpf', 
                how='left',
                suffixes=('', '_correto')
            )
            
            #  CRIA A COLUNA OBS BASEADA NA DISPONIBILIDADE DO VÍNCULO
            # Verifica se o vínculo foi encontrado no merge
            df_corrigido['Obs'] = df_corrigido.apply(
                lambda row: 'Sim' if pd.notna(row['vinculo_id']) else 'Não', 
                axis=1
            )
            
            #  DETALHAMENTO DA LÓGICA OBS
            # Se o vínculo original estava nulo E foi encontrado um vínculo correto = "Sim"
            # Se o vínculo original estava nulo E NÃO foi encontrado um vínculo correto = "Não"
            # Se o vínculo original já existia = "Sim" (não precisava de correção)
            mask_nulo_original = df_tabela[coluna_vinculo].isna()
            
            # Aplica a lógica mais específica
            df_corrigido['Obs'] = df_corrigido.apply(
                lambda row: self._definir_obs_status(
                    row, 
                    coluna_vinculo, 
                    mask_nulo_original.loc[row.name] if row.name in mask_nulo_original.index else False
                ), 
                axis=1
            )
            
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
    
    def _definir_obs_status(self, row, coluna_vinculo, era_nulo_original):
        """
        Define o status da coluna Obs baseado na lógica de correção
        """
        try:
            # Se o vínculo original já existia (não era nulo)
            if not era_nulo_original:
                return 'Sim'
            
            # Se o vínculo original era nulo
            if era_nulo_original:
                # Se encontrou um vínculo para correção
                if pd.notna(row.get('vinculo_id')):
                    return 'Sim'
                else:
                    return 'Não'
            
            # Caso padrão
            return 'Não'
            
        except Exception as e:
            print(f" Erro ao definir status Obs: {e}")
            return 'Não'
    
    def salvar_tabela_corrigida(self, df, nome_tabela, destino='csv'):
        """Salva tabela corrigida"""
        
        caminho_destino = r"Z:\\SUPGDP\\SISTEMA_SGDP\\Gabriel\\LicencaPremio"
        try:
            if destino == 'csv':
                arquivo = os.path.join(caminho_destino, f"{nome_tabela}_corrigida.csv")
                df.to_csv(arquivo, index=False, encoding='utf-8-sig')
                print(f" Tabela salva em: {arquivo}")
                
            elif destino == 'excel':
                arquivo = os.path.join(caminho_destino, f"{nome_tabela}_corrigida.xlsx")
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
            df_vinculos = self.buscar_vinculos_sql_server()
            if df_vinculos is None:
                print(" Tentando método alternativo...")
                df_vinculos = self.buscar_vinculos_alternativos()
                if df_vinculos is None:
                    return False
            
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
        print("\n" + "="*60)
        print(" RELATÓRIO FINAL DE CORREÇÕES")
        print("="*60)
        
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
        print("="*60)
        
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
        success = tratamento.processar_todas_tabelas()
        
        if success:
            print(" Tratamento concluído com sucesso!")
            return jsonify({
                "status": "success",
                "message": "Vínculos corrigidos com sucesso! Nova coluna 'Obs' adicionada.",
                "arquivos_gerados": [
                    "TODOS_AFASTAMENTOS_corrigida.csv",
                    "LICENCA_PREMIO_corrigida.csv", 
                    "AVERBACAO_corrigida.csv",
                    "relatorio_correcoes.csv"
                ],
                "observacoes": {
                    "coluna_obs": "Indica se o vínculo foi encontrado (Sim) ou não (Não)",
                    "logica": "Sim = Vínculo encontrado ou já existia; Não = Vínculo não encontrado"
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

# FUNÇÃO PARA BUSCAR ESTATÍSTICAS DOS VÍNCULOS
def buscar_estatisticas_vinculos():
    """
    Busca estatísticas dos vínculos para análise
    """
    try:
        from sqlalchemy import func
        
        # Estatísticas gerais
        total_servidores = db.session.query(func.count(Servidor.id)).scalar()
        total_vinculos = db.session.query(func.count(Vinculo.id)).scalar()
        
        # Servidores com múltiplos vínculos
        servidores_multiplos_vinculos = db.session.query(
            func.count(Servidor.id)
        ).join(
            Vinculo, Servidor.id == Vinculo.servidor_id
        ).group_by(
            Servidor.id
        ).having(
            func.count(Vinculo.id) > 1
        ).count()
        
        # Vínculos ativos por data
        vinculos_ativos = db.session.query(
            func.count(Vinculo.id)
        ).filter(
            Vinculo.data_inicio <= date.today()
        ).scalar()
        
        return jsonify({
            "status": "success",
            "estatisticas": {
                "total_servidores": total_servidores,
                "total_vinculos": total_vinculos,
                "servidores_multiplos_vinculos": servidores_multiplos_vinculos,
                "vinculos_ativos": vinculos_ativos,
                "media_vinculos_por_servidor": round(total_vinculos / total_servidores, 2) if total_servidores > 0 else 0
            }
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Erro ao buscar estatísticas: {str(e)}"
        }), 500
    
if __name__ == "__main__":

    # Inicialização
    driver = None
    app = create_context()

    # Cria o contexto do app
    with app.app_context():
        corrigir_vinculos_licenca_premio()