"""Tests del estudio 05.1 (lluvia corregida y Kc dual).

(1) Kc dual: caso a mano de pocos dias, goteo, cesped y conservacion del agua en la zona radicular; el modo simple no
cambia. (2) Lluvia: el ajuste por particion usa solo estaciones de entrenamiento y DESARROLLO (la estacion evaluada y
2020-2025 no entran), mapeo de cuantiles, umbral e IDW. (3) Tabla de Kc dual completa y coherente con el 05.
"""
import importlib.util
import json
import random
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDY05 = ROOT / "studies/05_balance_hidrico"
STUDY = ROOT / "studies/05_1_lluvia_kc_dual"
HAVE_PD = all(importlib.util.find_spec(m) for m in ("numpy", "pandas"))


def _load(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


B = _load("balance05", STUDY05 / "balance.py")
CFG = json.loads((ROOT / "config/thresholds_v5_1.json").read_text(encoding="utf-8"))
TAB = CFG["kc_dual_tabla"]


def dual(et0, rain, kcb, fc, *, taw=100.0, raw=90.0, tew=10.0, rew=4.0, fw_irr=1.0, drip=False, active=None, start=None):
    n = len(et0)
    return B.water_balance_dual(et0, rain, kcb, fc, active or [True] * n, start or [False] * n, taw, raw, tew, rew,
                                1.2, fw_irr, drip, 3.5)


class TestKcDualAMano(unittest.TestCase):
    def test_caso_conocido(self):
        # Kcb 0,5, fc 0, Kc_max 1,2, TEW 10, REW 4, ET0 4, sin riego (RAW 90).
        # Dia 1: llueven 10 (fw = 1), De previo 0 -> Kr 1, Ke = min(0,7; 1,2) = 0,7, E = 2,8, ETc = 4,8;
        #        capa: 0 - 10 + 2,8 = -7,2 -> DPe 7,2, De 0; raiz: 0 - 10 + 4,8 = -5,2 -> DP 5,2, Dr 0.
        # Dia 2: Kr 1, E 2,8, De 2,8, Dr 4,8.  Dia 3: De 2,8 <= REW -> Kr 1, De 5,6, Dr 9,6.
        # Dia 4: De 5,6 > REW -> Kr = (10 - 5,6) / 6 = 0,7333, Ke 0,5133, E 2,0533, ETc 4,0533, De 7,6533, Dr 13,6533.
        o = dual([4.0] * 4, [10.0, 0, 0, 0], [0.5] * 4, [0.0] * 4)
        exp = {"Ke": [0.7, 0.7, 0.7, 0.513333], "E": [2.8, 2.8, 2.8, 2.053333], "ETc": [4.8, 4.8, 4.8, 4.053333],
               "De": [0, 2.8, 5.6, 7.653333], "DPe": [7.2, 0, 0, 0], "Dr": [0, 4.8, 9.6, 13.653333], "DP": [5.2, 0, 0, 0]}
        for k, v in exp.items():
            for a, b in zip(o[k], v):
                self.assertAlmostEqual(a, b, places=5, msg=k)

    def test_lluvia_bajo_umbral_no_moja_todo(self):
        # Riego por goteo (fw 0,35, fc 0,5): tras el riego few = min(0,5; 0,35 x (1 - 1/3)) = 0,2333.
        # Una lluvia de 3 mm (< 3,5) no cambia fw; una de 5 mm la pone a 1 y few = min(0,5; 1) = 0,5.
        n = 4
        o = B.water_balance_dual([5.0] * n, [0, 0, 3.0, 5.0], [0.6] * n, [0.5] * n, [True] * n, [False] * n,
                                 100.0, 4.0, 10.0, 4.0, 1.2, 0.35, True, 3.5)
        self.assertEqual(o["I"][0], 0.0)
        self.assertGreater(o["I"][1], 0.0)  # Dr del dia 1 = 6 >= RAW 4
        # dia 2 (riego) y dia 3 (3 mm): Ke limitado por few Kc_max = 0,2333 x 1,2 = 0,28
        self.assertAlmostEqual(o["Ke"][1], 0.28, places=6)
        self.assertAlmostEqual(o["Ke"][2], 0.28, places=6)
        # dia 4 (5 mm): few = 0,5 -> limite 0,6 = Kc_max - Kcb; Kr depende de De
        self.assertGreater(o["Ke"][3], 0.28)

    def test_cesped_sin_evaporacion_de_suelo(self):
        r = random.Random(3)
        n = 200
        et0 = [r.uniform(0, 7) for _ in range(n)]
        p = [r.choice([0, 0, 0, 0.5, 2, 12, 40]) for _ in range(n)]
        o = dual(et0, p, [0.8] * n, [1.0] * n, taw=65, raw=32.5)
        for k, e in zip(o["Ke"], et0):
            self.assertLessEqual(k, 0.01 * 1.2 + 1e-12)  # few = 0,01

    def test_conservacion_y_limites(self):
        r = random.Random(11)
        for drip, fw in ((False, 1.0), (True, 0.35)):
            n = 3 * 365
            et0 = [max(0.0, r.gauss(3, 2)) for _ in range(n)]
            p = [r.choice([0] * 6 + [0.3, 1.5, 4, 9, 25, 70]) for _ in range(n)]
            kcb = [r.uniform(0.15, 1.1) for _ in range(n)]
            fc = [r.uniform(0, 0.9) for _ in range(n)]
            o = dual(et0, p, kcb, fc, taw=130.0, raw=52.0, tew=17.5, rew=8.0, fw_irr=fw, drip=drip)
            # zona radicular: Dr_fin - Dr_0 = sum(ETc) - sum(P) - sum(I) + sum(DP)
            bal = sum(o["ETc"]) - sum(p) - sum(o["I"]) + sum(o["DP"])
            self.assertAlmostEqual(o["Dr"][-1] - 0.0, bal, places=6)
            for i in range(n):
                self.assertGreaterEqual(o["De"][i], 0.0)
                self.assertLessEqual(o["De"][i], 17.5 + 1e-9)
                self.assertLessEqual(kcb[i] + o["Ke"][i], 1.2 + 1e-12)
                self.assertGreaterEqual(o["Ke"][i], 0.0)
                self.assertAlmostEqual(o["ETc"][i], (kcb[i] + o["Ke"][i]) * et0[i], places=9)

    def test_dias_inactivos_y_trasplante(self):
        n = 6
        act = [False, False, True, True, True, False]
        st = [False, False, True, False, False, False]
        o = dual([4.0] * n, [0.0] * n, [0.15] * n, [0.0] * n, active=act, start=st, fw_irr=0.35, drip=True)
        self.assertEqual(o["ETc"][0], 0.0)
        self.assertEqual(o["De"][2], o["E"][2] / min(1.0, 0.35))  # De = 0 en el trasplante, fw = goteo
        self.assertEqual(o["ETc"][5], 0.0)

    def test_modo_simple_no_cambia(self):
        # mismo caso a mano del 05
        o = B.water_balance([2, 2, 2, 2, 0], [0, 0, 0, 10, 0], [1] * 5, [True] * 5, [False] * 5, 10.0, 5.0)
        self.assertEqual(o["I"], [0, 0, 0, 6.0, 0])
        self.assertEqual(o["DP"], [0, 0, 0, 8.0, 0])


class TestTablaKcDual(unittest.TestCase):
    def test_completa_y_coherente(self):
        _, crops, soils = B.load_config()
        self.assertEqual(set(TAB["cultivos"]) - {"_comment"}, set(crops))
        self.assertEqual(set(TAB["suelos"]) - {"_comment"}, set(soils))
        for c, d in TAB["cultivos"].items():
            if c.startswith("_"):
                continue
            for k in ("Kcb_ini", "Kcb_mid", "Kcb_end", "fw_riego", "riego"):
                self.assertIn(k, d, f"{c}: falta {k}")
            self.assertTrue(("fc" in d) or ("fc_mid" in d) or ("h_m" in d))
            self.assertEqual(d["Kcb_fuera_temporada"] is None, crops[c]["Kc_fuera_temporada"] is None, c)
            self.assertLessEqual(max(d["Kcb_ini"], d["Kcb_mid"], d["Kcb_end"]) + 0.05, TAB["comunes"]["Kc_max"])
        for s, d in TAB["suelos"].items():
            if not s.startswith("_"):
                self.assertLess(d["REW_mm"], d["TEW_mm"])

    def test_fc_por_cultivo(self):
        _, crops, _ = B.load_config()
        days = [date(2021, 1, 1)] + [date(2021, m, 15) for m in (3, 4, 6, 9, 11, 12)]
        cu = TAB["cultivos"]
        # almendro (caducifolio, desde 1 de marzo, desarrollo hasta el dia 80): 0 en enero y diciembre
        _, fc, _, _ = B.kcb_fc_series(crops["almendro"], cu["almendro"], days)
        self.assertEqual(fc[0], 0.0)
        self.assertAlmostEqual(fc[1], 0.6 * 15 / 80)
        self.assertEqual(fc[3], 0.6)
        self.assertEqual(fc[6], 0.0)
        _, fc, _, _ = B.kcb_fc_series(crops["olivo"], cu["olivo"], days)
        self.assertEqual(set(fc), {0.5})
        _, fc, _, _ = B.kcb_fc_series(crops["cesped"], cu["cesped"], days)
        self.assertEqual(set(fc), {1.0})
        kcb, fc, act, _ = B.kcb_fc_series(crops["tomate_verano"], cu["tomate_verano"],
                                          [date(2021, 4, 20), date(2021, 7, 15), date(2021, 9, 6)])
        self.assertEqual(fc[0], 0.0)  # fase inicial, Kcb 0,15
        self.assertAlmostEqual(fc[1], (0.95 / 1.05) ** 1.3, places=6)
        self.assertAlmostEqual(kcb[2], 0.7, places=6)
        self.assertAlmostEqual(fc[2], (0.55 / 1.05) ** 1.3, places=6)


@unittest.skipUnless(HAVE_PD, "necesita numpy y pandas")
class TestLluvia(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        import pandas as pd
        cls.np, cls.pd = np, pd
        cls.L = _load("lluvia051", STUDY / "lluvia.py")
        rng = np.random.default_rng(5)
        dates = pd.date_range("2004-01-01", "2025-12-31").strftime("%Y-%m-%d")
        rows = []
        for st in ("A", "B", "C", "T"):
            wet = rng.random(len(dates)) < 0.3
            siar = np.where(rng.random(len(dates)) < 0.5, 0.0, rng.gamma(0.7, 8, len(dates))) * wet
            om = np.where(wet, siar * 0.8 + rng.gamma(0.5, 1.0, len(dates)), rng.gamma(0.3, 0.5, len(dates)) * (rng.random(len(dates)) < 0.4))
            rows.append(pd.DataFrame({"station_code": st, "date": dates, "om": om.round(1), "siar": siar.round(1)}))
        cls.pairs = pd.concat(rows, ignore_index=True)

    def _same(self, a, b):
        self.assertEqual(a["u"], b["u"])
        self.assertEqual(a["n_pares"], b["n_pares"])
        for m in range(1, 13):
            self.np.testing.assert_array_equal(a["qmap"][m]["siar_sorted"], b["qmap"][m]["siar_sorted"])
            self.np.testing.assert_array_equal(a["qmap"][m]["om_pos"], b["qmap"][m]["om_pos"])

    def test_estacion_evaluada_no_entra(self):
        train = ["A", "B", "C"]
        base = self.L.fit_fold(self.pairs, train)
        alt = self.pairs.copy()
        k = alt.station_code == "T"
        alt.loc[k, "siar"] = 999.0
        alt.loc[k, "om"] = 0.0
        self._same(base, self.L.fit_fold(alt, train))
        self._same(base, self.L.fit_fold(self.pairs[~k], train))
        self.assertEqual(base["train"], train)

    def test_solo_desarrollo(self):
        train = ["A", "B", "C"]
        base = self.L.fit_fold(self.pairs, train)
        alt = self.pairs.copy()
        k = alt.date >= "2020-01-01"
        alt.loc[k, "siar"] = 555.0
        self._same(base, self.L.fit_fold(alt, train))
        self.assertEqual(base["n_pares"], 3 * len(self.pd.date_range("2004-01-01", "2019-12-31")))

    def test_folds_reales_sin_fuga(self):
        folds = json.loads((ROOT / "studies/03_5_confirmacion_2026/results/folds.json").read_text())["folds"]
        for f in folds:
            self.assertFalse(set(f["test"]) & set(f["train"]), f["id"])
            self.assertEqual(f["train_period"], ["2004-01-01", "2019-12-31"])

    def test_cuantiles(self):
        np = self.np
        L = self.L
        rng = np.random.default_rng(1)
        x = np.where(rng.random(5000) < 0.6, 0.0, rng.gamma(0.8, 6, 5000)).round(1)
        m = L.fit_qmap_month(x, x)
        y = L.apply_qmap_month(m, x)
        self.assertTrue(np.all(y[x == 0] == 0))
        self.assertLess(np.quantile(np.abs(y - x), 0.9), 0.5)  # casi identidad con la misma distribucion
        v = np.linspace(0, 80, 200)
        out = L.apply_qmap_month(m, v)
        self.assertTrue(np.all(np.diff(out) >= -1e-9))  # monotono
        # OM con llovizna de mas: los valores pequenos de OM pasan a 0 si SIAR tiene mas dias secos
        om = np.where(rng.random(5000) < 0.3, 0.0, rng.gamma(0.8, 4, 5000))
        si = np.where(rng.random(5000) < 0.7, 0.0, rng.gamma(0.8, 8, 5000))
        mm = L.fit_qmap_month(om, si)
        self.assertEqual(L.apply_qmap_month(mm, np.array([0.2]))[0], 0.0)
        self.assertAlmostEqual(float(np.mean(L.apply_qmap_month(mm, om) > 1)), float(np.mean(si > 1)), delta=0.02)
        # extrapolacion por encima del maximo
        big = L.apply_qmap_month(mm, np.array([om.max() + 10]))[0]
        self.assertAlmostEqual(big, si.max() + 10, places=6)

    def test_umbral(self):
        np = self.np
        siar = np.array([0, 0, 0, 5, 5, 0, 0, 0, 0, 0.0])
        om = np.array([1.5, 1.5, 2.5, 5, 5, 0.3, 0, 0, 0, 0.0])
        self.assertEqual(self.L.fit_threshold(om, siar), 3.0)  # con u = 3 quedan 2 dias > 1 mm, como SIAR
        self.assertEqual(list(self.L.apply_threshold([0.4, 0.5, 2.9, 3.0], 3.0)), [0, 0, 0, 3.0])

    def test_idw(self):
        np = self.np
        pos = {"T": (39.5, 2.5), "A": (39.6, 2.5), "B": (39.5, 2.8)}
        vals = {"A": np.array([10.0, np.nan, 0.0]), "B": np.array([0.0, 4.0, np.nan])}
        out = self.L.idw_series(pos["T"], vals, pos)
        wa, wb = 1 / self.L.haversine(pos["T"], pos["A"]) ** 2, 1 / self.L.haversine(pos["T"], pos["B"]) ** 2
        self.assertAlmostEqual(out[0], 10 * wa / (wa + wb))
        self.assertAlmostEqual(out[1], 4.0)
        self.assertAlmostEqual(out[2], 0.0)


if __name__ == "__main__":
    unittest.main()
