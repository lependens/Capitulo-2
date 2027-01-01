# Traspaso del chat del prototipo web (2027-01-01)

Para que un chat nuevo siga sin leer el anterior. Lo pendiente con detalle está en [`PENDIENTE.md`](PENDIENTE.md) y el funcionamiento, en [`README.md`](README.md). Aquí, las reglas, el estado de hoy y lo que toca primero.

## Qué pegar en el chat nuevo

> Sigues con la web «Cuánto regar esta semana» de `lependens/Capitulo-2`, carpeta `prototipo_web/`. Respóndeme siempre en español, corto y fácil de leer en el móvil. Lee primero `prototipo_web/TRASPASO_CHAT.md` y solo después lo que necesites de `PENDIENTE.md` y `README.md`. Dime en cinco líneas cómo está todo y qué toca primero.

## Qué es

- Web: https://lependens.github.io/Capitulo-2/. Baleares y, en pruebas, Andalucía y Extremadura. Murcia y Castilla-La Mancha, preparadas.
- La app es otro repo, `lependens/mi-riego`, con su propio chat. Lee los datos de esta web.
- Boletín semanal los lunes con Brevo. Solo Baleares y en castellano.

## Reglas de Josep y del director

**Trabajo**
- Es un producto, no un estudio: no se recalculan ni reinterpretan resultados. Los errores que se publican son los de los estudios.
- No se toca `studies/` ni `config/`: se importa su código. Sin ANN.
- Si algo no se puede hacer tal cual, se para y se propone la alternativa. Al acabar cada paso, resumen corto.
- Se pueden fusionar los PR propios con los tests en verde, **salvo que Josep diga que lo revisa el director**.
- `contrato_v1/regiones.json` es del director. Solo se edita con permiso para ese cambio.
- No se toca SIAR Sync ni el análisis de O1.

**Mi riego**
- No tocar `prototipo_web/site/app/`.
- No cambiar nombres, campos, unidades ni ruta de `data/ultimo.json`, `data/peninsula/ultimo.json` y `data/v1/` sin avisar antes a Josep. Añadir campos se puede, pero se avisa.
- `site/balance.js` es la versión de referencia y la app lleva una copia: si cambia, decir qué y por qué.
- Un fallo de la app no se corrige aquí: se le dice a Josep.
- No se borra ningún dato de Capitulo-2.

**Seguridad y privacidad**
- Claves solo en los secretos de GitHub: `BREVO_API_KEY`, `BOLETIN_CORREO_PRUEBA`, `AEMET_API_KEY`. Nunca en ficheros, registros, errores ni direcciones web.
- Ningún correo de suscriptores en el repo ni en los registros.
- Sin cookies, analítica ni anuncios. El único formulario que envía datos es el alta del boletín. Siempre se citan las fuentes.

**Cuota de Open-Meteo:** 9.000 llamadas al día como máximo, sumando todos los chats.

## Cómo se trabaja

- Tests: `PYTHONPATH=src python3 -m unittest discover -s tests` (unos 5 minutos).
- GitHub con `gh api`; los comandos `gh pr` pueden fallar. Las variables del repo no se pueden leer desde el chat: las cambia Josep.
- **Fusionar no publica.** Para publicar sin descargar nada, con la cola del workflow vacía:

  ```bash
  gh api -X POST repos/lependens/Capitulo-2/actions/workflows/prototipo_web.yml/dispatches -f ref=main -f 'inputs[solo_desplegar]=true'
  ```
- El workflow diario tiene cuatro horas programadas (05:15, 08:15, 12:15 y 17:15 UTC), y GitHub lo retrasa a menudo varias horas.
- Textos: `t()` en `site/app.js` busca primero la clave `_zona` (Murcia y Castilla-La Mancha), luego `_pen` (también para esas dos si no hay `_zona`) y al final la general. **Si se cambia un texto `_pen`, hay que mirar que exista su `_zona`.** Siempre en español y catalán, y subir el `?v=` de `app.js` en `index.html`.
- Las páginas de la península se rehacen en cada despliegue desde el registro; no están en el repo.

## Estado el 1-1-2027 por la noche

| Asunto | Estado |
|---|---|
| Web y cálculo diario | Funcionan: cálculo del 1-1 hecho en las dos zonas |
| Lluvia de Andalucía y Extremadura con SIAR + AEMET | [PR #377](https://github.com/lependens/Capitulo-2/pull/377), tests en verde. **Lo revisa y decide el director.** Sin publicar |
| AEMET | **No responde desde el 31-12** (`TimeoutError`). Última descarga buena, 30-12 a las 12:48 UTC. Sin ella, la lluvia sale de SIAR sola |
| Origen de la ET0 de cada día en la v1 | PR #376, de otro chat. Toca `publicar_v1.py`, como el #377 |
| Murcia y Castilla-La Mancha | PR #342 y #343, de otro chat. Pasos y fechas en [`ACTIVAR_MURCIA_CLM.md`](ACTIVAR_MURCIA_CLM.md): domingo 3-1 y lunes 4-1 |
| O1 | 28 de 28 días válidos. Su cron sigue hasta que el 03.6 se ejecute, el 2-1 |

## Qué toca, por orden

1. **PR #377, cuando el director responda.** Le quedan dos decisiones, explicadas en el PR: las 15 estaciones SIAR que el servidor no guardaba (J01 entre ellas) y la entrada `lluvia_solo_siar` de 2,9 mm. Después de fusionar:
   - publicar y mirar la página en ES y CA y `data/v1/indice.json`;
   - avisar a Josep para Mi riego: cambian los valores de la lluvia de la península y llega el código por día;
   - a la mañana siguiente, comprobar que las capturas de `data/raw/siar_peninsula/` traen J01 y las otras 14;
   - cuando vuelva AEMET, comprobar los 9 grupos de `datos/aemet_peninsula/manifest.csv`. Esa descarga **no se ha probado de verdad**, porque AEMET estaba caída.
2. **2-1, cuando acabe el 03.6:** cambiar en el servidor el cron horario de O1 por el diario. Comandos en [`servidor/README.md`](servidor/README.md), «Verdad del marcador cuando acabe O1». Hace falta que Josep abra Cockpit y dé permiso. El chat anterior tiene un aviso programado para las 17:00.
3. **AEMET:** mirar cada día si vuelve. El lunes 4-1, si sigue caída, la semana pasada (28-12 a 3-1) no tendrá ningún día de AEMET. El texto de Baleares que lo dice va en el #377: **sin publicarlo, la web seguirá describiendo SiAR + AEMET en la nota general**, aunque la tabla sí diga «solo SiAR».
4. **Lunes 4-1:** comprobar que el boletín sale.

## Sin decidir (Josep o el director)

- Que el servidor de Josep lance el boletín del lunes por la mañana: necesita un permiso limitado de GitHub.
- Boletín en catalán y boletín para la península.
- Lo que queda de la auditoría 10 y las comprobaciones de capturas SIAR: en `PENDIENTE.md`.

## Ficheros principales

| Fichero | Para qué |
|---|---|
| `semanal.py`, `semanal_peninsula.py`, `semanal_zonas.py` | Descarga y cálculo de Baleares, de la península y de las zonas nuevas |
| `lluvia.py`, `comprobar_lluvia.py` | Lluvia SIAR + AEMET y su control contra el estudio (el de la península llega con el #377) |
| `registro.py`, `marcador.py`, `verdad.py` | Emisión de cada día, «¿Cómo acertamos?» y datos reales de SIAR |
| `publicar_v1.py`, `CONTRATO_DATOS.md`, `contrato_v1/regiones.json` | Datos estables para Mi riego |
| `boletin.py`, `BOLETIN.md` | Boletín |
| `site/` | La página |
| `tools/siar_peninsula.py` | Captura SIAR en el servidor de casa |
