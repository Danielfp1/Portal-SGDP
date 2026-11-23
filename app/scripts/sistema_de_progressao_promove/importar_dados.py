import json
import logging
import re
import sys
import os

from datetime import datetime
from pathlib import Path
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..')) # Altera o path para importar módulos locais

from app.config.config import db
from app.config.config import create_context
from app.models.sistema_de_progressao_promove.Progressao import Progressao
from app.models.base.Vinculo import Vinculo
from app.models.sistema_de_progressao_promove.ProcessoPromove import ProcessoPromove
from app.models.sistema_de_progressao_promove.Acelerador import Acelerador
from app.models.sistema_de_progressao_promove.Desempenho import Desempenho
from app.services.sistema_de_progressao_promove.controle_progressao.controle_progressao_service import recalculo_solicitacao


def criar_processo(processo, vinculo_id):
    try:
        novo_processo = ProcessoPromove(
            processo=processo,
            vinculo_id=vinculo_id
        )

        db.session.add(novo_processo)
        db.session.flush()

        return novo_processo.id
    
    except Exception as e:
        db.session.rollback()
        raise Exception("Não foi possivel criar o processo no banco.")


def criar_solicitacao_progressao(processo_id: int, dados: dict):
    """
    Cria a solicitação de progressão do processo. A pontuação e os pontos excedentes vêm do anexo do simulador
    PROMOVE, gravados no JSON pelo script ler_anexos.py (campos "pontuacao" e "pontuacao_excedente").
    """
    try:
        pontuacao = dados.get("pontuacao")
        pontuacao_excedente = dados.get("pontuacao_excedente")
        if pontuacao is None or pontuacao_excedente is None:
            logging.warning("Pontuação e/ou pontos excedentes ausentes no JSON; rode o ler_anexos.py antes de importar.")

        progressao = Progressao(
            processo_id=processo_id,
            nivel_atual=dados["nivel_atual"],
            proximo_nivel=dados["proximo_nivel"],
            status="INCLUSO PORTARIA",
            usuario_id=2,
            pontos=float(pontuacao) if pontuacao is not None else 0.0,
            pontos_excedentes=float(pontuacao_excedente) if pontuacao_excedente is not None else None,
            dados_pessoais={**dados["dados_pessoais"], "importado": True} # Flag que identifica a progressão importada do SEI
        )

        db.session.add(progressao)
        db.session.flush()

        return progressao.id
    
    except Exception as e:
        db.session.rollback()
        raise Exception("Não foi criar a solicitação de progressão.")


# Grupos de cada acelerador e a lista de itens de cada grupo, no formato salvo em dados_documento (acoes.py da API)
GRUPOS_TITULACOES = {"titulacoes_academicas": "titulacoes"}
GRUPOS_APERFEICOAMENTOS = {"aperfeicoamentos": "aperfeicoamentos"}
GRUPOS_MENSAIS_GERAL = {
    "funcao_designada": "funcoes_designada",
    "cargo_em_comissao": "cargos_em_comissao",
    "fcs_grats": "fcs_grats",
    "conselhos_comites": "atuacoes",
    "prioritarias": "atuacoes",
}
GRUPOS_ATUACOES_UNICAS = {
    "publicacoes_issn": "publicacoes",
    "publicacoes_isbn": "publicacoes",
    "publicacoes_eventos": "publicacoes",
    "publicacoes_patente_cultivar": "publicacoes",
    "estagio_pos_doutoral": "atuacoes",
}
GRUPOS_MENSAIS_CONTRATOS = {"agente_contratacao": "atuacoes", "gestor_fiscal": "atuacoes"}

# Campos guardados como "True"/"False" e campos numéricos dos itens
CAMPOS_VALIDACAO = ("validacao_chefia", "validacao_csef")
CAMPOS_NUMERICOS = ("pontuacao", "carga_horaria")


def converter_data(valor: str):
    """Converte a data de assinatura do JSON (AAAA-MM-DD) para datetime; retorna None quando vazia."""
    return datetime.fromisoformat(valor) if valor else None


def normalizar_item(item: dict, indice: int) -> dict:
    """
    Normaliza um item extraído: id sequencial, situação padrão, campos numéricos como float e validações como
    "True"/"False". Os demais campos são mantidos como vieram, pois o cálculo usa campos que o editor da API não
    lista (ex.: sem_dt_fim, selecione, dt_inicio_considerada).
    """
    item = dict(item)
    item["id"] = indice
    item["situacao"] = item.get("situacao") or "Incluso"

    for campo in CAMPOS_NUMERICOS:
        if campo in item:
            item[campo] = float(item[campo] or 0.0)

    for campo in CAMPOS_VALIDACAO:
        if campo in item:
            item[campo] = "True" if item[campo] in (True, "True") else "False"

    return item


def montar_dados_documento(dados_extraidos: dict, grupos: dict) -> dict:
    """
    Monta o dados_documento do acelerador ({grupo: {"pontuacao_total": 0, lista: [itens]}}), normalizando os itens
    de cada grupo. Grupos sem itens ficam de fora, como no JSON extraído.
    """
    dados_documento = {}
    for grupo, lista in grupos.items():
        itens = dados_extraidos.get(grupo, {}).get(lista, [])
        if itens:
            dados_documento[grupo] = {"pontuacao_total": 0, lista: [normalizar_item(item, i) for i, item in enumerate(itens)]}

    return dados_documento


def criar_acelerador(progressao_id: int, acelerador: dict, dados_documento: dict):
    """
    Cria o registro do acelerador da progressão com o dados_documento informado e os eventos/assinaturas do
    acelerador extraído. A pontuação fica zerada, sendo calculada depois pelo recálculo da solicitação.
    Retorna o id do acelerador criado, ou None quando não há itens para importar.
    """
    if not dados_documento:
        return None

    novo_acelerador = Acelerador(
        progressao_id=progressao_id,
        pontuacao=0.0,
        tipo=acelerador["tipo"],
        dados_documento=dados_documento,
        dados_banco={},
        evento_servidor=acelerador.get("evento_servidor", ""),
        assinatura_servidor=converter_data(acelerador.get("assinatura_servidor", "")),
        evento_chefia=acelerador.get("evento_chefia", ""),
        assinatura_chefia=converter_data(acelerador.get("assinatura_chefia", "")),
        evento_comissao=acelerador.get("evento_comissao", ""),
        assinatura_comissao=converter_data(acelerador.get("assinatura_comissao", "")),
    )

    db.session.add(novo_acelerador)
    db.session.flush()

    return novo_acelerador.id


def importar_titulacoes(progressao_id: int, acelerador: dict):
    """Cria o acelerador de Titulação Acadêmica: {"titulacoes_academicas": {"pontuacao_total", "titulacoes"}}."""
    try:
        dados_documento = montar_dados_documento(acelerador["dados_documento"], GRUPOS_TITULACOES)
        return criar_acelerador(progressao_id, acelerador, dados_documento)

    except Exception as e:
        db.session.rollback()
        raise Exception(f"Não foi possivel importar as titulações. Erro: {e}")


def importar_aperfeicoamentos(progressao_id: int, acelerador: dict):
    """Cria o acelerador de Aperfeiçoamento: {"aperfeicoamentos": {"pontuacao_total", "aperfeicoamentos"}}."""
    try:
        dados_documento = montar_dados_documento(acelerador["dados_documento"], GRUPOS_APERFEICOAMENTOS)
        return criar_acelerador(progressao_id, acelerador, dados_documento)

    except Exception as e:
        db.session.rollback()
        raise Exception(f"Não foi possivel importar os aperfeiçoamentos. Erro: {e}")


def importar_mensais_geral(progressao_id: int, acelerador: dict):
    """
    Cria o acelerador de Atuações Mensais - Geral, com os grupos funcao_designada, cargo_em_comissao, fcs_grats,
    conselhos_comites e prioritarias.
    """
    try:
        dados_documento = montar_dados_documento(acelerador["dados_documento"], GRUPOS_MENSAIS_GERAL)
        return criar_acelerador(progressao_id, acelerador, dados_documento)

    except Exception as e:
        db.session.rollback()
        raise Exception(f"Não foi possivel importar as atuações mensais - geral. Erro: {e}")


def importar_atuacoes_unicas(progressao_id: int, acelerador: dict):
    """
    Cria o acelerador de Atuações Únicas, com as publicações (ISSN, ISBN, eventos, patente/cultivar) e o
    estágio pós-doutoral.
    """
    try:
        dados_documento = montar_dados_documento(acelerador["dados_documento"], GRUPOS_ATUACOES_UNICAS)
        return criar_acelerador(progressao_id, acelerador, dados_documento)

    except Exception as e:
        db.session.rollback()
        raise Exception(f"Não foi possivel importar as atuações únicas. Erro: {e}")


def importar_mensais_contratos(progressao_id: int, acelerador: dict):
    """
    Cria o acelerador de Atuações Mensais - Contratos, com os grupos agente_contratacao e gestor_fiscal. Cada
    atuação tem seus processos_atuados, que também são normalizados (é neles que fica a validação da chefia).
    """
    try:
        dados_documento = montar_dados_documento(acelerador["dados_documento"], GRUPOS_MENSAIS_CONTRATOS)
        for grupo in dados_documento.values():
            for atuacao in grupo["atuacoes"]:
                atuacao["processos_atuados"] = [normalizar_item(processo, i) for i, processo in enumerate(atuacao.get("processos_atuados", []))]

        return criar_acelerador(progressao_id, acelerador, dados_documento)

    except Exception as e:
        db.session.rollback()
        raise Exception(f"Não foi possivel importar as atuações mensais - contratos. Erro: {e}")


# Função de importação de cada tipo de acelerador extraído
IMPORTADORES_ACELERADORES = {
    "Titulação Acadêmica": importar_titulacoes,
    "Aperfeiçoamento": importar_aperfeicoamentos,
    "Mensais - Geral": importar_mensais_geral,
    "Atuações Únicas": importar_atuacoes_unicas,
    "Mensais - Contratos": importar_mensais_contratos,
}


def criar_efetivo_exercicio(progressao_id: int):
    """
    Cria o registro de efetivo exercício da progressão (tabela de Desempenho, tipo "EFETIVO EXERCICIO") com os
    valores default.
    """
    try:
        efetivo_exercicio = Desempenho(
            progressao_id=progressao_id,
            pontuacao=0.0,
            tipo="EFETIVO EXERCICIO",
            dados_documento={
                "dt_inicio_pontos": "",
                "dt_fim_pontos": "",
                "dt_enquadramento": "",
                "intersticio": 0,
                "periodo_progressao_anos": "0",
                "periodo_progressao_meses": "0",
                "periodo_progressao_dias": "0",
                "periodo_efetivo_exercicio_anos": "0",
                "periodo_efetivo_exercicio_meses": "0",
                "periodo_efetivo_exercicio_dias": "0",
                "pontuacao_total": 0,
                "afastamentos_nao_considerados_efetivo_exercicio": [],
                "periodos_substituido": [],
            },
        )

        db.session.add(efetivo_exercicio)
        db.session.flush()

        return efetivo_exercicio.id

    except Exception as e:
        db.session.rollback()
        raise Exception(f"Não foi possivel criar o efetivo exercício. Erro: {e}")


def criar_desempenho(progressao_id: int):
    """
    Cria o registro de desempenho da progressão (tabela de Desempenho, tipo "DESEMPENHO") com os valores default.
    """
    try:
        desempenho = Desempenho(
            progressao_id=progressao_id,
            pontuacao=0.0,
            tipo="DESEMPENHO",
            dados_documento={
                "pontuacao_total": 0,
                "detalhes_por_semestre": [],
            },
        )

        db.session.add(desempenho)
        db.session.flush()

        return desempenho.id

    except Exception as e:
        db.session.rollback()
        raise Exception(f"Não foi possivel criar o desempenho. Erro: {e}")


def importar_dados(dados: dict, processo: str):
    try:
        dados_pessoais = dados["dados_pessoais"]
        vinculo = dados_pessoais["servidor"]["vinculo_servidor"]
        
        vinculo = Vinculo.query.filter(Vinculo.vinculo == vinculo).first()
        if not vinculo:
            raise Exception("Não foi possivel encontrar o vinculo no banco.")
        
        processo_id = criar_processo(processo, vinculo.id)
        
        progressao_id = criar_solicitacao_progressao(processo_id, dados)
        criar_efetivo_exercicio(progressao_id)
        criar_desempenho(progressao_id)
        aceleradores = dados["aceleradores"]

        for acelerador in aceleradores:
            importador = IMPORTADORES_ACELERADORES.get(acelerador["tipo"])
            if not importador:
                logging.warning(f"Processo {processo}: acelerador '{acelerador['tipo']}' sem função de importação.")
                continue

            importador(progressao_id, acelerador)


    except Exception as e:
        db.session.rollback()
        raise


def importar_processos():

    for raiz, pastas, arquivos in os.walk(r"C:\Users\06343161171\Documents\IMPORTACAO_PROMOVE"):
        for pasta in pastas:
            try:
                logging.info(f"Verificando o processo {pasta}")
                existe = ProcessoPromove.query.filter(ProcessoPromove.processo == pasta).first()

                if existe:
                    progressao = existe.progressoes[0] if existe.progressoes else None
                    cadastro = f" Cadastrado em: {progressao.criado_em} por {progressao.usuario.servidor.nome}" if progressao else ""
                    logging.info(f"Processo {pasta} já cadastrado no banco.{cadastro}")
                    continue
                
                logging.info("Iniciando a importação...")
                with open(rf"C:\Users\06343161171\Documents\IMPORTACAO_PROMOVE\{pasta}\dados_extraidos.json", "r", encoding="utf-8") as f:
                    dados = json.load(f)
                    importar_dados(dados, pasta)
                    db.session.commit()
                    logging.info("Processo importado com sucesso.")

            except Exception as e:
                logging.exception(f"Não foi possível realizar a importação do processo {pasta}.")
                db.session.rollback()
                continue

    

if __name__ == "__main__":

    # Configura o ambiente
    app = create_context()
    with app.app_context():

        importar_processos()