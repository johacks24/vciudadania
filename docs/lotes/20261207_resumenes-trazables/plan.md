# Lote 02 — Resúmenes trazables

**Fechas:** 07/12/2026 → · **Tamaño:** ~1 semana · Estado vivo en `docs/apuestas.md`

## Problema

La XV está publicada y validada, pero es un archivo: 2.175 fichas correctas y
frías. Al ciudadano le faltan las **historias** — qué se acordó, quién se puso de
acuerdo con quién, cómo evolucionó cada debate — y las que cuentan los medios no
llevan el enlace a la fuente. La versión ciudadana de las decisiones públicas no
puede ser solo un buscador: tiene que hacer *enamorarse del análisis*.

## Apuesta

Ensayos de datos (visual essays) al estilo de The Pudding: análisis riguroso sobre
la base ya validada + diseño que invita a leer — tipografía fluida, narrativa por
pasos, gráficos generados desde los datos, móvil primero. **Trazabilidad total**:
cada número cita la votación a la que corresponde y su fuente oficial; los gráficos
se generan desde la SQLite validada, nunca se dibujan a mano. Dos entregables:

1. **El análisis general de la XV**: qué es lo más común, cuándo convergen y cuándo
   divergen los grupos, quién se apoya en quién y en qué temas.
2. **La crónica de la regularización**: la traza parlamentaria completa del proceso
   (ILP de la XIV heredada, toma en consideración, PNL, contrapropuestas) y la
   evolución documentada de la postura de cada grupo.

## No-objetivos

Resúmenes por iniciativa con IA y golden set (el extract→redact→verify automático
queda para dentro de la apuesta, no para este lote) · cobertura de medios y redes
sociales (sin fuente licenciada no se publica nada; sin fuente, no se publica) ·
Diario de Sesiones (el discurso literal de tribuna no está en el corpus) · nuevas
fuentes de ingesta · juego (apuesta «Juego de coincidencias») · API pública v1 ·
i18n (decisión registrada: castellano).

## Riesgos de desvío (rabbit holes)

1. **Subestimar el esfuerzo de diseño** — el estilo Pudding son semanas de taller
   por pieza. Mitigación: dos historias **estrechas** sobre un único sistema visual
   reutilizable (tipografía, pasos, SVG generado), no una demo por sección.
2. **Perder la trazabilidad** — cada afirmación citada; mitigación: los números de
   las historias salen de `analisis.py` sobre la SQLite validada, y cada votación
   mencionada enlaza a su ficha.
3. **Neutralidad** — las posturas se describen, no se valoran; sin recomendación de
   voto. Los colores de grupo siguen SOLO en el waffle de la ficha (ADR-0007): en
   las historias, la identidad de grupo va en etiquetas y el color codifica valores
   (escala del acento) o sentidos del voto (recuento), nunca identidad.
4. **Relato sin datos** (opinión disfrazada de análisis) — lo que no está en la
   fuente no se afirma; las interpretaciones se presentan como lectura de lo
   votado, no como valoración.
5. **JavaScript desbocado** — resaltado por scroll con IntersectionObserver (la casa
   ya lo usa) y nada más; sin frameworks; el contenido se lee sin JS.
6. **Determinismo roto** — regenerar no debe alterar los artefactos existentes; las
   historias llevan la fecha de los datos, nunca del build.

## Recorridos de usuario (el «hecho» es el recorrido completo)

1. Abro una historia en el móvil: se lee por pasos, cada gráfico se entiende solo y
   lleva su pie con la fuente y el n de votaciones.
2. Pincho en cualquier votación citada y caigo en su ficha: recuento completo,
   voto por grupo y fuente oficial.
3. Comparto la historia por su enlace; carga limpia y el contenido no depende de
   JavaScript (el JS solo realza la lectura).
4. Al pie encuentro el método, las licencias y las referencias de diseño — los
   medios de los que parte este formato.

## Cuándo está hecho

Las dos historias publicadas en el sitio (móvil primero): el análisis general de la
XV y la regularización; cada afirmación con su enlace a la votación y a la fuente
oficial; suite de tests sin red en verde; `make validar` intacto; determinismo
verificado (regenerar no toca artefactos existentes); referencias de diseño citadas
al pie de cada historia.
