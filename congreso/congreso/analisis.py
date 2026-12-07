"""Análisis agregado de la legislatura sobre la SQLite validada (lote 02).

La materia prima de los ensayos de datos («Resúmenes trazables»): cada número que
se publica en las historias sale de este módulo, nunca de un cálculo a mano, para
que lo publicado coincida siempre con la base validada (regla del proyecto: sin
fuente, no se publica).

Reglas del análisis (decisión del lote, docs/lotes/20261207_resumenes-trazables/notas.md):

- Solo votaciones **nominales** (con voto individual publicado): las no nominales
  de la XV (2 suplicatorios) quedan fuera del análisis por grupos.
- La **postura** de un grupo en una votación es la mayoría de sus votos EXPRESADOS
  (Sí / No / Abstención). «No vota» no expresa posición. Si el máximo está
  compartido (empate interno) o el grupo no expresa ningún voto, el grupo queda
  SIN postura en esa votación y no entra en el denominador de nadie.
- 4 filas de `resumen_grupos` con grupo vacío (2 diputadas/os en el JSON oficial,
  valores observados: Conesa Coma y Santana Pereres) quedan fuera de la agregación
  por grupo. Se declaran aquí y en el método de las historias.
- Los grupos se ordenan por nº de diputados que figuraron en votaciones
  (descendente) y el Grupo Mixto va al final (docs/diseno.md: tablas de grupos).
- Un mismo par puede medirse en menos votaciones que el total: el denominador de
  cada par es el nº de votaciones donde AMBOS grupos tienen postura (nunciado
  siempre junto al porcentaje; docs/diseno.md: números con contexto).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .exportar_ficha import GRUPOS  # nombres oficiales y siglas (ADR-0007)

EXPRESADOS = ("Sí", "No", "Abstención")


def _conectar(bd: Path) -> sqlite3.Connection:
    con = sqlite3.connect(bd)
    con.row_factory = sqlite3.Row
    return con


def grupos_ordenados(bd: Path, legislatura: str) -> list[str]:
    """Códigos de grupo ordenados por nº de diputados que votaron, Mixto al final."""
    con = _conectar(bd)
    filas = con.execute(
        "SELECT grupo, COUNT(DISTINCT diputado) AS n FROM votos"
        " JOIN votaciones v ON v.id = votacion_id AND v.legislatura = ?"
        " WHERE grupo != '' GROUP BY grupo",
        (legislatura,),
    ).fetchall()
    con.close()
    orden = [f["grupo"] for f in sorted(filas, key=lambda f: -f["n"])]
    if "GMx" in orden:
        orden.remove("GMx")
        orden.append("GMx")  # el Mixto va aparte, al final (docs/diseno.md)
    return orden


def resumen(bd: Path, legislatura: str) -> dict:
    """Recuentos de contexto de la legislatura (todas las votaciones)."""
    con = _conectar(bd)
    fila = con.execute(
        "SELECT COUNT(*) AS total,"
        " SUM(1 - sin_voto_individual) AS nominales,"
        " SUM(sin_voto_individual) AS no_nominales,"
        " SUM(afavor > en_contra) AS mas_si,"
        " SUM(en_contra > afavor) AS mas_no,"
        " SUM(afavor = en_contra) AS empates"
        " FROM votaciones WHERE legislatura = ?",
        (legislatura,),
    ).fetchone()
    votos = con.execute(
        "SELECT COUNT(*) AS n FROM votos v JOIN votaciones t ON t.id = v.votacion_id"
        " WHERE t.legislatura = ?",
        (legislatura,),
    ).fetchone()["n"]
    votos_grupo_vacio = con.execute(
        "SELECT COUNT(*) AS n FROM resumen_grupos WHERE grupo = ''"
    ).fetchone()["n"]
    con.close()
    return {
        "votaciones": fila["total"],
        "votos": votos,
        "nominales": fila["nominales"],
        "no_nominales": fila["no_nominales"],
        "mas_si": fila["mas_si"],
        "mas_no": fila["mas_no"],
        "empates": fila["empates"],
        "filas_grupo_vacio": votos_grupo_vacio,
    }


def posturas(bd: Path, legislatura: str) -> dict[str, dict[str, str]]:
    """{votacion_id: {grupo: postura}} — solo nominales y grupos catalogados.

    Postura: mayoría de los votos expresados; empate interno o grupo sin votos
    expresados → el grupo no aparece en el dict de esa votación.
    """
    con = _conectar(bd)
    filas = con.execute(
        "SELECT r.votacion_id, r.grupo, r.si, r.no, r.abstencion"
        " FROM resumen_grupos r JOIN votaciones v ON v.id = r.votacion_id"
        " WHERE v.legislatura = ? AND v.sin_voto_individual = 0 AND r.grupo != ''",
        (legislatura,),
    ).fetchall()
    con.close()
    resultado: dict[str, dict[str, str]] = {}
    for f in filas:
        si, no, abst = f["si"], f["no"], f["abstencion"]
        if si + no + abst == 0:
            continue
        maximo = max(si, no, abst)
        if (si, no, abst).count(maximo) > 1:
            continue  # empate interno: sin postura, fuera del denominador
        postura = "Sí" if si == maximo else ("No" if no == maximo else "Abstención")
        resultado.setdefault(f["votacion_id"], {})[f["grupo"]] = postura
    return resultado


def acuerdos(bd: Path, legislatura: str) -> list[dict]:
    """Coincidencia de postura por par de grupos: [{a, b, coinciden, n, pct}].

    El denominador `n` es el nº de votaciones donde ambos grupos tienen postura;
    se devuelve junto al porcentaje porque no todos los pares miden lo mismo.
    """
    por_votacion = posturas(bd, legislatura)
    conteo: dict[tuple[str, str], list[int]] = {}
    for grupos in por_votacion.values():
        con_postura = sorted(g for g in grupos if g in GRUPOS)
        for i, a in enumerate(con_postura):
            for b in con_postura[i + 1:]:
                par = (a, b)
                c = conteo.setdefault(par, [0, 0])
                c[1] += 1
                if grupos[a] == grupos[b]:
                    c[0] += 1
    return [
        {"a": a, "b": b, "coinciden": c[0], "n": c[1], "pct": round(100 * c[0] / c[1], 1)}
        for (a, b), c in conteo.items()
    ]


def voto_individual(bd: Path, votacion_id: str, grupo: str, voto: str) -> list[str]:
    """Diputadas/os de `grupo` que votaron `voto` en una votación nominal."""
    con = _conectar(bd)
    filas = con.execute(
        "SELECT diputado FROM votos WHERE votacion_id = ? AND grupo = ? AND voto = ?"
        " ORDER BY diputado",
        (votacion_id, grupo, voto),
    ).fetchall()
    con.close()
    return [f["diputado"] for f in filas]


def extremos_fecha(bd: Path, legislatura: str) -> tuple[str, str]:
    """(primera, última) fecha de votación de la legislatura, en formato de la fuente."""
    con = _conectar(bd)
    filas = con.execute(
        "SELECT fecha FROM votaciones WHERE legislatura = ?", (legislatura,)
    ).fetchall()
    con.close()

    def _orden(f: str) -> int:
        d, m, a = f.split("/")
        return int(f"{a}{int(m):02d}{int(d):02d}")

    return min(filas, key=lambda f: _orden(f["fecha"]))["fecha"], max(
        filas, key=lambda f: _orden(f["fecha"])
    )["fecha"]


def acuerdos_por_tema(
    bd: Path, legislatura: str
) -> dict[str, list[dict]]:
    """Coincidencia por par de grupos desglosada por tema de CongresoAbierto.

    {tema: [{a, b, coinciden, n, pct}]}. Una votación con varios temas cuenta en
    cada uno (se declara en el método). Solo pares con n >= 30 para no leer
    porcentajes sobre muestras minúsculas.
    """
    con = _conectar(bd)
    temas: dict[str, list[str]] = {}
    for vid, tema in con.execute(
        "SELECT t.votacion_id, t.tema FROM temas_votacion t"
        " JOIN votaciones v ON v.id = t.votacion_id WHERE v.legislatura = ?",
        (legislatura,),
    ):
        temas.setdefault(vid, []).append(tema)
    con.close()
    por_votacion = posturas(bd, legislatura)
    conteo: dict[str, dict[tuple[str, str], list[int]]] = {}
    for vid, grupos in por_votacion.items():
        con_postura = sorted(g for g in grupos if g in GRUPOS)
        for tema in temas.get(vid, []):
            por_tema = conteo.setdefault(tema, {})
            for i, a in enumerate(con_postura):
                for b in con_postura[i + 1:]:
                    c = por_tema.setdefault((a, b), [0, 0])
                    c[1] += 1
                    if grupos[a] == grupos[b]:
                        c[0] += 1
    return {
        tema: [
            {"a": a, "b": b, "coinciden": c[0], "n": c[1], "pct": round(100 * c[0] / c[1], 1)}
            for (a, b), c in sorted(pares.items())
            if c[1] >= 30
        ]
        for tema, pares in conteo.items()
        if any(c[1] >= 30 for c in pares.values())
    }


def cohesion(bd: Path, legislatura: str) -> list[dict]:
    """Unanimidad interna por grupo: [{grupo, media, unanimes, n}].

    `media` es la media de la cuota del voto mayoritario del grupo en cada
    votación (0–1); `unanimes` es el % de votaciones donde todos sus miembros
    expresados votaron lo mismo. El Mixto no es un grupo de verdad (partidos
    diversos) y se lista al final.
    """
    con = _conectar(bd)
    filas = con.execute(
        "SELECT r.grupo, r.si, r.no, r.abstencion FROM resumen_grupos r"
        " JOIN votaciones v ON v.id = r.votacion_id"
        " WHERE v.legislatura = ? AND v.sin_voto_individual = 0 AND r.grupo != ''",
        (legislatura,),
    ).fetchall()
    con.close()
    datos: dict[str, list[float]] = {}
    for f in filas:
        expresados = f["si"] + f["no"] + f["abstencion"]
        if expresados == 0:
            continue
        cuota = max(f["si"], f["no"], f["abstencion"]) / expresados
        datos.setdefault(f["grupo"], []).append(cuota)
    resultado = [
        {
            "grupo": g,
            "media": round(sum(cuotas) / len(cuotas), 3),
            "unanimes": round(100 * sum(1 for c in cuotas if c == 1) / len(cuotas), 1),
            "n": len(cuotas),
        }
        for g, cuotas in datos.items()
    ]
    resultado.sort(key=lambda d: -d["media"])
    mixto = [d for d in resultado if d["grupo"] == "GMx"]
    return [d for d in resultado if d["grupo"] != "GMx"] + mixto


def extremos(bd: Path, legislatura: str, min_expresados: int = 300, cuantos: int = 8) -> dict:
    """Las votaciones de más consenso y de mayor división, y los empates.

    «Consensuadas»: mayor cuota de Sí entre los votos expresados. «Divididas»:
    menor margen |Sí−No| relativo a los expresados (los empates se cuentan
    aparte, no se ordenan). Se exige `min_expresados` para no premiar votaciones
    con poca participación.
    """
    con = _conectar(bd)
    filas = con.execute(
        "SELECT id, fecha, titulo, texto_expediente, afavor, en_contra, abstenciones,"
        " fuente_url FROM votaciones WHERE legislatura = ? AND sin_voto_individual = 0",
        (legislatura,),
    ).fetchall()
    con.close()
    votaciones = []
    empates = 0
    for f in filas:
        expresados = f["afavor"] + f["en_contra"] + f["abstenciones"]
        if f["afavor"] == f["en_contra"]:
            empates += 1
        if expresados >= min_expresados:
            votaciones.append(
                {
                    "id": f["id"],
                    "fecha": f["fecha"],
                    "titulo": f["titulo"],
                    "expediente": f["texto_expediente"],
                    "si": f["afavor"],
                    "no": f["en_contra"],
                    "abst": f["abstenciones"],
                    "fuente": f["fuente_url"],
                    "cuota_si": f["afavor"] / expresados,
                    "margen": abs(f["afavor"] - f["en_contra"]) / expresados,
                }
            )
    consensuadas = sorted(votaciones, key=lambda v: (-v["cuota_si"], v["id"]))[:cuantos]
    divididas = sorted(votaciones, key=lambda v: (v["margen"], -v["si"] - v["no"]))[:cuantos]
    return {"consensuadas": consensuadas, "divididas": divididas, "empates": empates}


def traza(bd: Path, legislatura: str, patron: str) -> list[dict]:
    """Cadena de votaciones cuyo expediente o título menciona `patron`.

    Para la crónica de un proceso (p. ej. «regulariza»): cada votación con sus
    totales oficiales, su postura por grupo y su fuente. El orden es cronológico.
    """
    con = _conectar(bd)
    filas = con.execute(
        "SELECT id, sesion, numero, fecha, titulo, texto_expediente, asentimiento,"
        " afavor, en_contra, abstenciones, no_votan, sin_voto_individual, fuente_url"
        " FROM votaciones WHERE legislatura = ?"
        " AND (texto_expediente LIKE ? OR titulo LIKE ?)"
        " ORDER BY fecha, sesion, numero",
        (legislatura, f"%{patron}%", f"%{patron}%"),
    ).fetchall()
    grupos: dict[str, list[sqlite3.Row]] = {}
    for f in con.execute(
        "SELECT votacion_id, grupo, si, no, abstencion, no_vota FROM resumen_grupos"
        " WHERE grupo != ''"
    ):
        grupos.setdefault(f["votacion_id"], []).append(f)
    con.close()

    def _orden(f: sqlite3.Row) -> int:
        d, m, a = f["fecha"].split("/")
        return int(f"{a}{int(m):02d}{int(d):02d}")

    resultado = []
    for f in sorted(filas, key=_orden):
        detalle = {}
        for g in grupos.get(f["id"], []):
            si, no, abst = g["si"], g["no"], g["abstencion"]
            postura = None
            if si + no + abst > 0:
                maximo = max(si, no, abst)
                if (si, no, abst).count(maximo) == 1:
                    postura = "Sí" if si == maximo else ("No" if no == maximo else "Abstención")
            detalle[g["grupo"]] = {
                "si": si, "no": no, "abst": abst, "novota": g["no_vota"], "postura": postura,
            }
        resultado.append(
            {
                "id": f["id"],
                "sesion": f["sesion"],
                "numero": f["numero"],
                "fecha": f["fecha"],
                "titulo": f["titulo"],
                "expediente": f["texto_expediente"],
                "asentimiento": f["asentimiento"],
                "si": f["afavor"],
                "no": f["en_contra"],
                "abst": f["abstenciones"],
                "novota": f["no_votan"],
                "sin_individual": bool(f["sin_voto_individual"]),
                "fuente": f["fuente_url"],
                "grupos": detalle,
            }
        )
    return resultado
