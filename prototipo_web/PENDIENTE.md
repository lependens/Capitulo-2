# Pendientes del prototipo web

Registro de lo que queda por hacer en el prototipo «Cuánto regar esta semana». Cuando algo se haga, se marca con [x], la fecha y el PR, sin borrarlo.

Última revisión: 2026-12-17 (tarde).

## Península (Andalucía y Extremadura)

- [x] **Cálculo diario de la península** (2026-12-17): `semanal_peninsula.py`. M\* (confirmado a ciegas por el 07), IDW sin J01, media, previsión × AHC, 10 modelos por grupos y la IDW sin la estación en el marcador. Probado con datos simulados.
- [x] **Registro y marcador de la península**, con la sección experimental (2026-12-17).
- [x] **Página de la península**: selector de zona, textos del director y notas de 800 m (2026-12-17).
- [ ] **Activar la descarga diaria de Open-Meteo de la península** (crear la variable `PENINSULA_ACTIVA = si`). El director ya aceptó 1.454 + ~210 al día (17-12). Falta:
  - que el chat del 06.4 diga cuánto le queda de su descarga y a qué ritmo diario;
  - comprobar en los manifiestos que, con todo sumado, ningún día supera 9.000. El 16-12 llegó a ~18.570 por el solape del 07 con el 06.4.
  - Si va justo: ya es una descarga al día; se puede aplazar la activación hasta que acabe el 06.4.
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

- [x] Suelo en catalán: «Franc argil·lollimós» (director 17-12). El catàleg de sòls del ICGC escribe la textura «francoargil·lollimosa» (2026-12-17).
- [ ] **21-12:** revisar la primera semana completa con las tres versiones (14–20 dic) en «¿Cómo acertamos?» y mandar un resumen al director.
- [x] Propuestas del 06_catalan en ES y CA (2026-12-16, PR #229):
  - cifras de error exactas;
  - necesidad neta frente a agua a aplicar;
  - alta del boletín;
  - leyenda;
  - topónimos y mapa;
  - marcador de la previsión con un AHC que no ve la estación evaluada.
