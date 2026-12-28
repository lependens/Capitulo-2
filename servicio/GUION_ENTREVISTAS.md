# Guion de entrevistas con usuarios (borrador del 2026-12-17)

**Objetivo:** entender **cómo deciden hoy cuánto regar** y **qué les haría cambiar una decisión**, antes de construir nada más. **No es para vender:** escuchar, no presentar el proyecto hasta el final.

## A quién (8–10 personas en total)
| Perfil | Cuántos | Dónde buscar (ideas) |
|---|---|---|
| Técnico de cooperativa o de una ATRIA / asesor agrícola | 2–3 | cooperativas agrarias de Mallorca; organizaciones agrarias |
| Gestor de una comunidad de regantes (mejor una de agua regenerada) | 2 | Porreres, Formentera u otras de Baleares; una de la península |
| Regante individual (pozo propio y agua regenerada) | 2 | a través de los técnicos |
| Empresa de sondas, programadores o apps de riego | 1–2 | empresas con presencia en España (ver informe 05) |
| Greenkeeper de un campo de golf | 1 | campos de Mallorca; asociación de greenkeepers |
| Administración (SiAR, servicio agrario de Baleares o IFAPA) | 1 | contacto institucional, mejor tras publicar |

## Antes de empezar
- 30–45 minutos, en persona o por teléfono.
- Pedir permiso para tomar notas. **No grabar** salvo que lo acepten expresamente.
- **Anonimizar:** en el repo solo perfil, isla o región y fecha. Nunca nombres, teléfonos, correos ni la ubicación exacta de fincas.
- Decir que es un proyecto de investigación sin ánimo comercial.

## Preguntas comunes (todos)
1. Cuéntame cómo decides, en una semana normal de verano, **cuánto y cuándo regar**.
2. ¿Qué cifra o qué información usas? ¿De dónde la sacas (SiAR, una app, una sonda, la experiencia, el técnico, la comunidad)?
3. ¿Cada cuánto cambias la programación? ¿Por qué la cambias?
4. ¿Cuánto te fías de esa información? ¿Alguna vez te ha fallado? ¿Qué pasó?
5. ¿Qué es lo más difícil: saber cuánto regar, cuándo hay agua o turno, la lluvia, el coste de la luz, la salinidad…?
6. Si alguien te dijera «la semana que viene tu cultivo necesitará X mm, ± Y», ¿qué harías con ese dato? ¿Cambiaría algo?
7. ¿Por dónde prefieres recibir información: web, app, correo, WhatsApp, el técnico, la comunidad?
8. ¿Has pagado alguna vez por un servicio o un aparato para regar mejor? ¿Cuánto? ¿Mereció la pena?
9. ¿Se te ha pasado alguna ayuda agraria en los últimos dos años? ¿Cuál, y por qué?
10. ¿Quién te avisa hoy de las ayudas (cooperativa, gestoría, organización agraria, una app, nadie)?

Las preguntas 9 y 10 son para agricultores, técnicos, cooperativas y comunidades. A técnicos y cooperativas, preguntarles por sus socios.

## Preguntas por perfil
**Técnico o asesor:** cuántas fincas llevas; cómo haces las recomendaciones; qué datos te faltan; qué fincas te dan más problemas (¿lejos de una estación?); usas la previsión de SiAR.

**Comunidad de regantes:** cómo prevés la demanda de la semana; turnos y entregas; qué pasa cuando falta agua; telemetría y contadores (¿PERTE?); conductividad del agua regenerada y cómo la gestionáis; el coste eléctrico del bombeo.

**Regante:** pozo o agua regenerada; sistema de riego; superficie y cultivos (en general); si ha tenido problemas de sal; si usa la previsión del tiempo para regar.

**Empresa de sondas o apps:** **de dónde sacáis la ET0** (estación, API, Open-Meteo u otra); si la corregís; cómo sabéis su error; si os interesaría una ET0 corregida con su error medido, y en qué formato (API, fichero).

**Greenkeeper:** estación propia o no; cómo calcula la reposición; agua regenerada y lavado de sales; problemas en verano.

**Administración:** qué piden los regantes; si una capa de «ET0 sin estación con su error» o un aviso sobre la ET0 de rejilla sin corregir les sería útil; cómo se podría colaborar.

## Al final (2 minutos)
- Enseñar la web y preguntar: ¿qué te sobra?, ¿qué te falta?, ¿lo usarías?
- ¿A quién más debería preguntar?
- ¿Te puedo volver a llamar si hacemos una prueba la próxima campaña?

## Después de cada entrevista
Nota en `entrevistas/AAAA-MM-DD_perfil_region.md` con: perfil; cómo decide hoy; qué información usa y su origen; problemas; qué le haría cambiar una decisión; canal preferido; disposición a pagar (sí, no, quién); ayudas que se le pasaron y quién le avisa; frases literales útiles (sin datos personales). Al llegar a 6–8, el chat director hace un resumen y se decide la fase 2 (piloto).
