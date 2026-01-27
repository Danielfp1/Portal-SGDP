# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para atualizar a coluna vaga_id na tabela SGDP_SISTEMA_DE_FCS_SERVIDORES
   baseado na correspondência através da cadeia: ramificado → geral → unificado → vagas.
   Processa apenas registros do mês atual."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
import pandas as pd
from datetime import datetime, date
from sqlalchemy import text
from calendar import monthrange

try:
    from app.config.db import db
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Funções de Análise
# =================================================================================================================================================================

def obter_referencia_mes_atual():
    """
    Obtém a referencia_id do mês atual baseado na tabela SGDP_REFERENCIAS.
    """
    try:
        print(f"\n=== IDENTIFICANDO REFERÊNCIA DO MÊS ATUAL ===")
        
        # Obtém mês e ano atuais
        data_atual = datetime.now()
        mes_atual = data_atual.month
        ano_atual = data_atual.year
        
        print(f"Data atual: {data_atual.strftime('%d/%m/%Y')}")
        print(f"Mês atual: {mes_atual}")
        print(f"Ano atual: {ano_atual}")
        
        # Busca a referência na tabela SGDP_REFERENCIAS
        query_referencia = text("""
            SELECT 
                id as referencia_id,
                mes,
                ano
            FROM SGDP_REFERENCIAS
            WHERE mes = :mes_atual
            AND ano = :ano_atual
        """)
        
        resultado = db.session.execute(query_referencia, {
            'mes_atual': mes_atual,
            'ano_atual': ano_atual
        }).first()
        
        if resultado:
            referencia_id = resultado.referencia_id
            print(f"Referência encontrada: ID {referencia_id} (mês {resultado.mes}/{resultado.ano})")
            return referencia_id, mes_atual, ano_atual
        else:
            print(f"Nenhuma referência encontrada para {mes_atual}/{ano_atual}")
            
            # Mostra referências disponíveis
            query_disponiveis = text("""
                SELECT TOP 10
                    id as referencia_id,
                    mes,
                    ano
                FROM SGDP_REFERENCIAS
                ORDER BY ano DESC, mes DESC
            """)
            
            disponiveis = db.session.execute(query_disponiveis).fetchall()
            
            print(f"\nReferências disponíveis (últimas 10):")
            for ref in disponiveis:
                print(f"  ID {ref.referencia_id}: {ref.mes}/{ref.ano}")
            
            return None, mes_atual, ano_atual
        
    except Exception as e:
        print(f"Erro ao obter referência do mês atual: {e}")
        import traceback
        traceback.print_exc()
        return None, None, None

def calcular_periodo_mes_atual(mes_atual, ano_atual):
    """
    Calcula o período do mês atual (primeiro e último dia).
    """
    try:
        from calendar import monthrange
        
        # Primeiro dia do mês
        primeiro_dia = date(ano_atual, mes_atual, 1)
        
        # Último dia do mês
        ultimo_dia_numero = monthrange(ano_atual, mes_atual)[1]
        ultimo_dia = date(ano_atual, mes_atual, ultimo_dia_numero)
        
        print(f"Período do mês atual: {primeiro_dia} a {ultimo_dia}")
        
        return primeiro_dia, ultimo_dia
        
    except Exception as e:
        print(f"Erro ao calcular período do mês: {e}")
        return None, None

def analisar_servidores_sem_vaga(referencia_id):
    """
    Analisa quantos servidores do mês atual não têm vaga_id preenchida.
    """
    try:
        print(f"\n=== ANALISANDO SERVIDORES SEM VAGA_ID ===")
        
        query_analise = text("""
            SELECT 
                COUNT(*) as total_servidores,
                COUNT(sfs.vaga_id) as com_vaga_id,
                COUNT(*) - COUNT(sfs.vaga_id) as sem_vaga_id
            FROM SGDP_SISTEMA_DE_FCS_SERVIDORES sfs
            INNER JOIN SGDP_RUBRICAS_VINCULOS rv ON sfs.rubrica_id = rv.id
            WHERE rv.referencia_id = :referencia_id
            )
        """)
        
        resultado = db.session.execute(query_analise, {
            'referencia_id': referencia_id
        }).first()
        
        print(f"Situação atual dos servidores (mês atual):")
        print(f"  - Total de servidores: {resultado.total_servidores}")
        print(f"  - Com vaga_id preenchida: {resultado.com_vaga_id}")
        print(f"  - Sem vaga_id: {resultado.sem_vaga_id}")
        
        if resultado.total_servidores > 0:
            percentual_sem_vaga = (resultado.sem_vaga_id / resultado.total_servidores) * 100
            print(f"  - Percentual sem vaga_id: {percentual_sem_vaga:.1f}%")
        
        return resultado.sem_vaga_id
        
    except Exception as e:
        print(f"Erro ao analisar servidores: {e}")
        import traceback
        traceback.print_exc()
        return 0

def buscar_servidores_para_atualizar(referencia_id):
    """
    Busca servidores do mês atual que precisam ter vaga_id atualizada.
    """
    try:
        print(f"\n=== BUSCANDO SERVIDORES PARA ATUALIZAR ===")
        
        query_servidores = text("""
            SELECT 
                sfs.id as servidor_id,
                sfs.fc_id as ramificado_id,
                sfs.vaga_id as vaga_id_atual,
                sfs.vinculo_id,
                rv.rubrica_id,
                r.nome_abreviado as nome_rubrica
            FROM SGDP_SISTEMA_DE_FCS_SERVIDORES sfs
            INNER JOIN SGDP_RUBRICAS_VINCULOS rv ON sfs.rubrica_id = rv.id
            LEFT JOIN SGDP_RUBRICAS r ON rv.rubrica_id = r.id
            WHERE rv.referencia_id = :referencia_id
            )
            AND sfs.fc_id IS NOT NULL
            ORDER BY sfs.vinculo_id, sfs.id
        """)
        
        resultados = db.session.execute(query_servidores, {
            'referencia_id': referencia_id
        }).fetchall()
        
        print(f"Servidores encontrados para processamento: {len(resultados)}")
        
        # Converte para lista de dicionários
        servidores_dados = []
        sem_vaga_id = 0
        com_vaga_id = 0
        
        for resultado in resultados:
            servidor_info = {
                'servidor_id': resultado.servidor_id,
                'ramificado_id': resultado.ramificado_id,
                'vaga_id_atual': resultado.vaga_id_atual,
                'vinculo_id': resultado.vinculo_id,
                'rubrica_id': resultado.rubrica_id,
                'nome_rubrica': resultado.nome_rubrica
            }
            
            servidores_dados.append(servidor_info)
            
            if resultado.vaga_id_atual:
                com_vaga_id += 1
            else:
                sem_vaga_id += 1
        
        print(f"Estatísticas:")
        print(f"  - Servidores com vaga_id: {com_vaga_id}")
        print(f"  - Servidores sem vaga_id: {sem_vaga_id}")
        
        # Mostra alguns exemplos
        print(f"\nExemplos (primeiros 10 servidores):")
        for i, servidor in enumerate(servidores_dados[:10]):
            vaga_status = f"vaga_id: {servidor['vaga_id_atual']}" if servidor['vaga_id_atual'] else "SEM vaga_id"
            print(f"  {i+1:2d}. Servidor ID: {servidor['servidor_id']} | Ramificado ID: {servidor['ramificado_id']} | {vaga_status}")
        
        return servidores_dados
        
    except Exception as e:
        print(f"Erro ao buscar servidores: {e}")
        import traceback
        traceback.print_exc()
        return []

def criar_mapeamento_ramificado_para_vaga(primeiro_dia):
    """
    Cria o mapeamento da cadeia: ramificado → geral → unificado → vagas.
    """
    try:
        print(f"\n=== CRIANDO MAPEAMENTO RAMIFICADO → VAGA ===")
        
        query_mapeamento = text("""
            SELECT 
                r.id as ramificado_id,
                r.fc_id as geral_id,
                g.fc_unificada_id as unificado_id,
                v.id as vaga_id,
                r.caracteristica as ramificado_caracteristica,
                g.simbolo as geral_simbolo,
                u.simbolo as unificado_simbolo,
                v.extinta as vaga_extinta,
                -- Verifica se a vaga está ocupada
                CASE 
                    WHEN s.id IS NOT NULL THEN 1 
                    ELSE 0 
                END as vaga_ocupada
            FROM SGDP_SISTEMA_DE_FCS_RAMIFICADO r
            INNER JOIN SGDP_SISTEMA_DE_FCS_GERAL g ON r.fc_id = g.id
            INNER JOIN SGDP_SISTEMA_DE_FCS_UNIFICADO u ON g.fc_unificada_id = u.id
            INNER JOIN SGDP_SISTEMA_DE_FCS_VAGAS v ON v.fc_unificado_id = u.id
            LEFT JOIN SGDP_SISTEMA_DE_FCS_SERVIDORES s ON s.vaga_id = v.id 
                AND (s.data_fim IS NULL OR s.data_fim > :primeiro_dia)
            WHERE v.extinta = 0
            ORDER BY r.id, v.id
        """)
        
        resultados = db.session.execute(query_mapeamento, {
            'primeiro_dia': primeiro_dia
        }).fetchall()
        
        print(f"Mapeamentos encontrados: {len(resultados)}")
        
        # Organiza por ramificado_id
        mapeamento = {}
        vagas_disponiveis = {}
        vagas_ocupadas = {}
        
        for resultado in resultados:
            ramificado_id = resultado.ramificado_id
            vaga_id = resultado.vaga_id
            vaga_ocupada = bool(resultado.vaga_ocupada)
            
            if ramificado_id not in mapeamento:
                mapeamento[ramificado_id] = {
                    'geral_id': resultado.geral_id,
                    'unificado_id': resultado.unificado_id,
                    'geral_simbolo': resultado.geral_simbolo,
                    'unificado_simbolo': resultado.unificado_simbolo,
                    'ramificado_caracteristica': resultado.ramificado_caracteristica,
                    'vagas_disponiveis': [],
                    'vagas_ocupadas': [],
                    'total_vagas': 0
                }
            
            mapeamento[ramificado_id]['total_vagas'] += 1
            
            if vaga_ocupada:
                mapeamento[ramificado_id]['vagas_ocupadas'].append(vaga_id)
                if ramificado_id not in vagas_ocupadas:
                    vagas_ocupadas[ramificado_id] = []
                vagas_ocupadas[ramificado_id].append(vaga_id)
            else:
                mapeamento[ramificado_id]['vagas_disponiveis'].append(vaga_id)
                if ramificado_id not in vagas_disponiveis:
                    vagas_disponiveis[ramificado_id] = []
                vagas_disponiveis[ramificado_id].append(vaga_id)
        
        print(f"Ramificados únicos com vagas: {len(mapeamento)}")
        
        # Estatísticas
        total_vagas = sum(info['total_vagas'] for info in mapeamento.values())
        total_disponiveis = sum(len(info['vagas_disponiveis']) for info in mapeamento.values())
        total_ocupadas = sum(len(info['vagas_ocupadas']) for info in mapeamento.values())
        
        print(f"Estatísticas de vagas:")
        print(f"  - Total de vagas: {total_vagas}")
        print(f"  - Vagas disponíveis: {total_disponiveis}")
        print(f"  - Vagas ocupadas: {total_ocupadas}")
        
        # Mostra alguns exemplos
        print(f"\nExemplos de mapeamento (primeiros 5):")
        for i, (ramificado_id, info) in enumerate(list(mapeamento.items())[:5]):
            print(f"  {i+1}. Ramificado {ramificado_id} ({info['ramificado_caracteristica']}):")
            print(f"     → Geral: {info['geral_id']} ({info['geral_simbolo']})")
            print(f"     → Unificado: {info['unificado_id']} ({info['unificado_simbolo']})")
            print(f"     → Vagas: {info['total_vagas']} total, {len(info['vagas_disponiveis'])} disponíveis")
        
        return mapeamento, vagas_disponiveis
        
    except Exception as e:
        print(f"Erro ao criar mapeamento: {e}")
        import traceback
        traceback.print_exc()
        return {}, {}

# =================================================================================================================================================================
# Função de Atualização
# =================================================================================================================================================================

def atualizar_vaga_id_servidores(servidores_dados, mapeamento, vagas_disponiveis):
    """
    Atualiza a coluna vaga_id dos servidores baseado no mapeamento.
    """
    try:
        print(f"\n=== ATUALIZANDO VAGA_ID DOS SERVIDORES ===")
        
        if not servidores_dados:
            print("Nenhum servidor para atualizar!")
            return False
        
        atualizacoes_planejadas = []
        sem_vaga_disponivel = []
        ja_tem_vaga = []
        
        # Controla a distribuição de vagas
        vagas_usadas = {}
        
        for servidor in servidores_dados:
            servidor_id = servidor['servidor_id']
            ramificado_id = servidor['ramificado_id']
            vaga_id_atual = servidor['vaga_id_atual']
            
            # Se já tem vaga_id, pula
            if vaga_id_atual:
                ja_tem_vaga.append({
                    'servidor_id': servidor_id,
                    'vaga_id_atual': vaga_id_atual,
                    'ramificado_id': ramificado_id
                })
                continue
            
            # Verifica se existe mapeamento para este ramificado
            if ramificado_id not in mapeamento:
                sem_vaga_disponivel.append({
                    'servidor_id': servidor_id,
                    'ramificado_id': ramificado_id,
                    'motivo': 'Ramificado não encontrado no mapeamento'
                })
                continue
            
            # Verifica se há vagas disponíveis
            if ramificado_id not in vagas_disponiveis or not vagas_disponiveis[ramificado_id]:
                sem_vaga_disponivel.append({
                    'servidor_id': servidor_id,
                    'ramificado_id': ramificado_id,
                    'motivo': 'Nenhuma vaga disponível'
                })
                continue
            
            # Inicializa controle de vagas usadas para este ramificado
            if ramificado_id not in vagas_usadas:
                vagas_usadas[ramificado_id] = []
            
            # Encontra uma vaga disponível que ainda não foi usada
            vaga_id_escolhida = None
            for vaga_id in vagas_disponiveis[ramificado_id]:
                if vaga_id not in vagas_usadas[ramificado_id]:
                    vaga_id_escolhida = vaga_id
                    vagas_usadas[ramificado_id].append(vaga_id)
                    break
            
            if vaga_id_escolhida:
                atualizacoes_planejadas.append({
                    'servidor_id': servidor_id,
                    'vaga_id_nova': vaga_id_escolhida,
                    'ramificado_id': ramificado_id,
                    'geral_simbolo': mapeamento[ramificado_id]['geral_simbolo'],
                    'unificado_simbolo': mapeamento[ramificado_id]['unificado_simbolo']
                })
            else:
                sem_vaga_disponivel.append({
                    'servidor_id': servidor_id,
                    'ramificado_id': ramificado_id,
                    'motivo': 'Todas as vagas já foram atribuídas'
                })
        
        # Relatório do planejamento
        print(f"\n=== RELATÓRIO DO PLANEJAMENTO ===")
        print(f"Atualizações planejadas: {len(atualizacoes_planejadas)}")
        print(f"Servidores já com vaga: {len(ja_tem_vaga)}")
        print(f"Sem vaga disponível: {len(sem_vaga_disponivel)}")
        
        if not atualizacoes_planejadas:
            print("Nenhuma atualização necessária!")
            return True
        
        # Mostra alguns exemplos
        print(f"\nExemplos de atualizações (primeiros 10):")
        for i, atualizacao in enumerate(atualizacoes_planejadas[:10]):
            print(f"  {i+1:2d}. Servidor {atualizacao['servidor_id']}: vaga_id = {atualizacao['vaga_id_nova']} (Ramificado {atualizacao['ramificado_id']})")
        
        # Confirma execução
        resposta = input(f"\nDeseja executar {len(atualizacoes_planejadas)} atualizações? (s/N): ")
        if resposta.lower() not in ['s', 'sim', 'y', 'yes']:
            print("Atualização cancelada pelo usuário")
            return False
        
        # Executa atualizações
        print(f"\nExecutando atualizações...")
        atualizados = 0
        erros = 0
        
        for i, atualizacao in enumerate(atualizacoes_planejadas):
            try:
                if i % 100 == 0:
                    print(f"  Atualizando {i+1}/{len(atualizacoes_planejadas)}...")
                
                # Converte tipos se necessário
                servidor_id = atualizacao['servidor_id']
                vaga_id_nova = atualizacao['vaga_id_nova']
                
                if hasattr(servidor_id, 'item'):
                    servidor_id = servidor_id.item()
                else:
                    servidor_id = int(servidor_id)
                
                if hasattr(vaga_id_nova, 'item'):
                    vaga_id_nova = vaga_id_nova.item()
                else:
                    vaga_id_nova = int(vaga_id_nova)
                
                # Query de update
                query_update = text("""
                    UPDATE SGDP_SISTEMA_DE_FCS_SERVIDORES
                    SET vaga_id = :vaga_id_nova,
                        atualizado_em = :atualizado_em
                    WHERE id = :servidor_id
                """)
                
                resultado = db.session.execute(query_update, {
                    'vaga_id_nova': vaga_id_nova,
                    'atualizado_em': datetime.now(),
                    'servidor_id': servidor_id
                })
                
                if resultado.rowcount > 0:
                    atualizados += 1
                else:
                    erros += 1
                    print(f"    Erro: Nenhuma linha afetada para Servidor ID {servidor_id}")
                
                # Commit a cada 100 registros
                if (i + 1) % 100 == 0:
                    db.session.commit()
                    print(f"    Commit realizado após {i+1} atualizações")
                
            except Exception as e:
                erros += 1
                print(f"    Erro ao atualizar Servidor ID {atualizacao.get('servidor_id', 'N/A')}: {e}")
                continue
        
        # Commit final
        db.session.commit()
        
        print(f"\n=== RESULTADO DA ATUALIZAÇÃO ===")
        print(f"Total processado: {len(atualizacoes_planejadas)}")
        print(f"Atualizados com sucesso: {atualizados}")
        print(f"Erros: {erros}")
        
        if len(atualizacoes_planejadas) > 0:
            taxa_sucesso = (atualizados / len(atualizacoes_planejadas)) * 100
            print(f"Taxa de sucesso: {taxa_sucesso:.1f}%")
        
        # Relatório de problemas
        if sem_vaga_disponivel:
            print(f"\nServidores sem vaga disponível (primeiros 10):")
            for i, item in enumerate(sem_vaga_disponivel[:10]):
                print(f"  {i+1}. Servidor {item['servidor_id']}: {item['motivo']}")
        
        return atualizados > 0
        
    except Exception as e:
        print(f"Erro durante atualização: {e}")
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return False

# =================================================================================================================================================================
# Função Principal
# =================================================================================================================================================================

def executar_atualizacao_vaga_id():
    """
    Executa todo o processo de atualização da coluna vaga_id.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== ATUALIZAÇÃO VAGA_ID EM SGDP_SISTEMA_DE_FCS_SERVIDORES ===\n")
        print("Cadeia de relacionamento: ramificado → geral → unificado → vagas")
        print("Processando apenas registros do mês atual")
        print("=" * 70)
        
        try:
            # 1. Obtém referência do mês atual
            referencia_id, mes_atual, ano_atual = obter_referencia_mes_atual()
            
            if not referencia_id:
                print("Não foi possível identificar a referência do mês atual!")
                return False
            
            # 2. Analisar servidores sem vaga
            sem_vaga_id = analisar_servidores_sem_vaga(referencia_id)
            if sem_vaga_id == 0:
                print("Todos os servidores já possuem vaga_id preenchida!")
                return True
            
            # 3. Busca servidores para atualizar
            print("\nETAPA 2: Buscando servidores para atualizar...")
            servidores_dados = buscar_servidores_para_atualizar(referencia_id)
            
            if not servidores_dados:
                print("Nenhum servidor encontrado para atualizar!")
                return False
            
            # 4. Cria mapeamento ramificado → vaga
            print("\nETAPA 3: Criando mapeamento ramificado → vaga...")
            mapeamento, vagas_disponiveis = criar_mapeamento_ramificado_para_vaga()
            
            if not mapeamento:
                print("Falha ao criar mapeamento!")
                return False
            
            # 5. Atualiza vaga_id dos servidores
            print("\nETAPA 4: Atualizando vaga_id dos servidores...")
            sucesso = atualizar_vaga_id_servidores(servidores_dados, mapeamento, vagas_disponiveis)
            
            if sucesso:
                # 6. Análise final
                print("\nETAPA 5: Análise final...")
                analisar_servidores_sem_vaga()
                
                print("\nATUALIZAÇÃO CONCLUÍDA COM SUCESSO!")
                return True
            else:
                print("\nFALHA NA ATUALIZAÇÃO!")
                return False
            
        except Exception as e:
            print(f"ERRO GERAL: {e}")
            import traceback
            traceback.print_exc()
            return False

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    print("=== SCRIPT DE ATUALIZAÇÃO VAGA_ID ===\n")
    
    try:
        executar_atualizacao_vaga_id()
            
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
    except Exception as e:
        print(f"Erro inesperado: {e}")
        import traceback
        traceback.print_exc()