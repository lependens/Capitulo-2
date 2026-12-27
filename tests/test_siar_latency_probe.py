"""Tests de la sonda de latencia SIAR (O1, estudio 03.5). Sin red: el worker es un doble."""
import csv
import importlib.util
import os
import sys
import tempfile
import types
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("probe", ROOT / "tools" / "siar_latency_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
TZ = ZoneInfo("Europe/Madrid")
CAP1 = Path(os.environ.get("CAPITULO1", "/home/claude/lependens/capitulo-1"))


class DailyLimit(Exception):
    pass


def fake_worker(published, nif="x", max_dia=10000, usados=0, reject_today=False, max_reg=100000, reg_usados=0):
    """published(estacion, fecha, now) -> dict de valores o None si SIAR aun no lo tiene."""
    w = types.SimpleNamespace()
    w.SIAR_NIF, w.SIAR_PASSWORD = nif, ("p" if nif else None)
    w.CANONICAL_COLUMNS = ["Fecha"] + probe.COMPLETE_FIELDS + ["Precipitacion", "Estacion"]
    w.FIELD_ALIASES = {"humedadMin": "HumedadMin"}
    w.SiarDailyLimitError = DailyLimit
    w.calls = []
    w.clock = [datetime(2026, 11, 30, 23, 41, tzinfo=timezone.utc)]  # 00:41 local del 1-12: sin barrido
    w.obtener_token_siar = lambda n, p: "tok" * 10
    w.obtener_accesos = lambda t: {"NumAccesosDiaActual": usados, "MaxAccesosDia": max_dia,
                                   "RegistrosAcumuladosDia": reg_usados, "MaxRegistrosDia": max_reg}
    w._siar_timestamp_to_civil_date = lambda s: date.fromisoformat(s[:10])
    w._message_looks_rate_error = lambda m: "cuota" in str(m).lower() or "accesos diarios" in str(m).lower()

    def fetch(est, a, b, tok):
        w.calls.append((est, a, b))
        today = w.clock[0].astimezone(TZ).date()
        if reject_today and date.fromisoformat(b) >= today:
            return {"error": "SIAR: fecha final no permitida"}
        out = []
        d = date.fromisoformat(a)
        while d <= date.fromisoformat(b):
            vals = published(est, d, w.clock[0])
            if vals is not None:
                out.append({"Fecha": d.isoformat() + "T00:00:00", **vals})
            d += timedelta(days=1)
        return out
    w.fetch_data_rango = fetch
    return w


FULL = {c: "1.0" for c in probe.COMPLETE_FIELDS}


def pub_after(hours_after_midnight, value=None):
    """Publica d completo a partir de las 00:00 locales de d+1 + horas."""
    def f(est, d, now):
        t = probe.local_midnight(d + timedelta(days=1)) + timedelta(hours=hours_after_midnight)
        if now < t:
            return None
        v = dict(FULL)
        if value is not None:
            v["EtPMon"] = value(now, d)
        return v
    return f


def run_hours(w, raw, start, hours, stations=("IB01",)):
    for h in range(hours):
        w.clock[0] = start + timedelta(hours=h)
        probe.capture(w, raw=raw, now=lambda: w.clock[0], stations=list(stations))


class TestWindows(unittest.TestCase):
    def test_hourly_window_uses_madrid_date(self):
        # 23:30 UTC del 30-11 son las 00:30 del 1-12 en Madrid
        now = datetime(2026, 11, 30, 23, 30, tzinfo=timezone.utc)
        self.assertEqual(probe.windows(now, False), [("horaria", date(2026, 11, 29), date(2026, 12, 1))])

    def test_sweep_from_1am_once(self):
        # 01-12-2026: el barrido pasa a la madrugada, antes de que SIAR Sync arranque a las 02:00
        self.assertEqual(len(probe.windows(datetime(2026, 11, 30, 23, 41, tzinfo=timezone.utc), False)), 1)
        now = datetime(2026, 12, 1, 0, 41, tzinfo=timezone.utc)  # 01:41 local
        names = [n for n, _a, _b in probe.windows(now, False)]
        self.assertEqual(names, ["horaria", "barrido"])
        _n, a, b = probe.windows(now, False)[1]
        self.assertEqual((a, b), (date(2026, 10, 27), date(2026, 11, 28)))
        self.assertEqual(len(probe.windows(now, True)), 1)

    def test_summer_time(self):
        now = datetime(2026, 7, 1, 22, 30, tzinfo=timezone.utc)  # 00:30 del 2-7 local (UTC+2)
        self.assertEqual(probe.windows(now, False)[0][2], date(2026, 7, 2))


class TestCapture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raw = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def state(self):
        return probe.read_csv(self.raw / "estado.csv")

    def test_without_credentials_writes_nothing_and_does_not_call(self):
        w = fake_worker(pub_after(6), nif=None)
        self.assertEqual(probe.capture(w, raw=self.raw, now=lambda: w.clock[0]), "sin_credenciales")
        self.assertEqual(w.calls, [])
        self.assertFalse(self.raw.exists() and any(self.raw.iterdir()))

    def test_skips_only_when_requests_do_not_cover_the_run(self):
        w = fake_worker(pub_after(6), max_dia=1000, usados=990)  # hacen falta 20
        self.assertEqual(probe.capture(w, raw=self.raw, now=lambda: w.clock[0]), "cuota_reservada")
        self.assertEqual(w.calls, [])
        w = fake_worker(pub_after(6), max_dia=1000, usados=980)
        self.assertEqual(probe.capture(w, raw=self.raw, now=lambda: w.clock[0]), "ok")

    def test_skips_only_when_records_do_not_cover_the_run(self):
        w = fake_worker(pub_after(6), max_reg=10000, reg_usados=9990)  # hacen falta 27
        self.assertEqual(probe.capture(w, raw=self.raw, now=lambda: w.clock[0]), "cuota_reservada")
        self.assertIn("registros", probe.read_csv(self.raw / "estado.csv")[0]["detalle"])
        w = fake_worker(pub_after(6), max_reg=10000, reg_usados=9000)
        self.assertEqual(probe.capture(w, raw=self.raw, now=lambda: w.clock[0]), "ok")

    def test_ok_writes_raw_rows_and_station_status(self):
        w = fake_worker(pub_after(0))
        self.assertEqual(probe.capture(w, raw=self.raw, now=lambda: w.clock[0]), "ok")
        self.assertEqual(len(w.calls), 9)  # 00:41 local: sin barrido
        caps = probe.load_captures(self.raw)
        self.assertEqual({r["fecha_civil"] for r in caps}, {"2026-11-29", "2026-11-30"})
        st = probe.read_csv(self.raw / "estado_estaciones.csv")
        self.assertEqual(len(st), 9)
        self.assertTrue(all(r["resultado"] == "ok" for r in st))

    def test_rejected_today_retries_until_yesterday(self):
        w = fake_worker(pub_after(6), reject_today=True)
        self.assertEqual(probe.capture(w, raw=self.raw, now=lambda: w.clock[0], stations=["IB01"]), "ok")
        self.assertEqual(w.calls, [("IB01", "2026-11-29", "2026-12-01"), ("IB01", "2026-11-29", "2026-11-30")])
        st = probe.read_csv(self.raw / "estado_estaciones.csv")[0]
        self.assertEqual(st["fecha_fin"], "2026-11-30")
        self.assertIn("rechazada", st["detalle"])

    def test_sweep_runs_once_per_local_day(self):
        w = fake_worker(pub_after(6))
        run_hours(w, self.raw, datetime(2026, 11, 30, 23, 41, tzinfo=timezone.utc), 4)
        st = probe.read_csv(self.raw / "estado_estaciones.csv")
        self.assertEqual(sum(r["consulta"] == "barrido" for r in st), 1)
        self.assertEqual([r["barrido"] for r in self.state()], ["no", "si", "no", "no"])

    def test_sweep_that_does_not_fit_is_postponed_without_losing_the_hour(self):
        now = datetime(2026, 12, 1, 0, 41, tzinfo=timezone.utc)  # 01:41 local, toca barrido
        w = fake_worker(pub_after(6), max_reg=10000, reg_usados=9900)  # caben 27, no 324
        w.clock = [now]
        self.assertEqual(probe.capture(w, raw=self.raw, now=lambda: w.clock[0]), "ok")
        self.assertEqual(len(w.calls), 9)
        st = self.state()[0]
        self.assertEqual(st["barrido"], "no")
        self.assertIn("barrido aplazado", st["detalle"])
        w = fake_worker(pub_after(6))  # una hora despues ya cabe: se hace
        w.clock = [now + timedelta(hours=1)]
        probe.capture(w, raw=self.raw, now=lambda: w.clock[0])
        self.assertEqual(self.state()[1]["barrido"], "si")

    def test_all_failures_raise(self):
        w = fake_worker(pub_after(6))
        w.fetch_data_rango = lambda *a: {"error": "HTTP 500"}
        with self.assertRaises(RuntimeError):
            probe.capture(w, raw=self.raw, now=lambda: w.clock[0], stations=["IB01"])
        self.assertEqual(self.state()[0]["estado"], "error")

    def test_daily_limit_stops_cleanly(self):
        w = fake_worker(pub_after(6))

        def boom(*a):
            raise DailyLimit("agotada")
        w.fetch_data_rango = boom
        self.assertEqual(probe.capture(w, raw=self.raw, now=lambda: w.clock[0]), "cuota_agotada")


class TestAuthentication(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raw = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_message_instead_of_token_raises_with_safe_diagnostics(self):
        w = fake_worker(pub_after(6))
        w.SIAR_NIF, w.SIAR_PASSWORD = "12345678Z ", "secreto"
        w.obtener_token_siar = lambda n, p: "Usuario o contrasena incorrectos"
        with self.assertRaises(RuntimeError) as cm:
            probe.capture(w, raw=self.raw, now=lambda: w.clock[0])
        msg = str(cm.exception)
        self.assertIn("no un token", msg)
        self.assertIn("NIF: 10 caracteres, espacios al principio o al final: True", msg)
        self.assertNotIn("12345678Z", msg)
        self.assertNotIn("secreto", msg)
        self.assertEqual(probe.read_csv(self.raw / "estado.csv")[0]["estado"], "error")

    def test_url_parameters_never_reach_files_or_exceptions(self):
        w = fake_worker(pub_after(6))
        for url in ("cifrarCadena?cadena=12345678Z", "cifrarCadena?cadena=se%creto",
                    "obtenerToken?Usuario=AbC%2B1&Password=xYz%3D"):
            def falla(n, p, url=url):
                raise RuntimeError(f"Error obteniendo token: 503 Server Error for url: https://x/{url}")
            w.obtener_token_siar = falla
            with self.assertRaises(RuntimeError) as cm:
                probe.capture(w, raw=self.raw, now=lambda: w.clock[0])
            self.assertIsNone(cm.exception.__cause__)
            self.assertTrue(cm.exception.__suppress_context__)
            textos = str(cm.exception) + (self.raw / "estado.csv").read_text(encoding="utf-8")
            for malo in ("12345678Z", "creto", "AbC", "xYz"):
                self.assertNotIn(malo, textos)
            self.assertIn("503", textos)

    def test_quota_message_instead_of_token_stops_cleanly(self):
        w = fake_worker(pub_after(6))
        w.obtener_token_siar = lambda n, p: "Se ha superado el numero de accesos diarios"
        self.assertEqual(probe.capture(w, raw=self.raw, now=lambda: w.clock[0]), "cuota_agotada")
        self.assertEqual(w.calls, [])

    def test_rejected_token_is_requested_again_once(self):
        w = fake_worker(pub_after(6))
        tokens = iter(["a" * 30, "b" * 30])
        w.obtener_token_siar = lambda n, p: next(tokens)
        ok = w.obtener_accesos
        w.obtener_accesos = lambda t: {"error_token": "token inexistente"} if t == "a" * 30 else ok(t)
        self.assertEqual(probe.capture(w, raw=self.raw, now=lambda: w.clock[0], stations=["IB01"]), "ok")

    def test_token_rejected_twice_raises(self):
        w = fake_worker(pub_after(6))
        w.obtener_accesos = lambda t: {"error_token": "token inexistente"}
        with self.assertRaises(RuntimeError) as cm:
            probe.capture(w, raw=self.raw, now=lambda: w.clock[0])
        self.assertIn("Token de 30 caracteres", str(cm.exception))


class TestAnalysis(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raw = Path(self.tmp.name) / "raw"
        self.out = Path(self.tmp.name) / "out"

    def tearDown(self):
        self.tmp.cleanup()

    def days(self):
        with open(self.out / "latencia_por_dia.csv", newline="") as fh:
            return {(r["estacion"], r["fecha"]): r for r in csv.DictReader(fh)}

    def test_latency_interval_and_availability(self):
        # publica a las 07:00 locales de d+1; capturas horarias en el minuto 41 durante 4 dias
        w = fake_worker(pub_after(7))
        run_hours(w, self.raw, datetime(2026, 12, 1, 0, 41, tzinfo=timezone.utc), 96)
        s = probe.analyze(raw=self.raw, out=self.out)
        d = self.days()
        # 1-12 es valido (hubo consultas el mismo dia 1); 30-11 no (ya estaba publicado al empezar)
        self.assertNotIn(("IB01", "2026-11-30"), d)
        r = d[("IB01", "2026-12-01")]
        # invierno, UTC+1: 07:00 local = 06:00 UTC; primera captura despues: 06:41 UTC -> 7,683 h
        self.assertAlmostEqual(float(r["latencia_h"]), 7 + 41 / 60, places=2)
        self.assertAlmostEqual(float(r["latencia_min_h"]), 6 + 41 / 60, places=2)
        self.assertEqual((r["disponible_06h"], r["disponible_08h"]), ("no", "si"))
        self.assertEqual(r["parcial_antes_de_acabar_el_dia"], "no")
        self.assertEqual(r["n_revisiones"], "0")
        self.assertFalse(s["lectura"]["se_cumple"] is None)
        self.assertTrue(s["lectura"]["se_cumple"])
        self.assertEqual(s["lectura"]["primera_hora_con_90"], 8)

    def test_revision_detected(self):
        val = lambda now, d: "3.0" if now < probe.local_midnight(d + timedelta(days=2)) else "3.2"
        w = fake_worker(pub_after(2, val))
        run_hours(w, self.raw, datetime(2026, 12, 1, 0, 41, tzinfo=timezone.utc), 96)
        s = probe.analyze(raw=self.raw, out=self.out)
        r = self.days()[("IB01", "2026-12-01")]
        self.assertEqual(r["n_revisiones"], "1")
        self.assertEqual(r["variables_revisadas"], "EtPMon")
        self.assertAlmostEqual(float(r["max_abs_delta_EtPMon"]), 0.2)
        self.assertTrue(s["lectura"]["recalcular_dias_servidos"])

    def test_partial_same_day(self):
        def f(est, d, now):
            if now < probe.local_midnight(d) + timedelta(hours=12):
                return None
            v = dict(FULL)
            if now < probe.local_midnight(d + timedelta(days=1)):
                v["Radiacion"] = ""  # parcial: incompleto
            return v
        w = fake_worker(f)
        run_hours(w, self.raw, datetime(2026, 12, 1, 0, 41, tzinfo=timezone.utc), 72)
        probe.analyze(raw=self.raw, out=self.out)
        r = self.days()[("IB01", "2026-12-01")]
        self.assertEqual(r["parcial_antes_de_acabar_el_dia"], "si")
        self.assertGreater(float(r["latencia_h"]), 0)  # completo solo despues de medianoche

    def test_gap_gives_undetermined(self):
        w = fake_worker(pub_after(7))
        start = datetime(2026, 12, 1, 0, 41, tzinfo=timezone.utc)
        for h in list(range(0, 28)) + list(range(34, 72)):  # sin consultas de 04:41 a 09:41 UTC del 2-12
            w.clock[0] = start + timedelta(hours=h)
            probe.capture(w, raw=self.raw, now=lambda: w.clock[0], stations=["IB01"])
        probe.analyze(raw=self.raw, out=self.out)
        r = self.days()[("IB01", "2026-12-01")]
        self.assertEqual(r["disponible_06h"], "sin_determinar")
        self.assertEqual(r["disponible_12h"], "si")

    def test_lag_availability_weekday_and_censoring(self):
        # 03.6: publica a las 10:00 de d+2; 4 dias de capturas horarias (hasta el 5-12 a las 01:41 locales)
        w = fake_worker(pub_after(34))
        run_hours(w, self.raw, datetime(2026, 12, 1, 0, 41, tzinfo=timezone.utc), 96)
        s = probe.analyze(raw=self.raw, out=self.out)
        r = self.days()[("IB01", "2026-12-01")]
        self.assertEqual(r["dia_semana"], "martes")
        self.assertEqual((r["disp_d1_12h"], r["disp_d2_08h"], r["disp_d2_10h"], r["disp_d2_12h"], r["disp_d3_06h"]),
                         ("no", "no", "sin_determinar", "si", "si"))
        self.assertEqual((r["dias_tras_d_primera_completa"], r["hora_local_primera_completa"]), ("2", "10"))
        # el 3-12 se publicaria el 5-12 a las 10:00, despues de la ultima captura: censurado desde d+2
        r3 = self.days()[("IB01", "2026-12-03")]
        self.assertEqual((r3["disp_d1_08h"], r3["disp_d2_08h"]), ("no", "fuera_de_ventana"))
        lag = s["disponible_por_retraso"]
        self.assertEqual(lag["disp_d1_12h"]["frac_si"], 0.0)
        self.assertEqual(lag["disp_d3_06h"]["frac_si"], 1.0)
        self.assertLess(lag["disp_d2_08h"]["n"], lag["disp_d1_08h"]["n"])
        self.assertIn("d+2 10h", s["hora_primera_completa"])

    def test_weekly_revision_effect(self):
        # semana completa 7-13 dic (lunes-domingo): EtPMon 2,0 al publicarse y 2,1 dos dias despues (+4,8 %)
        val = lambda now, d: "2.0" if now < probe.local_midnight(d + timedelta(days=3)) else "2.1"
        w = fake_worker(pub_after(2, val))
        start = datetime(2026, 12, 6, 0, 41, tzinfo=timezone.utc)
        run_hours(w, self.raw, start, 24 * 12)
        s = probe.analyze(raw=self.raw, out=self.out)
        wk = s["revision_semanal"]
        lunes = [x for x in wk["detalle"] if x["lunes"] == "2026-12-07"]
        self.assertEqual(len(lunes), 1)
        self.assertAlmostEqual(lunes[0]["pct"], 100 * 0.1 / 2.1, places=3)
        self.assertTrue(s["lectura"]["recalcular_semana_si_siar_revisa"])
        r = self.days()[("IB01", "2026-12-08")]
        self.assertAlmostEqual(float(r["delta_EtPMon_primero_ultimo"]), 0.1)
        self.assertEqual(r["variables_cambiadas_primero_ultimo"], "EtPMon")


@unittest.skipUnless((CAP1 / "siar-sync" / "siar_worker.py").exists(), "sin checkout de Capitulo-1")
class TestQuotaWait(unittest.TestCase):
    """14-12-2026: SIAR congela el contador por minuto y el cliente esperaba para siempre."""

    def worker(self, readings):
        w = types.SimpleNamespace(SiarDailyLimitError=DailyLimit, sleeps=0, reads=0)

        def accesos(_token):
            num, rec = readings[min(w.reads, len(readings) - 1)]
            w.reads += 1
            return dict(NumAccesosMinutoActual=num, MaxAccesosMinuto=5, NumAccesosDiaActual=num, MaxAccesosDia=7200,
                        RegistrosAcumuladosMinuto=rec, MaxRegistrosMinuto=100, RegistrosAcumuladosDia=rec,
                        MaxRegistrosDia=10000)

        def sleep():
            w.sleeps += 1
        w.obtener_accesos, w._sleep_until_next_minute = accesos, sleep
        return w

    def test_free_minute_does_not_wait(self):
        w = self.worker([(1, 9)])
        self.assertNotIn("error", probe.espera_acotada(w)("t", 3))
        self.assertEqual(w.sleeps, 0)

    def test_frozen_counter_waits_one_minute_and_goes_on(self):
        w = self.worker([(4, 36)])   # lectura real del 16-12-2026, repetida sin cambios
        self.assertNotIn("error", probe.espera_acotada(w)("t", 3))
        self.assertEqual(w.sleeps, 1)

    def test_busy_counter_gives_up_and_stays_given_up(self):
        w = self.worker([(4 + i, 36 + i) for i in range(50)])
        wait = probe.espera_acotada(w, max_esperas=3)
        self.assertIn("error", wait("t", 3))
        self.assertEqual(w.sleeps, 3)
        self.assertIn("error", wait("t", 3))
        self.assertEqual(w.sleeps, 3)

    def test_daily_limit_still_raises(self):
        w = self.worker([(1, 9999)])
        with self.assertRaises(DailyLimit):
            probe.espera_acotada(w)("t", 3)


class TestRealWorkerInterface(unittest.TestCase):
    def test_worker_has_what_the_probe_uses(self):
        try:
            w = probe.load_worker(CAP1)
        except ImportError as exc:  # pandas/requests no instalados
            self.skipTest(str(exc))
        for name in ["CANONICAL_COLUMNS", "FIELD_ALIASES", "SIAR_NIF", "SIAR_PASSWORD", "SiarDailyLimitError",
                     "obtener_token_siar", "obtener_accesos", "fetch_data_rango", "_siar_timestamp_to_civil_date", "_message_looks_rate_error"]:
            self.assertTrue(hasattr(w, name), name)
        for c in probe.COMPLETE_FIELDS:
            self.assertIn(c, w.CANONICAL_COLUMNS)
        self.assertEqual(w._siar_timestamp_to_civil_date("2026-11-30T23:00:00").isoformat(), "2026-12-01")


if __name__ == "__main__":
    unittest.main()
