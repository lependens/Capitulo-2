"""Tests del estudio 09 (viento SiAR frente a AEMET y entorno regado).

Cubren: criterios congelados; conversion FAO-56 ec. 47 (10 m = 0,748 del repo); cociente diario solo con viento
AEMET > 0; Sen y Mann-Kendall en una serie a mano; mediana de pares y bootstrap estratificado (cada par conserva sus
anios); regla de interpretacion en los 4 casos; islas y tramos de distancia de A4.
"""
import importlib.util
import json
import math
import sys
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "scipy"))
ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies/09_viento_entorno_baleares"


def _load(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class ThresholdsTest(unittest.TestCase):
    def test_frozen(self):
        thr = json.loads((ROOT / "config/thresholds_v9.json").read_text(encoding="utf-8"))
        self.assertEqual(thr["status"], "CONGELADO")
        for k in ("A1_cocientes", "A2_tendencias", "A3_entorno", "A4_cobertura"):
            self.assertIn(k, thr["analyses"])
        self.assertIn("H9_1_siar_abrigada", thr["hypotheses"])
        self.assertIn("H9_2_om_excesivo", thr["hypotheses"])


@unittest.skipUnless(HAVE, "requiere numpy, pandas y scipy")
class Study09Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        import pandas as pd
        cls.np, cls.pd = np, pd
        cls.r = _load("estudio09_run", STUDY / "run.py")

    def test_fao47(self):
        self.assertAlmostEqual(self.r.u2_from(1.0, 10), 0.748, places=3)
        self.assertAlmostEqual(self.r.u2_from(1.0, 10), self.r.WIND_10M_TO_2M)
        self.assertAlmostEqual(self.r.u2_from(2.0, 6), 2 * 4.87 / math.log(67.8 * 6 - 5.42))
        self.assertAlmostEqual(self.r.u2_from(1.0, 2), 1.0, places=2)

    def test_num(self):
        self.assertEqual(self.r.num("1,4"), 1.4)
        self.assertTrue(math.isnan(self.r.num("")))
        self.assertTrue(math.isnan(self.r.num("Varias")))

    def test_sen_mk(self):
        y = list(range(2004, 2016))
        v = [1.0 + 0.02 * (t - 2004) for t in y]
        r = self.r.sen_mk(y, v)
        self.assertAlmostEqual(r["sen"], 0.02)
        self.assertAlmostEqual(r["mk_tau"], 1.0)
        self.assertLess(r["mk_p"], 0.001)
        self.assertAlmostEqual(r["pct_anio"], 100 * 0.02 / self.np.median(v))
        self.assertTrue(math.isnan(self.r.sen_mk([1, 2, 3], [1, 2, 3])["sen"]))

    def test_daily_ratio_and_pooled(self):
        pd, np = self.pd, self.np
        dates = [f"{y}-01-{d:02d}" for y in (2020, 2021, 2022) for d in (1, 2)]
        siar = pd.DataFrame({"station_code": ["IB01"] * 6 + ["IB02"] * 6, "date": dates * 2,
                             "u2_siar": [1.0] * 6 + [2.0] * 6})
        a = pd.DataFrame({"indicativo": ["X"] * 6 + ["Y"] * 6, "date": dates * 2,
                          "u2_aemet": [2.0, 2.0, 2.0, 2.0, 2.0, 0.0] + [2.0] * 6})
        om = pd.DataFrame({"station_code": ["IB01"] * 6 + ["IB02"] * 6, "date": dates * 2, "u2_om": [3.0] * 12})
        pairs = pd.DataFrame({"siar": ["IB01", "IB02"], "aemet": ["X", "Y"], "km": [1.0, 2.0],
                              "tipo": ["principal", "principal"]})
        d = self.r.daily_pairs(pairs, siar, om, a)
        self.assertEqual(int(d.r_siar.isna().sum()), 1)              # AEMET = 0 -> sin cociente
        p = self.r.pooled(d, "r_siar")
        self.assertAlmostEqual(p["mediana_de_pares"], 0.75)            # mediana de 0,5 y 1,0
        self.assertEqual(p["n_pares"], 2)
        # cada par es constante: el bootstrap estratificado no puede moverse
        self.assertAlmostEqual(p["ic95_lo"], 0.75)
        self.assertAlmostEqual(p["ic95_hi"], 0.75)
        self.assertAlmostEqual(self.r.pooled(d, "r_om")["mediana_de_pares"], 1.5)

    def test_rule(self):
        lo = {"mediana_de_pares": 0.6, "ic95_lo": 0.5, "ic95_hi": 0.7}
        hi = {"mediana_de_pares": 1.6, "ic95_lo": 1.3, "ic95_hi": 1.9}
        mid = {"mediana_de_pares": 1.0, "ic95_lo": 0.8, "ic95_hi": 1.2}
        self.assertEqual(self.r.decide(lo, mid)[2], 1)
        self.assertEqual(self.r.decide(mid, hi)[2], 2)
        self.assertEqual(self.r.decide(lo, hi)[2], 3)
        self.assertEqual(self.r.decide(mid, mid)[2], 4)
        # 0,84 pero IC que toca 1 -> no
        self.assertFalse(self.r.decide({"mediana_de_pares": 0.84, "ic95_lo": 0.6, "ic95_hi": 1.0}, mid)[0])

    def test_reparto(self):
        pd = self.pd
        t1 = pd.DataFrame({"cociente": ["r_siar", "r_om"], "par": ["IB01-X"] * 2, "tipo": ["principal"] * 2,
                           "estacion_anio": ["anual"] * 2, "mediana": [0.5, 2.0]})
        r = self.r.reparto(t1, {"mediana_de_pares": 0.5}, {"mediana_de_pares": 2.0})
        self.assertAlmostEqual(r.om_sobre_siar.iloc[0], 4.0)
        self.assertAlmostEqual(r.parte_open_meteo_pct.iloc[0], 50.0)
        self.assertAlmostEqual(r.parte_siar_pct.iloc[1], 50.0)

    def test_islands(self):
        isl = self.r.island([1.44, 1.40, 4.10, 2.73, 2.95], [39.01, 38.73, 40.00, 39.56, 39.15])
        self.assertEqual(list(isl), ["Ibiza y Formentera", "Ibiza y Formentera", "Menorca", "Mallorca", "Mallorca"])


@unittest.skipUnless(HAVE and importlib.util.find_spec("shapely"), "requiere shapely (se ejecuta en el workflow estudio09)")
class SigpacEsriTest(unittest.TestCase):
    def test_rings(self):
        sg = _load("estudio09_sigpac", STUDY / "sigpac.py")
        ext = [[0, 0], [0, 10], [10, 10], [10, 0], [0, 0]]          # horario: exterior en ESRI
        hole = [[2, 2], [4, 2], [4, 4], [2, 4], [2, 2]]             # antihorario: hueco
        far = [[20, 0], [20, 5], [25, 5], [25, 0], [20, 0]]
        self.assertAlmostEqual(sg.esri_polygon([ext, hole]).area, 96.0)
        m = sg.esri_polygon([ext, hole, far])
        self.assertEqual(m.geom_type, "MultiPolygon")
        self.assertAlmostEqual(m.area, 121.0)
        self.assertAlmostEqual(sg.esri_polygon([[p + [7.5] for p in ext]]).area, 100.0)   # con Z


if __name__ == "__main__":
    unittest.main()
