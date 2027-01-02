/* Prototipo web: pagina informativa con todos los datos (index.html); la app de riego es app/. Sin cookies, sin almacenamiento y sin enviar datos: todo se calcula aqui. */
(function () {
  "use strict";

  // Regiones: Baleares (rejilla 0,05°) y peninsula (Andalucia y Extremadura, rejilla 0,1°, experimental)
  var REGIONES = {
    baleares: { bbox: { oeste: 1.1, sur: 38.6, este: 4.4, norte: 40.15 }, maxKm: 4.5, centro: [39.5, 2.9], zoom: 8, dir: "data/", dom: [4, 120] },
    peninsula: { bbox: { oeste: -7.7, sur: 35.8, este: -1.4, norte: 40.6 }, maxKm: 8.0, centro: [38.3, -5.0], zoom: 7, dir: "data/peninsula/", dom: [1, 1201] },
    // Preparadas y sin activar: la pagina las ensena cuando data/zonas.json dice que tienen datos (semanal_zonas.py)
    murcia: { bbox: { oeste: -2.4, sur: 37.3, este: -0.6, norte: 38.8 }, maxKm: 8.0, centro: [38.0, -1.5], zoom: 9, dir: "data/murcia/", dom: [6, 693],
      zona: { n: 29, e: "8,2", est: "07", es: ["Murcia", "de Murcia"], ca: ["Regió de Múrcia", "de la Regió de Múrcia"] } },
    castilla_la_mancha: { bbox: { oeste: -5.5, sur: 37.9, este: -0.8, norte: 41.4 }, maxKm: 8.0, centro: [39.6, -3.0], zoom: 7, dir: "data/castilla_la_mancha/", dom: [365, 1109],
      zona: { n: 39, e: "9,0", e8: "13,7", n8: 5, est: "07", es: ["Castilla-La Mancha", "de Castilla-La Mancha"], ca: ["Castella-la Manxa", "de Castella-la Manxa"] } },
    // Apagadas (2027-01-02). C. Valenciana: error del estudio 10. Aragon: sin medir (11); sm = textos _sm, sin ninguna cifra ni media
    comunitat_valenciana: { bbox: { oeste: -1.6, sur: 37.8, este: 0.6, norte: 40.8 }, maxKm: 8.0, centro: [39.4, -0.6], zoom: 8, dir: "data/comunitat_valenciana/", dom: [0, 746],
      zona: { n: 52, e: "8,3", est: "10", es: ["Comunitat Valenciana", "de la Comunitat Valenciana"], ca: ["Comunitat Valenciana", "de la Comunitat Valenciana"] } },
    aragon: { bbox: { oeste: -2.2, sur: 39.8, este: 0.8, norte: 43.0 }, maxKm: 8.0, centro: [41.4, -0.7], zoom: 7, dir: "data/aragon/", dom: [96, 989],
      zona: { sm: true, n: 47, es: ["Aragón", "de Aragón"], ca: ["Aragó", "d'Aragó"] } }
  };
  var zonasActivas = [];
  var region = "baleares";
  var KM_ESTACION = 1.0;       // a menos de esto, el punto es la estacion SIAR
  var ARBOLES = { almendro: 1, olivo: 1, vina: 1, citricos: 1 };
  var COLOR = { dentro: "#2e7d32", sobre_800: "#2e7d32", alto_cerca: "#2e7d32", fuera_alto: "#e0b000", fuera_bajo: "#ef6c00" };
  var CON_ERROR = { dentro: 1, sobre_800: 1, alto_cerca: 1 };   // con error publicado (en la peninsula, con nota)
  var COLOR_SIN_MEDIR = "#6b7785";   // zonas sin medir: un solo color, no hay puntos comprobados
  var METODOS = ["a_lunes", "b_miercoles", "c_viernes", "d_clima", "e_pasada", "f_estimada"];
  var COLOR_MET = { a_lunes: "#1f5f8b", b_miercoles: "#2e7d32", c_viernes: "#7b3fa0", d_clima: "#8a8a8a",
                    e_pasada: "#b85c00", f_estimada: "#1d2a24" };

  var T = {
    es: {
      // Zonas medidas (_zona): {z} nombre, {dz} «de ...», {e} error y {est} estudio (07 o 10), {n} estaciones del marcador
      region_murcia: "Murcia (experimental)", region_castilla_la_mancha: "Castilla-La Mancha (experimental)",
      banner_zona: "{z}: servicio experimental. El error de la estimación está medido (estudio {est}); el de la previsión y el de la lluvia, todavía no.",
      pen_no_disp_zona: "Los datos {dz} todavía no están disponibles. Vuelve en unos días.",
      mapa_label_zona: "Mapa {dz}", titulo_pestana_zona: "Cuánto regar esta semana · {z} (experimental)",
      ayuda_mapa_zona: "Elige un punto en el mapa o escribe sus coordenadas. Verde: entre {min} y {max} m de altitud, donde hemos comprobado el error. Amarillo: más alto. Naranja: por debajo de {min} m. En los puntos amarillos y naranjas no conocemos el error del modelo. Los triángulos son estaciones del SiAR.",
      no_disponible_zona: "Este punto queda fuera {dz}. Elige un punto dentro de la zona o cambia de zona.",
      h1_zona: "{z} (experimental): el error absoluto medio de la ET0 semanal es del {e} % (2020–2025, estudio {est}){alto}. La estimación es la media del modelo M*, hecho con datos de Andalucía y Extremadura, y la interpolación de las estaciones del SiAR. La lluvia y el coeficiente de cultivo (Kc) también influyen mucho en el cálculo del riego.",
      h1_alto: "; por encima de 800 m fue del {e8} %, con solo {n8} estaciones",
      h2_zona: "La previsión de la ET0 es experimental y todavía no tiene un error conocido. Partimos de los datos de Open-Meteo y les aplicamos un coeficiente de corrección mensual calculado en Andalucía y Extremadura. Cada día actualizamos el total semanal: para los días que ya han pasado, cambiamos la previsión por una estimación.",
      h5_zonas: "De momento, el servicio está disponible en las Illes Balears y, en pruebas, en Andalucía, Extremadura, Murcia y Castilla-La Mancha.",
      h5_zonas_cv: "De momento, el servicio está disponible en las Illes Balears y, en pruebas, en Andalucía, Extremadura, Murcia, Castilla-La Mancha y la Comunitat Valenciana.",
      error_semana_zona: "experimental · error absoluto medio semanal: {e} % (2020–2025, estudio {est})",
      error_semana_800_zona: "experimental · error absoluto medio semanal por encima de 800 m: {e8} %, con solo {n8} estaciones (2020–2025, estudio 07.1)",
      fuera_alto_zona: "Este punto está a {a} m, por encima de la estación más alta con la que comprobamos el error {dz} ({max} m). El resultado es orientativo: aquí no conocemos su error.",
      fuera_bajo_zona: "Este punto está a {a} m, por debajo del límite comprobado {dz} ({min} m). El resultado es orientativo: aquí no conocemos su error.",
      nota_800_zona: "Este punto está a {a} m. Por encima de 800 m, el error está comprobado con solo {n8} estaciones y es mayor.",
      m_aviso_zona: "{z}: seguimiento experimental y provisional, con pocas semanas.",
      m_verdad_zona: "Comparamos los resultados con la ET0 que publica el SiAR (EtPMon) para {n} estaciones {dz}. Para cada día usamos el último dato recogido. Solo contamos una semana si la estación tiene datos de los siete días.",
      m_loso_zona: "Desde el {d}, en la parte estimada excluimos los datos de la estación evaluada: el modelo no se ha entrenado con estaciones de esta zona y la interpolación usa solo las demás.",
      m_prev_sin_zona: "En los días de previsión, el coeficiente de corrección mensual sale de Andalucía y Extremadura: no incluye ninguna estación de esta zona.",
      aviso_lluvia_zona: "La lluvia es una estimación de Open-Meteo y no sabemos cuánto se equivoca. Si tienes un pluviómetro en la finca, toma sus lecturas como referencia.",
      // Aragon (_sm, sin medir): ninguna cifra de error
      region_comunitat_valenciana: "Comunitat Valenciana (experimental)", region_aragon: "Aragón (experimental)",
      banner_sm: "{z}: servicio experimental. Todavía no hemos medido el error de la estimación, de la previsión ni de la lluvia.",
      ayuda_mapa_sm: "Elige un punto en el mapa o escribe sus coordenadas. Todavía no hemos medido el error en ningún punto de esta zona. Los triángulos son estaciones del SiAR.",
      h1_sm: "{z} (experimental): todavía no hemos medido el error de la ET0 en esta zona. La estimación combina el modelo M*, hecho con datos de Andalucía y Extremadura, y la interpolación de las estaciones del SiAR. La lluvia y el coeficiente de cultivo (Kc) también influyen mucho en el cálculo del riego.",
      sin_error_sm: "error sin medir", error_semana_sm: "error sin medir", error_prev_sm: "previsión experimental, error sin medir",
      error_hoy_sm: "previsión experimental, error sin medir en los días que faltan",
      region_bal: "Illes Balears", region_pen: "Andalucía y Extremadura (experimental)", region_label: "Zona",
      banner: "",
      banner_pen: "Andalucía y Extremadura: servicio experimental. El error de la estimación está medido (estudio 06.1 y confirmación a ciegas en el 07); el de la previsión, solo en una primera prueba (estudio 06.4).",
      pen_no_disp: "Los datos de Andalucía y Extremadura todavía no están disponibles. Vuelve en unos días.",
      mapa_label_pen: "Mapa de Andalucía y Extremadura", titulo_pestana_pen: "Cuánto regar esta semana · Andalucía y Extremadura (experimental)",
      ayuda_mapa_pen: "Elige un punto en el mapa o escribe sus coordenadas. Verde: entre {min} y {max} m de altitud, o algo más alto pero a menos de 100 km de una estación. Amarillo: más alto y lejos de las estaciones. Naranja: por debajo de {min} m. En los puntos amarillos y naranjas no conocemos el error del modelo. Los triángulos son estaciones del SiAR.",
      no_disponible_pen: "Este punto queda fuera de Andalucía y Extremadura. Elige un punto dentro de la zona o cambia a Illes Balears.",
      h1_pen: "Andalucía y Extremadura (experimental): el error medio de la ET0 semanal es de aproximadamente el 9 % (estudio 06.1), también lejos de las estaciones; se ha confirmado a ciegas en otras regiones (estudio 07). La estimación es la media del modelo M* y la interpolación de las estaciones del SiAR. La lluvia y el coeficiente de cultivo (Kc) también influyen mucho en el cálculo del riego.",
      h6_pen: "",
      h2_pen: "Previsión experimental: en las pruebas falló un 10,5 % de media por semana, parecido a la media histórica de una estación en el mismo sitio (estudio 06.4, enero de 2025 a octubre de 2026). Partimos de los datos de Open-Meteo y les aplicamos un coeficiente de corrección mensual. Cada día actualizamos el total semanal: para los días que ya han pasado, cambiamos la previsión por una estimación.",
      h3_pen: "",
      h5_pen: "De momento, el servicio está disponible en las Illes Balears y, en pruebas, en Andalucía y Extremadura.",
      error_semana_pen: "experimental · error medio de la ET0 semanal ≈ 9 % (estudio 06.1)",
      error_prev_pen: "Previsión experimental: en las pruebas falló un 10,5 % de media por semana, parecido a la media histórica de una estación en el mismo sitio.",      // el de contrato_v1/regiones.json (lo comprueba un test)
      error_prev_zona: "previsión experimental, sin error conocido",
      error_hoy_zona: "previsión experimental, sin error conocido en los días que faltan",
      error_ref_pen: "13,5 % de error medio semanal en una primera prueba",
      error_ref_est_pen: "10,4 % de error medio semanal en una primera prueba",      // el punto es la propia estacion
      error_ref_zona: "media 2004–2019 de la estación SIAR más cercana; sin error medido",
      fuera_alto_pen: "Este punto está a {a} m, por encima de la estación más alta del modelo ({max} m) y a más de 100 km de cualquier estación. El resultado es orientativo: aquí no conocemos su error.",
      fuera_bajo_pen: "Este punto está a {a} m, por debajo del límite comprobado en Andalucía y Extremadura ({min} m). El resultado es orientativo: aquí no conocemos su error.",
      nota_800: "Este punto está a {a} m. Por encima de 800 m, el error está comprobado con solo 7 estaciones.",
      nota_alto_cerca: "Este punto está a {a} m, por encima de la estación más alta del modelo ({max} m), pero a menos de 100 km de una estación. Por encima de 800 m, el error está comprobado con solo 7 estaciones.",
      m_aviso_pen: "Andalucía y Extremadura: seguimiento experimental y provisional, con pocas semanas.",
      m_verdad_pen: "Comparamos los resultados con la ET0 que publica el SiAR (EtPMon) para las 126 estaciones del modelo. Para cada día usamos el último dato recogido. Solo contamos una semana si la estación tiene datos de los siete días.",
      m_loso_pen: "Desde el {d}, en la parte estimada excluimos los datos de la estación evaluada: usamos un modelo entrenado sin su grupo de estaciones cercanas (10 grupos) y la interpolación de las demás estaciones.",
      m_loso_no_pen: "Las estimaciones incluyen datos de la estación evaluada y el error puede salir demasiado bajo.",
      m_prev_con_pen: "En los días de previsión, el coeficiente de corrección mensual incluye la estación evaluada y el error puede salir demasiado bajo.",
      m_prev_sin_pen: "En los días de previsión, el coeficiente de corrección mensual de cada estación se calcula con las otras 125, sin la evaluada.",
      titulo: "¿Cuánto tengo que regar esta semana?", subtitulo: "Illes Balears · prototipo gratuito, sin anuncios ni cookies",
      titulo_pestana: "Cuánto regar esta semana · Illes Balears (prototipo)", mapa_label: "Mapa de las Illes Balears",
      zoom_in: "Ampliar el mapa", zoom_out: "Reducir el mapa", punto_sel: "Punto seleccionado", est_aria: "Estación SIAR {c} ({n})",
      tab_riego: "Riego", tab_marcador: "¿Cómo acertamos?",
      lat: "Latitud", lon: "Longitud", ir: "Ir al punto",
      ayuda_mapa: "Elige un punto en el mapa o escribe sus coordenadas. Verde: entre {min} y {max} m de altitud. Amarillo: por encima de {max} m. Naranja: por debajo de {min} m. En los puntos amarillos y naranjas no conocemos el error del modelo. Los triángulos son estaciones del SiAR.",
      tu_finca: "Tu finca", cultivo: "Cultivo", kc_modo: "Fase del cultivo", fase_calendario: "Según la fecha (calendario FAO-56)",
      fase_inicial: "Inicial", fase_desarrollo: "Desarrollo", fase_media: "Fase de pleno desarrollo", fase_final: "Final",
      fase_fuera: "Fuera de temporada o en reposo", suelo: "Suelo", franco_arenoso: "Franco arenoso", franco_arcilloso: "Franco arcillo-limoso",
      sistema: "Sistema de riego", goteo: "Por goteo (90 % de eficiencia)", aspersion: "Por aspersión (75 %)",
      superficie_riego: "Por superficie (a manta, 60 %)", otra: "Indica otra eficiencia…", eficiencia: "Eficiencia (%)",
      marco: "Marco de plantación", dist_plantas: "Distancia entre plantas (m)", dist_filas: "Distancia entre filas (m)", sup_m2: "Superficie (m²)", marco_ayuda: "Distancia entre plantas × distancia entre filas", superficie: "Superficie",
      elige_punto: "Elige un punto de las Illes Balears en el mapa.",
      honestidad_t: "Lo que debes saber",
      h1: "En las pruebas en Baleares, el error absoluto medio de la evapotranspiración de referencia (ET0) semanal, en relación con la ET0 media, fue del 7,4 % entre 2020 y 2025 y del 6,1 % en la prueba de 2026 (estudio 05.1, media del modelo HGB-S0 y la interpolación de las estaciones). En tu finca puede ser mayor, sobre todo lejos de las estaciones. La lluvia y el coeficiente de cultivo (Kc) también influyen mucho en el cálculo del riego.",
      h6: "En 2026 cambió la tendencia del modelo a estimar de más o de menos. La vigilamos cada semana en «¿Cómo acertamos?» y, si hace falta, ajustaremos el modelo.",
      h2: "La previsión de la ET0 es experimental. Partimos de los datos de Open-Meteo y les aplicamos un coeficiente de corrección mensual. Cada día actualizamos el total semanal: para los días que ya han pasado, cambiamos la previsión por una estimación. La fase B del estudio 04 todavía está en curso.",
      h3: "En el estudio 01, la ET0 de Open-Meteo sin corregir era cerca de un 19 % más alta que la referencia del SiAR en Baleares. Usar esa ET0 directamente puede llevar a recomendar demasiada agua.",
      h4: "El cálculo estima el agua que hace falta para cubrir las necesidades del cultivo, con los coeficientes de cultivo (Kc) de la FAO-56. La cantidad de agua que debes aplicar tiene en cuenta la eficiencia de tu sistema de riego. Es una orientación: sigue el asesoramiento técnico de la finca.",
      h5: "De momento, el servicio solo está disponible en las Illes Balears.",
      fuentes: "Fuentes y licencias", f_siar: "datos de las estaciones que hemos usado para entrenar el modelo, ET0 publicada y lluvia.", f_aemet: "lluvia diaria de sus pluviómetros en Baleares, Andalucía y Extremadura (AEMET OpenData). Elaboración propia a partir de sus datos.",
      f_om: "API gratuita de uso no comercial. Por eso no hay anuncios ni cobro.",
      f_ecmwf: "y los demás modelos meteorológicos que proporciona Open-Meteo.", f_ne: "(línea de costa, dominio público).",
      f_osm: "(mapa)", f_fao: "Crop evapotranspiration: coeficientes de cultivo (Kc).",
      f_ef: "Eficiencias orientativas: FAO, Irrigation Water Management, Training manual 4 (1989).",
      f_proy: "Proyecto ET0 (TFG/TFM de Josep):",
      privacidad: "La consulta y el cálculo del riego se hacen en tu navegador; la página no usa cookies ni analítica. Si te das de alta en el boletín, el formulario envía a Brevo tu correo y los datos que indiques. El mapa descarga teselas de OpenStreetMap y la biblioteca Leaflet de unpkg.com.",
      priv_enlace: "Privacidad del boletín", app_txt: "¿Quieres saber cuántas horas regar cada sector de tu finca?", app_abrir: "Abrir la app de riego",
      cultivos: { cesped: "Césped de especies de clima cálido", almendro: "Almendro", olivo: "Olivo", vina: "Viña (uva para vino)",
                  citricos: "Cítricos", tomate_verano: "Tomate de verano" },
      fases: { inicial: "inicial", desarrollo: "desarrollo", media: "pleno desarrollo", final: "final", fuera: "fuera de temporada",
               permanente: "permanente", sin_cultivo: "sin cultivo" },
      no_disponible: "De momento, el servicio solo está disponible en las Illes Balears.",
      sin_dato: "No tenemos datos cerca del punto elegido. Elige un punto en tierra firme.",
      punto: "Punto de cálculo", altitud: "altitud", est_cercana: "estación SIAR más cercana",
      fuera_alto: "Este punto está a {a} m, por encima del límite comprobado en Baleares ({max} m). El resultado es orientativo: aquí no conocemos su error.",
      fuera_bajo: "Este punto está a {a} m, por debajo del límite comprobado en Baleares ({min} m). El resultado es orientativo: aquí no conocemos su error.",
      estacion_aqui: "Estación del SiAR {c} ({n}).",
      estacion_completa: "Para la semana pasada mostramos la ET0 publicada por esta estación.",
      atrib_siar: "Datos: SiAR, Ministerio de Agricultura, Pesca y Alimentación (ET0 que publica SIAR, EtPMon), leídos de su API por la sonda del proyecto.",
      siar_incompleta: "El SiAR todavía no ha publicado la ET0 de todos los días de la semana pasada para esta estación. Mostramos la estimación del modelo.",
      recalculada: "Recalculada con datos del SiAR llegados después del lunes (el lunes dábamos {s} mm).",
      sem_pasada: "Semana pasada", esta_semana: "Esta semana",
      et0_corr: "ET0 estimada", et0_siar: "ET0 del SiAR (estación)", et0_om: "ET0 de Open-Meteo sin corregir", lluvia: "Lluvia",
      lluvia_siar: "Lluvia (pluviómetro SIAR)",
      lluvia_ef: "lluvia efectiva:", v_lunes: "Previsión del lunes", v_hoy: "Previsión con la última actualización",
      v_hoy_det: "días con estimación: {e} · días con previsión: {p}", ref: "Media histórica de esta semana (2004–2019)",
      error_semana: "error absoluto medio semanal: 7,4 % (2020–2025) y 6,1 % (2026) · estudio 05.1",
      error_prev: "previsión experimental · error absoluto medio semanal: 8,6 % en la prueba exploratoria (estudio 04, fase A)",
      error_hoy: "cada día hay más días estimados y menos de previsión (ver «¿Cómo acertamos?»)",
      error_ref: "error absoluto medio semanal: 12,5 % en la prueba exploratoria (estudio 04, fase A)",
      sin_error: "error no verificado en este punto", medido: "publicada por el SiAR",
      no_lunes: "La previsión del lunes no está disponible para este punto.",
      aviso_om: "En este punto y esta semana, la diferencia entre la ET0 de Open-Meteo sin corregir y nuestra estimación es de {p}.",
      aviso_lluvia_pen: "La lluvia se calcula con los pluviómetros del SiAR y de AEMET a 50 km como máximo, y los más próximos pesan más. Si un día no hay datos de ninguno de los dos, se usa Open-Meteo. En Andalucía y Extremadura, el error absoluto medio de la lluvia semanal es de 2,6 mm con SiAR + AEMET (2,8 mm el lunes, cuando aún faltan los últimos días de AEMET) y de 2,9 mm solo con SiAR (Open-Meteo: 4,5 mm; estudio 05.3, 2020–2025). En semanas de más de 30 mm es de unos 12 mm, y en el norte de Cáceres (Tiétar, Jerte y Ambroz) puede salir más lluvia de la que ha caído. Si tienes un pluviómetro en la finca, toma sus lecturas como referencia.",
      aviso_lluvia_siar: "Faltan los datos de AEMET de la semana pasada: por ahora la lluvia se calcula solo con los pluviómetros del SiAR, y con Open-Meteo los días en que no los hay; en Menorca, también cuando solo hay datos de otras islas. En Baleares, el error absoluto medio de la lluvia semanal es de 4,5 mm solo con SiAR y de 5,8 mm con Open-Meteo (estudio 05.2, 2020–2025). Si tienes un pluviómetro en la finca, toma sus lecturas como referencia.",
      aviso_lluvia_siar_pen: "Faltan los datos de AEMET de la semana pasada: por ahora la lluvia se calcula solo con los pluviómetros del SiAR a 50 km como máximo, y con Open-Meteo donde no los hay. En Andalucía y Extremadura, el error absoluto medio de la lluvia semanal es de 2,9 mm solo con SiAR y de 4,5 mm con Open-Meteo (estudio 05.3, 2020–2025). En semanas de más de 30 mm es mucho mayor, y en el norte de Cáceres (Tiétar, Jerte y Ambroz) puede salir más lluvia de la que ha caído. Si tienes un pluviómetro en la finca, toma sus lecturas como referencia.",
      aviso_lluvia: "La lluvia se calcula con los pluviómetros del SiAR y de AEMET en Baleares, y los más próximos pesan más. Si un día no hay datos de ninguno de los dos, se usa Open-Meteo; en Menorca, también cuando solo hay datos de otras islas. En Baleares, el error absoluto medio de la lluvia semanal es de 3,6 mm con SiAR + AEMET y de 4,5 mm solo con SiAR (Open-Meteo: 5,8 mm; estudio 05.2, 2020–2025). Si tienes un pluviómetro en la finca, toma sus lecturas como referencia.",
      ll_fuentes: { A: "SiAR + AEMET", E: "AEMET", S: "solo SiAR", O: "Open-Meteo" }, ll_dias: "{n} de 7 días", ll_dias_sem: "{n} días", ll_dia_sem: "1 día",
      ll_provisional: "provisional", ll_provisional_nota: "Lluvia provisional: AEMET publica sus datos con 3 o 4 días de retraso. Cuando lleguen, la lluvia y el riego de esta página pueden cambiar.",
      ll_semana: "Lluvia de los días ya pasados",
      riego: "Riego", riego_pasada: "Necesidad de riego de la semana pasada", riego_lunes: "Esta semana, con la previsión del lunes",
      riego_hoy: "Riego para esta semana (última actualización)", riego_ref: "Riego según la media histórica",
      neto: "Necesidad neta del cultivo:", bruto: "agua a aplicar con una eficiencia del",
      por_arbol: "por árbol o planta", total: "en total para la superficie indicada", kc: "Coeficiente de cultivo (Kc)", fase: "fase",
      nota_riego_semana: "Para calcular la necesidad neta de riego partimos del agua que necesita el cultivo de lunes a domingo (ETc). Le restamos la lluvia de la semana pasada que todavía queda en el suelo ({s} mm) y la lluvia efectiva de los días que ya han pasado. La lluvia prevista queda fuera del cálculo. Si el saldo es negativo, la necesidad es cero.",
      sin_cultivo: "El cultivo no está en campo estos días (fuera de ciclo).",
      incompleto: "Faltan datos de algún día: no se puede calcular.",
      incompleto_lluvia: "Falta la lluvia de algún día ya pasado: no la contamos como cero y no podemos calcular el riego.",
      lluvia_falta: "falta el dato de {n} día(s)",
      aviso_lluvia_falta: "La lluvia de la semana pasada está incompleta: falta el dato de {n} día(s). No lo contamos como cero, así que no calculamos el riego que depende de esa lluvia hasta que se publique.",
      actualizado: "Datos del {f} · semana pasada, del {a} al {b} · esta semana, del {c} al {d}.",
      error_carga: "No se han podido cargar los datos.",
      m_titulo: "¿Cómo acertamos?",
      m_aviso: "Seguimiento provisional con pocas semanas. La evaluación formal se hace en la fase B del estudio 04.",
      m_verdad: "Comparamos los resultados con la ET0 que publica el SiAR (EtPMon) para las nueve estaciones. Para cada día usamos el último dato recogido. Solo contamos una semana si la estación tiene datos de los siete días.",
      m_error: "Para cada estación, comparamos el total semanal de cada método con el total publicado por el SiAR. Hacemos la media de las diferencias en valor absoluto y la mostramos en mm y como porcentaje del total medio del SiAR de los casos comparados.",
      m_metodos: { a_lunes: "Previsión del lunes", b_miercoles: "Actualizada el miércoles", c_viernes: "Actualizada el viernes",
                   d_clima: "Media histórica", e_pasada: "Como la semana pasada", f_estimada: "Estimación al acabar la semana" },
      m_desc: { a_lunes: "7 días de previsión, con un coeficiente de corrección mensual", b_miercoles: "2 estimados + 5 de previsión",
                c_viernes: "4 estimados + 3 de previsión", d_clima: "media 2004–2019 de esa semana",
                e_pasada: "la estimación de la semana anterior", f_estimada: "la estimación con los 7 días ya pasados" },
      m_acum: "Acumulado desde el inicio", m_semanas: "Por semanas", m_ajuste: "Comparación del error del lunes, el miércoles y el viernes",
      m_ajuste_det: "Solo comparamos los pares de estación y semana con las tres versiones ({n} en total).", m_metodo: "Método", m_n: "Casos (estación–semana)",
      m_mae: "Error absoluto medio",
      m_semana: "Semana", m_real: "ET0 del SiAR (media)", m_nada: "El registro diario empezó el {d}. Todavía no tenemos ninguna semana completa con las tres versiones. La primera se podrá evaluar cuando el SiAR haya publicado sus datos hasta el domingo.",
      m_sin: "Estaciones sin datos del SiAR para los siete días: {e}", m_grafico: "Error de la semana (%) por método",
      m_actualizado: "Calculado el {f}; último día del SiAR leído: {u}.",
      m_loso: "Desde el {d}, en la parte estimada excluimos los datos de la estación evaluada: el modelo se entrenó sin ella y la interpolación usa las demás estaciones. Las estimaciones anteriores incluían datos de la misma estación y podían dar un error demasiado bajo.",
      m_loso_no: "Las estimaciones incluyen datos de la estación evaluada y el error puede salir demasiado bajo.",
      m_prev_sin: "En los días de previsión, el coeficiente de corrección mensual de cada estación se calcula con las otras ocho, sin la evaluada.",
      m_prev_con: "En los días de previsión, el coeficiente de corrección mensual incluye la estación evaluada y el error puede salir demasiado bajo."
    },
    ca: {
      region_murcia: "Regió de Múrcia (experimental)", region_castilla_la_mancha: "Castella-la Manxa (experimental)",
      banner_zona: "{z}: servei experimental. L'error de l'estimació està mesurat (estudi {est}); el de la previsió i el de la pluja, encara no.",
      pen_no_disp_zona: "Les dades {dz} encara no estan disponibles. Torna d'aquí a uns dies.",
      mapa_label_zona: "Mapa {dz}", titulo_pestana_zona: "Quant regar aquesta setmana · {z} (experimental)",
      ayuda_mapa_zona: "Tria un punt al mapa o escriu-ne les coordenades. Verd: entre {min} i {max} m d'altitud, on hem comprovat l'error. Groc: més amunt. Taronja: per davall de {min} m. Als punts grocs i taronja no coneixem l'error del model. Els triangles són estacions del SiAR.",
      no_disponible_zona: "Aquest punt queda fora {dz}. Tria un punt dins la zona o canvia de zona.",
      h1_zona: "{z} (experimental): l'error absolut mitjà de l'ET0 setmanal és del {e} % (2020–2025, estudi {est}){alto}. L'estimació és la mitjana del model M*, fet amb dades d'Andalusia i Extremadura, i la interpolació de les estacions del SiAR. La pluja i el coeficient de cultiu (Kc) també influeixen molt en el càlcul del reg.",
      h1_alto: "; per damunt de 800 m va ser del {e8} %, amb només {n8} estacions",
      h2_zona: "La previsió de l'ET0 és experimental i encara no té un error conegut. Partim de les dades d'Open-Meteo i hi aplicam un coeficient de correcció mensual calculat a Andalusia i Extremadura. Cada dia actualitzam el total setmanal: per als dies que ja han passat, canviam la previsió per una estimació.",
      h5_zonas: "De moment, el servei està disponible a les Illes Balears i, en proves, a Andalusia, Extremadura, Múrcia i Castella-la Manxa.",
      h5_zonas_cv: "De moment, el servei està disponible a les Illes Balears i, en proves, a Andalusia, Extremadura, Múrcia, Castella-la Manxa i la Comunitat Valenciana.",
      error_semana_zona: "experimental · error absolut mitjà setmanal: {e} % (2020–2025, estudi {est})",
      error_semana_800_zona: "experimental · error absolut mitjà setmanal per damunt de 800 m: {e8} %, amb només {n8} estacions (2020–2025, estudi 07.1)",
      fuera_alto_zona: "Aquest punt és a {a} m, per damunt de l'estació més alta amb què vam comprovar l'error {dz} ({max} m). El resultat és orientatiu: aquí no en coneixem l'error.",
      fuera_bajo_zona: "Aquest punt és a {a} m, per davall del límit comprovat {dz} ({min} m). El resultat és orientatiu: aquí no en coneixem l'error.",
      nota_800_zona: "Aquest punt és a {a} m. Per damunt de 800 m, l'error està comprovat amb només {n8} estacions i és més gran.",
      m_aviso_zona: "{z}: seguiment experimental i provisional, amb poques setmanes.",
      m_verdad_zona: "Comparam els resultats amb l'ET0 que publica el SiAR (EtPMon) per a {n} estacions {dz}. Per a cada dia empram la darrera dada recollida. Només comptam una setmana si l'estació té dades dels set dies.",
      m_loso_zona: "Des del {d}, a la part estimada excloem les dades de l'estació avaluada: el model no s'ha entrenat amb estacions d'aquesta zona i la interpolació fa servir només les altres.",
      m_prev_sin_zona: "Als dies de previsió, el coeficient de correcció mensual surt d'Andalusia i Extremadura: no inclou cap estació d'aquesta zona.",
      aviso_lluvia_zona: "La pluja és una estimació d'Open-Meteo i no sabem quant s'equivoca. Si tens un pluviòmetre a la finca, pren-ne les lectures com a referència.",
      region_comunitat_valenciana: "Comunitat Valenciana (experimental)", region_aragon: "Aragó (experimental)",
      banner_sm: "{z}: servei experimental. Encara no hem mesurat l'error de l'estimació, de la previsió ni de la pluja.",
      ayuda_mapa_sm: "Tria un punt al mapa o escriu-ne les coordenades. Encara no hem mesurat l'error en cap punt d'aquesta zona. Els triangles són estacions del SiAR.",
      h1_sm: "{z} (experimental): encara no hem mesurat l'error de l'ET0 en aquesta zona. L'estimació combina el model M*, fet amb dades d'Andalusia i Extremadura, i la interpolació de les estacions del SiAR. La pluja i el coeficient de cultiu (Kc) també influeixen molt en el càlcul del reg.",
      sin_error_sm: "error sense mesurar", error_semana_sm: "error sense mesurar", error_prev_sm: "previsió experimental, error sense mesurar",
      error_hoy_sm: "previsió experimental, error sense mesurar als dies que falten",
      region_bal: "Illes Balears", region_pen: "Andalusia i Extremadura (experimental)", region_label: "Zona",
      banner: "",
      banner_pen: "Andalusia i Extremadura: servei experimental. L'error de l'estimació està mesurat (estudi 06.1 i confirmació a cegues a l'estudi 07); el de la previsió, només en una primera prova (estudi 06.4).",
      pen_no_disp: "Les dades d'Andalusia i Extremadura encara no estan disponibles. Torna d'aquí a uns dies.",
      mapa_label_pen: "Mapa d'Andalusia i Extremadura", titulo_pestana_pen: "Quant regar aquesta setmana · Andalusia i Extremadura (experimental)",
      ayuda_mapa_pen: "Tria un punt al mapa o escriu-ne les coordenades. Verd: entre {min} i {max} m d'altitud, o una mica més amunt però a menys de 100 km d'una estació. Groc: més amunt i lluny de les estacions. Taronja: per davall de {min} m. Als punts grocs i taronja no coneixem l'error del model. Els triangles són estacions del SiAR.",
      no_disponible_pen: "Aquest punt queda fora d'Andalusia i Extremadura. Tria un punt dins la zona o canvia a Illes Balears.",
      h1_pen: "Andalusia i Extremadura (experimental): l'error mitjà de l'ET0 setmanal és aproximadament del 9 % (estudi 06.1), també lluny de les estacions; s'ha confirmat a cegues en altres regions (estudi 07). L'estimació és la mitjana del model M* i la interpolació de les estacions del SiAR. La pluja i el coeficient de cultiu (Kc) també influeixen molt en el càlcul del reg.",
      h6_pen: "",
      h2_pen: "Previsió experimental: en les proves va fallar un 10,5 % de mitjana per setmana, semblant a la mitjana històrica d'una estació al mateix lloc (estudi 06.4, gener de 2025 a octubre de 2026). Partim de les dades d'Open-Meteo i hi aplicam un coeficient de correcció mensual. Cada dia actualitzam el total setmanal: per als dies que ja han passat, canviam la previsió per una estimació.",
      h3_pen: "",
      h5_pen: "De moment, el servei està disponible a les Illes Balears i, en proves, a Andalusia i Extremadura.",
      error_semana_pen: "experimental · error mitjà de l'ET0 setmanal ≈ 9 % (estudi 06.1)",
      error_prev_pen: "Previsió experimental: en les proves va fallar un 10,5 % de mitjana per setmana, semblant a la mitjana històrica d'una estació al mateix lloc.",
      error_prev_zona: "previsió experimental, sense error conegut",
      error_hoy_zona: "previsió experimental, sense error conegut als dies que falten",
      error_ref_pen: "13,5 % d'error mitjà setmanal en una primera prova",
      error_ref_est_pen: "10,4 % d'error mitjà setmanal en una primera prova",      // el punto es la propia estacion
      error_ref_zona: "mitjana 2004–2019 de l'estació SIAR més propera; sense error mesurat",
      fuera_alto_pen: "Aquest punt és a {a} m, per damunt de l'estació més alta del model ({max} m) i a més de 100 km de qualsevol estació. El resultat és orientatiu: aquí no en coneixem l'error.",
      fuera_bajo_pen: "Aquest punt és a {a} m, per davall del límit comprovat a Andalusia i Extremadura ({min} m). El resultat és orientatiu: aquí no en coneixem l'error.",
      nota_800: "Aquest punt és a {a} m. Per damunt de 800 m, l'error està comprovat amb només 7 estacions.",
      nota_alto_cerca: "Aquest punt és a {a} m, per damunt de l'estació més alta del model ({max} m), però a menys de 100 km d'una estació. Per damunt de 800 m, l'error està comprovat amb només 7 estacions.",
      m_aviso_pen: "Andalusia i Extremadura: seguiment experimental i provisional, amb poques setmanes.",
      m_verdad_pen: "Comparam els resultats amb l'ET0 que publica el SiAR (EtPMon) per a les 126 estacions del model. Per a cada dia empram la darrera dada recollida. Només comptam una setmana si l'estació té dades dels set dies.",
      m_loso_pen: "Des del {d}, a la part estimada excloem les dades de l'estació avaluada: empram un model entrenat sense el seu grup d'estacions properes (10 grups) i la interpolació de les altres estacions.",
      m_loso_no_pen: "Les estimacions inclouen dades de l'estació avaluada i l'error pot sortir massa baix.",
      m_prev_con_pen: "Als dies de previsió, el coeficient de correcció mensual inclou l'estació avaluada i l'error pot sortir massa baix.",
      m_prev_sin_pen: "Als dies de previsió, el coeficient de correcció mensual de cada estació es calcula amb les altres 125, sense l'avaluada.",
      titulo: "Quant he de regar aquesta setmana?", subtitulo: "Illes Balears · prototip gratuït, sense anuncis ni galetes",
      titulo_pestana: "Quant regar aquesta setmana · Illes Balears (prototip)", mapa_label: "Mapa de les Illes Balears",
      zoom_in: "Amplia el mapa", zoom_out: "Redueix el mapa", punto_sel: "Punt seleccionat", est_aria: "Estació del SiAR {c} ({n})",
      tab_riego: "Reg", tab_marcador: "Com encertam?",
      lat: "Latitud", lon: "Longitud", ir: "Ves al punt",
      ayuda_mapa: "Tria un punt al mapa o escriu-ne les coordenades. Verd: entre {min} i {max} m d'altitud. Groc: per damunt de {max} m. Taronja: per davall de {min} m. Als punts grocs i taronja no coneixem l'error del model. Els triangles són estacions del SiAR.",
      tu_finca: "La teva finca", cultivo: "Cultiu", kc_modo: "Fase del cultiu", fase_calendario: "Segons la data (calendari FAO-56)",
      fase_inicial: "Inicial", fase_desarrollo: "Desenvolupament", fase_media: "Fase de ple desenvolupament", fase_final: "Final",
      fase_fuera: "Fora de temporada o en repòs", suelo: "Sòl", franco_arenoso: "Franc arenós", franco_arcilloso: "Franc argil·lollimós",
      sistema: "Sistema de reg", goteo: "Per degoteig (90 % d'eficiència)", aspersion: "Per aspersió (75 %)",
      superficie_riego: "Per superfície (a manta, 60 %)", otra: "Indica una altra eficiència…", eficiencia: "Eficiència (%)",
      marco: "Marc de plantació", dist_plantas: "Distància entre plantes (m)", dist_filas: "Distància entre files (m)", sup_m2: "Superfície (m²)", marco_ayuda: "Distància entre plantes × distància entre files", superficie: "Superfície",
      elige_punto: "Tria un punt de les Illes Balears al mapa.",
      honestidad_t: "El que has de saber",
      h1: "En les proves a les Balears, l'error absolut mitjà de l'evapotranspiració de referència (ET0) setmanal, en relació amb l'ET0 mitjana, va ser del 7,4 % entre 2020 i 2025 i del 6,1 % en la prova de 2026 (estudi 05.1, mitjana del model HGB-S0 i la interpolació de les estacions). A la teva finca pot ser més alt, sobretot lluny de les estacions. La pluja i el coeficient de cultiu (Kc) també influeixen molt en el càlcul del reg.",
      h6: "El 2026 va canviar la tendència del model a estimar de més o de manco. La vigilam cada setmana a «Com encertam?» i, si cal, ajustarem el model.",
      h2: "La previsió de l'ET0 és experimental. Partim de les dades d'Open-Meteo i hi aplicam un coeficient de correcció mensual. Cada dia actualitzam el total setmanal: per als dies que ja han passat, canviam la previsió per una estimació. La fase B de l'estudi 04 encara és en curs.",
      h3: "A l'estudi 01, l'ET0 d'Open-Meteo sense corregir era prop d'un 19 % més alta que la referència del SiAR a les Balears. Fer servir aquesta ET0 directament pot dur a recomanar massa aigua.",
      h4: "El càlcul estima l'aigua que cal per cobrir les necessitats del cultiu, amb els coeficients de cultiu (Kc) de la FAO-56. La quantitat d'aigua que has d'aplicar té en compte l'eficiència del teu sistema de reg. És una orientació: segueix l'assessorament tècnic de la finca.",
      h5: "De moment, el servei només està disponible a les Illes Balears.",
      fuentes: "Fonts i llicències", f_siar: "dades de les estacions que hem emprat per entrenar el model, ET0 publicada i pluja.", f_aemet: "pluja diària dels seus pluviòmetres a les Balears, Andalusia i Extremadura (AEMET OpenData). Elaboració pròpia a partir de les seves dades.",
      f_om: "API gratuïta d'ús no comercial. Per això no hi ha anuncis ni cobrament.",
      f_ecmwf: "i els altres models meteorològics que proporciona Open-Meteo.", f_ne: "(línia de costa, domini públic).",
      f_osm: "(mapa)", f_fao: "Crop evapotranspiration: coeficients de cultiu (Kc).",
      f_ef: "Eficiències orientatives: FAO, Irrigation Water Management, Training manual 4 (1989).",
      f_proy: "Projecte ET0 (TFG/TFM d'en Josep):",
      privacidad: "La consulta i el càlcul de reg es fan al navegador; la pàgina no fa servir galetes ni analítica. Si et dones d'alta al butlletí, el formulari envia a Brevo el correu electrònic i les dades que hi indiques. El mapa descarrega tessel·les d'OpenStreetMap i la biblioteca Leaflet d'unpkg.com.",
      priv_enlace: "Privadesa del butlletí", app_txt: "Vols saber quantes hores has de regar cada sector de la teva finca?", app_abrir: "Obrir l'app de reg",
      cultivos: { cesped: "Gespa d'espècies de clima càlid", almendro: "Ametller", olivo: "Olivera", vina: "Vinya (raïm per fer vi)",
                  citricos: "Cítrics", tomate_verano: "Tomàtiga d'estiu" },
      fases: { inicial: "inicial", desarrollo: "desenvolupament", media: "ple desenvolupament", final: "final", fuera: "fora de temporada",
               permanente: "permanent", sin_cultivo: "sense cultiu" },
      no_disponible: "De moment, el servei només està disponible a les Illes Balears.",
      sin_dato: "No tenim dades a prop del punt triat. Tria un punt a terra ferma.",
      punto: "Punt de càlcul", altitud: "altitud", est_cercana: "estació SIAR més propera",
      fuera_alto: "Aquest punt és a {a} m, per damunt del límit comprovat a les Balears ({max} m). El resultat és orientatiu: aquí no en coneixem l'error.",
      fuera_bajo: "Aquest punt és a {a} m, per davall del límit comprovat a les Balears ({min} m). El resultat és orientatiu: aquí no en coneixem l'error.",
      estacion_aqui: "Estació del SiAR {c} ({n}).",
      estacion_completa: "Per a la setmana passada, mostram l'ET0 publicada per aquesta estació.",
      atrib_siar: "Dades: SiAR, Ministeri d'Agricultura, Pesca i Alimentació (ET0 que publica SIAR, EtPMon), llegides de la seva API per la sonda del projecte.",
      siar_incompleta: "El SiAR encara no ha publicat l'ET0 de tots els dies de la setmana passada per a aquesta estació. Mostram l'estimació del model.",
      recalculada: "Recalculada amb dades del SiAR arribades després de dilluns (dilluns donàvem {s} mm).",
      sem_pasada: "Setmana passada", esta_semana: "Aquesta setmana",
      et0_corr: "ET0 estimada", et0_siar: "ET0 del SiAR (estació)", et0_om: "ET0 d'Open-Meteo sense corregir", lluvia: "Pluja",
      lluvia_siar: "Pluja (pluviòmetre SIAR)",
      lluvia_ef: "pluja efectiva:", v_lunes: "Previsió del dilluns", v_hoy: "Previsió amb la darrera actualització",
      v_hoy_det: "dies amb estimació: {e} · dies amb previsió: {p}", ref: "Mitjana històrica d'aquesta setmana (2004–2019)",
      error_semana: "error absolut mitjà setmanal: 7,4 % (2020–2025) i 6,1 % (2026) · estudi 05.1",
      error_prev: "previsió experimental · error absolut mitjà setmanal: 8,6 % en la prova exploratòria (estudi 04, fase A)",
      error_hoy: "cada dia hi ha més dies estimats i manco dies de previsió (vegeu «Com encertam?»)",
      error_ref: "error absolut mitjà setmanal: 12,5 % en la prova exploratòria (estudi 04, fase A)",
      sin_error: "error no verificat en aquest punt", medido: "publicada pel SiAR",
      no_lunes: "La previsió de dilluns no està disponible per a aquest punt.",
      aviso_om: "En aquest punt i aquesta setmana, la diferència entre l'ET0 d'Open-Meteo sense corregir i la nostra estimació és de {p}.",
      aviso_lluvia_pen: "La pluja es calcula amb els pluviòmetres del SiAR i d'AEMET a 50 km com a màxim, i els més propers hi pesen més. Si un dia no hi ha dades de cap dels dos, es fa servir Open-Meteo. A Andalusia i Extremadura, l'error absolut mitjà de la pluja setmanal és de 2,6 mm amb SiAR + AEMET (2,8 mm el dilluns, quan encara falten els darrers dies d'AEMET) i de 2,9 mm només amb SiAR (Open-Meteo: 4,5 mm; estudi 05.3, 2020–2025). En setmanes de més de 30 mm és d'uns 12 mm, i al nord de Càceres (Tiétar, Jerte i Ambroz) pot sortir més pluja de la que ha caigut. Si tens un pluviòmetre a la finca, pren-ne les lectures com a referència.",
      aviso_lluvia_siar: "Falten les dades d'AEMET de la setmana passada: ara per ara la pluja es calcula només amb els pluviòmetres del SiAR, i amb Open-Meteo els dies que no n'hi ha; a Menorca, també quan només hi ha dades d'altres illes. A les Balears, l'error absolut mitjà de la pluja setmanal és de 4,5 mm només amb SiAR i de 5,8 mm amb Open-Meteo (estudi 05.2, 2020–2025). Si tens un pluviòmetre a la finca, pren-ne les lectures com a referència.",
      aviso_lluvia_siar_pen: "Falten les dades d'AEMET de la setmana passada: ara per ara la pluja es calcula només amb els pluviòmetres del SiAR a 50 km com a màxim, i amb Open-Meteo on no n'hi ha. A Andalusia i Extremadura, l'error absolut mitjà de la pluja setmanal és de 2,9 mm només amb SiAR i de 4,5 mm amb Open-Meteo (estudi 05.3, 2020–2025). En setmanes de més de 30 mm és molt més alt, i al nord de Càceres (Tiétar, Jerte i Ambroz) pot sortir més pluja de la que ha caigut. Si tens un pluviòmetre a la finca, pren-ne les lectures com a referència.",
      aviso_lluvia: "La pluja es calcula amb els pluviòmetres del SiAR i d'AEMET a les Balears, i els més propers hi pesen més. Si un dia no hi ha dades de cap dels dos, es fa servir Open-Meteo; a Menorca, també quan només hi ha dades d'altres illes. A les Balears, l'error absolut mitjà de la pluja setmanal és de 3,6 mm amb SiAR + AEMET i de 4,5 mm només amb SiAR (Open-Meteo: 5,8 mm; estudi 05.2, 2020–2025). Si tens un pluviòmetre a la finca, pren-ne les lectures com a referència.",
      ll_fuentes: { A: "SiAR + AEMET", E: "AEMET", S: "només SiAR", O: "Open-Meteo" }, ll_dias: "{n} de 7 dies", ll_dias_sem: "{n} dies", ll_dia_sem: "1 dia",
      ll_provisional: "provisional", ll_provisional_nota: "Pluja provisional: AEMET publica les seves dades amb 3 o 4 dies de retard. Quan arribin, la pluja i el reg d'aquesta pàgina poden canviar.",
      ll_semana: "Pluja dels dies ja passats",
      riego: "Reg", riego_pasada: "Necessitat de reg de la setmana passada", riego_lunes: "Aquesta setmana, amb la previsió del dilluns",
      riego_hoy: "Reg per a aquesta setmana (darrera actualització)", riego_ref: "Reg segons la mitjana històrica",
      neto: "Necessitat neta del cultiu:", bruto: "aigua que cal aplicar amb una eficiència del",
      por_arbol: "per arbre o planta", total: "en total per a la superfície indicada", kc: "Coeficient de cultiu (Kc)", fase: "fase",
      nota_riego_semana: "Per calcular la necessitat neta de reg, partim de l'aigua que necessita el cultiu de dilluns a diumenge (ETc). En restam la pluja de la setmana passada que encara queda al sòl ({s} mm) i la pluja efectiva dels dies que ja han passat. La pluja prevista queda fora del càlcul. Si el saldo és negatiu, la necessitat és zero.",
      sin_cultivo: "El cultiu no és al camp aquests dies (fora de cicle).",
      incompleto: "Falten dades d'algun dia: no es pot calcular.",
      incompleto_lluvia: "Falta la pluja d'algun dia ja passat: no la comptam com a zero i no podem calcular el reg.",
      lluvia_falta: "falta la dada de {n} dia(es)",
      aviso_lluvia_falta: "La pluja de la setmana passada és incompleta: falta la dada de {n} dia(es). No la comptam com a zero, així que no calculam el reg que en depèn fins que es publiqui.",
      actualizado: "Dades del {f} · setmana passada, del {a} al {b} · aquesta setmana, del {c} al {d}.",
      error_carga: "No s'han pogut carregar les dades.",
      m_titulo: "Com encertam?",
      m_aviso: "Seguiment provisional amb poques setmanes. L'avaluació formal es fa a la fase B de l'estudi 04.",
      m_verdad: "Comparam els resultats amb l'ET0 que publica el SiAR (EtPMon) per a les nou estacions. Per a cada dia empram la darrera dada recollida. Només comptam una setmana si l'estació té dades dels set dies.",
      m_error: "Per a cada estació, comparam el total setmanal de cada mètode amb el total publicat pel SiAR. Feim la mitjana de les diferències en valor absolut i la mostram en mm i com a percentatge del total mitjà del SiAR dels casos comparats.",
      m_metodos: { a_lunes: "Previsió del dilluns", b_miercoles: "Actualitzada el dimecres", c_viernes: "Actualitzada el divendres",
                   d_clima: "Mitjana històrica", e_pasada: "Com la setmana passada", f_estimada: "Estimació en acabar la setmana" },
      m_desc: { a_lunes: "7 dies de previsió, amb un coeficient de correcció mensual", b_miercoles: "2 estimats + 5 de previsió",
                c_viernes: "4 estimats + 3 de previsió", d_clima: "mitjana 2004–2019 d'aquesta setmana",
                e_pasada: "l'estimació de la setmana anterior", f_estimada: "l'estimació amb els 7 dies ja passats" },
      m_acum: "Acumulat des de l'inici", m_semanas: "Per setmanes", m_ajuste: "Comparació de l'error del dilluns, el dimecres i el divendres",
      m_ajuste_det: "Només comparam els parells d'estació i setmana amb les tres versions ({n} en total).", m_metodo: "Mètode", m_n: "Casos (estació–setmana)",
      m_mae: "Error absolut mitjà",
      m_semana: "Setmana", m_real: "ET0 del SiAR (mitjana)", m_nada: "El registre diari va començar el {d}. Encara no tenim cap setmana completa amb les tres versions. La primera es podrà avaluar quan el SiAR n'hagi publicat les dades fins diumenge.",
      m_sin: "Estacions sense dades del SiAR per als set dies: {e}", m_grafico: "Error de la setmana (%) per mètode",
      m_actualizado: "Calculat el {f}; darrer dia del SiAR llegit: {u}.",
      m_loso: "Des del {d}, a la part estimada excloem les dades de l'estació avaluada: el model es va entrenar sense ella i la interpolació empra les altres estacions. Les estimacions anteriors incloïen dades de la mateixa estació i podien donar un error massa baix.",
      m_loso_no: "Les estimacions inclouen dades de l'estació avaluada i l'error pot sortir massa baix.",
      m_prev_sin: "Als dies de previsió, el coeficient de correcció mensual de cada estació es calcula amb les altres vuit, sense l'avaluada.",
      m_prev_con: "Als dies de previsió, el coeficient de correcció mensual inclou l'estació avaluada i l'error pot sortir massa baix."
    }
  };

  var lang = "es", datos = null, marc = null, mapa = null, marcador = null, seleccion = null, capa = null;

  function t(k, v) {
    var z = REGIONES[region].zona;
    if (k === "h5" && zonasActivas.length > 1) k = zonasActivas.indexOf("comunitat_valenciana") >= 0 ? "h5_zonas_cv" : "h5_zonas";
    else if (z && z.sm && T[lang][k + "_sm"] !== undefined) { v = Object.assign({ z: z[lang][0], dz: z[lang][1], n: z.n }, v); k = k + "_sm"; }
    else if (z && T[lang][k + "_zona"] !== undefined) {
      var w = { z: z[lang][0], dz: z[lang][1], e: z.e, e8: z.e8, n: z.n, n8: z.n8, est: z.est };
      if (k === "h1") w.alto = z.e8 ? t("h1_alto", w) : "";
      v = Object.assign(w, v); k = k + "_zona";
    }
    else if (region !== "baleares" && T[lang][k + "_pen"] !== undefined) k = k + "_pen";
    var s = T[lang][k];
    if (s === undefined) s = T.es[k];
    if (v) Object.keys(v).forEach(function (x) { s = s.split("{" + x + "}").join(v[x]); });
    return typeof s === "string" ? s.replace(/ %/g, "\u00a0%") : s;   // espacio inseparable antes de %
  }
  function $(id) { return document.getElementById(id); }
  // Topónimos oficiales (semanal.py los aplica desde el 17-12; esto cubre los datos anteriores)
  var TOPONIMOS = { "Santa Eulalia": "Santa Eulària des Riu", "Calviá": "Calvià", "S' Estany des Peix": "s'Estany des Peix" };
  function esEstacion(p) { return !!(datos && datos.estaciones[p.id]); }
  function nombreEst(c) { var n = datos && datos.estaciones[c] ? datos.estaciones[c].nombre : c; return TOPONIMOS[n] || n; }
  var marcasEst = [];
  function fmt(x, d) {
    if (x === null || x === undefined) return "—";
    return x.toLocaleString(lang === "ca" ? "ca-ES" : "es-ES", { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function km(lat1, lon1, lat2, lon2) {
    var r = Math.PI / 180, p1 = lat1 * r, p2 = lat2 * r, dp = (lat2 - lat1) * r, dl = (lon2 - lon1) * r;
    var a = Math.sin(dp / 2) * Math.sin(dp / 2) + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) * Math.sin(dl / 2);
    return 2 * 6371 * Math.asin(Math.sqrt(a));
  }

  function traducir() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-t]").forEach(function (el) { el.textContent = t(el.getAttribute("data-t")); });
    document.querySelectorAll("[data-lang]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-lang") === lang)); });
    document.title = t("titulo_pestana");
    document.querySelectorAll(".honestidad li[data-t]").forEach(function (li) { li.hidden = !li.textContent; });
    document.querySelectorAll("[data-region]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-region") === region)); });
    $("aviso_region").hidden = region === "baleares";
    var bol = $("boletin"); if (bol) bol.style.display = region !== "baleares" ? "none" : "";
    $("mapa").setAttribute("aria-label", t("mapa_label"));
    var priv = $("enlace_priv"); if (priv) priv.setAttribute("href", "privacidad.html?lang=" + lang);
    var dm = datos ? datos.modelo.dominio_altitud_m : REGIONES[region].dom;
    $("ayuda_mapa").textContent = t("ayuda_mapa", { min: fmt(dm[0], 0), max: fmt(dm[1], 0) });
    if (mapa) {
      var zi = document.querySelector(".leaflet-control-zoom-in"), zo = document.querySelector(".leaflet-control-zoom-out");
      if (zi) { zi.title = t("zoom_in"); zi.setAttribute("aria-label", t("zoom_in")); }
      if (zo) { zo.title = t("zoom_out"); zo.setAttribute("aria-label", t("zoom_out")); }
      if (marcador && marcador.getElement()) { marcador.getElement().title = t("punto_sel"); marcador.getElement().setAttribute("aria-label", t("punto_sel")); }
      marcasEst.forEach(function (x) {
        var el = x.m.getElement(); if (el) { el.title = t("est_aria", { c: x.c, n: nombreEst(x.c) }); el.setAttribute("aria-label", el.title); }
      });
    }
    llenarCultivos();
    if (datos) {
      $("actualizado").textContent = t("actualizado", { f: datos.fecha_calculo, a: datos.dias_pasada[0], b: datos.dias_pasada[6],
                                                         c: datos.dias_semana[0], d: datos.dias_semana[6] });
    }
    pintar();
    pintarMarcador();
  }

  function llenarCultivos() {
    var sel = $("cultivo"), actual = sel.value || "olivo";
    sel.innerHTML = "";
    Object.keys(T[lang].cultivos).forEach(function (k) {
      var o = document.createElement("option");
      o.value = k; o.textContent = T[lang].cultivos[k];
      sel.appendChild(o);
    });
    sel.value = actual;
  }

  function eficiencia() {
    var s = $("sistema").value;
    if (s === "otra") return Math.min(100, Math.max(10, parseFloat($("eficiencia").value) || 85)) / 100;
    return Balance.EFICIENCIAS[s];
  }
  function superficie() {
    if (document.querySelector("input[name=area]:checked").value === "marco") {
      return (parseFloat($("marco_a").value) || 0) * (parseFloat($("marco_b").value) || 0);
    }
    return parseFloat($("sup").value) || 0;
  }
  function kcs(cultivo, cual) {
    var fase = $("fase").value;
    if (fase === "calendario") return datos.kc[cultivo][cual];
    var k = Balance.kcDeFase(datos.cultivos[cultivo], fase);
    return [k, k, k, k, k, k, k];
  }

  function puntoDe(lat, lon) {
    // la estacion SIAR si estas a menos de KM_ESTACION; si no, el punto de rejilla mas cercano
    var best = null, bd = Infinity, est = null;
    datos.puntos.forEach(function (p) {
      if (esEstacion(p)) {
        var e = datos.estaciones[p.id];
        if (e && km(lat, lon, e.lat, e.lon) <= KM_ESTACION) est = p;
        return;
      }
      var d = km(lat, lon, p.lat, p.lon); if (d < bd) { bd = d; best = p; }
    });
    return { p: est || best, d: est ? 0 : bd };
  }

  function seleccionar(lat, lon) {
    seleccion = { lat: lat, lon: lon };
    if (marcador) marcador.setLatLng([lat, lon]);
    else if (mapa) marcador = L.marker([lat, lon], { title: t("punto_sel"), alt: t("punto_sel") }).addTo(mapa);
    pintar();
  }

  function fila(et, valor, extra) {
    return "<tr><th scope='row'>" + et + "</th><td class='num'>" + valor + "</td><td class='nota'>" + (extra || "") + "</td></tr>";
  }

  function pintar() {
    var out = $("resultado");
    if (!out) return;
    if (!datos || !seleccion) { out.innerHTML = "<p class='vacio'>" + t("elige_punto") + "</p>"; return; }
    var lat = seleccion.lat, lon = seleccion.lon;
    var BBOX = REGIONES[region].bbox;
    if (lat < BBOX.sur || lat > BBOX.norte || lon < BBOX.oeste || lon > BBOX.este) {
      out.innerHTML = "<p class='aviso'>" + t("no_disponible") + "</p>"; return;
    }
    var m = puntoDe(lat, lon);
    if (!m.p || m.d > REGIONES[region].maxKm) { out.innerHTML = "<p class='aviso'>" + t("sin_dato") + "</p>"; return; }
    var p = m.p, cultivo = $("cultivo").value, cdef = datos.cultivos[cultivo], suelo = datos.suelos[$("suelo").value];
    var sinMedir = !!(REGIONES[region].zona && REGIONES[region].zona.sm);
    var esEst = esEstacion(p), conError = !sinMedir && !!CON_ERROR[p.dominio];
    var dm = datos.modelo.dominio_altitud_m, h = [];
    if (esEst) {
      h.push("<p class='info'>" + t("estacion_aqui", { c: esc(p.id), n: esc(nombreEst(p.id)) }) +
             (p.siar_pasada && p.siar_pasada.completa ? " " + t("estacion_completa") : "") + "</p>");
    } else {
      h.push("<p class='meta'>" + t("punto") + " " + p.lat.toFixed(2) + ", " + p.lon.toFixed(2) + " · " + t("altitud") + " " +
             fmt(p.alt, 0) + " m · " + t("est_cercana") + " " + esc(p.est) + " (" + esc(nombreEst(p.est)) + ", " + fmt(p.dist_km, 1) + " km)</p>");
    }
    if (!sinMedir && p.dominio === "fuera_alto") h.push("<p class='aviso amarillo'>" + t("fuera_alto", { a: fmt(p.alt, 0), max: fmt(dm[1], 0) }) + "</p>");
    if (!sinMedir && p.dominio === "fuera_bajo") h.push("<p class='aviso'>" + t("fuera_bajo", { a: fmt(p.alt, 0), min: fmt(dm[0], 0) }) + "</p>");
    if (!sinMedir && p.dominio === "sobre_800") h.push("<p class='aviso'>" + t("nota_800", { a: fmt(p.alt, 0) }) + "</p>");
    if (!sinMedir && p.dominio === "alto_cerca") h.push("<p class='aviso'>" + t("nota_alto_cerca", { a: fmt(p.alt, 0), max: fmt(dm[1], 0) }) + "</p>");
    function err(txt) { return conError ? txt : t("sin_error"); }

    // semana pasada: SIAR en las estaciones (si esta completa), el modelo en el resto
    // fuente de la lluvia por dia (Baleares, Andalucia y Extremadura): "SiAR + AEMET: 4 de 7 días · solo SiAR: 3 de 7 días · provisional"
    function fuentesLluvia(fu, semanaEntera) {
      var n = {}, partes = [];
      (fu || []).forEach(function (c) { if (c) n[c] = (n[c] || 0) + 1; });
      ["A", "E", "S", "O"].forEach(function (c) {
        if (!n[c]) return;
        partes.push(T[lang].ll_fuentes[c] + (semanaEntera && n[c] === 7 ? "" : ": " +
          t(semanaEntera ? "ll_dias" : n[c] === 1 ? "ll_dia_sem" : "ll_dias_sem", { n: n[c] })));
      });
      return { txt: partes.join(" · "), provisional: !!(n.S || n.O), sinAemet: partes.length > 0 && !n.A && !n.E };
    }
    var siar = esEst && p.siar_pasada && p.siar_pasada.completa ? p.siar_pasada : null;
    var et0Pas = siar ? siar.et0 : p.et0_pasada;
    var llPas = siar ? siar.lluvia : p.lluvia_pasada;   // un dia sin lluvia es desconocido, no cero (auditoria 10)
    var nFaltaLl = Balance.faltan(llPas);
    var ePas = Balance.suma(et0Pas), oPas = Balance.suma(p.om_pasada), lPas = Balance.suma(llPas);
    var pe = Balance.lluviaEfectiva(llPas, et0Pas);
    h.push("<table class='res'><caption>" + t("sem_pasada") + " (" + datos.dias_pasada[0] + " – " + datos.dias_pasada[6] + ")</caption>");
    if (siar) {
      h.push(fila(t("et0_siar"), fmt(ePas, 1) + " mm", t("medido")));
      h.push(fila(t("lluvia_siar"), fmt(lPas, 1) + " mm", nFaltaLl ? t("lluvia_falta", { n: nFaltaLl }) : t("lluvia_ef") + " " + fmt(pe, 1) + " mm"));
    } else {
      h.push(fila(t("et0_corr"), fmt(ePas, 1) + " mm", err(t(p.dominio === "sobre_800" && REGIONES[region].zona ? "error_semana_800" : "error_semana"))));
      h.push(fila(t("et0_om"), fmt(oPas, 1) + " mm", ""));
      var fuPas = fuentesLluvia(p.lluvia_pasada_fuente, true);
      h.push(fila(t("lluvia") + (fuPas.provisional ? " (" + t("ll_provisional") + ")" : ""), fmt(lPas, 1) + " mm",
        (nFaltaLl ? t("lluvia_falta", { n: nFaltaLl }) : t("lluvia_ef") + " " + fmt(pe, 1) + " mm") + (fuPas.txt ? " · " + fuPas.txt : "")));
    }
    h.push("</table>");
    if (nFaltaLl) h.push("<p class='aviso'>" + t("aviso_lluvia_falta", { n: nFaltaLl }) + "</p>");
    if (siar) h.push("<p class='nota'>" + t("atrib_siar") + "</p>");
    else {
      if (esEst) h.push("<p class='nota'>" + t("siar_incompleta") + "</p>");
      if (p.et0_pasada_lunes) h.push("<p class='nota'>" + t("recalculada", { s: fmt(p.et0_pasada_lunes, 1) }) + "</p>");
      if (ePas && oPas) {
        var pct = (oPas / ePas - 1) * 100;
        h.push("<p class='aviso suave'>" + t("aviso_om", { p: (pct >= 0 ? "+" : "") + fmt(pct, 0) + " %" }) + "</p>");
      }
      h.push("<p class='nota'>" + t(fuPas.sinAemet ? "aviso_lluvia_siar" : "aviso_lluvia") + "</p>");
    }

    // esta semana
    var tipos = p.semana_hoy_tipo || [];
    var nEst = tipos.filter(function (x) { return x === "est"; }).length;
    var nPrev = tipos.filter(function (x) { return x === "prev"; }).length;
    var sLun = p.semana_lunes ? Balance.suma(p.semana_lunes) : null, sHoy = Balance.suma(p.semana_hoy), sRef = Balance.suma(p.clim_semana);
    h.push("<table class='res'><caption>" + t("esta_semana") + " (" + datos.dias_semana[0] + " – " + datos.dias_semana[6] + ")</caption>");
    h.push(fila(t("v_lunes"), p.semana_lunes ? fmt(sLun, 1) + " mm" : "—", p.semana_lunes ? err(t("error_prev")) : t("no_lunes")));
    h.push(fila(t("v_hoy") + "<br><span class='nota'>" + t("v_hoy_det", { e: nEst, p: nPrev }) + "</span>", fmt(sHoy, 1) + " mm", err(t("error_hoy"))));
    if (!sinMedir) h.push(fila(t("ref"), fmt(sRef, 1) + " mm", err(t(esEst && region === "peninsula" ? "error_ref_est" : "error_ref"))));
    var fuSem = fuentesLluvia(p.lluvia_semana_fuente, false);
    if (fuSem.txt) {
      var lSem = (p.lluvia_semana || []).reduce(function (a, v) { return a + (typeof v === "number" ? v : 0); }, 0);
      h.push(fila(t("ll_semana") + (fuSem.provisional ? " (" + t("ll_provisional") + ")" : ""), fmt(lSem, 1) + " mm", fuSem.txt));
    }
    h.push("</table>");
    if (fuSem.provisional || (!siar && fuentesLluvia(p.lluvia_pasada_fuente, true).provisional)) {
      h.push("<p class='aviso suave'>" + t("ll_provisional_nota") + "</p>");
    }

    // riego
    var kp = kcs(cultivo, "pasada"), kn = kcs(cultivo, "proxima");
    var base = { et0Pasada: et0Pas, kcPasada: kp, lluviaPasada: llPas, raw: Balance.raw(cdef, suelo),
                 eficiencia: eficiencia(), superficieM2: superficie() };
    var rPas = Balance.necesidad(Object.assign({}, base, { et0Proxima: et0Pas, kcProxima: kp }));
    function sem(et0, lluvia, pasados) {
      if (!et0) return null;
      return Balance.semanaEnCurso(Object.assign({}, base, { et0Semana: et0, kcSemana: kn, lluviaSemana: lluvia, pasados: pasados }));
    }
    var pasados = tipos.map(function (x) { return x === "est"; });
    var rLun = sem(p.semana_lunes, null), rHoy = sem(p.semana_hoy, p.lluvia_semana, pasados), rRef = sem(p.clim_semana, null);
    var faseTxt = $("fase").value === "calendario" ? T[lang].fases[datos.kc[cultivo].fase_proxima[0]] : t("fase_" + $("fase").value).toLowerCase();
    var kcMed = kn.filter(function (x) { return x !== null; });
    h.push("<h3>" + t("riego") + " · " + esc(T[lang].cultivos[cultivo]) + "</h3>");
    h.push("<p class='meta'>" + t("kc") + " " + (kcMed.length ? fmt(kcMed.reduce(function (a, b) { return a + b; }, 0) / kcMed.length, 2) : "—") +
           " · " + t("fase") + " " + esc(faseTxt) + "</p>");
    if (!kcMed.length) { h.push("<p class='info'>" + t("sin_cultivo") + "</p>"); out.innerHTML = h.join(""); return; }
    var porArbol = document.querySelector("input[name=area]:checked").value === "marco";
    var unidadL = porArbol ? t("por_arbol") : t("total");
    function bloque(titulo, neta, bruta, litros, clase, sinLluvia) {
      return "<div class='riego " + (clase || "") + "'><p class='rt'>" + titulo + "</p><p class='rv'>" +
        (bruta === null || bruta === undefined ? t(sinLluvia ? "incompleto_lluvia" : "incompleto") : fmt(bruta, 1) + " mm" + (litros !== null ? " · <b>" + fmt(litros, 0) + " L</b> " + unidadL : "")) +
        "</p><p class='nota'>" + t("neto") + " " + fmt(neta, 1) + " mm · " + t("bruto") + " " + fmt(base.eficiencia * 100, 0) + "\u00a0%: " +
        (bruta === null || bruta === undefined ? "—" : fmt(bruta, 1) + " mm") + "</p></div>";
    }
    var llDesc = !!nFaltaLl && Balance.completo(et0Pas);
    h.push(bloque(t("riego_hoy"), rHoy && rHoy.neta, rHoy && rHoy.bruta, rHoy && rHoy.litros, "hoy", rHoy && rHoy.lluviaDesconocida));
    if (rLun) h.push(bloque(t("riego_lunes"), rLun.neta, rLun.bruta, rLun.litros, "experimental", rLun.lluviaDesconocida));
    if (!sinMedir) h.push(bloque(t("riego_ref"), rRef && rRef.neta, rRef && rRef.bruta, rRef && rRef.litros, "", rRef && rRef.lluviaDesconocida));
    h.push(bloque(t("riego_pasada"), rPas.netaPasada, rPas.brutaPasada, rPas.litrosPasada, "pasada", llDesc));
    if (rHoy && rHoy.sobrante !== null) h.push("<p class='nota'>" + t("nota_riego_semana", { s: fmt(rHoy.sobrante, 1) }) + "</p>");
    out.innerHTML = h.join("");
  }

  // ------------------------------------------------------------ marcador
  function grafico(semanas) {
    var W = 560, H = 220, ml = 44, mr = 10, mt = 10, mb = 30, maxv = 0, pts = {};
    METODOS.forEach(function (m) {
      pts[m] = semanas.map(function (s, i) { var v = s.metodos[m].pct; if (v !== null && v > maxv) maxv = v; return [i, v]; });
    });
    if (!maxv) return "";
    maxv = Math.ceil(maxv / 5) * 5;
    var n = semanas.length;
    var x = function (i) { return ml + (n === 1 ? (W - ml - mr) / 2 : i * (W - ml - mr) / (n - 1)); };
    var y = function (v) { return mt + (H - mt - mb) * (1 - v / maxv); };
    var s = "<svg viewBox='0 0 " + W + " " + H + "' class='grafico' role='img' aria-label='" + esc(t("m_grafico")) + "'>";
    for (var g = 0; g <= maxv; g += 5) {
      s += "<line x1='" + ml + "' x2='" + (W - mr) + "' y1='" + y(g) + "' y2='" + y(g) + "' class='rej'/>" +
           "<text x='" + (ml - 6) + "' y='" + (y(g) + 4) + "' text-anchor='end'>" + g + " %</text>";
    }
    semanas.forEach(function (sm, i) {
      s += "<text x='" + x(i) + "' y='" + (H - 10) + "' text-anchor='middle'>" + sm.lunes.slice(5) + "</text>";
    });
    METODOS.forEach(function (m) {
      var seg = pts[m].filter(function (q) { return q[1] !== null; });
      if (!seg.length) return;
      if (seg.length > 1) s += "<polyline fill='none' stroke='" + COLOR_MET[m] + "' stroke-width='2' points='" +
        seg.map(function (q) { return x(q[0]) + "," + y(q[1]); }).join(" ") + "'/>";
      seg.forEach(function (q) { s += "<circle cx='" + x(q[0]) + "' cy='" + y(q[1]) + "' r='4' fill='" + COLOR_MET[m] + "'><title>" +
        esc(T[lang].m_metodos[m]) + ": " + fmt(q[1], 1) + " %</title></circle>"; });
    });
    s += "</svg><p class='leyenda'>" + METODOS.map(function (m) {
      return "<span><i style='background:" + COLOR_MET[m] + "'></i>" + esc(T[lang].m_metodos[m]) + "</span>";
    }).join("") + "</p>";
    return s;
  }

  function pintarMarcador() {
    var el = $("marcador");
    if (!el) return;
    var h = ["<h2>" + t("m_titulo") + "</h2>", "<p class='aviso'>" + t("m_aviso") + "</p>",
             "<p>" + t("m_verdad") + "</p>", "<p class='nota'>" + t("m_error") + "</p>"];
    if (!marc) { el.innerHTML = h.join(""); return; }
    h.push("<p class='info'>" + (marc.sin_propia_estacion_desde ? t("m_loso", { d: marc.sin_propia_estacion_desde }) : t("m_loso_no")) + " " + t(marc.prevision_ahc_sin_estacion ? "m_prev_sin" : "m_prev_con") + "</p>");
    function celda(r) { return r && r.n ? fmt(r.mae_mm, 2) + " mm · " + fmt(r.pct, 1) + " %" : "—"; }
    var hayAlgo = METODOS.some(function (m) { return marc.acumulado[m] && marc.acumulado[m].n; });
    h.push("<h3 id='h_acum'>" + t("m_acum") + "</h3><div class='tabla-ancha' role='region' tabindex='0' aria-labelledby='h_acum'><table class='res'><thead><tr><th>" + t("m_metodo") + "</th><th></th><th class='num'>" +
           t("m_n") + "</th><th class='num'>" + t("m_mae") + "</th></tr></thead><tbody>");
    METODOS.forEach(function (m) {
      var r = marc.acumulado[m] || {};
      h.push("<tr><th scope='row'><i class='punto' style='background:" + COLOR_MET[m] + "'></i>" + T[lang].m_metodos[m] +
             "</th><td class='nota'>" + T[lang].m_desc[m] + "</td><td class='num'>" + (r.n || 0) + "</td><td class='num'>" + celda(r) + "</td></tr>");
    });
    h.push("</tbody></table></div>");
    var aj = marc.ajuste_mitad_semana;
    h.push("<h3>" + t("m_ajuste") + "</h3>");
    if (aj) {
      h.push("<p class='nota'>" + t("m_ajuste_det", { n: aj.n }) + "</p><table class='res'><tbody>");
      ["a_lunes", "b_miercoles", "c_viernes"].forEach(function (m) {
        h.push("<tr><th scope='row'>" + T[lang].m_metodos[m] + "</th><td class='num'>" + celda(aj[m]) + "</td></tr>");
      });
      h.push("</tbody></table>");
    } else {
      h.push("<p class='info'>" + t("m_nada", { d: marc.registro_desde || "—" }) + "</p>");
    }
    if (marc.semanas.length) {
      h.push("<h3 id='h_semanas'>" + t("m_semanas") + "</h3>");
      if (hayAlgo) h.push("<p class='nota'>" + t("m_grafico") + "</p>" + grafico(marc.semanas));
      h.push("<div class='tabla-ancha' role='region' tabindex='0' aria-labelledby='h_semanas'><table class='res'><thead><tr><th>" + t("m_semana") + "</th><th class='num'>" + t("m_real") + "</th>");
      METODOS.forEach(function (m) { h.push("<th class='num'>" + T[lang].m_metodos[m] + "</th>"); });
      h.push("</tr></thead><tbody>");
      marc.semanas.slice().reverse().forEach(function (s) {
        var real = null;
        METODOS.forEach(function (m) { if (s.metodos[m].real_media_mm !== null && real === null) real = s.metodos[m].real_media_mm; });
        h.push("<tr><th scope='row'>" + s.lunes + " – " + s.domingo.slice(5) +
               (s.sin_verdad_completa.length ? "<br><span class='nota'>" + t("m_sin", { e: s.sin_verdad_completa.join(", ") }) + "</span>" : "") +
               "</th><td class='num'>" + (real === null ? "—" : fmt(real, 1) + " mm") + "</td>");
        METODOS.forEach(function (m) {
          var r = s.metodos[m];
          h.push("<td class='num'>" + (r.n ? fmt(r.mae_mm, 2) + " mm<br>" + fmt(r.pct, 1) + " % <span class='nota'>(" + r.n + ")</span>" : "—") + "</td>");
        });
        h.push("</tr>");
      });
      h.push("</tbody></table></div>");
    }
    h.push("<p class='nota'>" + t("m_actualizado", { f: marc.hoy, u: marc.verdad.ultimo_dia || "—" }) + "</p>");
    el.innerHTML = h.join("");
  }

  function cambiarPestana(nombre, foco) {
    ["riego", "marcador"].forEach(function (n) {
      var b = $("tab_" + n);
      b.setAttribute("aria-selected", String(n === nombre));
      b.tabIndex = n === nombre ? 0 : -1;
      if (foco && n === nombre) b.focus();
    });
    $("vista_riego").hidden = nombre !== "riego";
    $("marcador").hidden = nombre !== "marcador";
    if (nombre === "riego" && mapa) setTimeout(function () { mapa.invalidateSize(); }, 0);
  }

  function iniciarMapa() {
    if (typeof L === "undefined") return;
    mapa = L.map("mapa", { scrollWheelZoom: true }).setView(REGIONES[region].centro, REGIONES[region].zoom);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18, attribution: "&copy; <a href='https://www.openstreetmap.org/copyright'>OpenStreetMap</a>"
    }).addTo(mapa);
    mapa.on("click", function (e) {
      $("lat").value = e.latlng.lat.toFixed(4); $("lon").value = e.latlng.lng.toFixed(4);
      seleccionar(e.latlng.lat, e.latlng.lng);
    });
  }

  function pintarCapas() {
    if (!mapa || !datos) return;
    if (capa) capa.clearLayers(); else capa = L.layerGroup().addTo(mapa);
    marcasEst = [];
    var radio = region !== "baleares" ? 2 : 3;
    datos.puntos.forEach(function (p) {
      if (esEstacion(p)) return;
      L.circleMarker([p.lat, p.lon], { radius: radio, weight: 0, fillOpacity: 0.85,
        fillColor: REGIONES[region].zona && REGIONES[region].zona.sm ? COLOR_SIN_MEDIR : COLOR[p.dominio] || "#999", interactive: false }).addTo(capa);
    });
    Object.keys(datos.estaciones).forEach(function (c) {
      var e = datos.estaciones[c];
      var mk = L.marker([e.lat, e.lon], { icon: L.divIcon({ className: "est", html: "▲", iconSize: [14, 14] }),
                                          title: t("est_aria", { c: c, n: nombreEst(c) }), keyboard: true });
      marcasEst.push({ m: mk, c: c });
      mk.addTo(capa).on("click", function () { $("lat").value = e.lat; $("lon").value = e.lon; seleccionar(e.lat, e.lon); });
    });
  }

  // La app de riego enlaza aqui con #punto=lat,lon,cultivo (en el fragmento: no llega al servidor)
  function puntoDelEnlace() {
    var m = /^#punto=(-?[\d.]+),(-?[\d.]+),(\w+)$/.exec(location.hash);
    if (!m || seleccion) return false;
    if (datos.cultivos[m[3]]) { $("cultivo").value = m[3]; $("cultivo").dispatchEvent(new Event("change")); }
    $("lat").value = m[1]; $("lon").value = m[2];
    seleccionar(+m[1], +m[2]);
    if (mapa) mapa.setView([+m[1], +m[2]], 11);
    return true;
  }

  function cambiarRegion(r) {
    region = REGIONES[r] ? r : "baleares";
    datos = null; marc = null; seleccion = null;
    if (marcador && mapa) { mapa.removeLayer(marcador); marcador = null; }
    if (capa) capa.clearLayers();
    if (mapa) mapa.setView(REGIONES[region].centro, REGIONES[region].zoom);
    traducir(); pintar(); pintarMarcador();
    var opts = { credentials: "omit", cache: "no-cache" }, dir = REGIONES[region].dir, pedida = region;
    fetch(dir + "ultimo.json", opts)
      .then(function (x) { if (!x.ok) throw new Error(x.status); return x.json(); })
      .then(function (d) { if (pedida !== region) return; datos = d; pintarCapas(); traducir(); if (!puntoDelEnlace()) pintar(); })
      .catch(function () {
        if (pedida !== region) return;
        $("resultado").innerHTML = "<p class='aviso'>" + t(region !== "baleares" ? "pen_no_disp" : "error_carga") + "</p>";
      });
    fetch(dir + "marcador.json", opts)
      .then(function (x) { if (!x.ok) throw new Error(x.status); return x.json(); })
      .then(function (d) { if (pedida !== region) return; marc = d; pintarMarcador(); })
      .catch(function () { if (pedida === region) pintarMarcador(); });
  }

  function iniciar() {
    if (/[?&]lang=ca(&|$)/.test(location.search)) lang = "ca";
    document.querySelectorAll("[data-lang]").forEach(function (b) {
      b.addEventListener("click", function () { lang = b.getAttribute("data-lang"); traducir(); });
    });
    $("tab_riego").addEventListener("click", function () { cambiarPestana("riego"); });
    $("tab_marcador").addEventListener("click", function () { cambiarPestana("marcador"); });
    document.querySelector(".pestanas").addEventListener("keydown", function (ev) {
      var orden = ["riego", "marcador"], act = orden.indexOf(document.activeElement.id.replace("tab_", ""));
      if (act < 0) return;
      var nuevo = { ArrowRight: (act + 1) % 2, ArrowLeft: (act + 1) % 2, Home: 0, End: 1 }[ev.key];
      if (nuevo === undefined) return;
      ev.preventDefault();
      cambiarPestana(orden[nuevo], true);
    });
    $("coords").addEventListener("submit", function (ev) { ev.preventDefault(); $("ir").click(); });
    ["cultivo", "fase", "suelo", "sistema", "eficiencia", "marco_a", "marco_b", "sup"].forEach(function (id) {
      $(id).addEventListener("input", pintar); $(id).addEventListener("change", pintar);
    });
    $("sistema").addEventListener("change", function () { $("ef_otra").hidden = $("sistema").value !== "otra"; });
    document.querySelectorAll("input[name=area]").forEach(function (r) {
      r.addEventListener("change", function () {
        var marco = document.querySelector("input[name=area]:checked").value === "marco";
        $("area_marco").hidden = !marco; $("area_sup").hidden = marco; pintar();
      });
    });
    $("cultivo").addEventListener("change", function () {
      var arbol = !!ARBOLES[$("cultivo").value];
      document.querySelector("input[name=area][value=" + (arbol ? "marco" : "superficie") + "]").checked = true;
      $("area_marco").hidden = !arbol; $("area_sup").hidden = arbol; pintar();
    });
    $("ir").addEventListener("click", function () {
      var la = parseFloat(String($("lat").value).replace(",", ".")), lo = parseFloat(String($("lon").value).replace(",", "."));
      if (isFinite(la) && isFinite(lo)) { seleccionar(la, lo); if (mapa) mapa.setView([la, lo], Math.max(mapa.getZoom(), 10)); }
    });
    if (location.hash === "#marcador") cambiarPestana("marcador");
    iniciarMapa();
    llenarCultivos();
    document.querySelectorAll("[data-region]").forEach(function (b) {
      b.addEventListener("click", function () { cambiarRegion(b.getAttribute("data-region")); });
    });
    var pedida = (/[?&]region=(\w+)(&|$)/.exec(location.search) || [])[1];
    if (pedida === "peninsula" || !REGIONES[pedida]) cambiarRegion(pedida === "peninsula" ? pedida : "baleares");
    fetch("data/zonas.json", { credentials: "omit", cache: "no-cache" })
      .then(function (x) { if (!x.ok) throw new Error(x.status); return x.json(); })
      .then(function (d) { zonasActivas = (d.activas || []).filter(function (z) { return REGIONES[z] && REGIONES[z].zona; }); })
      .catch(function () { zonasActivas = []; })
      .then(function () {
        zonasActivas.forEach(function (z) { document.querySelector("[data-region=" + z + "]").hidden = false; });
        if (zonasActivas.indexOf(pedida) >= 0) cambiarRegion(pedida);
        else if (REGIONES[pedida] && REGIONES[pedida].zona) cambiarRegion("baleares");
        else if (zonasActivas.length) traducir();
      });
  }

  document.addEventListener("DOMContentLoaded", iniciar);
})();
