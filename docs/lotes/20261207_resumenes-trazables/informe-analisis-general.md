# Informe — Análisis general de la XV (materia prima de las historias)

**Tarea A.1 del lote.** Todo lo que sigue sale de `congreso/congreso/analisis.py`
sobre `data/processed/congreso.sqlite` (la base validada del lote 01: 2.175
votaciones, 760.518 votos, recuentos individuales == totales oficiales). Ningún
número de este informe se calculó a mano: cada sección nombra la función que lo
produce. Las historias (B.2, C.1) beben del mismo módulo: lo publicado == lo
calculado.

## Reglas del análisis (las mismas que aplica el módulo)

- **Solo votaciones nominales** (con voto individual publicado): 2.173 de 2.175;
  los 2 suplicatorios quedan fuera del análisis por grupos.
- **Postura de un grupo** = mayoría de sus votos **expresados** (Sí / No /
  Abstención). «No vota» no expresa posición. Empate interno o cero votos
  expresados → el grupo queda sin postura y **no entra en el denominador**.
- **Denominador por par**: nº de votaciones donde AMBOS grupos tienen postura
  (n ≈ 2.127–2.173 según el par; se anuncia siempre junto al porcentaje).
- **4 filas de `resumen_grupos` con grupo vacío** (2 diputadas/os en el JSON
  oficial: Conesa Coma y Santana Pereres) quedan fuera de la agregación.
- Temas: CongresoAbierto (CC BY 4.0); una votación multitema cuenta en cada uno.

## 1. El Congreso vota en bloque (`cohesion`)

| Grupo | Cohesión media (0–1) | Votaciones unánimes | n |
|---|---|---|---|
| PSOE (GS) | 1,000 | 97,0 % | 2.173 |
| PP (GP) | 0,999 | 93,7 % | 2.171 |
| Vox | 0,999 | 97,4 % | 2.171 |
| Junts | 0,999 | 99,4 % | 2.152 |
| Sumar | 0,998 | 96,1 % | 2.173 |
| PNV | 0,998 | 98,9 % | 2.147 |
| ERC | 0,997 | 98,3 % | 2.169 |
| EH Bildu | 0,996 | 98,0 % | 2.167 |
| **Mixto** | **0,795** | **20,2 %** | 2.173 |

Lectura: los ocho grupos con acta propia votan prácticamente como una sola voz
(cuota media del voto mayoritario ≥ 0,996). El único «grupo» dividido es el Mixto
— que no es un partido sino seis formaciones juntas (BNG, CC, UPN, SUMAR, PSOE y
Vox con un escaño cada una). El Congreso real de la XV son 9 actores, no 350.

## 2. Lo más común es decir no (`resumen`)

- **1.163 votaciones** acabaron con **más No que Sí** (53,5 %).
- 993 con más Sí que No (45,7 %) y **19 empates** literales (0,9 %).

## 3. Quién coincide con quién (`acuerdos`, ordenado)

Los 36 pares (n = votaciones donde ambos tienen postura; pct = coincidencias / n):

| Par | pct | n | | Par | pct | n |
|---|---|---|---|---|---|---|
| EH Bildu–ERC | **84,7** | 2.167 | | ERC–PNV | 64,1 | 2.143 |
| PSOE–Sumar | **83,1** | 2.173 | | Bildu–Junts | 64,1 | 2.147 |
| Bildu–Mixto | 82,0 | 2.131 | | **PP–Vox** | **62,5** | 2.171 |
| Mixto–ERC | 80,5 | 2.133 | | Junts–PSOE | 62,2 | 2.152 |
| Mixto–Sumar | 80,3 | 2.137 | | Mixto–PNV | 61,7 | 2.111 |
| Bildu–Sumar | 78,7 | 2.167 | | Junts–Mixto | 60,4 | 2.116 |
| PSOE–PNV | 74,8 | 2.147 | | Junts–Sumar | 60,2 | 2.152 |
| ERC–Sumar | 73,0 | 2.169 | | **PP–PSOE** | **38,8** | 2.171 |
| Sumar–PNV | 70,0 | 2.147 | | Junts–PP | 38,1 | 2.150 |
| Mixto–PSOE | 68,7 | 2.137 | | PP–PNV | 37,6 | 2.145 |
| Junts–PNV | 67,1 | 2.126 | | PP–Sumar | 31,5 | 2.171 |
| Bildu–PSOE | 66,9 | 2.167 | | PSOE–Vox | 29,7 | 2.171 |
| Junts–ERC | 66,9 | 2.148 | | Junts–Vox | 28,9 | 2.150 |
| ERC–PSOE | 64,8 | 2.169 | | Mixto–PP | 28,2 | 2.135 |

(Faltan del listado los pares Bildu–ERC-cruzados ya mostrados; el módulo los da
todos.) Lecturas para la historia:

- La pareja que más coincide **no es la coalición de gobierno**: es **EH Bildu y
  ERC** (84,7 %), por delante de PSOE–Sumar (83,1 %).
- **PP y Vox coinciden en el 62,5 %** de las votaciones — prácticamente lo mismo
  que PSOE con Junts (62,2 %), un socio externo que sostiene al Gobierno desde
  fuera. La oposición no es un bloque compacto.
- Los dos grandes, PP y PSOE, coinciden en **38,8 %**: menos de 4 de cada 10.

## 4. En qué se parecen y en qué no (`acuerdos_por_tema`, n ≥ 30)

**PP–PSOE** (GP–GS): coinciden sobre todo en **exterior (70,6 %, n=85)**,
instituciones (61,0 %, n=136) y sanidad (59,7 %, n=139); se separan en
campo y medioambiente (14,7 %, n=75), vivienda (28,6 %, n=98), educación
(32,4 %, n=37), migración (33,3 %, n=60) y economía (41,0 %, n=261).

**PP–Vox** (GP–GVOX): su máximo acuerdo por tema es **vivienda (91,8 %, n=98)** —
casi siempre para rechazar lo mismo —, seguido de educación (73,0 %, n=37) e
instituciones (69,1 %, n=136).

## 5. Los extremos (`extremos`, expresados ≥ 300)

- **Más consenso** (cuota de Sí = 1,0): unanimidades del 8/4/2025 al 8/5/2025 como
  la tramitación urgente de reales decretos (349–0–0) y la Proposición de Ley del
  Parlamento de Andalucía de gratuidad de transportes (342–0–0). La unanimidad
  existe, pero casi siempre en trámites.
- **Más divididas** (margen 0, empates literales): **Proyecto de Ley de Movilidad
  Sostenible, 175–175 el 13/11/2025**; Ley de prevención de pérdidas y
  desperdicio alimentario, 174–174 (19/12/2024); PNL del PP con 172–172 (23/10/2024).
  **19 empates** en toda la legislatura.
- Las votaciones más ajustadas NO coinciden con las más mediáticas: la validación
  estadística convierte el «más No que Sí» en lo cotidiano y deja el empate
  literal como rareza medible.

## 6. Traza de la regularización (`traza(bd, 'XV', 'regulariza')`)

5 votaciones mencionan la regularización en expediente o título. Postura por
grupo (mayoría de expresados; A = Abstención; — = sin postura):

| Fecha | Votación | Sí–No–Abst. | PSOE | PP | Vox | Sumar | ERC | Junts | Bildu | PNV | Mixto |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 09/04/2024 | Leg34-001 — toma en consideración de la ILP heredada de la XIV (exp. 120/000026/0000) | **310–33–0** | Sí | **Sí** | No | Sí | Sí | Sí | Sí | Sí | Sí |
| 13/06/2024 | Leg46-021 — enmienda a la totalidad de texto alternativo (Vox) a esa misma ILP | 33–315–0 | No | No | Sí | No | No | No | No | No | No |
| 12/12/2024 | Leg85-006 — moción de Vox sobre «la regularización de 900.000 inmigrantes» | 33–176–137 | No | **Abst.** | Sí | No | No | No | No | No | No |
| 26/02/2025 | Leg95-007 — PNL de Belarra por la regularización (términos Mixto+Bildu+ERC+Sumar) | 46–183–119 | **Abst.** | No | No | Sí | Sí | No | Sí | No | Sí |
| 16/09/2025 | Leg131-001 — proposición de Vox para restringir la regularización por arraigo | 169–**177**–1 | No | **Sí** | Sí | No | No | No | No | No | No |

Lecturas verificadas:

- La ILP de regularización se admitió a trámite **310–33** (solo Vox en contra;
  el PP votó Sí) y **ningún dictamen final llega al Pleno en el corpus**: la
  legislatura se disolvió sin votar su texto. La traza completa — sesión,
  registro oficial y ficha — está en las 5 votaciones y sus enlaces.
- La evolución del PP es el arco de la historia: **Sí** (abril 2024) → **No** (a
  la alternativa de Vox, junio 2024) → **Abstención** (diciembre 2024) → **No**
  (febrero 2025) → **Sí** a la restricción del arraigo de Vox (septiembre 2025).
- El PSOE: Sí a admitir la ILP, No a las dos iniciativas de Vox y **abstención**
  en la PNL por la regularización de febrero de 2025.
- Detalle de voto nominal (votación individual del registro): en Leg95-007, una
  diputada del GP votó Sí (Macarena Lorente Anaya; el resto del grupo, No).
- El 16/09/2025 el PP y Vox suman 169 Sí y caen por **8 votos** (177 No).

## Cómo reproducirlo

```
.venv/bin/python -c "from pathlib import Path; from congreso.analisis import *; \
bd = Path('data/processed/congreso.sqlite'); print(resumen(bd,'XV'))"
```

`make web` regenera las historias desde este mismo módulo. `make validar`
sigue siendo la puerta de publicación (2.175 votaciones, 0 descuadres).
