# Aviso del 05.3 al chat del prototipo web (2027-01-01)

**La lluvia pasada de Andalucía y Extremadura debe salir de los pluviómetros de SIAR + AEMET, no de Open-Meteo** (regla 1, las dos comunidades). Detalle en el [README](README.md).

## Qué debe cambiar

1. **Fuente.** El mismo método que ya usa Baleares (`prototipo_web/lluvia.py`): media ponderada por el inverso de la distancia al cuadrado de los pluviómetros con dato ese día.
   - Solo los que estén a **50 km o menos** del punto. En Baleares no había ese límite.
   - AEMET: `Ip` = 0, `Acum` = sin dato, y el día de 07 a 07 h cuenta en el día en que empieza.
   - Relevo por día: SIAR + AEMET; si no hay AEMET, SIAR; si no hay ninguno a 50 km, Open-Meteo. Ya existe el código por día `A`, `E`, `S`, `O` en `lluvia_pasada_fuente`.
   - Estaciones SIAR: fuera las «bajo plástico» (H102–H107). J01 sí cuenta para la lluvia.
2. **Pluviómetros AEMET:** los 203 con `en_red` = 1 en [`results/inventario_aemet.csv`](results/inventario_aemet.csv); sus coordenadas originales, en `data/raw_053/aemet/inventario.json`. Son **9 peticiones** de 25 pluviómetros como máximo.
3. **Control antes de publicar:** que la web dé, en unos días pasados, lo mismo que `calculo.fuentes` de este estudio, como se hizo en Baleares con los 3,62 mm.
4. **Textos y cifra** en `contrato_v1/regiones.json` (la pone el director), **a la vez que el cambio de fuente, no antes:**
   - `lluvia_pasada`: «Pluviómetros de SiAR y AEMET» / «Pluviòmetres de SiAR i AEMET».
   - `errores`, id `lluvia`: `estado` «medido», `valor` 2.6, `unidad` «mm/semana», `periodo` «2020-2025», `estudio` «05.3».
   - ES: «La lluvia sale de los pluviómetros de SiAR y AEMET, con un error medio de 2,6 mm por semana. El lunes, cuando aún faltan los últimos días de AEMET, es de 2,8 mm.»
   - CA: «La pluja surt dels pluviòmetres de SiAR i AEMET, amb un error mitjà de 2,6 mm per setmana. El dilluns, quan encara falten els darrers dies d'AEMET, és de 2,8 mm.»

**Mientras la web siga con Open-Meteo**, su error ya se conoce: **4,5 mm por semana**, y da un 15 % de lluvia de más. Se puede cambiar ya el «no sabemos cuánto se equivoca».

## Qué conviene avisar al usuario

- En **semanas de más de 30 mm** el error medio es de unos 12 mm: si tiene pluviómetro, que se fíe del suyo.
- En el **norte de Cáceres** (Tiétar, Jerte, Ambroz) la estimación puede dar lluvia de más, porque cuenta con pluviómetros de la sierra.

## Qué no cambia

La previsión de lluvia, la ET0 y las demás regiones. Murcia y Castilla-La Mancha necesitan su propia comprobación (regla 6).

Fuentes: SiAR (MAPA), AEMET y Open-Meteo.
