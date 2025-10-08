# =================================================================================================================================================================
# Descrição
# =================================================================================================================================================================

"""Script para popular as novas tabelas do sistema de FCS."""

# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões
import os
import sys
import datetime
import re
from sqlalchemy import text, or_, func

from app.models.base import RubricaVinculo
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

# Imports locais
from app.config.db import db
from app.config.config import create_context
from app.models.sistema_de_fcs.Geral import Geral
from app.models.sistema_de_fcs.Especifica import Especifica
from app.models.sistema_de_fcs.Vaga import Vagas
from app.models.sistema_de_fcs.Historico_Vaga import Historico_Vagas
from app.models.sistema_de_fcs.Ramificada import Ramificada
from app.models.sistema_de_fcs.sistema_de_fcs_geral import FCsGeral
from app.models.sistema_de_fcs.sistema_de_fcs_ramificado import FCsRamificadas
from app.models.sistema_de_fcs.sistema_de_fcs_servidores import FCsServidor
from app.models.sistema_de_fcs.sistema_de_fcs_unificado import FCsUnificado
from app.models.sistema_de_fcs.sistema_de_fcs_vagas import FCsVagas


# helpers pra historico_vagas
def extract_number_and_var(texto: str):
    """
    Tenta extrair um número isolado (ex: '23') e um token de variável (VAR1/VARIÁVEL 1 / FIXO).
    Retorna (num_str_or_None, var_token_or_None)
    """
    if not texto:
        return (None, None)
    t = normalize(texto)
    # número: último número presente
    nums = re.findall(r"\b(\d{1,4})\b", t)
    num = nums[-1] if nums else None

    # variável: procurar VAR1/VAR2/VAR3 ou FIXO / VARIÁVEL X
    var = None
    m = re.search(r"\bVARI[ÁA]VEL\s*([0-9]+)\b", t)
    if m:
        var = f"VAR{m.group(1)}"
    else:
        m2 = re.search(r"\bVAR\s*([0-9]+)\b", t)
        if m2:
            var = f"VAR{m2.group(1)}"
        elif re.search(r"\bFIXO\b", t):
            var = "FIXO"
        else:
            # procurar por "VAR1" direto
            m3 = re.search(r"\bVAR[^\s\d]*([0-9])\b", t)
            if m3:
                var = f"VAR{m3.group(1)}"
    return (num, var)

def normalize(s: str):
    if s is None:
        return ""
    s = s.upper()
    s = re.sub(r"[^\w\d\s]", " ", s)  # remove pontuação
    s = re.sub(r"\s+", " ", s).strip()
    return s

def score_text_match(a: str, b: str):
    """score simples por tokens compartilhados (maior = melhor)."""
    A = set(normalize(a).split())
    B = set(normalize(b).split())
    if not A or not B:
        return 0
    return len(A & B)

# funções principais
def resetar_tabela(nome_tabela):
    app = create_context()
    with app.app_context():
        tabelas = {
            "Geral": Geral,
            "Especifica": Especifica,
            "Vaga": Vagas,
            "Historico_Vaga": Historico_Vagas,
            "Ramificada": Ramificada
        }

        if nome_tabela == "todas":
            db.session.query(Historico_Vagas).delete()
            db.session.query(Vagas).delete()
            db.session.query(Ramificada).delete()
            db.session.query(Especifica).delete()
            db.session.query(Geral).delete()
            db.session.commit()
            print("Todas as tabelas resetadas com sucesso!")
        elif nome_tabela in tabelas:
            db.session.query(tabelas[nome_tabela]).delete()
            db.session.commit()
            print(f"Tabela {nome_tabela} resetada com sucesso!")
        else:
            print("Tabela não reconhecida.")


def importar_tabela(nome_tabela):
    app = create_context()
    with app.app_context():
        if nome_tabela == "Geral":
            # vai hardcoded mesmo bebê
            registros = [
                Geral(nome="Centralizada", tabela_referente="TABELA 1", qtde_esperada_vagas=203, valor_total_esperado=298444.00, status_ativa=True),
                Geral(nome="Administrativo Educacional", tabela_referente="TABELA 2", qtde_esperada_vagas=50, valor_total_esperado=98000.00, status_ativa=True),
                Geral(nome="Assessor/Inspetor/Supervisor", tabela_referente="TABELA 3", qtde_esperada_vagas=212, valor_total_esperado=459884.50, status_ativa=True),
                Geral(nome="Gestor Escolar", tabela_referente="TABELA 4", qtde_esperada_vagas=728, valor_total_esperado=2370000.00, status_ativa=True),
                Geral(nome="Secretário e CAF", tabela_referente="TABELA 5 + 14", qtde_esperada_vagas=1345, valor_total_esperado=2479675.00, status_ativa=True),
                Geral(nome="Gestor Escolar CEPI", tabela_referente="TABELA 6", qtde_esperada_vagas=271, valor_total_esperado=927500.00, status_ativa=True),
                Geral(nome="Secretário e CAF CEPI", tabela_referente="TABELA 7 + 13", qtde_esperada_vagas=563, valor_total_esperado=1164900.00, status_ativa=True),
                Geral(nome="Mediação Tecnológica", tabela_referente="TABELA 8", qtde_esperada_vagas=5, valor_total_esperado=12000.00, status_ativa=True),
                Geral(nome="Gestor/Assessor/Tutor", tabela_referente="TABELA 9", qtde_esperada_vagas=522, valor_total_esperado=1058000.00, status_ativa=True),
                Geral(nome="Agrocolégio Estadual Maguito Vilela", tabela_referente="TABELA 10", qtde_esperada_vagas=9, valor_total_esperado=11500.00, status_ativa=True),
                Geral(nome="Centro de Atendimento Educacional Florescer", tabela_referente="TABELA 11", qtde_esperada_vagas=7, valor_total_esperado=12500.00, status_ativa=True),
                Geral(nome="Centro de Estudo e Pesquisa Ciranda de Arte", tabela_referente="TABELA 12", qtde_esperada_vagas=2, valor_total_esperado=4500.00, status_ativa=True),
                Geral(nome="Complemento de Vencimento", tabela_referente="", qtde_esperada_vagas=0, valor_total_esperado=0.00, status_ativa=True),
                Geral(nome="Dedicação Plena e Integral", tabela_referente="DECRETO 10784", qtde_esperada_vagas=13891, valor_total_esperado=20136925.00, status_ativa=True),
                Geral(nome="Sistema Estruturador das Redes de Gestão", tabela_referente="", qtde_esperada_vagas=52, valor_total_esperado=79500.00, status_ativa=True),
                Geral(nome="Assessor Contábil", tabela_referente="", qtde_esperada_vagas=2, valor_total_esperado=2000.00, status_ativa=True),
                Geral(nome="Redes de Gestão", tabela_referente="", qtde_esperada_vagas=14, valor_total_esperado=33500.00, status_ativa=True),
                Geral(nome="Poder Executivo", tabela_referente="", qtde_esperada_vagas=33, valor_total_esperado=50930.00, status_ativa=True)
            ]
            db.session.add_all(registros)
            db.session.commit()
            print("Tabela Geral populada com sucesso!")
            
        elif nome_tabela == "Especifica":
            # Monta lookup {tabela_referente -> id}
            geral_lookup = {
                g.tabela_referente: g.id
                for g in db.session.query(Geral).all()
            }
            
            # Percorre todos os registros da FCsGeral
            for fc in db.session.query(FCsGeral).all():
                
                # pro caso de "tabela - porte"
                tabela_valor = fc.tabela_origem
                if " - " in tabela_valor:
                    partes = tabela_valor.split(" - ")
                    # separa tabela e porte
                    tabela = partes[0].strip()
                    porte = partes[1].strip()
                    # seta especificação com porte
                    especificacao = fc.descricao
                    especificacao += f" - {porte}"
                else:
                    # só usa a tabela mesmo
                    tabela = fc.tabela_origem
                    porte = None
                    especificacao = fc.descricao
                
                # pros casos especiais
                simbolo_parts = fc.simbolo.split(" - ")
                numero = simbolo_parts[1].strip() if len(simbolo_parts) > 1 else None

                if fc.descricao == "Função Comissionada de Gestor Escolar":
                    if numero:
                        especificacao = f"{especificacao} {numero}"
                        
                elif fc.descricao == "Função Comissionada Administrativa Educacional":
                    simbolo_parts = fc.simbolo.split("-")
                    numero = simbolo_parts[1].strip() if len(simbolo_parts) > 1 else None
                    if numero:
                        especificacao = f"{especificacao} - {numero}"
                                
                elif fc.descricao == "Função Comissionada Educacional de Gestor Escolar dos Centros de Ensino em Período Integral":
                    if numero:
                        especificacao = f"{especificacao} - {numero}"

                elif fc.descricao in ["Função Comissionada Educacional Secretário Escolar e Coordenador Administrativo Financeiro",
                                      "Função Comissionada Secretário Escolar e Coordenador Administrativo Financeiro dos dos Centros de Ensino em Período Integral",
                                      "Função Comissionada Educacional Secretário Escolar e Coordenador Administrativo Financeiro dos dos Centros de Ensino em Período Integral"]:
                    base = "Função Comissionada Educacional Secretário Escolar e Coordenador Administrativo Financeiro"
                    if "CEPI" in fc.simbolo:
                        base += " - CEPI"
                    if numero:
                        especificacao = f"{base} - {numero}"
                    else:
                        especificacao = base

                elif fc.descricao in ["GRATSECAF", "GRATSECAF-CEPI"]:
                    base = "Gratificação Secretário Escolar e Coordenador Administrativo Financeiro"
                    if "CEPI" in fc.descricao:
                        base += " - CEPI"
                    if numero:
                        especificacao = f"{base} - {numero}"
                    else:
                        especificacao = base

                
                # busca a correspondência pelo campo de tabela
                id_geral = geral_lookup.get(tabela)
                
                if id_geral is None:
                    print(f"{fc.tabela_origem} sem correspondência")
                    continue
                # determina o valor de inclusao_calculo
                if fc.data_movimentacao == datetime.date(2025, 8, 14):
                    inclusao_calculo = "esquerda"
                    tipo = "FC"
                elif fc.data_movimentacao is None:
                    inclusao_calculo = "direita"
                    tipo = "Gratificação"
                else:
                    inclusao_calculo = "geral"
                    tipo = "Gratificação"

                # monta o objeto
                nova_especifica = Especifica(
                    id_geral=id_geral,
                    simbolo=fc.simbolo,
                    especificacao=especificacao,
                    lotacao=fc.lotacao,
                    qtde_vagas=fc.qtd_total,
                    valor_total=fc.valor_unitario,
                    qtde_alunos=fc.qtd_alunos,
                    tipo=tipo,
                    inclusao_calculo=inclusao_calculo
                )

                db.session.add(nova_especifica)

            db.session.commit()
            print("Tabela Especifica populada com sucesso!")

        elif nome_tabela == "Ramificada":
            # Monta lookup {simbolo -> (id_especifica, especificacao)}
            especifica_lookup = {
                e.simbolo: (e.id, e.especificacao)
                for e in db.session.query(Especifica).all()
            }

            # Percorre todos os registros da FCsRamificadas
            for fr in db.session.query(FCsRamificadas).all():
                # pega o simbolo da primeira FCsGeral associada
                simbolo = fr.fc_geral.simbolo if fr.fc_geral else None

                if not simbolo:
                    print(f"Ramificada antiga {fr.id} sem FCsGeral associada")
                    continue

                lookup = especifica_lookup.get(simbolo)
                if not lookup:
                    print(f"Ramificada antiga {fr.id} sem Especifica correspondente (simbolo={simbolo})")
                    continue

                id_especifica, especificacao = lookup

                # --- lógica do campo variavel ---
                variavel = "VALOR CHEIO"
                if fr.caracteristica:
                    desc_upper = fr.caracteristica.upper()
                    if "FIXO" in desc_upper:
                        variavel = "FIXO"
                    elif "VAR1" in desc_upper:
                        variavel = "VARIÁVEL 1"
                    elif "VAR2" in desc_upper:
                        variavel = "VARIÁVEL 2"
                    elif "VAR3" in desc_upper:
                        variavel = "VARIÁVEL 3"

                # --- monta descricao final ---
                descricao_final = f"{especificacao} - {variavel}"

                nova_ramificada = Ramificada(
                    id_especifica=id_especifica,
                    id_rubrica=fr.rubrica,
                    cod_ocorrencia=fr.cod_tipo_ocorrencia,
                    fixo=fr.fixa,
                    variavel=variavel,
                    descricao=descricao_final,
                    valor_unitario=fr.valor_unitario,
                    atualizado_em=datetime.datetime.now(),
                    criado_em=datetime.datetime.now(),
                    status_inativa=False,
                    cod_fc=fr.cod_fc,
                    frequencia_alunos=fr.frequencia
                )

                db.session.add(nova_ramificada)

            db.session.commit()
            print("Tabela Ramificada populada com sucesso!")
        
        elif nome_tabela == "Vagas":
            
            # Busca quantas e quais vagas criar com base na tabela especificas
            especificas = db.session.query(Especifica).all()
            contador_total = 0

            for esp in especificas:
                num_vagas = esp.qtde_vagas or 0
                if num_vagas <= 0:
                    continue

                for i in range(1, num_vagas + 1):
                    obs_texto = f"{esp.simbolo} | Vaga {i}"

                    nova_vaga = Vagas(
                        id_especifica=esp.id,
                        id_vinculo_atual=None,
                        id_unidade_atual=None,
                        data_criacao=datetime.datetime.now(),
                        data_ultima_alteracao=None,
                        obs=obs_texto,
                        status_inativa=True,
                        atualizado_em=datetime.datetime.now(),
                        criado_em=datetime.datetime.now()
                    )

                    db.session.add(nova_vaga)
                    contador_total += 1
                    
            db.session.commit()            
            print("Tabela Vagas populada com sucesso!")


        elif nome_tabela == "Historico_Vagas":
            
            servidores_setembro = (
                db.session.query(FCsServidor)
                .join(FCsServidor.rubrica_vinculo)  # acessa relação com Rubrica_Vinculo
                .filter(RubricaVinculo.referencia == 11)
                .all()
            )
            
            lista_ramificadas_antigas =[srv.fc_ramificada for srv in servidores_setembro if srv.fc_id is not None]
            lista_ramificadas_novas = db.session.query(Ramificada).all()
            
            mapping_legacy_to_nova = {}
            unmatched_legacy = []

            # Pré-processa novas ramificadas agrupando por cod_fc
            novas_by_cod = {}
            for nova in lista_ramificadas_novas:
                key = (nova.cod_fc or "").strip().upper()
                novas_by_cod.setdefault(key, []).append(nova)

            for legacy in lista_ramificadas_antigas:
                legacy_cod_fc = (legacy.cod_fc or "").strip().upper()
                legacy_car = legacy.caracteristica or ""
                legacy_num, legacy_var = extract_number_and_var(legacy_car)

                # candidatas com mesmo cod_fc, ou todas se não tiver
                candidates = novas_by_cod.get(legacy_cod_fc, lista_ramificadas_novas) if legacy_cod_fc else lista_ramificadas_novas

                best = None
                best_score = -1

                for cand in candidates:
                    cand_descr = cand.descricao or ""
                    cand_var = normalize(cand.variavel) if cand.variavel else ""

                    score = 0

                    # número na descrição (por ex: "FCAE-II" ↔ "FCAE-II")
                    cand_num, _ = extract_number_and_var(cand_descr)
                    if legacy_num and cand_num and legacy_num == cand_num:
                        score += 50

                    # comparação direta entre as variáveis
                    if legacy_var and cand_var and legacy_var in cand_var:
                        score += 40

                    # semelhança textual
                    score += score_text_match(legacy_car, cand_descr)

                    # extra se cod_fc igual (já é provável pelo candidates)
                    if (cand.cod_fc or "").strip().upper() == legacy_cod_fc and legacy_cod_fc:
                        score += 5

                    if score > best_score:
                        best_score = score
                        best = cand

                if best and best_score >= 5:
                    mapping_legacy_to_nova[legacy.id] = best.id
                else:
                    unmatched_legacy.append(legacy.id)

            print(f"Mapping gerado: {len(mapping_legacy_to_nova)} legacy -> nova. Não mapeados: {len(unmatched_legacy)} (logados).")

            # 5) montar lookup id_ramificada -> id_especifica e carregar dados de especifica
            ram_to_espec = {}
            espec_lookup = {}
            for r in db.session.query(Ramificada).all():
                ram_to_espec[r.id] = r.id_especifica
            for e in db.session.query(Especifica).all():
                espec_lookup[e.id] = {"simbolo": e.simbolo, "especificacao": e.especificacao}

            # 6) preparar estado: buscar todos servidores de setembro (FCsServidor)
            servidores_q = db.session.query(FCsServidor).filter(FCsServidor.rubrica_id.in_(rubrica_ids)).yield_per(500)

            # 7) preparação de vagas: lookup por (id_especifica) -> lista de vagas inativas disponíveis (ids)
            vagas_disponiveis = {}
            for v in db.session.query(Vagas).filter(Vagas.status_inativa == True).all():
                vagas_disponiveis.setdefault(v.id_especifica, []).append(v)

            # 8) mapa para reusar vaga por (vinculo_id, id_especifica)
            vaga_por_vinculo_espec = {}

            # 9) processar registros
            BATCH_SIZE = 500
            batch = []
            contador = 0
            vagas_criadas = 0
            historicos_criados = 0
            nao_encontrados_ram = 0
            nao_encontrados_vaga = 0

            # helper para buscar ocorrencia (tentativa)
            def achar_ocorrencia_para_servidor(vinculo_id, cod_fc_hint=None):
                """
                Tenta achar uma ocorrencia no mês para o vinculo:
                - detalhes IS NOT NULL
                - data_da_transacao ou data_de_inicio no mês
                - prioriza correspondência por cod_fc_hint/descricao/var
                """
                q = db.session.query(Ocorrencias).filter(
                    Ocorrencias.vinculo_id == vinculo_id,
                    Ocorrencias.detalhes.isnot(None),
                    or_(
                        Ocorrencias.data_da_transacao.between(month_start, month_end),
                        Ocorrencias.data_de_inicio.between(month_start, month_end)
                    )
                )

                rows = q.all()
                if not rows:
                    return None

                if len(rows) == 1:
                    return rows[0].id

                # se tiver hint cod_fc, tenta priorizar
                if cod_fc_hint:
                    for occ in rows:
                        if cod_fc_hint.upper() in (occ.tipo_de_ocorrencia or "").upper() or cod_fc_hint.upper() in (occ.detalhes or "").upper():
                            return occ.id

                # tentar scoring entre tipo_de_ocorrencia/detalhes e os tokens do cod/descr
                best = None
                best_score = -1
                for occ in rows:
                    score = 0
                    # pontua se tipo contém 'FUNÇÃO' ou 'GRATIFICAÇÃO'
                    td = (occ.tipo_de_ocorrencia or "").upper()
                    if 'FUNÇÃO' in td or 'FUNCAO' in td:
                        score += 2
                    if 'GRAT' in td:
                        score += 2
                    # tokens match com detalhes
                    score += score_text_match(td + " " + (occ.detalhes or ""), cod_fc_hint or "")
                    # tie-break: data mais recente
                    if occ.data_da_transacao:
                        score += (occ.data_da_transacao - month_start).days / 365.0
                    if score > best_score:
                        best_score = score
                        best = occ
                return best.id if best else rows[0].id

            # loop
            for s in servidores_q:
                contador += 1
                legacy_fc_id = s.fc_id  # ID em FCsRamificadas legacy referenciado por servidor
                ram_nova_id = mapping_legacy_to_nova.get(legacy_fc_id)
                if ram_nova_id is None:
                    nao_encontrados_ram += 1
                    # log curto
                    print(f"⚠️ Servidor {s.vinculo_id} -> legacy_fc_id {legacy_fc_id} sem Ramificada nova correspondente.")
                    # podemos continuar e preencher historico com id_ramificada=None, mas sem vaga (salvar para revisão)
                    # continuar mas sem vaga: procurar por id_especifica se possível? pulamos por segurança
                    continue

                id_especifica = ram_to_espec.get(ram_nova_id)
                if id_especifica is None:
                    print(f"⚠️ Ramificada {ram_nova_id} mapeada, mas sem id_especifica. Pulando.")
                    continue

                key_vinc_espec = (s.vinculo_id, id_especifica)

                # se já associei uma vaga pra esse vinculo+especifica, reutiliza
                vaga_id = vaga_por_vinculo_espec.get(key_vinc_espec)
                if vaga_id is None:
                    # tenta pegar vaga inativa disponível pra essa especifica
                    lista_vagas = vagas_disponiveis.get(id_especifica, [])
                    vaga_obj = None
                    if lista_vagas:
                        vaga_obj = lista_vagas.pop(0)
                    else:
                        # não há vaga inativa disponível; tentar criar uma nova vaga (fallback)
                        vaga_obj = Vagas(
                            id_especifica = id_especifica,
                            id_vinculo_atual = None,
                            id_unidade_atual = None,
                            data_criacao = datetime.datetime.now(),
                            data_ultima_alteracao = None,
                            obs = f"AUTOCREATE - {espec_lookup.get(id_especifica, {}).get('simbolo','')} | auto",
                            status_inativa = False,  # vamos já marcar ocupada
                            atualizado_em = datetime.datetime.now(),
                            criado_em = datetime.datetime.now()
                        )
                        db.session.add(vaga_obj)
                        db.session.flush()
                        vagas_criadas += 1

                    # agora temos vaga_obj (existente ou recém criada)
                    # preencher vinculo/unidade da vaga (se ainda não preenchido)
                    if vaga_obj.id_vinculo_atual is None:
                        vaga_obj.id_vinculo_atual = s.vinculo_id
                    if vaga_obj.id_unidade_atual is None:
                        vaga_obj.id_unidade_atual = s.unidade_id
                    vaga_obj.status_inativa = False
                    vaga_obj.atualizado_em = datetime.datetime.now()
                    db.session.add(vaga_obj)
                    db.session.flush()
                    vaga_id = vaga_obj.id
                    vaga_por_vinculo_espec[key_vinc_espec] = vaga_id

                # achar ocorrencia (se possível) usando hint de cod_fc da ramificada
                cod_fc_hint = None
                # tentar pegar cod_fc da ramificada nova
                ram_obj = db.session.get(Ramificada, ram_nova_id)
                if ram_obj:
                    cod_fc_hint = (ram_obj.cod_fc or "").strip()

                id_ocorr = achar_ocorrencia_para_servidor(s.vinculo_id, cod_fc_hint=cod_fc_hint)

                # montar e adicionar historico
                historico = Historico_Vagas(
                    id_vaga = vaga_id,
                    id_ramificada = ram_nova_id,
                    id_rubrica_vinculo = s.rubrica_id,
                    id_funcao = s.funcao_id,
                    id_cargo = s.cargo_id,
                    id_ocorrencia = id_ocorr,
                    id_unidade = s.unidade_id,
                    atualizado_em = datetime.datetime.now(),
                    criado_em = datetime.datetime.now()
                )

                db.session.add(historico)
                historicos_criados += 1

                # commit em lotes
                if historicos_criados % BATCH_SIZE == 0:
                    db.session.commit()
                    print(f"Commit parcial: {historicos_criados} historicos inseridos, {vagas_criadas} vagas criadas.")
            # commit final
            db.session.commit()
            print("===Resumo===")
            print(f"Servidores processados: {contador}")
            print(f"Historicos criados: {historicos_criados}")
            print(f"Vagas criadas (fallback): {vagas_criadas}")
            print(f"Legacy ramificadas sem match: {len(unmatched_legacy)}  | Servidores sem ram nova: {nao_encontrados_ram}")
        
        else:
            print(f"Importação da tabela {nome_tabela} ainda não implementada.")


if __name__ == "__main__":
    print("O que você deseja fazer?")
    print("1 - Resetar tabela")
    print("2 - Importar tabela")
    opcao = input("Escolha (1/2): ")

    if opcao == "1":
        tabela = input("Qual tabela deseja resetar? (Geral/Especifica/Vagas/Ramificada/todas): ")
        resetar_tabela(tabela)
    elif opcao == "2":
        tabela = input("Qual tabela deseja importar? (Geral/Especifica/Vagas/Ramificada): ")
        importar_tabela(tabela)
    else:
        print("Opção inválida")
