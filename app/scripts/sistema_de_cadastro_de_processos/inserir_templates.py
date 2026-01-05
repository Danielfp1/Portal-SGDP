# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

r"""Script para inserir ou atualizar os templates de texto de Aposentadoria no banco de dados, incluindo timestamps."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

import sys
import os
from datetime import datetime
from sqlalchemy import text

try:
    from app.config.db import db
except ImportError:
    # Ajuste de path para rodar como script standalone
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))
    from app.config.config import create_context
    from app.config.db import db

# =================================================================================================================================================================
# Dados dos Templates
# =================================================================================================================================================================

TEMPLATES_PARA_INSERIR = [
    {
        "tipo": "texto_aposentadoria_voluntaria",
        "texto": """Versam os autos sobre aposentadoria voluntária, formulada por <b>{NOME}</b>, ocupante do cargo de Professor IV, do quadro de pessoal da Secretaria Estadual da Educação.

Retornem-se os autos à <b>{CRE}</b>, a fim de que essa Regional informe ao servidor que, para prosseguimento da análise de seu processo de aposentadoria é necessário que anexe:"""
    },
    {
        "tipo": "texto_aposentadoria_voluntaria_lp",
        "texto": """Tendo em vista que consta em seus assentamos funcionais que está usufruindo licença-prêmio pelo período de <b>{DATA_INICIO} a {DATA_FIM}</b>, concedida por meio do processo nº <b>{NUMERO_PROCESSO}</b> e que, de acordo com as orientações traçadas no Despacho nº 457/2019-GAB, do Gabinete da Procuradora-Geral do Estado, especialmente o item 6, cujo excerto abaixo se transcreve:

<i>"Recomendável ainda que, em casos tais, a Administração Pública intime o interessado para que se manifeste expressamente pelo sobrestamento dos autos de aposentadoria voluntária até o fim do período de gozo de licença-prêmio, advertindo-o de que sem essa medida, não lhe tocará direito à conversão em pecúnia do lapso de licenciamento eventualmente não usufruído com a concessão da aposentadoria."</i>

Ante a orientação imprimida, somos pelo encaminhamento dos autos à <b>{CRE}</b>, a fim de notificar a servidora sobre a necessidade de manifestar-se abaixo, quanto à opção desejada, ressaltando ainda que a ciência deverá ser materializada com a assinatura da requerente ou de seu procurador(a), devidamente datada:"""
    },
    {
        "tipo": "texto_aposentadoria_compulsoria",
        "texto": """Versam os autos sobre aposentadoria compulsória de <b>{NOME}</b>.

Encaminhem-se os autos à <b>{CRE}</b> para as providências cabíveis."""
    },
    {
        "tipo": "texto_aposentadoria_invalidez",
        "texto": """Versam os autos sobre aposentadoria por invalidez de <b>{NOME}</b>.

Encaminhem-se os autos à <b>{CRE}</b> para ciência e providências."""
    },
    {
        "tipo": "texto_aposentadoria_capacidade",
        "texto": """Versam os autos sobre avaliação de capacidade laborativa de <b>{NOME}</b>.

Encaminhem-se os autos à <b>{CRE}</b>."""
    }
]

# =================================================================================================================================================================
# Funções Principais
# =================================================================================================================================================================

def verificar_existencia(tipo):
    """Verifica se o template já existe no banco."""
    query = text("SELECT 1 FROM SGDP_SISTEMA_CADASTRO_PROCESSOS_TEMPLATES WHERE tipo = :tipo")
    result = db.session.execute(query, {"tipo": tipo}).scalar()
    return result is not None

def atualizar_template(dados):
    """Atualiza o texto e a data de atualização de um template existente."""
    query = text("""
        UPDATE SGDP_SISTEMA_CADASTRO_PROCESSOS_TEMPLATES 
        SET texto = :texto, atualizado_em = :atualizado_em
        WHERE tipo = :tipo
    """)
    
    # Adiciona timestamp de atualização
    dados_update = dados.copy()
    dados_update['atualizado_em'] = datetime.now()
    
    db.session.execute(query, dados_update)
    print(f"  [ATUALIZADO] {dados['tipo']}")

def inserir_template(dados):
    """Insere um novo template com datas de criação e atualização."""
    query = text("""
        INSERT INTO SGDP_SISTEMA_CADASTRO_PROCESSOS_TEMPLATES (tipo, texto, criado_em, atualizado_em) 
        VALUES (:tipo, :texto, :criado_em, :atualizado_em)
    """)
    
    # Adiciona timestamps
    dados_insert = dados.copy()
    agora = datetime.now()
    dados_insert['criado_em'] = agora
    dados_insert['atualizado_em'] = agora
    
    db.session.execute(query, dados_insert)
    print(f"  [INSERIDO]   {dados['tipo']}")

def executar_atualizacao_templates():
    """
    Executa o processo de inserção/atualização dos templates.
    """
    from app.config.config import create_context
    
    app = create_context()
    with app.app_context():
        
        print("=== INICIANDO ATUALIZAÇÃO DE TEMPLATES DE APOSENTADORIA ===\n")
        print(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        
        total_processados = 0
        
        try:
            for template in TEMPLATES_PARA_INSERIR:
                existe = verificar_existencia(template['tipo'])
                
                if existe:
                    atualizar_template(template)
                else:
                    inserir_template(template)
                
                total_processados += 1
            
            # Commit das alterações
            db.session.commit()
            print(f"\n=== SUCESSO: {total_processados} templates processados. ===")
            
        except Exception as e:
            db.session.rollback()
            print(f"\n=== ERRO: Falha ao atualizar templates. ===")
            print(f"Detalhe do erro: {e}")
            import traceback
            traceback.print_exc()

# =================================================================================================================================================================
# Execução
# =================================================================================================================================================================

if __name__ == "__main__":
    executar_atualizacao_templates()