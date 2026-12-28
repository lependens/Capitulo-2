"""Estudio 10, parte C: regla, climatologia interpolada y cadena completa con datos inventados."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
HAVE = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn", "joblib"))
if HAVE:
    import numpy as np
    import pandas as pd
    spec = importlib.util.spec_from_file_location("t10_parte_c", ROOT / "studies/10_mas_regiones/parte_c.py")
    C = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(C)


@unittest.skipUnless(HAVE, "requiere numpy, pandas y scikit-learn")
class ParteC(unittest.TestCase):
    def reglas(self, raw=(1, 1, 1), hgb=(1, 1, 1), mez=(1, 1, 1), hgb_cand=0, h8=0, mez_idw=1, **mae):
        """(regla de la adenda 2, regla de la adenda 1) con los veredictos dados."""
        si = lambda x: {"cumple": bool(x)}  # noqa: E731
        h = {"por_region": {r: {"H10_6": si(raw[i]), "H10_7": si(hgb[i]), "MEZCLA_menos_CLIMA_IDW": si(mez[i])}
                            for i, r in enumerate(C.REGIONES)},
             "HGB_PL_candidato": si(hgb_cand), "H10_8": si(h8), "MEZCLA_menos_CLIMA_IDW": si(mez_idw)}
        m = {"RAW_AHC": 10.0, "HGB_PL": 8.0, "MEZCLA": 9.0, **mae}
        mae = {k: m for k in ["todas"] + C.REGIONES}
        return (C.regla(h, mae, {x: dict.fromkeys(C.REGIONES, False) for x in C.CONTRA_IDW}),
                C.regla_adenda_1(h, mae))

    def estados(self, r):
        return [r["por_region"][x]["regla"] for x in C.REGIONES]

    def test_si_se_sirve_RAW_AHC_no_cambia_nada(self):
        for raw in ((1, 1, 1), (1, 0, 1), (0, 0, 0)):
            n, v = self.reglas(raw=raw)
            self.assertEqual(n["E1_metodo_servido"], "RAW_AHC")
            self.assertEqual(self.estados(n), ["E2" if x else "E3" for x in raw])
            self.assertEqual(C.diferencias(n, v), [])
            self.assertTrue(n["por_region"]["CV"]["D5_avisar_climatologia_propia"])

    def test_caso_1_mezcla_peor_que_la_media_de_alrededor(self):
        """La mezcla gana a RAW_AHC pero no a CLIMA_IDW: antes se servia; ahora no."""
        n, v = self.reglas(raw=(0, 0, 0), mez=(0, 0, 0), h8=1, mez_idw=0)
        self.assertEqual((v["D4_metodo_servido"], n["E1_metodo_servido"]), ("MEZCLA", "RAW_AHC"))
        self.assertEqual(self.estados(n), ["E3"] * 3)
        self.assertEqual(C.diferencias(n, v), ["metodo servido: RAW_AHC en vez de MEZCLA"])

    def test_caso_2_se_juzga_el_modelo_servido(self):
        """Se sirve HGB_PL, que gana a CLIMA_IDW aunque RAW_AHC no: antes seguia experimental; ahora no."""
        n, v = self.reglas(raw=(0, 0, 0), hgb=(1, 1, 1), hgb_cand=1)
        self.assertEqual((v["D4_metodo_servido"], n["E1_metodo_servido"]), ("HGB_PL", "HGB_PL"))
        self.assertEqual(set(v["estado_por_region"].values()), {"experimental"})
        self.assertEqual(self.estados(n), ["E2"] * 3)
        self.assertTrue(n["E4_se_cumple_en_las_tres"])
        self.assertEqual(len(C.diferencias(n, v)), 4)            # las tres regiones y Andalucia y Extremadura
        # y al reves: RAW_AHC ganaba, pero lo servido no gana en una region
        n, v = self.reglas(raw=(1, 1, 1), hgb=(1, 0, 1), hgb_cand=1)
        self.assertEqual(self.estados(n), ["E2", "E3", "E2"])
        self.assertEqual(n["E1_metodo_servido"], "HGB_PL")       # E3: no se cambia de metodo para aprobar
        self.assertFalse(n["E4_se_cumple_en_las_tres"])

    def test_dos_candidatos_el_de_menor_error(self):
        self.assertEqual(self.reglas(hgb_cand=1, h8=1)[0]["E1_metodo_servido"], "HGB_PL")
        self.assertEqual(self.reglas(hgb_cand=1, h8=1, MEZCLA=7.0)[0]["E1_metodo_servido"], "MEZCLA")
        self.assertEqual(self.reglas(hgb_cand=1, h8=1, mez_idw=0, MEZCLA=7.0)[0]["E1_metodo_servido"], "HGB_PL")

    def test_solida_exige_los_tres_esquemas(self):
        c = {"estaciones_ic": {"ic95": [-2, -1]}, "jerarquico": {"ic95": [-2, -1]}, "semana_red": {"ic95": [-2, 0.1]}}
        self.assertFalse(C.solida(c))
        self.assertTrue(C.solida(c, C.DOS))                    # H10_4: thresholds_v10.json solo pide dos

    def test_catalogo_y_entrenamiento(self):
        self.assertEqual((len(C.las_126()), len(C.parte_c())), (126, 118))
        c = C.parte_c()[0]
        d = pd.DataFrame({"station_code": [c, "SE02", "SE02"], "date": ["2024-06-01", "2024-06-01", "2025-06-01"],
                          "lead_days": 1, "pm": 5.0, "entradas_ok": True})
        tr = C.A.filas_entrenamiento(d, C.GRUPO_C, 1)
        self.assertEqual(list(tr.station_code + tr.date), ["SE022024-06-01"])      # ni la parte C ni 2025

    def test_climatologia_interpolada(self):
        s, t, u = C.las_126()[:3]
        clim = pd.DataFrame({s: [9.0, 9.0], t: [2.0, np.nan], u: [4.0, 4.0]}, index=[1, 2])
        d = C.A.distancias()
        a, b = d[(s, t)] ** -2, d[(s, u)] ** -2
        r = C.clima_idw(clim, [s])[s]
        self.assertAlmostEqual(r[1], (2 * a + 4 * b) / (a + b))                    # nunca la propia
        self.assertAlmostEqual(r[2], 4.0)                                          # la que no tiene dato no pesa
        self.assertAlmostEqual(C.clima_idw(clim, [s], lambda x, y: y == t)[s][1], 4.0)

    def cadena(self, caso, ajuste):
        st = C.estaciones()
        cod = C.las_126()[::9] + [x for r in C.REGIONES for x in st.index[st.region == r][:4]]
        with tempfile.TemporaryDirectory() as t:
            C.simular(t, caso, codigos=cod, desde_clima="2016-01-01")
            with self.assertRaises(SystemExit):
                C.cmd_calcular(t, C.RES)                         # lo simulado no entra en el estudio
            with mock.patch.object(C.A.R, "fit_predict", ajuste):
                C.cmd_calcular(t, Path(t) / "res", reps=200)
            return json.loads((Path(t) / "res/c_interpretation.json").read_text(encoding="utf-8"))

    @staticmethod
    def media(X, y, Xp):
        return np.full(len(Xp), float(np.mean(y))), 0

    @staticmethod
    def hgb(X, y, Xp):
        from sklearn.ensemble import HistGradientBoostingRegressor
        m = HistGradientBoostingRegressor(max_iter=80, early_stopping=False, random_state=0, max_leaf_nodes=15)
        return C.A.lm.clip_negative(m.fit(X, y).predict(Xp))

    def test_cadena_prevision_buena(self):
        r = self.cadena("bueno", self.media)
        self.assertTrue(r["procedencia"]["simulado"])
        self.assertEqual((r["cuentas"]["estaciones"], r["cuentas"]["estaciones_que_entrenan"]), (12, 14))
        self.assertEqual(r["regla"]["E1_metodo_servido"], "RAW_AHC")
        self.assertTrue(r["regla"]["E4_se_cumple_en_las_tres"])
        self.assertNotIn("E4_error_semanal_pct", r["regla"])     # con datos inventados no se mezcla nada real
        self.assertEqual(r["regla_adenda_1_informada"]["que_cambia_con_la_adenda_2"], [])

    def test_cadena_caso_1_prevision_inutil(self):
        r = self.cadena("inutil", self.media)
        self.assertEqual(r["regla_adenda_1_informada"]["D4_metodo_servido"], "MEZCLA")
        self.assertEqual(r["regla"]["E1_metodo_servido"], "RAW_AHC")
        self.assertEqual({x["regla"] for x in r["regla"]["por_region"].values()}, {"E3"})

    def test_cadena_caso_2_fallo_no_lineal(self):
        r = self.cadena("no_lineal", self.hgb)
        self.assertEqual(r["regla"]["E1_metodo_servido"], "HGB_PL")
        self.assertEqual({x["regla"] for x in r["regla"]["por_region"].values()}, {"E2"})
        self.assertEqual(set(r["regla_adenda_1_informada"]["estado_por_region"].values()), {"experimental"})


if __name__ == "__main__":
    unittest.main()
