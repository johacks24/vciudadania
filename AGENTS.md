# AGENTS.md — reglas del proyecto

Proyecto: **vCiudadania** — la versión ciudadana de las decisiones públicas (la «v» es
de versión: vParlamento frente a vCiudadania). Trazabilidad de votaciones del Congreso
de los Diputados (España). Cívico, independiente, sin recomendación de voto.

## Idioma y estilo

- Razona internamente en inglés, también durante la fase de thinking.
- Responde SIEMPRE al usuario en castellano.
- Los entregables (código, documentación, commits, nombres de ficheros)  en castellano, con términos técnicos en inglés entre paréntesis cuando el castellano no tiene una buena traducción.
- La interfaz de la aplicación en **castellano**. No hay i18n (decisión registrada en docs/decisiones). No fuerces la traducción. Evita los anglicismos, pero son preferibles los anglicismos a malas traducciones literales.
- Explicaciones: primero qué es, luego para qué sirve aquí, luego el comando exacto.
- **Sin calcos forzados:** concepto explícito en castellano, o término en inglés entre
  paréntesis. Prohibidos: «colina», «conejos», «piteado». Estados de tarea:
  **En exploración / En construcción**. Estados de apuesta: **consideración /
  investigación / desarrollo / producción**.

## Comandos (hacer, no improvisar)

Todo entra por el Makefile: `make setup | ingesta | validar | exportar | test | dev | tail-logs`.
Si un comando falla, no inventes variantes: lee el error, arregla la causa.

## Estructura

- `congreso/` — paquete Python: `fuentes/` (clientes de congreso.es y BOE), `modelo.py`
  (esquemas pydantic), `exportar_sqlite.py`, `exportar_ficha.py`, `cli.py`, `tests/`.
- `web/` — la webapp (la ficha se GENERA con `make exportar`; no edites `web/index.html` a mano).
- `docs/` — `apuestas.md` (índice de apuestas: ÚNICA fuente de verdad de los estados),
  `lotes/` (una carpeta por apuesta: plan.md + tareas.md + notas.md + `informe-<tema>.md`;
  plantilla canónica en `lotes/_plantilla.md`), `decisiones/` (ADR), `metodo/` (público),
  `referencias/` (indice.md público; `_privado/` con originales de terceros, no versionado).

### Convenciones de docs (lecciones de moldeo del 10-11/11/2026)

- Carpetas de apuesta: `yymmdd_<nombre-corto>`. La fecha es la de apertura y no cambia
  nunca. Referencias cruzadas por **nombre corto**, nunca por número o fecha.
- El estado de una apuesta vive **solo** en `docs/apuestas.md`. En `plan.md`: fechas y
  tamaño, no estado. Descripción del índice = qué es (estable), no progreso.
- Nada de una plantilla se omite sin declararlo («No aplica» + porqué).
- Evidencias largas del lote → `informe-<tema>.md`; `notas.md` es el diario del lote.
- Plantilla de apuesta obligatoria: nueva carpeta se crea copiando `lotes/_plantilla.md`.
- `data/` — generada, nunca versionada. `data/raw/` es inmutable: no editar lo descargado.

## Fuentes y trazabilidad (innegociable)

- Fuente primaria: datos abiertos del Congreso (JSON por votación en
  `congreso.es/webpublica/opendata/votaciones/...`) y BOE.
- **Cada dato publicado lleva su enlace a la fuente oficial.** Sin fuente, no se publica.
- Todo recuento se **valida** contra los totales oficiales (`make validar`). Si el
  Congreso dice 172 Sí, la base debe decir 172.
- Los JSON descargados en `data/raw/` son inmutables; la transformación es reproducible.

## Licencias

- Código: AGPL-3.0. Contenidos y datos elaborados: CC BY-SA 4.0 (`LICENSE-CONTENIDOS.md`).
- No commitear originales de terceros (libros, artículos HTML): van en
  `docs/referencias/_privado/` (gitignored). Lo nuestro es el destilado en `indice.md`.

## Cuando algo se rompe: regla 4x4 (Lazar Jovanovic)

Cada peldaño se intenta **UNA vez**; no repitas un peldaño que ya falló.

1. **Reintenta** en la misma sesión (auto-corrección).
2. **Capa de conciencia:** ejecuta `make tail-logs`, lee el error real y pega la salida
   al contexto. El agente no arregla lo que no ve. Esto resuelve casi todo.
3. **Revisor externo** en sesión nueva (subagente u otro modelo): **solo diagnostica,
   no toca código**.
4. **Retrocede** a commits limpios y replantea el prompt: casi siempre el fallo es un
   brief mal planteado.

Después de cada 4x4 resuelto: escribe la lección en «Lecciones» (abajo) como regla
operativa para el agente, no como nota para el humano. El aprendizaje del proyecto
(datos, producto, fuentes) va a `docs/aprender.md`.

## Trato al agente (cultural, de Lazar)

- «Ya está arreglado» no es verdad hasta que los logs o los tests lo confirman.
- Sin broncas al modelo: gasta tokens gestionando el enfado en vez del bug.
- Si algo se rompe, el sospechoso inicial es el brief: corrige el brief.

## Ejecución de tareas

- **Ninguna tarea se ejecuta sin su brief** en `tareas.md` del lote en curso. Los pedidos
  libres solo sirven para explorar; el cambio real siempre nace de una tarea listada.
- Un lote es un **corte vertical** completo (backend → frontend → producción) pero
  **estrecho**: mejor una votación publicada que diez a medias.
- Antes de tocar datos: define primero el esquema (modelo pydantic), después el código.
- Cambios quirúrgicos: cada línea debe trazarse a la tarea. No "mejorar" código ajeno.

## Lecciones (el agente aprende aquí, peldaño 5 del 4x4)

- 2026-11-10 (4x4 nº 1, validación): el primer `make validar` falló en las 20 votaciones
  nominales porque el catálogo de valores de `voto` se escribió de memoria (faltaba
  «No vota»). **Regla: catalogar los valores reales observados en los datos ANTES de
  escribir reglas de validación**; si aparece un valor no catalogado, mirar su
  distribución real antes de asumir que es un error del dato.
- 2026-11-11 (4x4 nº 2, revisión del lote): la plantilla de lote se escribió «de
  memoria» y se omitió la sección de estados de tarea sin declararlo. **Regla: toda
  apuesta nueva se crea copiando `docs/lotes/_plantilla.md`; nada se omite sin
  declararlo («No aplica» + porqué).**
- 2026-11-11 (4x4 nº 3, revisión del lote): el lote 01 existía en dos sitios
  (`apuestas.md` y `lotes/01/plan.md`) y las copias divergieron. **Regla: cada dato
  vive en un único sitio** — el estado de las apuestas solo en `docs/apuestas.md`;
  descripciones estables, nunca progreso duplicado.
- 2026-11-11 (4x4 nº 4, lengua): se usaron calcos del inglés que en castellano no se
  entienden («colina» por hillchart, «conejos» por rabbit holes, «piteado» por
  pitch/ched). **Regla: concepto explícito en castellano o término en inglés entre
  paréntesis; cuando haya duda de traducción, se deja en inglés.**
- 2026-11-11 (4x4 nº 5, credenciales git): el push guiado de B.6 autenticó en silencio
  con la sesión del editor (GIT_ASKPASS de VSCodium) y el llavero volvió a guardar
  `90719580` sin que el humano tecleara nada. **Regla: cuando un paso exija credenciales
  nuevas del humano, (1) verificar cada peldaño contra el estado real (`git credential
  reject` → `security find-internet-password -s github.com` hasta «could not be
  found») y (2) blindar el comando con `env -u GIT_ASKPASS` para que git pida de
  verdad.**
- 2026-11-22 (4x4 nº 6, URLs y tests débiles): `urls_diputados()` construyó URLs rotas
  (una regex con grupo de captura devolvía solo el nombre de fichero) y el test las
  dio por buenas porque asertaba subcadenas («contiene DiputadosActivos__»); el fallo
  real apareció al ejecutar (404). **Regla: cuando un test valide una URL generada,
  la aserción es la URL completa exacta, no subcadenas; y toda regex de extracción se
  contrasta con la descarga real antes de darla por buena.**
- 2026-11-23 (4x4 nº 7, enlaces de fuente rotos): TODOS los enlaces «Fuente oficial»
  de la ficha en producción daban 404 por dos conversiones que `url_desde_ruta` no
  hacía al reconstruir la URL desde nuestra ruta de almacenamiento: el romano del
  depósito (LegXV) en vez del ordinal oficial (Leg15), y la sesión sin ceros
  (Sesion98) en vez de los 3 dígitos oficiales (Sesion098). La verificación del
  lote 00 (D.2) comprobó que los enlaces ESTABAN en la página, no que RESOLVIERAN;
  el primer arreglo solo probó la sesión 202 (3 dígitos naturales) y dejó pasar el
  segundo bicho. Lo destapó el cruce con el CSV de CongresoAbierto (C.3):
  intersección 0 de 2.175. **Regla: todo enlace generado hacia la fuente se verifica
  UNA vez con petición real (HTTP 200) cubriendo cada variante del formato —p. ej.,
  sesión de 1, 2 y 3 dígitos—, nunca con su sola presencia en el HTML; y al
  reconstruir URLs oficiales desde rutas propias, contrastar la reconstrucción con
  la URL real de la fuente.**
- 2026-11-23 (4x4 nº 8, despliegue de Pages): un despliegue falló en
  `deploy-pages` (5xx transitorio) y el «Re-run failed jobs» del MISMO run lo
  empeoró: el run conserva su artefacto `github-pages`, el re-intento sube otro, y
  la acción aborta con «Multiple artifacts named "github-pages"». Además, el texto
  de error de un paso de Actions NO es accesible anónimamente (logs bajo
  autenticación) y el entorno bloquea extraer la credencial del llavero para el
  API. **Regla: el reintento de un despliegue de Pages es un run NUEVO
  (`workflow_dispatch` desde la web de Actions o push que toque `web/**`), nunca
  re-ejecutar el mismo run; y en cuanto las vías anónimas (check-runs, deployments,
  githubstatus) se agoten sin revelar el error, pedir al humano el log del paso
  fallido —lo tiene a un clic en la web de Actions— antes de inventar diagnósticos.**
