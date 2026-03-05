class Servidor_ocorrencia:
    def __init__(
            self,
            controle,
            controle_2,
            ref,
            vinculo,
            cpf,
            cpf_ponto,
            servidor,
            cargo,
            dt_admissao,
            dtdo,
            dt_ocorrencia,
            ferias,
            acerto_13,
            ferias_indenizadas_avos,
            ferias_indenizadas_valor,
            bonus,
            bonus_perc,
            envio_goiasprev,
            goiasprev_folha,
            obs,
            id_sql_servidor,
            id_sql_vinculo,
            grupo_cargo,
            ano,
            mes,
            historico_rhnet,
            envio_rhnet,
            envio_data,
            num_diario_oficial
            ):
        self.controle = controle
        self.controle_2 = controle_2
        self.ref = ref
        self.vinculo = vinculo
        self._cpf = cpf
        self.cpf_ponto = cpf_ponto
        self.servidor = servidor
        self.cargo = cargo
        self.dt_admissao = dt_admissao
        self.dtdo = dtdo
        self.dt_ocorrencia = dt_ocorrencia
        self.ferias = ferias
        self.acerto_13 = acerto_13
        self.ferias_indenizadas_avo = ferias_indenizadas_avos
        self.ferias_indenizadas_valor = ferias_indenizadas_valor
        self.bonus = bonus
        self.bonus_perc = bonus_perc
        self.envio_goiasprev = envio_goiasprev
        self.goiasprev_folha = goiasprev_folha
        self.obs = obs
        self.id_sql_servidor = id_sql_servidor
        self.id_sql_vinculo = id_sql_vinculo
        self.grupo_cargo = grupo_cargo
        self.ano = ano
        self.mes = mes
        self.historico_rhnet = historico_rhnet
        self.envio_rhnet = envio_rhnet
        self.envio_data = envio_data
        self.num_diario_oficial = num_diario_oficial

    @property
    def cpf(self):
        return self._cpf
    @cpf.setter
    def cpf(self, cpf):
        if cpf.startswith("'"):
            self._cpf = cpf[:1]
            return
        self._cpf = cpf