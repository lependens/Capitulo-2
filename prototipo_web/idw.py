"""IDW de la ET0 SIAR del dia (potencia 2, todas las estaciones con dato), como studies/05_1_lluvia_kc_dual
(lluvia.idw_series). Solo biblioteca estandar."""
from __future__ import annotations

import math


def km(lat1, lon1, lat2, lon2):
    la1, lo1, la2, lo2 = map(math.radians, (lat1, lon1, lat2, lon2))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def idw(lat, lon, valores: dict, posiciones: dict, excluir=None, potencia=2.0):
    """valores: {estacion: valor o None}; posiciones: {estacion: (lat, lon)}. None si no hay ninguna con dato.
    En la posicion exacta de una estacion (< 10 m) devuelve su valor."""
    num = den = 0.0
    for s, v in valores.items():
        if v is None or s == excluir or s not in posiciones:
            continue
        d = km(lat, lon, *posiciones[s])
        if d < 0.01:
            return v
        w = 1.0 / d ** potencia
        num += w * v
        den += w
    return num / den if den > 0 else None


def media(hgb, idw_v):
    """0,5 x HGB-S0 + 0,5 x IDW (05.1); si no hay IDW ese dia, HGB-S0 solo."""
    if hgb is None:
        return None
    return hgb if idw_v is None else 0.5 * hgb + 0.5 * idw_v
