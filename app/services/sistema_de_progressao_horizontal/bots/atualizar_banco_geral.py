from sqlalchemy import text, bindparam
from app.config.db import db

def atualizar_banco_geral_service():
    # Lista de tipos conforme sua documentação
    TIPOS_PROGRESSAO = [
        'Progressão Horizontal - Instituidor de Pensão Previdenciária',
        'Progressão Horizontal por Antiguidade',
        'Progressão Horizontal por Merecimento',
        'Progressão Horizontal por Decisão Judicial',
        'Erro por Vício Administrativo - Progressão',
        'Progressão Horizontal - Magistério',
        'Progressão Horizontal por Antiguidade - UEG',
        'Progressão Horizontal por Merecimento - UEG',
        'Progressão Horizontal por Decisão Judicial - Instituidor de Pensão Previdenciária',
        'Progressão Horizontal por Merecimento - Agente Admin. Educacional'
    ]

    # Query utilizando bindparam com expanding=True para resolver o erro do pyodbc
    sql = text("""
        WITH UltimaOcorrencia AS (
            SELECT 
                vinculo_id, 
                MAX(data_de_inicio) as ultima_data
            FROM Ocorrencias
            WHERE data_de_invalidacao IS NULL
              AND tipo_de_ocorrencia IN :tipos
            GROUP BY vinculo_id
        )
        UPDATE ph
        SET 
            ph.tipo_prof = v.cargo_id,
            ph.referencia = v.nivel_salarial,
            ph.data_ultima_progressao = oc.ultima_data,
            ph.atualizado_em = GETDATE()
        FROM SGDP_SISTEMA_PROGRESSAO_HORIZONTAL ph
        INNER JOIN Vinculo v ON ph.vinculo = v.vinculo
        LEFT JOIN UltimaOcorrencia oc ON v.id = oc.vinculo_id
    """).bindparams(bindparam("tipos", expanding=True)) # CRITICAL: Adiciona a expansão da lista

    # Executa a query passando a lista diretamente (não precisa de tuple() aqui)
    result = db.session.execute(sql, {"tipos": TIPOS_PROGRESSAO})
    db.session.commit()

    # Retorna a contagem de linhas afetadas
    return {"sucesso": result.rowcount}