# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================
from datetime import datetime, date
import logging
import sys
import os
# ADICIONADO: importação do 'text'
from sqlalchemy import or_, func, and_, text
import pandas as pd

# Ajuste de path para encontrar o core do app
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

# Imports locais
from app.config.config import db, create_context
from app.models.base.Vinculo import Vinculo
from app.models.base.Servidor import Servidor
from app.models.base.Unidade import Unidade
from app.models.base.Cargo import Cargo
from app.models.base.Ocorrencia import Ocorrencia

def gerar_relatorio_licencas():
    try:
        print("Iniciando consulta de licenças para relatório de eleição...")
        
        # 1. Definição dos filtros de tipo de ocorrência
        filtros_tipo = [
            Ocorrencia.tipo_de_ocorrencia.like('%Maternidade%'),
            Ocorrencia.tipo_de_ocorrencia.like('Licença para Tratamento de Saúde%'),
            Ocorrencia.tipo_de_ocorrencia.like('Licença para Aprimoramento Profissional%'),
            Ocorrencia.tipo_de_ocorrencia.like('Prorrogação de Licença para Tratamento de Saúde%'),
            Ocorrencia.tipo_de_ocorrencia.like('Licença à Gestante - Lei 13.909')
        ]

        hoje = date.today()

        # 2. Query Principal com Joins
        query = (
            db.session.query(
                Servidor.nome,
                Servidor.cpf,
                Vinculo.vinculo,
                Unidade.nome_folha.label('lotacao'),
                Cargo.descricao.label('cargo'),
                Ocorrencia.identificador,
                Ocorrencia.tipo_de_ocorrencia,
                Ocorrencia.data_da_transacao,
                Ocorrencia.data_de_inicio,
                Ocorrencia.data_de_termino,
                # CORREÇÃO: Usando text("day") em vez de func.day
                (func.datediff(text("day"), Ocorrencia.data_de_inicio, Ocorrencia.data_de_termino) + 1).label('dias')
            )
            .join(Vinculo, Ocorrencia.vinculo_id == Vinculo.id)
            .join(Servidor, Vinculo.servidor_id == Servidor.id)
            .join(Unidade, Vinculo.unidade_id == Unidade.id)
            .join(Cargo, Vinculo.cargo_id == Cargo.id)
            .filter(or_(*filtros_tipo))
            .filter(Ocorrencia.data_de_termino.isnot(None))
            .filter(Ocorrencia.data_de_invalidacao.is_(None)) 
            .filter(or_(Vinculo.data_fim.is_(None), Vinculo.data_fim > hoje))
        )

        # 3. Aplicação da Lógica Condicional de Datas/Dias
        query = query.filter(
            or_(
                # Caso 1: Ativa em Julho/2026 com total >= 30 dias
                and_(
                    Ocorrencia.data_de_inicio <= date(2026, 7, 31),
                    Ocorrencia.data_de_termino >= date(2026, 7, 1),
                    (func.datediff(text("day"), Ocorrencia.data_de_inicio, Ocorrencia.data_de_termino) + 1) >= 30
                ),
                # Caso 2: Ativa em Agosto/2026 com total >= 60 dias
                and_(
                    Ocorrencia.data_de_inicio <= date(2026, 8, 31),
                    Ocorrencia.data_de_termino >= date(2026, 8, 1),
                    (func.datediff(text("day"), Ocorrencia.data_de_inicio, Ocorrencia.data_de_termino) + 1) >= 60
                )
            )
        )

        resultados = query.order_by(Ocorrencia.data_de_termino.desc()).all()

        if not resultados:
            print("Nenhum registro encontrado com os critérios estabelecidos.")
            return

        # 4. Montagem do DataFrame
        dados_lista = []
        for r in resultados:
            dados_lista.append({
                'Nome': r.nome,
                'CPF': r.cpf,
                'Vínculo': r.vinculo,
                'Lotação': r.lotacao,
                'Cargo': r.cargo,
                'Identificador': r.identificador,
                'Tipo de Ocorrência': r.tipo_de_ocorrencia,
                'Data da Transação': r.data_da_transacao.strftime('%d/%m/%Y') if r.data_da_transacao else '-',
                'Data de Início': r.data_de_inicio.strftime('%d/%m/%Y') if r.data_de_inicio else '-',
                'Data de Término': r.data_de_termino.strftime('%d/%m/%Y') if r.data_de_termino else '-',
                'Dias': r.dias
            })

        df = pd.DataFrame(dados_lista)

        # 5. Exportação para Excel
        caminho_destino = r"C:\Users\70462036103\Documents"
        nome_arquivo = f"Relatorio_Licencas_Eleicao_2026_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        caminho_completo = os.path.join(caminho_destino, nome_arquivo)

        if not os.path.exists(caminho_destino):
            os.makedirs(caminho_destino)

        with pd.ExcelWriter(caminho_completo, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Licenças', index=False)
            
            worksheet = writer.sheets['Licenças']
            for col in worksheet.columns:
                max_length = 0
                column = col[0].column_letter
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except: pass
                worksheet.column_dimensions[column].width = min(max_length + 2, 60)

        print(f"Relatório gerado com sucesso: {caminho_completo}")
        print(f"Total de registros: {len(df)}")

    except Exception as e:
        logging.error(f"Erro ao gerar relatório: {str(e)}")
        print(f"Erro: {str(e)}")

if __name__ == "__main__":
    app = create_context()
    with app.app_context():
        gerar_relatorio_licencas()