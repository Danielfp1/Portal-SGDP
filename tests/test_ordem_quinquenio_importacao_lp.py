"""A importação do Access repete a ordem quando o período anterior foi interrompido."""

import importlib.util
import unittest
from datetime import datetime
from pathlib import Path


def _carregar_script():
    caminho = (
        Path(__file__).resolve().parents[1]
        / "app"
        / "scripts"
        / "licença_premio"
        / "ordem_quinquenio_importacao.py"
    )
    spec = importlib.util.spec_from_file_location("ordem_quinquenio_importacao", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


_SCRIPT = _carregar_script()


def _linha(inicio, fim, status, gozado=False):
    return {
        "DATA_INICIO_QUINQUENIO": datetime.fromisoformat(inicio),
        "DATA_FIM_QUINQUENIO": datetime.fromisoformat(fim),
        "STATUS": status,
        "OBS": "",
        "GOZADO": gozado,
    }


class OrdemQuinquenioImportacaoTest(unittest.TestCase):
    def test_interrompido_repete_na_linha_seguinte(self):
        linhas = [
            _linha("1994-12-02", "1999-12-01", "ADQUIRIDO"),
            _linha("1999-12-02", "2003-01-26", "INTERROMPIDO"),
            _linha("2003-01-27", "2008-01-26", "ADQUIRIDO"),
            _linha("2008-01-27", "2013-02-25", "SUSPENSO - ADQUIRIDO"),
            _linha("2013-02-26", "2018-04-13", "SUSPENSO - ADQUIRIDO"),
        ]

        ordens = [
            item["ordem_quinquenio"]
            for item in _SCRIPT.montar_quinquenios_importados(10, linhas)
        ]

        self.assertEqual(ordens, [1, 2, 2, 3, 4])

    def test_interrupcoes_seguidas_compartilham_o_numero(self):
        linhas = [
            _linha("1994-12-02", "1999-12-01", "ADQUIRIDO"),
            _linha("1999-12-02", "2001-01-01", "INTERROMPIDO"),
            _linha("2001-01-02", "2003-01-26", " INTERROMPIDO "),
            _linha("2003-01-27", "2008-01-26", "ADQUIRIDO"),
            _linha("2008-01-27", "2013-02-25", "SUSPENSO - ADQUIRIDO"),
        ]

        ordens = [
            item["ordem_quinquenio"]
            for item in _SCRIPT.montar_quinquenios_importados(10, linhas)
        ]

        self.assertEqual(ordens, [1, 2, 2, 2, 3])

    def test_outro_status_sobe_o_numero(self):
        self.assertFalse(_SCRIPT.status_interrompido(None))
        self.assertFalse(_SCRIPT.status_interrompido("SUSPENSO - ADQUIRIDO"))
        self.assertFalse(_SCRIPT.status_interrompido("ADQUIRIDO"))
        self.assertTrue(_SCRIPT.status_interrompido(" INTERROMPIDO "))


if __name__ == "__main__":
    unittest.main()
