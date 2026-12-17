import contextlib
import copy
import io
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import capture_ecmwf as c  # noqa: E402
import recuperar_ecmwf as rec  # noqa: E402
from openmeteo_et0 import store  # noqa: E402
from openmeteo_et0.stations import load_stations  # noqa: E402

PT = {"lat": 39.0, "lon": 1.5, "value": 1.25, "distance_km": 7.3}


def payload(station, value=1.25):
    p = c.empty_payload(station)
    p["fields"] = {par: {str(s): [dict(PT, value=value)] for s in c.STEPS} for par in c.PARAMS}
    return p


class RecuperarTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raw = Path(self.tmp.name)
        self.sts = load_stations()
        for s in self.sts:
            body = json.dumps(dict(payload(s), run="2026-12-14_00z")).encode()
            store.save_raw(c.PRODUCT, s.code, "2026-12-14_00z", "ecmwf-opendata source=ecmwf", body, raw_dir=self.raw)

    def run_main(self, value=1.25, cortar=()):
        pedidas = []

        def descargar(_client, run, sts):
            pedidas.append(c.tag_of(run))
            out = {s.code: payload(s, value) for s in sts}
            for code in cortar:
                if c.tag_of(run) != "2026-12-14_00z":
                    out[code]["fields"].pop("tp")
            return out, ["https://replica.example/x.grib2"]
        fake = types.ModuleType("ecmwf.opendata")
        fake.Client = lambda **_k: None
        with mock.patch.dict(sys.modules, {"ecmwf": types.ModuleType("ecmwf"), "ecmwf.opendata": fake}), \
                mock.patch.object(rec, "descargar", descargar), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = rec.main(["--comprobar", "2026-12-14", "--recuperar", "2026-12-15", "--raw-dir", str(self.raw),
                             "--informe", str(self.raw / "i.json")])
        return code, pedidas, json.loads((self.raw / "i.json").read_text(encoding="utf-8"))

    def nuevas(self):
        return [r for r in store.read_manifest(self.raw) if r["tag"] == "2026-12-15_00z"]

    def test_coincide_y_guarda_una_sola_vez(self):
        code, _, inf = self.run_main()
        self.assertEqual((code, inf["coincide"], len(self.nuevas())), (0, True, len(self.sts)))
        r = self.nuevas()[0]
        self.assertEqual(rec.fuente_captura(r["url"]), "google")
        self.assertIn("https://replica.example/x.grib2", r["url"])
        self.assertTrue(r["file"].startswith(f"ecmwf_ifs/{r['station_code']}/2026-12-15_00z__"))
        self.assertEqual(self.run_main()[:2], (0, ["2026-12-14_00z"]))  # la segunda vez no se pide ni se duplica
        self.assertEqual(len(self.nuevas()), len(self.sts))

    def test_si_un_valor_difiere_no_recupera_nada(self):
        code, pedidas, inf = self.run_main(value=1.26)
        self.assertEqual((code, inf["coincide"], pedidas, self.nuevas()), (1, False, ["2026-12-14_00z"], []))

    def test_incompleta_no_se_guarda(self):
        code, _, _ = self.run_main(cortar=["IB01"])
        self.assertEqual((code, len(self.nuevas())), (1, len(self.sts) - 1))

    def test_la_12z_solo_si_se_pide(self):
        self.assertEqual(c.tag_of(rec.leer_pasada("2026-12-14")), "2026-12-14_00z")
        self.assertEqual(c.tag_of(rec.leer_pasada("2026-12-14_12z", con_12z=True)), "2026-12-14_12z")
        with self.assertRaises(SystemExit):
            rec.leer_pasada("2026-12-14_12z")
        with self.assertRaises(SystemExit):
            rec.leer_pasada("2026-12-14_06z", con_12z=True)

    def test_url_sin_los_trozos(self):
        res = types.SimpleNamespace(urls=[("https://r.example/a.grib2", ((1, 2), (3, 4))), "https://r.example/b.grib2"])
        self.assertEqual(rec.urls_de(res), ["https://r.example/a.grib2", "https://r.example/b.grib2"])

    def test_diferencias_detecta_pasos_y_parametros(self):
        a = payload(self.sts[0])
        b = copy.deepcopy(a)
        self.assertEqual(rec.diferencias(a, b), (len(c.PARAMS) * len(c.STEPS), []))
        b["fields"]["2t"].pop("240")
        b["fields"].pop("tp")
        self.assertEqual(rec.diferencias(a, b)[1], ["parametros distintos", "2t: pasos distintos"])


if __name__ == "__main__":
    unittest.main()
