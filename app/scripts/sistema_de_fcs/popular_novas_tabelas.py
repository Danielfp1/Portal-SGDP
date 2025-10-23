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
import re
from datetime import datetime
from flask import json
from sqlalchemy import text, or_, func

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

# Imports locais
from app.config.db import db
from app.config.config import create_context
from app.scripts.sistema_de_fcs.tipologias_fcs import tipologias
from app.models.base.RubricaVinculo import RubricaVinculo
from app.models.base.Ocorrencia import Ocorrencia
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
from app.models.sistema_de_fcs.Detalhes import Detalhes
from app.models.sistema_de_fcs.Tipada import Tipada
from app.models.sistema_de_fcs.Variavel import Variavel


# Teste
def teste():
    app = create_context()
    with app.app_context():
        # Busca os pares únicos (tipo_ocorrencia, nome_fc) da tabela Detalhes
        tipos_unicos = (
            db.session.query(
                Detalhes.detalhe_nome_tipo_ocorrencia,
                Detalhes.detalhe_nome_fc
            )
            .filter(Detalhes.detalhe_nome_tipo_ocorrencia.isnot(None))
            .distinct()
            .order_by(Detalhes.detalhe_nome_tipo_ocorrencia.asc())
            .all()
        )

    print("Tipos únicos de ocorrência e seus nomes de FC:")
    for tipo_ocorrencia, nome_fc in tipos_unicos:
        print(f"{tipo_ocorrencia}  |  {nome_fc}")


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
                    
        elif nome_tabela == "Tipada":
            IGNORAR = {"GRATSECAF - VAR - 1", "GRATSECAF - VAR - 2", "GRATSECAF - VAR - 3"}

            SECAF_30 = {"FCESECAF", "FCEGE", "GRATSECAF - FIXO"}
            SECAF_3 = {"FCESECAF-CEPI", "GRATSECAF - CEPI", "FCEGE-CEPI"}
            FCS = {"FC-AFIN", "FC-APED", "FC-IESC", "FC-SAE", "FC-SAD"}

            inseridos = 0
            ignorados = 0
            sem_especifica = []
            for cod, dados in tipologias.items():
                simbolo = dados['simbolo']
                print(f"Processando cod - símbolo: {cod}-{simbolo}")
                print(f"Dados completos: {dados}")

                # Ignorar símbolos que não devem ser tratados
                if simbolo in IGNORAR or "VAR" in dados.get("descricao_rhnet"):
                    ignorados += 1
                    continue

                if simbolo in SECAF_30.union(SECAF_3).union(FCS):
                    if simbolo in SECAF_30:
                        qtd = 31
                    else:
                        qtd = 4
                        
                    if simbolo == "GRATSECAF - FIXO":
                        simbolo_base = "GRATSECAF"
                    else:
                        simbolo_base = simbolo
                    
                    for i in range(1, qtd):
                        if simbolo in FCS:
                            simbolo_especifica = f"{simbolo_base}{i}"
                            obs_texto = f"{simbolo_base} PORTE {i}"
                        else:
                            simbolo_especifica = f"{simbolo_base} - {i}"
                            obs_texto = simbolo_especifica

                        especifica = Especifica.query.filter_by(simbolo=simbolo_especifica).first()

                        if not especifica:
                            sem_especifica.append(simbolo_especifica)
                            continue

                        nova_tipada = Tipada(
                            id_geral=especifica.id_geral,
                            tipo_ocorrencia=dados.get("tipo_de_ocorrencia"),
                            descricao=dados.get("descricao_rhnet"),
                            simbolo=simbolo,
                            cod_fc=cod,
                            qtde_vagas=especifica.qtde_vagas,
                            valor_total=especifica.valor_total,
                            obs=obs_texto,
                            possui_variavel=True,
                            inclusao_calculo=especifica.inclusao_calculo,
                            status_inativa=especifica.status_inativa,
                            criado_em=datetime.now(),
                            atualizado_em=datetime.now()
                        )
                        db.session.add(nova_tipada)
                        inseridos += 1

                    continue  # pula o resto, pois já tratamos SECAF

                # Demais casos normais
                especifica = Especifica.query.filter_by(simbolo=str(simbolo)).first()

                if not especifica:
                    sem_especifica.append(simbolo)
                    continue

                nova_tipada = Tipada(
                    id_geral=especifica.id_geral,
                    tipo_ocorrencia=dados.get("tipo_de_ocorrencia"),
                    descricao=dados.get("descricao_rhnet"),
                    simbolo=simbolo,
                    cod_fc=cod,
                    qtde_vagas=especifica.qtde_vagas,
                    valor_total=especifica.valor_total,
                    obs=None,
                    possui_variavel=False,
                    inclusao_calculo=especifica.inclusao_calculo,
                    status_inativa=False,
                    criado_em=datetime.now(),
                    atualizado_em=datetime.now()
                )
                db.session.add(nova_tipada)
                inseridos += 1
            db.session.commit()

            print(f"Inserções concluídas!")
            print(f"  Inseridos: {inseridos}")
            print(f"  Ignorados: {ignorados}")
            print(f"  Sem específica encontrada: {len(sem_especifica)}")
            if sem_especifica:
                print("\nSímbolos sem específica:")
                for simb in sem_especifica:
                    print(f" - {simb}")

        elif nome_tabela == "Variavel":
            SECAF_GE = {
                "FCESECAF", "FCEGE", "GRATSECAF",
                "FCESECAF-CEPI", "GRATSECAF - CEPI", "FCEGE-CEPI"
            }

            ramificadas = db.session.query(Ramificada).all()
            inseridos = 0
            sem_match = []

            def tipo_da_ramificada(desc):
                # Remove prefixos comuns pra facilitar comparação
                desc = desc.strip()

                if desc.startswith("Função Comissionada Educacional Secretário Escolar e Coordenador Administrativo Financeiro - CEPI"):
                    return "FCESECAF-CEPI"
                elif desc.startswith("Função Comissionada Educacional Secretário Escolar e Coordenador Administrativo Financeiro"):
                    return "FCESECAF"
                elif desc.startswith("Função Comissionada Educacional de Gestor Escolar dos Centros de Ensino em Período Integral"):
                    return "FCEGE-CEPI"
                elif desc.startswith("Função Comissionada de Gestor Escolar"):
                    return "FCEGE"
                elif desc.startswith("Gratificação Secretário Escolar e Coordenador Administrativo Financeiro - CEPI"):
                    return "GRATSECAF - CEPI"
                elif desc.startswith("Gratificação Secretário Escolar e Coordenador Administrativo Financeiro"):
                    return "GRATSECAF"
                else:
                    return None

            for tp in db.session.query(Tipada).all():
                if tp.simbolo not in SECAF_GE:
                    continue

                # Extrai número da tipologia do obs (ex: "FCESECAF - 3")
                try:
                    numero_tipologia = tp.obs.split("-")[-1].strip()
                except:
                    numero_tipologia = None

                for i in range(1, 4):
                    valor_var = 0.0
                    encontrou = False

                    for ram in ramificadas:
                        if "VARIÁVEL" not in ram.descricao.upper():
                            continue

                        tipo_ram = tipo_da_ramificada(ram.descricao)
                        if not tipo_ram or tipo_ram != tp.simbolo:
                            continue

                        # Verifica se o número da tipologia bate
                        partes = ram.descricao.split(" - ")
                        # normalmente formato: "... - 3 - VARIÁVEL 2"
                        if len(partes) >= 3:
                            num_ram = partes[-2].strip()
                            var_txt = partes[-1].strip()  # tipo "VARIÁVEL 1"
                        else:
                            # caso FCGE que só tem um hifen antes do VARIÁVEL
                            texto = partes[0]
                            if " " in texto.split()[-1]:
                                num_ram = texto.split()[-1]
                            else:
                                num_ram = None
                            var_txt = partes[-1].strip() if len(partes) > 1 else ""

                        if num_ram == numero_tipologia and f"VARIÁVEL {i}" in var_txt:
                            valor_var = ram.valor_unitario
                            encontrou = True
                            break

                    nova_variavel = Variavel(
                        id_tipada=tp.id,
                        variacao=f"VAR {i}",
                        valor_variavel=valor_var,
                        obs=f"{tp.descricao} - VAR {i}",
                        possui_reducao=False,
                        status_inativa=False,
                        atualizado_em=datetime.now(),
                        criado_em=datetime.now()
                    )
                    db.session.add(nova_variavel)
                    inseridos += 1

                    if not encontrou:
                        sem_match.append(f"simb:{tp.simbolo} | obs:{tp.obs} | var:VAR {i}")

            print(f"Variáveis inseridas: {inseridos}")
            if sem_match:
                print("\nSem correspondência encontrada:")
                for s in sem_match:
                    print(" -", s)

            db.session.commit()
            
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
                    atualizado_em=datetime.now(),
                    criado_em=datetime.now(),
                    status_inativa=False,
                    cod_fc=fr.cod_fc,
                    frequencia_alunos=fr.frequencia,
                    id_ramificada_antiga=fr.id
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
                    descricao_texto = f"{esp.simbolo}"

                    nova_vaga = Vagas(
                        id_especifica=esp.id,
                        id_vinculo_atual=None,
                        id_unidade_atual=None,
                        data_criacao=datetime.now(),
                        data_ultima_alteracao=None,
                        descricao=descricao_texto,
                        obs="Vaga gerada na importação inicial.",
                        disponivel=True,
                        excedente=False,
                        status_inativa=False,
                        atualizado_em=datetime.now(),
                        criado_em=datetime.now()
                    )

                    db.session.add(nova_vaga)
                    contador_total += 1
                    
            db.session.commit()            
            print("Tabela Vagas populada com sucesso!")

        elif nome_tabela == "Historico_Vagas":
            
            servidores_setembro = (
                db.session.query(FCsServidor)
                .join(FCsServidor.rubrica_vinculo)  # acessa relação com Rubrica_Vinculo
                .filter(RubricaVinculo.referencia_id == 11)
                .all()
            )
            lista_variaveis = []

            for srv in servidores_setembro:
                if not srv.fc_id:
                    continue # ignora se não tem ramificada associada

                nova_ram = db.session.query(Ramificada).filter(Ramificada.id_ramificada_antiga == srv.fc_id).first()
                if not nova_ram:
                    print(f"Nenhuma Ramificada nova para FCsRamificada {srv.fc_id}")
                    continue

                # Só preenche a vaga se for FIXO ou VALOR CHEIO
                if nova_ram.variavel in ("FIXO", "VALOR CHEIO"):
                    vaga = (
                    db.session.query(Vagas)
                        .filter(
                            Vagas.id_especifica == nova_ram.id_especifica,
                            (Vagas.id_vinculo_atual.is_(None) | (Vagas.id_vinculo_atual == srv.vinculo_id)),
                            Vagas.disponivel == True  # vaga livre
                        )
                        .first()
                    )
                    if not vaga:
                        print(f"Nenhuma vaga livre para o vinculo {srv.vinculo_id} na fc {nova_ram.id_especifica}. Criando vaga excedente.")

                        vaga = Vagas(
                            id_especifica=nova_ram.id_especifica,
                            id_unidade_atual=srv.unidade_id,
                            id_vinculo_atual=srv.vinculo_id,
                            data_criacao=datetime.now(),
                            data_ultima_alteracao=None,
                            excedente=True,
                            disponivel=False,
                            status_inativa=False,
                            descricao=nova_ram.especifica.simbolo if nova_ram.especifica else srv.fc_ramificada.caracteristica,
                            obs=f"Vaga excedente criada automaticamente em {datetime.now():%d/%m/%Y}",
                            atualizado_em=datetime.now(),
                            criado_em=datetime.now()
                        )
                        db.session.add(vaga)
                        db.session.flush()  # pra garantir que vaga.id exista no mesmo commit
                        novo_hist = Historico_Vagas(
                            id_vaga=vaga.id,
                            id_ramificada=nova_ram.id,
                            id_rubrica_vinculo=srv.rubrica_id,
                            id_funcao=srv.funcao_id,
                            id_cargo=srv.cargo_id,
                            id_unidade=srv.unidade_id,
                            data_inicio=srv.data_inicio,
                            data_fim=srv.data_fim,
                            criado_em=datetime.now(),
                            atualizado_em=datetime.now()
                        )
                        db.session.add(novo_hist)
                        continue
                    
                    # Caso seja FIXO ou VALOR CHEIO, preenche uma vaga normalmente
                    vaga.id_vinculo_atual = srv.vinculo_id
                    vaga.id_unidade_atual = srv.unidade_id
                    vaga.disponivel = False

                    novo_hist = Historico_Vagas(
                        id_vaga=vaga.id,
                        id_ramificada=nova_ram.id,
                        id_rubrica_vinculo=srv.rubrica_id,
                        id_funcao=srv.funcao_id,
                        id_cargo=srv.cargo_id,
                        id_unidade=srv.unidade_id,
                        data_inicio=srv.data_inicio,
                        data_fim=srv.data_fim,
                        criado_em=datetime.now(),
                        atualizado_em=datetime.now()
                    )
                    db.session.add(novo_hist)
                else:
                    # VARIÁVEL guarda pra depois prqa garantir que as vagas foram preenchidas
                    lista_variaveis.append((srv, nova_ram))

            # Agora processa as variáveis
            for srv, nova_ram in lista_variaveis:
                vaga_existente = (
                    db.session.query(Vagas)
                    .filter(
                        Vagas.id_vinculo_atual == srv.vinculo_id,
                        Vagas.id_especifica == nova_ram.id_especifica
                    )
                    .first()
                )
                if not vaga_existente:
                    # cria vaga excedente já ocupada e cria historico (mesma lógica que acima)
                    print(f"SEM VAGA PRA {srv.vinculo_id} com variavel {nova_ram.variavel}, criando excedente")
                    vaga = Vagas(
                        id_especifica=nova_ram.id_especifica,
                        id_unidade_atual=srv.unidade_id,
                        id_vinculo_atual=srv.vinculo_id,
                        data_criacao=datetime.now(),
                        data_ultima_alteracao=None,
                        excedente=True,
                        disponivel=False,
                        status_inativa=False,
                        descricao=nova_ram.especifica.simbolo if nova_ram.especifica else srv.fc_ramificada.caracteristica,
                        obs=f"VAGA EXCENDENTE CRIADA PRA FC COM VARIÁVEL",
                        atualizado_em=datetime.now(),
                        criado_em=datetime.now()
                    )
                    db.session.add(vaga)
                    db.session.flush()
                    vaga_id = vaga.id
                else:
                    vaga_id = vaga_existente.id

                # Cria historico vinculando a vaga existente
                novo_hist = Historico_Vagas(
                    id_vaga=vaga_id,
                    id_ramificada=nova_ram.id,
                    id_rubrica_vinculo=srv.rubrica_id,
                    id_funcao=srv.funcao_id,
                    id_cargo=srv.cargo_id,
                    id_unidade=srv.unidade_id,
                    data_inicio=srv.data_inicio,
                    data_fim=srv.data_fim,
                    criado_em=datetime.now(),
                    atualizado_em=datetime.now()
                )
                db.session.add(novo_hist)

            db.session.commit()
            print("Historico_Vagas e Vagas atualizadas com sucesso para setembro")

        else:
            print(f"Importação da tabela {nome_tabela} ainda não implementada.")


if __name__ == "__main__":
    print("O que você deseja fazer?")
    print("1 - Resetar tabela")
    print("2 - Importar tabela")
    print("3 - Rodar o teste")
    opcao = input("Escolha (1/2/3): ")

    if opcao == "1":
        tabela = input("Qual tabela deseja resetar?")
        resetar_tabela(tabela)
    elif opcao == "2":
        tabela = input("Qual tabela deseja importar?")
        importar_tabela(tabela)
    elif opcao == "3":
        teste()
    else:
        print("Opção inválida")
