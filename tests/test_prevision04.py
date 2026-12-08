"""Estudio 04, fase B: prevision04 (modelos con hash, prediccion por horizonte, verdad y acierto semanal)."""
import csv
import hashlib
import importlib.util
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "sklearn", "joblib"))

if HAVE:
    from openmeteo_et0 import prevision04 as p4

LUNES = "2026-12-14"
DIAS = [f"2026-12-{14 + i}" for i in range(7)]


def _forecast_csv(path, faltan=False):
    cols = ["station_code", "issue_date", "date", "lead_days"] + p4.FC_COLS + ["fetched_at_utc"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        for hora in ("2026-12-14T15:00:00Z", "2026-12-14T04:00:00Z"):   # dos capturas: vale la primera
            for s in p4.ESTACIONES:
                for L, d in enumerate(DIAS):
                    r = {"station_code": s, "issue_date": LUNES, "date": d, "lead_days": L, "fetched_at_utc": hora,
                         **{c: 1.0 for c in p4.FC_COLS}}
                    r["et0_om_mm"] = 1.5 if hora.startswith("2026-12-14T04") else 9.0
                    if faltan and s == "IB01" and L == 3:
                        r["rh_mean_pct"] = ""
                    w.writerow(r)


@unittest.skipUnless(HAVE, "faltan numpy/sklearn/joblib")
class Prevision04(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import joblib
        import numpy as np
        from sklearn.ensemble import HistGradientBoostingRegressor
        cls.tmp = tempfile.TemporaryDirectory()
        t = Path(cls.tmp.name)
        rng = np.random.default_rng(0)
        X = rng.uniform(0, 3, (300, 13))
        y = X[:, 0]  # aprende a copiar la ET0 prevista
        rows = []
        for L in range(8):
            p = t / "modelos" / "previous_runs" / f"L{L}" / "final.joblib"
            p.parent.mkdir(parents=True)
            joblib.dump(HistGradientBoostingRegressor(max_iter=50).fit(X, y), p)
            rows.append({"product": "previous_runs", "lead": L, "model": "final",
                         "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        (t / "modelos" / "manifest.json").write_text(json.dumps({"models": rows}))
        cls.mods = p4.cargar_modelos(dir_modelos=t / "modelos")

    def test_hash_distinto(self):
        t = Path(self.tmp.name) / "modelos"
        man = json.loads((t / "manifest.json").read_text())
        man["models"][0]["sha256"] = "0" * 64
        bad = Path(self.tmp.name) / "malos"
        import shutil
        shutil.copytree(t, bad)
        (bad / "manifest.json").write_text(json.dumps(man))
        with self.assertRaises(ValueError):
            p4.cargar_modelos(dir_modelos=bad)

    def test_ra_como_el_03_2(self):
        import importlib.util as iu
        import sys
        root = Path(__file__).resolve().parents[1]
        spec = iu.spec_from_file_location("lc_t", root / "studies/03_2_loso_openmeteo_ml/loso_common.py")
        lc = iu.module_from_spec(spec)
        sys.modules["lc_t"] = lc
        spec.loader.exec_module(lc)
        import numpy as np
        self.assertAlmostEqual(p4._ra(39.5, 172), float(lc.ra_fao56(np.array([39.5]), np.array([172]))[0]), places=6)

    def test_primera_captura_y_prediccion(self):
        f = Path(self.tmp.name) / "fc.csv"
        _forecast_csv(f)
        filas = p4.filas_captura(LUNES, f)
        self.assertEqual(len(filas), 9 * 7)
        self.assertTrue(all(r["fetched_at_utc"].startswith("2026-12-14T04") for r in filas))
        pred = p4.predecir(filas, self.mods)
        self.assertEqual(len(pred), 63)
        self.assertTrue(all(abs(v - 1.5) < 0.2 for v in pred.values()))

    def test_acierto_semana(self):
        f = Path(self.tmp.name) / "fc2.csv"
        _forecast_csv(f, faltan=True)
        ver = lambda a, b: {(s, d): (2.0, "PM_FAO56_V1") for s in p4.ESTACIONES for d in DIAS if s != "IB02"}  # noqa
        a = p4.acierto_semana(LUNES, self.mods, f, ver)
        self.assertEqual(a["estaciones"]["IB01"]["estado"], "sin_prevision")
        self.assertEqual(a["estaciones"]["IB02"]["estado"], "pendiente")
        e = a["estaciones"]["IB03"]
        self.assertEqual(e["estado"], "cerrada")
        self.assertAlmostEqual(e["suma_real_mm"], 14.0)
        self.assertAlmostEqual(e["error_open_meteo_mm"], -3.5)
        self.assertEqual(a["n_cerradas"], 7)
        self.assertAlmostEqual(a["mae_open_meteo_pct"], 25.0)
        self.assertIn("veredicto", a["aviso"])
        json.dumps(a)
        with self.assertRaises(ValueError):
            p4.acierto_semana("2026-12-15", self.mods, f, ver)

    def test_verdad_prefiere_pm(self):
        t = Path(self.tmp.name)
        cap = t / "cap"
        cap.mkdir()
        with open(cap / "2026-12-15.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["captura_utc", "estacion", "fecha_civil", "EtPMon"])
            w.writerow(["2026-12-15T01:00:00Z", "IB01", "2026-12-14", "1.0"])
            w.writerow(["2026-12-15T05:00:00Z", "IB01", "2026-12-14", "1.2"])
            w.writerow(["2026-12-15T05:00:00Z", "IB02", "2026-12-14", "1.3"])
        ref = t / "ref.csv"
        with open(ref, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["station_code", "date", "ET0_PM_FAO56_V1"])
            w.writerow(["IB02", "2026-12-14", "1.4"])
        v = p4.verdad("2026-12-14", "2026-12-20", [ref], cap)
        self.assertEqual(v[("IB01", "2026-12-14")], (1.2, "SIAR EtPMon (sonda O1)"))
        self.assertEqual(v[("IB02", "2026-12-14")], (1.4, "PM_FAO56_V1"))
        self.assertEqual(date.fromisoformat("2026-12-14").weekday(), 0)


if __name__ == "__main__":
    unittest.main()
