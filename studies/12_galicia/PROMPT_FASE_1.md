# Prompt de la fase 1 del estudio 12

Pega esto en el chat de Galicia **cuando el PR de los criterios esté fusionado**:

---

Haz la **fase 1 del estudio 12** en `lependens/Capitulo-2`. Capitulo-1, solo lectura. Responde y escribe en español, corto y sencillo.

**Lee primero:** `studies/12_galicia/FASE_1.md` y `config/thresholds_v12_1.json` con su adenda `config/thresholds_v12_1_1.json` (congelados: son la especificación; no los cambies), `studies/12_galicia/INVENTARIO.md` y `studies/07_validacion_externa/referencia.py`.

**Regla de oro:** solo se guardan y se miran valores de las siete estaciones de la lista. Ninguna de las 79. Si una respuesta trae otras, descártalas en memoria y no guardes la respuesta. Que el código lo compruebe antes de pedir, con un test.

1. **Código antes que datos.** Escribe la descarga y el cálculo completo, pruébalos con datos inventados y fusiónalos en `main`. Lo que el JSON no fije, déjalo escrito en el código antes de ver valores.
2. **Descarga** en GitHub Actions, con el cliente de `recoger.py`: una petición cada vez, 5 segundos de pausa, parada a los 5 fallos o a la primera respuesta 401, 403 o 429. Prueba primero si admite pedir una estación y un mes entero. Si solo admite un día por petición, di cuántas harían falta y espera el visto bueno del director. Ninguna fila vale si su fecha no es la pedida.
3. **Control C1** con 19061 a 19064. Si no se cumple, para y avisa: no abras las otras tres.
4. **Referencia** de parejas SIAR vecinas. Después, abre 10171, 10146 y 10505.
5. **Veredicto** con la regla literal. Segunda cuenta independiente del sesgo y el error de Monforte. Di qué variable pesa más, y si cambia por año o en verano.
6. **Cierre:** resultado en `FASE_1.md`, manifiesto con SHA256 y licencia (CC BY-SA 4.0 para lo derivado de MeteoGalicia), fila 1i de `ESTADO.md` y aviso corto para el director. Los criterios de la fase 2 los escribe el director.

**Reglas:** tests en verde (`PYTHONPATH=src python3 -m unittest discover -s tests`). GitHub con `gh api` (GraphQL da 403). Puedes fusionar tus PR de código, datos e informe. Nada de Open-Meteo, del servidor ni de la web. Separa lo comprobado de lo supuesto.
