# Boletín de los lunes (fase 2 del prototipo web): plan

Estado: **PLAN** (2026-12-08). Se construye cuando Josep lo apruebe. Prompt al final.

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

---

## Prompt para el chat del prototipo (fase 2)

Vamos con la **fase 2 del prototipo web: boletín de los lunes** (`prototipo_web/BOLETIN.md` es la especificación). Respóndeme en español.
1. **Política de privacidad** (`prototipo_web/site/privacidad.html`), en castellano y catalán, con lo que dice el plan. Pásamela antes de publicar.
2. **Formulario de alta de Brevo** en la web, con doble opt-in y casilla de consentimiento, y los atributos: punto de rejilla, cultivo, fase y sistema de riego (hasta 3 parcelas).
3. **`prototipo_web/boletin.py`:** lee los contactos confirmados de la API de Brevo, monta el correo de cada uno con los datos de su punto (HTML simple y texto) y lo envía. Tiene que tener un modo de prueba que solo me lo envíe a mí.
4. **Paso nuevo en el workflow del lunes,** después del cálculo, con `BREVO_API_KEY`. Si algo falla, no se envía nada a medias.
5. **Tests** (montaje del correo con un caso a mano). Primer envío real solo a mí; después, abierto.

Nunca guardes correos ni datos de contactos en el repo ni en los registros de Actions.
