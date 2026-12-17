"""Tests de la fase 1c del prototipo web: registro de previsiones, ensamblado de la semana en curso, verdad de la
sonda O1 y marcador (con un caso hecho a mano). Solo biblioteca estandar (y node para balance.js, si esta)."""
import csv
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
NODE = shutil.which("node")


def _load(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


sys.path.insert(0, str(PW))
R = _load("registro", PW / "registro.py")
V = _load("verdad", PW / "verdad.py")
MK = _load("marcador", PW / "marcador.py")

M = date(2026, 12, 14)   # lunes


def entrada(emision, puntos):
    e = emision
    return {"emision": e.isoformat(), "dias_est": [(e - timedelta(days=7 - i)).isoformat() for i in range(7)],
            "dias_prev": [(e + timedelta(days=i)).isoformat() for i in range(7)], "puntos": puntos}


class Registro(unittest.TestCase):
    def test_se_escribe_una_vez_y_hay_indice(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self.assertTrue(R.escribir(entrada(M, {"P1": {"e": [1] * 7, "p": [2] * 7}}), tmp))
            self.assertFalse(R.escribir(entrada(M, {"P1": {"e": [9] * 7, "p": [9] * 7}}), tmp))   # no se pisa
            R.escribir(entrada(M + timedelta(days=1), {"IB04": {"e": [1] * 7, "p": [2] * 7}}), tmp)
            reg = R.cargar(tmp)
            self.assertEqual(reg[M]["puntos"]["P1"]["p"], [2] * 7)
            idx = json.loads((tmp / "indice.json").read_text())
            self.assertEqual([x["emision"] for x in idx], ["2026-12-14", "2026-12-15"])
            self.assertEqual(idx[1]["estaciones"], ["IB04"])
            self.assertEqual(len(idx[0]["sha256"]), 64)

    def test_ensamblado_lunes_miercoles_y_domingo(self):
        e = [10, 11, 12, 13, 14, 15, 16]                  # dias emision-7 .. emision-1
        p = [20, 21, 22, 23, 24, 25, 26]                  # dias emision .. emision+6
        lun = entrada(M, {"X": {"e": e, "p": p}})
        self.assertEqual(R.ensamblar(lun, "X", M), (p, ["prev"] * 7))
        mie = entrada(M + timedelta(days=2), {"X": {"e": e, "p": p}})
        vals, tipos = R.ensamblar(mie, "X", M)            # lunes y martes estimados + 5 previstos
        self.assertEqual(vals, [15, 16, 20, 21, 22, 23, 24])
        self.assertEqual(tipos, ["est", "est", "prev", "prev", "prev", "prev", "prev"])
        dom = entrada(M + timedelta(days=6), {"X": {"e": e, "p": p}})
        self.assertEqual(R.ensamblar(dom, "X", M)[0], [11, 12, 13, 14, 15, 16, 20])
        self.assertEqual(R.ensamblar(mie, "otro", M)[0], [None] * 7)

    def test_ultima_estimacion_usa_la_emision_mas_reciente(self):
        reg = {M: entrada(M, {"X": {"e": [1] * 7, "p": [0] * 7}}),
               M + timedelta(days=2): entrada(M + timedelta(days=2), {"X": {"e": [2] * 7, "p": [0] * 7}})}
        dias = R.dias(M - timedelta(days=7))              # semana anterior: M-7 .. M-1
        # M-7 y M-6 solo los cubre la emision del lunes; M-5..M-1, la del miercoles (mas reciente)
        self.assertEqual(R.ultima_estimacion(reg, "X", dias), [1, 1, 2, 2, 2, 2, 2])


class Verdad(unittest.TestCase):
    def _capturas(self, tmp, filas):
        cols = ["run_id", "captura_utc", "estacion", "consulta", "fecha_civil", "fecha_raw", "EtPMon", "Precipitacion"]
        tmp.mkdir(parents=True, exist_ok=True)
        porfich = {}
        for r in filas:
            porfich.setdefault(r["captura_utc"][:10], []).append(r)
        for fch, rows in porfich.items():
            with open(tmp / f"{fch}.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
                w.writeheader()
                for r in rows:
                    w.writerow({c: r.get(c, "") for c in cols})

    def test_ultima_captura_por_estacion_y_dia(self):
        with tempfile.TemporaryDirectory() as tmp:
            cap = Path(tmp)
            self._capturas(cap, [
                {"captura_utc": "2026-12-15T06:41:00Z", "estacion": "IB04", "fecha_civil": "2026-12-14", "EtPMon": "0.9", "Precipitacion": "0"},
                {"captura_utc": "2026-12-15T09:41:00Z", "estacion": "IB04", "fecha_civil": "2026-12-14", "EtPMon": "1.1", "Precipitacion": "2.5"},
                {"captura_utc": "2026-12-16T00:41:00Z", "estacion": "IB04", "fecha_civil": "2026-12-14", "EtPMon": "", "Precipitacion": ""},
                {"captura_utc": "2026-12-15T09:41:00Z", "estacion": "IB05", "fecha_civil": "2026-12-14", "EtPMon": "-1"},
                {"captura_utc": "2026-12-15T09:41:00Z", "estacion": "IB99", "fecha_civil": "2026-12-14", "EtPMon": "3"},
            ])
            v = V.cargar(["IB04", "IB05"], M, cap)
        self.assertEqual(v[("IB04", "2026-12-14")]["et0"], 1.1)      # la ultima con EtPMon valida
        self.assertEqual(v[("IB04", "2026-12-14")]["lluvia"], 2.5)
        self.assertNotIn(("IB05", "2026-12-14"), v)                  # negativa: no vale
        self.assertNotIn(("IB99", "2026-12-14"), v)
        et0, _, fu = V.semana(v, "IB04", R.dias(M))
        self.assertEqual(et0[0], 1.1)
        self.assertFalse(V.completa(et0))
        self.assertEqual(fu, [V.FUENTE_CAP])

    def test_capturas_reales_del_repo(self):
        if not V.CAPTURAS.exists():
            self.skipTest("sin capturas O1")
        v = V.cargar(["IB04"], date(2026, 12, 1))
        self.assertIn(("IB04", "2026-12-01"), v)


class Marcador(unittest.TestCase):
    def test_caso_a_mano(self):
        w = lambda k: M + timedelta(days=k)  # noqa: E731
        reg = {
            M: entrada(M, {"IB04": {"e": [0.8] * 7, "p": [1.2] * 7}, "IB06": {"e": [2.0] * 7, "p": [2.2] * 7}}),
            w(2): entrada(w(2), {"IB04": {"e": [0, 0, 0, 0, 0, 1.0, 1.0], "p": [1.1] * 7}}),
            w(4): entrada(w(4), {"IB04": {"e": [0, 0, 0, 1.0, 1.0, 1.0, 1.0], "p": [0.9] * 7}}),
            w(7): entrada(w(7), {"IB04": {"e": [1.05] * 7, "p": [0] * 7}}),
        }
        ver = {}
        for i, d in enumerate(R.dias(M)):
            ver[("IB04", d.isoformat())] = {"et0": 1.0, "lluvia": 0.0, "fuente": "x"}
            ver[("IB06", d.isoformat())] = {"et0": 2.0, "lluvia": 0.0, "fuente": "x"}
            if i < 6:
                ver[("IB05", d.isoformat())] = {"et0": 1.0, "lluvia": 0.0, "fuente": "x"}   # le falta el domingo
        clim = {s: {w_: 0.9 for w_ in range(1, 54)} for s in ("IB04", "IB05", "IB06")}
        res = MK.calcular(reg, ver, clim, hoy=w(8), estaciones=["IB04", "IB05", "IB06"])
        self.assertEqual(len(res["semanas"]), 1)
        s = res["semanas"][0]
        self.assertEqual(s["sin_verdad_completa"], ["IB05"])
        det = s["estaciones"]["IB04"]
        # a) 7 x 1,2 = 8,4; b) 1 + 1 + 5 x 1,1 = 7,5; c) 4 x 1 + 3 x 0,9 = 6,7; d) 7 x 0,9 = 6,3;
        # e) 7 x 0,8 = 5,6; f) 7 x 1,05 = 7,35; real 7
        for k, v in (("a_lunes", 8.4), ("b_miercoles", 7.5), ("c_viernes", 6.7), ("d_clima", 6.3),
                     ("e_pasada", 5.6), ("f_estimada", 7.35), ("real_mm", 7.0)):
            self.assertAlmostEqual(det[k], v, places=6, msg=k)
        self.assertIsNone(s["estaciones"]["IB06"]["b_miercoles"])
        a = s["metodos"]["a_lunes"]            # IB04 |8,4-7| = 1,4 e IB06 |15,4-14| = 1,4; real medio 10,5
        self.assertEqual(a["n"], 2)
        self.assertAlmostEqual(a["mae_mm"], 1.4, places=3)
        self.assertAlmostEqual(a["real_media_mm"], 10.5, places=3)
        self.assertAlmostEqual(a["pct"], 13.33, places=2)
        b = s["metodos"]["b_miercoles"]
        self.assertEqual((b["n"], b["mae_mm"], b["pct"]), (1, 0.5, 7.14))
        self.assertAlmostEqual(s["metodos"]["c_viernes"]["mae_mm"], 0.3, places=3)
        self.assertAlmostEqual(s["metodos"]["d_clima"]["mae_mm"], (0.7 + 7.7) / 2, places=3)   # IB06: 6,3 vs 14
        aj = res["ajuste_mitad_semana"]
        self.assertEqual(aj["n"], 1)
        self.assertAlmostEqual(aj["a_lunes"]["mae_mm"], 1.4, places=3)
        self.assertAlmostEqual(aj["b_miercoles"]["mae_mm"], 0.5, places=3)
        self.assertAlmostEqual(aj["c_viernes"]["mae_mm"], 0.3, places=3)
        self.assertEqual(res["acumulado"]["a_lunes"]["n"], 2)

    def test_semana_sin_cerrar_no_se_puntua(self):
        reg = {M: entrada(M, {"IB04": {"e": [1] * 7, "p": [1] * 7}})}
        res = MK.calcular(reg, {}, {}, hoy=M + timedelta(days=6), estaciones=["IB04"])   # domingo: aun no cerrada
        self.assertEqual(res["semanas"], [])

    def test_marcador_guardado(self):
        p = PW / "site/data/marcador.json"
        if not p.exists():
            self.skipTest("sin marcador")
        d = json.loads(p.read_text(encoding="utf-8"))
        self.assertIn("estudio 04", d["aviso"])
        self.assertEqual(d["metodos"], MK.METODOS)


@unittest.skipUnless(NODE, "node no instalado")
class SemanaEnCursoPagina(unittest.TestCase):
    def test_riego_de_la_semana_a_mano(self):
        # Semana pasada: ET0 2/dia, Kc 0,5 -> ETc 7; lluvia 10 mm efectiva -> sobran 3 (tope RAW 101,4).
        # Esta semana (miercoles): ET0 3/dia, Kc 0,5 -> ETc 10,5; lluvia del lunes 1 mm (>= 0,2 x 3 = 0,6, cuenta)
        # y del martes 0,5 (< 0,6, no cuenta); la del resto no se conoce. Neto 10,5 - 3 - 1 = 6,5; bruto / 0,9.
        js = ("const B=require(%s);console.log(JSON.stringify(B.semanaEnCurso({et0Pasada:[2,2,2,2,2,2,2],"
              "kcPasada:[.5,.5,.5,.5,.5,.5,.5],lluviaPasada:[0,0,10,0,0,0,0],raw:101.4,"
              "et0Semana:[3,3,3,3,3,3,3],kcSemana:[.5,.5,.5,.5,.5,.5,.5],lluviaSemana:[1,0.5,null,null,null,null,null],"
              "pasados:[true,true,false,false,false,false,false],"
              "eficiencia:.9,superficieM2:36})))") % json.dumps(str(PW / "site/balance.js"))
        r = json.loads(subprocess.run([NODE, "-e", js], check=True, capture_output=True, text=True).stdout)
        self.assertAlmostEqual(r["sobrante"], 3.0)
        self.assertAlmostEqual(r["etcSemana"], 10.5)
        self.assertAlmostEqual(r["lluviaEfectiva"], 1.0)
        self.assertAlmostEqual(r["neta"], 6.5)
        self.assertAlmostEqual(r["bruta"], 6.5 / 0.9)
        self.assertAlmostEqual(r["litros"], 6.5 / 0.9 * 36)

    def _sem(self, extra):
        js = ("const B=require(%s);console.log(JSON.stringify(B.semanaEnCurso({et0Pasada:[2,2,2,2,2,2,2],"
              "kcPasada:[.5,.5,.5,.5,.5,.5,.5],raw:101.4,et0Semana:[3,3,3,3,3,3,3],kcSemana:[.5,.5,.5,.5,.5,.5,.5],"
              "eficiencia:.9,superficieM2:36," + extra + "})))") % json.dumps(str(PW / "site/balance.js"))
        return json.loads(subprocess.run([NODE, "-e", js], check=True, capture_output=True, text=True).stdout)

    def test_lluvia_pasada_desconocida_no_es_cero(self):
        # auditoria 10 (C1/C2): un dia ya pasado sin lluvia deja la semana sin resultado, no como si no lloviera
        r = self._sem("lluviaPasada:[0,0,10,0,0,0,0],lluviaSemana:[null,0.5,null,null,null,null,null],"
                      "pasados:[true,true,false,false,false,false,false]")
        self.assertTrue(r["lluviaDesconocida"])
        self.assertIsNone(r["neta"])
        r = self._sem("lluviaPasada:[0,0,null,0,0,0,0],lluviaSemana:null")      # SiAR de la semana pasada con hueco
        self.assertTrue(r["lluviaDesconocida"])
        self.assertIsNone(r["neta"])
        # sin mascara (lunes, media historica): la lluvia no se cuenta y hay resultado
        r = self._sem("lluviaPasada:[0,0,10,0,0,0,0],lluviaSemana:null")
        self.assertFalse(r["lluviaDesconocida"])
        self.assertAlmostEqual(r["neta"], 7.5)


if __name__ == "__main__":
    unittest.main()


class MediaIdwSinPropiaEstacion(unittest.TestCase):
    def test_idw_a_mano(self):
        I = _load("prototipo_idw", PW / "idw.py")
        pos = {"A": (39.0, 2.0), "B": (39.0, 2.2)}
        # punto equidistante: media simple; en la posicion de A: el valor de A; excluyendo A: el de B
        lat, lon = 39.0, 2.1
        self.assertAlmostEqual(I.idw(lat, lon, {"A": 2.0, "B": 4.0}, pos), 3.0, places=6)
        self.assertEqual(I.idw(39.0, 2.0, {"A": 2.0, "B": 4.0}, pos), 2.0)
        self.assertEqual(I.idw(39.0, 2.0, {"A": 2.0, "B": 4.0}, pos, excluir="A"), 4.0)
        self.assertIsNone(I.idw(lat, lon, {"A": None}, pos))
        self.assertEqual(I.media(2.0, 4.0), 3.0)
        self.assertEqual(I.media(2.0, None), 2.0)              # sin IDW ese dia, HGB-S0 solo
        self.assertIsNone(I.media(None, 4.0))

    def test_marcador_usa_la_estimacion_sin_la_estacion(self):
        reg = {M + timedelta(days=7): entrada(M + timedelta(days=7),
                                              {"IB04": {"e": [1.0] * 7, "eL": [2.0] * 7, "p": [0] * 7}})}
        pred = MK.predicciones(reg, {}, "IB04", M)
        self.assertEqual(pred["f_estimada"], [2.0] * 7)
        self.assertEqual(MK.sin_propia_desde(reg), (M + timedelta(days=7)).isoformat())
        reg2 = {M + timedelta(days=7): entrada(M + timedelta(days=7), {"IB04": {"e": [1.0] * 7, "p": [0] * 7}})}
        self.assertEqual(MK.predicciones(reg2, {}, "IB04", M)["f_estimada"], [1.0] * 7)   # antes: la servida
        self.assertIsNone(MK.sin_propia_desde(reg2))
