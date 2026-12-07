"""Portada de la legislatura (web/portada.html) e índice compacto (web/indice.json).

Decisión del lote (notas.md): la portada se genera en `portada.html` hasta que C.4
genere las fichas; entonces se promueve a index.html y sustituye a la ficha del
lote 00. Así la producción del lote 00 no se rompe a medias.

Mejora progresiva: los primeros `N_ESTATICOS` elementos van en el propio HTML (se
ven sin JavaScript) y el resto se carga al llegar al final de la página (scroll
infinito) desde `indice.json`. En el índice, el ORDEN del array es la cronología
(la más reciente primero): el cliente no ordena nada, solo recorre.

Búsqueda y filtro (C.2), todo en cliente sobre el índice ya cargado:
- por palabra, sobre el título Y el texto del expediente (medido el 23/11: «alquiler»
  no aparece en ningún título de la XV pero sí en 14 expedientes — la palabra oficial
  es «arrendamiento» —; «vivienda», en 71), normalizando acentos y mayúsculas
  («convalidacion» encuentra «Convalidación»), con antirrebote de 150 ms;
- la lista muestra el expediente como título y el título oficial como subtítulo
  (corrección de producción del 6/12: el título oficial es el TIPO de sesión —
  «Enmiendas del Senado.», «Mociones consecuencia de interpelaciones urgentes.» — y
  no dice de qué va la votación; el expediente sí, y está en las 2.175 de la XV);
- por resultado, con las categorías honestas de la ficha del lote 00 («Más Sí que
  No» / «Más No que Sí» / «Empate»), calculadas EN VIVO a partir de los recuentos:
  el índice no guarda ningún veredicto, porque «más Sí que No» no es «aprobada»
  cuando la mayoría exigida es cualificada (docs/diseno.md: números con contexto);
- por tema (C.3): UN tema por votación asignado por CongresoAbierto (CC BY 4.0,
  ADR-0005.3: fuente secundaria con atribución en el pie y cruce por fuente_url
  validado en el CLI), con su distribución en las opciones del desplegable.

Los elementos muestran recuentos oficiales (Sí n · No n · Abst. n), no veredictos.
"""

from __future__ import annotations

import html
import json
import sqlite3
from pathlib import Path

from .fuentes.congresoabierto import CITA as CITA_CONGRESOABIERTO
from .exportar_datos import CITA_NUESTRA

N_ESTATICOS = 50  # primeros N elementos sin JavaScript (decisión del moldeo)
POR_LOTE = 50  # cuántos pinta el scroll infinito por tanda
ANTIRREBOTE = 150  # ms antes de filtrar al teclear

CSS = """
:root{color-scheme:light}
*{box-sizing:border-box}
body{margin:0;font:16px/1.6 system-ui,sans-serif;color:#111;background:#fff}
main{max-width:720px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:22px;margin:0 0 4px}
.lead{color:#555;margin:0 0 16px;font-size:14px}
.busqueda{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 4px}
.busqueda label{font-size:12px;color:#555;display:block;margin:0 0 3px}
.busqueda input,.busqueda select{font:inherit;padding:8px 10px;border:1px solid #d1d5db;border-radius:8px;background:#fff;color:#111}
.busqueda .campo{flex:1 1 220px}
.busqueda .campo input{width:100%}
#contador{font-size:13px;color:#555;margin:8px 0 0}
.nota{font-size:12px;color:#555;margin:4px 0 14px}
#lista{list-style:none;margin:0;padding:0}
#lista li{border-bottom:1px solid #f0f0f0}
#lista a{display:block;padding:12px 2px;text-decoration:none;color:#111}
#lista .fecha{display:block;font-size:12px;color:#555}
#lista .titulo{display:block;font-size:16px;line-height:1.45;margin:2px 0}
#lista .subtitulo{display:block;font-size:13px;color:#555;line-height:1.4}
#lista .recuento{display:block;font-size:13px;color:#555;margin-top:2px}
#centinela{padding:28px 0;color:#555;font-size:13px;text-align:center}
.descarga{margin:12px 0 20px;border:1px solid #e5e7eb;border-radius:12px;padding:16px}
.descarga h2{font-size:16px;margin:0 0 8px;color:#555;font-weight:600}
.descarga ul{margin:8px 0;padding-left:20px}
.descarga li{margin:4px 0}
.descarga a{color:#2563eb}
.cita{font-size:13px;color:#555;margin:8px 0 0}
.nota{font-size:12px;color:#555;margin:4px 0 0}
footer{margin-top:40px;font-size:13px;color:#555;border-top:1px solid #e5e7eb;padding-top:16px}
footer a{color:#2563eb}
"""

PLANTILLA = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>vCiudadania — Votaciones del Pleno ({legislatura})</title>
<style>{css}</style>
</head>
<body>
<main>
<h1>vCiudadania</h1>
<p class="lead">Legislatura {legislatura} · {n} votaciones del Pleno · recuentos validados
contra los totales oficiales. Se listan de la más reciente a la más antigua.</p>
<div class="busqueda">
  <div class="campo">
    <label for="q">Buscar por palabra</label>
    <input id="q" type="search" placeholder="p. ej., alquiler" autocomplete="off">
  </div>
  <div class="campo">
    <label for="filtro">Resultado</label>
    <select id="filtro">
      <option value="todos">Todos</option>
      <option value="si">Más Sí que No</option>
      <option value="no">Más No que Sí</option>
      <option value="empate">Empate</option>
    </select>
  </div>
  <div class="campo">
    <label for="tema">Tema</label>
    <select id="tema">
      <option value="todos">Todos</option>
      {opciones_tema}
    </select>
  </div>
</div>
<p id="contador" aria-live="polite">{n} votaciones</p>
<p class="nota">La búsqueda necesita JavaScript. El filtro compara recuentos: no dice
si la iniciativa quedó aprobada, porque algunas mayorías son cualificadas.</p>
<section class="descarga">
<h2>Ensayos de datos</h2>
<ul>
<li><a href="historias/geografia-del-acuerdo.html">La geografía del acuerdo</a> —
quién coincide con quién en la {legislatura}, votación a votación</li>
<li><a href="historias/regularizacion.html">El expediente de la regularización</a> —
la traza de un proceso parlamentario, con cada voto enlazado</li>
</ul>
</section>
<section class="descarga">
<h2>Descarga los datos</h2>
<p>Toda la legislatura ({n} votaciones) con su cita:</p>
<ul>
<li><a href="datos/votaciones.csv">votaciones.csv</a> — una fila por votación, con el
enlace a su registro oficial</li>
<li><a href="datos/votaciones.json">votaciones.json</a> — lo mismo, y la cita dentro</li>
</ul>
<p class="cita">Cita: {cita} · CC BY-SA 4.0. Temas: {cita_temas} · CC BY 4.0.</p>
<p class="nota">Cómo se hace y sus límites: <a href="https://github.com/johacks24/vciudadania/blob/main/docs/metodo/metodo.md">docs/metodo/metodo.md</a>.</p>
</section>
<ol id="lista">
{items}
</ol>
<p id="centinela">Cargando más votaciones…</p>
<script>
(function () {{
  var ESTATICOS = {n_estaticos}, LOTE = {por_lote}, PAUSA = {antirrebote};
  var lista = document.getElementById('lista');
  var centinela = document.getElementById('centinela');
  var contador = document.getElementById('contador');
  var q = document.getElementById('q');
  var filtro = document.getElementById('filtro');
  var tema = document.getElementById('tema');
  var todos = null, vista = [], i = 0, obs = null, temporizador = null;
  function normaliza(s) {{
    return (s || '').toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, '');
  }}
  function categoria(v) {{
    return v.si > v.no ? 'si' : (v.no > v.si ? 'no' : 'empate');
  }}
  function calculaVista() {{
    var texto = normaliza(q.value).trim(), cat = filtro.value, un_tema = tema.value;
    vista = todos.filter(function (v) {{
      if (cat !== 'todos' && categoria(v) !== cat) return false;
      if (un_tema !== 'todos' && v.temas.indexOf(un_tema) === -1) return false;
      return !texto || normaliza(v.titulo + ' ' + v.expediente).indexOf(texto) !== -1;
    }});
  }}
  function resumen() {{
    var total = vista.length, texto = q.value.trim();
    if (!texto && filtro.value === 'todos' && tema.value === 'todos') return total + ' votaciones';
    var r = total + (total === 1 ? ' resultado' : ' resultados');
    if (texto) r += ' para «' + texto + '»';
    if (filtro.value !== 'todos') r += ' · ' + filtro.options[filtro.selectedIndex].text;
    if (tema.value !== 'todos') r += ' · tema: ' + tema.value;
    return r;
  }}
  function pinta(v) {{
    var li = document.createElement('li'), a = document.createElement('a');
    a.href = v.ficha;
    ['fecha', 'titulo', 'subtitulo', 'recuento'].forEach(function (clase) {{
      var s = document.createElement('span');
      s.className = clase;
      s.textContent = clase === 'fecha' ? v.fecha
        : clase === 'titulo' ? v.expediente
        : clase === 'subtitulo' ? v.titulo
        : v.si + ' Sí · ' + v.no + ' No · ' + v.abst + ' Abst.' +
          (v.sin_individual ? ' · votación no nominal (solo totales)' : '');
      a.appendChild(s);
    }});
    li.appendChild(a);
    lista.appendChild(li);
  }}
  function carga() {{
    if (!todos) return;
    var fin = Math.min(i + LOTE, vista.length);
    for (; i < fin; i++) pinta(vista[i]);
    contador.textContent = resumen();
    if (i >= vista.length) {{
      centinela.textContent = vista.length ? 'Fin: ' + resumen() + '.' : 'Sin resultados para esa búsqueda.';
      if (obs) obs.disconnect();
    }}
  }}
  function reinicia() {{
    if (!todos) return;
    lista.textContent = '';
    i = 0;
    calculaVista();
    if (obs) {{ obs.disconnect(); obs.observe(centinela); }}
    carga();
  }}
  q.addEventListener('input', function () {{
    clearTimeout(temporizador);
    temporizador = setTimeout(reinicia, PAUSA);
  }});
  filtro.addEventListener('change', reinicia);
  tema.addEventListener('change', reinicia);
  fetch('indice.json').then(function (r) {{ return r.json(); }}).then(function (j) {{
    todos = j.votaciones;
    calculaVista();
    i = ESTATICOS;
    contador.textContent = resumen();
    if (i >= vista.length) {{ carga(); return; }}
    if ('IntersectionObserver' in window) {{
      obs = new IntersectionObserver(function (entradas) {{
        if (entradas.some(function (e) {{ return e.isIntersecting; }})) carga();
      }}, {{rootMargin: '600px'}});
      obs.observe(centinela);
    }} else {{
      centinela.textContent = 'Mostrar más';
      centinela.addEventListener('click', carga);
    }}
  }}).catch(function () {{
    centinela.textContent = 'No se pudo cargar el índice (¿sin conexión al servidor?).';
  }});
}})();
</script>
<footer>
<p>Fuente: vCiudadania (vciudadania), a partir de los <a href="https://www.congreso.es/es/opendata">datos abiertos
del Congreso de los Diputados</a>. Cada votación enlaza su registro oficial. La valoración es tuya:
no recomendamos el voto. Método y límites: <a href="https://github.com/johacks24/vciudadania/blob/main/docs/metodo/metodo.md">docs/metodo/metodo.md</a>.</p>
<p>Clasificación por temas: {cita_temas} · CC BY 4.0.</p>
</footer>
</main>
</body>
</html>"""


def _orden_fecha(fecha: str) -> int:
    """'30/9/2026' → 20260930. La fecha de la fuente (D/M/YYYY) no es ordenable como texto."""
    d, m, a = fecha.split("/")
    return int(f"{a}{int(m):02d}{int(d):02d}")


def votaciones_recientes(bd: Path, legislatura: str) -> list[dict]:
    """Todas las votaciones de la legislatura, de la más reciente a la más antigua."""
    con = sqlite3.connect(bd)
    con.row_factory = sqlite3.Row
    filas = con.execute(
        "SELECT id, sesion, numero, fecha, titulo, texto_expediente, afavor, en_contra,"
        " abstenciones, no_votan, sin_voto_individual, fuente_url FROM votaciones"
        " WHERE legislatura = ?",
        (legislatura,),
    ).fetchall()
    temas: dict[str, list[str]] = {}
    for vid, tema in con.execute("SELECT votacion_id, tema FROM temas_votacion"):
        temas.setdefault(vid, []).append(tema)
    con.close()
    vots = [
        {
            "id": f["id"], "sesion": f["sesion"], "numero": f["numero"], "fecha": f["fecha"],
            "titulo": f["titulo"], "expediente": f["texto_expediente"],
            "si": f["afavor"], "no": f["en_contra"],
            "abst": f["abstenciones"], "novota": f["no_votan"],
            "sin_individual": bool(f["sin_voto_individual"]),
            "temas": sorted(temas.get(f["id"], [])),
            "ficha": f"votacion/{f['id']}.html",
            "fuente": f["fuente_url"],  # cada dato publicado lleva su enlace oficial
        }
        for f in filas
    ]
    vots.sort(key=lambda v: (-_orden_fecha(v["fecha"]), -v["sesion"], -v["numero"]))
    return vots


def temas_con_cuenta(bd: Path, legislatura: str) -> list[tuple[str, int]]:
    """Temas de la legislatura con su nº de votaciones, de más frecuentes a menos."""
    con = sqlite3.connect(bd)
    filas = con.execute(
        "SELECT t.tema, COUNT(*) AS n FROM temas_votacion t"
        " JOIN votaciones v ON v.id = t.votacion_id"
        " WHERE v.legislatura = ? GROUP BY t.tema ORDER BY n DESC, t.tema",
        (legislatura,),
    ).fetchall()
    con.close()
    return [(t, n) for t, n in filas]


def generar_indice(vots: list[dict], destino: Path, legislatura: str) -> Path:
    """Escribe web/indice.json (el contrato: el orden del array ES la cronología)."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        json.dumps({"legislatura": legislatura, "votaciones": vots}, ensure_ascii=False),
        encoding="utf-8",
    )
    return destino


def _item(v: dict) -> str:
    expediente = html.escape(v["expediente"])
    titulo = html.escape(v["titulo"])
    recuento = f'{v["si"]} Sí · {v["no"]} No · {v["abst"]} Abst.'
    if v["sin_individual"]:
        recuento += " · votación no nominal (solo totales)"
    return (
        f'<li><a href="{html.escape(v["ficha"])}">'
        f'<span class="fecha">{html.escape(v["fecha"])}</span>'
        f'<span class="titulo">{expediente}</span>'
        f'<span class="subtitulo">{titulo}</span>'
        f'<span class="recuento">{recuento}</span>'
        "</a></li>"
    )


def generar_portada(
    vots: list[dict], destino: Path, legislatura: str, temas: list[tuple[str, int]] | None = None
) -> Path:
    """Escribe web/portada.html: los primeros N_ESTATICOS van en el HTML (sin JavaScript).

    `temas` es la distribución (tema, nº de votaciones) para el filtro por tema,
    de CongresoAbierto (CC BY 4.0): sin ella, el select solo ofrece «Todos».
    """
    destino.parent.mkdir(parents=True, exist_ok=True)
    opciones = "\n".join(
        f'<option value="{html.escape(t)}">{html.escape(t)} ({n})</option>'
        for t, n in (temas or [])
    )
    destino.write_text(
        PLANTILLA.format(
            css=CSS,
            legislatura=legislatura,
            n=len(vots),
            n_estaticos=min(N_ESTATICOS, len(vots)),
            por_lote=POR_LOTE,
            antirrebote=ANTIRREBOTE,
            opciones_tema=opciones,
            cita=CITA_NUESTRA,
            cita_temas=CITA_CONGRESOABIERTO,
            items="\n".join(_item(v) for v in vots[:N_ESTATICOS]),
        ),
        encoding="utf-8",
    )
    return destino
