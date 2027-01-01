"""Estudio 12: comprobacion previa, con una muestra, de que 19061 a 19064 dan los mismos valores que las 4 de SIAR.

Pedida por Josep el 1-1-2027, antes de dar por buena la identificacion del punto 7 de INVENTARIO.md. Solo enero y julio
de 2022 y solo las cuatro de CONTROL; los limites son los de C1 (thresholds_v12_1.json). NO sustituye a C1, que se hara
con 2020-2025 a partir del 8 de enero. Como mucho 12 peticiones, con 2 minutos entre intentos.

    python studies/12_galicia/fase1_muestra.py bajar                  # en Actions
    python studies/12_galicia/fase1_muestra.py comparar --capitulo1 C1
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MESES, INTENTOS, ESPERA_S = ((2022, 1), (2022, 7)), 6, 120


def _carga(n):
    s = importlib.util.spec_from_file_location("e12m_" + n, HERE / (n + ".py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def bajar():
    B = _carga("fase1_bajar")
    B.DATA.mkdir(parents=True, exist_ok=True)
    cfg, c = B.config(), B.recoger.Cliente(parada=B.DATA / "parada.json")
    ids = [i for i, e in cfg["stations_allowed"].items() if e["papel"] == "CONTROL"]
    filas, info, parada = {}, [], None
    try:
        for a, m in MESES:
            for k in range(1, INTENTOS + 1):
                # NO_ANTES no se aplica: Josep pidio esta muestra el 1-1-2027
                nuevas, ajenas = B.pedir_mes(c, a, m, ids, cfg["data"]["variables"], ahora=B.NO_ANTES)
                filas.update({(f["fecha"], f["idEstacion"], f["parametro"]): f for f in nuevas})
                n = len({f["fecha"] for f in nuevas})
                info.append({"mes": f"{a}-{m:02d}", "intento": k, "dias": n, "ajenas_descartadas": ajenas})
                print(info[-1], flush=True)
                if n == len(B.dias(a, m)):
                    break
                time.sleep(ESPERA_S)
    except B.recoger.Parada as e:
        parada = str(e)
    B.escribir(B.DATA / "valores_muestra.csv.gz", filas.values())
    (B.DATA / "peticiones_muestra.json").write_text(json.dumps(
        {"licencia": "CC BY-SA 4.0", "fuente": "MeteoGalicia, Xunta de Galicia", "parada": parada, "intentos": info,
         "peticiones": c.registro}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def comparar(c1):
    F = _carga("fase1")
    mg, s = F.leer_mg(F.DATA / "valores_muestra.csv.gz"), F.CONFIG["stations_allowed"]
    out = {}
    for i in sorted(mg):
        b, h = F.leer_siar(c1, s[i]["siar"], "2021-12-31", "2022-08-01")
        a = mg[i].assign(u2=mg[i].u_2m)
        p, por, idx = F.cumple_c1(a, b)
        x, y = a.loc[idx], b.loc[idx]
        out[i] = {"siar": s[i]["siar"], "dias_comunes": len(idx), "pct_cumplen_todo": round(p, 1), "pct_por_variable": por,
                  "mayor_diferencia": {v: round(float((x[v] - y[v]).abs().max()), 3) for v in F.VARS},
                  "pct_un_dia_antes": F.cumple_c1(F.desplazar(a, -1), b)[0],
                  "pct_un_dia_despues": F.cumple_c1(F.desplazar(a, 1), b)[0], "siar_sha256": h}
    F.RESULTS.mkdir(parents=True, exist_ok=True)
    F.guardar_json(F.RESULTS / "muestra_mismas.json", out)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    bajar() if sys.argv[1] == "bajar" else comparar(Path(sys.argv[3]))
