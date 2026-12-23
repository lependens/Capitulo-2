"""Tests del estudio 05.2 (lluvia de una finca sin pluviometro): lectura de AEMET, semanas, bootstrap pareado,
seleccion de R8 y extraccion de OPERA e IMERG del descargador."""
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAVE_PD = all(importlib.util.find_spec(m) for m in ("numpy", "pandas"))


def _load(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@unittest.skipUnless(HAVE_PD, "requiere numpy y pandas")
class TestEstudio052(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.M = _load("estudio_05_2_run", ROOT / "studies/05_2_lluvia_sin_estacion/run.py")

    def test_aemet_value(self):
        import math
        f = self.M.aemet_value
        self.assertEqual(f("12,4"), 12.4)
        self.assertEqual(f("Ip"), 0.0)
        self.assertTrue(math.isnan(f("Acum")))
        self.assertTrue(math.isnan(f("")))

    def test_weekly_needs_seven_days(self):
        import pandas as pd
        dates = pd.date_range("2024-01-01", "2024-01-14").strftime("%Y-%m-%d")  # dos semanas (lunes)
        d = pd.DataFrame({"station_code": "IB01", "date": dates, "en_cohorte": True, "verdad": 1.0, "R2": 2.0})
        d.loc[9, "R2"] = float("nan")       # la segunda semana pierde un dia de la fuente
        d.loc[2, "en_cohorte"] = False      # la primera queda fuera de la cohorte
        w = self.M.weekly(d, ["R2"])
        self.assertEqual(list(w.semana), ["2024-01-08"])
        self.assertTrue(w.R2.isna().all())
        d.loc[2, "en_cohorte"] = True
        w = self.M.weekly(d, ["R2"])
        self.assertEqual(w.R2.iloc[0], 14.0)
        self.assertEqual(w.verdad.iloc[0], 7.0)

    def test_boot_diff(self):
        import numpy as np
        blocks = np.array(["a"] * 10 + ["b"] * 10)
        a, b = np.ones(20), np.full(20, 3.0)
        d, lo, hi = self.M.boot_diff(blocks, a, b)
        self.assertAlmostEqual(d, -2.0)
        self.assertAlmostEqual(lo, -2.0)
        self.assertAlmostEqual(hi, -2.0)

    def test_riego_pairs_unidades_comunes_a_dos(self):
        import pandas as pd
        rows = [("IB01", y, r, e) for y in (2023, 2024) for r, e in (("R0", 0.10), ("R4", -0.04))]
        rows.append(("IB01", 2023, "R5", 0.01))  # R5 acaba en 2023: no debe quitar 2024 al par R4-R0
        u = pd.DataFrame(rows, columns=["station_code", "year", "rain", "e"]).assign(soil="s", crop="c", valida=True)
        p = self.M.riego_pairs(u, ["R0", "R4", "R5"], 2023, 2025).set_index("fuente")
        self.assertEqual(p.loc["R4", "n"], 2)
        self.assertEqual(p.loc["R5", "n"], 1)
        self.assertAlmostEqual(p.loc["R4", "mejora_puntos"], 6.0)

    def test_adenda2_combina_radar_y_pluviometros(self):
        import pandas as pd
        A = _load("adenda2_052", ROOT / "studies/05_2_lluvia_sin_estacion/adenda2.py")
        r = A.combine(pd.Series([0.0, None, 5.0]), pd.Series([2.0, 3.0, 4.0]))
        self.assertEqual(list(r), [0.0, 3.0, 5.0])  # el 0 del radar es dato, no hueco

    def test_select_r8_common_weeks(self):
        import numpy as np
        import pandas as pd
        w = pd.DataFrame({"year": [2021, 2021, 2024], "verdad": [10.0, 0.0, 5.0],
                          "R3": [12.0, 1.0, 5.0], "R4": [11.0, 0.0, 0.0], "R6": [10.0, np.nan, 5.0],
                          "R6a": [np.nan] * 3, "R7": [np.nan] * 3})
        r8, mae, n, cands = self.M.select_r8(w)
        self.assertEqual(cands, ["R3", "R4", "R6"])
        self.assertEqual(n, 1)          # solo la semana de 2021 con las tres
        self.assertEqual(r8, "R6")


class TestDescargador052(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = _load("download_052", ROOT / "tools/download_052.py")

    def test_points(self):
        p = self.D.points()
        self.assertEqual(len([k for k in p if k.startswith("IB")]), 9)
        self.assertEqual(len(p), 9 + 44)
        lat, lon = p["B278"]
        self.assertTrue(39.4 < lat < 39.7 and 2.6 < lon < 2.9)

    def test_imerg_parse(self):
        D = self.D
        lats = [38.45 + 0.1 * k for k in range(20)]
        head = "Dataset: x.nc4\nprecipitation.lat, " + ", ".join(f"{x:.2f}" for x in lats) + "\n"
        body = "".join(f"precipitation.precipitation[precipitation.time=1][precipitation.lon={1.05 + 0.1 * i:.2f}], "
                       + ", ".join(str(i * 100 + j) for j in range(20)) + "\n" for i in range(36))
        g = D.imerg_parse(head + body)
        self.assertEqual(D.imerg_cell(39.5622, 2.7258), (2.75, 39.55))
        self.assertEqual(g[(2.75, 39.55)], 17 * 100 + 11)
        for lat, lon in D.points(siar_only=True).values():
            self.assertIn(D.imerg_cell(lat, lon), g)
        with self.assertRaises(ValueError):
            D.imerg_parse("precipitation[0][5], 1, 2, 3")

    def test_dms(self):
        self.assertAlmostEqual(self.D.dms("394924N"), 39 + 49 / 60 + 24 / 3600)
        self.assertAlmostEqual(self.D.dms("012623W"), -(1 + 26 / 60 + 23 / 3600))


if __name__ == "__main__":
    unittest.main()
