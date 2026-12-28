"""Estudio 06.4, fase B: modelos congelados, emisiones, seguimiento y lectura, con datos inventados."""
import importlib.util
import json
import sys
import tempfile
import unittest
import urllib.parse
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    import numpy as np
    import pandas as pd
    import sklearn
    spec = importlib.util.spec_from_file_location("estudio064_fase_b", ROOT / "studies/06_4_prevision_peninsula/fase_b.py")
    B = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(B)
    from openmeteo_et0 import store
    HAY = sklearn.__version__ == "1.9.1"
except ImportError:
    HAY = False


def respuesta(emision, et0, dias=8):
    """Un punto con el formato de la web: 7 dias pasados y `dias` desde hoy. et0(fecha) -> mm."""
    f = [date.fromisoformat(emision) + timedelta(days=i) for i in range(-7, dias)]
    n = len(f)
    return {"elevation": 1.0,
            "daily": {"time": [x.isoformat() for x in f], "et0_fao_evapotranspiration": [et0(x) for x in f],
                      "temperature_2m_max": [15.0] * n, "temperature_2m_min": [5.0] * n,
                      "shortwave_radiation_sum": [9.0] * n, "wind_speed_10m_max": [4.0] * n, "precipitation_sum": [0.0] * n},
            "hourly": {"time": [f"{x}T{h:02d}:00" for x in f for h in range(24)],
                       "relative_humidity_2m": [70.0] * 24 * n, "wind_speed_10m": [2.0] * 24 * n}}


def guardar(raw, emision, codigos, et0, hora=12, dia=0, dias=8, lote="estaciones0"):
    st = B.A.estaciones().loc[codigos]
    q = {"latitude": ",".join(f"{x:.4f}" for x in st.latitude_deg), "longitude": ",".join(f"{x:.4f}" for x in st.longitude_deg_derived)}
    now = datetime.combine(date.fromisoformat(emision) + timedelta(days=dia), datetime.min.time(), timezone.utc).replace(hour=hora)
    cuerpo = json.dumps([respuesta(emision, lambda f, k=k: et0(k, f), dias) for k in range(len(codigos))]).encode()
    store.save_raw("forecast_rejilla_peninsula", lote, emision, "https://x/v1/forecast?" + urllib.parse.urlencode(q, safe=","),
                   cuerpo, raw_dir=raw, now=now)


def pm_csv(d, codigos, desde, hasta, valor):
    f = pd.date_range(desde, hasta).strftime("%Y-%m-%d")
    pd.DataFrame([(s, x, valor, "PASS") for s in codigos for x in f],
                 columns=["station_code", "date", "ET0_PM_FAO56_V1", "quality_status"]).to_csv(d / "ref.csv", index=False)


@unittest.skipUnless(HAY, "requiere numpy, pandas y scikit-learn 1.9.1")
class CongeladosTests(unittest.TestCase):
    def test_manifiesto_completo_y_sha(self):
        man = json.loads((B.MODELOS / "manifest.json").read_text(encoding="utf-8"))
        hgb, ahc, propia, idw = B.congelados()                         # comprueba todos los SHA256
        self.assertEqual(set(hgb), {(g, L) for g in range(10) for L in range(1, 8)})
        self.assertLessEqual(max(m["hasta"] for m in man["HGB_PL"]), "2024-12-31")
        self.assertLess(man["reproduce_fase_A_dif_max_mm"], 6e-5)
        self.assertEqual((propia.shape, idw.shape), ((366, 126), (366, 126)))
        self.assertEqual((len(ahc["sin_estacion"]), len(ahc["sin_grupo"])), (126, 10))

    def test_clima_idw_no_usa_la_propia_estacion(self):
        _, _, propia, idw = B.congelados()
        s, d = "CO02", B.A.distancias()
        o = [t for t in propia.columns if t != s]
        w = np.array([d[(s, t)] ** -2 for t in o])
        np.testing.assert_allclose(idw[s], (propia[o] * w).sum(axis=1) / w.sum(), atol=1e-4)


@unittest.skipUnless(HAY, "requiere numpy, pandas y scikit-learn 1.9.1")
class ReferenciaBTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s = importlib.util.spec_from_file_location("estudio064_referencia_b", B.HERE / "referencia_b.py")
        cls.Rb = importlib.util.module_from_spec(s)
        s.loader.exec_module(cls.Rb)

    def test_control_superado(self):
        c = json.loads((B.HERE / "results/fase_b/control_pm.json").read_text(encoding="utf-8"))
        self.assertTrue(c["pasa"])
        self.assertEqual(c["octubre_2026_frente_al_06"]["dif_max_mm"], 0.0)

    def test_crudos_ultima_captura_completa_sin_exigir_etpmon(self):
        col = ("run_id,captura_utc,estacion,consulta,fecha_civil,fecha_raw,TempMedia,TempMax,HorMinTempMax,TempMin,HorMinTempMin,"
               "HumedadMedia,HumedadMax,HorMinHumMax,HumedadMin,HorMinHumMin,VelViento,DirViento,VelVientoMax,HorMinVelMax,"
               "DirVientoVelMax,Radiacion,Precipitacion,TempSuelo1,TempSuelo2,EtPMon,PePMon,extra_json").split(",")

        def fila(cap, tmax, estacion="SE15"):
            v = dict.fromkeys(col, "1")
            v.update(captura_utc=cap, estacion=estacion, fecha_civil="2027-01-05", TempMax=tmax, EtPMon="")
            return ",".join(v[c] for c in col)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "2027-01-09.csv").write_text("\n".join([",".join(col), fila("2027-01-05T20:00:00Z", "99"),   # el mismo dia: no
                                                          fila("2027-01-06T02:00:00Z", "10"), fila("2027-01-09T02:00:00Z", "11"),
                                                          fila("2027-01-09T03:00:00Z", ""),                     # incompleta: no
                                                          fila("2027-01-09T02:00:00Z", "12", "IB01")]) + "\n")
            self.Rb.crudos(t / "o", t)
            r = pd.read_csv(t / "o/SE15_datos_completos.csv")
            self.assertEqual((len(r), r.TempMax[0]), (1, 11))
            self.assertFalse((t / "o/IB01_datos_completos.csv").exists())

    def test_sin_capturas_del_periodo_no_escribe(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertIsNone(self.Rb.cmd_calcular(Path(t), "2099-01-01", Path(t) / "o"))
            self.assertFalse((Path(t) / "o").exists())


@unittest.skipUnless(HAY, "requiere numpy, pandas y scikit-learn 1.9.1")
class CadenaBTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = Path(t.name)
        (self.t / "ref").mkdir()
        self.kv = {"referencia": self.t / "ref", "capturas": self.t / "nada"}

    def test_emision_estaciones_horizontes_y_primera_del_dia(self):
        c = ["SE15", "AL01"]                                           # orden distinto del alfabetico
        guardar(self.t, "2027-01-10", c, lambda k, f: 1.0 + k, hora=6)
        guardar(self.t, "2027-01-10", c, lambda k, f: 9.0, hora=12)    # segunda del dia: se ignora
        guardar(self.t, "2027-01-11", c, lambda k, f: 9.0, dia=1)      # hecha al dia siguiente: no vale
        e = B.leer_emisiones(self.t)
        self.assertEqual(set(e.issue_date), {"2027-01-10"})
        self.assertEqual(sorted(set(e.lead_days)), list(range(1, 8)))
        self.assertEqual(e.groupby("station_code").et0_om_mm.first().to_dict(), {"SE15": 1.0, "AL01": 2.0})
        p = B.predecir(e)
        self.assertFalse(p[B.METODOS].isna().any().any())
        np.testing.assert_allclose(p.MEZCLA, (p.RAW_AHC + p.CLIMA_IDW) / 2)

    def test_seguimiento_estados_y_cuenta(self):
        c = ["AL01", "SE15"]
        guardar(self.t, "2027-01-03", c, lambda k, f: 2.0)
        guardar(self.t, "2027-01-10", c, lambda k, f: 2.0, dias=7)     # sin D+7
        guardar(self.t, "2027-01-17", c, lambda k, f: 2.0)
        pm_csv(self.t / "ref", c, "2027-01-04", "2027-01-20", 1.6)
        r = B.seguimiento(date(2027, 1, 25), raw_dir=self.t, out=self.t / "o", **self.kv)
        self.assertEqual([x["estado"] for x in r], ["cerrada", "sin_prevision", "pendiente"])
        self.assertEqual((r[0]["semana"], r[0]["mae_pct_RAW"], r[0]["suma_real_media_mm"]), ("2027-01-04", 25.0, 11.2))
        self.assertFalse([k for x in r for k in x if "CLIMA" in k or "MEZCLA" in k])   # B6: eso, solo en la lectura
        self.assertEqual(len(B.seguimiento(date(2027, 1, 10), raw_dir=self.t, out=self.t / "o", **self.kv)), 0)

    def test_pm_manda_sobre_etpmon(self):
        cap = self.t / "cap"
        cap.mkdir()
        (cap / "2027-01-07.csv").write_text("captura_utc,estacion,fecha_civil,EtPMon,Precipitacion\n"
                                            "a,AL01,2027-01-05,1.0,0\na,AL01,2027-01-06,1.1,0\na,SE15,2027-01-06,1.2,0\n")
        pm_csv(self.t / "ref", ["AL01"], "2027-01-06", "2027-01-06", 3.0)
        v = B.verdad("2027-01-04", referencia=self.t / "ref", capturas=cap)
        self.assertEqual(set(v.station_code), {"AL01"})        # SE15: dia ya cubierto por la PM y sin PM -> sin verdad
        v = v.set_index("date")
        self.assertEqual(v.pm.to_dict(), {"2027-01-05": 1.0, "2027-01-06": 3.0})
        self.assertEqual(v.fuente.to_dict(), {"2027-01-05": "EtPMon SIAR", "2027-01-06": "PM_FAO56_V1"})

    def test_lectura_se_niega_antes_de_tiempo(self):
        with self.assertRaisesRegex(SystemExit, "no ha llegado"):
            B.lectura("2027-03-31", date(2027, 3, 31), raw_dir=self.t, **self.kv)
        with self.assertRaisesRegex(SystemExit, "cortes"):
            B.lectura("2027-02-28", date(2027, 6, 1), raw_dir=self.t, **self.kv)

    def _pred(self, errores, desde="2026-12-28", dias=150):
        rng, st, filas = np.random.default_rng(0), list(B.A.estaciones().index[:12]), []
        em = pd.date_range(desde, periods=dias)
        b = pd.DataFrame([(s, e, L) for s in st for e in em for L in range(1, 8)], columns=["station_code", "e", "lead_days"])
        b["date"] = (b.e + pd.to_timedelta(b.lead_days, "D")).dt.strftime("%Y-%m-%d")
        b["issue_date"] = b.e.dt.strftime("%Y-%m-%d")
        for m in B.METODOS:
            b[m] = 3 + errores.get(m, .5) + rng.normal(0, .05, len(b))
        v = b[["station_code", "date"]].drop_duplicates().assign(pm=3.0, fuente="EtPMon SIAR")
        return b.drop(columns="e"), v

    def test_lectura_hipotesis_corte_y_caracter(self):
        p, v = self._pred({"RAW_AHC": .3, "RAW_AHC_GRUPO": .6, "CLIMA_IDW": .5, "HGB_PL": .7, "MEZCLA": .2, "CLIMA": .5})
        r = B.analizar(p, v, "2027-03-31", reps=100)
        h = {k: x["cumple"] for k, x in r["hipotesis"].items()}
        self.assertEqual(h, {"H64_1": False, "H64_2": False, "H64_3": True, "H64_4": True, "H64_5": False, "H64_6": True})
        # emisiones del 4 de enero al 24 de marzo (la ultima con D+7 dentro del corte)
        self.assertEqual(r["semanas"], 12 * ((date(2027, 3, 24) - date(2027, 1, 4)).days + 1))
        self.assertIn("no decide", r["caracter"])
        # la mezcla gana con solidez, pero por menos de 0,5 puntos
        q = p.assign(MEZCLA=p.RAW_AHC - .01)
        x = B.analizar(q, v, "2027-03-31", reps=100)["hipotesis"]["H64_6"]
        self.assertEqual((x["solida"], x["cumple"]), (True, False))

    def test_veredicto_solo_con_pm(self):
        p, v = self._pred({}, "2027-10-01", 70)
        self.assertIn("PROVISIONAL", B.analizar(p, v, "2027-11-30", reps=50)["caracter"])
        self.assertEqual(B.analizar(p, v.assign(fuente="PM_FAO56_V1"), "2027-11-30", reps=50)["caracter"], "VEREDICTO")


if __name__ == "__main__":
    unittest.main()
