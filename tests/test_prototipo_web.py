"""Tests del prototipo web (fase 1): calculo semanal, rejilla, ficha del modelo y balance de la pagina.

Lo que es Python puro se prueba siempre; el balance de la pagina (site/balance.js) se prueba con node si esta
instalado; el calculo completo con el modelo, solo si hay scikit-learn, numpy y pandas.
"""
import csv
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PW = ROOT / "prototipo_web"
sys.path.insert(0, str(ROOT / "src"))
HAVE_ML = all(importlib.util.find_spec(m) for m in ("numpy", "pandas", "sklearn", "joblib"))
NODE = shutil.which("node")


def _load(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


S = _load("prototipo_semanal", PW / "semanal.py")
R = _load("prototipo_rejilla", PW / "rejilla.py")


def _item(dias, et0=1.0, lluvia=0.0):
    """Respuesta de Open-Meteo de una localizacion con dias completos (24 h)."""
    n = len(dias)
    return {"latitude": 39.5, "longitude": 2.7, "elevation": 50.0,
            "daily_units": {"time": "iso8601", "et0_fao_evapotranspiration": "mm", "temperature_2m_max": "°C",
                            "temperature_2m_min": "°C", "shortwave_radiation_sum": "MJ/m²", "wind_speed_10m_max": "m/s",
                            "precipitation_sum": "mm"},
            "hourly_units": {"time": "iso8601", "relative_humidity_2m": "%", "wind_speed_10m": "m/s"},
            "daily": {"time": [d.isoformat() for d in dias], "et0_fao_evapotranspiration": [et0] * n,
                      "temperature_2m_max": [16.0] * n, "temperature_2m_min": [8.0] * n,
                      "shortwave_radiation_sum": [9.0] * n, "wind_speed_10m_max": [6.0] * n,
                      "precipitation_sum": [lluvia] * n},
            "hourly": {"time": [f"{d.isoformat()}T{h:02d}:00" for d in dias for h in range(24)],
                       "relative_humidity_2m": [75.0] * (24 * n), "wind_speed_10m": [3.0] * (24 * n)}}


class Semanas(unittest.TestCase):
    def test_lunes_da_semanas_iso(self):
        pas, prox = S.ventanas(date(2026, 12, 7))
        self.assertEqual(pas[0], date(2026, 11, 30))
        self.assertEqual(pas[-1], date(2026, 12, 6))
        self.assertEqual(prox[0], date(2026, 12, 7))
        self.assertEqual(prox[-1], date(2026, 12, 13))
        self.assertEqual({d.isocalendar()[1] for d in pas}, {49})
        self.assertEqual({d.isocalendar()[1] for d in prox}, {50})

    def test_parametros_y_variables_de_S0(self):
        pts = [{"lat": "39.50", "lon": "2.70", "altitud_m": "55.2"}, {"lat": "39.55", "lon": "2.75", "altitud_m": "8"}]
        p = S.params_lote(pts)
        self.assertEqual(p["latitude"], "39.5000,39.5500")
        self.assertEqual(p["elevation"], "55.2,8")
        self.assertEqual((p["past_days"], p["forecast_days"]), ("7", "7"))
        self.assertEqual(p["timezone"], "Europe/Madrid")
        self.assertEqual(p["wind_speed_unit"], "ms")
        # las mismas variables que el producto archive con el que se entreno el modelo, mas la lluvia
        from openmeteo_et0 import client
        self.assertEqual(p["daily"].split(","), client.PRODUCTS["archive"]["daily"] + ["precipitation_sum"])
        self.assertEqual(p["hourly"].split(","), client.PRODUCTS["archive"]["hourly"])
        self.assertEqual(S.peso_lote(p), 2.0)

    def test_lotes(self):
        self.assertEqual([len(x) for x in S.lotes(list(range(186)))], [50, 50, 50, 36])

    def test_respuestas_por_punto(self):
        self.assertEqual(len(S.respuestas_por_punto(json.dumps({"a": 1}).encode(), 1)), 1)
        self.assertEqual(len(S.respuestas_por_punto(json.dumps([{}, {}]).encode(), 2)), 2)
        with self.assertRaises(ValueError):
            S.respuestas_por_punto(json.dumps([{}]).encode(), 2)

    def test_comprobar_variables(self):
        a = _item([date(2026, 1, 1)])
        self.assertEqual(S.comprobar_variables(a, a), [])
        b = json.loads(json.dumps(a))
        b["daily_units"]["shortwave_radiation_sum"] = "Wh/m²"
        del b["hourly_units"]["wind_speed_10m"]
        dif = S.comprobar_variables(b, a)
        self.assertEqual(len(dif), 2)
        self.assertTrue(any("shortwave" in x for x in dif))

    def test_referencia_a_mano(self):
        # media de la semana pasada 2,0; climatologia 1,0 y 3,0 -> 1,5 y 2,5
        self.assertEqual(S.referencia([1, 2, 3, 2, 2, 2, 2], [1.0, 3.0]), [1.5, 2.5])
        self.assertEqual(S.referencia([1, None, 3], [1.0]), [None])

    def test_climatologia_iso(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ref.csv"
            with open(p, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["station_code", "date", "ET0_PM_FAO56_V1"])
                w.writerow(["IB01", "2010-01-04", "1.0"])   # semana ISO 1
                w.writerow(["IB01", "2011-01-05", "3.0"])   # semana ISO 1
                w.writerow(["IB01", "2010-01-06", "-1"])    # objetivo no valido: fuera
                w.writerow(["IB01", "2010-01-07", ""])      # vacio: fuera
                w.writerow(["IB01", "2020-01-08", "9.0"])   # fuera de 2004-2019
                w.writerow(["IB01", "2010-12-27", "0.5"])   # semana ISO 52 -> tambien rellena la 53
            c = S.climatologia_iso(p)
        self.assertEqual(c["IB01"][1], 2.0)
        self.assertEqual(c["IB01"][52], 0.5)
        self.assertEqual(c["IB01"][53], 0.5)

    def test_climatologia_real_cubre_todas_las_semanas(self):
        c = S.climatologia_iso()
        self.assertTrue(set(R.BALEARES) <= set(c))
        for s in R.BALEARES:
            self.assertEqual(set(c[s]), set(range(1, 54)), s)

    def test_fases_y_kc_del_05(self):
        olivo = {"fases_dias": [30, 90, 60, 90], "inicio": "03-01", "Kc_fuera_temporada": 0.5}
        self.assertEqual(S.fase_del_dia(olivo, date(2026, 3, 1)), "inicial")
        self.assertEqual(S.fase_del_dia(olivo, date(2026, 7, 15)), "media")
        self.assertEqual(S.fase_del_dia(olivo, date(2026, 12, 15)), "fuera")
        tomate = {"fases_dias": [30, 40, 45, 30], "inicio": "04-15", "Kc_fuera_temporada": None}
        self.assertEqual(S.fase_del_dia(tomate, date(2026, 1, 15)), "sin_cultivo")
        pas, prox = S.ventanas(date(2026, 7, 13))
        kc = S.kc_semanas(pas, prox)
        self.assertEqual(kc["olivo"]["proxima"], [0.7] * 7)          # Kc_mid del olivo en julio
        self.assertEqual(kc["cesped"]["pasada"], [0.85] * 7)
        pas, prox = S.ventanas(date(2026, 12, 7))
        self.assertEqual(S.kc_semanas(pas, prox)["tomate_verano"]["proxima"], [None] * 7)


class DiasDespues(unittest.TestCase):
    def test_salen_de_la_emision_de_hoy(self):
        G = S._reg()
        M = date(2026, 12, 28)
        for n in range(7):
            f = M + timedelta(days=n)
            reg = {f: {"emision": f.isoformat(), "puntos": {"P0": {"e": [9.0] * 7, "l": [0] * 7, "p": [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, None]}}}}
            p = {"punto_id": "P0", "lat": "39.5", "lon": "2.7", "altitud_m": "50", "dominio": "dentro", "estacion_cercana": "IB04",
                 "dist_estacion_km": "5"}
            clim = {"IB04": {w: 1.0 for w in range(1, 54)}}
            q = S.ficha_punto(p, reg, G, M, f, clim, {})
            self.assertEqual(len(G.despues(f, M)), n)
            self.assertEqual(q["semana_hoy"][n:] + q["et0_despues"], reg[f]["puntos"]["P0"]["p"])       # la prevision entera, sin huecos ni repetidos
            if n:
                self.assertEqual((G.despues(f, M)[0], G.despues(f, M)[-1]), (date(2027, 1, 4), f + timedelta(days=6)))


class OrigenET0(unittest.TestCase):
    def test_modelo_y_estaciones_solo_modelo_o_prevision(self):
        G = S._reg()
        M, n = date(2026, 12, 28), None
        def em(f, e, i):
            return {"emision": f.isoformat(), "puntos": {"IB01": {"e": e, "eI": i, "p": [2.0] * 7}, "P0": {"e": e, "p": [2.0] * 7}}}
        # el jueves 31: lunes y martes con estaciones, el miercoles aun sin ninguna
        jue = date(2026, 12, 31)
        reg = {jue: em(jue, [1.0] * 7, [1.1, 1.1, 1.1, 1.1, 1.1, 1.1, n])}
        self.assertEqual(G.origen(reg, ["IB01"], G.dias(M)), ["E", "E", "M", "P", "P", "P", "P"])
        # el viernes ya hay dato del miercoles: manda la emision mas reciente
        vie = date(2027, 1, 1)
        reg[vie] = em(vie, [1.0] * 7, [1.1] * 6 + [n])
        self.assertEqual(G.origen(reg, ["IB01"], G.dias(M)), ["E", "E", "E", "M", "P", "P", "P"])
        # sin valor o sin IDW guardada no se inventa; una emision con el dia en blanco deja paso a la anterior
        self.assertEqual(G.origen({}, ["IB01"], G.dias(M)), [n] * 7)
        self.assertEqual(G.origen(reg, ["OTRA"], G.dias(M)), [n] * 7)
        reg[vie] = em(vie, [1.0] * 5 + [n, 1.0], [1.1] * 6 + [n])
        self.assertEqual(G.origen(reg, ["IB01"], G.dias(M))[2], "M")
        del reg[jue]["puntos"]["IB01"]["eI"]
        self.assertEqual(G.origen(reg, ["IB01"], G.dias(M))[2], n)

    def test_coincide_con_el_registro_real(self):
        """En los dias E la media no es el modelo solo; en los dias M, si."""
        G = S._reg()
        for carpeta in (S.SITE_DATA / "registro", S.SITE_DATA / "peninsula" / "registro"):
            reg = G.cargar(carpeta)
            f = date(2027, 1, 1)                 # emision fija: la de ese dia trae de los dos casos
            pts = {k: v for k, v in reg[f]["puntos"].items() if v.get("eI")}
            dias = [f + timedelta(days=i) for i in range(-7, 0)]
            for i, o in enumerate(G.origen({f: reg[f]}, pts, dias)):
                iguales = all(abs(p["e"][i] - p["eH"][i]) < 0.002 for p in pts.values() if p["e"][i] is not None)
                self.assertEqual(o, "M" if iguales else "E", (str(carpeta), i))


class DescargaSimulada(unittest.TestCase):
    def test_descarga_guarda_crudo_y_filas(self):
        f = date(2026, 12, 7)
        pas, prox = S.ventanas(f)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            rej = tmp / "rejilla.csv"
            with open(rej, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=R.FIELDS)
                w.writeheader()
                for i in range(3):
                    w.writerow({"punto_id": f"P{i}", "lat": f"39.{50 + i * 5}", "lon": "2.70", "altitud_m": "50",
                                "estacion_cercana": "IB04", "dist_estacion_km": "5", "dominio": "dentro"})
            urls = []

            def fetch(url):
                urls.append(url)
                n = url.split("latitude=")[1].split("&")[0].count(",") + 1
                return json.dumps([_item(pas + prox, et0=1.2, lluvia=2.0)] * n).encode()

            S.cmd_descargar(f, fetcher=fetch, sleep=lambda s: None, raw_dir=tmp / "raw", rejilla=rej)
            self.assertEqual(len(urls), 2)                      # un lote de rejilla + el de las 9 estaciones
            self.assertIn("past_days=7", urls[0])
            self.assertIn("forecast_days=7", urls[0])
            self.assertEqual(urls[1].split("latitude=")[1].split("&")[0].count(","), 8)
            # una segunda ejecucion no vuelve a descargar
            S.cmd_descargar(f, fetcher=fetch, sleep=lambda s: None, raw_dir=tmp / "raw", rejilla=rej)
            self.assertEqual(len(urls), 2)
            filas, check = S.filas_semana(f, tmp / "raw", rej)
            self.assertEqual(len(filas), (3 + 9) * 14)
            self.assertEqual(check["diferencias"], [])
            r = filas[0]
            self.assertEqual(r["rh_mean_pct"], 75.0)
            self.assertEqual(r["wind10_mean_ms"], 3.0)
            self.assertEqual(r["precip_mm"], 2.0)
            if HAVE_ML:
                cap = tmp / "capturas"
                cap.mkdir()
                S.cmd_calcular(f, raw_dir=tmp / "raw", out_dir=tmp / "out", rejilla=rej, reg_dir=tmp / "reg",
                               capturas=cap)
                d = json.loads((tmp / "out" / "ultimo.json").read_text(encoding="utf-8"))
                self.assertEqual(len(d["puntos"]), 3 + 9)
                p = d["puntos"][0]
                self.assertEqual(len(p["et0_pasada"]), 7)
                self.assertTrue(all(v is not None and v >= 0 for v in p["et0_pasada"] + p["semana_hoy"]))
                self.assertEqual(p["lluvia_pasada"], [2.0] * 7)
                self.assertEqual(p["om_pasada"], [1.2] * 7)
                # un lunes: la semana de hoy es la del lunes, toda prevista (prevista cruda 1,2 x AHC de diciembre)
                self.assertEqual(p["semana_hoy"], p["semana_lunes"])
                self.assertEqual(p["semana_hoy_tipo"], ["prev"] * 7)
                self.assertAlmostEqual(p["semana_hoy"][0], round(1.2 * d["ahc_mensual"]["12"], 3), places=3)
                self.assertEqual(json.loads((tmp / "out" / "semanas.json").read_text()), ["2026-12-07"])
                self.assertTrue((tmp / "reg" / "2026-12-07.json").exists())
                self.assertIn("IB04", json.loads((tmp / "reg" / "2026-12-07.json").read_text())["puntos"])
                est = [x for x in d["puntos"] if x["id"] == "IB04"][0]
                self.assertFalse(est["siar_pasada"]["completa"])   # sin capturas: no hay SIAR


class Rejilla(unittest.TestCase):
    def test_nodos_multiplos_del_paso(self):
        g = R.grid_points((1.10, 38.60, 1.20, 38.70), 0.05)
        self.assertEqual(len(g), 9)
        self.assertIn((38.65, 1.15), g)

    def test_poligono_con_hueco(self):
        sq = [[(0, 0), (1, 0), (1, 1), (0, 1)], [(0.4, 0.4), (0.6, 0.4), (0.6, 0.6), (0.4, 0.6)]]
        self.assertTrue(R.point_in_polygon(0.2, 0.2, sq))
        self.assertFalse(R.point_in_polygon(0.5, 0.5, sq))
        self.assertFalse(R.point_in_polygon(2, 2, sq))

    def test_dominio(self):
        self.assertEqual(R.domain_flag(3.9, 4, 120), "fuera_bajo")
        self.assertEqual(R.domain_flag(4, 4, 120), "dentro")
        self.assertEqual(R.domain_flag(120.5, 4, 120), "fuera_alto")

    def test_estacion_mas_cercana(self):
        st = R.load_stations()
        code, d = R.nearest_station(39.5622, 2.7258, st)
        self.assertEqual(code, "IB04")
        self.assertLess(d, 0.01)

    def test_rejilla_guardada(self):
        with open(PW / "datos/rejilla.csv", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertGreater(len(rows), 150)
        amin, amax = R.altitude_range()
        for r in rows:
            self.assertEqual(r["dominio"], R.domain_flag(float(r["altitud_m"]), amin, amax))
            self.assertIn(r["estacion_cercana"], R.BALEARES)


class Modelo(unittest.TestCase):
    def test_ficha_y_sha256(self):
        ficha = json.loads((PW / "modelo/ficha.json").read_text(encoding="utf-8"))
        self.assertEqual(hashlib.sha256((ROOT / ficha["fichero"]).read_bytes()).hexdigest(), ficha["sha256"])
        r03 = _load("estudio03_2_run_t", ROOT / "studies/03_2_loso_openmeteo_ml/run.py") if HAVE_ML else None
        if r03:
            self.assertEqual(ficha["entradas"], r03.feature_names("S0"))
        self.assertEqual(ficha["hiperparametros"]["learning_rate"], 0.1)
        self.assertEqual(ficha["hiperparametros"]["max_leaf_nodes"], 31)
        self.assertEqual(ficha["dominio"]["altitud_m"]["min"], 4.0)
        self.assertEqual(ficha["dominio"]["altitud_m"]["max"], 120.0)
        self.assertTrue(set(ficha["dominio"]["rango_entradas"]) == set(ficha["entradas"]))

    def test_seleccion_mas_frecuente(self):
        E = _load("prototipo_entrenar", PW / "modelo/entrenar.py")
        params, sel = E.chosen_params()
        self.assertEqual(params, {"learning_rate": 0.1, "max_leaf_nodes": 31})
        self.assertEqual(sel["elegida_en"], 10)


@unittest.skipUnless(NODE, "node no instalado")
class BalancePagina(unittest.TestCase):
    def _run(self, expr):
        js = f"const B = require({json.dumps(str(PW / 'site/balance.js'))}); console.log(JSON.stringify({expr}));"
        return json.loads(subprocess.run([NODE, "-e", js], check=True, capture_output=True, text=True).stdout)

    def test_caso_a_mano(self):
        # Olivo en fase media (Kc 0,5 para simplificar), ET0 2 mm/dia la semana pasada y 3 la proxima.
        # Lluvia: 0,3 mm (< 0,2 x 2 = 0,4, se evapora) y 10 mm (cuenta) -> efectiva 10 mm.
        # ETc pasada = 7 mm -> riego neto 0 y sobran 3 mm; ETc proxima = 10,5 -> neto 7,5; bruto 7,5 / 0,9 = 8,333;
        # marco 6 x 6 = 36 m2 -> 300 L por arbol.
        e = ("{et0Pasada:[2,2,2,2,2,2,2],kcPasada:[.5,.5,.5,.5,.5,.5,.5],lluviaPasada:[0,.3,10,0,0,0,0],"
             "et0Proxima:[3,3,3,3,3,3,3],kcProxima:[.5,.5,.5,.5,.5,.5,.5],raw:101.4,eficiencia:.9,superficieM2:36}")
        r = self._run(f"B.necesidad({e})")
        self.assertAlmostEqual(r["etcPasada"], 7.0)
        self.assertAlmostEqual(r["lluviaEfectiva"], 10.0)
        self.assertAlmostEqual(r["netaPasada"], 0.0)
        self.assertAlmostEqual(r["sobrante"], 3.0)
        self.assertAlmostEqual(r["etcProxima"], 10.5)
        self.assertAlmostEqual(r["netaProxima"], 7.5)
        self.assertAlmostEqual(r["brutaProxima"], 7.5 / 0.9)
        self.assertAlmostEqual(r["litrosProxima"], 300.0)

    def test_sin_lluvia_y_tope_raw(self):
        e = ("{et0Pasada:[4,4,4,4,4,4,4],kcPasada:[1,1,1,1,1,1,1],lluviaPasada:[0,0,0,40,0,0,0],"
             "et0Proxima:[4,4,4,4,4,4,4],kcProxima:[1,1,1,1,1,1,1],raw:5,eficiencia:1,superficieM2:0}")
        r = self._run(f"B.necesidad({e})")
        self.assertAlmostEqual(r["netaPasada"], 0.0)       # 40 mm > 28 mm de ETc
        self.assertAlmostEqual(r["sobrante"], 5.0)         # 12 mm sobrantes, tope RAW 5
        self.assertAlmostEqual(r["netaProxima"], 23.0)
        self.assertIsNone(r["litrosProxima"])
        r2 = self._run("B.necesidad({et0Pasada:[4,4,4,4,4,4,4],kcPasada:[1,1,1,1,1,1,1],lluviaPasada:[0,0,0,0,0,0,0],"
                       "et0Proxima:[4,4,4,4,4,4,4],kcProxima:[1,1,1,1,1,1,1],raw:5,eficiencia:0.75,superficieM2:10})")
        self.assertAlmostEqual(r2["brutaPasada"], 28 / 0.75)
        self.assertAlmostEqual(r2["litrosPasada"], 280 / 0.75)

    def test_raw_kc_fase_y_dias_incompletos(self):
        olivo = "{Kc_ini:.65,Kc_mid:.7,Kc_end:.7,Kc_fuera_temporada:.5,Zr_m:1.2,p:.65}"
        self.assertAlmostEqual(self._run(f"B.raw({olivo},{{agua_disponible_mm_por_m:130}})"), 0.65 * 130 * 1.2)
        self.assertAlmostEqual(self._run(f"B.kcDeFase({olivo},'desarrollo')"), 0.675)
        self.assertAlmostEqual(self._run(f"B.kcDeFase({olivo},'fuera')"), 0.5)
        r = self._run("B.necesidad({et0Pasada:[4,null,4,4,4,4,4],kcPasada:[1,1,1,1,1,1,1],lluviaPasada:[0,0,0,0,0,0,0],"
                      "et0Proxima:[4,4,4,4,4,4,4],kcProxima:[1,1,1,1,1,1,1],raw:5,eficiencia:1,superficieM2:1})")
        self.assertIsNone(r["netaPasada"])
        self.assertIsNone(r["netaProxima"])
        # tomate fuera de ciclo: Kc null -> ETc 0
        self.assertAlmostEqual(self._run("B.etc([null,null,null,null,null,null,null],[3,3,3,3,3,3,3])"), 0.0)
        # auditoria 10 (R1): una serie que no tiene exactamente 7 numeros no da total
        self.assertIsNone(self._run("B.etc([1,1,1,1,1,1],[2,2,2,2,2,2])"))
        self.assertIsNone(self._run("B.suma([2,2,2,2,2,2])"))
        self.assertIsNone(self._run("B.suma(['2','3',1,1,1,1,1])"))
        self.assertIsNone(self._run("B.etc([1],[2,2,2,2,2,2,2])"))
        self.assertAlmostEqual(self._run("B.suma([2,2,2,2,2,2,2])"), 14.0)

    def test_pagina_sin_cookies_ni_envios(self):
        txt = "".join((PW / "site" / f).read_text(encoding="utf-8") for f in ("index.html", "app.js", "balance.js"))
        for prohibido in ("document.cookie", "localStorage", "sessionStorage", "method=\"post\"", "XMLHttpRequest",
                          "googletagmanager", "analytics", "sendBeacon"):
            self.assertNotIn(prohibido, txt)


@unittest.skipUnless(HAVE_ML, "necesita pandas")
class Regla036(unittest.TestCase):
    """03.6 (config/thresholds_v3_6.json): ayer con HGB-S0 si hay < 50 % de estaciones; aviso si la semana cambia > 1 %."""

    def _estaciones(self, n):
        return [{"punto_id": f"IB{i:02d}", "lat": str(39.0 + 0.1 * i), "lon": "3.0"} for i in range(n)]

    def _d(self, f):
        import pandas as pd
        return pd.DataFrame([{"punto_id": "P0", "lat": 39.05, "lon": 3.0, "date": (f - timedelta(days=k)).isoformat(),
                              "et0_corr": 1.0, "et0_loso": float("nan")} for k in (2, 1)])

    def test_ayer_con_menos_de_la_mitad_queda_hgb(self):
        f = date(2027, 1, 5)
        est = self._estaciones(9)
        ayer, antes = (f - timedelta(days=1)).isoformat(), (f - timedelta(days=2)).isoformat()
        ver = {(s["punto_id"], antes): {"et0": 3.0} for s in est[:4]}
        ver.update({(s["punto_id"], ayer): {"et0": 3.0} for s in est[:4]})       # 4 de 9 < 50 %
        d = S.anadir_media_idw(self._d(f), f, ver, est, ayer_min_frac=0.5)
        self.assertEqual(list(d["et0_media"]), [2.0, 1.0])                        # anteayer sin umbral; ayer, HGB-S0
        ver.update({(est[4]["punto_id"], ayer): {"et0": 3.0}})                    # 5 de 9
        d = S.anadir_media_idw(self._d(f), f, ver, est, ayer_min_frac=0.5)
        self.assertEqual(list(d["et0_media"]), [2.0, 2.0])
        d = S.anadir_media_idw(self._d(f), f, {k: v for k, v in ver.items() if k[0] == "IB00"}, est)   # sin umbral
        self.assertEqual(list(d["et0_media"]), [2.0, 2.0])

    def test_aviso_si_la_semana_cambia_desde_el_lunes(self):
        G = S._reg()
        M = date(2026, 12, 28)
        p = {"punto_id": "P0", "lat": "39.5", "lon": "2.7", "altitud_m": "50", "dominio": "dentro", "estacion_cercana": "IB04",
             "dist_estacion_km": "5"}
        clim = {"IB04": {w: 1.0 for w in range(1, 54)}}
        lun = {"emision": M.isoformat(), "puntos": {"P0": {"e": [1.0] * 7, "l": [0] * 7, "p": [1.0] * 7}}}
        for ult, aviso in ((1.0, None), (1.001, None), (1.2, 7.0)):
            f = M + timedelta(days=1)
            # la emision del martes cubre del martes pasado (sin dato: manda la del lunes) al lunes de hoy
            hoy = {"emision": f.isoformat(), "puntos": {"P0": {"e": [None] + [ult] * 6, "l": [0] * 7, "p": [1.0] * 7}}}
            q = S.ficha_punto(p, {M: lun, f: hoy}, G, M, f, clim, {})
            self.assertEqual(q.get("et0_pasada_lunes"), aviso)


if __name__ == "__main__":
    unittest.main()
