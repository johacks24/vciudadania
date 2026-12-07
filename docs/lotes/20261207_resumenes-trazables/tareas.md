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

- [ ] B.1 Sistema visual de las historias: plantilla común generada (tipografía
      fluida system-ui, narrativa por pasos, gráficos SVG en línea generados desde
      los datos, pie con fuente y n, resaltado mínimo con IntersectionObserver),
      sin frameworks, 375 px primero, sin colores de grupo (ADR-0007)
- [ ] B.2 Historia 1 «La geografía del acuerdo» (título de trabajo): qué es lo más
      común en la XV, quién coincide con quién, en qué temas sí y en cuáles no,
      los extremos de consenso y división — cada votación citada enlaza a su ficha

## Scope C — Historia 2 (la regularización)

- [ ] C.1 Historia 2 «El expediente de la regularización» (título de trabajo): la
      ILP heredada de la XIV (310–33 en su toma en consideración), la cadena de
      votaciones hasta el rechazo por 8 votos (169–177), la evolución documentada
      de la postura de cada grupo (PP, PSOE, Sumar, socios, Vox) y el final en
      comisión — todo desde el corpus oficial, cada votación a su ficha

## Scope D — Producción y cierre

- [ ] D.1 Tests sin red: análisis con fixture real (acuerdos, cohesión, traza de
      regularización), HTML de las historias con elementos completos (lección 4x4
      nº 6), determinismo (regenerar no altera artefactos existentes) y
      `make validar` re-verificado
- [ ] D.2 Enlace desde la portada a las historias, `web/README.md` actualizado,
      referencias de diseño al pie (medios consultados), despliegue Pages
      verificado con peticiones reales (run nuevo si falla, nunca re-run:
      lección 4x4 nº 8)
