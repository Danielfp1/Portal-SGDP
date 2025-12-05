# =================================================================================================================================================================
# Imports
# =================================================================================================================================================================

# Imports padrões

# Imports de terceiros

# Imports locais

################################################################################################################################################################################################
# Services
################################################################################################################################################################################################

def calcular_carga_horaria_service(query):
    
    from app.models.sistema_de_aposentadoria.CargaHorariaReferencia import CargaHorariaReferencia
    from app.models.base.Vinculo import Vinculo
    from app.models.base.Referencia import Referencia
    
    # Busca as cargas horárias relacionadas ao vínculo informado
    cargas_horarias = CargaHorariaReferencia.query\
        .join(Vinculo, CargaHorariaReferencia.vinculo_id == Vinculo.id)\
        .join(Referencia, Referencia.id == CargaHorariaReferencia.referencia_id)\
        .filter(Vinculo.vinculo == query)\
        .order_by(Referencia.ano.asc(), Referencia.mes.asc())\
        .all()
    anos = sorted(list(set([carga_horaria.referencia.ano for carga_horaria in cargas_horarias])))
    
    # TODO:  Regras de cálculo da carga horária
    
    
    # Formatação dos dados
    cargas_horarias_formatadas = {}
    for ano in anos:
        
        # Busca as cargas horárias do ano atual
        cargas_horarias_ano_atual = CargaHorariaReferencia.query\
            .join(Vinculo, CargaHorariaReferencia.vinculo_id == Vinculo.id)\
            .join(Referencia, Referencia.id == CargaHorariaReferencia.referencia_id)\
            .filter(Vinculo.vinculo == query, Referencia.ano == ano)\
            .order_by(Referencia.ano.asc(), Referencia.mes.asc())\
            .all()

        # Cria um dicionário com os meses e valores correspondentes
        dados_meses = {c.referencia.mes: c.ch for c in cargas_horarias_ano_atual}

        # Gera uma lista completando com 0 os meses que não possuem dados
        lista_ano_completo = []
        for mes in range(1, 13):
            lista_ano_completo.append(dados_meses.get(mes, "-"))
        
        # Adiciona a lista formatada ao dicionário final
        cargas_horarias_formatadas[ano] = lista_ano_completo

    return cargas_horarias_formatadas, anos

def enviar_carga_horaria_sei_service(vinculo: str, tabela: str):
    pass