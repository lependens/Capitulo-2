"""Tests del estudio 05 (balance hidrico por fuente de ET0).

El nucleo (Kc y balance) es Python puro y se prueba siempre; lo que necesita pandas o los datos se salta si no estan.
(1) caso a mano de pocos dias con resultado conocido; (2) conservacion del agua; (3) todas las fuentes usan la misma
lluvia; ademas curva de Kc, metrica R, exportacion de la lluvia SIAR y producto archive_lluvia del backfill.
"""
import csv
import gzip
import importlib.util
import json
import random
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies/05_balance_hidrico"
HAVE_PD = all(importlib.util.find_spec(m) for m in ("numpy", "pandas"))
HAVE_DATA = (ROOT / "data/reference/siar_lluvia_2020_2025.csv").exists()


def _load(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


B = _load("balance05", STUDY / "balance.py")


class TestBalanceAMano(unittest.TestCase):
    def test_caso_conocido(self):
        # TAW 10, RAW 5, Kc 1. Dr: 2, 4, 6; el dia 4 se riega 6 (Dr previo >= RAW) y llueven 10:
        # x = 6 - 10 - 6 + 2 = -8 -> percolan 8 y Dr = 0; el dia 5 sin ET0 ni lluvia.
        et0, p = [2, 2, 2, 2, 0], [0, 0, 0, 10, 0]
        out = B.water_balance(et0, p, [1.0] * 5, [True] * 5, [False] * 5, taw=10, raw=5)
        self.assertEqual(out["Dr"], [2, 4, 6, 0, 0])
        self.assertEqual(out["I"], [0, 0, 0, 6, 0])
        self.assertEqual(out["DP"], [0, 0, 0, 8, 0])

    def test_umbral_igual_a_raw_riega(self):
        out = B.water_balance([5, 1], [0, 0], [1.0, 1.0], [True, True], [False, False], taw=10, raw=5)
        self.assertEqual(out["I"], [0, 5])
        self.assertEqual(out["Dr"], [5, 1])

    def test_lluvia_sin_riego_percola_lo_que_sobra(self):
        out = B.water_balance([1, 1, 0], [0, 0, 5], [1.0] * 3, [True] * 3, [False] * 3, taw=50, raw=25)
        self.assertEqual(out["Dr"], [1, 2, 0])
        self.assertEqual(out["DP"], [0, 0, 3])
        self.assertEqual(sum(out["I"]), 0)

    def test_inicio_de_ciclo_pone_dr_a_cero(self):
        out = B.water_balance([3, 3, 3], [0, 0, 0], [1.0] * 3, [True, False, True], [False, False, True], taw=50, raw=25)
        self.assertEqual(out["Dr"], [3, 3, 3])
        self.assertEqual(out["ETc"], [3, 0, 3])


class TestConservacion(unittest.TestCase):
    def test_conservacion_todos_los_cultivos(self):
        _, crops, soils = B.load_config()
        days = B.dates_between(date(2020, 1, 1), date(2021, 12, 31))
        rnd = random.Random(1)
        et0 = [max(0.0, 3 + 2 * rnd.gauss(0, 1)) for _ in days]
        p = [rnd.choice([0, 0, 0, 0, 2, 15, 40]) for _ in days]
        p[-1] = 0  # que el ultimo dia no deje Dr = 0 por casualidad
        for cname, crop in crops.items():
            kc, act, ini = B.kc_series(crop, days)
            for soil in soils.values():
                taw = soil["agua_disponible_mm_por_m"] * crop["Zr_m"]
                out = B.water_balance(et0, p, kc, act, ini, taw, crop["p"] * taw)
                # Dentro de cada tramo activo: P + I = ETc + DP - (Dr_fin - Dr_ini)  (Dr es deficit: si crece, el suelo pierde agua)
                pin = sum(p[i] for i in range(len(days)) if act[i])
                lhs = pin + sum(out["I"])
                dr_ini = 0.0
                rhs = sum(out["ETc"]) + sum(out["DP"])
                if all(act):
                    rhs -= out["Dr"][-1] - dr_ini
                else:  # horticola: un ciclo por anio, cada uno empieza en 0
                    ends = [i for i in range(len(days) - 1) if act[i] and not act[i + 1]]
                    rhs -= sum(out["Dr"][i] for i in ends)
                self.assertAlmostEqual(lhs, rhs, places=6, msg=f"{cname}")
                self.assertTrue(all(0 <= x <= taw + 1e-9 for x in out["Dr"]), cname)
                # R anual = sum(ETc - P + DP) del anio (riego que cierra el balance)
                res = B.annual(days, out, act)
                for y, r in res.items():
                    idx = [i for i, d in enumerate(days) if d.year == y and act[i]]
                    alt = sum(out["ETc"][i] - p[i] + out["DP"][i] for i in idx)
                    self.assertAlmostEqual(r["R"], alt, places=6, msg=f"{cname} {y}")


class TestKc(unittest.TestCase):
    def setUp(self):
        _, self.crops, _ = B.load_config()

    def test_olivo_fases_y_fuera_de_temporada(self):
        c = self.crops["olivo"]
        days = B.dates_between(date(2021, 1, 1), date(2021, 12, 31))
        kc, act, ini = B.kc_series(c, days)
        k = {d: v for d, v in zip(days, kc)}
        self.assertEqual(k[date(2021, 1, 15)], 0.50)        # nota 24 de T12
        self.assertEqual(k[date(2021, 3, 1)], 0.65)          # Kc_ini
        self.assertEqual(k[date(2021, 3, 30)], 0.65)         # ultimo dia de la fase inicial (30 d)
        self.assertAlmostEqual(k[date(2021, 4, 14)], 0.65 + 15 / 90 * 0.05)
        self.assertEqual(k[date(2021, 11, 25)], 0.70)        # ultimo dia de la temporada (270 d)
        self.assertEqual(k[date(2021, 11, 26)], 0.50)
        self.assertTrue(all(act)) and self.assertFalse(any(ini))

    def test_tomate_ciclo(self):
        c = self.crops["tomate_verano"]
        days = B.dates_between(date(2021, 1, 1), date(2021, 12, 31))
        kc, act, ini = B.kc_series(c, days)
        self.assertEqual(sum(act), sum(c["fases_dias"]))
        self.assertEqual(sum(ini), 1)
        self.assertEqual(days[ini.index(True)], date(2021, 4, 15))
        self.assertAlmostEqual(max(kc), 1.15)
        self.assertAlmostEqual(kc[act.index(True) + sum(c["fases_dias"]) - 1], 0.80)

    def test_citricos_y_cesped_todo_el_anio(self):
        days = B.dates_between(date(2020, 1, 1), date(2020, 12, 31))  # bisiesto
        for name in ("citricos", "cesped"):
            kc, act, ini = B.kc_series(self.crops[name], days)
            self.assertEqual(len(kc), 366)
            self.assertTrue(all(act))
            self.assertTrue(all(v > 0 for v in kc))

    def test_almendro_reposo(self):
        c = self.crops["almendro"]
        days = B.dates_between(date(2021, 1, 1), date(2021, 12, 31))
        kc, _, _ = B.kc_series(c, days)
        k = dict(zip(days, kc))
        self.assertEqual(k[date(2021, 2, 1)], 0.20)
        self.assertEqual(k[date(2021, 7, 1)], 0.90)
        self.assertEqual(k[date(2021, 12, 1)], 0.20)


class TestCriteriosCongelados(unittest.TestCase):
    def test_status_y_fuentes(self):
        cfg, crops, soils = B.load_config()
        self.assertEqual(cfg["status"], "CONGELADO")
        self.assertEqual(set(crops), {"cesped", "almendro", "olivo", "vina", "citricos", "tomate_verano"})
        self.assertEqual(set(soils), {"franco_arenoso", "franco_arcilloso"})
        self.assertEqual(len(B.SOURCES), 11)
        self.assertTrue(set(B.CORRECTED) <= set(B.SOURCES))


@unittest.skipUnless(HAVE_PD and HAVE_DATA, "necesita pandas y los datos")
class TestMismaLluvia(unittest.TestCase):
    def test_todas_las_fuentes_usan_la_misma_lluvia(self):
        """La lluvia implicita P = ETc + DP - R (permanentes) es la misma para todas las fuentes y coincide con la de entrada."""
        _, crops, soils = B.load_config()
        inp = B.build_inputs()
        g = inp[(inp.fold == "F1_IB03")].sort_values("date")
        days = B.dates_between()
        crop, soil = crops["citricos"], soils["franco_arenoso"]
        kc, act, ini = B.kc_series(crop, days)
        taw = soil["agua_disponible_mm_por_m"] * crop["Zr_m"]
        p = g["lluvia_siar"].tolist()
        y2020 = sum(x for d, x in zip(days, p) if d.year == 2020)
        implied = {}
        for s in B.SOURCES:
            r = B.annual(days, B.water_balance(g[s].tolist(), p, kc, act, ini, taw, crop["p"] * taw), act)[2020]
            implied[s] = r["ETc"] + r["DP"] - r["R"]
        for s, v in implied.items():
            self.assertAlmostEqual(v, y2020, places=6, msg=s)
        self.assertGreater(len({round(v, 6) for v in implied.values()}), 0)
        # una sola columna de lluvia por variante y sin huecos
        self.assertEqual(int(g["lluvia_siar"].isna().sum()), 0)

    def test_fuentes_distintas_dan_riego_distinto(self):
        inp = B.build_inputs()
        g = inp[inp.fold == "F1_IB03"]
        self.assertGreater(float((g["OM_crudo"] - g["PM"]).abs().sum()), 0)


class TestExportLluvia(unittest.TestCase):
    def test_export_y_manifiesto(self):
        tool = _load("export_siar_lluvia", ROOT / "tools/export_siar_lluvia.py")
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            src = t / "src"
            src.mkdir()
            codes = [r["station_code"] for r in csv.DictReader(open(ROOT / "config/stations.csv"))]
            for c in codes:
                with open(src / f"{c}_datos_completos.csv", "w", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["Fecha", "TempMedia", "Precipitacion", "Estacion"])
                    w.writerow(["2019-12-31", "10", "5", c])
                    w.writerow(["2020-01-01", "10", "1.2", c])
                    w.writerow(["2020-01-02", "10", "", c])
            out = t / "o.csv"
            tool.main(["--input-dir", str(src), "--output", str(out)])
            rows = list(csv.DictReader(open(out)))
            self.assertEqual(len(rows), len(codes))
            self.assertEqual(rows[0]["precip_mm"], "1.2")
            man = json.loads(out.with_suffix(".manifest.json").read_text())
            self.assertEqual(len(man["source_sha256"]), len(codes))
            with self.assertRaises(SystemExit):  # no sobrescribe
                tool.main(["--input-dir", str(src), "--output", str(out)])


class TestArchiveLluvia(unittest.TestCase):
    def test_parametros_y_normalizado(self):
        sys.path.insert(0, str(ROOT / "src"))
        from openmeteo_et0 import client, normalize, store
        from openmeteo_et0.stations import load_stations
        st = load_stations(codes=["IB02"])[0]
        prm = client.build_params("archive_lluvia", st, start="2020-01-01", end="2020-12-31")
        self.assertEqual(prm["daily"], "precipitation_sum")
        self.assertNotIn("hourly", prm)
        self.assertIn("archive-api", client.build_url("archive_lluvia", prm))
        body = json.dumps({"elevation": 78, "daily": {"time": ["2020-01-01", "2020-01-02"],
                                                       "precipitation_sum": [0.0, 12.5]}}).encode()
        with tempfile.TemporaryDirectory() as t:
            raw, out = Path(t) / "raw", Path(t) / "out"
            store.save_raw("archive_lluvia", "IB02", "2020-01-01_2020-12-31", "u", body, raw)
            path, n = normalize.build_processed("archive_lluvia", raw, out)
            self.assertEqual(n, 2)
            rows = list(csv.DictReader(open(path)))
            self.assertEqual(rows[1]["precip_mm"], "12.5")
            self.assertEqual(list(rows[0]), normalize.LLUVIA_FIELDS)


if __name__ == "__main__":
    unittest.main()
