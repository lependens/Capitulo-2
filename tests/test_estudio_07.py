import csv
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("datos07", ROOT / "studies" / "07_validacion_externa" / "datos.py")
d = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(d)


def _body(codes):
    recs = [{"Codigo": c, "Estacion": c, "Latitud": "400000000N", "Longitud": "030000000W", "Altitud": 500,
             "Termino": "", "Fecha_Instalacion": "2005-01-01T00:00:00", "Fecha_Baja": None} for c in codes]
    return json.dumps({"datos": recs}).encode()


class Estudio07Catalogo(unittest.TestCase):
    def test_c_de_galicia_solo_con_digitos(self):
        rows = d.build_catalog(_body(["C01", "CA01", "CC02", "CR03", "CS01", "CU04", "CO01", "LU02", "MU10"]))
        reg = {r["station_code"]: r["region"] for r in rows}
        self.assertEqual(reg, {"C01": "GAL", "CR03": "CLM", "CU04": "CLM", "LU02": "GAL", "MU10": "MU"})

    def test_no_toca_el_modulo_del_06(self):
        before = dict(d.cat06.REGIONS)
        d.build_catalog(_body(["C01"]))
        self.assertEqual(d.cat06.REGIONS, before)

    def test_catalogo_guardado_reproduce_el_json(self):
        thr = json.loads((ROOT / "config" / "thresholds_v7.json").read_text(encoding="utf-8"))
        with open(d.CATALOGO, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        n = {reg: sum(r["region"] == reg for r in rows) for reg in d.REGIONS}
        self.assertEqual(n, {k: v["prefilter_n"] for k, v in thr["stations"]["regions"].items()})
        self.assertEqual({r["station_code"] for r in rows if r["region"] == "GAL"}, {"C01", "C02", "LU01", "LU02"})
        man = json.loads(d.MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(man["sha256_csv_descarga"], d.des06.sha256_file(d.CATALOGO))


_spec_l = importlib.util.spec_from_file_location("lista07", ROOT / "studies" / "07_validacion_externa" / "lista.py")
l7 = importlib.util.module_from_spec(_spec_l)
_spec_l.loader.exec_module(l7)


def _counts(code, dev, test):
    rows = [{"station_code": code, "year": str(y), "dias_pm_validos": "365"} for y in range(2004, 2004 + dev)]
    return rows + [{"station_code": code, "year": str(y), "dias_pm_validos": "365"} for y in range(2020, 2020 + test)]


class Estudio07Lista(unittest.TestCase):
    def test_regla_por_region(self):
        cat = [{"station_code": c, "region": r, "name": n} for c, r, n in
               [("AB01", "CLM", "x"), ("AB02", "CLM", "x"), ("MU01", "MU", "Finca bajo Plástico"),
                ("C01", "GAL", "x"), ("C02", "GAL", "x"), ("TO01", "CLM", "x")]]
        counts = _counts("AB01", 8, 3) + _counts("AB02", 7, 6) + _counts("MU01", 16, 6) + _counts("C01", 0, 3) \
            + _counts("C02", 16, 2) + _counts("TO01", 16, 6)
        qa = [{"station_code": c, "qa_status": "PASS"} for c in ("AB01", "AB02", "MU01", "C01", "C02")] \
            + [{"station_code": "TO01", "qa_status": "FAIL"}]
        self.assertEqual([r["station_code"] for r in l7.include(cat, counts, qa)], ["AB01", "C01"])

    def test_minimo_de_10(self):
        inc = [{"region": "CLM"}] * 10 + [{"region": "MU"}] * 9 + [{"region": "GAL"}] * 4
        n, rol = l7.papel(inc)
        self.assertEqual(rol, {"CLM": "confirmatoria", "MU": "descriptiva", "GAL": "descriptiva"})


class Estudio07Referencia(unittest.TestCase):
    def test_salida_fuera_del_repo(self):
        spec = importlib.util.spec_from_file_location("ref07", ROOT / "studies" / "07_validacion_externa" / "referencia.py")
        r7 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(r7)
        with self.assertRaises(SystemExit):
            r7.out_dir_fuera_del_repo(ROOT / "studies" / "tmp")
        self.assertEqual(len(r7.codes()), 83)


try:
    import numpy as _np  # noqa: F401
    import pandas as _pd  # noqa: F401
    HAVE_NP = True
except ImportError:
    HAVE_NP = False


@unittest.skipUnless(HAVE_NP, "numpy/pandas no instalados")
class Estudio07Informe(unittest.TestCase):
    def setUp(self):
        import numpy as np
        import pandas as pd
        spec = importlib.util.spec_from_file_location("run07", ROOT / "studies" / "07_validacion_externa" / "run.py")
        self.R = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.R)
        dates = pd.date_range("2020-01-06", periods=28).strftime("%Y-%m-%d")   # lunes: 4 semanas completas
        rng = np.random.default_rng(0)
        self.d = pd.DataFrame({"station_code": ["A"] * 28 + ["B"] * 27, "date": list(dates) + list(dates[:27]),
                               "pm": 3.0, "x": 3.0 + rng.normal(0, 0.1, 55), "y": 3.5})

    def test_semanas_completas(self):
        w = self.R.weekly(self.d, ["x", "y"])
        self.assertEqual(len(w), 7)             # B pierde la ultima semana (6 dias)
        self.assertTrue((w.pm == 21.0).all())
        self.assertAlmostEqual(float(w.y.iloc[0]), 24.5)

    def test_resumen_sesgo_y_semanal(self):
        w = self.R.weekly(self.d, ["y"])
        s = self.R.summary(self.d, w, ["y"])[0]
        self.assertAlmostEqual(s["rmse_sem_mm"], 3.5)
        self.assertAlmostEqual(s["rmse_sem_pct"], 100 * 3.5 / 21)
        self.assertEqual(s["pct_est_sesgo_gt_0_2"], 100.0)


if __name__ == "__main__":
    unittest.main()
