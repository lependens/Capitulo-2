# Pendientes del prototipo web

Registro de lo que queda por hacer en el prototipo «Cuánto regar esta semana». Cuando algo se haga, se marca con [x], la fecha y el PR, sin borrarlo.

Última revisión: 2026-12-28.

## Península (Andalucía y Extremadura)

- [x] **Cálculo diario de la península** (2026-12-17): `semanal_peninsula.py`. M\* (confirmado a ciegas por el 07), IDW sin J01, media, previsión × AHC, 10 modelos por grupos y la IDW sin la estación en el marcador. Probado con datos simulados.
- [x] **Registro y marcador de la península**, con la sección experimental (2026-12-17).
- [x] **Página de la península**: selector de zona, textos del director y notas de 800 m (2026-12-17).
- [x] **Descarga diaria de Open-Meteo de la península activa** desde el 22-12: 1.454 puntos, primer registro y página publicados. El atasco del 21-12 eran peticiones sin respuesta que agotaban 90 s de espera; ahora la espera es de 20 s. Se descarga una vez al día (si ya está en el registro no se repite) y nunca entre la medianoche de Madrid y la de UTC, para no sumar dos días en la misma cuota.
- [x] La semana pasada y el riego de la península salían incompletos porque el registro empezó el martes 22. **Completos desde el 28-12** en los 1.454 puntos.
  - El chat del 06.4 tiene un tope de 7.000 por día UTC y 3.000 por hora (PR #255). Le quedan unas 79.000 llamadas; acaba hacia el 29-12.
  - Prototipo: 1.454 de la península y unas 210 de Baleares. En total, 8.664 al día como máximo, por debajo de 9.000.
  - En el peor caso por hora: 3.000 + 1.454 = 4.454.
  - Los días del 1 al 3-12 que pasaron de 10.000 no son del 06.4: su descarga empezó el 16-12.
- [x] Registro, página y gasto comprobados el 28-12: un registro diario del 22 al 28-12; descarga y cálculo, 9 min (límite, 15); peso real, 1.454. Día con más gasto del 22 al 28-12, contando todos los chats: unas 8.800 llamadas (27-12), por debajo de 9.000.
- [ ] Al terminar lo anterior, actualizar el README, `ESTADO.md` e `IDEAS.md`.

## Murcia y Castilla-La Mancha (preparadas el 28-12, sin activar)

Detalle en el README, «Murcia y Castilla-La Mancha». No se activan hasta que acaben las descargas del 06.4, el 05.3 y el 10.

- [x] Ficha, rejilla, media histórica, cálculo, marcador, página en ES y CA, workflow y captura SIAR, con tests.
- [ ] **Director:** el solape de cajas del contrato v1 (ningún orden de regiones sirve; tiene que cambiar la app) y las entradas de `regiones.json`.
- [ ] **Director:** si por encima de 800 m, en Castilla-La Mancha, la app enseña el 13,7 % o ninguna cifra.
- [ ] Captura SIAR en el servidor: prueba con `--no-push` y cron de las 03:05 UTC.
- [ ] Variable `MURCIA_CLM_ACTIVA` = `si`, un domingo por la noche.
- [ ] Tras la primera ejecución: registro, página, tiempo de la descarga y gasto real.

## Datos v1

- [x] **Previsión de los días posteriores al domingo** (Josep, 2027-01-01): `dias_despues` y `et0_despues`. Sale de la descarga que ya se hace, sin llamadas nuevas. La usa Mi riego en «Los próximos 7 días».
- [x] **Origen de la ET0 de cada día** (Josep, 2027-01-01): `et0_pasada_origen` y `semana_hoy_origen`. Sale del registro, sin llamadas nuevas.
- [x] **Error del modelo solo** (Josep, 2027-01-02): `et0_solo_modelo` en `errores[]`, del 05.1 (Baleares) y del 06.1 (Andalucía y Extremadura). Para los días sin estaciones.
- [ ] Lo mismo en Murcia (8,6 %) y Castilla-La Mancha (9,7 %), del 07 (M\* del 06.1), cuando estén sus regiones en `regiones.json`.

## Lluvia

- [ ] **Lluvia SIAR + AEMET en Andalucía y Extremadura** (05.3, 2027-01-01): hecho en un PR que **revisa y fusiona el director**. Después de fusionar:
  - [ ] publicar (`solo_desplegar`) y comprobar la página en ES y CA y `data/v1/`;
  - [ ] a la mañana siguiente, comprobar que `data/raw/siar_peninsula/capturas/` trae J01 y las otras 14;
  - [ ] cuando vuelva AEMET, comprobar los 9 grupos en `datos/aemet_peninsula/manifest.csv`.
- [ ] **AEMET no responde desde el 31-12** (`TimeoutError` en todos los grupos; última descarga buena, 30-12 12:48 UTC). Se reintenta en cada ejecución. Mientras, SIAR solo.
- [x] **Lluvia SIAR + AEMET** (R4 del 05.2; Josep, 28-12): `lluvia.py`, textos de la web en ES y CA y boletín. Reproduce R4 (3,62 mm). Fusionado el 28-12 con el visto bueno de Josep (PR #288).
- [x] Primera ejecución comprobada el 28-12, también en la página en ES y CA: AEMET + SIAR del 21 al 24-12; SIAR solo, 25 y 26; Open-Meteo, 27. En Menorca, Open-Meteo del 25 al 27. Sin claves ni correos en el registro de la ejecución.
- [ ] El jueves siguiente a un lunes, comprobar que la semana pasada deja de ser provisional.
- [ ] El boletín se manda solo en castellano; la nota de la lluvia, también. Decidir si se hace una versión en catalán.

## Servidor (Josep)

- [ ] **Cuando O1 cumpla sus 28 días válidos (31-12 a partir de las 12:00, como pronto; el 28-12 llevaba 24 y SIAR estaba caído):** cambiar el cron horario de O1 por el diario de las 08:41 UTC (09:41 en Madrid). Los comandos están en `servidor/README.md`, en la sección «Verdad del marcador cuando acabe O1».
  - El cron del servidor va en UTC (visto el 22-12); los comandos ya lo tienen en cuenta.
  - Al día siguiente, comprobar que hay captura del día en `data/raw/siar_latencia/capturas/` y que el marcador la lee.
- [x] **Capturas SIAR de la península incompletas del 15 al 21-12** (lo detectó el chat de revisión de capturas). Causa probable: más de 100 registros por minuto, porque SIAR devuelve todas las estaciones de la provincia y su contador por minuto está congelado desde el 14-12. Corregido el 21-12 (PR #275): una consulta por minuto, tramos de 70 registros como máximo, código HTTP en `consultas.csv`, repesca de huecos y barrido repartido entre los siete días. Comprobado el 22-12: 31 de 31 consultas con HTTP 200 en 30 minutos; repescados el 14, el 17 y el 18-12.
- [ ] Desde el 15-12 SIAR no da datos de 12 estaciones de BA (BA08, BA101–106, BA203–206 y BA210) ni de 4 de CC (CC101, CC103–105), aunque la consulta de la provincia salga bien. Ver si vuelven.
- [ ] Península: el 28-12 no hubo captura (SIAR caído) y el 27-12 falló el repaso semanal de H y MA (403, máximo por minuto). La consulta diaria cubre 3 días, así que el 27 debería entrar la noche del 28 al 29. Comprobarlo.
- [x] Cron SIAR de la península a las 02:05, con `flock` (2026-12-12, PR #217).

## Boletín

- [x] **Abrir el boletín al público** (visto bueno de Josep, 20-12; alta abierta el 2026-12-21, con el borrado de bajas ya activo).
- [x] Primer boletín real enviado el 2026-12-21 a las 23:12 (semana del 21-12): 1 contacto, 0 bajas borradas. Salió a mano con el modo `enviar` de `boletin.yml`; los lunes siguientes sale solo.
- [x] El boletín del lunes 28-12 salió solo a las 15:13 de Madrid (campaña 7, 1 contacto). Llega tarde porque GitHub retrasa la ejecución programada.
- [ ] Decidir si el servidor de Josep lanza la ejecución del lunes para que el boletín salga por la mañana.
- [ ] El 28-12 el boletín salió sin la lluvia de SIAR del domingo 27: SIAR volvió a las 14:41, tras 18 horas caído.
- [ ] Mejoras posibles, por decidir:
  - aviso de lluvia prevista;
  - riego deficitario controlado;
  - totales de la temporada.

## Textos y marcador

- [x] Suelo en catalán: «Franc argil·lollimós» (director 17-12). El catàleg de sòls del ICGC escribe la textura «francoargil·lollimosa» (2026-12-17).
- [x] **21-12:** primera semana completa (14–20 dic) revisada; resumen enviado al director a través de Josep. Todos los métodos se quedan cortos: la ET0 real (8,6 mm de media) superó mucho a la media histórica. Error de la estimación sin la estación: 17,2 %. Viernes 20,5 %, lunes 24,3 % y miércoles 27,6 % (8 estaciones; IB08 sin verdad completa).
- [x] Ver por qué IB08 no tiene los 7 días de verdad SIAR (director, 21-12): SIAR devuelve vacíos sus registros desde el 10-12, salvo el 12-12, también en la descarga de SIAR Sync de Capitulo-1. No es un fallo de la web.
- [x] Propuestas del 06_catalan en ES y CA (2026-12-16, PR #229):
  - cifras de error exactas;
  - necesidad neta frente a agua a aplicar;
  - alta del boletín;
  - leyenda;
  - topónimos y mapa;
  - marcador de la previsión con un AHC que no ve la estación evaluada.

## Auditoría 10 (ChatGPT, revisada por el director; `Capitulo-1/cierre_chatgpt/resultados/10_web.md`)

Hecho el 2026-12-17, por la prioridad que marcó el director:
- [x] (1) M3: en el marcador de la península, la previsión usa el AHC de las otras 125 estaciones (`modelo_peninsula/ahc_sin_estacion.py`; con las 126 reproduce el de la ficha). M1, en parte: un día es de previsión por su fecha, aunque falte el valor servido, y si falta el mes en la tabla la semana no se puntúa.
- [x] (2) C1 y C2: la lluvia SiAR o de Open-Meteo que falta ya no se cuenta como cero. Sale «falta el dato de N días», un aviso, y no se calcula el riego que depende de ella. En la semana en curso, la lluvia de un día ya pasado sin dato deja el riego sin resultado.
- [x] (3) R1: un total semanal exige exactamente 7 números (JS y Python). Una serie de 6, un texto o un Kc de otra longitud no dan total.
- [x] (4) P1 y P3: la política (versión 1.2) incluye los resultados semanales que se guardan en Brevo, el idioma y la superficie derivada del marco. Explica la baja: Brevo marca el contacto como dado de baja y conserva los datos hasta que se pide la supresión, que se hace en un mes como máximo.
- [x] (5) A1: etiquetas «Distancia entre plantas (m)», «Distancia entre filas (m)» y «Superficie (m²)». A2: pestañas con flechas, Inicio y Fin, `aria-controls` y `tabpanel`; Enter en las coordenadas. A3: sin desplazamiento horizontal a 320 px, en ES y CA y en las dos pestañas; las tablas anchas del marcador se desplazan en su propia región etiquetada.

Pendiente de decidir o de hacer (no prioritario según el director):
- [x] **Decisión (Josep, 20-12):** al darse de baja se borra el contacto de Brevo con sus parcelas y resultados. `boletin.py` lo hace al empezar cada envío y solo registra cuántos borra. Política versión 1.3 (2026-12-21).
- [ ] C3 (descripción del balance como orientación con arrastre simplificado), C4 (validar la eficiencia y el área), C5 (precisión del registro), C6 (fin de ciclo y cambio de fase), C7 (nombres de las ventanas).
- [ ] M1 (procedencia por estación y emisión en el marcador), M2 (hiperparámetros compartidos: decirlo), M4 (SiAR medio por método y gráfico con huecos), M5 (horizonte del 8,6 %).
- [ ] P2: en la política, una sección sobre la consulta del mapa (GitHub Pages, OpenStreetMap, unpkg). En parte: la versión 1.4 ya habla de OpenStreetMap, IGN y SIGPAC.
- [ ] A4 (contraste de los bordes y de los colores del mapa), A5 (tamaño de los iconos de las estaciones), A6 (trazos en el gráfico y `role=status` en el boletín).
- [ ] R2 (avisar si los datos son de una semana pasada: hecho en «Mis parcelas», falta en `detalle.html`), R3 (validar la descarga antes de darla por buena), R4 (validar los JSON en la web y la carrera al cambiar de zona), R5 (escritura atómica del registro), R6 (recálculo histórico solo con emisiones hasta la fecha).

## App de riego (`site/app/`; Josep, 28-12)

> **Estos pendientes se llevan desde el 28-12 en el repo [lependens/mi-riego](https://github.com/lependens/mi-riego), con su propio chat.** Aquí no se trabajan ni se actualizan. No borrarlos hasta que estén copiados allí.

Hecho en el PR de la app separada:
- [x] App separada de la página informativa, que vuelve a ser la portada.
- [x] Copa del árbol, con aviso si no se indica.
- [x] Apuntar el riego hecho y descontarlo de lo que falta.
- [x] Doce cultivos más (FAO-56), con fecha de siembra en los anuales. Sin estudiar en el proyecto.
- [x] Cuaderno: riegos, abonados y notas; descarga para Excel e impresión. No es el cuaderno oficial.
- [x] Copia de seguridad, instalable y apertura sin cobertura.
- [x] Eficiencia del riego editable.

Pendiente, por prioridad:
- [ ] Probar en un iPhone y un Android reales: instalar, sin cobertura, descargas y mapa.
- [ ] Revisión de un agrónomo antes del piloto: copa, cultivos nuevos, marcos de partida.
- [x] Lluvia de Andalucía y Extremadura: resuelto por el 05.3 (ver «Lluvia»).
- [ ] Margen de la recomendación («entre 4 y 6 h»): necesita un estudio que junte ET0, lluvia y Kc.
- [ ] Sesión para ver las parcelas en varios dispositivos: decidir el servicio y ampliar la política de privacidad.
- [ ] Agua regenerada y sales (fracción de lavado), con un agrónomo.
- [ ] Contador o prueba de caudal de los goteros.
- [ ] Usar la superficie de SIGPAC para dar los m³ de toda la parcela.
- [ ] Fitosanitarios y SIEX: no empezar sin confirmar los requisitos con un técnico.
- [ ] Más regiones: Castilla-La Mancha y Murcia son las primeras candidatas (07 y 07.1). Galicia necesita modelo propio. Ninguna se sirve sin comprobarla con sus estaciones.

Revisión del PR #300 (28-12). Decisiones de cálculo que quedan para el director o el agrónomo:
- [ ] **Raíces de los cultivos recién sembrados.** La reserva de lluvia usa la raíz adulta desde el primer día. Después de una lluvia fuerte puede decir «no hace falta regar» a una plántula. Lechuga: 11,7 mm de reserva; con 15 cm de raíz serían 5,9. Maíz: 71,5 frente a 10,7. Propuesta: que la raíz crezca de 0,15 m a la adulta durante las fases inicial y de desarrollo.
- [ ] **Raíces de los árboles jóvenes** que no son cítricos: siguen con la de adulto.
- [ ] **Kc inicial con goteo** en hortalizas: el de la tabla 12 supone todo el suelo mojado; con goteo se moja una parte y puede pedir agua de más.
- [ ] **Viña joven:** no se ajusta por copa ni se avisa.
- [ ] **Riego de la semana pasada:** si no se cubrió lo que tocaba, el déficit no pasa a esta semana.
