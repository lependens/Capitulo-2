"""Estudio 05.1: lluvias corregidas y balance con Kc simple y dual para todas las fuentes de ET0 del 05.

Criterios en config/thresholds_v5_1.json (congelado; tabla de Kc dual aprobada en el PR #46). Reutiliza el montaje y el
balance del 05 (studies/05_balance_hidrico/balance.py) sin copiarlos.

Uso:
    python studies/05_1_lluvia_kc_dual/run.py      # results/units.csv.gz, results/rain_params.json
"""

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "studies/05_balance_hidrico"))
sys.path.insert(0, str(HERE))
import balance as B  # noqa: E402
import lluvia as L  # noqa: E402

CONFIG = ROOT / "config/thresholds_v5_1.json"
FOLDS = ROOT / "studies/03_5_confirmacion_2026/results/folds.json"
RAIN_SIAR_DEV = ROOT / "data/reference/siar_lluvia_2004_2019.csv"
RAIN_AG = ROOT / "data/processed/agera5.csv"  # AgERA5 del 03.4 (precip_ag_mm), informativo
RESULTS = HERE / "results"
DEV = ("2004-01-01", "2019-12-31")

RAINS = ["siar", "om", "om_umbral", "om_cuantiles", "siar_idw"]
RAINS_AG = ["ag", "ag_cuantiles"]


def load_dual(path=CONFIG):
    t = json.loads(Path(path).read_text(encoding="utf-8"))["kc_dual_tabla"]
    crops = {k: v for k, v in t["cultivos"].items() if not k.startswith("_")}
    soils = {k: v for k, v in t["suelos"].items() if not k.startswith("_")}
    return t["comunes"], crops, soils


def load_folds():
    return {f["id"]: f for f in json.loads(FOLDS.read_text(encoding="utf-8"))["folds"]}


def ag_rain():
    if not RAIN_AG.exists():
        return None
    return pd.read_csv(RAIN_AG, usecols=["station_code", "date", "precip_ag_mm"]).rename(columns={"precip_ag_mm": "precip_mm"})


def dev_pairs(product="om"):
    """Pares diarios (station_code, date, om, siar) de DESARROLLO 2004-2019 (om = OM, o AgERA5 si product='ag')."""
    src = pd.read_csv(B.RAIN_OM, usecols=["station_code", "date", "precip_mm"]) if product == "om" else ag_rain()
    om = src.rename(columns={"precip_mm": "om"})
    si = pd.read_csv(RAIN_SIAR_DEV).rename(columns={"precip_mm": "siar"})
    d = om.merge(si, on=["station_code", "date"], how="inner")
    return d[(d.date >= DEV[0]) & (d.date <= DEV[1])].reset_index(drop=True)


def station_pos():
    st = pd.read_csv(B.STATIONS)
    return {r.station_code: (r.latitude_deg, r.longitude_deg_derived) for r in st.itertuples()}


def add_rains(inp, folds, params, params_ag=None):
    """Anade a la tabla del 05 las lluvias corregidas de cada (fold, estacion) con los parametros de SU fold."""
    pos = station_pos()
    siar_raw = pd.read_csv(B.RAIN_SIAR).pivot(index="date", columns="station_code", values="precip_mm")
    ag_w = None
    if params_ag is not None:
        cal = pd.Index([x.isoformat() for x in B.dates_between()], name="date")
        ag_w = ag_rain().pivot(index="date", columns="station_code", values="precip_mm").reindex(cal)
        nb = B.neighbours()
    frames = []
    for (scheme, fold, st), g in inp.groupby(["scheme", "fold", "station_code"], sort=True):
        g = g.sort_values("date").copy()
        prm, train = params[fold], folds[fold]["train"]
        assert st not in train, f"{st} esta en el entrenamiento de {fold}"
        months = g["date"].str[5:7].astype(int).to_numpy()
        om = g["lluvia_om"].to_numpy()
        g["lluvia_om_umbral"] = L.apply_threshold(om, prm["u"])
        g["lluvia_om_cuantiles"] = L.apply_qmap(prm["qmap"], om, months)
        tv = {s: siar_raw[s].reindex(g["date"]).to_numpy() for s in train}
        idw = L.idw_series(pos[st], tv, pos)
        if np.isnan(idw).any():
            raise ValueError(f"IDW de lluvia sin ninguna estacion de entrenamiento con dato en {fold} {st}")
        g["lluvia_siar_idw"] = idw
        if ag_w is not None:  # AgERA5 de la celda de la estacion (huecos: la estacion mas cercana, como en el 05)
            ag = B._fill_nearest(ag_w, st, nb[st]).reindex(g["date"]).to_numpy()
            if np.isnan(ag).any():
                raise ValueError(f"AgERA5 sin rellenar en {fold} {st}")
            g["lluvia_ag"] = ag
            g["lluvia_ag_cuantiles"] = L.apply_qmap(params_ag[fold]["qmap"], ag, months)
        frames.append(g)
    return pd.concat(frames, ignore_index=True)


def _run_group(args):
    (scheme, fold, st), g, crops, soils, common, dcrops, dsoils, rains = args
    days = B.dates_between()
    year = g["date"].str[:4].astype(int)
    coh = g.groupby(year)["en_cohorte"].sum()
    rows = []
    for rv in rains:
        p = g[f"lluvia_{rv}"].tolist()
        for cname, crop in crops.items():
            dual = dcrops[cname]
            kc, act, ini = B.kc_series(crop, days)
            kcb, fc, act2, ini2 = B.kcb_fc_series(crop, dual, days, common["Kc_min"], common["Kc_max"])
            assert act == act2 and ini == ini2
            for sname, soil in soils.items():
                taw = soil["agua_disponible_mm_por_m"] * crop["Zr_m"]
                raw = crop["p"] * taw
                for src in B.SOURCES:
                    et0 = g[src].tolist()
                    for mode in ("simple", "dual"):
                        if mode == "simple":
                            out = B.water_balance(et0, p, kc, act, ini, taw, raw)
                        else:
                            out = B.water_balance_dual(
                                et0, p, kcb, fc, act, ini, taw, raw, dsoils[sname]["TEW_mm"], dsoils[sname]["REW_mm"],
                                common["Kc_max"], dual["fw_riego"], dual["riego"] == "goteo",
                                common["umbral_lluvia_que_moja_mm"])
                        res = B.annual(days, out, act)
                        for y, r in res.items():
                            ndays = 366 if y % 4 == 0 else 365
                            idx = [i for i, d in enumerate(days) if d.year == y]
                            extra = {}
                            if mode == "dual":
                                extra = {"E": sum(out["E"][i] for i in idx)}
                            rows.append({"scheme": scheme, "fold": fold, "station_code": st, "year": y, "kc": mode,
                                         "rain": rv, "crop": cname, "soil": sname, "source": src,
                                         "TAW": taw, "RAW": raw, **r, **extra,
                                         "P": sum(p[i] for i in idx if act[i]),
                                         "dias_fuera_cohorte": ndays - int(coh[y])})
    return rows


def run(workers=None):
    t0 = time.time()
    _, crops, soils = B.load_config()
    common, dcrops, dsoils = load_dual()
    assert set(dcrops) == set(crops) and set(dsoils) == set(soils)
    folds = load_folds()
    pairs = dev_pairs()
    inp = B.build_inputs()
    params = {f: L.fit_fold(pairs, folds[f]["train"]) for f in sorted(inp.fold.unique())}
    params_ag = None
    if RAIN_AG.exists():
        pairs_ag = dev_pairs("ag")
        params_ag = {f: L.fit_fold(pairs_ag, folds[f]["train"]) for f in sorted(inp.fold.unique())}
    inp = add_rains(inp, folds, params, params_ag)
    rains = list(RAINS) + (RAINS_AG if params_ag is not None else [])
    groups = [(k, g.sort_values("date"), crops, soils, common, dcrops, dsoils, rains)
              for k, g in inp.groupby(["scheme", "fold", "station_code"], sort=True)]
    rows = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(_run_group, groups):
            rows.extend(r)
    df = pd.DataFrame(rows)
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / "units.csv.gz"
    tmp = out.with_suffix(".tmp")
    df.to_csv(tmp, index=False, compression="gzip", float_format="%.4f")
    tmp.replace(out)
    def _desc(p):
        return {k: v for k, v in p.items() if k != "qmap"} | {
        "qmap_p0_om": {m: round(q["p0_om"], 4) for m, q in p["qmap"].items()},
        "qmap_p0_siar": {m: round(float(np.mean(q["siar_sorted"] <= 0)), 4) for m, q in p["qmap"].items()},
        "qmap_n": {m: q["n"] for m, q in p["qmap"].items()}}
    rp = {"om": {f: _desc(p) for f, p in params.items()}}
    if params_ag is not None:
        rp["ag"] = {f: _desc(p) for f, p in params_ag.items()}
    (RESULTS / "rain_params.json").write_text(json.dumps(rp, indent=1, ensure_ascii=False), encoding="utf-8")
    # lluvia diaria por variante (para el informe y la descripcion de las lluvias)
    cols = ["scheme", "fold", "station_code", "date", "en_cohorte"] + [f"lluvia_{r}" for r in rains]
    inp[cols].to_csv(RESULTS / "rain_daily.csv.gz", index=False, compression="gzip", float_format="%.2f")
    print(f"{out}: {len(df)} filas en {time.time() - t0:.0f} s; lluvias {rains}")
    return df


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=None)
    a = ap.parse_args(argv)
    run(a.workers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
