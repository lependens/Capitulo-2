"""Estudio 04, fase A: paso de la captura ECMWF a valores diarios (fichero real ya capturado)."""
import json
import math
import unittest
from datetime import datetime, timezone

from openmeteo_et0 import ecmwf_daily as ed
from openmeteo_et0 import pm, store

REAL = "ecmwf_ifs/IB01/2026-11-27_00z__20261127T182404Z.json.gz"


def _payload(run, steps, t=290.0, td=280.0, u=3.0, v=4.0, rate=1e6, tp_rate=1e-4):
    f = {k: {} for k in ed.INST + ed.ACC}
    for s in steps:
        one = lambda val: [{"value": val, "distance_km": 10.0}]  # noqa: E731
        f["2t"][str(s)], f["2d"][str(s)] = one(t), one(td)
        f["10u"][str(s)], f["10v"][str(s)] = one(u), one(v)
        f["ssrd"][str(s)], f["tp"][str(s)] = one(rate * s), one(tp_rate * s)
    return {"run": run, "fields": f}


class FicheroReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(store.load_raw(REAL))
        cls.rows = ed.daily_from_payload(cls.payload, 39.01, 120)

    def test_hash_del_manifiesto(self):
        import hashlib
        row = [r for r in store.read_manifest() if r["file"] == REAL][0]
        self.assertEqual(hashlib.sha256(store.load_raw(REAL)).hexdigest(), row["sha256_response"])

    def test_horizontes_y_pasos(self):
        self.assertEqual([r["lead_days"] for r in self.rows], list(range(1, 10)))
        # pasada 00z en invierno: hasta L=5 el dia local tiene 8 pasos de 3 h; desde L=6, 4 pasos de 6 h
        self.assertTrue(all(r["n_steps"] == 8 for r in self.rows if r["lead_days"] <= 5))
        self.assertTrue(all(r["n_steps"] == 4 for r in self.rows if r["lead_days"] >= 6))

    def test_rangos_fisicos(self):
        for r in self.rows:
            self.assertLess(r["tmin_c"], r["tmax_c"])
            self.assertTrue(0 < r["rh_min_pct"] <= r["rh_max_pct"] <= 100)
            self.assertTrue(0 < r["rs_mj_m2"] < 15)  # finales de noviembre en Ibiza
            self.assertGreaterEqual(r["precip_mm"], 0)
            self.assertTrue(0.2 < r["et0_pm_mm"] < 3.5)
            self.assertAlmostEqual(r["u2_ms"], r["wind10_mean_ms"] * pm.WIND_10M_TO_2M, places=3)

    def test_et0_coincide_con_pm(self):
        r = self.rows[0]
        e = pm.et0_pm(r["tmax_c"], r["tmin_c"], r["rh_max_pct"], r["rh_min_pct"], r["u2_ms"], r["rs_mj_m2"],
                      39.01, 120, r["date"])
        self.assertAlmostEqual(e, r["et0_pm_mm"], places=3)


class Piezas(unittest.TestCase):
    def test_idw(self):
        pts = [{"value": 1.0, "distance_km": 1.0}, {"value": 3.0, "distance_km": 1.0}]
        self.assertAlmostEqual(ed.idw(pts), 2.0)
        self.assertEqual(ed.idw([{"value": 5.0, "distance_km": 0.0}, {"value": 1.0, "distance_km": 2.0}]), 5.0)
        self.assertAlmostEqual(ed.idw([{"value": 0.0, "distance_km": 1.0}, {"value": 10.0, "distance_km": 2.0}]),
                               10 * 0.25 / 1.25)

    def test_acumulada_interpolada(self):
        acc = {0: 0.0, 3: 30.0, 6: 30.0}
        self.assertAlmostEqual(ed._acc_at(acc, 1.0), 10.0)
        self.assertAlmostEqual(ed._acc_at(acc, 4.5), 30.0)
        self.assertIsNone(ed._acc_at(acc, 7.0))

    def test_dia_sintetico(self):
        # pasada 00z de invierno, radiacion acumulada 1 MJ/h, T 290 K, Td 280 K, viento 5 m/s
        p = _payload("2026-01-10_00z", range(0, 145, 3))
        rows = ed.daily_from_payload(p, 39.5, 50)
        r = rows[0]
        self.assertEqual(r["date"], "2026-01-11")
        self.assertAlmostEqual(r["rs_mj_m2"], 24.0, places=6)      # 24 h x 1 MJ/h
        self.assertAlmostEqual(r["precip_mm"], 2.4, places=6)      # 24 h x 0,1 mm/h
        self.assertAlmostEqual(r["wind10_mean_ms"], 5.0)
        self.assertAlmostEqual(r["wind10_max_ms"], 5.0)
        self.assertAlmostEqual(r["rh_mean_pct"], 100 * pm.e0(280 - 273.15) / pm.e0(290 - 273.15), places=3)

    def test_cambio_de_hora(self):
        # 2026-03-29: en Madrid el dia local dura 23 h
        p = _payload("2026-03-27_00z", range(0, 145, 3))
        r = [x for x in ed.daily_from_payload(p, 39.5, 50) if x["date"] == "2026-03-29"][0]
        self.assertAlmostEqual(r["rs_mj_m2"], 23.0, places=6)

    def test_horizonte_desde_fecha_utc(self):
        self.assertEqual(ed.run_time("2026-11-27_12z"), datetime(2026, 11, 27, 12, tzinfo=timezone.utc))
        p = _payload("2026-01-10_12z", range(0, 145, 3))
        self.assertEqual(ed.daily_from_payload(p, 39.5, 50)[0]["lead_days"], 1)
        self.assertTrue(math.isfinite(ed.daily_from_payload(p, 39.5, 50)[0]["et0_pm_mm"]))


class Duplicados(unittest.TestCase):
    """Adenda 4.2: primera captura valida por (estacion, pasada); recuperadas marcadas."""

    def _raw(self, tmp, caps):
        import gzip
        import hashlib
        from pathlib import Path
        tmp = Path(tmp)
        rows = []
        for i, cap in enumerate(caps):
            fetched, source, ok = cap[:3]
            steps = cap[3] if len(cap) > 3 else range(0, 145, 3)
            p = _payload("2026-01-10_00z", steps, t=290.0 + i)
            if ok == "roto":
                body = b"{no es json"
            if not ok:
                del p["fields"]["ssrd"]
            body = b"{no es json" if ok == "roto" else json.dumps(p).encode()
            rel = f"ecmwf_ifs/IB01/2026-01-10_00z__{i}.json.gz"
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp / rel).write_bytes(gzip.compress(body))
            rows.append({"file": rel, "product": "ecmwf_ifs", "station_code": "IB01", "tag": "2026-01-10_00z",
                         "url": f"ecmwf-opendata source={source} run=2026-01-10_00z", "fetched_at_utc": fetched,
                         "sha256_response": hashlib.sha256(body).hexdigest(), "bytes": len(body)})
        import csv
        with open(tmp / "manifest.csv", "w", newline="") as f:
            w = csv.DictWriter(f, store.MANIFEST_FIELDS)
            w.writeheader()
            w.writerows(rows)
        return tmp

    def _build(self, caps):
        import tempfile
        from openmeteo_et0.stations import Station
        with tempfile.TemporaryDirectory() as t:
            raw = self._raw(t, caps)
            return ed.build_ecmwf_daily(raw, {"IB01": Station("IB01", "x", 39.01, 1.4397, 120)})

    def test_primera_valida(self):
        rows = self._build([("2026-01-10T12:00:00Z", "ecmwf", True), ("2026-01-10T09:00:00Z", "ecmwf", False),
                            ("2026-01-10T20:00:00Z", "ecmwf", True)])
        self.assertEqual(len({r["date"] for r in rows}), len(rows))          # sin repetidos
        self.assertTrue(all(r["fetched_at_utc"] == "2026-01-10T12:00:00Z" for r in rows))
        self.assertTrue(all(r["recuperada"] == 0 and r["fuente"] == "ecmwf" for r in rows))

    def test_cero_dias_no_bloquea(self):
        # auditoria 12, A3: la primera captura solo trae los pasos 0-6 h (0 dias); vale la siguiente completa
        rows = self._build([("2026-01-10T08:00:00Z", "ecmwf", True, range(0, 7, 3)),
                            ("2026-01-10T12:00:00Z", "ecmwf", True)])
        self.assertGreater(len(rows), 0)
        self.assertTrue(all(r["fetched_at_utc"] == "2026-01-10T12:00:00Z" for r in rows))

    def test_json_roto_no_bloquea(self):
        rows = self._build([("2026-01-10T08:00:00Z", "ecmwf", "roto"), ("2026-01-10T12:00:00Z", "ecmwf", True)])
        self.assertGreater(len(rows), 0)
        self.assertTrue(all(r["fetched_at_utc"] == "2026-01-10T12:00:00Z" for r in rows))

    def test_recuperada(self):
        rows = self._build([("2026-01-11T03:00:00Z", "ecmwf", True)])        # 27 h despues de la pasada
        self.assertTrue(all(r["recuperada"] == 1 for r in rows))
        rows = self._build([("2026-01-10T10:00:00Z", "aws", True)])           # replica
        self.assertTrue(all(r["recuperada"] == 1 and r["fuente"] == "aws" for r in rows))


if __name__ == "__main__":
    unittest.main()
