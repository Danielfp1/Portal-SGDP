import os
import sys
import pandas as pd

from datetime import datetime, date

from sqlalchemy import cast, Date

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))
from app.config.config import create_context
from app.config.db import db
from app.models.base.Referencia import Referencia
from app.models.sistema_de_ressarcimentos.CessaoVinculos import CessaoVinculos
from app.models.sistema_de_ressarcimentos.DadosCessao import DadosCessao
from app.models.sistema_de_ressarcimentos.Ressarcimento import Ressarcimento
from app.models.sistema_de_ressarcimentos.RessarcimentoValores import RessarcimentoValores
from app.models.sistema_de_ressarcimentos.VinculosExternos import VinculosExternos

# =================================================================================================================================================================
# CONFIGURAÇÃO
# =================================================================================================================================================================

# PLANILHA DE PRÉVIA (CADA ABA = UMA TABELA). OS IDS DA PLANILHA SÃO TEMPORÁRIOS:
# SERVEM SÓ PARA LIGAR AS ABAS ENTRE SI, O BANCO GERA OS IDS DE VERDADE.
EXCEL_PREVIA = r"C:\Users\70382902157\Documents\Migração de Dados Sistema de Ressarcimentos\Previa_Insercao_Ressarcimentos.xlsx"

# PASTA ONDE SALVA O LOG DA IMPORTAÇÃO
PASTA_LOG = os.path.dirname(EXCEL_PREVIA)

# True  = RODA TUDO E DÁ ROLLBACK NO FINAL (NADA FICA NO BANCO, SÓ PARA CONFERIR O LOG)
# False = GRAVA NO BANCO
SIMULAR = False

# =================================================================================================================================================================
# FUNÇÕES AUXILIARES
# =================================================================================================================================================================

def valor(v):
    """Retorna None para célula vazia, senão o texto sem espaços."""
    if v is None or pd.isna(v):
        return None
    v = str(v).strip()
    return v if v and v.lower() != "nan" else None


def data(v):
    """Converte a célula para date (ou None)."""
    v = valor(v)
    if v is None:
        return None
    return pd.to_datetime(v).date()


def data_hora(v):
    """Converte a célula para datetime (ou agora, se vazia)."""
    v = valor(v)
    if v is None:
        return datetime.now()
    return pd.to_datetime(v).to_pydatetime()


def inteiro(v):
    """Converte a célula para int (ou None)."""
    v = valor(v)
    if v is None:
        return None
    return int(float(v))


def decimal(v):
    """Converte a célula para float (vazio = 0)."""
    v = valor(v)
    if v is None:
        return 0
    return round(float(v), 2)


avisos = []

def avisar(tabela, id_planilha, mensagem):
    """Guarda o aviso para o log e mostra no terminal."""
    avisos.append({"tabela": tabela, "id_planilha": id_planilha, "mensagem": mensagem})
    print(f"[{tabela}] {id_planilha}: {mensagem}")

# =================================================================================================================================================================
# VINCULOS EXTERNOS
# =================================================================================================================================================================

def registrar_vinculos_externos(df_vinculos_externos: pd.DataFrame) -> dict:
    """
    Cadastra os vínculos externos que ainda não existem no banco.
    Retorna {id_planilha: id_banco}.
    """
    mapa = {}

    for _, row in df_vinculos_externos.iterrows():

        id_planilha = inteiro(row["id"])
        cpf = valor(row["cpf"])
        vinculo = valor(row["vinculo"])

        # VERIFICA SE O SERVIDOR EXTERNO JÁ ESTÁ CADASTRADO (PELO CPF)
        vinculo_externo = VinculosExternos.query.filter(VinculosExternos.cpf == cpf).first()

        if vinculo_externo:
            avisar("VINCULOS_EXTERNOS", id_planilha, f"CPF {cpf} já existia no banco (id {vinculo_externo.id}); reaproveitado")
            mapa[id_planilha] = vinculo_externo.id
            continue

        # A COLUNA VINCULO É UNIQUE: SE OUTRO CPF JÁ USA ESSE VÍNCULO, CADASTRA SEM O NÚMERO
        if vinculo and VinculosExternos.query.filter(VinculosExternos.vinculo == vinculo).first():
            avisar("VINCULOS_EXTERNOS", id_planilha, f"vínculo {vinculo} já usado por outro CPF; cadastrado sem vínculo")
            vinculo = None

        # CRIA NOVO REGISTRO EXTERNO
        novo_vinculo_externo = VinculosExternos(
            vinculo=vinculo,
            cpf=cpf,
            nome=valor(row["nome"]),
            cargo=valor(row["cargo"]),
            lotacao=valor(row["lotacao"]),
            criado_em=data_hora(row["criado_em"]),
            atualizado_em=data_hora(row["atualizado_em"]),
        )

        db.session.add(novo_vinculo_externo)
        db.session.flush()

        mapa[id_planilha] = novo_vinculo_externo.id

    return mapa

# =================================================================================================================================================================
# DADOS CESSAO + CESSAO VINCULOS
# =================================================================================================================================================================

def buscar_cessao_existente(vinculo_id, vinculo_externo_id, data_inicio, data_fim):
    """
    Procura uma cessão já cadastrada para o mesmo vínculo e mesmo período.
    Retorna o id da cessão ou None.
    """
    if not vinculo_id and not vinculo_externo_id:
        return None

    consulta = CessaoVinculos.query\
        .join(DadosCessao, DadosCessao.id == CessaoVinculos.processo_id)\
        .filter(
            cast(DadosCessao.data_inicio_cessao, Date) == data_inicio,
            cast(DadosCessao.data_fim_cessao, Date) == data_fim)

    if vinculo_id:
        consulta = consulta.filter(CessaoVinculos.vinculo_id == vinculo_id)
    else:
        consulta = consulta.filter(CessaoVinculos.vinculo_externo_id == vinculo_externo_id)

    cessao = consulta.first()

    return cessao.processo_id if cessao else None


def registrar_cessoes(df_dados_cessao: pd.DataFrame, df_cessao_vinculos: pd.DataFrame, mapa_externos: dict) -> dict:
    """
    Cadastra DadosCessao e o respectivo CessaoVinculos.
    Retorna {id_planilha_cessao: id_banco_cessao}.
    """
    mapa = {}

    # CESSAO_VINCULOS INDEXADO PELO PROCESSO (ID DA CESSÃO NA PLANILHA)
    vinculos_por_cessao = {inteiro(row["processo_id"]): row for _, row in df_cessao_vinculos.iterrows()}

    for _, row in df_dados_cessao.iterrows():

        id_planilha = inteiro(row["id"])
        data_inicio = data(row["data_inicio_cessao"])
        data_fim = data(row["data_fim_cessao"])

        # VÍNCULO (INTERNO/EXTERNO) DA CESSÃO
        linha_vinculo = vinculos_por_cessao.get(id_planilha)

        if linha_vinculo is None:
            avisar("CESSAO_VINCULOS", id_planilha, "cessão sem linha na aba CESSAO_VINCULOS; cessão não inserida")
            continue

        vinculo_id = inteiro(linha_vinculo["vinculo_id"])
        id_externo_planilha = inteiro(linha_vinculo["vinculo_externo_id"])
        vinculo_externo_id = mapa_externos.get(id_externo_planilha) if id_externo_planilha else None

        if id_externo_planilha and not vinculo_externo_id:
            avisar("CESSAO_VINCULOS", id_planilha, f"vínculo externo {id_externo_planilha} não encontrado na aba VINCULOS_EXTERNOS")

        # SEM VÍNCULO INTERNO NEM EXTERNO A CESSÃO FICARIA SOLTA (DADOSCESSAO NÃO TEM CPF): PULA
        if not vinculo_id and not vinculo_externo_id:
            avisar("DADOS_CESSAO", id_planilha,
                   f"sem vínculo interno nem externo ({valor(linha_vinculo['status_vinculo'])}) - "
                   f"{valor(row['nome_servidor'])} / {valor(row['cpf'])}; cessão não inserida")
            continue

        # VERIFICA SE A CESSÃO JÁ ESTÁ CADASTRADA NO BANCO
        id_existente = buscar_cessao_existente(vinculo_id, vinculo_externo_id, data_inicio, data_fim)

        if id_existente:
            avisar("DADOS_CESSAO", id_planilha, f"cessão já existia no banco (id {id_existente}); reaproveitada")
            mapa[id_planilha] = id_existente
            continue

        # ORIGEM / CESSIONÁRIO SÃO OBRIGATÓRIOS NO BANCO
        origem = valor(row["origem"])
        cessionario = valor(row["cessionario"])

        if not origem:
            origem = "Não informado"
            avisar("DADOS_CESSAO", id_planilha, "origem vazia na planilha; inserida como 'Não informado'")

        if not cessionario:
            cessionario = "Não informado"
            avisar("DADOS_CESSAO", id_planilha, "cessionário vazio na planilha; inserido como 'Não informado'")

        # CRIA A CESSÃO
        nova_cessao = DadosCessao(
            tipo_cessao=valor(row["tipo_cessao"]),
            data_inicio_cessao=data_inicio,
            data_fim_cessao=data_fim,
            origem=origem,
            cessionario=cessionario,
            onus=valor(row["onus"]),
            ato=valor(row["ato"]),
            ato_numero=valor(row["ato_numero"]),
            ato_data=data(row["ato_data"]),
            processo_cessao=valor(row["processo_cessao"]),
            processo_ressarcimento=valor(row["processo_ressarcimento"]),
            numero_diario_oficial=valor(row["numero_diario_oficial"]),
            data_diario_oficial=data(row["data_diario_oficial"]),
            observacao_diario_oficial=valor(row["observacao_diario_oficial"]),
            numero_ato_retorno=valor(row["numero_ato_retorno"]),
            ato_retorno=valor(row["ato_retorno"]),
            data_ato_retorno=data(row["data_ato_retorno"]),
            data_retorno=data(row["data_retorno"]),
            processo_retorno=valor(row["processo_retorno"]),
            numero_casa_civil=valor(row["numero_casa_civil"]),
            data_casa_civil=data(row["data_casa_civil"]),
            cargo_cadastro=valor(row["cargo_cadastro"]),
            lotacao_cadastro=valor(row["lotacao_cadastro"]),
            data_publicacao_retorno=data(row["data_publicacao_retorno"]),
            tipo_publicacao_retorno=valor(row["tipo_publicacao_retorno"]),
            numero_diario_retorno=valor(row["numero_diario_retorno"]),
            tipo_publicacao_cadastro=valor(row["tipo_publicacao_cadastro"]),
            criado_em=data_hora(row["criado_em"]),
            atualizado_em=data_hora(row["atualizado_em"]),
        )

        db.session.add(nova_cessao)
        db.session.flush()

        # CRIA O REGISTRO EM CESSAO_VINCULOS
        cessao_vinculo = CessaoVinculos(
            processo_id=nova_cessao.id,
            vinculo_id=vinculo_id,
            vinculo_externo_id=vinculo_externo_id,
            criado_em=data_hora(linha_vinculo["criado_em"]),
            atualizado_em=data_hora(linha_vinculo["atualizado_em"]),
        )

        db.session.add(cessao_vinculo)
        db.session.flush()

        mapa[id_planilha] = nova_cessao.id

    return mapa

# =================================================================================================================================================================
# RESSARCIMENTOS + VALORES
# =================================================================================================================================================================

def registrar_ressarcimentos(df_ressarcimentos: pd.DataFrame, df_valores: pd.DataFrame, mapa_cessoes: dict) -> tuple:
    """
    Cadastra os ressarcimentos (com a referência buscada pelo mês/ano)
    e os valores de cada ressarcimento.
    Retorna (qtd_ressarcimentos, qtd_valores).
    """
    qtd_ressarcimentos, qtd_valores = 0, 0

    # REFERÊNCIAS DO BANCO: {(MES, ANO): ID}
    referencias = {(referencia.mes, referencia.ano): referencia.id for referencia in Referencia.query.all()}

    # VALORES AGRUPADOS PELO ID DO RESSARCIMENTO DA PLANILHA
    valores_por_ressarcimento = {inteiro(id_r): grupo for id_r, grupo in df_valores.groupby("ressarcimento_id")}

    for _, row in df_ressarcimentos.iterrows():

        id_planilha = inteiro(row["id"])
        cessao_id = mapa_cessoes.get(inteiro(row["cessao_id"]))
        mes, ano = inteiro(row["mes"]), inteiro(row["ano"])

        if not cessao_id:
            avisar("RESSARCIMENTOS", id_planilha, f"cessão {inteiro(row['cessao_id'])} da planilha não foi inserida; ressarcimento ignorado")
            continue

        referencia_id = referencias.get((mes, ano))

        if not referencia_id:
            avisar("RESSARCIMENTOS", id_planilha, f"referência {mes:02d}/{ano} não existe em SGDP_REFERENCIAS; ressarcimento ignorado")
            continue

        # VERIFICA SE JÁ EXISTE RESSARCIMENTO PARA A CESSÃO NA REFERÊNCIA (UNIQUE)
        ressarcimento = Ressarcimento.query.filter(
            Ressarcimento.cessao_id == cessao_id,
            Ressarcimento.referencia_id == referencia_id).first()

        if ressarcimento:
            avisar("RESSARCIMENTOS", id_planilha, f"cessão {cessao_id} já tinha ressarcimento em {mes:02d}/{ano} (id {ressarcimento.id}); mantido o do banco")
            continue

        # CRIA O RESSARCIMENTO
        novo_ressarcimento = Ressarcimento(
            cessao_id=cessao_id,
            referencia_id=referencia_id,
            observacao=valor(row["observacao"]),
            status=valor(row["status"]),
            data_pagamento=data(row["data_pagamento"]),
            criado_em=data_hora(row["criado_em"]),
            atualizado_em=data_hora(row["atualizado_em"]),
        )

        db.session.add(novo_ressarcimento)
        db.session.flush()
        qtd_ressarcimentos += 1

        # CRIA OS VALORES DO RESSARCIMENTO
        grupo = valores_por_ressarcimento.get(id_planilha)

        if grupo is None:
            avisar("RESSARCIMENTO_VALORES", id_planilha, "ressarcimento sem valores na aba RESSARCIMENTO_VALORES")
            continue

        dados_valores_ressarcimento = [
            RessarcimentoValores(
                ressarcimento_id=novo_ressarcimento.id,
                tipo=valor(linha["tipo"]),
                valor=decimal(linha["valor"]),
                criado_em=data_hora(linha["criado_em"]),
                atualizado_em=data_hora(linha["atualizado_em"]),
            )
            for _, linha in grupo.iterrows()
        ]

        db.session.add_all(dados_valores_ressarcimento)
        qtd_valores += len(dados_valores_ressarcimento)

    db.session.flush()

    return qtd_ressarcimentos, qtd_valores

# =================================================================================================================================================================
# EXECUÇÃO
# =================================================================================================================================================================

app = create_context()
with app.app_context():

    # LER AS ABAS (TUDO COMO TEXTO PARA NÃO PERDER ZEROS / PONTOS DOS NÚMEROS)
    abas = pd.read_excel(EXCEL_PREVIA, sheet_name=None, dtype=str)

    df_dados_cessao = abas["DADOS_CESSAO"]
    df_cessao_vinculos = abas["CESSAO_VINCULOS"]
    df_vinculos_externos = abas["VINCULOS_EXTERNOS"]
    df_ressarcimentos = abas["RESSARCIMENTOS"]
    df_valores = abas["RESSARCIMENTO_VALORES"]

    print(f"Planilha: {EXCEL_PREVIA}")
    print(f"Modo: {'SIMULAÇÃO (rollback no final)' if SIMULAR else 'GRAVANDO NO BANCO'}")

    try:
        # 1) VÍNCULOS EXTERNOS
        mapa_externos = registrar_vinculos_externos(df_vinculos_externos)
        print(f"VINCULOS_EXTERNOS: {len(mapa_externos)} de {len(df_vinculos_externos)} ligados")

        # 2) DADOS CESSÃO + CESSÃO VÍNCULOS
        mapa_cessoes = registrar_cessoes(df_dados_cessao, df_cessao_vinculos, mapa_externos)
        print(f"DADOS_CESSAO / CESSAO_VINCULOS: {len(mapa_cessoes)} de {len(df_dados_cessao)} ligados")

        # 3) RESSARCIMENTOS + VALORES
        qtd_ressarcimentos, qtd_valores = registrar_ressarcimentos(df_ressarcimentos, df_valores, mapa_cessoes)
        print(f"RESSARCIMENTOS: {qtd_ressarcimentos} de {len(df_ressarcimentos)} inseridos")
        print(f"RESSARCIMENTO_VALORES: {qtd_valores} de {len(df_valores)} inseridos")

        if SIMULAR:
            db.session.rollback()
            print("SIMULAÇÃO: rollback feito, nada foi gravado.")
        else:
            db.session.commit()
            print("Importação gravada no banco.")

    except Exception as e:
        db.session.rollback()
        avisar("GERAL", "-", f"erro, rollback de tudo: {e}")
        print(f"Erro na importação, nada foi gravado: {e}")

    # SALVA O LOG COM OS AVISOS
    nome_log = f"Log_Importacao_{'simulacao_' if SIMULAR else ''}{datetime.now():%Y%m%d_%H%M%S}.xlsx"
    caminho_log = os.path.join(PASTA_LOG, nome_log)
    pd.DataFrame(avisos, columns=["tabela", "id_planilha", "mensagem"]).to_excel(caminho_log, index=False)
    print(f"Log salvo em: {caminho_log} ({len(avisos)} avisos)")
