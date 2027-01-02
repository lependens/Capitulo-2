"""Estudio 15, adenda 2: la descarga de la C. Valenciana (sin red): peticion igual que la del 10 y cupo."""
import csv
import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def cargar(key, path):
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, ROOT / path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


O15 = cargar("e15_openmeteo_t", "studies/15_modelos_por_zonas/openmeteo.py")
O10 = cargar("e10_openmeteo_t15", "studies/10_mas_regiones/openmeteo.py")
O11 = cargar("e11_openmeteo_t15", "studies/11_aragon/openmeteo.py")


def apuntar(raw, trozos, cuando):
    """Crudos y manifiesto inventados para esos trozos, como si se pidieran en 'cuando'. Devuelve las ponderadas."""
    from openmeteo_et0 import client, store
    total = 0.0
    for st, ini, fin in trozos:
        params = client.build_params("archive", st, start=ini, end=fin)
        store.save_raw("archive", st.code, f"{ini}_{fin}", client.build_url("archive", params),
                       json.dumps({"x": st.code}).encode(), raw_dir=raw, now=cuando)
        total += client.call_weight(params)
    return total


class Descarga(unittest.TestCase):
    def test_tres_anios_de_las_56_con_las_coordenadas_del_10(self):
        trozos = O15._d4().trozos("archive", O15.CATALOGO)
        self.assertEqual(len(trozos), 168)
        self.assertEqual(len({s.code for s, _, _ in trozos}), 56)
        with open(O15.CATALOGO_10, newline="", encoding="utf-8") as f:
            del10 = list(csv.DictReader(f))
        with open(O15.CATALOGO, newline="", encoding="utf-8") as f:
            nuestro = list(csv.DictReader(f))
        sin_fechas = lambda filas: [{k: v for k, v in r.items() if not k.startswith("fecha")} for r in filas]
        self.assertEqual(sin_fechas(nuestro), sin_fechas(del10))
        self.assertEqual({(a, b) for _, a, b in trozos},
                         {(f"{y}-01-01", f"{y}-12-31") for y in (2017, 2018, 2019)})

    def test_la_peticion_es_la_del_10_salvo_las_fechas(self):
        from openmeteo_et0 import client
        nuestras = {s.code: client.build_params("archive", s, start=a, end=b)
                    for s, a, b in O15._d4().trozos("archive", O15.CATALOGO)}
        del10 = {s.code: client.build_params("archive", s, start=a, end=b)
                 for s, a, b in O10.D4.trozos("archive", O10.CATALOGOS["archive"])}
        self.assertEqual(set(nuestras), set(del10))
        for s, p in nuestras.items():
            for k in ("start_date", "end_date"):
                p.pop(k), del10[s].pop(k)
            self.assertEqual(p, del10[s])

    def test_los_cupos_del_10_y_del_11_descuentan_lo_del_15(self):
        now = datetime.now(timezone.utc).replace(hour=1, minute=0, second=0, microsecond=0)
        trozos = O15._d4().trozos("archive", O15.CATALOGO)[:20]
        with tempfile.TemporaryDirectory() as t:
            r, r10, r4, r53, r15 = (Path(t) / x for x in ("r", "r10", "r4", "r53", "r15"))
            for x in (r, r10, r4, r53, r15):
                x.mkdir()
            kw10 = {"now": now, "raw": r10, "raw064": r4, "raw053": r53, "raw15": r15}
            kw11 = {"now": now, "raw": r, "raw10": r10, "raw064": r4, "raw053": r53, "raw15": r15}
            antes10, antes11 = O10.presupuesto(6500, 1e9, **kw10), O11.presupuesto(6500, 1e9, **kw11)
            gasto = apuntar(r15, trozos, now)
            self.assertGreater(gasto, 400)
            self.assertAlmostEqual(antes10 - O10.presupuesto(6500, 1e9, **kw10), gasto, delta=1)
            self.assertAlmostEqual(antes11 - O11.presupuesto(6500, 1e9, **kw11), gasto, delta=1)

    def test_cupo_propio(self):
        now = datetime.now(timezone.utc).replace(hour=1, minute=0, second=0, microsecond=0)
        trozos = O15._d4().trozos("archive", O15.CATALOGO)
        with tempfile.TemporaryDirectory() as t:
            raw, otro = Path(t) / "raw", Path(t) / "otro"
            raw.mkdir()
            self.assertEqual(O15.presupuesto(now, raw, otros=[]), 3500)
            mio = apuntar(raw, trozos[:20], now)
            self.assertAlmostEqual(O15.presupuesto(now, raw, otros=[]), 3500 - mio, delta=1)
            ajeno = apuntar(otro, trozos, now)                       # ~4.400 de otra descarga
            self.assertAlmostEqual(O15.presupuesto(now, raw, otros=[otro]),
                                   min(9000 - 1660 - ajeno, 3500) - mio, delta=1)
            apuntar(otro, trozos, now.replace(minute=30))
            self.assertEqual(O15.presupuesto(now, raw, otros=[otro]), 0)


if __name__ == "__main__":
    unittest.main()
