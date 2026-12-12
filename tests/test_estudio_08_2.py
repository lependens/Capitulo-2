"""Tests del estudio 08.2 (revision externa 3, post hoc).

Cubren: criterios congelados; E23 reproduce la cohorte y las cifras del 01 (SHA256 publicado) y coincide con la
del 08.1; E22 reproduce el IC de bloques de C2 del 03.5; E24 en mm/semana = % x suma media; E21 no se ejecuta sin
horarias de temperatura y radiacion del archive; controles del manifiesto.
"""
import importlib.util
import json
import sys
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn", "scipy"))
ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies/08_2_revision_externa_3"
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
        thr = json.loads((ROOT / "config/thresholds_v8_2.json").read_text(encoding="utf-8"))
        self.assertIn("CONGELADO", thr["status"])
        self.assertIn("post hoc", thr["tipo"])
        for k in ("E21", "E22", "E23", "E24"):
            self.assertIn(k, thr)


@unittest.skipUnless(HAVE and HAVE_DATA, "requiere numpy, pandas, scikit-learn, scipy y los datos")
class Study082Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = _load("estudio08_2_run", STUDY / "run.py")

    def test_e23_cohort_is_paired(self):
        chk, lev, comp = self.r.e23()
        self.assertTrue(chk["pareada"])
        self.assertEqual(chk["sha_01"], self.r.E01["sha"])
        self.assertEqual(chk["sha_01"], chk["sha_08_1"])
        self.assertEqual(chk["n_interseccion"], 19251)
        for k in ("OM_nativa", "PM_todo_OM", "PM_solo_viento_OM"):
            self.assertTrue(chk[f"reproduce_01_{k}"])
        self.assertEqual(set(lev.n_bloques), {54})
        row = lev.set_index("A").loc[self.r.PMV]
        self.assertAlmostEqual(row.valor, 0.463, places=3)
        self.assertAlmostEqual(row.sesgo, 0.128, places=3)

    def test_e22_matches_03_5(self):
        c, per, r = self.r.e22()
        self.assertAlmostEqual(float(c.valor.iloc[0]), -0.069078, places=5)
        self.assertEqual(len(per), 9)
        self.assertEqual(r["lectura"] == "C2 sigue como confirmacion en el articulo",
                         r["boot_estacion_bajo_0"] and r["jackknife_bajo_0"])

    def test_e24_mm_is_pct_times_mean(self):
        t = self.r.e24()
        self.assertEqual(len(t), 3 * len(self.r.TABLE_SOURCES))
        x = t.mae_pct * t.pm_semanal_media_mm / 100
        self.assertTrue(((x - t.mae_mm_semana).abs() < 1e-9).all())
        self.assertTrue((t.ic_bloques_lo <= t.mae_mm_semana).all() and (t.mae_mm_semana <= t.ic_bloques_hi).all())

    def test_e21_not_run_without_hourly(self):
        inv, r = self.r.e21()
        self.assertFalse(r["datos_suficientes"])
        self.assertNotIn("temperature_2m", r["variables_horarias_archive"])

    def test_manifest_controls(self):
        m = json.loads((STUDY / "results/run_manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(all(m["controles"].values()))


if __name__ == "__main__":
    unittest.main()
