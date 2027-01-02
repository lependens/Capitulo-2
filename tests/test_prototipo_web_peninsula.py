"""Peninsula del prototipo web: descarga simulada (sin red), calculo, registro, pagina y marcador."""
import csv
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

try:
    import importlib.util
    _spec = importlib.util.spec_from_file_location("prototipo_semanal_peninsula", ROOT / "prototipo_web/semanal_peninsula.py")
    P = importlib.util.module_from_spec(_spec)
    sys.modules["prototipo_semanal_peninsula"] = P
    _spec.loader.exec_module(P)
    S = P.S
    from openmeteo_et0 import store
    import sklearn  # noqa: F401
    HAY = True
except Exception:  # noqa: BLE001
    HAY = False

F = date(2026, 12, 17)


def plantilla():
    man = [r for r in store.read_manifest(S.RAW_DIR) if r["tag"] == F.isoformat() and r["station_code"] == "estaciones"]
    if not man:
        return None
    return json.loads(store.load_raw(man[-1]["file"], S.RAW_DIR))[0]


@unittest.skipUnless(HAY, "faltan dependencias")
class Peninsula(unittest.TestCase):
    def test_lotes_y_peso(self):
        rej = S.leer_rejilla(P.REJILLA)
        g = P.grupos(rej)
        n = sum(len(l) for _, l in g)
        self.assertEqual(n, len(rej) + 126)
        self.assertTrue(all(len(l) <= S.LOTE for _, l in g))
        peso = sum(S.peso_lote(S.params_lote(l)) for _, l in g)
        self.assertLessEqual(peso, P.MAX_PESO)
        self.assertNotIn("J01", P.ficha()["estaciones"])

    def test_estaciones_piden_hasta_D7_y_la_web_no_cambia(self):
        """06.4, fase B: sin D+7 no hay suma D+1..D+7. El dia de mas se guarda y no llega a la pagina."""
        rej = S.leer_rejilla(P.REJILLA)
        g = P.grupos(rej)
        dias = {c: P.params(c, l)["forecast_days"] for c, l in g}
        self.assertEqual({v for c, v in dias.items() if c.startswith("estaciones")}, {"8"})
        self.assertEqual({v for c, v in dias.items() if c.startswith("lote")}, {"7"})
        peso = sum(S.peso_lote(P.params(c, l)) for c, l in g)
        self.assertLess(peso - len(rej) - 126, 10)
        self.assertLessEqual(peso, P.MAX_PESO)
        tpl = plantilla()
        if tpl is None:
            self.skipTest("sin plantilla")
        larga = json.loads(json.dumps(tpl))                       # la misma respuesta con un dia mas al final
        d = larga["daily"]
        for k in d:
            d[k].append("2026-12-24" if k == "time" else d[k][-1])
        for k, v in larga["hourly"].items():
            v += [f"2026-12-24T{h:02d}:00" for h in range(24)] if k == "time" else v[-24:]
        salidas = []
        for respuesta in (tpl, larga):
            with tempfile.TemporaryDirectory() as t:
                t = Path(t)
                rj = t / "rejilla.csv"
                with open(rj, "w", newline="", encoding="utf-8") as fh:
                    w = csv.DictWriter(fh, fieldnames=list(rej[0]))
                    w.writeheader()
                    w.writerows(rej[:3])

                def fetcher(url, r=respuesta):
                    n = len(url.split("latitude=")[1].split("&")[0].split(","))
                    return json.dumps([r if "forecast_days=8" in url else tpl] * n).encode()
                P.cmd_descargar(F, fetcher=fetcher, sleep=lambda s: None, raw_dir=t / "raw", rejilla=rj, reg_dir=t / "reg")
                P.cmd_calcular(F, raw_dir=t / "raw", rejilla=rj, reg_dir=t / "reg")
                salidas.append(json.loads((t / "reg" / "2026-12-17.json").read_text())["puntos"])
        self.assertEqual(salidas[0], salidas[1])

    def test_no_dos_dias_en_la_misma_cuota_utc(self):
        from datetime import datetime, timezone
        self.assertTrue(P.fuera_de_hora(datetime(2026, 12, 21, 23, 35, tzinfo=timezone.utc)))
        self.assertFalse(P.fuera_de_hora(datetime(2026, 12, 22, 5, 15, tzinfo=timezone.utc)))
        self.assertTrue(P.fuera_de_hora(datetime(2026, 7, 1, 22, 30, tzinfo=timezone.utc)))

    def test_clima_126(self):
        c = P.clima()
        self.assertEqual(len(c), 126)
        self.assertTrue(all(len(v) == 53 for v in c.values()))

    def test_cadena_simulada(self):
        tpl = plantilla()
        if tpl is None:
            self.skipTest("sin descarga de Baleares del 2026-12-17 para usar de plantilla")
        rej = S.leer_rejilla(P.REJILLA)[:5]
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            rj = t / "rejilla.csv"
            with open(rj, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rej[0]))
                w.writeheader()
                w.writerows(rej)

            def fetcher(url):
                n = len(url.split("latitude=")[1].split("&")[0].split(","))
                return json.dumps([tpl] * n).encode()

            P.cmd_descargar(F, fetcher=fetcher, sleep=lambda s: None, raw_dir=t / "raw", rejilla=rj, reg_dir=t / "reg")
            self.assertTrue(P.cmd_calcular(F, raw_dir=t / "raw", rejilla=rj, reg_dir=t / "reg"))
            self.assertFalse(P.cmd_calcular(F, raw_dir=t / "raw", rejilla=rj, reg_dir=t / "reg"))   # una vez

            def prohibido(url):
                raise AssertionError("no debe volver a descargar un dia que ya esta en el registro")
            P.cmd_descargar(F, fetcher=prohibido, sleep=lambda s: None, raw_dir=t / "otra", rejilla=rj, reg_dir=t / "reg")
            reg = json.loads((t / "reg" / "2026-12-17.json").read_text())
            g = reg["puntos"][rej[0]["punto_id"]]
            self.assertEqual(sorted(g), sorted(P.CAMPOS_REJILLA))          # rejilla: solo lo de la pagina
            a = reg["puntos"]["AL01"]
            self.assertIn("eL", a)                                         # estaciones: con la estimacion sin ella
            self.assertEqual(reg["modelo"], "B6_SIN_ALT_2017")
            doc = P.cmd_pagina(F, reg_dir=t / "reg", out_dir=t / "site", rejilla=rj)
            self.assertTrue(doc["experimental"])
            self.assertEqual(len(doc["puntos"]), 5 + 126)
            fu = {c for p in doc["puntos"] for c in p["lluvia_pasada_fuente"]}
            self.assertLessEqual(fu, {"A", "E", "S", "O", None})           # SIAR + AEMET (05.3); None: sin dato
            self.assertIn("S", fu)
            m = P.cmd_marcador(F, reg_dir=t / "reg", out=t / "site" / "marcador.json")
            self.assertEqual(m["region"], "peninsula")

    def test_modelo_por_grupo_distinto_de_mstar(self):
        import numpy as np
        import pandas as pd
        fi = P.ficha()
        star, por = P.modelos(fi)
        self.assertEqual(len(por), 10)
        d = pd.DataFrame({"date": ["2026-07-01"], "doy": [182], "lat": [37.0], "altitude_m": [100.0], "et0_om_mm": [7.0],
                          "tmax_c": [35.0], "tmin_c": [20.0], "shortwave_sum_mj_m2": [30.0], "wind10_mean_ms": [3.0],
                          "wind10_max_ms": [6.0], "rh_mean_pct": [40.0], "rh_max_pct": [70.0], "rh_min_pct": [20.0],
                          "Ra": [41.0]})
        X, _ = P.matriz(d)
        self.assertEqual(X.shape, (1, 12))
        self.assertTrue(np.isfinite(star.predict(X)).all())


if __name__ == "__main__":
    unittest.main()
