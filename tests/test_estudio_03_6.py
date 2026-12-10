"""Tests del estudio 03.6 (semana operativa con la latencia de SIAR). Solo O1 sintetico: no leen capturas reales.

(1) Disponibilidad: los dias fuera de ventana no cuentan; regla del 90 %. (2) Retraso: lunes k = 7, domingo k = 1.
(3) IDW con estaciones que faltan; sin ninguna, HGB-S0. (4) Monte Carlo: un dia sorteado sirve para todas las horas.
(5) Con datos reales del repo y O1 sintetico: todo publicado -> MEDIA_OPER = MEDIA_IDEAL y se reproducen las cifras del
05.1; nada publicado -> MEDIA_OPER = HGB-S0; con menos de 28 dias de O1 no se ejecuta.
"""
import csv
import importlib.util
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAVE_PD = all(importlib.util.find_spec(m) for m in ("numpy", "pandas"))
HAVE_DATA = (ROOT / "studies/03_2_loso_openmeteo_ml/results/predictions_test.csv.gz").exists()
STATIONS = ["IB01", "IB02", "IB03", "IB04", "IB05", "IB06", "IB08", "IB10", "IB11"]


def _run():
    spec = importlib.util.spec_from_file_location("run036", ROOT / "studies/03_6_semana_operativa/run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def write_o1(path, value, ndays=28, extra=None):
    cols = ["estacion", "fecha", "disponible_08h"] + [f"disp_d{k}_{h:02d}h" for k in range(1, 8)
                                                       for h in (6, 8, 10, 12)]
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for s in STATIONS:
            for i in range(ndays):
                d = date(2026, 12, 1) + timedelta(days=i)
                row = {c: value for c in cols[2:]}
                if extra:
                    row.update(extra(s, d))
                w.writerow([s, d.isoformat()] + [row[c] for c in cols[2:]])


@unittest.skipUnless(HAVE_PD, "sin numpy/pandas")
class TestPieces(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        import pandas as pd
        cls.np, cls.pd, cls.R = np, pd, _run()

    def test_availability_ignores_censored_days_and_rule90(self):
        pd = self.pd
        rows = []
        for i in range(10):
            r = {"estacion": "IB01", "fecha": f"2026-12-{i + 1:02d}"}
            for k in range(1, 8):
                for h in (6, 8, 10, 12):
                    r[f"disp_d{k}_{h:02d}h"] = "si"
            r["disp_d1_08h"] = "no" if i == 0 else "si"           # 9 de 10 -> 90 % -> disponible
            r["disp_d1_06h"] = "no" if i < 2 else "si"            # 8 de 10 -> no
            if i == 9:
                for h in (6, 8, 10, 12):
                    r[f"disp_d7_{h:02d}h"] = "fuera_de_ventana"   # censurado: fuera del denominador
                r["disp_d7_06h"] = "sin_determinar"
            rows.append(r)
        tab, wds = self.R.availability_table(pd.DataFrame(rows))
        self.assertEqual(len(tab[("IB01", 1)]), 10)
        self.assertEqual(len(tab[("IB01", 7)]), 9)
        a = self.R.rule90(tab)
        self.assertEqual(list(a[("IB01", 1)]), [False, True, True, True])
        self.assertTrue(a[("IB01", 7)].all())

    def test_lag_is_days_until_next_monday(self):
        pd, np = self.pd, self.np
        P = pd.DataFrame(np.ones((7, 9)), index=[(date(2026, 12, 7) + timedelta(i)).isoformat() for i in range(7)],
                         columns=STATIONS)
        daily = pd.DataFrame({"station_code": ["IB01"] * 7, "date": P.index})
        _, _, lag, wd = self.R.setup(daily, P)
        self.assertEqual(list(lag), [7, 6, 5, 4, 3, 2, 1])
        avail = {(s, k): np.array([k == 1, False, False, False]) for s in STATIONS for k in range(1, 8)}
        M = self.R.mask_rule(avail, lag, 0, 7)
        self.assertEqual(M[:, 0].tolist(), [False] * 6 + [True])     # solo el domingo
        Ma = self.R.mask_rule(avail, lag, 0, 7, fixed_lag=1)
        self.assertTrue(Ma.all())                                       # "ayer": siempre k = 1

    def test_idw_with_missing_stations_and_fallback(self):
        np = self.np
        W = np.array([[0, 1, 4], [1, 0, 1], [4, 1, 0]], float)
        P = np.array([[1.0, 2.0, 3.0], [1.0, np.nan, 3.0]])
        M = np.array([[True, True, True], [True, True, False]])
        idw = self.R.idw_masked(P, M, W)
        self.assertAlmostEqual(idw[0, 0], (2 * 1 + 3 * 4) / 5)
        self.assertAlmostEqual(idw[0, 1], (1 + 3) / 2)
        self.assertTrue(np.isnan(idw[1, 0]))       # IB02 sin PM y IB03 no publicada
        self.assertAlmostEqual(idw[1, 1], 1.0)
        import pandas as pd
        daily = pd.DataFrame({"hgb": [5.0, 5.0], "station_code": ["a", "b"]})
        x, c = self.R.oper_series(daily, np.array([1, 1]), np.array([0, 1]), idw)
        self.assertEqual(list(x), [5.0, 3.0])       # sin IDW -> HGB-S0; con IDW -> media
        self.assertEqual(list(c), [False, True])

    def test_mc_draw_keeps_hours_together(self):
        np = self.np
        m = np.array([[False, False, True, True], [True, True, True, True]])
        tab = {(s, k): m for s in STATIONS for k in range(1, 8)}
        lag = np.array([1, 2, 3, 4, 5, 6, 7] * 30)
        M = self.R.mc_masks(tab, lag, len(lag), np.random.default_rng(1))
        self.assertTrue((M[:, :, 0] <= M[:, :, 2]).all())
        self.assertTrue((M[:, :, 0] == M[:, :, 1]).all())
        self.assertTrue(0.3 < M[:, :, 0].mean() < 0.7)


@unittest.skipUnless(HAVE_PD and HAVE_DATA, "sin pandas o sin predicciones del 03.2")
class TestWithRepoData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = _run()
        cls.tmp = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _go(self, value, ndays=28):
        t = Path(self.tmp.name)
        write_o1(t / f"o1_{value}_{ndays}.csv", value, ndays)
        return self.R.run(o1_days=t / f"o1_{value}_{ndays}.csv", o1_summary=t / "nada.json", out=t / f"out_{value}",
                          n_mc=2)

    def test_all_published_reproduces_05_1(self):
        import pandas as pd
        self._go("si")
        m = pd.read_csv(Path(self.tmp.name) / "out_si/metodos.csv").set_index(["datos", "metodo"])
        self.assertEqual(int(m.loc[("2020-2025", "HGB_S0"), "n_semanas"]), 2719)
        self.assertAlmostEqual(m.loc[("2020-2025", "HGB_S0"), "mae_pct"], 7.9094, places=3)
        self.assertAlmostEqual(m.loc[("2020-2025", "MEDIA_IDEAL"), "mae_pct"], 7.4383, places=3)
        self.assertAlmostEqual(m.loc[("2026", "MEDIA_IDEAL"), "mae_pct"], 6.1220, places=3)
        for h in ("06", "08", "10", "12"):
            self.assertAlmostEqual(m.loc[("2020-2025", f"MEDIA_OPER_{h}"), "mae_mm"],
                                   m.loc[("2020-2025", "MEDIA_IDEAL"), "mae_mm"], places=6)

    def test_nothing_published_falls_back_to_hgb(self):
        import pandas as pd
        self._go("no")
        m = pd.read_csv(Path(self.tmp.name) / "out_no/metodos.csv").set_index(["datos", "metodo"])
        for lab in ("2020-2025", "2026"):
            self.assertAlmostEqual(m.loc[(lab, "MEDIA_OPER_08"), "mae_mm"], m.loc[(lab, "HGB_S0"), "mae_mm"],
                                   places=6)

    def test_refuses_short_o1(self):
        with self.assertRaises(SystemExit):
            self._go("si", ndays=10)


if __name__ == "__main__":
    unittest.main()
