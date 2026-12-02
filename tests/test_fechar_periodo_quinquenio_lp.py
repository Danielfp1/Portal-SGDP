"""DISP, CESS, MAND, LIP e LAC interrompem com um dia. LMB e LMA seguem o limite."""

import unittest
from datetime import date
from unittest.mock import patch

from app.services.sistema_de_licenca_premio import calculo_vinculo_lp as mod


_CASO_CINCO = [
    ("2003-02-14", "2003-03-15", "LMA"),
    ("2015-08-03", "2015-10-01", "LMA"),
    ("2019-10-09", "2019-10-23", "LMA"),
    ("2019-10-25", "2019-11-23", "LMA"),
    ("2019-11-24", "2019-12-23", "LMA"),
]

def _licenca(inicio: str, fim: str, sigla: str = "LMA", ocorrencia: str = "") -> dict:
    item = {
        "data_de_inicio": inicio,
        "data_de_termino": fim,
        "tipo_afastamento": sigla,
    }
    if ocorrencia:
        item["tipo_de_ocorrencia"] = ocorrencia
    return item


def _cinco_licencas() -> list:
    return [_licenca(inicio, fim, sigla) for inicio, fim, sigla in _CASO_CINCO]


def _fechar(inicio: str, licencas: list) -> dict:
    return mod.fechar_periodo_quinquenio(date.fromisoformat(inicio), licencas)


class FecharPeriodoQuinquenioTest(unittest.TestCase):
    def test_cinco_licencas_suspendem_o_quarto(self):
        quinquenios = mod.listar_quinquenios(
            date(1999, 8, 2),
            date(2020, 7, 30),
            _cinco_licencas(),
        )
        self.assertEqual(
            [
                (q["inicio"], q["fim"], q["status_q"], q["justificativa"])
                for q in quinquenios
            ],
            [
                ("1999-08-02", "2004-08-31", "SUSPENSO - ADQUIRIDO", ""),
                ("2004-09-01", "2009-08-31", "ADQUIRIDO", ""),
                ("2009-09-01", "2014-08-31", "ADQUIRIDO", ""),
                ("2014-09-01", "2020-01-13", "SUSPENSO - ADQUIRIDO", ""),
            ],
        )
        self.assertEqual([q["ordem_quinquenio"] for q in quinquenios], [1, 2, 3, 4])

    def test_suspenso_alcanca_licenca_ainda_dentro_do_limite(self):
        avaliacao = _fechar("1999-08-02", [
            _licenca("2003-02-14", "2003-03-15"),
            _licenca("2004-08-10", "2004-08-19"),
        ])
        self.assertEqual(avaliacao["status"], "SUSPENSO - ADQUIRIDO")
        self.assertEqual(avaliacao["fim"], date(2004, 9, 10))
        self.assertEqual(avaliacao["justificativa"], "")

    def test_folga_de_um_dia_encerra_a_cadeia(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca("2015-01-01", "2015-04-01"),
            _licenca("2015-04-03", "2015-04-10"),
        ])
        self.assertEqual(avaliacao["status"], "INTERROMPIDO")
        self.assertEqual(avaliacao["fim"], date(2015, 4, 1))
        self.assertEqual(avaliacao["justificativa"], "LMA")

    def test_outra_sigla_no_dia_seguinte_encerra(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca("2015-01-01", "2015-04-01"),
            _licenca("2015-04-02", "2015-04-10", "LMB"),
        ])
        self.assertEqual(avaliacao["fim"], date(2015, 4, 1))
        self.assertEqual(avaliacao["justificativa"], "LMA")

    def test_verificar_nao_soma_e_nao_alonga(self):
        so_verificar = _fechar("2014-09-01", [
            _licenca("2015-01-01", "2015-04-01", "VERIFICAR"),
        ])
        self.assertEqual(so_verificar["status"], "ADQUIRIDO")
        self.assertEqual(so_verificar["fim"], date(2019, 8, 31))

        no_dia_seguinte = _fechar("2014-09-01", [
            _licenca("2015-01-01", "2015-04-01"),
            _licenca("2015-04-02", "2015-04-20", "VERIFICAR"),
        ])
        self.assertEqual(no_dia_seguinte["fim"], date(2015, 4, 1))
        self.assertEqual(no_dia_seguinte["justificativa"], "LMA")

    def test_prorrogacao_com_sigla_lma_entra_na_cadeia(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca("2015-01-01", "2015-04-01"),
            _licenca(
                "2015-04-02",
                "2015-04-10",
                "LMA",
                "Prorrogação de Licença para Tratamento de Saúde",
            ),
        ])
        self.assertEqual(avaliacao["status"], "INTERROMPIDO")
        self.assertEqual(avaliacao["fim"], date(2015, 4, 10))
        self.assertEqual(avaliacao["justificativa"], "LMA")

    def test_prorrogacao_com_outra_sigla_usa_o_limite_dela(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca(
                "2015-01-01",
                "2015-03-02",
                "LMB",
                "Prorrogação de Licença por Motivo de Doença em Pessoa da Família com Remuneração",
            ),
        ])
        self.assertEqual(avaliacao["status"], "INTERROMPIDO")
        self.assertEqual(avaliacao["fim"], date(2015, 3, 2))
        self.assertEqual(avaliacao["justificativa"], "LMB")

    def test_dias_anteriores_ao_periodo_ficam_de_fora(self):
        avaliacao = _fechar("2004-09-01", [
            _licenca("2004-01-01", "2004-01-31"),
            _licenca("2004-08-01", "2004-09-30"),
        ])
        self.assertEqual(avaliacao["status"], "SUSPENSO - ADQUIRIDO")
        self.assertEqual(avaliacao["fim"], date(2009, 9, 30))
        self.assertEqual(avaliacao["justificativa"], "")

    def test_periodo_empurrado_ate_o_marco_fica_de_fora(self):
        marco = date(2020, 7, 30)
        inicio = date(2015, 7, 30)
        sem_licenca = mod.listar_quinquenios(inicio, marco, [])
        self.assertEqual([q["fim"] for q in sem_licenca], ["2020-07-29"])

        com_um_dia = mod.listar_quinquenios(
            inicio,
            marco,
            [_licenca("2016-01-01", "2016-01-01")],
        )
        self.assertEqual(com_um_dia, [])

    def test_duas_da_mesma_sigla_no_dia_seguinte_usam_o_termino_mais_tarde(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca("2015-01-01", "2015-04-01"),
            _licenca("2015-04-02", "2015-04-05"),
            _licenca("2015-04-02", "2015-04-10"),
            _licenca("2015-04-06", "2015-04-08"),
            _licenca("2015-04-11", "2015-04-12"),
        ])
        self.assertEqual(avaliacao["fim"], date(2015, 4, 12))
        self.assertEqual(avaliacao["justificativa"], "LMA")

    def test_noventa_dias_suspende(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca("2015-01-01", "2015-03-31"),
        ])
        self.assertEqual(avaliacao["status"], "SUSPENSO - ADQUIRIDO")
        self.assertEqual(avaliacao["fim"], date(2019, 11, 29))
        self.assertEqual(avaliacao["justificativa"], "")

    def test_noventa_e_um_dias_interrompe_no_ultimo_dia(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca("2015-01-01", "2015-04-01"),
        ])
        self.assertEqual(avaliacao["status"], "INTERROMPIDO")
        self.assertEqual(avaliacao["fim"], date(2015, 4, 1))
        self.assertEqual(avaliacao["justificativa"], "LMA")

    def test_estouro_no_comeco_grava_ordem_zero(self):
        quinquenios = mod.listar_quinquenios(
            date(2015, 1, 1),
            date(2020, 7, 30),
            [_licenca("2015-03-01", "2015-06-08")],
        )
        self.assertEqual(
            [
                (q["inicio"], q["fim"], q["status_q"], q["justificativa"], q["ordem_quinquenio"])
                for q in quinquenios
            ],
            [
                ("2015-01-01", "2015-06-08", "INTERROMPIDO", "LMA", 0),
                ("2015-06-09", "2020-06-08", "ADQUIRIDO", "", 1),
            ],
        )

    def test_estouro_no_dia_dos_cinco_anos_entra_na_ordem(self):
        quinquenios = mod.listar_quinquenios(
            date(2010, 7, 1),
            date(2020, 7, 30),
            [_licenca("2015-03-23", "2015-06-30")],
        )
        self.assertEqual(
            [
                (q["inicio"], q["fim"], q["status_q"], q["justificativa"], q["ordem_quinquenio"])
                for q in quinquenios
            ],
            [
                ("2010-07-01", "2015-06-30", "INTERROMPIDO", "LMA", 1),
                ("2015-07-01", "2020-06-30", "ADQUIRIDO", "", 2),
            ],
        )

    def test_pedaco_anterior_so_soma_o_trecho_de_dentro(self):
        avaliacao = _fechar("2020-01-01", [
            _licenca("2019-11-01", "2020-03-20"),
        ])
        self.assertEqual(avaliacao["status"], "SUSPENSO - ADQUIRIDO")
        self.assertEqual(avaliacao["fim"], date(2025, 3, 21))
        self.assertEqual(avaliacao["justificativa"], "")

    def test_dois_estouros_ficam_com_o_inicio_mais_cedo(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca("2015-06-01", "2015-09-08"),
            _licenca("2015-02-01", "2015-04-10", "LMB"),
        ])
        self.assertEqual(avaliacao["status"], "INTERROMPIDO")
        self.assertEqual(avaliacao["fim"], date(2015, 4, 10))
        self.assertEqual(avaliacao["justificativa"], "LMB")

    def test_mesmo_inicio_fica_com_o_termino_mais_cedo(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca("2015-01-01", "2015-04-10"),
            _licenca("2015-01-01", "2015-03-02", "LMB"),
        ])
        self.assertEqual(avaliacao["status"], "INTERROMPIDO")
        self.assertEqual(avaliacao["fim"], date(2015, 3, 2))
        self.assertEqual(avaliacao["justificativa"], "LMB")

    def test_dez_dias_de_lip_interrompem(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca("2015-01-01", "2015-01-10", "LIP"),
            _licenca("2015-03-01", "2015-06-08"),
        ])
        self.assertEqual(avaliacao["status"], "INTERROMPIDO")
        self.assertEqual(avaliacao["fim"], date(2015, 1, 10))
        self.assertEqual(avaliacao["justificativa"], "LIP")

    def test_um_dia_de_disp_cess_e_lac_interrompe(self):
        for sigla in ("DISP", "CESS", "LAC"):
            avaliacao = _fechar("2014-09-01", [
                _licenca("2015-02-01", "2015-02-01", sigla),
            ])
            self.assertEqual(avaliacao["status"], "INTERROMPIDO")
            self.assertEqual(avaliacao["fim"], date(2015, 2, 1))
            self.assertEqual(avaliacao["justificativa"], sigla)

    def test_bloco_da_mesma_sigla_usa_o_ultimo_dia(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca("2015-02-01", "2015-02-01", "DISP"),
            _licenca("2015-02-02", "2015-02-03", "DISP"),
        ])
        self.assertEqual(avaliacao["status"], "INTERROMPIDO")
        self.assertEqual(avaliacao["fim"], date(2015, 2, 3))
        self.assertEqual(avaliacao["justificativa"], "DISP")

    def test_disp_no_dia_seguinte_a_cess_nao_junta(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca("2015-03-02", "2015-03-05", "DISP"),
            _licenca("2015-03-01", "2015-03-01", "CESS"),
        ])
        self.assertEqual(avaliacao["status"], "INTERROMPIDO")
        self.assertEqual(avaliacao["fim"], date(2015, 3, 1))
        self.assertEqual(avaliacao["justificativa"], "CESS")

    def test_cess_sem_termino_para_a_lista(self):
        quinquenios = mod.listar_quinquenios(
            date(2010, 1, 1),
            date(2020, 7, 30),
            [_licenca("2016-03-01", None, "CESS")],
        )
        self.assertEqual(
            [(q["inicio"], q["fim"], q["status_q"], q["justificativa"]) for q in quinquenios],
            [("2010-01-01", "2014-12-31", "ADQUIRIDO", "")],
        )

    def test_lip_sem_termino_nao_para_a_lista(self):
        quinquenios = mod.listar_quinquenios(
            date(2010, 1, 1),
            date(2020, 7, 30),
            [_licenca("2012-01-01", None, "LIP")],
        )
        self.assertEqual(
            [(q["inicio"], q["fim"], q["status_q"]) for q in quinquenios],
            [
                ("2010-01-01", "2014-12-31", "ADQUIRIDO"),
                ("2015-01-01", "2019-12-31", "ADQUIRIDO"),
            ],
        )

    def test_lmb_de_sessenta_suspende_e_sessenta_e_um_interrompe(self):
        sessenta = _fechar("2014-09-01", [_licenca("2015-01-01", "2015-03-01", "LMB")])
        self.assertEqual(sessenta["status"], "SUSPENSO - ADQUIRIDO")
        self.assertEqual(sessenta["justificativa"], "")

        sessenta_e_um = _fechar("2014-09-01", [_licenca("2015-01-01", "2015-03-02", "LMB")])
        self.assertEqual(sessenta_e_um["status"], "INTERROMPIDO")
        self.assertEqual(sessenta_e_um["fim"], date(2015, 3, 2))
        self.assertEqual(sessenta_e_um["justificativa"], "LMB")

    def test_um_dia_de_mand_interrompe(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca("2015-02-01", "2015-02-01", "MAND"),
        ])
        self.assertEqual(avaliacao["status"], "INTERROMPIDO")
        self.assertEqual(avaliacao["fim"], date(2015, 2, 1))
        self.assertEqual(avaliacao["justificativa"], "MAND")

    def test_mand_sem_termino_para_a_lista(self):
        quinquenios = mod.listar_quinquenios(
            date(2010, 1, 1),
            date(2020, 7, 30),
            [_licenca("2016-03-01", None, "MAND")],
        )
        self.assertEqual(
            [(q["inicio"], q["fim"], q["status_q"], q["justificativa"]) for q in quinquenios],
            [("2010-01-01", "2014-12-31", "ADQUIRIDO", "")],
        )

    def test_com_opcao_nao_interrompe(self):
        avaliacao = _fechar("2014-09-01", [
            _licenca(
                "2015-02-01",
                "2015-02-01",
                "MANUAL_GEVAN",
                "Afastamento para Exercício de Mandato Eletivo Com Opção pela Remuneração do Cargo Efetivo",
            ),
        ])
        self.assertEqual(avaliacao["status"], "ADQUIRIDO")
        self.assertEqual(avaliacao["justificativa"], "")

    def test_mand_so_entra_quando_o_id_esta_confirmado(self):
        item = _licenca("2015-02-01", "2015-02-01", "MAND")
        item["id"] = 9
        for flag in (0, 1, None, ""):
            item["sujeito_confirmacao"] = flag
            self.assertFalse(mod.ocorrencia_entra_no_calculo(item, set()))
            self.assertTrue(mod.ocorrencia_entra_no_calculo(item, {9}))

    def test_disp_so_entra_quando_o_id_esta_confirmado(self):
        item = _licenca("2015-02-01", "2015-02-01", "DISP")
        item["id"] = 7
        for flag in (0, 1, None, ""):
            item["sujeito_confirmacao"] = flag
            self.assertFalse(mod.ocorrencia_entra_no_calculo(item, set()))
            self.assertTrue(mod.ocorrencia_entra_no_calculo(item, {7}))

        lip = _licenca("2015-02-01", "2015-02-01", "LIP")
        lip["id"] = 8
        lip["sujeito_confirmacao"] = 0
        self.assertTrue(mod.ocorrencia_entra_no_calculo(lip, set()))


class BuscaUnicaAfastamentosTest(unittest.TestCase):
    def test_recalcular_busca_uma_vez_e_monta_o_caso_fechado(self):
        chamadas = []

        def _post(path, payload, timeout=60):
            chamadas.append((path, dict(payload)))
            if path.endswith("buscar_afastamentos_lp_novo"):
                return {"status": "success", "data": _cinco_licencas()}
            return {"status": "success", "data": []}

        with patch.object(mod, "_post_json", _post):
            payload = mod.montar_payload_calculo_vinculo(
                vinculo_id=1,
                cpf="383.250.981-04",
                cargo="Analista",
                data_inicio=date(1999, 8, 2),
                data_nascimento=date(1970, 1, 1),
                usuario_id=1,
                averbacoes_ids=[],
            )

        buscas = [
            corpo for path, corpo in chamadas
            if path.endswith("buscar_afastamentos_lp_novo")
        ]
        self.assertEqual(len(buscas), 1)
        self.assertNotIn("inicio", buscas[0])
        self.assertNotIn("fim", buscas[0])
        quinquenios = payload["quinquenios"]
        self.assertEqual(
            [(q["inicio"], q["fim"], q["status_q"], q["justificativa"]) for q in quinquenios],
            [
                ("1999-08-02", "2004-08-31", "SUSPENSO - ADQUIRIDO", ""),
                ("2004-09-01", "2009-08-31", "ADQUIRIDO", ""),
                ("2009-09-01", "2014-08-31", "ADQUIRIDO", ""),
                ("2014-09-01", "2020-01-13", "SUSPENSO - ADQUIRIDO", ""),
            ],
        )


if __name__ == "__main__":
    unittest.main()
