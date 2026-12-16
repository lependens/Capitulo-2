"""Tests del estudio 08.3 (revision externa 4, post hoc).

Cubren: criterios congelados; los componentes de las mezclas en las mismas filas que la media; el motor de IC a mano
y frente al del 08.1; la regla de E25 rama a rama; C1 y C2 del 03.5; E31 (recuentos) y controles del manifiesto.
"""
import importlib.util
import json
import sys
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn", "scipy"))
ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies/08_3_revision_externa_4"
HAVE_DATA = (ROOT / "data/reference/reference_2004_2019.csv").exists()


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
        thr = json.loads((ROOT / "config/thresholds_v8_3.json").read_text(encoding="utf-8"))
        self.assertEqual(thr["status"], "CONGELADO")
        self.assertIn("post hoc", thr["tipo"])


@unittest.skipUnless(HAVE and HAVE_DATA, "requiere numpy, pandas, scikit-learn, scipy y los datos")
class Study083Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = _load("estudio08_3_run", STUDY / "run.py")

    def test_components_share_rows(self):
        t, ok = self.r.cohort_check()
        self.assertTrue(t.mismas_filas_que_media.all())
        self.assertEqual((ok["2020-2025"]["n"], ok["2026"]["n"]), (19251, 2664))

    def test_mix_is_half_and_half(self):
        d = self.r.daily("2026")
        self.assertLess((d[self.r.MIX_FIS] - (d[self.r.PMV] + d[self.r.IDW]) / 2).abs().max(), 1e-12)
        self.assertLess((d[self.r.MIX_AHC] - (d[self.r.AHC] + d[self.r.IDW]) / 2).abs().max(), 1e-12)

    def test_equal_weight_by_hand(self):
        import numpy as np
        import pandas as pd
        d = pd.DataFrame({"station_code": ["A"] * 3 + ["B"], "pm": 0.0, "x": [1.0, 1.0, 1.0, 3.0], "y": 0.0})
        r = self.r.ci_k(d, "x", "y", "rmse", np.array([0, 0, 1, 2]), equal=True)
        self.assertAlmostEqual(r["valor"], 2.0)                         # (1 + 3) / 2
        r = self.r.ci_k(d, "x", "y", "rmse", np.array([0, 0, 1, 2]))
        self.assertAlmostEqual(r["valor"], 3 ** 0.5)                    # raiz de (3 + 9) / 4
        self.assertEqual(r["n_estaciones"], 2)

    def test_rule_branches(self):
        import pandas as pd
        def t(ic90, ic95):
            return pd.DataFrame([{"periodo": p, "A": m, "B": self.r.MEDIA, "metrica": "RMSE diario (mm/dia)",
                                  "tost_bloques": ic90, "tost_estacion_boot": ic90, "tost_jackknife": ic90,
                                  "ic95_bloques_lo": ic95, "ic95_estacion_boot_lo": ic95, "ic95_jackknife_lo": ic95}
                                 for p in self.r.LABELS for m in (self.r.MIX_FIS, self.r.MIX_AHC)])
        self.assertTrue(self.r.e25_rule(t(True, 0.01))["2026"]["rama"].startswith("1"))     # manda la primera
        self.assertTrue(self.r.e25_rule(t(False, 0.01))["2026"]["rama"].startswith("2"))
        self.assertTrue(self.r.e25_rule(t(False, -0.01))["2026"]["rama"].startswith("3"))

    def test_c1_c2_and_variants(self):
        t, r = self.r.e26()
        b = t[(t.tipo == "base") & (t.periodo == "2026")].set_index("hipotesis").valor
        self.assertAlmostEqual(b["C1"], -0.0516, places=3)
        self.assertAlmostEqual(b["C2"], -0.0691, places=3)
        self.assertEqual((r["C1|2026"]["variantes"], r["C1|2020-2025"]["variantes"]), (14, 10))

    def test_e31_counts(self):
        _, c = self.r.e31_counts()
        self.assertEqual(c["pares_todas"], 70861)
        self.assertEqual(c["pm_valida_9_activas"], 67721)
        self.assertEqual(c["pares_9_activas"] + sum(c["pares_estaciones_no_activas"].values()), 70861)
        rows, n = self.r.e31_rows_2026()
        self.assertEqual((len(rows), n), (72, 2736))

    def test_manifest_controls(self):
        m = json.loads((STUDY / "results/run_manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(m["controles"] and all(m["controles"].values()))


if __name__ == "__main__":
    unittest.main()
