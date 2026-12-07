# Tareas — Lote 02

Marca `[x]` al completar. El agente trabaja de arriba abajo con `/siguiente`.

## Estado vivo

- **En exploración:** ninguna. (B.2 y C.1 fijan sus casos con los números de A.1,
  ya medidos: la selección de citas y figuras se hace dentro de cada tarea.)
- **En construcción:** A.1, B.1, B.2, C.1, D.1, D.2.

## Scope A — Análisis e informe (la materia prima de las historias)

- [x] A.1 Módulo de análisis `congreso/congreso/analisis.py` sobre la SQLite
      validada: acuerdos por par de grupos, cohesión interna, desacuerdo por tema,
      extremos (máximo consenso / máxima división), traza completa de la
      regularización (5 votaciones) → evidencia en
      `informe-analisis-general.md` con las consultas documentadas
      — *hecha el 07/12: 36 pares medidos (Bildu–ERC 84,7 %, la pareja que más
      coincide, por delante de PSOE–Sumar 83,1 %; PP–Vox solo 62,5 %; PP–PSOE
      38,8 %); los 8 grupos con acta propia votan en bloque (cohesión ≥ 0,996)
      y el Mixto es el único dividido (20 % de unanimes); 1.163 votaciones con
      más No que Sí y 19 empates literales (Movilidad Sostenible 175–175);
      traza de la regularización: 5 votaciones del 09/04/2024 al 16/09/2025 con
      el arco del PP (Sí → No → Abst. → No → Sí a restringir) y la ILP muerta
      en comisión sin dictamen final*

## Scope B — Sistema visual e historia 1 (el análisis general)

- [x] B.1 Sistema visual de las historias: plantilla común generada (tipografía
      fluida system-ui, narrativa por pasos, gráficos SVG en línea generados desde
      los datos, pie con fuente y n, resaltado mínimo con IntersectionObserver),
      sin frameworks, 375 px primero, sin colores de grupo (ADR-0007)
      — *hecha el 07/12: CSS compartido con fluid type (`clamp`), pasos numerados
      con revelado suave (mejora progresiva: sin JavaScript se lee entero), SVG
      generados (puntos, barras, matriz de calor, retícula de posturas), pie
      común con método, fuentes, referencias de diseño y neutralidad*
- [x] B.2 Historia 1 «La geografía del acuerdo» (título de trabajo): qué es lo más
      común en la XV, quién coincide con quién, en qué temas sí y en cuáles no,
      los extremos de consenso y división — cada votación citada enlaza a su ficha
      — *hecha el 07/12: `web/historias/geografia-del-acuerdo.html` (789 KB, la
      mayoría es el paño de 2.175 puntos con título interactivo por votación);
      6 pasos: bloque (cohesión), el no cotidiano, matriz 36 pares, parejas
      inesperadas (Bildu–ERC 84,7 % por delante de la coalición), PP–PSOE por
      tema, extremos; el relato redactado SOLO aparece si los datos lo confirman
      (condicionales sobre los números)*

## Scope C — Historia 2 (la regularización)

- [x] C.1 Historia 2 «El expediente de la regularización» (título de trabajo): la
      ILP heredada de la XIV (310–33 en su toma en consideración), la cadena de
      votaciones hasta el rechazo por 8 votos (169–177), la evolución documentada
      de la postura de cada grupo (PP, PSOE, Sumar, socios, Vox) y el final en
      comisión — todo desde el corpus oficial, cada votación a su ficha
      — *hecha el 07/12: `web/historias/regularizacion.html`; los 5 pasos citan
      el texto oficial del expediente en bloque y enlazan ficha + registro
      oficial; la ILP se documenta con el BOCG de la XIV (verificado por búsqueda,
      citado con URL); el arco del PP (Sí → No → Abst. → No → Sí) y la retícula
      grupos × votaciones lo muestran de un vistazo; el margen del final (8
      votos) se calcula, no se escribe; la diputada del PP que rompió disciplina
      (Lorente Anaya) sale del voto nominal, con nombre en prosa*

## Scope D — Producción y cierre

- [x] D.1 Tests sin red: análisis con fixture real (acuerdos, cohesión, traza de
      regularización), HTML de las historias con elementos completos (lección 4x4
      nº 6), determinismo (regenerar no altera artefactos existentes) y
      `make validar` re-verificado
      — *hecha el 07/12: `test_analisis.py` (mini-XV sintética por el pipeline
      real: posturas, empates internos, acuerdos con denominadores por par,
      cohesión, extremos, traza de 5, voto individual) y `test_historias.py`
      (elementos completos, determinismo, el relato de la XV solo si los datos
      lo confirman, la historia 2 falla alto si la traza deja de ser 5);
      **57/57** sin red; `make validar` re-verificado (2.175: 2.173 nominales ==
      totales, 0 descuadres, 0 duplicadas); doble regeneración `make web` con
      índice, dataset, fichas e historias byte a byte idénticos (`shasum -c`)*
- [ ] D.2 Enlace desde la portada a las historias, `web/README.md` actualizado,
      referencias de diseño al pie (medios consultados), despliegue Pages
      verificado con peticiones reales (run nuevo si falla, nunca re-run:
      lección 4x4 nº 8) y apuesta a producción en `docs/apuestas.md`
      — *en curso el 07/12: sección «Ensayos de datos» en la portada, README y
      referencias al pie HECHOS y commiteados; queda **publicar**: `git push`
      (el entorno del agente bloquea el push por política) y verificar el run de
      Pages con peticiones reales a
      `historias/geografia-del-acuerdo.html` y `historias/regularizacion.html`
      (HTTP 200 y byte a byte idénticas al commit, como en el lote 01); si el
      run falla en deploy-pages: run nuevo (workflow_dispatch o push que toque
      web/**), nunca re-run del mismo*
