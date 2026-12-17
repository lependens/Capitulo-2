# Pendientes del prototipo web

Registro de lo que queda por hacer en el prototipo «Cuánto regar esta semana». Cuando algo se haga, se marca con [x], la fecha y el PR, sin borrarlo.

Última revisión: 2026-12-17.

## Península (Andalucía y Extremadura)

- [ ] **Cálculo diario de la península.** Hay que escribirlo y probarlo con datos simulados:
  - descarga de Open-Meteo de los 1.328 puntos de la rejilla y las 126 estaciones;
  - M\* en la rejilla y los 10 modelos sin su grupo en las estaciones;
  - IDW con las capturas SIAR de la península, sin J01 y, en el marcador, sin la estación evaluada;
  - media 0,5 × M\* + 0,5 × IDW;
  - previsión de Open-Meteo × el AHC de la península, con la etiqueta «experimental, sin error conocido».
- [ ] **Registro y marcador de la península.** Sección «Península (experimental)» en «¿Cómo acertamos?».
- [ ] **Página de la península.** Etiqueta «experimental» en toda la península hasta que el estudio 07 confirme M\* a ciegas. Por encima de 800 m y en los puntos `alto_cerca`, la nota «comprobado con solo 7 estaciones».
- [ ] **Activar la descarga diaria de Open-Meteo de la península.** Solo cuando:
  - el código anterior esté probado;
  - el chat del 06.4 confirme su reparto del cupo, que deja unas 1.500 llamadas al día para el prototipo.
  - Antes de activarla, decir al director que la cuenta actual es de unas 1.450 llamadas al día en la península y unas 1.660 con Baleares. Cabe, pero con poco margen.
- [ ] Al terminar lo anterior, actualizar el README, `ESTADO.md` e `IDEAS.md`.

## Servidor (Josep)

- [ ] **Hacia el 29-12, cuando O1 cumpla sus 28 días:** cambiar el cron horario de O1 por el diario de las 09:41. Los comandos están en `servidor/README.md`, en la sección «Verdad del marcador cuando acabe O1».
  - Antes, comprobar que el reloj del servidor está en hora de Madrid.
  - Al día siguiente, comprobar que hay captura del día en `data/raw/siar_latencia/capturas/` y que el marcador la lee.
- [x] Cron SIAR de la península a las 02:05, con `flock` (2026-12-12, PR #217).

## Boletín

- [ ] **Abrir el boletín al público.** Los textos del 06_catalan ya están aplicados (2026-12-16, PR #229). Falta que Josep dé el visto bueno final.
- [ ] Mejoras posibles, por decidir:
  - aviso de lluvia prevista;
  - riego deficitario controlado;
  - totales de la temporada.

## Textos y marcador

- [ ] Que el director confirme la forma catalana «Franc argilós llimós» (USDA *silty clay loam*) o proponga la del TERMCAT.
- [ ] Revisar la primera semana completa con las tres versiones (14–20 dic) en «¿Cómo acertamos?».
- [x] Propuestas del 06_catalan en ES y CA (2026-12-16, PR #229):
  - cifras de error exactas;
  - necesidad neta frente a agua a aplicar;
  - alta del boletín;
  - leyenda;
  - topónimos y mapa;
  - marcador de la previsión con un AHC que no ve la estación evaluada.
