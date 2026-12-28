"""App de riego: horas por sector, copa, riego hecho, cuaderno, SIGPAC y textos ES/CA."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "prototipo_web" / "site"
SITE = WEB / "app"
NODE = shutil.which("node")

DATOS = """
const S=require('./sectores.js'), B=require('../balance.js'), C=require('./cultivos.js'), Q=require('./cuaderno.js'), r=(v)=>Array(7).fill(v);
const dias=(a)=>[0,1,2,3,4,5,6].map(i=>new Date(Date.parse(a)+i*864e5).toISOString().slice(0,10));
const d={estaciones:{},dias_pasada:dias('2027-06-07'),dias_semana:dias('2027-06-14'),
 cultivos:{citricos:{Kc_ini:.5,Kc_mid:.5,Kc_end:.5,fases_dias:[60,90,120,95],inicio:'01-01',Kc_fuera_temporada:null,Zr_m:1.2,p:.5}},
 suelos:{franco_arenoso:{agua_disponible_mm_por_m:130}},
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

    def test_kc_igual_que_los_datos_semanales(self):
        # el calendario de la app reproduce balance.kc_series del 05 en los 6 cultivos de cada semana guardada
        n = 0
        for f in sorted((WEB / "data").glob("semana_*.json")) + [WEB / "data" / "ultimo.json"]:
            for c, k in json.loads(f.read_text(encoding="utf-8")).get("kc", {}).items():
                for lado, ds in (("pasada", "dias_pasada"), ("proxima", "dias_semana")):
                    u = json.loads(f.read_text(encoding="utf-8"))
                    if ds not in u or lado not in k:
                        continue
                    v = self.js(f"C.kcSerie({json.dumps(u['cultivos'][c])},{json.dumps(u[ds])},'')")
                    for a, b in zip(v, k[lado]):
                        if b is None:
                            self.assertIsNone(a)
                        else:
                            self.assertAlmostEqual(a, b, places=3)
                    n += 1
        self.assertGreater(n, 11)

    def test_kc_todo_el_anio_igual_que_el_05(self):
        import datetime as dt
        import sys
        sys.path.insert(0, str(WEB.parents[1] / "studies" / "05_balance_hidrico"))
        import balance
        ds = [dt.date(2027, 1, 1) + dt.timedelta(i) for i in range(731)]   # 2028 es bisiesto
        for c, cu in json.loads((WEB / "data" / "ultimo.json").read_text(encoding="utf-8"))["cultivos"].items():
            kc, act, _ = balance.kc_series(cu, ds)
            v = self.js(f"C.kcSerie({json.dumps(cu)},{json.dumps([str(x) for x in ds])},'')")
            for a, b, on in zip(v, kc, act):
                self.assertAlmostEqual(a, b, places=9, msg=c) if on else self.assertIsNone(a, c)

    def test_copa(self):
        cit = self.js("[0,20,35,50,70].map(x=>C.conCopa('citricos',{Kc_ini:.7,Kc_mid:.65,Kc_end:.7},x).Kc_mid)")
        for a, b in zip(cit, (.65, .45, .525, .60, .65)):       # T12: 20, 50 y 70 % de copa
            self.assertAlmostEqual(a, b)
        self.assertEqual(self.js("[0,20,50,70].map(x=>C.conCopa('citricos',{Zr_m:1.2},x).Zr_m)"), [1.2, .8, 1.1, 1.2])   # T22
        alm = self.js("[0,20,35,50,70].map(x=>C.conCopa('almendro',{Kc_ini:.4,Kc_mid:.9,Kc_end:.65,Kc_fuera_temporada:.2},x).Kc_mid)")
        self.assertAlmostEqual(alm[0], .9)
        self.assertAlmostEqual(alm[4], .9)
        self.assertEqual(alm[1:], sorted(alm[1:]))
        self.assertAlmostEqual(alm[1], .15 + .75 * .4 / .7 ** (1 / 6))   # ec. 98: 2 x 0,2 frente a 0,7^(1/6)
        self.assertEqual(self.js("C.conCopa('maiz',{Kc_mid:1.2},20).Kc_mid"), 1.2)
        self.assertEqual(self.js("[S.plan(d,'baleares',p,s).adulto,S.plan(d,'baleares',p,Object.assign({},s,{copa:50})).adulto]"), [True, False])

    def test_riego_hecho(self):
        # 20 mm brutos en la semana, 5 riegos (L, M, J, V, D); el miercoles, con 8 mm regados, faltan 12 en 3 dias
        r = self.js("S.plan(d,'baleares',p,s,{hoy:2,mm:[4,4,0,0,0,0,0]})")
        self.assertAlmostEqual(r["falta"], 12)
        self.assertEqual((r["estado"], r["n"], r["minutos"]), ("riega", 3, 150))
        # si hoy ya se ha regado, hoy no cuenta
        self.assertEqual(self.js("S.plan(d,'baleares',p,s,{hoy:3,mm:[4,4,0,4,0,0,0]}).n"), 2)
        self.assertEqual(self.js("S.plan(d,'baleares',p,s,{hoy:3,mm:[10,10,0,0,0,0,0]}).estado"), "hecho")
        self.assertTrue(self.js("S.plan(d,'baleares',p,s,{hoy:6,mm:[4,0,0,0,0,0,4]}).sinDias"))
        # sin apuntes, o con datos de otra semana, el plan no cambia
        self.assertEqual(self.js("S.plan(d,'baleares',p,s,{hoy:3,mm:[0,0,0,0,0,0,0]})"), self.js("S.plan(d,'baleares',p,s)"))
        self.assertEqual(self.js("S.plan(d,'baleares',p,s,{hoy:-1,mm:[4,4,0,0,0,0,0]}).n"), 5)
        self.assertAlmostEqual(self.js("Q.mm(S.instalacion(s),150)"), 4)

    def test_cultivos_nuevos(self):
        self.assertEqual(self.js("S.plan(d,'baleares',p,Object.assign(S.sectorNuevo('maiz'),{inicio:''})).estado"), "sin_fecha")
        r = self.js("S.plan(d,'baleares',p,Object.assign(S.sectorNuevo('maiz'),{inicio:'2027-04-01'}))")   # dia 75: Kc medio 1,2
        self.assertAlmostEqual(r["etc"], 1.2 * 42)
        self.assertEqual(self.js("S.plan(d,'baleares',p,Object.assign(S.sectorNuevo('maiz'),{inicio:'2026-04-01'})).estado"), "sin_cultivo")
        self.assertEqual(self.js("Object.keys(S.PARTIDA).filter(c=>!C.EXTRA[c]).sort()"), ["almendro", "cesped", "citricos", "olivo", "tomate_verano", "vina"])
        self.assertEqual(self.js("Object.keys(C.EXTRA).filter(c=>!S.PARTIDA[c])"), [])

    def test_eficiencia_propia(self):
        self.assertAlmostEqual(self.js("S.plan(d,'baleares',p,Object.assign({},s,{ef:80})).bruta"), 22.5)
        # «0,9» en vez de 90 pedia cien veces mas agua: fuera de 30-100 se usa la habitual (90 %)
        self.assertEqual(self.js("[.9,9,120].map(x=>S.plan(d,'baleares',p,Object.assign({},s,{ef:x})).minutos)"), [150] * 3)
        self.assertEqual(self.js("S.limpiar({parcelas:[{id:'a',lat:39.6,lon:2.9,sectores:[Object.assign({},s,{ef:.9})]}]})[0].sectores[0].ef"), 0)

    def test_riegos_cortos_al_minuto(self):
        # 20 mm en 0,15 m2 = 3 L; con un gotero de 10 L/h son 18 min en 5 riegos: 4 min cada uno, no 5
        self.assertEqual(self.js("S.plan(d,'baleares',p,Object.assign({},s,{a:.5,b:.3,g:1,q:10})).minutos"), 4)

    def test_cuaderno(self):
        a = "{id:'a',tipo:'riego',fecha:'2027-06-14',p:'p1',s:'s0',parcela:'=X;1',cultivo:'citricos',sigpac:'7:1',min:150,mm:4}"
        self.assertEqual(self.js(f"Q.semana([{a}],'p1','s0',d.dias_semana)"), [4, 0, 0, 0, 0, 0, 0])
        self.assertEqual(self.js(f"Q.semana([{a}],'p1','s1',d.dias_semana)"), [0] * 7)
        malos = "{id:'b',tipo:'riego',fecha:'2027-02-30',min:1,mm:1},{id:'<i>',tipo:'nota',fecha:'2027-06-14'},{id:'c',tipo:'__proto__',fecha:'2027-06-14'},null"
        self.assertEqual([x["id"] for x in self.js(f"Q.limpiar({{apuntes:[{a},{malos}]}})")], ["a"])
        csv = self.js(f"Q.csv([{a}],['Fecha'],{{tipos:{{riego:'Riego'}},cultivos:{{citricos:'Cítricos'}}}})")
        self.assertIn("2027-06-14;Riego;\"'=X;1\";7:1;Cítricos;150;4;40;", csv)     # 4 mm = 40 m3/ha


class Pagina(unittest.TestCase):
    def setUp(self):
        self.ui = (SITE / "app.js").read_text(encoding="utf-8")
        self.tx = (SITE / "textos.js").read_text(encoding="utf-8")
        self.idx = (SITE / "index.html").read_text(encoding="utf-8")

    @unittest.skipUnless(NODE, "sin node")
    def test_claves_es_ca_iguales(self):
        codigo = ("const T=require('./textos.js');const c=(o,p='')=>Object.keys(o).flatMap(k=>o[k]&&typeof o[k]==='object'?"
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

    def test_app_sin_cobertura(self):
        sw = (SITE / "sw.js").read_text(encoding="utf-8")
        base = re.findall(r'"([^"]+)"', sw.split("var BASE = [")[1].split("]")[0])
        for u in base:
            self.assertTrue((SITE / u.split("?")[0]).exists(), u)
        for u in re.findall(r'(?:src|href)="([^"]+)"', self.idx):       # mismas versiones en la pagina y en la copia
            if "icono" not in u:
                self.assertIn(u, base)

    def test_enlaces_antiguos(self):
        self.assertIn('location.replace("./" + location.search + location.hash)', (WEB / "detalle.html").read_text(encoding="utf-8"))
        self.assertIn('href="app/"', (WEB / "index.html").read_text(encoding="utf-8"))
        self.assertTrue((WEB / "fuentes" / "ARCHIVO-OFL.txt").exists())


if __name__ == "__main__":
    unittest.main()
