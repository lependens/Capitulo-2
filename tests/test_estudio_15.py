"""Estudio 15: candado de la PM, bloques, candidatos, reglas y la cadena entera con datos inventados."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "studies/15_modelos_por_zonas"
try:
    import numpy as np
    import pandas as pd
    import sklearn  # noqa: F401
    HAVE = True
except ImportError:
    HAVE = False


def cargar(clave, nombre):
    if clave not in sys.modules:
        spec = importlib.util.spec_from_file_location(clave, D / f"{nombre}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[clave] = mod
        spec.loader.exec_module(mod)
    return sys.modules[clave]


def inventadas():
    """251 estaciones inventadas con los codigos de region reales y sin ningun dato real."""
    rng = np.random.default_rng(1)
    centro = {"Andalucia": (37.4, -4.5), "Extremadura": (39.0, -6.0), "MU": (38.0, -1.5), "CLM": (39.4, -3.0),
              "CV": (39.3, -0.6)}
    filas = []
    for reg, n in {"Andalucia": 90, "Extremadura": 36, "MU": 29, "CLM": 40, "CV": 56}.items():
        for i in range(n):
            filas.append({"station_code": f"{reg[:2].upper()}X{i:02d}", "region": reg,
                          "latitude_deg": centro[reg][0] + rng.normal(0, .5),
                          "longitude_deg_derived": centro[reg][1] + rng.normal(0, .5),
                          "altitude_m": float(rng.uniform(0, 1000)), "estudio": True})
    return pd.DataFrame(filas).set_index("station_code")


def om_inventado(st):
    dias = pd.date_range("2017-01-01", "2019-12-31").strftime("%Y-%m-%d")
    rng = np.random.default_rng(2)
    partes = []
    for s, r in st.iterrows():
        t = 20 - r.altitude_m / 150 + rng.normal(0, 1)
        partes.append(pd.DataFrame({"station_code": s, "date": dias, "tmax_c": t + 6 + rng.normal(0, 1, len(dias)),
                                    "tmin_c": t - 6, "rh_mean_pct": 60 + rng.normal(0, 5), "wind10_mean_ms": 3 + rng.normal(0, .3),
                                    "shortwave_sum_mj_m2": 17 + rng.normal(0, 1)}))
    return pd.concat(partes, ignore_index=True)


class Lineal:
    """Sustituye al HGB en las pruebas."""

    def fit(self, X, y):
        self.c = np.linalg.lstsq(np.c_[np.ones(len(X)), X], y, rcond=None)[0]
        return self

    def predict(self, X):
        return np.c_[np.ones(len(X)), X] @ self.c


@unittest.skipUnless(HAVE, "sin numpy, pandas o scikit-learn")
class Candado(unittest.TestCase):
    def setUp(self):
        self.M = cargar("t15_modelos", "modelos")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def fichero(self, codigos):
        p = Path(self.tmp.name) / "ref.csv"
        pd.DataFrame({"station_code": codigos, "date": "2020-01-01", "ET0_PM_FAO56_V1": 1.0,
                      "quality_status": "PASS", "EtPMon": 2.0}).to_csv(p, index=False)
        return p

    def test_se_niega_con_las_regiones_cerradas(self):
        # Huesca, Teruel, Zaragoza, Navarra, las nueve de Castilla y Leon, Madrid, Baleares
        for c in ("HU01", "TE04", "Z16", "NA09", "AV01", "BU01", "LE08", "P01", "SA01", "SG01", "SO01", "VA01",
                  "ZA01", "M01", "M102", "IB01"):
            with self.assertRaises(SystemExit, msg=c):
                self.M.leer_pm(self.fichero(["MU01", c]), self.M.listas().index)

    def test_se_niega_antes_de_leer_ningun_valor(self):
        p, leidas, real = self.fichero(["HU01"]), [], self.M.pd.read_csv
        self.addCleanup(setattr, self.M.pd, "read_csv", real)
        self.M.pd.read_csv = lambda *a, **k: (leidas.append(k.get("usecols")), real(*a, **k))[1]
        with self.assertRaises(SystemExit):
            self.M.leer_pm(p, ["MU01"])
        self.assertEqual(leidas, [["station_code"]])

    def test_lee_las_permitidas_sin_etpmon_y_tira_las_ignorables(self):
        d = self.M.leer_pm(self.fichero(["MA01", "MU01", "J01"]), ["MA01", "MU01"], ignorar=["J01"])
        self.assertEqual(list(d.station_code), ["MA01", "MU01"])
        self.assertNotIn("EtPMon", d)

    def test_listas_publicadas(self):
        st = self.M.listas()
        self.assertEqual(int(st.estudio.sum()), 251)
        self.assertEqual(sorted(st[~st.estudio].region.unique()), ["GAL"])
        self.assertNotIn("J01", st.index)
        self.assertIn("J01", self.M.ignorables())


@unittest.skipUnless(HAVE, "sin numpy, pandas o scikit-learn")
class Candidatos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.M = cargar("t15_modelos", "modelos")
        cls.R = cargar("t15_run", "run")
        cls.st = inventadas()
        cls.om = om_inventado(cls.st)
        cls.s, cls.clima = cls.R.montar(cls.st, cls.om)

    def test_bloques(self):
        self.assertEqual([self.M.n_bloques(n) for n in (90, 36, 29, 40, 56, 4)], [9, 4, 3, 4, 6, 2])
        self.assertEqual(self.s.bloque.nunique(), 26)
        self.assertTrue((self.s.bloque.str.split("-").str[0] == self.s.region).all())

    def test_el_bloque_no_entrena_nunca(self):
        for s in list(self.s.index)[::7]:
            bloque = set(self.s[self.s.bloque == self.s.bloque[s]].index)
            for c in self.M.CANDIDATOS:
                self.assertFalse(bloque & self.M.entrenamiento(c, s, self.s)[0], (c, s))

    def test_quien_entrena(self):
        s = self.s[self.s.region == "MU"].index[0]
        reg = lambda c: set(self.s.loc[list(self.M.entrenamiento(c, s, self.s)[0])].region)  # noqa: E731
        self.assertEqual(reg("M_AE"), {"Andalucia", "Extremadura"})
        self.assertEqual(reg("LOCAL"), {"MU"})
        self.assertEqual(reg("GRAN_ZONA"), {"MU", "CV"})
        self.assertEqual(len(self.M.entrenamiento("PARECIDAS", s, self.s)[0]), 60)
        self.assertEqual(self.M.entrenamiento("LOCAL", s, self.s)[1] == "menos de 20",
                         len(self.M.entrenamiento("LOCAL", s, self.s)[0]) < 20)

    def test_grupo_pequeno_usa_nacional(self):
        s = self.s.copy()
        uno = s.index[0]
        s["altura"] = 0
        s.loc[uno, "altura"] = 2
        clave, marca = self.M.entrenamiento("ALTURA", uno, s)
        self.assertEqual(marca, "usa NACIONAL")
        self.assertEqual(clave, self.M.entrenamiento("NACIONAL", uno, s)[0])

    def test_clima_pide_2017_2019(self):
        with self.assertRaises(SystemExit):
            self.M.medidas_clima(self.om[self.om.station_code != self.s.index[0]], list(self.s.index))

    def test_altura(self):
        self.assertEqual([self.M.grupo_altura(a) for a in (199.9, 200, 499.9, 500)], [0, 1, 1, 2])

    def test_cadena_entera(self):
        dias = pd.date_range("2017-01-02", "2026-03-01", freq="D")
        dias = dias[(dias.month <= 2)].strftime("%Y-%m-%d")          # enero y febrero: basta para semanas y anios
        ent = self.R.ficha_mstar()["entradas"]
        rng = np.random.default_rng(3)
        partes = []
        for s, r in self.s.iterrows():
            x = rng.uniform(0, 1, (len(dias), len(ent)))
            pm = 1 + x[:, 0] + (0.5 if r.region == "CV" else 0) + rng.normal(0, .05, len(dias))
            d = pd.DataFrame(x, columns=ent).assign(station_code=s, date=dias, region=r.region, ET0_PM_FAO56_V1=pm,
                                                    target_ok=True, IDW=pm + rng.normal(0, .1, len(dias)),
                                                    altitude_m=r.altitude_m)
            partes.append(d)
        ev = pd.concat(partes, ignore_index=True)
        p, _, n = self.R.predecir(self.s, ev, ajustar_=lambda X, y: Lineal().fit(X, y))
        self.assertTrue(np.isfinite(p[self.M.CANDIDATOS].to_numpy()).all())
        self.assertGreater(n, 26)
        out, met, _ = self.R.leer_resultados(p)
        self.assertIn(out["finalista"], self.M.ELEGIBLES)
        # CV tiene un salto propio de 0,5: su modelo debe ganar a M_AE y cumplir las tres
        self.assertEqual(out["P1"]["CV"]["lectura"], "conviene el modelo propio")
        self.assertTrue(out["adenda_1"]["CV"]["servir_local"])
        self.assertEqual(out["P1"]["MU"]["lectura"], "empatan")
        self.assertFalse(out["adenda_1"]["MU"]["servir_local"])
        self.assertEqual(out["P1"]["Andalucia"]["lectura"], "sin regla (se informa)")
        # segunda cuenta, con su propio codigo
        V = cargar("t15_verificar", "verificar")
        with tempfile.TemporaryDirectory() as tmp:
            p.to_csv(Path(tmp) / "pred.csv.gz", index=False, float_format="%.6f")
            (Path(tmp) / "interpretation.json").write_text(json.dumps(out), encoding="utf-8")
            V.main(["--work", tmp, "--res", tmp])
            self.assertTrue(json.loads((Path(tmp) / "segunda_cuenta.json").read_text())["coincide"])
            for fin in ("NACIONAL", "CLIMA", "ALTURA", "PARECIDAS"):
                f = self.R.congelar(self.s, ev, fin, self.clima, ["CV"], Path(tmp) / fin,
                                    ajustar_=lambda X, y: Lineal().fit(X, y))
                self.assertIn("CV", f["locales_adenda_1"])
                if fin != "PARECIDAS":
                    med = self.s.iloc[0]
                    nombre = self.R.asignar(f, altitude_m=med.altitude_m, medidas=med)
                    self.assertTrue((Path(tmp) / fin / nombre).exists())
                    if fin == "CLIMA":
                        self.assertEqual(nombre, f"finalista_clima_{int(med.clima)}.joblib")


@unittest.skipUnless(HAVE, "sin numpy, pandas o scikit-learn")
class Cobertura(unittest.TestCase):
    def test_faltan_dias_de_cv(self):
        M = cargar("t15_modelos", "modelos")
        dias = pd.date_range("2017-01-01", "2019-12-31").strftime("%Y-%m-%d")
        om = pd.concat([pd.DataFrame({"station_code": c, "date": dias, "x": 1.0}) for c in ("V01", "V02")])
        self.assertEqual(M.dias_incompletos(om, ["V01", "V02"], ["x"]), {})
        om.iloc[0, om.columns.get_loc("x")] = np.nan
        self.assertEqual(M.dias_incompletos(om, ["V01", "V02", "V03"], ["x"]), {"V01": 1, "V03": 1095})


@unittest.skipUnless(HAVE, "sin numpy, pandas o scikit-learn")
class Reglas(unittest.TestCase):
    def setUp(self):
        self.M = cargar("t15_modelos", "modelos")

    def test_p1(self):
        h = lambda d, a, b: {"delta_pts": d, "ic95": list(a), "ic90": list(b)}  # noqa: E731
        self.assertEqual(self.M.regla_p1(h(-0.6, (-1, -0.2), (-0.9, -0.3))), "conviene el modelo propio")
        self.assertEqual(self.M.regla_p1(h(-0.1, (-0.4, 0.2), (-0.3, 0.1))), "empatan")
        self.assertEqual(self.M.regla_p1(h(-0.6, (-1.5, 0.1), (-1.3, -0.1))), "no se puede decir")

    def test_p2_no_puede_ser_local(self):
        medias = {"M_AE": 1, "LOCAL": 0, "GRAN_ZONA": 0, "NACIONAL": 9, "CLIMA": 8, "ALTURA": 8, "PARECIDAS": 10}
        self.assertEqual(self.M.finalista(medias), "CLIMA")

    def test_semanas_incompletas_fuera(self):
        d = pd.DataFrame({"station_code": "X", "region": "MU", "pm": 1.0, "a": 1.5,
                          "date": pd.date_range("2018-01-01", periods=10).strftime("%Y-%m-%d")})
        w = self.M.semanas(d, ["a"])
        self.assertEqual(len(w), 1)
        self.assertAlmostEqual(self.M.mae_pct(w, "a"), 50.0)


if __name__ == "__main__":
    unittest.main()
