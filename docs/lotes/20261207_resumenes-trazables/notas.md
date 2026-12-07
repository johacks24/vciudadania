# Notas — Lote 02

## 07/12/2026 · Apertura: giro del humano a «Resúmenes trazables» como ensayos

- **Dirección del humano:** cambio de apuesta (antes moldeado el juego, sin abrir
  lote): el foco pasa a «Resúmenes trazables» reformulada como **ensayos de datos**
  (visual essays) al estilo de The Pudding — «calidad de análisis + diseño
  exquisito que invita al engagement; objetivo: enamorarse del análisis de datos».
  Ejemplo referente explícito: la pieza de la WNBA y Fox News (noviembre de 2026).
  Pide además: investigar los mejores medios del mundo de historia+datos como
  referencias y **citarlos al final** de las historias.
- **Entregables del lote:** (1) análisis general de todas las votaciones —
  convergencia/divergencia, lo común, apoyos; (2) la historia del proceso
  parlamentario de la regularización y la evolución de posturas. Se decide empezar
  por las dos historias de la XV (corpus cerrado y validado) antes que el resumen
  por iniciativa con IA.
- **De la exploración del corpus (sqlite, antes de escribir una línea):**
  - 5 votaciones mencionan la regularización; la ILP «de la XIV» (expediente
    120/000026/0000) se tomó en consideración el 09/04/2024 con **310–33** (solo
    Vox en contra; el PP votó Sí). Su enmienda a la totalidad de Vox cayó 33–315
    (13/06/2024). Moción de Vox sobre «regularización de 900.000 inmigrantes»:
    33–176 con PP absteniéndose (12/12/2024). PNL de Belarra por la regularización
    (en los términos de Mixto+Bildu+ERC+Sumar): 46–183, PSOE absteniendo (26/02/2025).
    Proposición de Vox para **restringir** la regularización por arraigo:
    rechazada **169–177**, con el PP votando Sí (16/09/2025). Y ningún dictamen
    final de la ILP en el corpus: la legislatura se disolvió sin votar su texto.
  - 9 grupos + un valor observado raro: 2 diputadas/os (Conesa Coma, Santana
    Pereres) con grupo vacío en 4 votos del total (760.518); se declaran fuera de
    la agregación por grupo (método del informe).
  - Temas de CongresoAbierto: 15; migración concentra 60 votaciones.
- **Decisión de diseño (aplicación de ADR-0007, no cambio):** en las historias el
  color NO codifica identidad de grupo (eso vive solo en el waffle de la ficha);
  codifica valores (escala secuencial del acento azul) o sentidos del voto como
  recuento (verde/rojo/gris de `docs/diseno.md`). La identidad de grupo va en
  etiquetas y posición.
- **Decisión de alcance:** el impacto de medios/redes sociales sobre el proceso no
  se mide en este lote: sin fuente licenciada no se publica (regla de
  trazabilidad). Se declara como línea futura de la apuesta.

## 07/12/2026 · Construcción (B.1, B.2, C.1, D.1) y una lección de relato

- **Hecho:** `analisis.py` (A.1) alimentando dos historias generadas por
  `exportar_historias.py` dentro de `make web`; portada con la sección «Ensayos
  de datos»; 57/57 tests sin red; `make validar` verde; determinismo verificado
  con doble regeneración (índice, dataset, fichas e historias byte a byte
  idénticos).
- **Trazabilidad de la ILP:** el BOCG de la XIV (BOCG-14-B-330-1, 21/02/2023)
  documenta la presentación de la ILP — «iniciativa legislativa popular, autor:
  Augustin Marie Ndour Ndong y otros», que «superó el número mínimo de firmas
  exigido». Encontrado por búsqueda y citado con URL; «Regularización Ya» y las
  cifras de firmas de campaña NO se publican porque no están en la fuente.
- **Lección del día (casi 4x4):** al redactar la historia escribí «el PP coincide
  menos con Vox (62,5 %) que el PSOE con Junts (62,2 %)» — la comparación estaba
  AL REVÉS (62,5 > 62,2). Lo pilló el propio código: los relatos de la historia
  están **condicionados a que los datos los confirmen** (si Bildu–ERC es la
  pareja máxima, si la brecha es tal…). **Regla: en un ensayo de datos, la frase
  redactada se genera SOLO si la condición numérica se cumple; si no, cae a un
  texto genérico. La prosa se valida contra los datos, no al revés.**
- **Diseño:** estilo Pudding aplicado con los medios de la casa: pasos numerados,
  tipografía fluida con `clamp`, cifras grandes con `font-variant-numeric`,
  figuras con pie de fuente y n, revelado suave con IntersectionObserver (sin JS
  se lee entero), sin frameworks. Colores: valor (escala de azules) y sentidos del
  voto; identidad de grupo SOLO en etiquetas (ADR-0007 respetada).
- **Referencias de diseño** (petición del humano): al pie de cada historia, con
  enlaces: The Pudding (y su pieza WNBA/Fox News como referencia concreta), NYT,
  Reuters Graphics, Bloomberg, The Economist, WSJ, Washington Post, ProPublica,
  SCMP, Divergente y en castellano Civio, Maldito Dato y elDiario.es (Datos).
