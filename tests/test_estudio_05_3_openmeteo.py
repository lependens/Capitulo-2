"""Descarga de Open-Meteo del estudio 05.3: turno detras del 06.4 y presupuesto comun. Sin red."""
import importlib.util
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("openmeteo_053", ROOT / "studies/05_3_lluvia_peninsula/openmeteo.py")
O = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(O)
from openmeteo_et0 import client, store  # noqa: E402


def llenar(raw, producto, desde=None, hasta=None):
    """Guarda respuestas vacias de los trozos desde:hasta (todos por defecto) y devuelve su peso."""
    tr = O.D4.trozos(producto)[desde:hasta]
    for st, a, b in tr:
        p = client.build_params(producto, st, start=a, end=b)
        store.save_raw(producto, st.code, f"{a}_{b}", client.build_url(producto, p), b"{}", raw)
    return O.D4.peso(tr, producto)


class OpenMeteo053(unittest.TestCase):
    def test_trozos_y_peso(self):
        t = O.D4.trozos(O.PRODUCTO)
        self.assertEqual(len({s.code for s, _a, _b in t}), 126)
        self.assertEqual(len(t), 126 * 7 - 1)       # CC106 se dio de baja en enero de 2025: no se pide 2026
        self.assertAlmostEqual(O.D4.peso(t, O.PRODUCTO), (126 * 2496 - 304) / 14, delta=1)

    def test_espera_al_064(self):
        with tempfile.TemporaryDirectory() as d:
            r4, r = Path(d) / "r4", Path(d) / "r"
            r4.mkdir()
            r.mkdir()
            llenar(r4, "previous_runs")
            llenar(r4, "previous_runs_ifs025", None, -1)
            self.assertFalse(O.turno(r, r4)[0])
            llenar(r4, "previous_runs_ifs025", -1)
            si, n4, n = O.turno(r, r4)
            self.assertEqual((si, n4, n), (True, 0, len(O.D4.trozos(O.PRODUCTO))))

    def test_presupuesto_descuenta_los_dos(self):
        with tempfile.TemporaryDirectory() as d:
            r4, r = Path(d) / "r4", Path(d) / "r"
            r4.mkdir()
            r.mkdir()
            now = datetime.now(timezone.utc)
            libre = O.presupuesto(7000, 1e9, now, r, r4)
            gasto = llenar(r4, "previous_runs_ifs025", 0, 5) + llenar(r, O.PRODUCTO, 0, 10)
            if datetime.now(timezone.utc).date() == now.date() and libre:   # salvo justo a medianoche
                self.assertAlmostEqual(libre - O.presupuesto(7000, 1e9, now, r, r4), gasto, delta=1)


if __name__ == "__main__":
    unittest.main()
