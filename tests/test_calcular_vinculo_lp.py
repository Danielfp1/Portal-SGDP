"""Regressão: Recalcular na ficha não pode quebrar ao usar o número do processo."""

import unittest
from datetime import date, timedelta
from unittest.mock import MagicMock, patch

from app.services.sistema_de_licenca_premio import calculo_vinculo_lp as mod
from app.services.sistema_de_licenca_premio.utils import rotulo_data_publicacao_aposentadoria

_URL_CONFIRMACAO = "/api/sistema_de_licenca_premio/salvar_ocorrencias_confirmadas"
_ALVO_DADOS_SERVIDOR = (
    "app.services.sistema_de_licenca_premio.sistema_de_licenca_premio"
    ".buscar_dados_do_servidor_service"
)


def _dados_servidor() -> dict:
    return {
        "status": "success",
        "data": {
            "cpf": "000.000.000-00",
            "data_nascimento": "1980-01-01",
            "cargo_atual": "Admin",
            "data_inicio_vinculo": "2000-01-01",
        },
    }


class CalcularVinculoProcessoTest(unittest.TestCase):
    def _chamar(self, processo=None):
        post = MagicMock(return_value={"status": "success", "data": []})
        kwargs = {
            "afastamentos_confirmados": [],
            "lp_confirmadas": [],
            "averbacoes_ids": [7],
        }
        if processo is not None:
            kwargs["processo"] = processo
        with patch(_ALVO_DADOS_SERVIDOR, return_value=_dados_servidor()), \
             patch.object(mod, "montar_payload_calculo_vinculo", return_value={"quinquenios": [{}]}), \
             patch.object(mod, "_post_json", post):
            resultado = mod.calcular_vinculo_lp_service(24999, 1, **kwargs)
        return resultado, post

    def test_sem_processo_conclui_sem_excecao(self):
        resultado, post = self._chamar()
        self.assertEqual(resultado["status"], "success")
        urls = [call.args[0] for call in post.call_args_list]
        self.assertNotIn(_URL_CONFIRMACAO, urls)

    def test_com_processo_grava_ocorrencias_confirmadas(self):
        resultado, post = self._chamar("202500006057372")
        self.assertEqual(resultado["status"], "success")
        gravacoes = [
            call for call in post.call_args_list
            if call.args[0] == _URL_CONFIRMACAO
        ]
        self.assertEqual(len(gravacoes), 1)
        corpo = gravacoes[0].args[1]
        self.assertEqual(corpo["processo"], "202500006057372")
        self.assertEqual(corpo["vinculo_id"], 24999)
        self.assertEqual(corpo["averbacoes"], [7])


def _averbacao(ocorrencia_id: int, inicio: str) -> dict:
    return {
        "id": ocorrencia_id,
        "data_de_inicio": inicio,
        "data_de_termino": "2010-01-01",
    }


class SelecionarAverbacoesTest(unittest.TestCase):
    def setUp(self):
        self.lista = [
            _averbacao(2, "2010-01-01"),
            _averbacao(1, "2005-06-01"),
            _averbacao(3, "2015-03-01"),
        ]

    def test_ausente_fica_com_a_mais_antiga(self):
        escolhidas = mod.selecionar_averbacoes(self.lista, None)
        self.assertEqual([item["id"] for item in escolhidas], [1])

    def test_lista_vazia_nao_marca_nenhuma(self):
        self.assertEqual(mod.selecionar_averbacoes(self.lista, []), [])

    def test_intersecao_mantem_a_ordem_da_lista(self):
        escolhidas = mod.selecionar_averbacoes(self.lista, [3, 2, 99])
        self.assertEqual([item["id"] for item in escolhidas], [2, 3])

    def test_intersecao_vazia_volta_a_mais_antiga(self):
        escolhidas = mod.selecionar_averbacoes(self.lista, [99])
        self.assertEqual([item["id"] for item in escolhidas], [1])


def _periodo_lp(dias: int, inicio: date | None = None) -> dict:
    comeco = inicio or date(2020, 1, 1)
    return {
        "data_de_inicio": comeco.isoformat(),
        "data_de_termino": (comeco + timedelta(days=dias - 1)).isoformat(),
    }


class ContarLpUsufruidas90DiasTest(unittest.TestCase):
    def test_sem_ocorrencia_fica_zerado(self):
        self.assertEqual(
            mod.contar_lp_usufruidas_90_dias([]),
            {"quantidade": 0, "meses_parciais": 0},
        )

    def test_abaixo_de_30_dias_nao_vira_mes(self):
        self.assertEqual(
            mod.contar_lp_usufruidas_90_dias([_periodo_lp(29)]),
            {"quantidade": 0, "meses_parciais": 0},
        )

    def test_meses_sem_fechar_quinquenio(self):
        self.assertEqual(
            mod.contar_lp_usufruidas_90_dias([_periodo_lp(30)]),
            {"quantidade": 0, "meses_parciais": 1},
        )
        self.assertEqual(
            mod.contar_lp_usufruidas_90_dias([_periodo_lp(89)]),
            {"quantidade": 0, "meses_parciais": 2},
        )

    def test_bloco_de_90_nao_deixa_resto(self):
        self.assertEqual(
            mod.contar_lp_usufruidas_90_dias([_periodo_lp(90)]),
            {"quantidade": 1, "meses_parciais": 0},
        )
        self.assertEqual(
            mod.contar_lp_usufruidas_90_dias([_periodo_lp(180)]),
            {"quantidade": 2, "meses_parciais": 0},
        )

    def test_resto_abaixo_de_30_depois_do_bloco_some(self):
        self.assertEqual(
            mod.contar_lp_usufruidas_90_dias([_periodo_lp(100)]),
            {"quantidade": 1, "meses_parciais": 0},
        )

    def test_170_dias_deixa_dois_meses(self):
        self.assertEqual(
            mod.contar_lp_usufruidas_90_dias([_periodo_lp(170)]),
            {"quantidade": 1, "meses_parciais": 2},
        )

    def test_periodos_somam_antes_de_fechar_o_bloco(self):
        segundo = date(2020, 1, 1) + timedelta(days=50)
        contagem = mod.contar_lp_usufruidas_90_dias([
            _periodo_lp(50),
            _periodo_lp(40, segundo),
        ])
        self.assertEqual(contagem, {"quantidade": 1, "meses_parciais": 0})


def _afastamento(inicio: str, fim: str, tipo: str = "LMA") -> dict:
    return {
        "id": 1,
        "data_de_inicio": inicio,
        "data_de_termino": fim,
        "tipo_afastamento": tipo,
        "sujeito_confirmacao": False,
    }


def _post_calculo(afastamentos: list) -> object:
    def _post(path, payload, timeout=60):
        if path.endswith("buscar_afastamentos_lp_novo"):
            inicio = payload.get("inicio") or ""
            fim = payload.get("fim") or ""
            if not inicio and not fim:
                return {"status": "success", "data": list(afastamentos)}
            janela = [
                item for item in afastamentos
                if item["data_de_inicio"] <= fim and item["data_de_termino"] >= inicio
            ]
            return {"status": "success", "data": janela}
        return {"status": "success", "data": []}

    return _post


class MarcoAfastamentoTest(unittest.TestCase):
    """Suspensão empurra o fim. O marco continua sendo o limite da contagem."""

    def _calcular(self, cargo: str, inicio: date, afastamentos: list) -> dict:
        with patch.object(mod, "_post_json", _post_calculo(afastamentos)):
            return mod.montar_payload_calculo_vinculo(
                vinculo_id=30376,
                cpf="000.000.000-00",
                cargo=cargo,
                data_inicio=inicio,
                data_nascimento=date(1970, 1, 1),
                usuario_id=1,
                averbacoes_ids=[],
            )

    def test_professor_nao_grava_periodo_que_a_suspensao_leva_alem_do_marco(self):
        payload = self._calcular(
            "Professor - IV",
            date(2010, 2, 22),
            [
                _afastamento("2011-12-03", "2012-01-01"),
                _afastamento("2019-08-02", "2019-09-15"),
            ],
        )
        quinquenios = payload["quinquenios"]
        self.assertEqual(
            [(q["inicio"], q["fim"], q["status_q"]) for q in quinquenios],
            [("2010-02-22", "2015-03-23", "SUSPENSO - ADQUIRIDO")],
        )

    def test_suspensao_que_fecha_antes_do_marco_permanece(self):
        payload = self._calcular(
            "Professor - IV",
            date(2010, 2, 22),
            [_afastamento("2011-12-03", "2012-01-01")],
        )
        self.assertEqual(
            [q["fim"] for q in payload["quinquenios"]],
            ["2015-03-23", "2020-03-23"],
        )

    def test_fim_no_dia_anterior_ao_marco_entra(self):
        payload = self._calcular("Professor - IV", date(2015, 4, 28), [])
        self.assertEqual(
            [(q["inicio"], q["fim"]) for q in payload["quinquenios"]],
            [("2015-04-28", "2020-04-27")],
        )

    def test_um_dia_de_suspensao_que_encosta_no_marco_fica_de_fora(self):
        payload = self._calcular(
            "Professor - IV",
            date(2015, 4, 28),
            [_afastamento("2016-01-01", "2016-01-01")],
        )
        self.assertEqual(payload["quinquenios"], [])


class ExclusaoVinculoTest(unittest.TestCase):
    """A exclusão encurta o limite só quando cai no marco ou antes."""

    def test_limite_inclui_o_dia_da_exclusao(self):
        marco = date(2020, 7, 30)
        exclusao = date(2018, 6, 15)
        self.assertEqual(mod.limite_contagem_quinquenio(marco, exclusao), date(2018, 6, 16))

    def test_exclusao_no_dia_do_marco_inclui_esse_dia(self):
        marco = date(2020, 4, 28)
        self.assertEqual(mod.limite_contagem_quinquenio(marco, marco), date(2020, 4, 29))

    def test_exclusao_depois_do_marco_mantem_o_marco(self):
        marco = date(2020, 7, 30)
        self.assertEqual(
            mod.limite_contagem_quinquenio(marco, date(2024, 1, 1)),
            marco,
        )

    def test_sem_exclusao_mantem_o_marco(self):
        self.assertEqual(
            mod.limite_contagem_quinquenio(date(2020, 7, 30), None),
            date(2020, 7, 30),
        )

    def test_tempo_de_servico_inclui_os_dois_dias(self):
        inicio = date(2010, 1, 1)
        self.assertEqual(mod.tempo_de_servico_ate(inicio, inicio), 1)
        self.assertEqual(mod.tempo_de_servico_ate(inicio, date(2010, 1, 10)), 10)

    def test_tempo_de_servico_sem_exclusao_nao_soma_hoje(self):
        self.assertEqual(mod.tempo_de_servico_ate(date.today(), None), 0)

    def test_quinquenio_que_termina_na_exclusao_entra(self):
        with patch.object(mod, "_post_json", _post_calculo([])):
            payload = mod.montar_payload_calculo_vinculo(
                vinculo_id=1,
                cpf="000.000.000-00",
                cargo="Analista",
                data_inicio=date(2010, 1, 2),
                data_nascimento=date(1970, 1, 1),
                usuario_id=1,
                averbacoes_ids=[],
                data_fim_vinculo=date(2015, 1, 1),
            )
        self.assertEqual(
            [(q["inicio"], q["fim"]) for q in payload["quinquenios"]],
            [("2010-01-02", "2015-01-01")],
        )
        self.assertEqual(payload["tempo_de_servico"], (date(2015, 1, 1) - date(2010, 1, 2)).days + 1)


class TempoTotalPdfTest(unittest.TestCase):
    def test_fim_da_aposentadoria_substitui_a_referencia(self):
        from app.services.sistema_de_licenca_premio.pdf_builder import (
            calcular_tempo_total_formatado,
        )

        ate_aposentadoria = calcular_tempo_total_formatado(
            "2010-01-02",
            "11/12/2026",
            [],
            "2015-01-01",
        )
        direto = calcular_tempo_total_formatado("2010-01-02", "01/01/2015", [])
        ate_referencia = calcular_tempo_total_formatado("2010-01-02", "11/12/2026", [])
        self.assertEqual(ate_aposentadoria, direto)
        self.assertNotEqual(ate_aposentadoria, ate_referencia)


class RotuloAposentadoriaTest(unittest.TestCase):
    def test_hoje_e_passado_sao_publicacao(self):
        hoje = date(2026, 12, 11)
        self.assertEqual(
            rotulo_data_publicacao_aposentadoria("2026-12-11", hoje),
            "Data Publicação Aposentadoria",
        )
        self.assertEqual(
            rotulo_data_publicacao_aposentadoria("2019-05-01", hoje),
            "Data Publicação Aposentadoria",
        )

    def test_futuro_continua_previsao(self):
        self.assertEqual(
            rotulo_data_publicacao_aposentadoria("2027-01-01", date(2026, 12, 11)),
            "Data Previsão Aposentadoria",
        )


class AposentadoriaCorteTest(unittest.TestCase):
    """Aposentadoria Goiasprev fecha quinquênio e tempo de serviço."""

    def test_publicacao_no_marco_inclui_o_dia(self):
        marco = date(2020, 7, 30)
        self.assertEqual(
            mod.limite_contagem_quinquenio(marco, None, marco),
            date(2020, 7, 31),
        )

    def test_publicacao_antes_do_marco_antecipa_o_limite(self):
        marco = date(2020, 7, 30)
        publicacao = date(2018, 6, 15)
        self.assertEqual(
            mod.limite_contagem_quinquenio(marco, None, publicacao),
            date(2018, 6, 16),
        )

    def test_exclusao_e_aposentadoria_vale_a_que_fecha_primeiro(self):
        marco = date(2020, 7, 30)
        self.assertEqual(
            mod.limite_contagem_quinquenio(marco, date(2018, 1, 10), date(2019, 6, 1)),
            date(2018, 1, 11),
        )

    def test_retroativa_depois_do_marco_nao_usa_a_publicacao(self):
        marco = date(2020, 7, 30)
        self.assertIsNone(
            mod.data_corte_quinquenio(marco, date(2021, 1, 1), date(2018, 1, 1))
        )
        self.assertEqual(
            mod.data_corte_quinquenio(marco, None, date(2018, 1, 1)),
            date(2018, 1, 1),
        )

    def test_tempo_de_servico_para_na_retroativa_mesmo_depois_de_2020(self):
        inicio = date(2010, 1, 2)
        retroativa = date(2022, 1, 1)
        self.assertEqual(
            mod.tempo_de_servico_ate(inicio, None, retroativa, date(2019, 5, 1)),
            (retroativa - inicio).days + 1,
        )

    def test_tempo_de_servico_para_na_data_mais_cedo(self):
        inicio = date(2010, 1, 2)
        exclusao = date(2018, 6, 15)
        self.assertEqual(
            mod.tempo_de_servico_ate(inicio, exclusao, date(2019, 6, 1), None),
            (exclusao - inicio).days + 1,
        )

    def test_retroativa_futura_nao_volta_para_a_publicacao(self):
        inicio = date(2010, 1, 2)
        hoje = date(2026, 12, 11)
        dias = mod.tempo_de_servico_ate(
            inicio,
            None,
            date(2027, 1, 1),
            date(2019, 5, 1),
            hoje,
        )
        self.assertEqual(dias, (hoje - inicio).days)

    def test_retroativa_futura_com_exclusao_passada_usa_a_exclusao(self):
        inicio = date(2010, 1, 2)
        exclusao = date(2018, 6, 15)
        self.assertEqual(
            mod.tempo_de_servico_ate(
                inicio,
                exclusao,
                date(2027, 1, 1),
                date(2019, 5, 1),
                date(2026, 12, 11),
            ),
            (exclusao - inicio).days + 1,
        )

    def test_quinquenio_corta_na_retroativa_e_o_tempo_vai_ate_ela(self):
        retroativa = date(2015, 1, 1)
        with patch.object(mod, "_post_json", _post_calculo([])):
            payload = mod.montar_payload_calculo_vinculo(
                vinculo_id=1,
                cpf="000.000.000-00",
                cargo="Analista",
                data_inicio=date(2010, 1, 2),
                data_nascimento=date(1970, 1, 1),
                usuario_id=1,
                averbacoes_ids=[],
                data_publicacao_aposentadoria=date(2014, 1, 1),
                data_retroativa_aposentadoria=retroativa,
            )
        self.assertEqual(
            [(q["inicio"], q["fim"]) for q in payload["quinquenios"]],
            [("2010-01-02", "2015-01-01")],
        )
        self.assertEqual(
            payload["tempo_de_servico"],
            (retroativa - date(2010, 1, 2)).days + 1,
        )

    def test_recalcular_repassa_as_datas_de_aposentadoria(self):
        dados = _dados_servidor()
        dados["data"]["data_publicacao_aposentadoria"] = "2019-05-01"
        dados["data"]["data_retroativa_aposentadoria"] = "2018-03-15"
        montar = MagicMock(return_value={"quinquenios": [{}]})
        with patch(_ALVO_DADOS_SERVIDOR, return_value=dados), \
             patch.object(mod, "montar_payload_calculo_vinculo", montar), \
             patch.object(mod, "_post_json", MagicMock(return_value={"status": "success", "data": []})):
            resultado = mod.calcular_vinculo_lp_service(
                24999,
                1,
                afastamentos_confirmados=[],
                lp_confirmadas=[],
                averbacoes_ids=[],
            )
        self.assertEqual(resultado["status"], "success")
        self.assertEqual(montar.call_args.kwargs["data_publicacao_aposentadoria"], date(2019, 5, 1))
        self.assertEqual(montar.call_args.kwargs["data_retroativa_aposentadoria"], date(2018, 3, 15))


if __name__ == "__main__":
    unittest.main()
