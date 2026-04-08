# from ...scripts.monitoramento_fcs.bots.atualizar_tipada import buscar_fcs_grat, detalhar_fcs_sem_var, detalhar_fcs_com_var
# from ...scripts.sistema_de_fcs.tipologias_fcs import tipologias

# TODO:
    # Sem variável: 
        # Associar "id_geral", "tipo_ocorrencia", "obs", "inclusao_calculo"
    # Com variável:
        # Socciar "id_geral", "tipo_ocorrencia", "inclusao_calculo"

# def atualizar_tipadas():
    # Busca as FCs e GRATs do RHNet
    # fcs_sem_var, fcs_com_var, fcs_inativas = buscar_fcs_grat()

    # Busca os detalhes de cada FCs e GRATs sem variável do RHNet
    # fcs_sem_var_detalhadas = detalhar_fcs_sem_var(fcs_sem_var)
    # Documentação de retorno do acima errado, retorna:
    # [{'descricao': 'Função Comissionada Adm. Educacional I', 'simbolo': 'FCAE I', 'cod_fc': '150', 'qtde_vagas': '12', 'valor_total': '2.500,00', 'possui_variavel': 0, 'status_inativa': 0}, ..., {...}]


    # Busca os detalhes de cada FCs e GRATs com variável do RHNet
    # fcs = detalhar_fcs_com_var(fcs_com_var)
    # for fc in fcs:
        # pass
    # print()


# def atualizar_fcs_sem_var(fcs_sem_var_detalhadas):
    # pass
#