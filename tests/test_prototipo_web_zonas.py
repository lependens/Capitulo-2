"""Murcia y Castilla-La Mancha (preparadas, sin activar): ficha, rejilla, cadena simulada, SIAR y pagina."""
import csv
import importlib.util
import json
import re
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "prototipo_web"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))


def cargar(clave, path):
    spec = importlib.util.spec_from_file_location(clave, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[clave] = m
    spec.loader.exec_module(m)
    return m


try:
    import sklearn  # noqa: F401
    ZN = cargar("prototipo_semanal_zonas", WEB / "semanal_zonas.py")
    from openmeteo_et0 import store
    HAY = True
except Exception:  # noqa: BLE001
    HAY = False

F = date(2026, 12, 17)


def leer(p):
    with open(p, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class Fichas(unittest.TestCase):
    def test_error_es_el_del_07(self):
        for zona, reg, pct in (("murcia", "MU", 8.2), ("castilla_la_mancha", "CLM", 9.0)):
            f = json.loads((WEB / "zonas" / f"{zona}.json").read_text(encoding="utf-8"))
            m = [r for r in leer(ROOT / "studies/07_validacion_externa/results/metrics.csv")
                 if (r["region"], r["periodo"], r["method"]) == (reg, "TEST", "media_M_estrella")]
            self.assertEqual(f["error_et0"]["valor_pct"], pct)
            self.assertEqual(round(float(m[0]["mae_sem_pct"]), 1), pct)

    def test_estaciones_y_dominio(self):
        for zona, n in (("murcia", 29), ("castilla_la_mancha", 39)):
            f = json.loads((WEB / "zonas" / f"{zona}.json").read_text(encoding="utf-8"))
            clima = json.loads((WEB / "datos" / f"clima_{zona}.json").read_text(encoding="utf-8"))["clima"]
            self.assertEqual(len(f["estaciones"]), n)
            self.assertEqual(sorted(clima), sorted(f["estaciones"]))
            self.assertTrue(all(len(v) == 53 for v in clima.values()))
            amin, amax = f["dominio"]["altitud_min_m"], f["dominio"]["altitud_max_m"]
            for r in leer(WEB / "datos" / f"rejilla_{zona}.csv"):
                a = float(r["altitud_m"])
                d = "fuera_bajo" if a < amin else "fuera_alto" if a > amax else "sobre_800" if a > 800 else "dentro"
                self.assertEqual(r["dominio"], d, r["punto_id"])      # sin error publicado fuera de lo comprobado
                self.assertLess(float(r["dist_estacion_km"]), 100)

    def test_rejillas_sin_puntos_repetidos_entre_zonas(self):
        ids = [r["punto_id"] for z in ("peninsula", "murcia", "castilla_la_mancha") for r in leer(WEB / "datos" / f"rejilla_{z}.csv")]
        self.assertEqual(len(ids), len(set(ids)))


@unittest.skipUnless(HAY, "faltan dependencias")
class Cadena(unittest.TestCase):
    def test_gasto(self):
        g = ZN.gasto()
        self.assertEqual({z: v["llamadas"] for z, v in g.items()}, {"murcia": 146, "castilla_la_mancha": 868})
        for z, v in g.items():
            self.assertLessEqual(v["llamadas"], ZN.cod(z).MAX_PESO)

    def test_la_peninsula_no_cambia(self):
        P = cargar("prototipo_semanal_peninsula_z", WEB / "semanal_peninsula.py")
        ZN.cod("murcia")
        self.assertEqual((P.REGION, len(P.ficha()["estaciones"]), P.PRODUCT), ("peninsula", 126, "forecast_rejilla_peninsula"))

    def cadena(self, zona, t):
        S = ZN.cod(zona).S
        man = [r for r in store.read_manifest(S.RAW_DIR) if r["tag"] == F.isoformat() and r["station_code"] == "estaciones"]
        if not man:
            self.skipTest("sin descarga de Baleares de plantilla")
        tpl = json.loads(store.load_raw(man[-1]["file"], S.RAW_DIR))[0]
        rej = S.leer_rejilla(ZN.cod(zona).REJILLA)[:4]
        rj = t / "rejilla.csv"
        with open(rj, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rej[0]))
            w.writeheader()
            w.writerows(rej)
        propia, vecina = sorted(ZN.cod(zona).ficha()["estaciones"])[0], "J02"
        for d, e, v in ((t / "cap", propia, 9.0), (t / "cap_ae", vecina, 3.0)):
            d.mkdir()
            with open(d / "2026-12-17.csv", "w", encoding="utf-8") as fh:
                fh.write("captura_utc,estacion,fecha_civil,EtPMon,Precipitacion\n")
                for k in range(1, 8):
                    fh.write(f"2026-12-17T02:00:00Z,{e},{F - timedelta(days=k)},{v},0\n")
        ZN.descargar(zona, F, base=t, rejilla=rj, sleep=lambda s: None,
                     fetcher=lambda u: json.dumps([tpl] * len(u.split("latitude=")[1].split("&")[0].split(","))).encode())
        with mock.patch.object(ZN, "CAPTURAS_AE", t / "cap_ae"):
            self.assertTrue(ZN.calcular(zona, F, base=t, rejilla=rj, capturas=t / "cap"))
        return rj, rej, propia

    def test_cadena_simulada(self):
        V1 = cargar("publicar_v1_z", WEB / "publicar_v1.py")
        for zona in ("murcia", "castilla_la_mancha"):
            with self.subTest(zona), tempfile.TemporaryDirectory() as tmp:
                t = Path(tmp)
                rj, rej, propia = self.cadena(zona, t)
                reg = json.loads((t / "site" / zona / "registro" / f"{F}.json").read_text())["puntos"]
                e = reg[propia]
                self.assertEqual(e["eI"], [9.0] * 7)                                  # servida: su propio dato
                self.assertAlmostEqual(e["e"][0], 0.5 * e["eH"][0] + 4.5, places=2)
                self.assertAlmostEqual(e["eL"][0], 0.5 * e["eH"][0] + 1.5, places=2)  # marcador: M* y la red de al lado, sin ella
                doc = ZN.pagina(zona, F, base=t, rejilla=rj, capturas=t / "cap")
                self.assertEqual((doc["region"], doc["experimental"]), (zona, True))
                self.assertIn("8,2 %" if zona == "murcia" else "9,0 %", doc["errores_publicados"]["estimacion"])
                r = {"id": zona, "min_puntos": 1}
                self.assertEqual(V1.fallos(V1.region(doc, r), r), [])                 # cumple el contrato v1
                m = ZN.marcador(zona, F + timedelta(days=7), base=t, capturas=t / "cap")
                self.assertEqual(m["region"], zona)
                self.assertTrue(m["prevision_ahc_sin_estacion"])
                self.assertEqual(ZN.activas(t / "site"), [zona])

    def test_sin_registro_no_hay_pagina(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(ZN.pagina("murcia", F, base=tmp))
            self.assertIsNone(ZN.marcador("murcia", F, base=tmp))
            (Path(tmp) / "site").mkdir(exist_ok=True)
            self.assertEqual(ZN.activas(Path(tmp) / "site"), [])


class Siar(unittest.TestCase):
    def test_noche_y_semana(self):
        P = cargar("siar_zonas_t", ROOT / "tools/siar_peninsula.py")
        P.configurar("murcia_clm")
        est, act = P.estaciones(), P.activas()
        self.assertEqual(len(est), 68)
        self.assertEqual(sorted(P.provincias(est)), ["AB", "CR", "CU", "GU", "MU", "TO"])
        barridos = {}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(P, "huecos", return_value=[]):
            for k in range(7):
                hoy = date(2026, 12, 21) + timedelta(days=k)
                pet = P.peticiones(Path(tmp), hoy, est)
                self.assertLessEqual(len(pet), 24)                                    # una por minuto, antes de O1
                self.assertTrue(all(act[p] * ((b - a).days + 1) <= 70 for _c, p, a, b, _e in pet))
                self.assertLess(P.necesidad(pet)[1], 800)       # de 10.000 al dia
                for c, p, a, b, _e in pet:
                    if c == "barrido":
                        barridos.setdefault(p, set()).update((a + timedelta(days=i)).weekday() for i in range((b - a).days + 1))
        self.assertEqual({p: len(v) for p, v in barridos.items()}, {p: 7 for p in ("AB", "CR", "CU", "GU", "MU", "TO")})

    def test_por_defecto_sigue_la_peninsula(self):
        P = cargar("siar_pen_t", ROOT / "tools/siar_peninsula.py")
        self.assertEqual((P.RAW_REL, len(P.estaciones())), ("data/raw/siar_peninsula", 126 + len(P.SOLO_LLUVIA)))


class SinActivar(unittest.TestCase):
    def test_workflow_y_pagina(self):
        wf = (ROOT / ".github/workflows/prototipo_web.yml").read_text(encoding="utf-8")
        paso = wf.split("- name: Zonas nuevas - descargar y calcular")[1].split("- name:")[0]
        self.assertIn("vars.MURCIA_CLM_ACTIVA == 'si'", paso)
        idx = (WEB / "site/index.html").read_text(encoding="utf-8")
        for z in ("murcia", "castilla_la_mancha"):
            self.assertRegex(idx, rf'data-region="{z}"[^>]* hidden>')

    def test_aviso_de_cada_zona(self):
        self.assertIn('data-t="banner"', (WEB / "site/index.html").read_text(encoding="utf-8"))   # t() elige _pen o _zona
        app = (WEB / "site/app.js").read_text(encoding="utf-8")
        for k in ("banner:", "banner_pen:", "banner_zona:"):
            self.assertEqual(app.count(" " + k), 2, k)

    def test_cifras_de_la_pagina(self):
        app = (WEB / "site/app.js").read_text(encoding="utf-8")
        self.assertRegex(app, r'zona: \{ n: 29, e: "8,2"')
        alto = [r for r in leer(ROOT / "studies/07_1_local_sin_altitud/results/metrics_altitud.csv")
                if (r["region"], r["banda_altitud"], r["method"]) == ("CLM", "> 800 m", "media_MSTAR_T")][0]
        self.assertEqual((round(float(alto["mae_sem_pct"]), 1), int(alto["n_estaciones"])), (13.7, 5))
        self.assertRegex(app, r'zona: \{ n: 39, e: "9,0", e8: "13,7", n8: 5')
        for z in ("murcia", "castilla_la_mancha"):
            d = json.loads((WEB / "zonas" / f"{z}.json").read_text(encoding="utf-8"))["dominio"]
            dom = re.search(rf'dir: "data/{z}/", dom: \[(\d+), (\d+)\]', app).groups()
            self.assertEqual([float(x) for x in dom], [d["altitud_min_m"], d["altitud_max_m"]])


if __name__ == "__main__":
    unittest.main()
