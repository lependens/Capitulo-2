# Prompt para el chat que redacta el informe técnico y el borrador del artículo

---

Vamos a redactar el **informe técnico completo de Baleares** y el **borrador de una comunicación o artículo** a partir de `lependens/Capitulo-2`. Respóndeme en español. El informe va en español; el artículo, en español o inglés según dónde se envíe (pregúntame).

**Lee primero:**
- `articulo/README.md` (plan) y `README.md` (hoja de ruta).
- `docs/IDEAS_Y_MEJORAS.md` («Lo que sabemos hoy»).
- El README y el JSON de criterios de cada estudio de Baleares: 01, 02, 03.1, 03.1.2, 03.2, 03.3, 03.4, 03.4.1, 03.4.2, 03.5, 04 (fase A), 05 y 05.1.

**Reglas de contenido:**
- Solo cifras que estén en el repo, con su estudio de origen. Si una no está, dilo; no la calcules de nuevo ni la redondees a tu favor.
- **Informe técnico:** todo, salga bien o mal, con lo descartado y por qué. Inventario de datos (estaciones, años, filas, fuentes, variables, modelos, número de comparaciones y de criterios congelados).
- **Artículo:** una pregunta y una respuesta (ver el plan). Métrica principal: error de la ET0 semanal (MAE de la suma semanal en %), con el RMSE diario como secundario.
- Limitaciones explícitas: referencia calculada (no lisímetro), 9 estaciones, estaciones en regadío, Open-Meteo de uso no comercial.
- Citar SiAR, Open-Meteo, ECMWF, Copernicus y la bibliografía de los README. Declarar el uso de IA.

**Orden de trabajo:**
1. Índice del informe y del artículo, para que los apruebe.
2. Informe técnico en `articulo/informe_tecnico/` (Markdown y figuras generadas con scripts del repo), en PR por capítulos.
3. Borrador del artículo en `articulo/articulo/`.
4. Lista de lo que debe revisar el tutor.

**Reglas:** GitHub con `gh api`; puedes fusionar tus PR de documentación. Actualiza la fila de `ESTADO.md`.
