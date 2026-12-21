"""Tests del boletin (fase 2): montaje del correo con un caso a mano, «nada a medias» y nada de datos personales en
la salida. Sin red: la API de Brevo se simula. El calculo usa node (site/balance.js); sin node se salta."""
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
PW = ROOT / "prototipo_web"
NODE = shutil.which("node")
spec = importlib.util.spec_from_file_location("prototipo_boletin", PW / "boletin.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

OLIVO = {"tipo": "arbol", "Kc_ini": 0.65, "Kc_mid": 0.7, "Kc_end": 0.7, "Kc_fuera_temporada": 0.5, "Zr_m": 1.2, "p": 0.65,
         "fases_dias": [30, 90, 60, 90], "inicio": "03-01"}
TOMATE = {"tipo": "horticola", "Kc_ini": 0.6, "Kc_mid": 1.15, "Kc_end": 0.8, "Kc_fuera_temporada": None, "Zr_m": 0.7,
          "p": 0.4, "fases_dias": [30, 40, 45, 30], "inicio": "04-15"}


def datos_mano(dominio="dentro"):
    pt = {"id": "P39.55_2.95", "lat": 39.55, "lon": 2.95, "alt": 60.0, "dominio": dominio, "est": "IB05", "dist_km": 9.0,
          "et0_pasada": [2.0] * 7, "om_pasada": [3.0] * 7, "lluvia_pasada": [0.0] * 7,
          "semana_lunes": [3.0] * 7, "semana_hoy": [3.0] * 7, "clim_semana": [1.0] * 7}
    return {"fecha_calculo": "2026-12-14", "lunes": "2026-12-14",
            "dias_semana": [f"2026-12-{d}" for d in range(14, 21)],
            "cultivos": {"olivo": OLIVO, "tomate_verano": TOMATE},
            "suelos": {"franco_arenoso": {"agua_disponible_mm_por_m": 130}},
            "kc": {"olivo": {"pasada": [0.5] * 7, "proxima": [0.5] * 7},
                   "tomate_verano": {"pasada": [None] * 7, "proxima": [None] * 7}},
            "estaciones": {"IB05": {"nombre": "Felanitx"}},
            "puntos": [pt, {"id": "IB05", "siar_pasada": {"et0": [0.7] * 7, "lluvia": [0.0] * 7, "completa": True}}]}


@unittest.skipUnless(NODE, "node no instalado")
class Montaje(unittest.TestCase):
    def test_caso_a_mano(self):
        # Olivo en fase media (Kc 0,7), goteo (90 %), marco 6 x 6 = 36 m2, sin lluvia.
        # Semana pasada: ET0 2 x 7 = 14 -> ETc 9,8 -> bruto 10,889. Con Open-Meteo cruda: 21 -> 14,7 -> 16,333.
        #   De mas: 5,444 mm -> x 36 = 196 L por arbol.
        # Esta semana (prevision del lunes): ET0 3 x 7 = 21 -> ETc 14,7, sobrante 0 -> 16,333 mm -> 588 L por arbol.
        attrs = {"P1_PUNTO": "P39.55_2.95", "P1_CULTIVO": "olivo", "P1_FASE": "media", "P1_RIEGO": "goteo",
                 "P1_AREA": 36}
        a = B.atributos_semana(attrs, datos_mano())
        self.assertEqual(a["BOL_PARCELAS"], 1)
        self.assertEqual(a["BOL_SEMANA"], "2026-12-14 a 2026-12-20")
        self.assertEqual(a["B1_LUGAR"], "39.55, 2.95 (60 m)")
        self.assertEqual(a["B1_CULTIVO_TXT"], "olivo, goteo")
        self.assertEqual(a["B1_ET0P"], "14,0 mm (error absoluto medio semanal: 7,4\u00a0% en 2020–2025 y 6,1\u00a0% en 2026, estudio 05.1)")
        self.assertEqual(a["B1_LLUVIA"], "0,0 mm (Open-Meteo)")
        self.assertEqual(a["B1_DEMAS"], "5,4 mm (196 litros por árbol)")
        self.assertEqual(a["B1_ET0S"], "21,0 mm (previsión experimental; error absoluto medio semanal: 8,6\u00a0% en la prueba exploratoria del estudio 04, fase A)")
        self.assertEqual(a["B1_RIEGO_TXT"], "16,3 mm (588 litros por árbol)")
        self.assertEqual(a["B1_AVISO"], "")
        self.assertEqual(a["B2_LUGAR"], "")          # parcelas que no existen: vacias
        c = B.calcular(datos_mano(), B.parcelas_de(attrs))[0]
        self.assertAlmostEqual(c["riego_pasada_mm"], 9.8 / 0.9)
        self.assertAlmostEqual(c["de_mas_mm"], (14.7 - 9.8) / 0.9)
        self.assertAlmostEqual(c["riego_semana_l"], 14.7 / 0.9 * 36)

    def test_fuera_de_dominio_y_fuera_de_ciclo(self):
        attrs = {"P1_PUNTO": "P39.55_2.95", "P1_CULTIVO": "tomate_verano", "P1_FASE": "calendario",
                 "P1_RIEGO": "goteo", "P1_AREA": 100}
        a = B.atributos_semana(attrs, datos_mano("fuera_alto"))
        self.assertEqual(a["B1_ET0P"], "14,0 mm")                       # sin cifra de error
        self.assertIn("por encima del límite de altitud comprobado", a["B1_AVISO"])
        self.assertTrue(a["B1_RIEGO_TXT"].startswith("nada"))

    def test_punto_inexistente(self):
        a = B.atributos_semana({"P2_PUNTO": "P00.00_0.00", "P2_CULTIVO": "olivo", "P2_RIEGO": "goteo"}, datos_mano())
        self.assertEqual(a["BOL_PARCELAS"], 1)
        self.assertIn("sin datos", a["B2_RIEGO_TXT"])


class Parcelas(unittest.TestCase):
    def test_validacion(self):
        p = B.parcelas_de({"P1_PUNTO": "A", "P1_CULTIVO": "olivo", "P1_RIEGO": "goteo", "P1_FASE": "rara", "P1_AREA": "x",
                           "P2_PUNTO": "B", "P2_CULTIVO": "kiwi", "P2_RIEGO": "goteo",
                           "P3_PUNTO": "", "P3_CULTIVO": "olivo", "P3_RIEGO": "goteo"})
        self.assertEqual(len(p), 1)
        self.assertEqual((p[0]["fase"], p[0]["area_m2"]), ("calendario", 0.0))

    def test_atributo_parcelas_del_formulario(self):
        p = B.parcelas_de({"PARCELAS": "P39.55_2.95|olivo|media|goteo|36;P39.60_3.00|cesped|calendario|aspersion|100;"
                                        "X|kiwi|media|goteo|1;Y|olivo|media|goteo|1"})
        self.assertEqual([(x["n"], x["punto"], x["cultivo"], x["area_m2"]) for x in p],
                         [(1, "P39.55_2.95", "olivo", 36.0), (2, "P39.60_3.00", "cesped", 100.0)])

    @unittest.skipUnless(NODE, "node no instalado")
    def test_open_meteo_siar_y_horas(self):
        # Open-Meteo cruda 21 mm frente a 14 estimados: +50 %. SIAR en IB05: 7 x 0,7 = 4,9 mm.
        # Riego 588 L por arbol con 16 L/h por arbol (4 goteros de 4 L/h): 36,75 h = 36 h 45 min.
        a = B.atributos_semana({"PARCELAS": "P39.55_2.95|olivo|media|goteo|36|marco|16"}, datos_mano())
        self.assertEqual(a["B1_OM"], "21,0 mm (+50 %)")
        self.assertEqual(a["B1_SIAR"], "4,9 mm en Felanitx (IB05, a 9 km)")
        self.assertEqual(a["B1_HORAS"], "36 h 45 min a la semana con 16 L/h")
        b = B.atributos_semana({"PARCELAS": "P39.55_2.95|olivo|media|goteo|36|marco"}, datos_mano())
        self.assertEqual(b["B1_HORAS"], "")                     # sin caudal, sin horas

    @unittest.skipUnless(NODE, "node no instalado")
    def test_superficie_en_un_olivar(self):
        # el caso de Josep: olivo con SUPERFICIE de 2000 m2 -> litros de la parcela, no «por arbol»
        a = B.atributos_semana({"PARCELAS": "P39.55_2.95|olivo|media|goteo|2000|superficie"}, datos_mano())
        self.assertEqual(a["B1_RIEGO_TXT"], "16,3 mm (32.667 litros = 32,7 m³ en 2.000 m²)")

    def test_plantilla(self):
        h = B.plantilla()
        self.assertIn("{{ unsubscribe }}", h)
        for i in (1, 2, 3):
            self.assertIn(f"{{% if contact.B{i}_LUGAR %}}", h)
        self.assertIn("{{ contact.B1_RIEGO_TXT }}", h)


class Brevo(unittest.TestCase):
    """Con la API simulada: si falla algo antes de la campana, no se envia nada; y no se imprime ningun correo."""

    def _run(self, fallo_put=False, prueba=False, bajas=(), fallo_delete=False):
        llamadas = []
        contactos = list(bajas) + [{"id": 1, "email": "uno@ejemplo.org", "attributes": {"P1_PUNTO": "P39.55_2.95", "P1_CULTIVO": "olivo",
                                                                          "P1_RIEGO": "goteo", "P1_AREA": 36}},
                     {"id": 2, "email": "dos@ejemplo.org", "attributes": {}}]

        def api(metodo, ruta, cuerpo=None, clave=None):
            llamadas.append((metodo, ruta.split("?")[0]))
            if ruta.startswith("/contacts/lists?"):
                return {"lists": [{"id": 7, "name": B.LISTA}]}
            if ruta.startswith("/contacts/lists/7/contacts"):
                return {"contacts": contactos}
            if metodo == "DELETE" and ruta.startswith("/contacts/"):
                if fallo_delete:
                    raise B.BrevoError("DELETE /contacts/…: HTTP 500")
                return {}
            if metodo == "PUT":
                if fallo_put:
                    raise B.BrevoError("PUT /contacts/…: HTTP 500")
                return {}
            if ruta == "/senders":
                return {"senders": [{"email": "remitente@ejemplo.org", "name": "R", "active": True}]}
            if ruta == "/emailCampaigns":
                return {"id": 99}
            return {}

        with tempfile.TemporaryDirectory() as tmp:
            ult = Path(tmp) / "ultimo.json"
            ult.write_text(json.dumps(datos_mano()), encoding="utf-8")
            out = io.StringIO()
            env = {"BOLETIN_CORREO_PRUEBA": "UNO@ejemplo.org"} if prueba else {}
            with mock.patch.object(B, "_api", side_effect=api), mock.patch.object(B, "ULTIMO", ult), \
                 mock.patch.object(B, "ESTADO", Path(tmp) / "envios.json"), mock.patch.dict(os.environ, env), \
                 redirect_stdout(out):
                try:
                    B.cmd_enviar(prueba=prueba, hoy=date(2026, 12, 14))
                    err = None
                except B.BrevoError as e:
                    err = e
            estado = json.loads((Path(tmp) / "envios.json").read_text()) if (Path(tmp) / "envios.json").exists() else None
        return llamadas, out.getvalue(), err, estado

    @unittest.skipUnless(NODE, "node no instalado")
    def test_envio_real(self):
        llamadas, salida, err, estado = self._run()
        self.assertIsNone(err)
        self.assertIn(("POST", "/emailCampaigns/99/sendNow"), llamadas)
        self.assertEqual(sum(1 for m, _ in llamadas if m == "PUT"), 2)
        self.assertEqual(estado["2026-12-14"]["contactos"], 2)
        self.assertNotIn("@", salida + json.dumps(estado))      # ni un correo en la salida ni en el estado

    @unittest.skipUnless(NODE, "node no instalado")
    def test_fallo_antes_de_la_campana_no_envia(self):
        llamadas, _, err, estado = self._run(fallo_put=True)
        self.assertIsNotNone(err)
        self.assertNotIn("/emailCampaigns", [r for _, r in llamadas])
        self.assertIsNone(estado)

    @unittest.skipUnless(NODE, "node no instalado")
    def test_prueba_solo_al_correo_de_prueba(self):
        llamadas, salida, err, estado = self._run(prueba=True)
        self.assertIsNone(err)
        self.assertEqual(sum(1 for m, _ in llamadas if m == "PUT"), 1)          # solo el contacto de prueba
        self.assertIn(("POST", "/emailCampaigns/99/sendTest"), llamadas)
        self.assertIn(("DELETE", "/emailCampaigns/99"), llamadas)
        self.assertNotIn(("POST", "/emailCampaigns/99/sendNow"), llamadas)
        self.assertIsNone(estado)
        self.assertNotIn("@", salida)

    @unittest.skipUnless(NODE, "node no instalado")
    def test_bajas_se_borran_al_empezar(self):
        bajas = [{"id": 3, "email": "tres@ejemplo.org", "emailBlacklisted": True, "attributes": {"P1_PUNTO": "P39.55_2.95"}},
                 {"id": 4, "email": "cuatro@ejemplo.org", "listUnsubscribed": [7], "attributes": {}}]
        llamadas, salida, err, estado = self._run(bajas=bajas)
        self.assertIsNone(err)
        borrados = [r for m, r in llamadas if m == "DELETE" and r.startswith("/contacts/")]
        self.assertEqual(borrados, ["/contacts/3", "/contacts/4"])
        # se borran antes de escribir cifras y no se les escribe nada
        primer_put = next(i for i, (m, _) in enumerate(llamadas) if m == "PUT")
        self.assertLess(max(i for i, (m, r) in enumerate(llamadas) if r in borrados), primer_put)
        self.assertNotIn(("PUT", "/contacts/3"), llamadas)
        self.assertEqual(estado["2026-12-14"]["bajas_borradas"], 2)
        self.assertEqual(estado["2026-12-14"]["contactos"], 2)
        self.assertNotIn("@", salida + json.dumps(estado))
        self.assertNotIn("tres", salida + json.dumps(estado))

    @unittest.skipUnless(NODE, "node no instalado")
    def test_fallo_al_borrar_una_baja_no_para_y_no_filtra_datos(self):
        bajas = [{"id": 3, "email": "tres@ejemplo.org", "emailBlacklisted": True, "attributes": {}}]
        llamadas, salida, err, estado = self._run(bajas=bajas, fallo_delete=True)
        self.assertIsNone(err)
        self.assertEqual(estado["2026-12-14"]["bajas_con_error"], 1)
        self.assertNotIn("@", salida)

    def test_errores_sin_correos(self):
        import urllib.error
        e = urllib.error.HTTPError("https://api.brevo.com/v3/contacts/a%40b.org", 400, "x", {}, io.BytesIO(b"a@b.org"))
        with mock.patch.dict(os.environ, {"BREVO_API_KEY": "k"}), mock.patch("urllib.request.urlopen", side_effect=e):
            with self.assertRaises(B.BrevoError) as cm:
                B._api("PUT", "/contacts/a%40b.org")
        self.assertNotIn("a%40b", str(cm.exception))
        self.assertNotIn("@", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
