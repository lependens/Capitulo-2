# Pendientes del prototipo web

Registro de lo que queda por hacer en el prototipo «Cuánto regar esta semana». Cuando algo se haga, se marca con [x], la fecha y el PR, sin borrarlo.

Última revisión: 2026-12-17 (tarde).

## Península (Andalucía y Extremadura)

- [x] **Cálculo diario de la península** (2026-12-17): `semanal_peninsula.py`. M\* (confirmado a ciegas por el 07), IDW sin J01, media, previsión × AHC, 10 modelos por grupos y la IDW sin la estación en el marcador. Probado con datos simulados.
- [x] **Registro y marcador de la península**, con la sección experimental (2026-12-17).
- [x] **Página de la península**: selector de zona, textos del director y notas de 800 m (2026-12-17).
- [ ] **Activar la descarga diaria de Open-Meteo de la península**: Josep crea la variable `PENINSULA_ACTIVA = si`. Cupo confirmado (17-12):
  - El chat del 06.4 tiene un tope de 7.000 por día UTC y 3.000 por hora (PR #255). Le quedan unas 79.000 llamadas; acaba hacia el 29-12.
  - Prototipo: 1.454 de la península y unas 210 de Baleares. En total, 8.664 al día como máximo, por debajo de 9.000.
  - En el peor caso por hora: 3.000 + 1.454 = 4.454.
  - Los días del 1 al 3-12 que pasaron de 10.000 no son del 06.4: su descarga empezó el 16-12.
- [ ] Al día siguiente de activarla, comprobar el registro de la península, la página y el gasto real en el manifiesto del artefacto.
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
