"""O parágrafo de premissas segue o status dos quinquênios não usufruídos."""

import unittest

from app.services.sistema_de_licenca_premio.teor_despacho_suplic import (
    trecho_afastamentos_quinquenios,
)


class TrechoAfastamentosQuinqueniosTest(unittest.TestCase):
    def test_so_suspensao_mesmo_com_adquirido(self):
        texto = trecho_afastamentos_quinquenios([
            {"status_q": "ADQUIRIDO", "usufruida": False},
            {"status_q": "SUSPENSO - ADQUIRIDO", "usufruida": False},
        ])
        self.assertIn("mera suspensão da contagem", texto)
        self.assertNotIn("interrupção da contagem", texto)

    def test_so_interrupcao(self):
        texto = trecho_afastamentos_quinquenios([
            {"status_q": "INTERROMPIDO", "usufruida": False},
            {"status_q": "ADQUIRIDO", "usufruida": False},
        ])
        self.assertIn("operando interrupção da contagem", texto)

    def test_suspensao_e_interrupcao(self):
        texto = trecho_afastamentos_quinquenios([
            {"status_q": "SUSPENSO - ADQUIRIDO", "usufruida": False},
            {"status_q": "INTERROMPIDO", "usufruida": False},
        ])
        self.assertIn("operando suspensão e interrupção da contagem", texto)

    def test_todos_adquiridos(self):
        texto = trecho_afastamentos_quinquenios([
            {"status_q": "ADQUIRIDO", "usufruida": False},
            {"status_q": "ADQUIRIDO", "usufruida": False},
        ])
        self.assertIn("não houve afastamentos", texto)

    def test_usufruido_nao_entra(self):
        texto = trecho_afastamentos_quinquenios([
            {"status_q": "INTERROMPIDO", "usufruida": True},
            {"status_q": "SUSPENSO - ADQUIRIDO", "usufruida": True},
            {"status_q": "ADQUIRIDO", "usufruida": False},
        ])
        self.assertIn("não houve afastamentos", texto)


if __name__ == "__main__":
    unittest.main()
