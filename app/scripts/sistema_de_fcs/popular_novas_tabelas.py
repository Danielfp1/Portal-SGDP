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
from sqlalchemy import text, or_, func

sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

# Imports locais
from app.config.db import db
from app.config.config import create_context
from app.models.base.RubricaVinculo import RubricaVinculo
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
                        data_criacao=datetime.datetime.now(),
                        data_ultima_alteracao=None,
                        descricao=descricao_texto,
                        obs=None,
                        disponivel=True,
                        excedente=False,
                        status_inativa=False,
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
                            Vagas.status_inativa == True  # vaga livre
                        )
                        .first()
                    )
                    if not vaga:
                        print(f"Nenhuma vaga livre para a fc específica {nova_ram.id_especifica}")
                        continue
                    
                    # Caso seja FIXO ou VALOR CHEIO, preenche uma vaga normalmente
                    vaga.id_vinculo_atual = srv.vinculo_id
                    vaga.id_unidade_atual = srv.unidade_id
                    vaga.status_inativa = False

                    novo_hist = Historico_Vagas(
                        id_vaga=vaga.id,
                        id_ramificada=nova_ram.id,
                        id_rubrica_vinculo=srv.rubrica_id,
                        id_funcao=srv.funcao_id,
                        id_cargo=srv.cargo_id,
                        id_unidade=srv.unidade_id,
                        id_ocorrencia=None, # vamo preencher depois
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
                if vaga_existente:
                    # Cria historico vinculando a vaga existente
                    novo_hist = Historico_Vagas(
                        id_vaga=vaga_existente.id,
                        id_ramificada=nova_ram.id,
                        id_rubrica_vinculo=srv.rubrica_id,
                        id_funcao=srv.funcao_id,
                        id_cargo=srv.cargo_id,
                        id_unidade=srv.unidade_id,
                        id_ocorrencia=None,  # preenche depois
                        criado_em=datetime.now(),
                        atualizado_em=datetime.now()
                    )
                    db.session.add(novo_hist)
                else:
                    # Nenhuma vaga preenchida ainda, então não ocupa nada
                    print(f"Nenhuma vaga para {srv.vinculo_id} com variavel {nova_ram.variavel}")

            db.session.commit()
            print("Historico_Vagas e Vagas atualizadas com sucesso para setembro")

        else:
            print(f"Importação da tabela {nome_tabela} ainda não implementada.")


if __name__ == "__main__":
    print("O que você deseja fazer?")
    print("1 - Resetar tabela")
    print("2 - Importar tabela")
    opcao = input("Escolha (1/2): ")

    if opcao == "1":
        tabela = input("Qual tabela deseja resetar? (Geral/Especifica/Vagas/Ramificada/Historico_Vagas/todas): ")
        resetar_tabela(tabela)
    elif opcao == "2":
        tabela = input("Qual tabela deseja importar? (Geral/Especifica/Vagas/Ramificada/Historico_Vagas): ")
        importar_tabela(tabela)
    else:
        print("Opção inválida")
