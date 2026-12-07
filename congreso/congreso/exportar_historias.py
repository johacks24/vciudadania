"""Historias: ensayos de datos generados desde la base validada (lote 02).

El formato nace de la tradición de los ensayos visuales — la referencia explícita
del lote es The Pudding (notas.md): análisis primero, diseño que invita a leer,
móvil primero. Decisiones que gobiernan este módulo:

- **Trazabilidad total:** cada número sale de `analisis.py` (la base validada del
  lote 01); cada votación citada enlaza a su ficha (`votacion/<id>.html`) y cada
  votación de las historias lleva su enlace al registro oficial. Sin fuente, no
  se publica.
- **Neutralidad (docs/diseno.md):** las posturas se describen, no se valoran; no
  hay recomendación de voto. El color NO codifica identidad de grupo (ADR-0007:
  eso vive solo en el waffle de la ficha): codifica valores (escala de azules del
  acento) o sentidos del voto como recuento (Sí/No/Abstención).
- **Mejora progresiva:** el contenido es HTML estático y se lee entero sin
  JavaScript; el JS solo añade el revelado suave de las figuras al entrar en
  pantalla (IntersectionObserver, ya patrón de la casa). Sin frameworks.
- **Determinismo:** nada de fechas de build; regenerar produce bytes idénticos.
"""

from __future__ import annotations

import html
import sqlite3
from pathlib import Path

from . import analisis
from .exportar_datos import CITA_NUESTRA
from .exportar_ficha import GRUPOS
from .fuentes.congresoabierto import CITA as CITA_CONGRESOABIERTO

CITA_BOCG_ILP = (
    "Congreso de los Diputados, Boletín Oficial de las Cortes Generales, "
    "BOCG-14-B-330-1 (21/02/2023)"
)
URL_BOCG_ILP = (
    "https://www.congreso.es/public_oficiales/L14/CONG/BOCG/B/BOCG-14-B-330-1.PDF"
)

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre",
]
MESES_CORTOS = [m[:3] for m in MESES]


def _esc(s) -> str:
    return html.escape(str(s))


def _fmt(n: int) -> str:
    """2175 → '2.175' (separador de miles español)."""
    return f"{n:,}".replace(",", ".")


def _pct(x: float) -> str:
    """84.7 → '84,7'."""
    return f"{x:.1f}".replace(".", ",")


def _orden_fecha(fecha: str) -> int:
    """'9/4/2024' (D/M/AAAA de la fuente) → 20240409."""
    d, m, a = fecha.split("/")
    return int(f"{a}{int(m):02d}{int(d):02d}")


def _fecha_larga(f: str) -> str:
    d, m, a = f.split("/")
    return f"{int(d)} de {MESES[int(m) - 1]} de {a}"


def _fecha_corta(f: str) -> str:
    """'16/9/2025' → 'sep 25' (cabeceras compactas de la retícula)."""
    d, m, a = f.split("/")
    return f"{MESES_CORTOS[int(m) - 1]} {a[2:]}"


def _sigla(codigo: str) -> str:
    return GRUPOS.get(codigo, (codigo, codigo, ""))[0]


def _nombre(codigo: str) -> str:
    return GRUPOS.get(codigo, (codigo, codigo, ""))[1]


def _en_prosa(nombre: str) -> str:
    """'Lorente Anaya, Macarena' → 'Macarena Lorente Anaya' (prosa ciudadana)."""
    if "," in nombre:
        apellido, resto = nombre.split(",", 1)
        return f"{resto.strip()} {apellido.strip()}"
    return nombre


def _enlace_ficha(vid: str) -> str:
    """Desde web/historias/ a la ficha de la votación."""
    return f"../votacion/{_esc(vid)}.html"


def _pct_par(acuerdos: list[dict], a: str, b: str) -> dict:
    """Busca la medición del par (a, b) en cualquier orden."""
    for x in acuerdos:
        if {x["a"], x["b"]} == {a, b}:
            return x
    raise KeyError(f"par no medido: {a}–{b}")


# ---------------------------------------------------------------------------
# Sistema visual (compartido por las dos historias)
# ---------------------------------------------------------------------------

CSS = """
:root{color-scheme:light;
  --tinta:#111; --sec:#555; --linea:#e5e7eb; --fondo-suave:#f8fafc;
  --acento:#2563eb;
  --si:#16a34a; --no:#dc2626; --abst:#9ca3af; --novota:#d1d5db;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font:18px/1.7 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  color:var(--tinta);background:#fff;-webkit-text-size-adjust:100%}
.hoja{max-width:720px;margin:0 auto;padding:0 20px}
.salto{position:absolute;left:-9999px}
.salto:focus{left:20px;top:20px;background:#fff;padding:8px 12px;z-index:9}
.cabecera{padding:52px 0 6px}
.kicker{font-size:13px;letter-spacing:.1em;text-transform:uppercase;
  color:var(--acento);margin:0 0 16px;font-weight:700}
.kicker a{color:inherit;text-decoration:none}
h1{font-size:clamp(37px,9vw,62px);line-height:1.06;margin:0 0 18px;
  font-weight:800;letter-spacing:-.02em}
.entrada{font-size:clamp(19px,4.6vw,23px);line-height:1.5;color:#333;
  margin:0 0 18px;max-width:32em}
.meta{font-size:14px;color:var(--sec);margin:0}
.meta b{color:var(--tinta);font-weight:600}
.paso{border-top:1px solid var(--linea);padding:30px 0 6px;margin:0}
.num-paso{font-size:13px;font-weight:700;letter-spacing:.14em;
  color:var(--acento);margin:0 0 8px}
.paso h2{font-size:clamp(24px,6vw,33px);line-height:1.15;margin:0 0 14px;
  font-weight:750;letter-spacing:-.01em}
.paso p{margin:0 0 16px}
.cifra{font-size:clamp(34px,8vw,50px);font-weight:800;line-height:1.05;
  margin:6px 0 10px;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.cifra small{font-size:.42em;font-weight:600;color:var(--sec);letter-spacing:0}
a{color:var(--acento)}
blockquote{margin:18px 0;padding:14px 18px;border-left:3px solid var(--acento);
  background:var(--fondo-suave);color:#333;font-size:16.5px;line-height:1.6}
blockquote .quien{display:block;font-size:13px;color:var(--sec);margin-top:8px}
.enlaces{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}
.enlaces a{display:inline-block;padding:8px 14px;border:1px solid var(--linea);
  border-radius:999px;font-size:14px;text-decoration:none;color:var(--tinta)}
.enlaces a:hover,.enlaces a:focus{border-color:var(--acento)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0}
.chip{display:inline-flex;align-items:center;gap:7px;border:1px solid var(--linea);
  border-radius:8px;padding:5px 10px;font-size:13.5px;white-space:nowrap}
.chip i{width:10px;height:10px;border-radius:3px;flex:none}
.chip b{font-weight:600}
.i-si{background:var(--si)} .i-no{background:var(--no)}
.i-abst{background:var(--abst)} .i-nada{background:#fff;border:1px solid var(--linea)}
figure{margin:20px 0 24px;padding:0}
.figura svg{width:100%;height:auto;display:block}
figcaption{font-size:13.5px;color:var(--sec);line-height:1.55;margin-top:10px;
  border-top:1px solid var(--linea);padding-top:10px}
.p-si{fill:var(--si)} .p-no{fill:var(--no)} .p-e{fill:var(--novota)}
footer{border-top:1px solid var(--linea);margin-top:44px;padding:26px 0 60px;
  font-size:14px;color:var(--sec)}
footer h2{font-size:16px;color:var(--tinta);margin:24px 0 8px}
footer p{margin:0 0 10px;line-height:1.6}
footer ul{margin:0 0 14px;padding-left:20px}
footer li{margin:5px 0;line-height:1.5}
footer a{color:var(--acento)}
/* revelado: mejora progresiva — sin JS, todo visible */
.js .paso .figura{opacity:0;transform:translateY(14px);
  transition:opacity .55s ease,transform .55s ease}
.js .paso.revelado .figura{opacity:1;transform:none}
@media (prefers-reduced-motion: reduce){
  .js .paso .figura{opacity:1;transform:none;transition:none}}
"""

JS = """
(function(){
  document.documentElement.classList.add('js');
  if (!('IntersectionObserver' in window)) return;
  var obs = new IntersectionObserver(function(es){
    es.forEach(function(e){
      if (e.isIntersecting){ e.target.classList.add('revelado'); obs.unobserve(e.target); }
    });
  }, {rootMargin:'0px 0px -12% 0px', threshold:.1});
  document.querySelectorAll('.paso').forEach(function(p){ obs.observe(p); });
})();
"""

PLANTILLA = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo} — vCiudadania</title>
<meta name="description" content="{descripcion}">
<style>{css}</style>
</head>
<body>
<a class="salto" href="#contenido">Saltar al contenido</a>
<div class="hoja">
<header class="cabecera">
<p class="kicker"><a href="../index.html">vCiudadania</a> · Ensayo de datos</p>
<h1>{titulo}</h1>
<p class="entrada">{entrada}</p>
<p class="meta">{meta}</p>
</header>
<main id="contenido">
{pasos}
</main>
<footer>
{pie}
</footer>
</div>
<script>{js}</script>
</body>
</html>"""


def _paso(numero: str, titulo: str, cuerpo: str, figura: str = "", pie: str = "") -> str:
    fig = (
        f'<figure class="figura">{figura}<figcaption>{pie}</figcaption></figure>'
        if figura
        else ""
    )
    return (
        f'<section class="paso" id="paso-{numero}">\n'
        f'<p class="num-paso">{numero}</p>\n<h2>{_esc(titulo)}</h2>\n'
        f"{cuerpo}\n{fig}\n</section>\n"
    )


# ---------------------------------------------------------------------------
# Gráficos SVG (generados desde los datos; sin librerías)
# ---------------------------------------------------------------------------

def _svg_barras(filas: list[tuple[str, float, bool]], etiqueta_larga: bool = False) -> str:
    """Barras horizontales (escala 0–100). `filas`: (etiqueta, valor, destacado)."""
    etiqueta_w = 150 if etiqueta_larga else 96
    paso_y, alto_barra, margen_sup = 38, 22, 4
    ancho, alto = 700, margen_sup + paso_y * len(filas) + 2
    x0 = etiqueta_w + 8
    max_barra = ancho - x0 - 64
    partes = [f'<svg viewBox="0 0 {ancho} {alto}" role="img" aria-hidden="true">']
    for i, (etiqueta, valor, destacado) in enumerate(filas):
        y = margen_sup + i * paso_y
        partes += [
            f'<text x="{etiqueta_w}" y="{y + 16}" text-anchor="end" '
            f'font-size="15" fill="#111">{_esc(etiqueta)}</text>',
            f'<rect x="{x0}" y="{y}" width="{max_barra}" height="{alto_barra}" '
            f'rx="4" fill="#f1f5f9"/>',
            f'<rect x="{x0}" y="{y}" width="{max_barra * valor / 100:.1f}" '
            f'height="{alto_barra}" rx="4" '
            f'fill="{"#2563eb" if destacado else "#93c5fd"}"/>',
            f'<text x="{x0 + max_barra + 8}" y="{y + 16}" font-size="14" '
            f'font-weight="600" fill="#111">{_pct(valor)}</text>',
        ]
    partes.append("</svg>")
    return "".join(partes)


def _escala_azul(pct: float) -> str:
    """Escala secuencial del acento para la matriz (codifica valor, no identidad)."""
    if pct >= 84:
        return "#2563eb"
    if pct >= 72:
        return "#60a5fa"
    if pct >= 60:
        return "#93c5fd"
    if pct >= 45:
        return "#bfdbfe"
    if pct >= 30:
        return "#dbeafe"
    return "#eff6ff"


def _svg_matriz(orden: list[str], acuerdos: list[dict]) -> str:
    """Retícula n×n de coincidencia por par (azul más oscuro = más acuerdo)."""
    lado, margen_sup, margen_izq = 52, 58, 92
    n = len(orden)
    ancho = margen_izq + n * lado + 6
    alto = margen_sup + n * lado + 6
    partes = [
        f'<svg viewBox="0 0 {ancho} {alto}" role="img" '
        f'aria-label="Matriz de coincidencia entre los grupos de la XV">'
    ]
    for j, g in enumerate(orden):
        x = margen_izq + j * lado + lado - 10
        partes.append(
            f'<text x="{x}" y="{margen_sup - 8}" font-size="14" fill="#555" '
            f'text-anchor="start" transform="rotate(-60 {x} {margen_sup - 8})">'
            f"{_esc(_sigla(g))}</text>"
        )
    for i, ga in enumerate(orden):
        y = margen_sup + i * lado
        partes.append(
            f'<text x="{margen_izq - 8}" y="{y + 30}" font-size="14" fill="#111" '
            f'text-anchor="end">{_esc(_sigla(ga))}</text>'
        )
        for j, gb in enumerate(orden):
            x = margen_izq + j * lado
            if ga == gb:
                partes.append(
                    f'<rect x="{x}" y="{y}" width="{lado - 4}" height="{lado - 4}" '
                    f'fill="#f8fafc" stroke="#e5e7eb"/>'
                )
                continue
            m = _pct_par(acuerdos, ga, gb)
            oscuro = m["pct"] >= 72
            partes += [
                f'<rect x="{x}" y="{y}" width="{lado - 4}" height="{lado - 4}" '
                f'fill="{_escala_azul(m["pct"])}"><title>{_esc(_sigla(ga))}–'
                f"{_esc(_sigla(gb))}: {_pct(m['pct'])}&nbsp;% de coincidencia "
                f"(n={_fmt(m['n'])})</title></rect>",
                f'<text x="{x + (lado - 4) / 2:.0f}" y="{y + 30}" font-size="13" '
                f'text-anchor="middle" font-weight="600" '
                f'fill="{"#fff" if oscuro else "#1f2937"}">{round(m["pct"])}</text>',
            ]
    partes.append("</svg>")
    return "".join(partes)


def _svg_puntos(vots: list[dict]) -> str:
    """Un punto por votación, de la más antigua (arriba) a la más reciente (abajo)."""
    cols = 87
    lado, paso = 6, 8
    filas = (len(vots) + cols - 1) // cols
    partes = [
        f'<svg viewBox="0 0 {cols * paso} {filas * paso}" role="img" '
        f'aria-label="{_fmt(len(vots))} votaciones clasificadas por resultado">'
    ]
    for i, v in enumerate(vots):
        x, y = (i % cols) * paso, (i // cols) * paso
        clase = "p-si" if v["si"] > v["no"] else ("p-no" if v["no"] > v["si"] else "p-e")
        partes.append(
            f'<rect class="{clase}" x="{x}" y="{y}" width="{lado}" height="{lado}" '
            f'rx="1.5"><title>{_esc(v["fecha"])} · {_esc(v["expediente"])} · '
            f"Sí {v['si']} · No {v['no']} · Abst. {v['abst']}</title></rect>"
        )
    partes.append("</svg>")
    return "".join(partes)


def _svg_posturas(cabeceras: list[str], filas: list[tuple[str, list[str | None]]]) -> str:
    """Retícula grupos × votaciones: la postura de cada grupo en cada votación."""
    celda, alto_celda, margen_izq, margen_sup = 96, 34, 62, 46
    n = len(cabeceras)
    ancho = margen_izq + n * celda + 2
    alto = margen_sup + len(filas) * alto_celda + 2
    colores = {"Sí": "var(--si)", "No": "var(--no)", "Abstención": "var(--abst)"}
    partes = [
        f'<svg viewBox="0 0 {ancho} {alto}" role="img" '
        f'aria-label="Postura de cada grupo en cada votación de la traza">'
    ]
    for j, cab in enumerate(cabeceras):
        x = margen_izq + j * celda + (celda - 4) / 2
        partes.append(
            f'<text x="{x:.0f}" y="{margen_sup - 16}" font-size="13" fill="#555" '
            f'text-anchor="middle">{_esc(cab)}</text>'
        )
    for i, (sigla, posturas) in enumerate(filas):
        y = margen_sup + i * alto_celda
        partes.append(
            f'<text x="{margen_izq - 8}" y="{y + 22}" font-size="14" fill="#111" '
            f'text-anchor="end">{_esc(sigla)}</text>'
        )
        for j, p in enumerate(posturas):
            x = margen_izq + j * celda
            cx = x + (celda - 4) / 2
            if p is None:
                partes.append(
                    f'<rect x="{x}" y="{y}" width="{celda - 4}" '
                    f'height="{alto_celda - 4}" rx="6" fill="#fff" '
                    f'stroke="#e5e7eb"/>'
                    f'<text x="{cx:.0f}" y="{y + 21}" font-size="12" '
                    f'text-anchor="middle" fill="#9ca3af">—</text>'
                )
                continue
            claro = p == "Abstención"
            partes.append(
                f'<rect x="{x}" y="{y}" width="{celda - 4}" '
                f'height="{alto_celda - 4}" rx="6" fill="{colores[p]}"/>'
                f'<text x="{cx:.0f}" y="{y + 21}" font-size="12" font-weight="600" '
                f'text-anchor="middle" fill="{"#111" if claro else "#fff"}">'
                f"{_esc(p if p != 'Abstención' else 'Abst.')}</text>"
            )
    partes.append("</svg>")
    return "".join(partes)


def _chips(votacion: dict, orden: list[str]) -> str:
    """Fichas (chips) con la postura de cada grupo en una votación."""
    clases = {"Sí": "i-si", "No": "i-no", "Abstención": "i-abst", None: "i-nada"}
    textos = {"Sí": "Sí", "No": "No", "Abstención": "Abst.", None: "sin postura"}
    chips = []
    for g in orden:
        d = votacion["grupos"].get(g)
        p = d["postura"] if d else None
        chips.append(
            f'<span class="chip"><i class="{clases[p]}"></i>{_esc(_sigla(g))} · '
            f"<b>{textos[p]}</b></span>"
        )
    return f'<div class="chips">{"".join(chips)}</div>'


def _enlaces(v: dict) -> str:
    return (
        '<div class="enlaces">'
        f'<a href="{_enlace_ficha(v["id"])}">Ver la ficha con el voto de cada '
        f"diputado</a>"
        f'<a href="{_esc(v["fuente"])}">Registro oficial (congreso.es)</a>'
        "</div>"
    )


# ---------------------------------------------------------------------------
# Pie común (método, fuentes, referencias de diseño, licencias)
# ---------------------------------------------------------------------------

REFERENCIAS_DISeno = """
<h2>Referencias de diseño</h2>
<p>Este ensayo nace de una tradición: la de los medios que cuentan historias con
datos y cuidan el diseño tanto como el texto. Referencias consultadas — y
recomendadas:</p>
<ul>
<li><a href="https://pudding.cool/">The Pudding</a> — el formato del ensayo visual;
en concreto su pieza sobre la cobertura de la WNBA en Fox News (nov. de 2026) como
referencia de narrativa por pasos.</li>
<li><a href="https://www.nytimes.com/section/upshot">The New York Times (The Upshot y
Graphics)</a> — gráficos interactivos con rigurosidad.</li>
<li><a href="https://www.reuters.com/graphics/">Reuters Graphics</a>.</li>
<li><a href="https://www.bloomberg.com/graphics/">Bloomberg Graphics</a> y
<a href="https://www.economist.com/graphic-detail">The Economist (Graphic Detail)</a>.</li>
<li><a href="https://www.wsj.com/news/types/graphics">The Wall Street Journal</a> y
<a href="https://www.washingtonpost.com/graphics/">The Washington Post</a>.</li>
<li><a href="https://www.propublica.org/">ProPublica</a>.</li>
<li><a href="https://multimedia.scmp.com/infographic/">South China Morning Post</a>.</li>
<li><a href="https://divergente.pt/">Divergente</a> (Portugal) — ensayo visual en
portugués premiado por la Online News Association.</li>
<li>En castellano: <a href="https://civio.es/">Civio</a>,
<a href="https://maldita.es/malditodato">Maldito Dato (Maldita.es)</a> y
<a href="https://www.eldiario.es/datos/">elDiario.es (Datos)</a>.</li>
</ul>
"""


def _pie(fuentes: str, con_temas: bool = False) -> str:
    temas = (
        f"<li>Temas por votación: {CITA_CONGRESOABIERTO} · CC BY 4.0.</li>"
        if con_temas
        else ""
    )
    return f"""
<h2>Método</h2>
<p>Cada número sale de la base de datos de vCiudadania — recuentos nominales
validados contra los totales oficiales, votación a votación. La «postura» de un
grupo es la mayoría de sus votos expresados (Sí/No/Abstención); los empates
internos dejan al grupo sin postura y fuera del denominador. Las votaciones sin
voto individual publicado quedan fuera del análisis por grupos. Las diputadas/os
con grupo vacío en el registro oficial quedan fuera de la agregación por grupo.
Cómo se hace y sus límites:
<a href="https://github.com/johacks24/vciudadania/blob/main/docs/metodo/metodo.md">docs/metodo/metodo.md</a>.</p>
<h2>Fuentes</h2>
<ul>
<li><a href="https://www.congreso.es/es/opendata">Datos abiertos del Congreso de los
Diputados</a> — la fuente primaria: cada votación citada enlaza su registro
oficial.</li>
{fuentes}
{temas}
</ul>
{REFERENCIAS_DISeno}
<h2>Licencias y cita</h2>
<p>Contenidos y datos elaborados: {CITA_NUESTRA} · CC BY-SA 4.0. El análisis y el
diseño son de vCiudadania; los datos, del Congreso de los Diputados.</p>
<p><b>Neutralidad:</b> aquí se describen votaciones y posturas; no se valora ni se
recomienda votar a nadie. La valoración es tuya.</p>
"""


# ---------------------------------------------------------------------------
# Consulta local (solo lo que las historias necesitan del detalle)
# ---------------------------------------------------------------------------

def _votaciones_ordenadas(bd: Path, legislatura: str) -> list[dict]:
    """Todas las votaciones, de la más antigua a la más reciente (para los puntos)."""
    con = sqlite3.connect(bd)
    con.row_factory = sqlite3.Row
    filas = con.execute(
        "SELECT id, fecha, sesion, numero, texto_expediente, afavor, en_contra,"
        " abstenciones FROM votaciones WHERE legislatura = ?",
        (legislatura,),
    ).fetchall()
    con.close()
    vots = [
        {
            "id": f["id"], "fecha": f["fecha"], "expediente": f["texto_expediente"],
            "si": f["afavor"], "no": f["en_contra"], "abst": f["abstenciones"],
        }
        for f in filas
    ]
    vots.sort(key=lambda v: (_orden_fecha(v["fecha"]),))
    return vots


def _formaciones_mixto(bd: Path) -> str:
    """Formaciones dentro del Grupo Mixto, medido en la tabla de diputados."""
    con = sqlite3.connect(bd)
    con.row_factory = sqlite3.Row
    filas = con.execute(
        "SELECT formacion, COUNT(*) AS n FROM diputados"
        " WHERE grupo = ? GROUP BY formacion ORDER BY n DESC, formacion",
        (_nombre("GMx"),),
    ).fetchall()
    con.close()
    if not filas:
        raise ValueError("la tabla de diputados no tiene Grupo Mixto (¿falta `make diputados`?)")
    nombres = [f"{f['formacion']} ({f['n']})" for f in filas]
    if len(nombres) == 1:
        return nombres[0]
    return ", ".join(nombres[:-1]) + " y " + nombres[-1]


TEMAS_PROSA = {
    "transporte": "el transporte",
    "economia": "la economía",
    "justicia": "la justicia",
    "trabajo": "el trabajo",
    "sanidad": "la sanidad",
    "instituciones": "las instituciones",
    "igualdad": "la igualdad",
    "territorio": "el territorio",
    "vivienda": "la vivienda",
    "exterior": "la política exterior",
    "campo-medioambiente": "el campo y el medioambiente",
    "migracion": "la migración",
    "educacion": "la educación",
    "defensa": "la defensa",
    "otros": "otros asuntos",
}


def _tema_prosa(tema: str) -> str:
    """Clave cruda de CongresoAbierto → castellano ciudadano (fallback: la clave)."""
    return TEMAS_PROSA.get(tema, tema)


# ---------------------------------------------------------------------------
# Historia 1 — La geografía del acuerdo
# ---------------------------------------------------------------------------

def historia_1(bd: Path, destino: Path, legislatura: str) -> Path:
    res = analisis.resumen(bd, legislatura)
    primera, ultima = analisis.extremos_fecha(bd, legislatura)
    orden = analisis.grupos_ordenados(bd, legislatura)
    ac = analisis.acuerdos(bd, legislatura)
    coh = analisis.cohesion(bd, legislatura)
    ext = analisis.extremos(bd, legislatura)
    por_tema = analisis.acuerdos_por_tema(bd, legislatura)

    total = res["votaciones"]
    pct_no = _pct(100 * res["mas_no"] / total)

    pares_pp_psoe = sorted(
        [
            (tema, x["pct"], x["n"])
            for tema, lista in por_tema.items()
            for x in lista
            if {x["a"], x["b"]} == {"GP", "GS"}
        ],
        key=lambda t: -t[1],
    )
    por_tema_pp_psoe = {tema: (pct, n) for tema, pct, n in pares_pp_psoe}

    gs = _pct_par(ac, "GS", "GSUMAR")
    gp_vox = _pct_par(ac, "GP", "GVOX")
    bildu_erc = _pct_par(ac, "GEH Bildu", "GR")
    gs_junts = _pct_par(ac, "GS", "GJxCAT")
    gs_gp = _pct_par(ac, "GS", "GP")
    mov = ext["divididas"][0] if ext["divididas"] else None
    detalle_mov = ""
    if mov:
        detalle_mov = (
            f" La de menos margen: {_esc(mov['expediente'].rstrip('.'))}, "
            f"que el {_fecha_larga(mov['fecha'])} acabó "
            f"<b>{mov['si']}–{mov['no']}</b>"
            + (" y no prosperó" if mov["si"] <= mov["no"] else "")
            + f'. <a href="{_enlace_ficha(mov["id"])}">Su ficha, voto a voto</a>'
        )
    mixto = next(c for c in coh if c["grupo"] == "GMx")

    pasos = ""

    # 01 · cohesión ────────────────────────────────────────────────────────
    filas_coh = [(_sigla(c["grupo"]), c["media"] * 100, c["grupo"] == "GMx") for c in coh]
    en_bloque = [c for c in coh if c["media"] >= 0.99]
    cuerpo = (
        f"<p>En el papel, la {legislatura} son 350 escaños y una lista larga "
        f"de partidos. En las votaciones nominales casi siempre son pocas voces: los "
        f"grupos votan como una sola persona. La <b>cohesión</b> — la cuota del voto "
        f"mayoritario del grupo en cada votación — queda por encima del 99&nbsp;% en "
        f"{len(en_bloque)} de {len(coh)} grupos.</p>"
        f'<p class="cifra">{len(en_bloque)} de {len(coh)} '
        f"<small>grupos votan en bloque casi perfecto</small></p>"
        f"<p>La excepción es el Grupo Mixto, que no es un partido sino donde acaban "
        f"los escaños sin grupo — en esta legislatura, personas de "
        f"{_esc(_formaciones_mixto(bd))}. Su cohesión cae al "
        f"{_pct(mixto['media'] * 100)}&nbsp;% y solo vota unánime en el "
        f"{_pct(mixto['unanimes'])}&nbsp;% de las votaciones.</p>"
    )
    pasos += _paso(
        "01", "Un Congreso que vota en bloque", cuerpo,
        _svg_barras(filas_coh),
        f"Cohesión media por grupo (escala 0–100): cuota del voto mayoritario en las "
        f"{_fmt(res['nominales'])} votaciones nominales. Fuente: "
        f'<a href="https://www.congreso.es/es/opendata">datos abiertos del Congreso '
        f"de los Diputados</a>, validados por vCiudadania.",
    )

    # 02 · lo cotidiano: el no ─────────────────────────────────────────────
    vots = _votaciones_ordenadas(bd, legislatura)
    cuerpo = (
        f"<p>¿Y qué se vota? Si coloreas las {total} votaciones del Pleno por su "
        f"resultado, sale un paño mayoritariamente rojo: en "
        f"<b>{_fmt(res['mas_no'])} de {_fmt(total)}</b> ({pct_no}&nbsp;%) ganó el No. El Sí "
        f"ganó en {_fmt(res['mas_si'])}.</p>"
        f'<p class="cifra">{pct_no}&nbsp;%'
        f"<small>de las votaciones las gana el No</small></p>"
        f"<p>Y luego los empates: <b>{res['empates']} votaciones</b> acabaron con los "
        f"mismos Sí que No — y empatar es perder.{detalle_mov}</p>"
    )
    pasos += _paso(
        "02", "Lo cotidiano es el no", cuerpo,
        _svg_puntos(vots),
        f"Una votación, un punto: verde si ganó el Sí, rojo si ganó el No, gris si "
        f"empate. De la más antigua (arriba a la izquierda) a la más reciente (abajo a "
        f"la derecha). Fuente: recuentos oficiales de cada votación, validados.",
    )

    # 03 · la matriz ───────────────────────────────────────────────────────
    cuerpo = (
        f"<p>Para medir quién se apoya en quién, cada grupo recibe una postura en cada "
        f"votación — la mayoría de sus votos expresados: Sí, No o abstención — y se "
        f"cuenta cuántas veces coinciden dos grupos. La matriz completa son "
        f"{len(ac)} parejas medidas; los bloques se ven solos.</p>"
        f'<p class="cifra">{_pct(gs["pct"])}&nbsp;%'
        f"<small>PSOE–Sumar</small> · {_pct(gp_vox['pct'])}&nbsp;%<small>PP–Vox</small></p>"
        "<p>Pasa el dedo o el ratón por las celdas para ver el dato exacto.</p>"
    )
    pasaje = [
        ("PSOE–Sumar", gs), ("PP–Vox", gp_vox),
        ("PSOE–PNV", _pct_par(ac, "GS", "GV (EAJ-PNV)")),
        ("PSOE–Junts", gs_junts), ("PP–PSOE", gs_gp),
        ("EH Bildu–Vox", _pct_par(ac, "GEH Bildu", "GVOX")),
    ]
    lista = "</li><li>".join(
        f"<b>{n}</b>: {_pct(m['pct'])}&nbsp;% — coinciden en {_fmt(m['coinciden'])} "
        f"de {_fmt(m['n'])} votaciones"
        for n, m in pasaje
    )
    cuerpo += f"<ul><li>{lista}</li></ul>"
    pasos += _paso(
        "03", "Nueve grupos, dos mundos", cuerpo,
        _svg_matriz(orden, ac),
        "Cada celda: % de votaciones donde los dos grupos coinciden (de las que "
        "ambos tienen postura). Azul más oscuro = más acuerdo. La diagonal no se "
        "mide. Fuente: datos abiertos del Congreso, validados.",
    )

    # 04 · parejas inesperadas ────────────────────────────────────────────
    maximo = max(ac, key=lambda x: x["pct"])
    if {maximo["a"], maximo["b"]} == {"GEH Bildu", "GR"}:
        copla_max = (
            f"<p>La pareja que más coincide de toda la legislatura <b>no es la "
            f"coalición de gobierno</b>: es EH Bildu y ERC, con "
            f"{_pct(maximo['pct'])}&nbsp;% — por delante de PSOE y Sumar "
            f"({_pct(gs['pct'])}&nbsp;%).</p>"
        )
    else:
        copla_max = (
            f"<p>La pareja que más coincide de toda la legislatura: "
            f"{_sigla(maximo['a'])} y {_sigla(maximo['b'])}, con "
            f"{_pct(maximo['pct'])}&nbsp;%.</p>"
        )
    brecha = abs(gp_vox["pct"] - gs_junts["pct"])
    if brecha < 1:
        copla_bloques = (
            f"<p>La oposición tampoco es un bloque compacto: el PP coincide con Vox "
            f"en {_pct(gp_vox['pct'])}&nbsp;% de las votaciones — y el PSOE, con "
            f"Junts (que sostiene al Gobierno desde fuera), en "
            f"{_pct(gs_junts['pct'])}&nbsp;%. Dos parejas raras separadas por "
            f"{_pct(brecha)} puntos.</p>"
        )
    else:
        copla_bloques = (
            f"<p>En la oposición, PP y Vox coinciden en "
            f"{_pct(gp_vox['pct'])}&nbsp;% de las votaciones; el PSOE con Junts, en "
            f"{_pct(gs_junts['pct'])}&nbsp;%.</p>"
        )
    cierre_gp_gs = f"Y los dos grandes coinciden en {_pct(gs_gp['pct'])}&nbsp;%"
    if gs_gp["pct"] < 40:
        cierre_gp_gs += ": menos de cuatro de cada diez votaciones"
    cuerpo = (
        copla_max
        + f'<p class="cifra">{_pct(gp_vox["pct"])}&nbsp;%<small>PP–Vox</small> · '
        + f"{_pct(gs_junts['pct'])}&nbsp;%<small>PSOE–Junts</small></p>"
        + copla_bloques
        + f"<p>{cierre_gp_gs}.</p>"
    )
    top = [
        ("EH Bildu–ERC", bildu_erc), ("PSOE–Sumar", gs),
        ("PP–Vox", gp_vox), ("PSOE–Junts", gs_junts), ("PP–PSOE", gs_gp),
    ]
    top_ordenado = sorted(top, key=lambda par: -par[1]["pct"])
    filas_top = [
        (n, m["pct"], n in ("PP–PSOE", "EH Bildu–ERC")) for n, m in top_ordenado
    ]
    ns = [m["n"] for _, m in top_ordenado]
    pie_top = (
        "Coincidencia de postura por par, en las votaciones donde ambos grupos "
        f"tienen postura (n = {_fmt(min(ns))}–{_fmt(max(ns))}). En azul, las dos "
        "parejas clave del texto. Fuente: datos abiertos del Congreso, validados."
    )
    pasos += _paso(
        "04", "Las parejas que no te esperas", cuerpo,
        _svg_barras(filas_top),
        pie_top,
    )

    # 05 · por tema ────────────────────────────────────────────────────────
    if len(pares_pp_psoe) >= 6:
        altos = pares_pp_psoe[:3]
        bajos = list(reversed(pares_pp_psoe[-3:]))
        cuerpo = (
            f"<p>¿Y en qué se parecen los dos grandes? Con los temas que asigna "
            f"CongresoAbierto a cada votación, el retrato es nítido: PP y PSOE caminan "
            f"juntos en {_tema_prosa(altos[0][0])} ({_pct(altos[0][1])}&nbsp;% de "
            f"coincidencia en {altos[0][2]} votaciones), "
            f"{_tema_prosa(altos[1][0])} ({_pct(altos[1][1])}&nbsp;%) o "
            f"{_tema_prosa(altos[2][0])} ({_pct(altos[2][1])}&nbsp;%).</p>"
            f"<p>Y se separan en {_tema_prosa(bajos[0][0])} "
            f"({_pct(bajos[0][1])}&nbsp;%), {_tema_prosa(bajos[1][0])} "
            f"({_pct(bajos[1][1])}&nbsp;%) o {_tema_prosa(bajos[2][0])} "
            f"({_pct(bajos[2][1])}&nbsp;%).</p>"
            "<p>Los datos no dicen por qué. Dicen dónde mirar.</p>"
        )
    else:
        cuerpo = (
            "<p>¿Y en qué se parecen los dos grandes? Con menos de seis temas medidos "
            "— la regla del análisis exige al menos 30 votaciones por tema — no hay "
            "retrato que contar.</p>"
        )
    filas_tema = [(t, p, False) for t, p, _ in pares_pp_psoe]
    pasos += _paso(
        "05", "En qué se parecen los dos grandes", cuerpo,
        _svg_barras(filas_tema, etiqueta_larga=True),
        f"Coincidencia PP–PSOE por tema (solo temas con al menos 30 votaciones "
        f"medidas). Temas: {CITA_CONGRESOABIERTO} · CC BY 4.0; una votación puede "
        f"llevar varios temas.",
    )

    # 06 · extremos ────────────────────────────────────────────────────────
    cons = ext["consensuadas"][:3]
    div = ext["divididas"][:3]

    def _li(v: dict) -> str:
        abst = f" · {v['abst']} abst." if v["abst"] else ""
        return (
            f'<li><a href="{_enlace_ficha(v["id"])}">'
            f"{_esc(v['expediente'].rstrip('.'))}</a> — {_fecha_larga(v['fecha'])}, "
            f"{v['si']}–{v['no']}{abst}</li>"
        )

    cuerpo = (
        "<p>Las votaciones más consensuadas y las más divididas son los extremos de la "
        "misma pregunta. Y casi todas las de máximo consenso son trámites: "
        "tramitaciones urgentes de reales decretos, avocaciones. La unanimidad de "
        "fondo es rara; cuando llega, es noticia.</p>"
    )
    if cons:
        cuerpo += (
            "<p><b>Las más consensuadas</b> (con participación plena):</p>"
            f"<ul>{''.join(_li(v) for v in cons)}</ul>"
        )
    if div:
        cuerpo += (
            "<p><b>Las más divididas</b> (el margen más estrecho):</p>"
            f"<ul>{''.join(_li(v) for v in div)}</ul>"
        )
    cuerpo += (
        "<p>Cada una enlaza a su ficha: ahí está el voto nominal de cada diputada y "
        "cada diputado, con su enlace al registro oficial.</p>"
    )
    pasos += _paso("06", "La unanimidad existe (pero casi siempre es trámite)", cuerpo)

    titulo = "La geografía del acuerdo"
    entrada = (
        f"¿Quién vota con quién en el Congreso de la {legislatura} legislatura? Se "
        f"lo preguntamos a las {_fmt(total)} votaciones del Pleno — con el voto nominal de "
        f"cada diputada y cada diputado, validado contra los recuentos oficiales."
    )
    meta = (
        f"<b>{_fmt(total)} votaciones</b> · {primera} → {ultima} · datos: "
        f'<a href="https://www.congreso.es/es/opendata">Congreso de los Diputados '
        f"(datos abiertos)</a>, validados"
    )
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        PLANTILLA.format(
            titulo=titulo,
            descripcion=f"{titulo}. {entrada}",
            entrada=entrada,
            meta=meta,
            pasos=pasos,
            pie=_pie(
                f"Análisis sobre la base validada de vCiudadania: {_fmt(total)} "
                f"votaciones y {_fmt(res['votos'])} votos nominales de la "
                f"{legislatura}.",
                con_temas=True,
            ),
            css=CSS,
            js=JS,
        ),
        encoding="utf-8",
    )
    return destino


# ---------------------------------------------------------------------------
# Historia 2 — El expediente de la regularización
# ---------------------------------------------------------------------------

def historia_2(bd: Path, destino: Path, legislatura: str) -> Path:
    orden = analisis.grupos_ordenados(bd, legislatura)
    traza = analisis.traza(bd, legislatura, "regulariza")
    if len(traza) != 5:
        raise ValueError(
            f"la traza de la regularización esperaba 5 votaciones y hay {len(traza)}"
        )
    primera, ultima = analisis.extremos_fecha(bd, legislatura)
    disidente = (
        analisis.voto_individual(bd, traza[3]["id"], "GP", "Sí") if len(traza) > 3 else []
    )

    def _paso_votacion(v: dict, num: str, titulo: str, nota: str) -> str:
        abst = f' · {v["abst"]} abst.' if v["abst"] else ""
        cuerpo = (
            f'<p class="cifra">{v["si"]}–{v["no"]}'
            f"<small>{abst} · {_fecha_larga(v['fecha'])}</small></p>"
            f"<p>{nota}</p>"
            f"<blockquote>{_esc(v['expediente'])}"
            f'<span class="quien">Texto oficial del expediente · sesión '
            f"{v['sesion']}, votación nº {v['numero']}</span></blockquote>"
        )
        return _paso(num, titulo, cuerpo + _chips(v, orden) + _enlaces(v))

    pasos = (
        '<section class="paso" id="paso-00">'
        "<p>Una <b>iniciativa legislativa popular</b> — presentada por Augustin Marie "
        "Ndour Ndong y otras personas, con firmas de electoras y electores que "
        "superaron el mínimo exigido — llegó de la XIV legislatura pidiendo una "
        "regularización extraordinaria para personas extranjeras en España. Su paso "
        "por el Pleno de la XV dejó <b>cinco votaciones</b>: de un 310–33 a un "
        "169–177. Esta es su traza, votación a votación. Fuente de la ILP: "
        f'<a href="{URL_BOCG_ILP}">{CITA_BOCG_ILP}</a>.</p>'
        "</section>\n"
    )

    pasos += _paso_votacion(
        traza[0], "01", "Admitida a trámite — con el PP a favor",
        "<b>Admitir a trámite no es aprobar</b>: la toma en consideración solo decide "
        "si la propuesta empieza a tramitarse. Lo hizo con 310 Sí y 33 No — el "
        "rechazo fue solo de Vox. El PP votó Sí. La proposición pasó a comisión.",
    )
    pasos += _paso_votacion(
        traza[1], "02", "La alternativa de Vox, solo para ella",
        "Dos meses después, Vox presentó una <b>enmienda a la totalidad</b>: un texto "
        "alternativo que sustituiría la proposición entera. Cayó con 33 Sí — solo su "
        "autor — y 315 No, incluidos el PP y todo el bloque del PSOE.",
    )
    pasos += _paso_votacion(
        traza[2], "03", "Vox interpela; el PP se abstiene",
        "En diciembre, Vox interpeló al Gobierno por su política de "
        "regularización — su texto habla de «la regularización de 900.000 "
        "inmigrantes» — y llevó la moción al Pleno. Solo Vox la apoyó; el PSOE y sus "
        "socios votaron No. El PP, que en abril había votado a favor de tramitar la "
        "proposición, se abstuvo en bloque.",
    )
    if len(disidente) == 1:
        detalle_disidente = (
            f"Una diputada del PP, {_esc(_en_prosa(disidente[0]))}, rompió la "
            f"disciplina del grupo y votó Sí."
        )
    else:
        detalle_disidente = ""
    pasos += _paso_votacion(
        traza[3], "04", "La proposición no de ley de Belarra Urteaga",
        "En febrero de 2025, la proposición no de ley de la diputada del Grupo Mixto "
        f"Belarra Urteaga pidió la regularización y se votó en los términos de la "
        "enmienda conjunta de Mixto, EH Bildu, ERC y Sumar: 46 a favor, 183 en "
        "contra y 119 abstenciones. El PSOE se abstuvo. Junts y el PNV votaron No. "
        f"{detalle_disidente}",
    )
    gp_si = traza[4]["grupos"]["GP"]["si"]
    vox_si = traza[4]["grupos"]["GVOX"]["si"]
    margen = traza[4]["no"] - traza[4]["si"]
    pasos += _paso_votacion(
        traza[4], "05", f"El final, a {margen} votos",
        "En septiembre de 2025, Vox propuso lo contrario que la ILP: <b>restringir</b> "
        "la regularización por arraigo. El PP votó Sí con Vox "
        f"({gp_si} y {vox_si} diputadas/os). El bloque del PSOE lo frenó: {margen} "
        "votos de diferencia.",
    )

    # 06 · la foto completa: evolución de posturas ──────────────────────────
    cabeceras = [_fecha_corta(v["fecha"]) for v in traza]
    filas = [
        (
            _sigla(g),
            [(v["grupos"].get(g) or {}).get("postura") for v in traza],
        )
        for g in orden
    ]
    cuerpo = (
        "<p>Toda la traza en una imagen: cada fila es un grupo, cada columna una "
        "votación. Mira la fila del PP: <b>Sí, No, abstención, No, Sí</b>. La del "
        "PSOE: Sí, No, No, abstención, No. Y la fila que falta: la del texto "
        "definitivo de la proposición popular, que nunca llegó al Pleno.</p>"
    )
    pasos += _paso(
        "06", "La foto completa", cuerpo,
        _svg_posturas(cabeceras, filas),
        "Postura de cada grupo (mayoría de sus votos expresados) en las cinco "
        "votaciones de la traza. El Grupo Mixto reúne a varias formaciones y su "
        "postura es la mayoría de sus votos. Fuente: datos abiertos del Congreso, "
        "validados.",
    )

    # 07 · el final ────────────────────────────────────────────────────────
    cuerpo = (
        f"<p>¿Y la proposición admitida a trámite con 310 Sí? En el registro de "
        f"votaciones del Pleno no aparece ningún dictamen final: su texto "
        f"<b>nunca llegó a votarse</b>. El último Pleno con votaciones de la "
        f"legislatura es del {_fecha_larga(ultima)}; el expediente se quedó en "
        f"comisión.</p>"
        "<p>Qué muestra esta traza: cinco votaciones y las posturas de cada grupo, "
        "una a una. Qué no muestra: el trabajo en comisión (que no siempre deja "
        "votación pública en el Pleno), el debate de tribuna del Diario de Sesiones "
        "ni el efecto de la cobertura de medios y redes sobre el proceso. Esa última "
        "pregunta — qué impacto tiene que un proceso parlamentario salga en medios "
        "y redes — es el siguiente paso de esta apuesta.</p>"
    )
    pasos += _paso("07", "El expediente se queda en comisión", cuerpo)

    titulo = "El expediente de la regularización"
    entrada = (
        f"Cinco votaciones, nueve grupos y una proposición popular que nunca llegó a "
        f"votarse en el Pleno. La traza completa del proceso de regularización en la "
        f"{legislatura} legislatura, con cada voto enlazado a su fuente oficial."
    )
    meta = (
        f"<b>5 votaciones</b> · {traza[0]['fecha']} → {traza[-1]['fecha']} · "
        f"la {legislatura} completa: {primera} → {ultima} · datos: "
        f'<a href="https://www.congreso.es/es/opendata">Congreso de los Diputados '
        f"(datos abiertos)</a>, validados"
    )
    fuentes = (
        "<li>Iniciativa legislativa popular (expediente 120/000026, XIV): "
        f'<a href="{URL_BOCG_ILP}">{CITA_BOCG_ILP}</a>.</li>'
        "<li>Las cinco votaciones enlazan su registro oficial en cada paso; sus "
        "fichas con el voto nominal, en vCiudadania.</li>"
    )
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        PLANTILLA.format(
            titulo=titulo,
            descripcion=f"{titulo}. {entrada}",
            entrada=entrada,
            meta=meta,
            pasos=pasos,
            pie=_pie(fuentes),
            css=CSS,
            js=JS,
        ),
        encoding="utf-8",
    )
    return destino


# ---------------------------------------------------------------------------
# Punto de entrada (lo llama `congreso web`)
# ---------------------------------------------------------------------------

def generar_historias(bd: Path, destino_dir: Path, legislatura: str) -> list[Path]:
    """Genera las dos historias en web/historias/ y devuelve sus rutas."""
    return [
        historia_1(bd, destino_dir / "geografia-del-acuerdo.html", legislatura),
        historia_2(bd, destino_dir / "regularizacion.html", legislatura),
    ]
