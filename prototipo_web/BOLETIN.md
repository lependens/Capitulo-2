# Boletín de los lunes (fase 2 del prototipo web): plan

Estado: **EN CONSTRUCCIÓN** (2026-12-08). Sección [«Fase 2: cómo está hecho»](#fase-2-cómo-está-hecho). Prompt al final.

## Qué recibe el suscriptor

Cada lunes por la mañana, un correo corto **para cada una de sus parcelas** (hasta 3), con:
- la ET0 y la lluvia de la semana pasada y lo que se regó «de más» si se usaba Open-Meteo sin corregir;
- la ET0 prevista de esta semana y **cuánto regar** según su cultivo, fase y sistema de riego, en mm y en litros por árbol o por m²;
- el error de cada cifra y un enlace a la web para verlo en el mapa;
- **baja con un clic** en todos los correos.

## Cómo funciona (sin servidor y sin guardar datos en el repo)

1. **Alta:** formulario de Brevo incrustado en la web: correo, parcela (clic en el mapa; se guarda redondeada al punto de la rejilla de 5 km, no la ubicación exacta), cultivo, fase y sistema de riego. **Doble opt-in:** Brevo manda un correo de confirmación y no se envía nada hasta confirmar.
2. **Dónde viven los datos:** en Brevo, como atributos del contacto. Ni en GitHub ni en el servidor de casa.
3. **Envío:** el workflow del lunes, después del cálculo semanal, pide a la API de Brevo los contactos confirmados, monta el correo de cada uno con los datos de su punto y lo envía con la API (correo transaccional).
4. **Clave:** la API key de Brevo, como secreto de GitHub (`BREVO_API_KEY`).

## Por qué Brevo (comprobado el 2026-12-08)

- **Plan gratuito:** 300 correos al día, sin tarjeta y sin límite de tiempo. Con un correo por parcela, unas 300 parcelas cada lunes.
- **Funciones:** API REST para enviar y gestionar contactos, atributos personalizados y doble opt-in.
- **Límites:** los correos gratuitos llevan el pie «Sent with Brevo». Más de 300 al día requiere el plan de pago (desde ~9 $/mes).
- **Alternativas:** MailerLite, Buttondown y similares. Brevo encaja por la API y el límite diario, que basta para empezar.

## Obligaciones (RGPD; no es asesoramiento jurídico)

- **Política de privacidad** en la web: quién es el responsable (Josep), qué se guarda (correo, punto de rejilla, cultivo), para qué (el boletín), dónde (Brevo), cuánto tiempo (hasta la baja) y cómo darse de baja o borrar los datos.
- **Consentimiento explícito** en el formulario, más el doble opt-in.
- **Datos mínimos:** sin nombre ni teléfono; la parcela, redondeada.
- **Sin publicidad** ni cesión a terceros.

## Pasos para Josep

1. Crear una cuenta gratuita en Brevo y verificar un remitente: un correo tuyo, o mejor uno dedicado al proyecto.
2. Crear la API key y guardarla como secreto `BREVO_API_KEY` en Capitulo-2.
3. Revisar y aprobar la política de privacidad que prepare el chat.

## Fase 2: cómo está hecho

**Decisión (Josep, 2026-12-08): campaña de Brevo, no correo transaccional.** Los transaccionales no llevan baja con un clic y la web no tiene servidor que la procese. Por eso cada lunes `boletin.py` escribe las cifras de la semana en atributos del contacto (`B1_…`–`B3_…`) y envía **una campaña a la lista con un correo por suscriptor y sus hasta 3 parcelas**. La campaña lleva la baja de Brevo con un clic (`{{ unsubscribe }}`) y el pie «Sent with Brevo».

| Pieza | Fichero | Notas |
|---|---|---|
| Cálculo | [`boletin_calc.js`](boletin_calc.js) | El mismo balance de la página (`site/balance.js`), sin duplicarlo. Suelo franco-arenoso |
| Montaje y envío | [`boletin.py`](boletin.py) | `preparar` (lista y atributos), `prueba` (solo a `BOLETIN_CORREO_PRUEBA`; la campaña se borra después), `enviar` (solo lunes con el cálculo del lunes, una vez por semana: `datos/boletin_envios.json` guarda fecha, id de campaña y recuentos, sin correos) |
| Nada a medias | `boletin.py` | Calcula todo primero; si falla la escritura de atributos, no crea la campaña. Los errores de la API no muestran el cuerpo ni la ruta del contacto |
| Workflows | `boletin.yml` (a mano: `preparar`, `prueba`) y paso nuevo en `prototipo-web` | El envío real solo corre si la variable del repo `BOLETIN_ACTIVO` vale `si`; con `continue-on-error`, un fallo no tumba los datos del día |
| Alta | [`site/boletin_alta.js`](site/boletin_alta.js) + [`site/boletin_config.js`](site/boletin_config.js) | Añade hasta 3 parcelas desde la ficha (punto de rejilla, nunca la estación ni la ubicación exacta), correo, casilla de consentimiento, y envía el formulario **directamente a Brevo**. Oculto mientras `BOLETIN_FORM_ACCION` esté vacío |
| Privacidad | `site/privacidad.html` | Borrador es/ca; se publica cuando Josep lo apruebe |
| Tests | `tests/test_boletin.py` | Caso a mano, fuera de dominio/fuera de ciclo, envío simulado, fallo sin envío, prueba solo a un correo y ningún «@» en salidas ni estado |

### Qué tiene que hacer Josep en Brevo (una vez)

1. **Actions → boletin → Run workflow → `preparar`.** Crea la lista «Boletin ET0 Baleares» y los atributos (`P1_PUNTO`, `P1_CULTIVO`, `P1_FASE`, `P1_RIEGO`, `P1_AREA`, igual con P2 y P3, y los `B…` de la semana).
2. **Contactos → Formularios → Crear formulario de suscripción**, con estos ajustes:
   - Lista: «Boletin ET0 Baleares».
   - Campos: `EMAIL` y, como **campos ocultos**, los 15 `P1_…`–`P3_…` (atributo con el mismo nombre, sin valor por defecto). La página los rellena antes de enviar.
   - Bloque **RGPD / casilla de consentimiento** obligatorio, que enlace a `https://lependens.github.io/Capitulo-2/privacidad.html`.
   - **Confirmación: doble opt-in**, con la plantilla de confirmación de Brevo y página de gracias por defecto.
3. Guardar, ir a **Compartir → Insertar (HTML)** y pegarme la URL del `action="https://…sibforms.com/serve/…"` del formulario. Yo la pongo en `boletin_config.js` y la sección aparece en la web.
3b. **Hecho (2026-12-10):** formulario «Alta boletin ET0» creado (campos `EMAIL`, `PARCELAS`, `OPT_IN`; lista «Boletin ET0 Baleares»; doble opt-in; tras confirmar redirige a la web con `?suscrito=1`). La URL está en `boletin_config.js` con `BOLETIN_SOLO_PRUEBA = true`: la sección solo aparece abriendo la web con **`?boletin=prueba`**. Para abrirla a todos, poner `false`.
4. Darte de alta tú con el formulario (https://lependens.github.io/Capitulo-2/?boletin=prueba) y confirmar. Guardar tu correo como secreto `BOLETIN_CORREO_PRUEBA` y lanzar **boletin → `prueba`**.
5. Cuando el correo de prueba esté bien: variable del repo `BOLETIN_ACTIVO` = `si` (Settings → Secrets and variables → Actions → Variables). Desde el lunes siguiente, envío real.

---

## Prompt para el chat del prototipo (fase 2)

Vamos con la **fase 2 del prototipo web: boletín de los lunes** (`prototipo_web/BOLETIN.md` es la especificación). Respóndeme en español.
1. **Política de privacidad** (`prototipo_web/site/privacidad.html`), en castellano y catalán, con lo que dice el plan. Pásamela antes de publicar.
2. **Formulario de alta de Brevo** en la web, con doble opt-in y casilla de consentimiento, y los atributos: punto de rejilla, cultivo, fase y sistema de riego (hasta 3 parcelas).
3. **`prototipo_web/boletin.py`:** lee los contactos confirmados de la API de Brevo, monta el correo de cada uno con los datos de su punto (HTML simple y texto) y lo envía. Tiene que tener un modo de prueba que solo me lo envíe a mí.
4. **Paso nuevo en el workflow del lunes,** después del cálculo, con `BREVO_API_KEY`. Si algo falla, no se envía nada a medias.
5. **Tests** (montaje del correo con un caso a mano). Primer envío real solo a mí; después, abierto.

Nunca guardes correos ni datos de contactos en el repo ni en los registros de Actions.
