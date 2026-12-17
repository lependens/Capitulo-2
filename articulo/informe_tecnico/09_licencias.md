# 9. Licencias, créditos y agradecimientos

## Fuentes de datos

| Fuente | Uso en este informe | Licencia y condiciones | Cómo se cita |
|---|---|---|---|
| **SiAR**, Ministerio de Agricultura, Pesca y Alimentación | Datos de las 9 estaciones de Baleares con los que se calcula la referencia PM, la lluvia y los *inputs* de sensor; previsión de ET0 (captura) | El aviso legal de la web SiAR permite la reutilización **comercial y no comercial**: hay que citar la fuente, no desnaturalizar la información ni sugerir aval del MAPA, indicar la fecha de actualización si la tiene y conservar los metadatos | «Fuente: Sistema de Información Agroclimático para el Regadío. Ministerio de Agricultura, Pesca y Alimentación» |
| **Open-Meteo.com** | ET0 y variables de rejilla (`archive`, `historical_forecast`, *previous runs*, `forecast`), lluvia | Datos CC BY 4.0; API gratuita solo **no comercial** (menos de 10.000 llamadas al día). Cuenta como comercial cualquier web o app con suscripciones o anuncios; las donaciones voluntarias sí se permiten | Zippenfenig, P. (2023). Open-Meteo.com Weather API. Zenodo. doi:10.5281/zenodo.7970649 |
| **ECMWF**, datos abiertos en tiempo real | Previsión IFS (captura propia, estudio 04) | CC BY 4.0 desde octubre de 2025; permite uso comercial con atribución | «Fuente: ECMWF» |
| **Copernicus Climate Change Service**: ERA5 y ERA5-Land | Fuentes con licencia candidatas (estudio 03.4.2) | CC BY 4.0, uso comercial con atribución | «ECMWF Reanalysis data (ERA5), © ECMWF, retrieved via the Copernicus Climate Data Store. Licensed under CC-BY-4.0» |
| **Copernicus Climate Change Service**: AgERA5 v2.0 | Fuente con licencia (03.4, 03.4.1, 03.4.2) y lluvia (05.1) | CC BY 4.0 | C3S, AgERA5 v2.0, doi:10.24381/f9c1f09d |
| **AEMET OpenData** | Previsión municipal (captura, comparador del 04 fase B), pluviómetros (05.2) y viento diario (09) | Reutilización, incluida la comercial, citando la fuente y sin sugerir aval | «Fuente: AEMET» |
| **SIGPAC de Baleares** (FOGAIBA, IDEIB) | Fracción regada y cobertura (09) | **CC BY-SA**, sin versión en la ficha del servicio (`data/raw_09/sigpac/iteminfo.json`); capa `GOIB_SIGPAC_IB`/1, caché «Agost2026», descargada el 2026-12-10. Los agregados derivados se publican con CC BY-SA 4.0 (las licencias BY-SA admiten una versión posterior para las adaptaciones) | «SIGPAC, FOGAIBA, Govern de les Illes Balears (IDEIB)» |
| Natural Earth | Línea de costa (03.1.2, variante A) | Dominio público | — |

Los resultados derivados (tablas, figuras, modelos) **modifican los datos originales**: agregación diaria, cálculo de la ET0, corrección con modelos y sumas semanales, como exige CC BY 4.0.

## Software

Python, numpy, pandas, scikit-learn (Pedregosa et al., 2011) y matplotlib. Cómputo en GitHub Actions y Kaggle.

## Agradecimientos

Al SiAR del Ministerio de Agricultura, Pesca y Alimentación por mantener y publicar la red agroclimática; a Open-Meteo, ECMWF y el Copernicus Climate Change Service por los datos abiertos. [PENDIENTE: agradecimientos personales y al tutor, si procede.]

## Código y datos

Código, criterios, datos procesados y resultados: repositorio público [`lependens/Capitulo-2`](https://github.com/lependens/Capitulo-2). Referencia PM y modelos V2: [`lependens/Capitulo-1`](https://github.com/lependens/Capitulo-1). Licencias: código Apache-2.0; documentos, criterios y datos derivados propios CC BY 4.0, salvo los agregados del SIGPAC (CC BY-SA) (`LICENSE`, `LICENCIAS.md`). Archivo en Zenodo: doi:10.5281/zenodo.25024994 (todas las versiones).
