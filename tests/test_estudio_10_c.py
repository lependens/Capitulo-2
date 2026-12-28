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
    def regla(self, h6=(True, True, True), h8=False, hgb=False, **mae):
        m = {"RAW_AHC": 10.0, "HGB_PL": 8.0, "MEZCLA": 9.0, **mae}
        return C.regla(dict(zip(C.REGIONES, h6)), h8, hgb, {k: m for k in ["todas"] + C.REGIONES},
                       {x: dict.fromkeys(C.REGIONES, False) for x in ("RAW_AHC", "HGB_PL", "MEZCLA")})

    def test_regla(self):
        r = self.regla()
        self.assertEqual(r["D4_metodo_servido"], "RAW_AHC")
        self.assertTrue(r["D3_hallazgo_confirmado"])
        self.assertTrue(r["por_region"]["CV"]["D5_avisar_climatologia_propia"])
        self.assertEqual(self.regla(h8=True)["D4_metodo_servido"], "MEZCLA")
        self.assertEqual(self.regla(hgb=True)["D4_metodo_servido"], "HGB_PL")
        self.assertEqual(self.regla(h8=True, hgb=True)["D4_metodo_servido"], "HGB_PL")
        self.assertEqual(self.regla(h8=True, hgb=True, MEZCLA=7.0)["D4_metodo_servido"], "MEZCLA")
        r = self.regla(h6=(True, False, True))
        self.assertEqual([r["por_region"][x]["regla"] for x in C.REGIONES], ["D1", "D2", "D1"])
        self.assertFalse(r["D3_hallazgo_confirmado"])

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

    def test_de_principio_a_fin(self):
        """Datos inventados en pocas estaciones: la salida simulada no entra en el estudio y la regla sale."""
        st = C.estaciones()
        cod = C.las_126()[::9] + [x for r in C.REGIONES for x in st.index[st.region == r][:4]]
        rapido = lambda X, y, Xp: (np.full(len(Xp), float(np.mean(y))), 0)  # noqa: E731
        with tempfile.TemporaryDirectory() as t:
            C.simular(t, "bueno", codigos=cod, desde_clima="2016-01-01")
            with self.assertRaises(SystemExit):
                C.cmd_calcular(t, C.RES)
            with mock.patch.object(C.A.R, "fit_predict", rapido):
                r = C.cmd_calcular(t, Path(t) / "res", reps=100)
            self.assertTrue(r["procedencia"]["simulado"])
            self.assertEqual(r["cuentas"]["estaciones"], 12)
            self.assertEqual(r["cuentas"]["estaciones_que_entrenan"], 14)
            self.assertTrue(r["regla"]["D3_hallazgo_confirmado"])
            self.assertEqual(r["regla"]["D4_metodo_servido"], "RAW_AHC")
            j = json.loads((Path(t) / "res/c_interpretation.json").read_text(encoding="utf-8"))
            self.assertEqual(set(j["regla"]["por_region"]), set(C.REGIONES))


if __name__ == "__main__":
    unittest.main()
