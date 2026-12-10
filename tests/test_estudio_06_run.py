"""Estudio 06, fase 5 (run.py) con datos sinteticos: particiones, cohortes, media_wd, hipotesis y decision."""
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn"))


def synthetic(d: Path, n_st=8, seed=0):
    import numpy as np
    import pandas as pd
    rng = np.random.default_rng(seed)
    codes = [f"SE{i:02d}" if i < 6 else f"BA{i:02d}" for i in range(n_st)]
    lat = 37.0 + np.linspace(0, 1.6, n_st)
    lon = -6.0 + np.linspace(0, 1.4, n_st) * ((np.arange(n_st) % 2) * 2 - 1) * 0.5
    alt = np.linspace(20, 700, n_st)
    dates = pd.date_range("2004-01-01", "2026-10-31").strftime("%Y-%m-%d")
    doy = pd.to_datetime(dates).dayofyear.to_numpy()
    ref, inp, om, ag = [], [], [], []
    for i, c in enumerate(codes):
        base = 3.5 + 2.5 * np.sin(2 * np.pi * (doy - 100) / 365.25) + 0.002 * alt[i]
        pm = np.maximum(0, base + 0.4 * rng.normal(size=len(dates)))
        pm[rng.random(len(dates)) < 0.03] = np.nan
        ref.append(pd.DataFrame({"station_code": c, "date": dates, "ET0_PM_FAO56_V1": pm, "ET0_HS_RA_V1": pm,
                                 "ET0_VALIANTZAS_V1": pm, "ET0_HG_RS_V1": pm, "EtPMon": pm,
                                 "evaluated_PM": 1, "quality_status": "PASS", "observation_status": "OBSERVED"}))
        t = 15 + 10 * np.sin(2 * np.pi * (doy - 110) / 365.25)
        inp.append(pd.DataFrame({"station_code": c, "date": dates, "TempMax": t + 6, "TempMin": t - 6,
                                 "TempMedia": t, "HumedadMax": 90.0, "HumedadMin": 40.0, "HumedadMedia": 65.0,
                                 "VelViento": 2.0, "Radiacion": 18 + 8 * np.sin(2 * np.pi * (doy - 80) / 365.25),
                                 "quality_status": "PASS"}))
        o = pm * 1.1 + 0.3 * rng.normal(size=len(dates))
        om.append(pd.DataFrame({"station_code": c, "date": dates, "product": "archive", "et0_om_mm": np.nan_to_num(o, nan=3),
                                "tmax_c": t + 5, "tmin_c": t - 5, "shortwave_sum_mj_m2": 18.0, "wind10_max_ms": 5.0,
                                "wind10_mean_ms": 3.0, "rh_max_pct": 88.0, "rh_min_pct": 42.0, "rh_mean_pct": 64.0,
                                "rh_hours": 24, "api_elevation_m": alt[i], "fetched_at_utc": "x"}))
        ag.append(pd.DataFrame({"station_code": c, "date": dates, "et0_ag_mm": np.nan_to_num(pm, nan=3) + 0.2,
                                "tmax_ag_c": t + 5, "tmin_ag_c": t - 5, "rs_ag_mj_m2": 18.0, "wind10_ag_ms": 3.0,
                                "vp_ag_hpa": 12.0}))
    d.mkdir(parents=True, exist_ok=True)
    pd.concat(ref).to_csv(d / "reference_ae.csv", index=False)
    pd.concat(inp).to_csv(d / "siar_inputs_ae.csv", index=False)
    pd.concat(om).to_csv(d / "openmeteo_archive.csv", index=False)
    pd.concat(ag).to_csv(d / "agera5.csv", index=False)
    st = pd.DataFrame({"station_code": codes, "latitude_deg": lat, "longitude_deg_derived": lon, "altitude_m": alt,
                       "region": ["Andalucia" if c.startswith("SE") else "Extremadura" for c in codes]})
    st.to_csv(d / "estaciones.csv", index=False)
    ter = pd.DataFrame({"station_code": codes, "alt_rel_m": rng.normal(size=n_st), "pendiente_deg": 1.0,
                        "orient_sin": 0.0, "orient_cos": 1.0, "tpi_1km": 0.0, "tpi_5km": 1.0, "tpi_20km": 2.0,
                        "log1p_costa_km": np.linspace(1, 5, n_st)})
    ter.to_csv(d / "terreno.csv", index=False)
    pd.DataFrame({"station_code": codes, "ndvi_verano_1km": np.linspace(0.2, 0.7, n_st), "ndvi_verano_5km": 0.3,
                  "frac_verde_1km": np.linspace(0, 0.9, n_st), "frac_verde_5km": 0.2}).to_csv(d / "riego.csv", index=False)
    e5 = pd.concat(om)[["station_code", "date", "et0_om_mm", "tmax_c", "tmin_c", "shortwave_sum_mj_m2",
                        "wind10_mean_ms", "wind10_max_ms", "rh_max_pct", "rh_min_pct", "rh_mean_pct"]]
    e5 = e5.rename(columns={"et0_om_mm": "et0_mm"})
    for h in (6, 9, 12, 15, 18):
        e5[f"rh{h:02d}_pct"] = 60.0
    e5["grid_lat"], e5["grid_lon"], e5["fetched_at_utc"], e5["n_hours"], e5["cota_celda_m"] = 37.0, -6.0, "x", 24, 10.0
    e5.to_csv(d / "era5_h_d.csv", index=False)
    st[["station_code"]].to_csv(d / "estaciones_incluidas.csv", index=False)
    st[["station_code"]].iloc[[0, 3, 7]].to_csv(d / "subconjunto_radio.csv", index=False)
    return codes


@unittest.skipUnless(HAVE, "requiere numpy, pandas y scikit-learn")
class Run06Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = Path(cls.tmp.name)
        cls.codes = synthetic(base / "data")
        os.environ["E06_DATA"], os.environ["E06_RES"] = str(base / "data"), str(base / "res")
        sys.modules.pop("estudio06_run", None)
        spec = importlib.util.spec_from_file_location("estudio06_run", ROOT / "studies/06_andalucia_extremadura/run.py")
        cls.m = importlib.util.module_from_spec(spec)
        sys.modules["estudio06_run"] = cls.m
        spec.loader.exec_module(cls.m)
        from sklearn.linear_model import Ridge
        cls.m.fit_predict = lambda params, X, y, Xp: Ridge(alpha=1.0).fit(X, y).predict(Xp)  # rapido
        cls.m.N_GROUPS = 3

    @classmethod
    def tearDownClass(cls):
        for k in ("E06_DATA", "E06_RES"):
            os.environ.pop(k, None)
        sys.modules.pop("estudio06_run", None)
        cls.tmp.cleanup()

    def test_1_folds_respect_radius(self):
        r = self.m
        folds = r.build_folds()
        self.assertEqual(sum(f["r"] == 0 for f in folds), len(self.codes))
        self.assertEqual(sum(f["r"] > 0 for f in folds), 3 * len(r.RADII))
        d = r.dist()
        for f in folds:
            self.assertNotIn(f["test"], f["train"])
            if f["r"]:
                self.assertTrue(all(d[(f["test"], s)] >= f["r"] for s in f["train"]))
                self.assertEqual(f["models"], ["HGB_S0"])
        self.assertIn("HGB_TERRENO", folds[0]["models"])

    def test_1b_adenda4_rejects_bajo_plastico(self):
        r = self.m
        orig = r.excluded_a4
        try:
            r.excluded_a4 = lambda: {"SE00"}
            r.included.cache_clear()
            with self.assertRaises(ValueError):
                r.included()
        finally:
            r.excluded_a4 = orig
            r.included.cache_clear()

    def test_2b_hier_boot_and_weekly(self):
        import numpy as np
        import pandas as pd
        r = self.m
        rng = np.random.default_rng(1)
        dates = pd.date_range("2020-01-06", "2021-12-26").strftime("%Y-%m-%d")
        d = pd.concat([pd.DataFrame({"station_code": s, "date": dates, "pm": 3 + rng.normal(size=len(dates))})
                       for s in ("A", "B", "C", "D")], ignore_index=True)
        d["x"], d["y"] = d.pm + 0.1, d.pm + rng.normal(0, 0.5, len(d))
        hb = r.hier_boot(d, "x", "y", n_boot=200)
        self.assertLess(hb["delta"], 0)
        self.assertLess(hb["ic95"][1], 0)
        w = r.weekly_mae_delta_ci(d, "x", "y")
        wk = d.assign(s=pd.to_datetime(d.date).dt.to_period("W-SUN")).groupby(["station_code", "s"]).pm.sum()
        self.assertAlmostEqual(w["mae_sem_pct_a"], 100 * 0.7 / wk.mean(), places=6)   # 7 dias x 0,1 mm
        self.assertEqual(w["semanas"], 4 * 103)

    def test_2_wd_weight(self):
        import numpy as np
        w = self.m.wd_weight(np.array([5, 25, 87.5, 150, 300]), 25, 150)
        self.assertEqual(w.tolist(), [0.5, 0.5, 0.75, 1.0, 1.0])
        self.assertEqual(self.m.wd_weight(np.array([40, 60]), 50, 50).tolist(), [0.5, 1.0])

    def test_3_pipeline_end_to_end(self):
        import pandas as pd
        r = self.m
        sel = r.cmd_select()
        self.assertIn(sel["hgb_params"], r.lm.GRIDS["HGB"])
        self.assertIn(sel["media_wd"]["d0_km"], r.D0_GRID)
        self.assertEqual(len(set(sel["grupos"].values())), 3)
        r.cmd_fit([], [], 1, None, False)
        self.assertEqual(len(list(r.CELLS.glob("*.json.gz"))),
                         len(self.codes) * (len(r.R0_MODELS) - 1) + 3 * len(r.RADII))  # sin HGB_S0_2000
        c17 = json.loads(__import__("gzip").open(r.cell_path("R0_SE00", "HGB_S0_2017"), "rt").read())
        c04 = json.loads(__import__("gzip").open(r.cell_path("R0_SE00", "HGB_S0"), "rt").read())
        self.assertLess(c17["n_train"], c04["n_train"] / 4)
        out = r.cmd_report()
        self.assertEqual(set(out["hipotesis"]), {"H6_1", "H6_2", "H6_3", "H6_4", "H6_5"})
        self.assertEqual([x["regla"] for x in out["decision_servicio"]], [1, 2, 3, 4, 5])
        cur = pd.read_csv(r.RES / "curva_radio.csv")
        n = cur[cur.method == "HGB_S0"].groupby("r_km").n.first()
        self.assertEqual(n.nunique(), 1)                       # mismas filas en todos los r
        self.assertGreater(out["cohorte"]["r0_TEST"], 0)
        js = json.loads((r.RES / "interpretation.json").read_text())
        self.assertIsNone(js["informativo"]["HGB_S0_2000_vs_HGB_S0"])  # sin datos 2000-2003
        inf = js["informativo"]
        for k in ("I1_HGB_S0_E5_vs_HGB_S0", "I1_media_E5_vs_media", "I2_HGB_S0_2017_vs_HGB_S0",
                  "I3_HGB_S0_RIEGO_vs_HGB_S0", "I3_HGB_TERRENO_RIEGO_vs_HGB_TERRENO"):
            self.assertIsNotNone(inf[k], k)
        self.assertEqual(inf["I1_estaciones_donde_E5_pierde"]["de"], len(self.codes))
        self.assertIn("HGB_S0", inf["I4_sesgo_por_estacion"])
        w = pd.read_csv(r.RES / "error_semanal.csv")
        self.assertIn("media_E5", set(w.method))
        self.assertTrue((w.semanas_estacion > 0).all())
        self.assertTrue({"mae_mm", "mae_rel_pct"} <= set(w.columns))
        self.assertIn("informativo_sin_J01", js)
        m = pd.read_csv(r.RES / "metrics.csv")
        self.assertIn("r0_TEST_sin_J01", set(m.scope))
        sa = js["post_hoc_HGB_S0_sin_altitud"]
        self.assertNotIn("omitido", sa)
        self.assertTrue(sa["por_altitud"])
        pv = js["post_hoc_PM_VIENTO"]
        self.assertNotIn("omitido", pv, pv)
        self.assertEqual(pv["n_estaciones"], len(self.codes))
        self.assertEqual(len(pv["rmse_HGB_S0_menos_PM_VIENTO_jackknife"]["ic95"]), 2)
        self.assertIn("delta_pts", pv["semanal_HGB_S0_menos_PM_VIENTO"])
        sens = js["post_hoc_sensibilidad_H6"]
        h = sens["H6_1_media_vs_HGB_S0"]
        self.assertAlmostEqual(h["jerarquico"]["delta"], h["principal_bloques"]["delta"], places=6)
        self.assertIn("cambia_con_jerarquico", h["veredicto"])
        if importlib.util.find_spec("statsmodels"):
            self.assertIn("efecto_mm_semana", h["mixto_semanal"])
        dj = js["post_hoc_HGB_S0_sin_J01_entrenamiento"]
        self.assertAlmostEqual(dj["global"]["delta"], 0.0, places=9)   # sin J01 en los datos: mismo entrenamiento
        sb = js["post_hoc_servicio_baleares"]
        self.assertTrue("omitido" in sb or sb["n"] > 0, sb)
        import sklearn
        if sklearn.__version__ == "1.9.1":
            self.assertNotIn("omitido", sb)
        if "omitido" not in sb:
            t = pd.read_csv(r.RES / "post_hoc_servicio_baleares.csv")
            self.assertIn("SERVICIO_BALEARES", set(t.method))
            self.assertTrue(any(x.startswith("altitud") for x in t.scope))
            self.assertIn("semanal_mae_rel_pct", t.columns)


if __name__ == "__main__":
    unittest.main()
