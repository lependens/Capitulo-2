# Activar Murcia y Castilla-La Mancha: pasos

Preparado el 2026-12-29. **Hecho el 31-12:** O1 con 28 días, lluvia descargada y captura SIAR instalada en el servidor. Faltan las noches de captura y los pasos del domingo y el lunes. Detalle técnico: [`README.md`](README.md), «Murcia y Castilla-La Mancha», y [`servidor/README.md`](servidor/README.md).

El domingo 3 se enciende el cálculo. **La app no enseña las regiones hasta el lunes 4**, con el primer cálculo comprobado.

## Antes: tres condiciones

1. **O1 cerrada**, con 28 días válidos: el jueves 31-12 a partir de las 12:45.
2. **Lluvia del 05.3 descargada**: `python3 studies/05_3_lluvia_peninsula/openmeteo.py verificar` dice «faltan 0 trozos».
3. **Tres noches de captura SIAR** de las dos regiones, o dos como mínimo.

Si el domingo falta alguna, se deja para el domingo siguiente.

## Jueves 31-12: captura SIAR en el servidor

Con el permiso de Josep y **después de confirmar O1**. Si se importa Aragón en SIAR Sync ese día, esto va antes.

1. A las 12:47 (o al minuto 47 de otra hora): la prueba con `--no-push` de `servidor/README.md`.
   - La primera vez son 36 consultas y se corta a los 34 minutos. Es normal que diga «parcial» si solo faltan las últimas del barrido.
   - Tiene que salir HTTP 200 y filas en las seis provincias (`MU`, `AB`, `CR`, `CU`, `GU`, `TO`). **Si alguna falla, se para aquí.** Es lo único que no se ha podido comprobar antes.
2. Copia del cron e instalación de la línea de las 03:05 UTC (`# SIAR_MURCIA_CLM`). La de O1 y la de la península no se tocan.

**Viernes, sábado y domingo por la mañana:** en `data/raw/siar_murcia_clm/estado.csv` hay una fila nueva y las 68 estaciones tienen datos.

## Domingo 3-1: encender

1. Comprobar las tres condiciones.
2. **Fusionar el PR «1 de 2: topes de descarga».** Baja el tope a 6.000 llamadas al día y 2.000 por hora.

   | | Al día | Peor hora |
   |---|---|---|
   | Web y capturas, con las dos regiones | ~2.690 | ~2.680 |
   | Descargas de estudios | 6.000 | 2.000 |
   | **Total** | **~8.690** | **~4.680** |
   | Límite | 9.000 (nuestro) | 5.000 ([Open-Meteo](https://open-meteo.com/en/terms)) |

3. **Josep**, por la noche: GitHub → Capitulo-2 → *Settings* → *Secrets and variables* → *Actions* → pestaña *Variables* → *New repository variable*. Nombre `MURCIA_CLM_ACTIVA`, valor `si`.

## Lunes 4-1: comprobar y abrir

1. En la primera ejecución de `prototipo-web`:
   - existen `site/data/murcia/registro/2027-01-04.json` y el de `castilla_la_mancha`;
   - 146 y 868 puntos, con la semana del 28-12 al 3-1 completa;
   - peso de ~146 y ~868 llamadas, y menos de 12 minutos;
   - la mayoría de los días pasados llevan la red (`dias_con_idw`); el domingo puede llevar solo el modelo hasta el martes;
   - Baleares, la península y el boletín han salido como siempre.
2. Mirar la página en las dos regiones: 8,2 % en Murcia, 9,0 % en Castilla-La Mancha, 13,7 % por encima de 800 m; previsión y lluvia, sin error conocido.
3. **Fusionar el PR «2 de 2: regiones en el contrato v1».**
4. Lanzar `prototipo-web` con «solo desplegar» y ver en verde `comprobar_v1`.
5. Abrir Mi riego en un punto de cada región, y en dos de frontera: Hellín (Albacete) y Villacarrillo (Jaén).

**Al día siguiente:** gasto real de Open-Meteo por debajo de 9.000, y actualizar `README.md`, `PENDIENTE.md` y `ESTADO.md`.

## Si algo va mal

- **Apagar:** `MURCIA_CLM_ACTIVA` = `no`. Baleares y la península no dependen de esto.
- **Quitar las regiones de la app:** revertir el PR «2 de 2» y desplegar.
- **Quitar la captura:** `crontab ~/crontab.antes-murcia-clm-AAAA-MM-DD`.
