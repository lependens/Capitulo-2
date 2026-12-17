"""Estudio 07.1: regla de lectura (signos, equivalencia, solidez) y filas de entrenamiento locales."""
import importlib.util
import json
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:
    import numpy as np
    import pandas as pd
    HAVE_NP = True
except ImportError:
    HAVE_NP = False


@unittest.skipUnless(HAVE_NP, "numpy/pandas no instalados")
class Estudio071(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location(
            "run071", ROOT / "studies" / "07_1_local_sin_altitud" / "run.py")
        self.M = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.M)

    @staticmethod
    def c(ic95, hier, eq=False):
        return {"ic95": ic95, "jerarquico": {"ic95": hier}, "tost_equivalente": eq}

    def test_lectura_q1(self):
        f = self.M.read_q1                                    # delta = transferido - local
        self.assertEqual(f(self.c([0.1, 0.4], [0.05, 0.5], True)), "equivalentes")
        self.assertEqual(f(self.c([1.5, 2.0], [1.0, 2.5])), "gana el local")
        self.assertEqual(f(self.c([-2.0, -1.5], [-2.5, -1.0])), "gana el transferido")
        self.assertEqual(f(self.c([-2.0, -1.5], [-2.5, 0.1])), "sin diferencia concluyente")

    def test_lectura_q2(self):
        self.assertEqual(self.M.read_q2(self.c([-1, -0.2], [-1, 0.1])), "no se cumple")
        self.assertNotEqual(self.M.read_q2(self.c([-1, -0.2], [-1, -0.1])), "no se cumple")

    def test_entrenamiento_local(self):
        df = pd.DataFrame({"station_code": ["A", "A", "B", "B", "C"],
                           "date": ["2016-12-31", "2017-01-01", "2016-01-01", "2019-12-31", "2018-01-01"]})

        def train_rows(model, train):
            self.assertEqual(model, "HGB_S0_SIN_ALT")
            t = df[df.station_code.isin(train)]
            return t, np.ones((len(t), 2))
        r = types.SimpleNamespace(train_rows=train_rows)
        tr, X = self.M.train_local(r, ["A", "B", "C"], "C", self.M.ARMS["MSTAR_L"])
        self.assertEqual(list(tr.date), ["2017-01-01", "2019-12-31"])
        self.assertEqual(len(X), 2)
        self.assertEqual(len(self.M.train_local(r, ["A", "B", "C"], "C", self.M.ARMS["MSTAR_L_2004"])[0]), 4)

    def test_entradas_de_m_estrella_sin_altitud(self):
        ficha = json.loads((ROOT / "studies/06_1_limpieza_hgb/modelo/ficha.json").read_text(encoding="utf-8"))
        self.assertNotIn("altitude_m", ficha["entradas"])


if __name__ == "__main__":
    unittest.main()
