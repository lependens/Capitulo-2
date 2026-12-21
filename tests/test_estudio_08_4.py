"""Tests del estudio 08.4 (revision externa 5, post hoc).

Cubren: criterios; E25 del 08.3 reproducido; MIX_CRUDO; el peso igual y los % a mano; las reglas de E33 y E34 rama a
rama; que los resultados guardados siguen la regla, los 4 decimales y los controles del manifiesto.
"""
import csv
import importlib.util
import json
import sys
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn", "scipy"))
ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies/08_4_revision_externa_5"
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
        thr = json.loads((ROOT / "config/thresholds_v8_4.json").read_text(encoding="utf-8"))
        self.assertTrue(thr["status"].startswith("CONGELADO"))
        self.assertIn("post hoc", thr["tipo"])
        self.assertEqual(thr["comun"]["margen_tost_semanal_pct"], 5.0)


@unittest.skipUnless(HAVE and HAVE_DATA, "requiere numpy, pandas, scikit-learn, scipy y los datos")
class Study084Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = _load("estudio08_4_run", STUDY / "run.py")

    def test_reproduces_e25(self):
        self.assertLess(self.r.reproduce_e25(), 1e-6)

    def test_mix_crudo(self):
        r = self.r
        for lab, n in (("2020-2025", 19251), ("2026", 2664)):
            d = r.daily(lab)
            self.assertEqual(len(d), n)
            self.assertLess((d[r.MIX_CRUDO] - (d[r.OM] + d[r.IDW]) / 2).abs().max(), 1e-12)

    def test_equal_weight_and_pct_by_hand(self):
        import numpy as np
        import pandas as pd
        r = self.r
        s = pd.DataFrame({"station_code": ["A", "A", "A", "B"], "pm": [10.0, 10.0, 10.0, 20.0]})
        for c in r.SOURCES:
            s[c] = s.pm
        s[r.MEDIA] = s.pm + [1.0, 1.0, 1.0, 4.0]
        bl = np.array([0, 0, 1, 2])
        self.assertAlmostEqual(r.r83.ci_k(s, r.MEDIA, r.IDW, "mae_mm", bl, True)["valor"], 2.5)       # (1 + 4) / 2
        self.assertAlmostEqual(r.r83.ci_k(s, r.MEDIA, r.IDW, "mae_mm", bl)["valor"], 7 / 4)
        self.assertAlmostEqual(r.r83.ci_k(r.in_pct(s, True), r.MEDIA, r.IDW, "mae_mm", bl, True)["valor"], 15.0)  # (10 + 20) / 2
        self.assertAlmostEqual(r.r83.ci_k(r.in_pct(s, False), r.MEDIA, r.IDW, "mae_mm", bl)["valor"], 14.0)       # 1,75 / 12,5

    def _t33(self, corr_lo, idw_hi, eq_hi):
        import pandas as pd
        r, rows = self.r, []
        for lab in r.LABELS:
            for met, sub in ((r.DIARIO, r.TODO), (r.SEM_MM, r.TODO), (r.SEM_MM, r.ABRSEP), (r.SEM_PCT, r.TODO), (r.SEM_PCT, r.ABRSEP)):
                for a, b in (*r.E33_PAIRS, (r.MIX_FIS, r.MIX_AHC)):
                    rows.append({"metrica": met, "subconjunto": sub, "periodo": lab, "A": a, "B": b, "ic95_jackknife_lo": corr_lo,
                                 "ic95_jackknife_hi": idw_hi, "ic90_jackknife_lo": -1.0, "ic90_jackknife_hi": eq_hi})
        return pd.DataFrame(rows)

    def test_e33_rule_branches(self):
        f = lambda *a: {k: v["se_cumple"] for k, v in self.r.e33_rule(self._t33(*a)).items() if "se_cumple" in v}  # noqa: E731
        self.assertEqual(f(0.00001, 0.1, 4.99999), {"a": True, "b": False, "mezclas_en_la_semana": True})
        self.assertEqual(f(-0.00001, -0.00001, 5.00001), {"a": False, "b": True, "mezclas_en_la_semana": False})
        t = self._t33(0.1, 0.1, 1.0)
        t.loc[(t.periodo == "2026") & (t.B == self.r.MIX_FIS), "ic95_jackknife_lo"] = -0.1            # basta un caso
        self.assertFalse(self.r.e33_rule(t)["a"]["se_cumple"])

    def test_e34_rule_branches(self):
        import pandas as pd
        r = self.r

        def f(v_eq, hi_eq):
            return r.e34_rule(pd.DataFrame([{"metrica": m, "periodo": p, "A": a, "B": b, "peso": w, "valor": v, "ic95_jackknife_hi": h}
                                            for m in (r.SEM_MM, r.SEM_PCT) for p in r.LABELS for a, b in r.E34_PAIRS
                                            for w, v, h in (("agrupado", -0.3, -0.1), ("igual por estacion", v_eq, hi_eq))]))
        self.assertEqual(f(-0.2, -0.01)["cambian"], [])
        self.assertEqual(len(f(-0.2, 0.01)["cambian"]), 4)
        self.assertTrue(f(0.2, 0.5)["contrastes"][f"{r.MEDIA} - {r.IDW}|2026"]["cambia_signo"])

    def test_saved_results(self):
        m = json.loads((STUDY / "results/run_manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(m["controles"] and all(m["controles"].values()))
        i = json.loads((STUDY / "results/interpretation.json").read_text(encoding="utf-8"))
        self.assertEqual({k: i["E33"][k] for k in ("a", "b", "mezclas_en_la_semana")},
                         {k: v for k, v in json.loads(json.dumps(self.r.e33_rule(self.r.e33()[0]))).items() if k in ("a", "b", "mezclas_en_la_semana")})
        self.assertEqual(i["E34"]["cambian"], self.r.e34_rule(self.r.e34()[1])["cambian"])
        with open(STUDY / "results/e33_mezcla_cruda_ic.csv", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.assertEqual(len(row["ic95_jackknife_lo"].split(".")[1]), 4)


if __name__ == "__main__":
    unittest.main()
