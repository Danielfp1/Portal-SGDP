"""Catálogo do DOE e preenchimento do número na minuta de aposentadoria."""

import unittest
from unittest.mock import patch

import requests

from app.services.sistema_de_licenca_premio.despacho_suplic import (
    _dia_seguinte_br,
    _preencher_doe_perda_objeto,
)
from app.services.sistema_de_licenca_premio.edicao_doe_goias import (
    consultar_data_portaria_doe,
    consultar_numero_edicao_doe,
    data_portaria_nos_trechos,
    formatar_numero_edicao_doe,
    numero_edicao_na_resposta,
    numero_portaria,
)

_RESPOSTA_UM_CADERNO = {
    "erro": False,
    "itens": [
        {"id": 7379, "suplemento": 1, "numero": 24873},
    ],
}

_RESPOSTA_MESMO_NUMERO = {
    "erro": False,
    "itens": [
        {"id": 7481, "suplemento": 0, "numero": 24924},
        {"id": 7482, "suplemento": 1, "numero": 24924},
        {"id": 7484, "suplemento": 1, "numero": 24924},
    ],
}


class NumeroEdicaoDoeTest(unittest.TestCase):
    def test_formata_com_ponto_de_milhar(self):
        self.assertEqual(formatar_numero_edicao_doe(24873), "24.873")
        self.assertEqual(formatar_numero_edicao_doe(999), "999")

    def test_um_caderno_devolve_o_numero(self):
        self.assertEqual(numero_edicao_na_resposta(_RESPOSTA_UM_CADERNO), "24.873")

    def test_suplementos_do_mesmo_dia_repetem_o_numero(self):
        self.assertEqual(numero_edicao_na_resposta(_RESPOSTA_MESMO_NUMERO), "24.924")

    def test_numeros_diferentes_nao_escolhem(self):
        payload = {
            "erro": False,
            "itens": [
                {"numero": 24924},
                {"numero": 24925},
            ],
        }
        self.assertEqual(numero_edicao_na_resposta(payload), "")

    def test_sem_edicao_ou_erro_fica_vazio(self):
        self.assertEqual(numero_edicao_na_resposta({"erro": False, "itens": []}), "")
        self.assertEqual(numero_edicao_na_resposta({"erro": True, "itens": []}), "")
        self.assertEqual(numero_edicao_na_resposta({"erro": False, "itens": [{"numero": None}]}), "")

    def test_data_invalida_nao_consulta(self):
        def _falha(_url: str) -> dict:
            raise AssertionError("não deveria consultar")

        self.assertEqual(consultar_numero_edicao_doe("", buscar=_falha), "")
        self.assertEqual(consultar_numero_edicao_doe("26/09/2026", buscar=_falha), "")
        self.assertEqual(consultar_numero_edicao_doe("2026-02-31", buscar=_falha), "")

    def test_consulta_usa_a_data_na_url(self):
        vistas: list[str] = []

        def _buscar(url: str) -> dict:
            vistas.append(url)
            return _RESPOSTA_UM_CADERNO

        numero = consultar_numero_edicao_doe("2026-09-26", buscar=_buscar)
        self.assertEqual(numero, "24.873")
        self.assertEqual(len(vistas), 1)
        self.assertIn("/2026-09-26.json", vistas[0])

    def test_falha_de_rede_volta_vazio(self):
        def _buscar(_url: str) -> dict:
            raise requests.ConnectionError("sem rede")

        with self.assertLogs(
            "app.services.sistema_de_licenca_premio.edicao_doe_goias",
            level="WARNING",
        ):
            self.assertEqual(
                consultar_numero_edicao_doe("2026-09-26", buscar=_buscar),
                "",
            )


class PreencherDoePerdaObjetoTest(unittest.TestCase):
    def test_catalogo_preenche_numero_e_data_em_azul(self):
        with patch(
            "app.services.sistema_de_licenca_premio.despacho_suplic.consultar_numero_edicao_doe",
            return_value="24.873",
        ) as consulta:
            valores: dict[str, str] = {}
            _preencher_doe_perda_objeto(
                valores,
                {"data_publicacao_aposentadoria": "2026-09-26"},
            )
        consulta.assert_called_once_with("2026-09-26")
        self.assertIn("lp-revisao-sistema", valores["doe_numero"])
        self.assertIn("24.873", valores["doe_numero"])
        self.assertIn("26/09/2026", valores["doe_data"])
        self.assertIn("27/09/2026", valores["data_inatividade"])
        self.assertIn("lp-revisao-sistema", valores["data_inatividade"])
        self.assertNotIn("lp-revisao-pendente", valores["doe_numero"])

    def test_sem_edicao_deixa_os_dois_em_colchete(self):
        with patch(
            "app.services.sistema_de_licenca_premio.despacho_suplic.consultar_numero_edicao_doe",
            return_value="",
        ):
            valores: dict[str, str] = {}
            _preencher_doe_perda_objeto(
                valores,
                {"data_publicacao_aposentadoria": "2026-09-26"},
            )
        self.assertIn("[número do DOE]", valores["doe_numero"])
        self.assertIn("[data do DOE]", valores["doe_data"])
        self.assertIn("[data da inatividade]", valores["data_inatividade"])
        self.assertIn("lp-revisao-pendente", valores["doe_numero"])

    def test_sem_data_nao_consulta(self):
        with patch(
            "app.services.sistema_de_licenca_premio.despacho_suplic.consultar_numero_edicao_doe",
        ) as consulta:
            valores: dict[str, str] = {}
            _preencher_doe_perda_objeto(valores, {})
        consulta.assert_not_called()
        self.assertIn("[número do DOE]", valores["doe_numero"])
        self.assertIn("[data do DOE]", valores["doe_data"])
        self.assertIn("[data da inatividade]", valores["data_inatividade"])
        self.assertEqual(_dia_seguinte_br("31/12/2026"), "01/01/2027")


_TRECHO_3491 = (
    "PORTARIA Nº 3478, DE 07 DE DEZEMBRO DE 2026 "
    "ESTADO DE GOIÁS GOIÁS PREVIDÊNCIA - <strong>GOIASPREV</strong> "
    "PORTARIA Nº 3491, DE 08 DE DEZEMBRO DE 2026 "
    "Processo nº 202400001111111"
)
_TRECHO_OUTRA_DATA = (
    "PORTARIA Nº 3491, DE 09 DE DEZEMBRO DE 2026 Processo nº 202400002222222"
)


class DataPortariaDoeTest(unittest.TestCase):
    def test_numero_ignora_o_sufixo(self):
        self.assertEqual(numero_portaria("3491/2026-GOIASPREV"), "3491")
        self.assertEqual(numero_portaria(""), "")

    def test_frase_do_numero_ignora_a_vizinha(self):
        data = data_portaria_nos_trechos("3491", "", [_TRECHO_3491])
        self.assertEqual(data, "08/12/2026")

    def test_processo_escolhe_quando_ha_duas_datas(self):
        data = data_portaria_nos_trechos(
            "3491",
            "202400001111111",
            [_TRECHO_3491, _TRECHO_OUTRA_DATA],
        )
        self.assertEqual(data, "08/12/2026")

    def test_duas_datas_sem_processo_nao_escolhem(self):
        data = data_portaria_nos_trechos(
            "3491",
            "",
            [_TRECHO_3491, _TRECHO_OUTRA_DATA],
        )
        self.assertEqual(data, "")

    def test_busca_monta_a_url_do_dia_e_do_numero(self):
        vistas: list[str] = []

        def _buscar(url: str) -> dict:
            vistas.append(url)
            return {
                "hits": {
                    "hits": [{"highlight": {"conteudo": [_TRECHO_3491]}}],
                },
            }

        data = consultar_data_portaria_doe(
            "2026-12-11",
            "3491",
            "202400001111111",
            buscar=_buscar,
        )
        self.assertEqual(data, "08/12/2026")
        self.assertIn("/di:2026-12-11/df:2026-12-11/", vistas[0])
        self.assertIn("3491", vistas[0])

    def test_data_invalida_nao_busca(self):
        def _falha(_url: str) -> dict:
            raise AssertionError("não deveria buscar")

        self.assertEqual(
            consultar_data_portaria_doe("11/12/2026", "3491", buscar=_falha),
            "",
        )

    def test_preenche_a_portaria_mesmo_sem_edicao(self):
        with patch(
            "app.services.sistema_de_licenca_premio.despacho_suplic.consultar_numero_edicao_doe",
            return_value="",
        ), patch(
            "app.services.sistema_de_licenca_premio.despacho_suplic.consultar_data_portaria_doe",
            return_value="08/12/2026",
        ) as busca:
            valores: dict[str, str] = {}
            _preencher_doe_perda_objeto(
                valores,
                {
                    "data_publicacao_aposentadoria": "2026-12-11",
                    "portaria": "3491/2026-GOIASPREV",
                    "processo_aposentadoria": "202400001111111",
                },
            )
        busca.assert_called_once_with(
            "2026-12-11",
            "3491/2026-GOIASPREV",
            "202400001111111",
        )
        self.assertIn("08/12/2026", valores["data_portaria"])
        self.assertIn("lp-revisao-sistema", valores["data_portaria"])
        self.assertIn("[data da inatividade]", valores["data_inatividade"])
        self.assertIn("[número do DOE]", valores["doe_numero"])
