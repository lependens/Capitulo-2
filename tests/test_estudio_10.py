"""Estudio 10: turno y presupuesto de Open-Meteo (sin red) y estadistica, regla y examenes con datos inventados."""
import importlib.util
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "studies/10_mas_regiones"
try:
    import numpy as np
    import pandas as pd
    HAVE_NP = True
except ImportError:
    HAVE_NP = False
try:
    import sklearn  # noqa: F401
    HAVE_SK = True
except ImportError:
    HAVE_SK = False


def cargar(nombre):
    spec = importlib.util.spec_from_file_location("t10_" + nombre, D / f"{nombre}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["t10_" + nombre] = mod
    spec.loader.exec_module(mod)
    return mod


O = cargar("openmeteo")
from openmeteo_et0 import client, store  # noqa: E402


def llenar(raw, producto, trozos):
    for st, a, b in trozos:
        p = client.build_params(producto, st, start=a, end=b)
        store.save_raw(producto, st.code, f"{a}_{b}", client.build_url(producto, p), b"{}", raw)


class Descarga10(unittest.TestCase):
    def test_turno(self):
        otros, D4 = O.O53, O.O53.D4
        with tempfile.TemporaryDirectory() as t:
            r4, r53, r, si = (Path(t) / x for x in ("r4", "r53", "r", "si.json"))
            for x in (r4, r53, r):
                x.mkdir()
            for p in otros.DEL_064:
                llenar(r4, p, D4.trozos(p))
            llenar(r53, otros.PRODUCTO, D4.trozos(otros.PRODUCTO)[:-1])
            self.assertEqual(O.turno(r, r4, r53, si)[0], "")                      # al 05.3 le falta un trozo
            llenar(r53, otros.PRODUCTO, D4.trozos(otros.PRODUCTO)[-1:])
            self.assertEqual(O.turno(r, r4, r53, si)[0], "archive")
            self.assertGreater(O.delante_del_ifs(r, r4, r53), 0)
            llenar(r, "archive", O.D4.trozos("archive", O.CATALOGOS["archive"]))
            self.assertEqual(O.delante_del_ifs(r, r4, r53), 0)                    # ahora, ecmwf_ifs025 del 06.4
            si.write_text("{}")
            self.assertEqual(O.turno(r, r4, r53, si)[0], "")                      # C autorizada, pero falta el ifs025
            si.unlink()
            llenar(r4, O.IFS, D4.trozos(O.IFS))
            self.assertEqual(O.turno(r, r4, r53, si)[0], "")                      # C sin autorizar
            si.write_text("{}")
            self.assertEqual(O.turno(r, r4, r53, si)[0], "previous_runs")

    def test_pesos_y_estaciones(self):
        t = O.D4.trozos("archive", O.CATALOGOS["archive"])
        self.assertEqual(len({s.code for s, _a, _b in t}), 56)
        self.assertLess(O.D4.peso(t, "archive"), 10_500)
        c = O.D4.trozos("previous_runs", O.CATALOGOS["previous_runs"])
        self.assertEqual(len({s.code for s, _a, _b in c}), 118)
        self.assertLess(O.D4.peso(c, "previous_runs"), 45_000)

    def test_presupuesto_descuenta_a_los_tres(self):
        with tempfile.TemporaryDirectory() as t:
            r4, r53, r = (Path(t) / x for x in ("r4", "r53", "r"))
            for x in (r4, r53, r):
                x.mkdir()
            now = datetime.now(timezone.utc)
            libre = O.presupuesto(6500, 1e9, now, r, r4, r53)
            llenar(r4, "previous_runs", O.O53.D4.trozos("previous_runs")[:2])
            llenar(r53, "archive_lluvia", O.O53.D4.trozos("archive_lluvia")[:3])
            llenar(r, "archive", O.D4.trozos("archive", O.CATALOGOS["archive"])[:4])
            gasto = sum(sum(O.D4.gastado_por_dia(x).values()) for x in (r4, r53, r))
            self.assertGreater(gasto, 200)
            if datetime.now(timezone.utc).date() == now.date() and libre:         # salvo justo a medianoche
                self.assertAlmostEqual(libre - O.presupuesto(6500, 1e9, now, r, r4, r53), gasto, delta=1)


@unittest.skipUnless(HAVE_NP and HAVE_SK, "numpy, pandas o scikit-learn no instalados")
class Calculo10(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = cargar("run")

    def datos(self, sesgo_a, sesgo_b, n_est=12):
        rng = np.random.default_rng(3)
        dias = pd.date_range("2020-01-06", periods=140).strftime("%Y-%m-%d")
        f = []
        for i in range(n_est):
            pm = 4 + rng.normal(0, 1, len(dias))
            f.append(pd.DataFrame({"station_code": f"X{i:02d}", "date": dias, "pm": pm,
                                   "a": pm + sesgo_a + rng.normal(0, .1, len(dias)),
                                   "b": pm + sesgo_b + rng.normal(0, .1, len(dias))}))
        return pd.concat(f, ignore_index=True)

    def test_bootstrap_de_estaciones(self):
        t = self.R.tabla_estacion(self.datos(0.1, 0.6), "a", "b")
        c = self.R.boot_estaciones(t)
        self.assertAlmostEqual(c["delta_pts"], 100 * (0.1 - 0.6) / 4, delta=0.6)
        self.assertLess(c["ic95_pts"][0], c["delta_pts"])
        self.assertLess(c["ic95_pts"][1], 0)
        igual = self.R.boot_estaciones(self.R.tabla_estacion(self.datos(0.3, 0.3), "a", "b"))["ic95_pts"]
        self.assertTrue(igual[0] < 0 < igual[1])

    def test_mejora_exige_los_dos_ic(self):
        c = {"estaciones": {"ic95_pts": [-2, -1]}, "jerarquico": {"ic95_pts": [-2, 0.1]}}
        self.assertFalse(self.R.mejora(c))
        c["jerarquico"]["ic95_pts"][1] = -0.1
        self.assertTrue(self.R.mejora(c))

    def test_regla_a(self):
        f = self.R.regla_a
        self.assertEqual((f(True, 11.0, 9, {})["regla"], f(True, 11.0, 9, {})["metodo_servido"]), ("A1", "MEDIA"))
        self.assertEqual(f(True, 10, 10.5, {})["metodo_servido"], "MSTAR")
        self.assertEqual(f(True, 12, 11.5, {})["estado"], "experimental")
        self.assertIn("no se sirve", f(True, 18, 15.5, {})["estado"])
        self.assertEqual(f(False, 9, 8, {})["regla"], "A3")
        self.assertEqual(f(True, 9, 8, {"alta": (12, 11), "baja": (8, 11)})["franjas_sin_error_conocido"], ["alta"])

    def test_influencia_detecta_una_estacion(self):
        d = self.datos(0.2, 0.2).rename(columns={"a": "MSTAR", "b": "OM"})
        d.loc[d.station_code == "X00", "OM"] += 3              # solo una estacion da la ventaja
        d["MEDIA"], d["IDW"] = d.MSTAR, d.OM
        i = self.R.influencia(d)["H10_1"]
        self.assertIn("X00", i["pareja_mas_influyente"])
        self.assertGreater(i["delta_sin_esa_pareja"], i["delta_pts"] + 3)

    def test_lectura_b(self):
        f = self.R.lectura_b
        self.assertEqual(f(0.15, 0.20, (0.24, 0.30)), "error menor en un examen parecido")
        self.assertEqual(f(0.35, 0.40, (0.24, 0.30)), "error mayor")
        self.assertEqual(f(0.22, 0.26, (0.24, 0.30)), "del mismo orden")

    def test_examen_igual_que_la_red_del_03_1_2(self):
        """La IDW matricial de la parte B es la de network.py, y REG_DIA recupera un plano exacto."""
        rng = np.random.default_rng(0)
        n, dias = 9, 6
        X = rng.uniform(0, 10, (n, 3))
        D = np.sqrt(((X[:, None, :2] - X[None, :, :2]) ** 2).sum(-1)) * 10
        pm = 1 + X @ np.array([.1, .2, .05]) + np.zeros((dias, 1))
        pm[2, 4] = np.nan
        nw = self.R._load("t10_nw", ROOT / "studies/03_1_2_loso_sensor_red/network.py")
        cod, fechas = [f"S{i}" for i in range(n)], [f"d{i}" for i in range(dias)]
        W = pd.DataFrame(pm, index=fechas, columns=cod)
        dist = {(a, b): D[i, j] for i, a in enumerate(cod) for j, b in enumerate(cod)}
        fuera = np.sort(np.random.default_rng(5).choice(n, size=2, replace=False))
        dentro = [c for i, c in enumerate(cod) if i not in fuera]
        y, z = [], []
        for i in fuera:
            q = nw.network_features([cod[i]] * dias, fechas, dentro, W, dist)
            m = np.isfinite(pm[:, i])
            y.append(pm[m, i]), z.append(q.IDW_PM.to_numpy()[m])
        e = self.R.examenes(pm, pm + 0.5, D, X, 1, 0.22, 5).set_index("metodo")
        self.assertAlmostEqual(e.mae["IDW"], np.abs(np.concatenate(y) - np.concatenate(z)).mean(), places=10)
        self.assertAlmostEqual(e.mae["REG_DIA"], 0, places=8)
        self.assertAlmostEqual(e.mae["MSTAR"], 0.5, places=8)


if __name__ == "__main__":
    unittest.main()
