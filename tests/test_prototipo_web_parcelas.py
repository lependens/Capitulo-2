"""«Mis parcelas»: horas de riego por sector, SIGPAC y textos ES/CA."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "prototipo_web" / "site"
NODE = shutil.which("node")

DATOS = """
const S=require('./sectores.js'), B=require('./balance.js'), r=(v)=>Array(7).fill(v);
const k={pasada:r(0.5),proxima:r(0.5),fase_proxima:r('media')};
const d={estaciones:{},cultivos:{citricos:{Kc_ini:.7,Kc_mid:.65,Kc_end:.7,Kc_fuera_temporada:null,Zr_m:1.2,p:.5}},
 suelos:{franco_arenoso:{agua_disponible_mm_por_m:130}},kc:{citricos:k},
 puntos:[{id:'P',lat:39.6,lon:2.9,alt:50,dominio:'dentro',et0_pasada:r(6),lluvia_pasada:r(0),semana_hoy:r(6),
          semana_hoy_tipo:['est','est','prev','prev','prev','prev','prev'],lluvia_semana:[3,0,null,null,null,null,null]}]};
const p={lat:39.61,lon:2.91}, s={cultivo:'citricos',sistema:'goteo',a:5,b:4,g:8,q:4,sup:0,dias:[true,true,false,true,true,false,true]};
"""


@unittest.skipUnless(NODE, "sin node")
class Calculo(unittest.TestCase):
    def js(self, expr):
        o = subprocess.run([NODE, "-e", DATOS + f"console.log(JSON.stringify({expr}))"], cwd=SITE, capture_output=True, text=True)
        self.assertEqual(o.returncode, 0, o.stderr)
        return json.loads(o.stdout)

    def test_horas_por_riego(self):
        r = self.js("S.plan(d,'baleares',p,s)")
        # ETc 21 mm - lluvia 3 mm = 18 netos; /0,9 = 20 mm; x 20 m2 = 400 L; / 32 L/h = 12,5 h; / 5 riegos = 2 h 30
        self.assertEqual(r["estado"], "riega")
        self.assertAlmostEqual(r["neta"], 18)
        self.assertAlmostEqual(r["lluvia"], 3)
        self.assertAlmostEqual(r["litros"], 400)
        self.assertEqual((r["n"], r["minutos"]), (5, 150))

    def test_mismo_balance_que_la_pagina_de_detalle(self):
        a, b = self.js("""[S.plan(d,'baleares',p,s).bruta, B.semanaEnCurso({et0Pasada:r(6),kcPasada:r(.5),lluviaPasada:r(0),
          raw:B.raw(d.cultivos.citricos,d.suelos.franco_arenoso),et0Semana:r(6),kcSemana:r(.5),lluviaSemana:d.puntos[0].lluvia_semana,
          pasados:[true,true,false,false,false,false,false],eficiencia:.9,superficieM2:20}).bruta]""")
        self.assertEqual(a, b)

    def test_aspersion_y_manta(self):
        i = self.js("[S.instalacion({sistema:'aspersion',a:12,b:12,g:9,q:1500}), S.instalacion({sistema:'superficie',sup:1000,q:20})]")
        self.assertEqual(i, [{"m2": 144, "lh": 1500}, {"m2": 1000, "lh": 20000}])

    def test_lluvia_que_falta_no_es_cero(self):
        self.assertEqual(self.js("(d.puntos[0].lluvia_semana=[3,null,null,null,null,null,null],S.plan(d,'baleares',p,s).estado)"), "sin_lluvia")

    def test_poca_agua_y_sin_caudal(self):
        self.assertEqual(self.js("(d.puntos[0].semana_hoy=r(1),S.plan(d,'baleares',p,s).estado)"), "nada")
        self.assertEqual(self.js("S.plan(d,'baleares',p,Object.assign({},s,{q:0})).estado"), "sin_caudal")
        self.assertEqual(self.js("S.plan(d,'baleares',{lat:39.0,lon:1.2},s).estado"), "fuera")

    def test_regiones(self):
        self.assertEqual(self.js("[S.regionDe(39.6,2.9),S.regionDe(37.4,-6),S.regionDe(41.4,2.1)]"), ["baleares", "peninsula", None])

    def test_wkt_sigpac(self):
        w = self.js("S.wkt('POLYGON((2 39,2.02 39,2.02 39.01,2 39.01,2 39),(2.001 39.001,2.002 39.001,2.002 39.002,2.001 39.001))')")
        self.assertAlmostEqual(w["lat"], 39.005)
        self.assertAlmostEqual(w["lon"], 2.01)
        self.assertEqual(w["contorno"][0], [39, 2])
        self.assertIsNone(self.js("S.wkt('nada')"))

    def test_lo_guardado_se_limpia(self):
        n = self.js("""S.limpiar({parcelas:[{id:'a1',nombre:'X',lat:39.6,lon:2.9,sectores:[s,{cultivo:'__proto__',sistema:'goteo',dias:s.dias}]},
          {id:'<b>',lat:39.6,lon:2.9,sectores:[]},{id:'b',lat:0,lon:0,sectores:[]},null]})""")
        self.assertEqual([(q["id"], len(q["sectores"])) for q in n], [("a1", 1)])
        self.assertEqual(self.js("S.limpiar(null)"), [])


class Pagina(unittest.TestCase):
    def setUp(self):
        self.ui = (SITE / "parcelas.js").read_text(encoding="utf-8")
        self.tx = (SITE / "textos_parcelas.js").read_text(encoding="utf-8")
        self.idx = (SITE / "index.html").read_text(encoding="utf-8")

    @unittest.skipUnless(NODE, "sin node")
    def test_claves_es_ca_iguales(self):
        codigo = ("const T=require('./textos_parcelas.js');const c=(o,p='')=>Object.keys(o).flatMap(k=>o[k]&&typeof o[k]==='object'?"
                  "[p+k,...c(o[k],p+k+'.')]:[p+k+':'+(String(o[k]).match(/\\{\\w+\\}/g)||[]).sort()]);console.log(JSON.stringify([c(T.es),c(T.ca)]))")
        es, ca = json.loads(subprocess.run([NODE, "-e", codigo], cwd=SITE, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(sorted(es), sorted(ca))

    def test_textos_usados_existen(self):
        claves = set(re.findall(r"\b(\w+):", self.tx))
        self.assertEqual({k for k in re.findall(r'\bt\("(\w+)"[,)]', self.ui) if k not in claves}, set())

    def test_errores_publicados(self):
        for x in ("7,4 %", "6,1 %", "8,6 %", "3,6 mm", "4,5 mm", "9 %"):
            self.assertEqual(self.tx.count(x), 2, x)

    def test_sin_cookies_ni_envios(self):
        txt = self.ui + self.idx + self.tx
        for x in ("document.cookie", "XMLHttpRequest", "sendBeacon", "googletagmanager", "fonts.googleapis", "<form", "POST"):
            self.assertNotIn(x, txt)
        self.assertEqual(sorted(re.findall(r"fetch\((\S+)", self.ui)), ["S.REGIONES[r].dir", "SIG", "SIG"])
        self.assertIn("© AEMET", self.tx)

    def test_enlaces_antiguos(self):
        self.assertIn('"#marcador"', self.idx)
        self.assertIn("detalle.html", self.idx)
        self.assertTrue((SITE / "fuentes" / "ARCHIVO-OFL.txt").exists())


if __name__ == "__main__":
    unittest.main()
