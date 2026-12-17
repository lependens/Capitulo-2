"""Estudio 06.1: detectores de la fase 1 con datos sinteticos."""
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn"))


def _load(name, rel):
    sys.modules.pop(name, None)
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def synthetic_dev(n_st=20, seed=1):
    import numpy as np
    import pandas as pd
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2004-01-01", "2019-12-31")
    rows = []
    for i in range(n_st):
        code = "J01" if i == 0 else ("BAD1" if i == 1 else f"S{i:02d}")
        base = 3.5 + 2.5 * np.sin(2 * np.pi * (dates.dayofyear.to_numpy() - 100) / 365.25)
        idw = base + 0.2 * rng.normal(size=len(dates))
        pm = base + 0.3 * rng.normal(size=len(dates)) + 0.02 * rng.normal()
        om = pm + 0.4 + 0.05 * rng.normal() + 0.3 * rng.normal(size=len(dates))
        et = pm + 0.01 * rng.normal(size=len(dates)) * (1 + rng.random())
        if code == "BAD1":      # sesgo frente a la red y a la rejilla y valores extremos: Q1, Q2 y Q4
            pm = pm + 1.5
            pm[:30] = 14.0
            et = pm
        if code == "J01":       # solo deriva: la regla no la marca, sale en todo caso
            pm = pm * (1 + 0.04 * (dates.year.to_numpy() - 2011.5))
            et = pm
        rows.append(pd.DataFrame({"station_code": code, "date": dates.strftime("%Y-%m-%d"),
                                  "year": dates.year, "pm": pm, "idw": idw, "om": om, "etpmon": et}))
    return pd.concat(rows, ignore_index=True)


@unittest.skipUnless(HAVE, "requiere numpy, pandas y scikit-learn")
class Limpieza061Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.L = _load("estudio06_1_limpieza", "studies/06_1_limpieza_hgb/limpieza.py")

    def test_robust_z(self):
        import numpy as np
        z = self.L.robust_z([1, 2, 3, 4, 100])
        self.assertAlmostEqual(z.iloc[2], 0.0)
        self.assertGreater(z.iloc[4], 4)
        self.assertTrue(np.isnan(self.L.robust_z([1, 1, 1]).iloc[0]))

    def test_detectores_y_regla(self):
        t = self.L.detectors(synthetic_dev()).set_index("station_code")
        self.assertTrue(t.loc["BAD1", ["Q1", "Q2", "Q4"]].all())
        self.assertTrue(t.loc["BAD1", "marcada_por_regla"] and t.loc["BAD1", "excluida"])
        self.assertTrue(t.loc["J01", "Q5"])
        self.assertFalse(t.loc["J01", "marcada_por_regla"])
        self.assertTrue(t.loc["J01", "excluida"])
        self.assertIn("J01 en todo caso", t.loc["J01", "motivo"])
        self.assertFalse(t.drop(["BAD1", "J01"]).excluida.any())

    def test_q5_pocos_anios(self):
        import numpy as np
        d = synthetic_dev(n_st=3)
        d = d[d.year >= 2012]
        slope, ny = self.L.q5_slope(d[d.station_code == "S02"])
        self.assertTrue(np.isnan(slope))
        self.assertEqual(ny, 8)


@unittest.skipUnless(HAVE, "requiere numpy, pandas y scikit-learn")
class Run061Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = _load("estudio06_1_run", "studies/06_1_limpieza_hgb/run061.py")

    def test_ventana_solo_pasado_y_huecos(self):
        import numpy as np
        import pandas as pd
        dates = pd.date_range("2019-01-01", "2019-01-10").strftime("%Y-%m-%d").tolist()
        om = pd.DataFrame({"station_code": "A", "date": dates})
        for v in self.R.WIN_VARS:
            om[v] = np.arange(10, dtype=float)
        om = om.drop(index=5)                       # hueco el dia 6
        w = self.R.windows(om).set_index("date")
        self.assertEqual(len(w), 10)                # calendario completo
        self.assertTrue(np.isnan(w.loc[dates[1], "et0_om_mm_m3"]))
        self.assertAlmostEqual(w.loc[dates[4], "et0_om_mm_m3"], 3.0)      # (2 + 3 + 4) / 3, sin el dia 5
        self.assertTrue(np.isnan(w.loc[dates[6], "et0_om_mm_m3"]))       # la ventana toca el hueco
        self.assertAlmostEqual(w.loc[dates[8], "et0_om_mm_m3"], 7.0)
        self.assertTrue(np.isnan(w.loc[dates[9], "tmax_c_m7"]))

    def test_desempate(self):
        sc = {"A": 9.0, "B": 9.15, "C": 9.3}
        nc = {"A": 20, "B": 12, "C": 5}
        self.assertEqual(self.R.choose(sc, nc), "B")
        self.assertEqual(self.R.choose({"A": 9.0, "B": 9.0}, {"A": 12, "B": 12}), "A")

    def test_candidatos(self):
        c = self.R.CANDIDATES
        self.assertEqual(len(self.R.SELECTION), 7)
        self.assertNotIn("B8_VENTANA_2017", self.R.SELECTION)
        self.assertEqual(c["B8_VENTANA_2017"], c["B3_VENTANA"])
        self.assertEqual(self.R.TRAIN_START["B8_VENTANA_2017"], "2017-01-01")
        self.assertNotIn("altitude_m", c["B1_SIN_ALT"] + c["B2_TERRENO_REL"] + c["B4_TERRENO_VENTANA"])
        self.assertIn("altitude_m", c["B0_S0_LIMPIO"])
        self.assertEqual(c["B5_TV_2017"], c["B4_TERRENO_VENTANA"])
        self.assertEqual(c["B6_SIN_ALT_2017"], c["B1_SIN_ALT"])


def weekly_frame(n_st=12, seed=3):
    import numpy as np
    import pandas as pd
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-06", "2022-12-25").strftime("%Y-%m-%d")
    out = []
    for i in range(n_st):
        pm = 3 + rng.random(len(dates))
        out.append(pd.DataFrame({"station_code": f"S{i:02d}", "date": dates, "pm": pm,
                                 "a": pm + 0.2 * rng.normal(size=len(dates)),
                                 "b": pm + 0.4 * rng.normal(size=len(dates))}))
    return pd.concat(out, ignore_index=True)


@unittest.skipUnless(HAVE, "requiere numpy, pandas y scikit-learn")
class Informe061Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.I = _load("estudio06_1_informe", "studies/06_1_limpieza_hgb/informe.py")

    def test_ic_igual_que_el_06(self):
        d = weekly_frame()
        mine = self.I.weekly_ci(d, "a", "b")
        ref = self.I.r06.weekly_mae_delta_ci(d, "a", "b")
        self.assertAlmostEqual(mine["delta_pts"], ref["delta_pts"])
        self.assertEqual(mine["ic95_pts"], ref["ic95_pts"])
        self.assertLess(mine["ic90_pts"][1] - mine["ic90_pts"][0], mine["ic95_pts"][1] - mine["ic95_pts"][0])

    def test_jerarquico_y_veredictos(self):
        d = weekly_frame()
        c = self.I.full_compare(d, "a", "b")
        self.assertAlmostEqual(c["jerarquico_semanal"]["delta_pts"], c["semanal"]["delta_pts"])
        v = self.I.verdict_better(c)
        self.assertTrue(v["cumple"] and v["jerarquico"] and v["solido"])
        e = self.I.verdict_equiv(c)
        self.assertTrue(e["cumple"] and e["mejor"])
        c2 = self.I.full_compare(d, "b", "a")
        self.assertFalse(self.I.verdict_better(c2)["cumple"])


@unittest.skipUnless(HAVE, "requiere numpy, pandas y scikit-learn")
class Baleares061Test(unittest.TestCase):
    def test_jerarquico_signo_y_punto(self):
        import numpy as np
        import pandas as pd
        B = _load("estudio06_1_baleares", "studies/06_1_limpieza_hgb/baleares.py")
        rng = np.random.default_rng(0)
        n = 9 * 6 * 20
        u = pd.DataFrame({"station_code": np.repeat([f"S{i}" for i in range(9)], 120),
                          "blk": np.tile(np.repeat(range(6), 20), 9), "pm": 20 + rng.random(n)})
        u["fa"], u["fb"] = rng.random(n), rng.random(n) + 0.5
        d0, lo, hi = B.hier(u, "mae")
        self.assertAlmostEqual(d0, 100 * (u.fa.sum() - u.fb.sum()) / u.pm.sum())
        self.assertTrue(lo < d0 < hi < 0)
        r0, rlo, rhi = B.hier(u, "rmse")
        self.assertAlmostEqual(r0, np.sqrt(u.fa.mean()) - np.sqrt(u.fb.mean()))
        self.assertTrue(rhi < 0)


if __name__ == "__main__":
    unittest.main()
