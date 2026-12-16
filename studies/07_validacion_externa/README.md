# Estudio 07: validación externa en Castilla-La Mancha, Murcia y Galicia

Estado: **PLAN, criterios congelados** en [`config/thresholds_v7.json`](../../config/thresholds_v7.json) al fusionar el PR que los crea (2026-12-02). Se congeló **antes de calcular ninguna PM de estas tres regiones y antes de conocer ningún resultado del 06**. Prompt de ejecución en [`PROMPT_CHAT.md`](PROMPT_CHAT.md).

**Ejecución (2026-12-03): fase 0.** Catálogo en `data/` (`datos.py catalogo`, del Info/ESTACIONES guardado por el 06): 41 CLM, 38 MU y 4 Galicia tras el prefiltro, como en el JSON. ERA5 del CDS con `.github/workflows/estudio07_era5.yml` (crudos en la release `datos-07`). ERA5 completo (83 estaciones, tabla diaria `data/era5_h_d.csv.gz`). **Fase 0b (2026-12-09):** `.github/workflows/estudio07_openmeteo.yml`, mismo flujo y cota que el 06; no descarga mientras al 06 le quede algún trozo (también 2000–2003) y comparte su grupo de concurrencia. SARAH-3 se omite (decisión de Josep, 2026-12-16).

**Fase 1 (2026-12-16): lista de incluidas publicada antes de calcular ninguna métrica.** Procedimiento del 06 sin cambios (`referencia.py`, que importa el del 06): **control de Baleares superado** (19.272 filas de 2020–2025 iguales, diferencia máxima 3·10⁻⁸ mm/día, `results/control_baleares.json`). PM de las 83 estaciones calculada **fuera del repo** con los crudos de Capitulo-1 `870f751` (`datos_siar_v3`, hasta el 2026-11-29); solo se publican los recuentos de días válidos y el QA (83 PASS); la PM no se ha mirado. `lista.py`: **40 CLM, 29 MU, 4 Galicia** (CLM y MU confirmatorias, ≥ 10; Galicia descriptiva); ninguna bajo plástico. `data/estaciones_incluidas.csv`, SHA256 `96233d91971fb3b313b5ad32efcedc1a952bba98df50ca06d70a1aaded657775` (todos los SHA256 en `data/lista.manifest.json`).

## Por qué

El 06 mide el modelo dentro de Andalucía y Extremadura, dejando fuera una estación cada vez. Pero el servicio tendrá que dar la ET0 en regiones donde el modelo **no ha visto ninguna estación**. La pregunta que decide si se puede extender a toda España es:

1. **¿Sirve el modelo peninsular sin reentrenar en otra región?** ¿O hay que entrenar con estaciones de cada región (techo local)?
2. **¿Se mantiene la media modelo + red** fuera de la zona de entrenamiento?
3. **¿Es correcto el error que anunciaríamos?** El producto promete un error conocido: hay que comprobar que el error medido en el 06 predice el de una región nueva.

## Diseño (detalle en el JSON)

- **Entrenamiento:** las estaciones incluidas del 06, 2004–2019, con los hiperparámetros que eligió el 06. No se vuelve a elegir nada.
- **Regiones de prueba:**

| Región | Estaciones (prefiltro de fechas del 06) | Papel |
|---|---|---|
| Castilla-La Mancha (AB, CR, CU, GU, TO) | 41, de 365 a 1.109 m (dentro del rango de altitud del 06, 1–1.201 m) | confirmatoria |
| Murcia (MU) | 38: 24 de la red regional y 14 del Ministerio | confirmatoria, también por red |
| Galicia (C0, LU) | 4: C01, C02, LU01, LU02 (331–412 m, desde 2005) | **descriptiva** |

- **Métricas principales:** error de la **ET0 semanal** (suma lunes–domingo, en mm y %) y **sesgo por estación**. El RMSE diario pasa a secundario (lo pedía el traspaso: 0,05 mm/día no cambia el riego).
- **Margen de equivalencia: 5 % de la ET0 semanal media** de cada región (en Baleares sería ~1 mm/semana). No hay un estándar único en la bibliografía. Se justifica con tres argumentos:
  - el ruido de sensores de la propia estación mueve la ET0 diaria menos de un 5 % (Moratiel et al., 2013, NHESS);
  - el error de aplicación del riego supera al de la ET (Jensen y Wright), y los servicios de asesoramiento asumen eficiencias del 80–90 % (IFAPA);
  - el Kc tiene una incertidumbre del 10–20 %.

### Métodos

| Método | Qué es |
|---|---|
| OM crudo | la rejilla sin corregir |
| **HGB-S0-T** | **principal**: entrenado en Andalucía y Extremadura, aplicado sin reentrenar |
| HGB-S0-L | techo local: entrenado con las demás estaciones de la misma región |
| HGB-S0-TL | ampliado: Andalucía y Extremadura + la región (informativo) |
| IDW, PM vecina | la red (todas las estaciones incluidas salvo la evaluada) |
| media-T | 0,5 × HGB-S0-T + 0,5 × IDW |
| AHC transferido y AHC vecina | informativos (¿basta un coeficiente mensual?) |
| ERA5 | informativo (vía con licencia) |
| media_wd, terreno | condicionales: entran solo si el 06 los adopta |

### Hipótesis (por región; CLM y MU)

| | Pregunta | Se cumple si |
|---|---|---|
| H7.0 | ¿Corrige la rejilla? | HGB-S0-T < OM crudo (IC 95 % < 0) |
| H7.1 | ¿Transfiere sin reentrenar? | HGB-S0-T equivalente al techo local (TOST, margen del 5 %) o mejor |
| H7.2 | ¿Se replica la media? | media-T gana a la IDW y a HGB-S0-T |
| H7.3 | ¿Vale el error anunciado? | error semanal ≤ 1,25 × el del 06, y estaciones con sesgo > 0,2 mm/día como mucho 15 puntos más que en el 06 |

**Predicción registrada:** antes de calcular, el chat de ejecución escribe aquí la predicción numérica del error semanal de HGB-S0-T en cada región: el del 06, sin ajustar. Después se compara con lo observado.

**Predicción registrada (2026-12-16, commit propio, antes de calcular ninguna métrica de CLM, Murcia o Galicia).** Es el error del 06 en r = 0 (TEST 2020–2025), sin ajustar (`studies/06_andalucia_extremadura/results/error_semanal.csv` y `metrics_by_station.csv`, método `HGB_S0`):

| Región | RMSE semanal relativo de HGB-S0-T (predicción) | Umbral H7.3a (1,25 ×) | Estaciones con \|sesgo\| > 0,2 mm/día (predicción) | Umbral H7.3b (+15 puntos) |
|---|---|---|---|---|
| Castilla-La Mancha | 15,2 % (3,75 mm/semana) | ≤ 19,0 % | 55,9 % | ≤ 70,9 % |
| Murcia | 15,2 % (3,75 mm/semana) | ≤ 19,0 % | 55,9 % | ≤ 70,9 % |
| Galicia (descriptiva) | 15,2 % | — (regla 5: el doble, 30,4 %) | 55,9 % | — |

Informativo, misma fuente: MAE semanal 10,6 %. Los mm/semana son los del 06; en cada región el porcentaje se calcula sobre la media de la suma semanal de PM de su cohorte, como manda el JSON.

### Informativos

- Galicia completa, por estación y sin IC.
- SARAH-3 en Galicia: ¿mejora la radiación de satélite a la de Open-Meteo en el clima nublado?
- Murcia por red.
- Control de dominio (inputs fuera del rango de entrenamiento).
- Confirmación 2026.
- **Transferencia a Baleares (L24):** el modelo peninsular aplicado a las 9 de Baleares frente al HGB-S0 del 03.2. La PM de Baleares ya es conocida: se declara.

### Regla de interpretación (tabla de decisión del servicio)

1. **H7.1 sí:** la región se sirve con el modelo peninsular. Si se cumple en CLM y MU, la regla para una región nueva es: modelo peninsular + validación descriptiva con sus estaciones. **H7.1 no:** hay que entrenar con estaciones de cada región; HGB-S0-TL dice si basta con añadirlas.
2. **H7.2 sí:** la media también cerca de la red en regiones nuevas; si no, solo HGB-S0-T.
3. **H7.3 sí:** se puede publicar el error del 06 como error esperado; si no, solo el medido en cada región.
4. **H7.0 no:** esa región no se sirve.
5. **Galicia:** si su error semanal supera el doble del del 06, el servicio no cubre el clima atlántico sin validación propia.

## Ejecución prevista

| Paso | Qué | Cuándo |
|---|---|---|
| 0 | Catálogo de las tres regiones (del catálogo guardado por el 06) y descargas de **ERA5** (cuota del CDS, independiente) y **SARAH-3** (Galicia) | ya |
| 0b | Descarga de **Open-Meteo** para las ~83 estaciones | cuando acabe la del 06 (hacia el 10 de diciembre), para no restarle cuota |
| 1 | Referencia PM con el procedimiento del 06 y control de Baleares; lista de incluidas publicada con SHA256 | cuando Josep tenga los crudos SIAR de las tres regiones **y** el 06 esté cerrado |
| 2 | Predicción registrada (commit propio) | antes del cálculo |
| 3 | Cálculo: un ajuste de HGB-S0-T y LOSO dentro de cada región | local o Kaggle (es pequeño: ~80 estaciones) |
| 4 | Informe y cierre según `docs/COMO_ACTUALIZAR.md` | — |

## Riesgos

- **El ciego es de procedimiento.** Los crudos de SIAR traen la ET0 de SIAR (`EtPMon`); nadie la mira hasta publicar la lista.
- **Depende del 06:** si el 06 se retrasa, el 07 espera; si el 06 cambia de método del servicio, entra como condicional, sin tocar este plan.
- **Galicia:** con 4 estaciones solo es descriptiva. Usar otra red (MeteoGalicia) sería otro estudio, con otra referencia y otra licencia sin verificar.
- **Murcia:** dos redes con mantenimiento distinto; por eso se informa por red.
- **Solape con una posible comparación en la cuenca del Júcar (L27):** incluye estaciones de Albacete y Cuenca. Para no romper el ciego del 07, esa comparación va **después** del 07.

## Adendas del 07

- **7.1** ([`thresholds_v7_1.json`](../../config/thresholds_v7_1.json), 2026-12-08): brazo informativo HGB-S0 sin altitud.
- **7.2** ([`thresholds_v7_2.json`](../../config/thresholds_v7_2.json)): brazo PM_VIENTO e H7.4; sensibilidad con bootstrap jerárquico y modelo mixto (la regla usa la inferencia principal).
- **7.3** ([`thresholds_v7_3.json`](../../config/thresholds_v7_3.json), 2026-12-10, antes de calcular ninguna PM de estas regiones): brazos informativos **sin J01 en el entrenamiento** (HGB-S0, HGB-S0 sin altitud y media). Motivo: la [revisión del director del 06](../06_andalucia_extremadura/README.md#revisión-del-director-2026-12-10) sospecha que J01 (Huesa, 779 m) contamina el modelo a través de la altitud; en el 06, HGB-S0 falla en AL12, GR10 y J04, todas entre 740 y 800 m, justo la altitud de la meseta. Añade también, como informativos, los modelos finales del 06.1 y el 06.3 si existen, elegidos solo con Andalucía y Extremadura: el 07 hace así de prueba ciega de los modelos nuevos. Lectura: el modelo mixto de la 7.2 da IC demasiado estrechos (la sensibilidad fiable es el bootstrap jerárquico), y el terreno entra por la regla literal del 06, que depende sobre todo de AL12.

## Adenda 4 del 06 (2026-12-07)

La exclusión de estaciones **bajo plástico** ([`config/thresholds_v6_4.json`](../../config/thresholds_v6_4.json)) se aplica también al catálogo de Castilla-La Mancha, Murcia y Galicia antes de publicar la lista.
