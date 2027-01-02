"""Prototipo web, fase 2: boletin de los lunes por Brevo (prototipo_web/BOLETIN.md).

Decision de Josep (2026-12-08): se envia como CAMPANA de Brevo a la lista del boletin, porque asi Brevo pone la baja
con un clic y gestiona el doble opt-in. Cada lunes:
  1. lee los contactos de la lista (solo los confirmados estan en ella: doble opt-in) y sus parcelas (P1_..P3_);
  2. calcula las cifras de cada parcela con el mismo balance que la pagina (boletin_calc.js -> site/balance.js);
  3. escribe las cifras de la semana en los atributos B1_..B3_ de cada contacto;
  4. crea la campana con la plantilla (que lee esos atributos) y la envia.
Si algo falla en 1-3, no se envia nada. Los datos de los contactos solo estan en memoria: NUNCA se escriben en el repo
ni se imprimen (los registros de Actions solo muestran recuentos).

    python prototipo_web/boletin.py preparar      # crea lista y atributos en Brevo (idempotente)
    python prototipo_web/boletin.py prueba        # todo el proceso, pero la campana solo va al correo de prueba
    python prototipo_web/boletin.py enviar        # envio real (solo lunes, una vez por semana)
Variables: BREVO_API_KEY (secreto), BOLETIN_CORREO_PRUEBA (secreto, para «prueba»).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ULTIMO = HERE / "site" / "data" / "ultimo.json"
ESTADO = HERE / "datos" / "boletin_envios.json"     # solo fechas, id de campana y recuentos
API = "https://api.brevo.com/v3"
LISTA = "Boletin ET0 Baleares"
WEB = "https://lependens.github.io/Capitulo-2/"
MAX_PARCELAS = 3
CULTIVOS = {"cesped": "césped", "almendro": "almendro", "olivo": "olivo", "vina": "viña", "citricos": "cítricos",
            "tomate_verano": "tomate de verano"}
RIEGOS = {"goteo": "goteo", "aspersion": "aspersión", "superficie": "superficie"}
FASES = {"calendario", "inicial", "desarrollo", "media", "final", "fuera"}
ARBOLES = {"almendro", "olivo", "vina", "citricos"}
# atributos de alta (los rellena el formulario) y de la semana (los escribe este programa)
ATR_PARCELA = ["PUNTO", "CULTIVO", "FASE", "RIEGO", "AREA", "TIPO", "CAUDAL"]
ATR_SEMANA = ["LUGAR", "CULTIVO_TXT", "ET0P", "OM", "SIAR", "LLUVIA", "DEMAS", "ET0S", "RIEGO_TXT", "HORAS", "AVISO"]


# ---------------------------------------------------------------- montaje (sin red)

def fmt(x, d=1):
    if x is None:
        return "—"
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def _grupos(attrs: dict):
    """Parcelas en bruto: del atributo PARCELAS («punto|cultivo|fase|riego|area;...», el que rellena el formulario de
    la web) o, si no existe, de los atributos P1_..P3_."""
    txt = attrs.get("PARCELAS")
    if txt:
        out = []
        for trozo in str(txt).split(";")[:MAX_PARCELAS]:
            v = (trozo.split("|") + [""] * 7)[:7]
            out.append(dict(zip(ATR_PARCELA, [x.strip() for x in v])))
        return out
    return [{k: attrs.get(f"P{i}_{k}") for k in ATR_PARCELA} for i in range(1, MAX_PARCELAS + 1)]


def parcelas_de(attrs: dict):
    """Parcelas validas del contacto. Las incompletas o con valores desconocidos se ignoran."""
    out = []
    for i, g in enumerate(_grupos(attrs), start=1):
        if not g["PUNTO"] or g["CULTIVO"] not in CULTIVOS or g["RIEGO"] not in RIEGOS:
            continue
        fase = g["FASE"] if g["FASE"] in FASES else "calendario"
        try:
            area = float(g["AREA"]) if g["AREA"] not in (None, "") else 0.0
        except (TypeError, ValueError):
            area = 0.0
        tipo = g.get("TIPO") if g.get("TIPO") in ("marco", "superficie") else (
            "marco" if g["CULTIVO"] in ARBOLES else "superficie")    # altas antiguas sin el campo
        try:
            caudal = float(g.get("CAUDAL")) if g.get("CAUDAL") not in (None, "") else 0.0
        except (TypeError, ValueError):
            caudal = 0.0
        out.append({"n": i, "punto": str(g["PUNTO"]), "cultivo": g["CULTIVO"], "fase": fase, "riego": g["RIEGO"],
                    "area_m2": max(area, 0.0), "tipo": tipo, "caudal_lh": max(caudal, 0.0)})
    return out


def calcular(datos: dict, parcelas: list, node="node"):
    """Cifras de cada parcela con site/balance.js (una sola llamada a node)."""
    if not parcelas:
        return []
    entrada = json.dumps({"datos": datos, "parcelas": parcelas})
    r = subprocess.run([node, str(HERE / "boletin_calc.js")], input=entrada, capture_output=True, text=True,
                       check=True)
    return json.loads(r.stdout)


FUENTES_LLUVIA = (("A", "SiAR + AEMET"), ("E", "AEMET"), ("S", "solo SiAR"), ("O", "Open-Meteo"))


def fuente_lluvia(fuentes) -> str:
    """«SiAR + AEMET 4 días, solo SiAR 3 días; provisional»: de donde sale la lluvia de la semana (lluvia.py)."""
    if not fuentes:
        return "Open-Meteo"
    n = {c: fuentes.count(c) for c, _ in FUENTES_LLUVIA}
    partes = [t if n[c] == 7 else f"{t} {n[c]} día{'s' if n[c] > 1 else ''}" for c, t in FUENTES_LLUVIA if n[c]]
    if not partes:
        return "sin datos"
    return ", ".join(partes) + ("; provisional" if n["S"] or n["O"] else "")


def textos(pc: dict, c: dict | None) -> dict:
    """Atributos B{n}_* (texto ya formateado) de una parcela para la plantilla."""
    if c is None:
        return {"LUGAR": f"punto {pc['punto']} (sin datos esta semana)", "CULTIVO_TXT": CULTIVOS[pc["cultivo"]],
                "ET0P": "—", "OM": "", "SIAR": "", "LLUVIA": "—", "DEMAS": "—", "ET0S": "—",
                "RIEGO_TXT": "sin datos esta semana", "HORAS": "", "AVISO": ""}
    dentro = c["dominio"] == "dentro"
    unidad = "por árbol" if pc.get("tipo") == "marco" else f"en {fmt(pc['area_m2'], 0)} m²"
    def litros(x):
        if x is None or pc["area_m2"] <= 0:
            return ""
        m3 = f" = {fmt(x / 1000, 1)} m³" if x >= 1000 else ""
        return f" ({fmt(x, 0)} litros{m3} {unidad})"
    if not c["en_campo"]:
        riego = "nada: el cultivo no está en campo esta semana"
    else:
        riego = f"{fmt(c['riego_semana_mm'])} mm{litros(c['riego_semana_l'])}"
    demas = c["de_mas_mm"]
    om = ""
    if c["om_pasada"] is not None and c["et0_pasada"]:
        om = f"{fmt(c['om_pasada'])} mm ({(c['om_pasada'] / c['et0_pasada'] - 1) * 100:+.0f} %)".replace("+", "+").replace(".", ",")
    siar = ""
    if c.get("siar"):
        s_ = c["siar"]
        siar = f"{fmt(s_['et0'])} mm en {s_['nombre']} ({s_['codigo']}, a {fmt(s_['km'], 0)} km)"
    horas = ""
    litros_sem = c["riego_semana_l"]
    if pc.get("caudal_lh", 0) > 0 and litros_sem is not None and c["en_campo"]:
        minutos = round(litros_sem / pc["caudal_lh"] * 60)
        horas = f"{minutos // 60} h {minutos % 60:02d} min a la semana con {fmt(pc['caudal_lh'], 0)} L/h"
    aviso = "" if dentro else ("Error no verificado en este punto: está por encima del límite de altitud comprobado en Baleares."
                               if c["dominio"] == "fuera_alto" else "Error no verificado en este punto: está por debajo del límite de altitud comprobado en Baleares.")
    return {
        "LUGAR": f"{c['lat']:.2f}, {c['lon']:.2f} ({fmt(c['alt'], 0)} m)",
        "CULTIVO_TXT": f"{CULTIVOS[pc['cultivo']]}, {RIEGOS[pc['riego']]}",
        "ET0P": f"{fmt(c['et0_pasada'])} mm" + (" (error absoluto medio semanal: 7,4\u00a0% en 2020–2025 y 6,1\u00a0% en 2026, estudio 05.1)" if dentro else ""),
        "OM": om, "SIAR": siar, "HORAS": horas,
        "LLUVIA": f"{fmt(c['lluvia_pasada'])} mm ({fuente_lluvia(c.get('lluvia_fuente'))})",
        "DEMAS": ("—" if demas is None else f"{fmt(demas)} mm{litros(c['de_mas_l'])}"),
        "ET0S": f"{fmt(c['et0_semana'])} mm" + (" (previsión experimental; error absoluto medio semanal: 8,6\u00a0% en la prueba exploratoria del estudio 04, fase A)" if dentro else ""),
        "RIEGO_TXT": riego,
        "AVISO": aviso,
    }


def atributos_semana(attrs: dict, datos: dict, node="node") -> dict:
    """Atributos que se escriben en el contacto esta semana (los de parcelas que no existen se vacian)."""
    pcs = parcelas_de(attrs)
    cifras = calcular(datos, pcs, node)
    out = {"BOL_SEMANA": f"{datos['dias_semana'][0]} a {datos['dias_semana'][6]}", "BOL_PARCELAS": len(pcs)}
    for i in range(1, MAX_PARCELAS + 1):
        for k in ATR_SEMANA:
            out[f"B{i}_{k}"] = ""
    for pc, c in zip(pcs, cifras):
        for k, v in textos(pc, c).items():
            out[f"B{pc['n']}_{k}"] = v
    return out


def plantilla() -> str:
    """HTML de la campana (lenguaje de plantillas de Brevo). {{ unsubscribe }} es la baja con un clic."""
    bloques = []
    for i in range(1, MAX_PARCELAS + 1):
        bloques.append(f"""{{% if contact.B{i}_LUGAR %}}
<table role="presentation" style="width:100%;border-collapse:collapse;margin:14px 0;border:1px solid #d9ded6">
<tr><td colspan="2" style="background:#eef3ea;padding:8px 10px;font-weight:bold">Parcela {i}: {{{{ contact.B{i}_CULTIVO_TXT }}}} · {{{{ contact.B{i}_LUGAR }}}}</td></tr>
<tr><td style="padding:6px 10px">ET0 de la semana pasada</td><td style="padding:6px 10px;text-align:right">{{{{ contact.B{i}_ET0P }}}}</td></tr>
{{% if contact.B{i}_OM %}}<tr><td style="padding:6px 10px">Open-Meteo sin corregir daba</td><td style="padding:6px 10px;text-align:right">{{{{ contact.B{i}_OM }}}}</td></tr>{{% endif %}}
{{% if contact.B{i}_SIAR %}}<tr><td style="padding:6px 10px">Medido por SIAR en la estación más cercana</td><td style="padding:6px 10px;text-align:right">{{{{ contact.B{i}_SIAR }}}}</td></tr>{{% endif %}}
<tr><td style="padding:6px 10px">Lluvia de la semana pasada</td><td style="padding:6px 10px;text-align:right">{{{{ contact.B{i}_LLUVIA }}}}</td></tr>
<tr><td style="padding:6px 10px">Regado de más con Open-Meteo sin corregir</td><td style="padding:6px 10px;text-align:right">{{{{ contact.B{i}_DEMAS }}}}</td></tr>
<tr><td style="padding:6px 10px">ET0 prevista esta semana</td><td style="padding:6px 10px;text-align:right">{{{{ contact.B{i}_ET0S }}}}</td></tr>
<tr><td style="padding:8px 10px;font-weight:bold">Cuánto regar esta semana</td><td style="padding:8px 10px;text-align:right;font-weight:bold">{{{{ contact.B{i}_RIEGO_TXT }}}}</td></tr>
{{% if contact.B{i}_HORAS %}}<tr><td style="padding:6px 10px">Tiempo de riego</td><td style="padding:6px 10px;text-align:right">{{{{ contact.B{i}_HORAS }}}}</td></tr>{{% endif %}}
{{% if contact.B{i}_AVISO %}}<tr><td colspan="2" style="padding:6px 10px;background:#fff9db">{{{{ contact.B{i}_AVISO }}}}</td></tr>{{% endif %}}
</table>
{{% endif %}}""")
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"></head>
<body style="font-family:Arial,Helvetica,sans-serif;color:#1d2a24;max-width:640px;margin:0 auto;padding:12px">
<h1 style="font-size:20px;margin:0 0 4px">Cuánto regar esta semana</h1>
<p style="color:#5b6b63;margin:0 0 10px">Semana del {{{{ contact.BOL_SEMANA }}}} · Baleares</p>
{''.join(bloques)}
<p style="font-size:13px;color:#5b6b63">«Cuánto regar» parte del agua que necesita el cultivo esta semana (ET0 prevista × coeficiente de cultivo Kc de la FAO-56): es la necesidad neta. La cifra que te damos es el agua que debes aplicar, que tiene en cuenta la eficiencia de tu sistema de riego (suelo franco arenoso). Se descuenta la lluvia de la semana pasada que queda en el suelo; la lluvia prevista no. La previsión es experimental: la fase B del estudio 04 todavía está en curso. Es una orientación: sigue el asesoramiento técnico de la finca.</p>
<p style="font-size:13px;color:#5b6b63">La lluvia sale de los pluviómetros del SiAR y, cuando ya hay datos, de los de AEMET en Baleares; los días sin ninguno, de Open-Meteo. En cada parcela decimos de dónde sale. Es provisional mientras faltan los de AEMET, que suele publicarlos con 3 o 4 días de retraso: cuando lleguen, la web se actualiza. Error absoluto medio de la lluvia semanal: 3,6 mm con SiAR + AEMET y 4,5 mm solo con SiAR (Open-Meteo: 5,8 mm; estudio 05.2).</p>
<p><a href="{WEB}" style="color:#1f5f8b">Ver tus parcelas en el mapa</a> · <a href="{WEB}#marcador" style="color:#1f5f8b">¿Cómo acertamos?</a> · <a href="{WEB}privacidad.html" style="color:#1f5f8b">Privacidad</a></p>
<p style="font-size:12px;color:#5b6b63">Datos: SiAR (MAPA), © AEMET (elaboración propia), Open-Meteo.com (CC BY 4.0), Copernicus DEM. Proyecto personal sin ánimo de lucro.<br>
¿No quieres recibirlo más? <a href="{{{{ unsubscribe }}}}">Darte de baja con un clic</a>.</p>
</body></html>"""


# ---------------------------------------------------------------- Brevo

class BrevoError(RuntimeError):
    pass


def _api(metodo, ruta, cuerpo=None, clave=None):
    clave = clave or os.environ.get("BREVO_API_KEY")
    if not clave:
        raise BrevoError("falta BREVO_API_KEY")
    req = urllib.request.Request(API + ruta, method=metodo,
                                 data=None if cuerpo is None else json.dumps(cuerpo).encode(),
                                 headers={"api-key": clave, "accept": "application/json",
                                          "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            return json.loads(b) if b else {}
    except urllib.error.HTTPError as e:
        # sin el cuerpo de la respuesta: podria contener un correo
        raise BrevoError(f"{metodo} {ruta.split('?')[0].rsplit('/', 1)[0]}/…: HTTP {e.code}") from None


def lista_id():
    for off in range(0, 5000, 50):
        r = _api("GET", f"/contacts/lists?limit=50&offset={off}")
        for l in r.get("lists", []):
            if l["name"] == LISTA:
                return l["id"]
        if len(r.get("lists", [])) < 50:
            return None


def _todos(lid):
    out = []
    for off in range(0, 100000, 500):
        r = _api("GET", f"/contacts/lists/{lid}/contacts?limit=500&offset={off}")
        cs = r.get("contacts", [])
        out += cs
        if len(cs) < 500:
            return out


def es_baja(c, lid):
    """Dado de baja: bloqueado en Brevo (enlace de baja de la campana) o desapuntado de la lista."""
    return bool(c.get("emailBlacklisted")) or lid in (c.get("listUnsubscribed") or [])


def contactos(lid, todos=None):
    todos = _todos(lid) if todos is None else todos
    return [c for c in todos if not es_baja(c, lid)]


def borrar_bajas(lid, todos=None):
    """Decision de Josep (20-12): al darse de baja se borra el contacto de Brevo, con sus parcelas y resultados.
    Se hace al empezar cada envio. El registro solo guarda cuantos se borran, nunca el correo ni el id."""
    todos = _todos(lid) if todos is None else todos
    bajas = [c for c in todos if es_baja(c, lid)]
    fallos = 0
    for c in bajas:
        try:
            _api("DELETE", f"/contacts/{c['id']}?identifierType=contact_id")
        except BrevoError:
            fallos += 1          # sin detalles: el mensaje podria llevar datos del contacto
    print(json.dumps({"bajas_borradas": len(bajas) - fallos, "bajas_con_error": fallos}))
    return len(bajas) - fallos, fallos


def remitente():
    act = [s for s in _api("GET", "/senders").get("senders", []) if s.get("active")]
    if not act:
        raise BrevoError("no hay remitente verificado y activo")
    return {"email": act[0]["email"], "name": act[0].get("name") or "Cuánto regar esta semana"}


def cmd_preparar():
    tipos = {"BOL_SEMANA": "text", "BOL_PARCELAS": "float", "PARCELAS": "text"}
    for i in range(1, MAX_PARCELAS + 1):
        for k in ATR_PARCELA:
            tipos[f"P{i}_{k}"] = "float" if k in ("AREA", "CAUDAL") else "text"
        for k in ATR_SEMANA:
            tipos[f"B{i}_{k}"] = "text"
    existentes = {a["name"] for a in _api("GET", "/contacts/attributes").get("attributes", [])}
    nuevos = 0
    for n, t in tipos.items():
        if n not in existentes:
            _api("POST", f"/contacts/attributes/normal/{n}", {"type": t})
            nuevos += 1
    lid = lista_id()
    if lid is None:
        carpetas = _api("GET", "/contacts/folders?limit=10&offset=0").get("folders", [])
        fid = carpetas[0]["id"] if carpetas else _api("POST", "/contacts/folders", {"name": "Prototipo web"})["id"]
        lid = _api("POST", "/contacts/lists", {"name": LISTA, "folderId": fid})["id"]
    s = remitente()
    print(json.dumps({"lista_id": lid, "atributos_nuevos": nuevos, "atributos_total": len(tipos),
                      "remitente_publico": s["email"]}, ensure_ascii=False))


def _estado():
    return json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {}


def cmd_enviar(prueba: bool, hoy: date | None = None):
    datos = json.loads(ULTIMO.read_text(encoding="utf-8"))
    hoy = hoy or date.fromisoformat(datos["fecha_calculo"])
    semana = datos["lunes"]
    if not prueba:
        if hoy.weekday() != 0 or datos["fecha_calculo"] != semana:
            print(f"hoy no es lunes con el calculo del lunes ({datos['fecha_calculo']}): no se envia")
            return
        if semana in _estado():
            print(f"el boletin de la semana {semana} ya se envio: no se repite")
            return
    lid = lista_id()
    if lid is None:
        raise BrevoError("no existe la lista; ejecuta «preparar»")
    todos = _todos(lid)
    borradas, fallos_baja = borrar_bajas(lid, todos)     # 0) primero, borrar las bajas (politica 1.3)
    cs = contactos(lid, todos)
    if prueba:
        dest = os.environ.get("BOLETIN_CORREO_PRUEBA", "").strip().lower()
        if not dest:
            raise BrevoError("falta BOLETIN_CORREO_PRUEBA")
        cs = [c for c in cs if c["email"].strip().lower() == dest]
        if not cs:
            raise BrevoError("el correo de prueba no esta confirmado en la lista: date de alta con el formulario")
    # 1-2) calcular todo antes de tocar nada en Brevo
    cambios = [(c["id"], atributos_semana(c.get("attributes") or {}, datos)) for c in cs]
    con_parcelas = sum(1 for _, a in cambios if a["BOL_PARCELAS"] > 0)
    # 3) escribir las cifras de la semana (si falla, se para aqui y no se envia nada)
    for cid, a in cambios:
        _api("PUT", f"/contacts/{cid}?identifierType=contact_id", {"attributes": a})
    # 4) campana
    camp = _api("POST", "/emailCampaigns", {
        "name": f"Boletin {semana}" + (" (prueba)" if prueba else ""),
        "subject": f"Cuánto regar esta semana ({datos['dias_semana'][0][8:]}–{datos['dias_semana'][6][8:]}/{semana[5:7]})",
        "sender": remitente(), "htmlContent": plantilla(), "recipients": {"listIds": [lid]},
        "inlineImageActivation": False})
    if prueba:
        _api("POST", f"/emailCampaigns/{camp['id']}/sendTest", {"emailTo": [os.environ["BOLETIN_CORREO_PRUEBA"].strip()]})
        _api("DELETE", f"/emailCampaigns/{camp['id']}")
        print(json.dumps({"modo": "prueba", "semana": semana, "contactos_actualizados": len(cambios),
                          "con_parcelas": con_parcelas}, ensure_ascii=False))
        return
    _api("POST", f"/emailCampaigns/{camp['id']}/sendNow")
    est = _estado()
    est[semana] = {"campana": camp["id"], "contactos": len(cambios), "con_parcelas": con_parcelas,
                   "bajas_borradas": borradas, "bajas_con_error": fallos_baja,
                   "enviado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps(est, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"modo": "real", "semana": semana, **est[semana]}, ensure_ascii=False))


if __name__ == "__main__":
    orden = sys.argv[1:2]
    try:
        if orden == ["preparar"]:
            cmd_preparar()
        elif orden == ["prueba"]:
            cmd_enviar(prueba=True)
        elif orden == ["enviar"]:
            cmd_enviar(prueba=False)
        else:
            raise SystemExit(__doc__)
    except BrevoError as e:
        raise SystemExit(f"boletin: {e} (no se ha enviado nada)")
