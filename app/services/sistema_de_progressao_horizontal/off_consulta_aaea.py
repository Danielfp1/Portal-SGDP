# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular a tabela de progressão horizontal com servidores AAE-A ativos."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import time
import sys
import os
import threading
from multiprocessing import Process, Queue
from queue import Empty
import logging
from datetime import datetime, timedelta

# Imports de terceiros
from sqlalchemy import text
from flask import has_app_context

# Imports locais
try:
    from app.config.db import db
    from app.models.sistema_de_progressao_horizontal.ProgressaoHorizontal import ProgressaoHorizontal
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))
    from app.config.config import create_context
    from app.config.db import db
    from app.models.sistema_de_progressao_horizontal.ProgressaoHorizontal import ProgressaoHorizontal

# ==================================================================================================================================================================
# Funções auxiliares
# ==================================================================================================================================================================

def buscar_servidores_aae_db():
    """
    Busca servidores AAE-A ativos no banco de dados.
    """
    
    def _buscar_servidores_aae_db():
        
        # Query para buscar servidores AAE-A ativos
        rows = db.session.execute(text("""
            SELECT DISTINCT
                s.nome,
                s.cpf,
                v.vinculo,
                v.data_inicio,
                v.id as vinculo_id
            FROM SGDP_SERVIDORES s
            INNER JOIN SGDP_VINCULOS v ON s.id = v.servidor_id
            INNER JOIN SGDP_MODULACOES m ON v.id = m.vinculo_id
            WHERE m.funcao_id = 489
            AND v.data_fim IS NULL
            AND m.data_retirada IS NULL
            ORDER BY s.nome
        """)).all()
        
        # Converte para lista de dicionários
        servidores = []
        for row in rows:
            servidores.append({
                'nome': row.nome,
                'cpf': row.cpf,
                'vinculo': row.vinculo,
                'data_inicio': row.data_inicio,
                'vinculo_id': row.vinculo_id
            })
        
        return servidores
    
    # Verifica se a aplicação está rodando com contexto
    if not has_app_context():
        app = create_context()
        with app.app_context():
            return _buscar_servidores_aae_db()
    else:
        return _buscar_servidores_aae_db()

def buscar_ultima_progressao(vinculo_id):
    """
    Busca a data da última progressão horizontal para um vínculo específico.
    """
    
    tipos_progressao = [
        'Progressão Horizontal por Antiguidade',
        'Progressão Horizontal por Decisão Judicial',
        'Progressão Horizontal por Decisão Judicial - Instituidor de Pensão Previdenciária',
        'Progressão Horizontal por Merecimento',
        'Progressão Horizontal por Merecimento - Agente Admin. Educacional'
    ]
    
    placeholders = ','.join([':tipo' + str(i) for i in range(len(tipos_progressao))])
    params = {'vinculo_id':vinculo_id}

    for i, tipo in enumerate(tipos_progressao):
        params[f'tipo{i}'] = tipo

    result = db.session.execute(text(f"""
        SELECT MAX(o.data_de_inicio) as ultima_progressao
        FROM SGDP_OCORRENCIAS o
        WHERE o.vinculo_id = :vinculo_id
        AND o.tipo_de_ocorrencia IN ('{placeholders}')
        AND o.data_de_invalidacao IS NULL
    """), params).first()
    
    return result.ultima_progressao if result and result.ultima_progressao else None

def processar_servidor(servidor):
    """
    Processa um servidor individual para inserção/atualização na tabela de progressão.
    """
    
    try:
        # Busca a última progressão
        ultima_progressao = buscar_ultima_progressao(servidor['vinculo_id'])
        
        # Verifica se já existe registro para este CPF
        registro_existente = ProgressaoHorizontal.query.filter_by(cpf=servidor['cpf']).first()
        
        if registro_existente:
                # Atualiza registro existente se necessário
                atualizado = False
                
                if registro_existente.nome != servidor['nome']:
                    registro_existente.nome = servidor['nome']
                    atualizado = True
                
                vinculo_str = str(servidor['vinculo']) if servidor['vinculo'] else None
                if registro_existente.vinculo != vinculo_str:
                    registro_existente.vinculo = vinculo_str
                    atualizado = True
                
                if registro_existente.data_inicio != servidor['data_inicio']:
                    registro_existente.data_inicio = servidor['data_inicio']
                    atualizado = True
                
                if registro_existente.data_ultima_progressao != ultima_progressao:
                    registro_existente.data_ultima_progressao = ultima_progressao
                    atualizado = True
                
                if atualizado:
                    registro_existente.atualizado_em = datetime.now()
                    db.session.commit()
                    print(f"Registro atualizado com sucesso!")
                    return {'acao': 'atualizado', 'cpf': servidor['cpf'], 'nome': servidor['nome']}
                else:
                    print(f" Nenhuma alteração necessária")
                    return {'acao': 'sem_alteracao', 'cpf': servidor['cpf'], 'nome': servidor['nome']}
            
        else:
            print(f"  Criando novo registro para CPF: {servidor['cpf']}")
            # Cria novo registro
            novo_registro = ProgressaoHorizontal(
                nome=servidor['nome'],
                cpf=servidor['cpf'],
                vinculo=str(servidor['vinculo']) if servidor['vinculo'] else None,
                tipo_prof=10,  # Fixo para AAE-A
                referencia='A',  # Assumindo referência A para AAE-A
                data_inicio=servidor['data_inicio'],
                data_ultima_progressao=ultima_progressao,
                impedido=False
            )
            
            db.session.add(novo_registro)
            db.session.commit()
            print(f"Novo registro inserido com sucesso!")
            
            return {'acao': 'inserido', 'cpf': servidor['cpf'], 'nome': servidor['nome']}
    
    except Exception as e:
        print(f"Erro ao processar servidor {servidor['cpf']}: {str(e)}")
        db.session.rollback()
        return {'acao': 'erro', 'cpf': servidor['cpf'], 'nome': servidor['nome'], 'erro': str(e)}

def processar_servidores_chunk(servidores_chunk, result_queue):
    """
    Processa um chunk de servidores.
    """
    
    app = create_context()

    with app.app_context():
        resultados = []

        for servidor in servidores_chunk:
            try:
                resultado = processar_servidor(servidor)
                resultados.append(resultado)
                
            except Exception as e:
                resultados.append({
                    'acao': 'erro_geral',
                    'cpf': servidor.get('cpf', 'N/A'),
                    'nome': servidor.get('nome', 'N/A'),
                    'erro': str(e)
                })
        
        # Envia resultados para a queue
        result_queue.put(resultados)

def atualizar_estatisticas(resultados):
    """
    Atualiza e exibe estatísticas do processamento.
    """
    
    stats = {
        'inseridos': 0,
        'atualizados': 0,
        'sem_alteracao': 0,
        'erros': 0
    }
    
    for resultado in resultados:
        if resultado['acao'] == 'inserido':
            stats['inseridos'] += 1
            print(f"  Inserido: {resultado['nome']} (CPF: {resultado['cpf']})")
        elif resultado['acao'] == 'atualizado':
            stats['atualizados'] += 1
            print(f"  Atualizado: {resultado['nome']} (CPF: {resultado['cpf']})")
        elif resultado['acao'] == 'sem_alteracao':
            stats['sem_alteracao'] += 1
            print(f"   Sem alteração: {resultado['nome']} (CPF: {resultado['cpf']})")
        else:
            stats['erros'] += 1
            print(f"  Erro: {resultado['nome']} (CPF: {resultado['cpf']}) - {resultado.get('erro', 'Erro desconhecido')}")
    
    return stats

def result_writer(result_queue):
    """
    Processa os resultados da queue e atualiza estatísticas.
    """
    
    # Cria o contexto do app para acessar o banco de dados
    from app.config.config import create_context
    app = create_context()
    with app.app_context():
        
        stats_totais = {
            'inseridos': 0,
            'atualizados': 0,
            'sem_alteracao': 0,
            'erros': 0
        }
        
        # Continua buscando dados indefinidamente
        while True:
            try:
                # Pega o último resultado da fila
                resultados = result_queue.get()
                
                # Finaliza a função após sinal de finalização
                if resultados == "DONE":
                    # Exibe estatísticas finais
                    print("\n" + "="*80)
                    print("  ESTATÍSTICAS FINAIS:")
                    print(f"     Inseridos: {stats_totais['inseridos']}")
                    print(f"     Atualizados: {stats_totais['atualizados']}")
                    print(f"      Sem alteração: {stats_totais['sem_alteracao']}")
                    print(f"     Erros: {stats_totais['erros']}")
                    print(f"     Total processado: {sum(stats_totais.values())}")
                    print("="*80)
                    return
                
                # Atualiza estatísticas
                stats_chunk = atualizar_estatisticas(resultados)
                
                # Soma às estatísticas totais
                for key in stats_totais:
                    stats_totais[key] += stats_chunk[key]
                
            except Empty:
                # Continua tentando buscar resultados
                time.sleep(1)
                continue

def split_list(lst, n):
    """
    Divide uma lista em n chunks aproximadamente iguais.
    """
    k, m = divmod(len(lst), n)
    return [lst[i*k+min(i, m):(i+1)*k+min(i+1, m)] for i in range(n)]

def popular_progressao_horizontal():
    """
    Função principal para popular a tabela de progressão horizontal.
    """
    
    print("  Iniciando população da tabela de progressão horizontal...")
    
    # Busca servidores AAE-A
    logging.info("Carregando servidores AAE-A ativos.")
    servidores = buscar_servidores_aae_db()
    
    if not servidores:
        print("  Nenhum servidor AAE-A ativo encontrado.")
        return
    
    print(f"  Encontrados {len(servidores)} servidores AAE-A ativos para processar.")
    
    # Configura multiprocessing
    num_processos = min(5, len(servidores))  # Máximo 5 processos
    chunks = split_list(servidores, num_processos)
    
    logging.info("Iniciando processo de atualização.")
    result_queue = Queue()
    writer_process = Process(target=result_writer, args=(result_queue,))
    writer_process.start()
    
    logging.info("Iniciando processamento de servidores.")
    processes = []
    
    for i, chunk in enumerate(chunks):
        if chunk:  # Só cria processo se o chunk não estiver vazio
            p = Process(target=processar_servidores_chunk, args=(chunk, result_queue))
            processes.append(p)
            p.start()
            print(f"  Processo {i+1}/{len(chunks)} iniciado com {len(chunk)} servidores.")
    
    # Aguarda todos os processos terminarem
    for p in processes:
        p.join()
    
    # Envia sinal de finalização
    logging.info("Processamento de servidores finalizado.")
    result_queue.put("DONE")
    writer_process.join()
    
    print("  População da tabela de progressão horizontal concluída!")

def verificar_integridade_dados():
    """
    Verifica a integridade dos dados na tabela de progressão horizontal.
    """
    
    def _verificar_integridade():
        
        print("  VERIFICANDO INTEGRIDADE DOS DADOS...")
        print("="*60)
        
        # Estatísticas gerais
        total_registros = ProgressaoHorizontal.query.count()
        com_progressao = ProgressaoHorizontal.query.filter(
            ProgressaoHorizontal.data_ultima_progressao.isnot(None)
        ).count()
        impedidos = ProgressaoHorizontal.query.filter_by(impedido=True).count()
        sem_progressao = total_registros - com_progressao
        
        print(f"ESTATÍSTICAS GERAIS:")
        print(f"Total de registros: {total_registros}")
        print(f"Com progressão: {com_progressao}")
        print(f"Sem progressão: {sem_progressao}")
        print(f"Impedidos: {impedidos}")
        
        # Verifica registros sem vínculo
        sem_vinculo = ProgressaoHorizontal.query.filter(
            ProgressaoHorizontal.vinculo.is_(None)
        ).count()
        
        if sem_vinculo > 0:
            print(f"Sem vínculo: {sem_vinculo}")
        
        # Verifica registros com data_inicio nula
        sem_data_inicio = ProgressaoHorizontal.query.filter(
            ProgressaoHorizontal.data_inicio.is_(None)
        ).count()
        
        if sem_data_inicio > 0:
            print(f"Sem data de início: {sem_data_inicio}")
        
        print("="*60)
        
        return {
            'total': total_registros,
            'com_progressao': com_progressao,
            'sem_progressao': sem_progressao,
            'impedidos': impedidos,
            'sem_vinculo': sem_vinculo,
            'sem_data_inicio': sem_data_inicio
        }
    
    if not has_app_context():
        app = create_context()
        with app.app_context():
            return _verificar_integridade()
    else:
        return _verificar_integridade()

if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        popular_progressao_horizontal()
        verificar_integridade_dados()