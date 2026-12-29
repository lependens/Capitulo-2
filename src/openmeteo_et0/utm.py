"""Coordenadas del catalogo SIAR: grados frente a UTM.

El catalogo (Info/ESTACIONES) da cada estacion en grados (texto GGMMSSmmm + hemisferio) y en UTM (XUTM, YUTM, Huso).
En 5 de las 635 no coinciden: tres llevan W donde es E (CS12, HU04, HU06) y dos tienen mal la latitud (GC110, V109).
Regla: si difieren mas de 1 km valen las UTM. Solo libreria estandar.
"""
import math

UMBRAL_KM = 1.0


def a_grados(x, y, huso):
    """(latitud, longitud) de una coordenada UTM del hemisferio norte. Serie de Kruger de orden 3, elipsoide GRS80."""
    a, f, k0 = 6378137.0, 1 / 298.257222101, 0.9996
    n = f / (2 - f)
    r = k0 * a / (1 + n) * (1 + n ** 2 / 4 + n ** 4 / 64)
    xi, eta = y / r, (x - 500000.0) / r
    beta = (n / 2 - 2 * n ** 2 / 3 + 37 * n ** 3 / 96, n ** 2 / 48 + n ** 3 / 15, 17 * n ** 3 / 480)
    delta = (2 * n - 2 * n ** 2 / 3 - 2 * n ** 3, 7 * n ** 2 / 3 - 8 * n ** 3 / 5, 56 * n ** 3 / 15)
    x1 = xi - sum(b * math.sin(2 * j * xi) * math.cosh(2 * j * eta) for j, b in enumerate(beta, 1))
    e1 = eta - sum(b * math.cos(2 * j * xi) * math.sinh(2 * j * eta) for j, b in enumerate(beta, 1))
    chi = math.asin(math.sin(x1) / math.cosh(e1))
    lat = chi + sum(d * math.sin(2 * j * chi) for j, d in enumerate(delta, 1))
    return math.degrees(lat), 6 * huso - 183 + math.degrees(math.atan2(math.sinh(e1), math.cos(x1)))


def distancia_km(lat1, lon1, lat2, lon2):
    p, q, r, s = (math.radians(v) for v in (lat1, lon1, lat2, lon2))
    h = math.sin((r - p) / 2) ** 2 + math.cos(p) * math.cos(r) * math.sin((s - q) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def coordenadas(registro, dms):
    """(lat, lon, None) en grados o, si las UTM difieren mas de 1 km, (lat, lon, aviso) con las UTM.

    registro: el del catalogo SIAR; dms: la funcion que lee sus grados (catalogo.dms del 06).
    """
    lat, lon = dms(registro["Latitud"]), dms(registro["Longitud"])
    u = a_grados(float(registro["XUTM"]), float(registro["YUTM"]), int(registro["Huso"]))
    km = distancia_km(lat, lon, *u)
    if km <= UMBRAL_KM:
        return lat, lon, None
    return (*u, {"grados_catalogo": [round(lat, 4), round(lon, 4)], "utm": [round(u[0], 4), round(u[1], 4)],
                 "diferencia_km": round(km, 1)})
