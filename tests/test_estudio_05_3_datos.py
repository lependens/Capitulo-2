"""Limpieza de la lluvia SIAR del estudio 05.3 y ficheros publicados. La CI minima no tiene pandas: alli se saltan."""
import importlib.util
import json
import unittest
from pathlib import Path

if not importlib.util.find_spec("pandas"):
    raise unittest.SkipTest("requiere numpy y pandas")
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("datos_053", ROOT / "studies/05_3_lluvia_peninsula/datos.py")
E = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E)


class Limpieza(unittest.TestCase):
    POS = {"A": (37.0, -5.0), "B": (37.1, -5.0), "C": (37.2, -5.0), "D": (37.3, -5.0), "E": (37.4, -5.0), "Z": (39.0, -5.0)}

    def tabla(self, por_mes, sin=()):
        """Lluvia constante por dia; por_mes: {estacion: mm del mes} para 2024-04 (30 dias)."""
        i = pd.date_range("2024-04-01", "2024-04-30").strftime("%Y-%m-%d")
        t = pd.DataFrame({c: np.full(30, x / 30) for c, x in por_mes.items()}, index=i)
        for c, k in sin:
            t.iloc[k, t.columns.get_loc(c)] = np.nan
        return t

    def quitados(self, t):
        s, n = E.meses_sospechosos(t, self.POS)
        return list(s.station_code), list(n.station_code)

    def test_atascado_con_vecinas_mojadas(self):
        self.assertEqual(self.quitados(self.tabla({"A": 0, "B": 30, "C": 20.1, "D": 5, "E": 0.3})), (["A"], []))

    def test_mediana_por_debajo_de_20_no_quita(self):
        self.assertEqual(self.quitados(self.tabla({"A": 0, "B": 60, "C": 19, "D": 5, "E": 90})), ([], []))

    def test_la_vecina_incompleta_se_salta_y_la_lejana_no_cuenta(self):
        t = self.tabla({"A": 0, "B": 0.3, "C": 30, "D": 30, "E": 30, "Z": 90}, sin=[("B", 4)])
        self.assertEqual(self.quitados(t), (["A"], []))
        t = self.tabla({"A": 0, "B": 30, "C": 30, "Z": 90})       # solo dos a <= 50 km: no se puede juzgar
        self.assertEqual(self.quitados(t), ([], ["A"]))

    def test_limpiar_solo_toca_lo_marcado(self):
        t = self.tabla({"A": 0, "B": 30, "C": 30, "D": 30})
        t.iloc[3, 1], t.iloc[4, 1] = -1.0, 401.0
        s, _ = E.meses_sospechosos(t, self.POS)
        x = E.limpiar(t, s)
        self.assertTrue(x.A.isna().all())
        self.assertEqual(int(x.B.isna().sum()), 2)
        self.assertEqual(int(x[["C", "D"]].isna().sum().sum()), 0)

    def test_lista_publicada_y_red(self):
        man = json.loads((E.DATA / "siar_lluvia.manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(man["output_sha256"], E.X05.sha256(E.SIAR_CSV))
        siar, (pos, plastico) = E.leer_siar(), E.catalogo_siar()
        self.assertEqual(plastico, ["H102", "H103", "H104", "H105", "H106", "H107"])
        ev = E.evaluadas()
        self.assertEqual(len(ev), 126)
        self.assertTrue(set(ev) <= set(siar.columns) and "J01" not in ev)
        s, _ = E.meses_sospechosos(siar, pos)
        pub = pd.read_csv(E.RESULTS / "meses_quitados.csv")
        self.assertEqual(list(zip(s.station_code, s.mes)), list(zip(pub.station_code, pub.mes)))


if __name__ == "__main__":
    unittest.main()
