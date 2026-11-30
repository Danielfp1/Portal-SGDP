"""A primeira fatia do gozo fecha o quinquênio já aberto."""

import unittest

from app.services.sistema_de_licenca_premio.teor_despacho_suplic import (
    duracoes_periodos_gozo,
    html_lista_periodos_fruicao,
)


QUINQUENIOS_DOIS_MESES = [
    {"ordem": 1, "usufruida": True, "status_q": "ADQUIRIDO", "meses_usufruidos": 3},
    {"ordem": 2, "usufruida": False, "status_q": "ADQUIRIDO", "meses_usufruidos": 2},
    {"ordem": 3, "usufruida": False, "status_q": "ADQUIRIDO", "meses_usufruidos": 0},
]


class DuracoesPeriodosGozoTest(unittest.TestCase):
    def test_fecha_o_quinquenio_com_dois_meses_antes_dos_blocos(self):
        self.assertEqual(
            duracoes_periodos_gozo(7, QUINQUENIOS_DOIS_MESES),
            [1, 3, 3],
        )

    def test_um_mes_usufruido_abre_com_dois(self):
        quinquenios = [
            {"ordem": 1, "usufruida": False, "status_q": "ADQUIRIDO", "meses_usufruidos": 1},
        ]
        self.assertEqual(duracoes_periodos_gozo(8, quinquenios), [2, 3, 3])

    def test_concessao_menor_que_o_que_falta_vira_um_periodo(self):
        quinquenios = [
            {"ordem": 1, "usufruida": False, "status_q": "ADQUIRIDO", "meses_usufruidos": 1},
        ]
        self.assertEqual(duracoes_periodos_gozo(1, quinquenios), [1])

    def test_sem_quinquenio_pela_metade_o_resto_fica_no_fim(self):
        self.assertEqual(duracoes_periodos_gozo(7, None), [3, 3, 1])
        self.assertEqual(duracoes_periodos_gozo(4, []), [3, 1])

    def test_so_o_mais_antigo_abre_a_lista(self):
        quinquenios = [
            {"ordem": 2, "usufruida": False, "status_q": "ADQUIRIDO", "meses_usufruidos": 1},
            {"ordem": 1, "usufruida": False, "status_q": "ADQUIRIDO", "meses_usufruidos": 2},
        ]
        self.assertEqual(duracoes_periodos_gozo(7, quinquenios), [1, 3, 3])

    def test_interrompido_nao_abre_a_lista(self):
        quinquenios = [
            {
                "ordem": 1,
                "usufruida": False,
                "status_q": "INTERROMPIDO",
                "meses_usufruidos": 2,
            },
            {"ordem": 2, "usufruida": False, "status_q": "ADQUIRIDO", "meses_usufruidos": 1},
        ]
        self.assertEqual(duracoes_periodos_gozo(5, quinquenios), [2, 3])

    def test_aceita_ordem_quinquenio_do_cadastro(self):
        quinquenios = [
            {
                "ordem_quinquenio": 4,
                "usufruida": False,
                "status_q": "ADQUIRIDO",
                "meses_usufruidos": 2,
            },
        ]
        self.assertEqual(duracoes_periodos_gozo(7, quinquenios), [1, 3, 3])

    def test_lista_do_concessorio_coloca_o_mes_primeiro(self):
        html = html_lista_periodos_fruicao("05/01/2027", 7, QUINQUENIOS_DOIS_MESES)
        self.assertLess(html.find("05/01/2027"), html.find("05/02/2027"))
        self.assertLess(html.find("05/02/2027"), html.find("06/02/2027"))
        self.assertLess(html.find("06/05/2027"), html.find("07/05/2027"))
        self.assertIn("07/08/2027", html)
        self.assertNotIn("05/04/2027", html)


if __name__ == "__main__":
    unittest.main()
