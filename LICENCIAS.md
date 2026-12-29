# Licencias y condiciones de los datos

Propuesta del chat director (2026-12-08, E5 de la revisión externa 1). La decide Josep.

| Qué | Licencia | Notas |
|---|---|---|
| Código propio (`src/`, `tools/`, `studies/**/*.py`, `prototipo_web/`) | **Apache-2.0** (fichero `LICENSE`, a añadir desde GitHub: *Add file → Create new file → `LICENSE` → Choose a license template*) | Permite cualquier uso, también el comercial, con atribución; incluye cláusula de patentes |
| Documentos, criterios (`config/`), informes y datos derivados propios (métricas, predicciones, tablas) | **CC BY 4.0** | Cita: el DOI de Zenodo |
| Respuestas de **Open-Meteo** (crudos de la API en el repo y en las *releases*) | **CC BY 4.0** de Open-Meteo.com, con su atribución | La licencia de los **datos** es CC BY 4.0. El uso **gratuito de la API** es solo no comercial: eso limita cómo se consultan, no la redistribución de lo descargado con atribución |
| Datos **SiAR** (MAPA) | Condiciones del MAPA | El manual de la Web API de SiAR autoriza el uso y la reproducción **citando expresamente como fuente el SiAR del MAPA**; los datos del día en curso no están validados del todo. No menciona el uso comercial. Cita: «Fuente: SiAR, Ministerio de Agricultura, Pesca y Alimentación» |
| ERA5, ERA5-Land, AgERA5 (Copernicus) y DEM de Copernicus | Licencia de Copernicus (CC BY 4.0 para ERA5), con su atribución | — |
| ECMWF datos abiertos | CC BY 4.0, con su atribución | — |
| AEMET OpenData | Reutilización citando a AEMET como fuente | — |
| **SIGPAC de Baleares** (FOGAIBA, IDE de les Illes Balears; estudio 09) | **CC BY-SA**, sin número de versión: la ficha del servicio (`data/raw_09/sigpac/iteminfo.json`, campo `licenseInfo`) dice solo «Creative Commons en la modalidad Reconocimiento-Compartir Igual (by-sa)». Capa «Recintes SIGPAC Illes Balears» (`GOIB_SIGPAC_IB`, capa 1), caché «Agost2026», descargada el 2026-12-10 (`data/raw_09/sigpac/manifest.json`). Propiedad intelectual de la Administració de la Comunitat Autònoma de les Illes Balears | Los agregados derivados (`studies/09_viento_entorno_baleares/results/sigpac_*`) se publican con **CC BY-SA 4.0** (compartir igual), no con la CC BY 4.0 del resto. Como la ficha no fija versión, se usa la 4.0; las licencias BY-SA admiten publicar las adaptaciones con una versión posterior de la misma licencia. Alternativa si se rehace el 09: el SIGPAC nacional del FEGA, con CC BY 4.0. Cita: «SIGPAC, FOGAIBA, Govern de les Illes Balears (IDEIB)». Las páginas crudas, en la release `datos-09` |
| **MeteoGalicia** (Xunta de Galicia; estudio 12) | **CC BY-SA 4.0**, según la [ficha 0114 de datos abiertos](https://abertos.xunta.gal/catalogo/medio-abiente/-/dataset/0114/estacions-meteoroloxicas) (leída el 2026-12-29). El aviso legal de MeteoGalicia solo pide citar la fuente; se aplica lo más estricto | Lo derivado (`studies/12_galicia/data/`) se publica con **CC BY-SA 4.0**, no con la CC BY 4.0 del resto. Cita: «Fuente de los datos: MeteoGalicia, Consellería de Medio Ambiente e Cambio Climático, Xunta de Galicia». Detalle: `studies/12_galicia/INVENTARIO.md` |

**Sello de tiempo de los criterios:** cada *release* archivada en Zenodo lleva DOI y fecha. Lo que la fecha puede probar:
- **Criterios todavía sin datos** (07 y adenda 7.1, 03.6, 05.2.1, 04 v4/v4.1): el sello de Zenodo es un prerregistro externo de verdad. Hay que archivar ya.
- **Estudios ya ejecutados:** la fecha de cada criterio está en el historial de commits y PR de GitHub, que es interno. La comunicación lo dice así, sin llamarlo prerregistro externo.
