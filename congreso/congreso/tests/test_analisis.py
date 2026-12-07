"""Tests sin red del análisis de la legislatura (A.1).

La base se construye con el pipeline real (`exportar` desde JSON crudos
sintetizados): 9 grupos, 8 votaciones nominales + 1 suplicatorio, y el arco de la
regularización en miniatura (mismas sesiones y posturas que la XV, tamaños de
grupo pequeños). Así las cifras esperadas se calculan a mano una vez y se
asertan exactas.
"""

import json
from pathlib import Path

from congreso.analisis import (
    acuerdos,
    acuerdos_por_tema,
    cohesion,
    extremos,
    extremos_fecha,
    grupos_ordenados,
    posturas,
    resumen,
    traza,
    voto_individual,
)
from congreso.exportar_sqlite import exportar

# (nombre del grupo, nº de diputadas/os de prueba)
GRUPOS_PRUEBA = [
    ("GS", 2), ("GP", 2), ("GVOX", 1), ("GSUMAR", 1), ("GR", 1),
    ("GJxCAT", 1), ("GEH Bildu", 1), ("GV (EAJ-PNV)", 1), ("GMx", 2),
]


def _diputadas_os() -> list[str]:
    nombres = []
    for grupo, n in GRUPOS_PRUEBA:
        for i in range(1, n + 1):
            nombres.append(f"{grupo} {i}")
    return nombres


def _registro(sesion: int, numero: int, fecha: str, titulo: str, expediente: str,
              votos: list[tuple[str, str]],
              totales_sin_nominal: dict | None = None) -> dict:
    """JSON crudo coherente: los totales oficiales cuadran con el detalle.

    `totales_sin_nominal` permite dar totales reales a un suplicatorio (secreto:
    solo se publican totales, el detalle va vacío).
    """
    cuenta = {"Sí": 0, "No": 0, "Abstención": 0, "No vota": 0}
    individuales = []
    for i, (grupo, voto) in enumerate(votos, start=1):
        cuenta[voto] += 1
        individuales.append(
            {"asiento": f"{i}", "diputado": f"{grupo} {i}", "grupo": grupo, "voto": voto}
        )
    totales = {
        "asentimiento": "No",
        "presentes": cuenta["Sí"] + cuenta["No"] + cuenta["Abstención"],
        "afavor": cuenta["Sí"], "enContra": cuenta["No"],
        "abstenciones": cuenta["Abstención"], "noVotan": cuenta["No vota"],
    }
    if totales_sin_nominal:
        totales.update(totales_sin_nominal)
    return {
        "informacion": {
            "sesion": sesion, "numeroVotacion": numero, "fecha": fecha,
            "titulo": titulo, "textoExpediente": expediente,
        },
        "totales": totales,
        "votaciones": individuales,
    }


def _votos_leg1() -> list[tuple[str, str]]:
    """Leg1: el bloque PSOE–Sumar a favor, PP y Vox en contra, Mixto abstenido."""
    return [
        ("GS", "Sí"), ("GS", "Sí"), ("GP", "No"), ("GP", "No"), ("GVOX", "No"),
        ("GSUMAR", "Sí"), ("GR", "Sí"), ("GJxCAT", "Sí"), ("GEH Bildu", "Sí"),
        ("GV (EAJ-PNV)", "Sí"), ("GMx", "Abstención"), ("GMx", "Abstención"),
    ]


def _votos_leg3() -> list[tuple[str, str]]:
    """Leg3: se invierte el guion y el Mixto empata por dentro (sin postura)."""
    return [
        ("GS", "No"), ("GS", "No"), ("GP", "Sí"), ("GP", "Sí"), ("GVOX", "Sí"),
        ("GSUMAR", "No"), ("GR", "No"), ("GJxCAT", "No"), ("GEH Bildu", "No"),
        ("GV (EAJ-PNV)", "No"), ("GMx", "Sí"), ("GMx", "No"),
    ]


def _base(tmp_path: Path) -> Path:
    """Mini-XV: 8 nominales (con el arco de la regularización) + 1 suplicatorio."""
    v1 = _votos_leg1()
    v3 = _votos_leg3()
    v34 = [
        ("GS", "Sí"), ("GS", "Sí"), ("GP", "Sí"), ("GP", "Sí"), ("GVOX", "No"),
        ("GSUMAR", "Sí"), ("GR", "Sí"), ("GJxCAT", "Sí"), ("GEH Bildu", "Sí"),
        ("GV (EAJ-PNV)", "Sí"), ("GMx", "Sí"), ("GMx", "Sí"),
    ]
    v46 = [
        ("GVOX", "Sí"), ("GS", "No"), ("GS", "No"), ("GP", "No"), ("GP", "No"),
        ("GSUMAR", "No"), ("GR", "No"), ("GJxCAT", "No"), ("GEH Bildu", "No"),
        ("GV (EAJ-PNV)", "No"), ("GMx", "No"), ("GMx", "No"),
    ]
    v85 = [
        ("GVOX", "Sí"), ("GS", "No"), ("GS", "No"), ("GP", "Abstención"),
        ("GP", "Abstención"), ("GSUMAR", "No"), ("GR", "No"), ("GJxCAT", "No"),
        ("GEH Bildu", "No"), ("GV (EAJ-PNV)", "No"), ("GMx", "No"), ("GMx", "No"),
    ]
    v95 = [
        ("GSUMAR", "Sí"), ("GR", "Sí"), ("GEH Bildu", "Sí"), ("GMx", "Sí"),
        ("GMx", "Sí"), ("GS", "Abstención"), ("GS", "Abstención"), ("GP", "No"),
        ("GP", "No"), ("GJxCAT", "No"), ("GV (EAJ-PNV)", "No"), ("GVOX", "No"),
    ]
    v131 = [
        ("GP", "Sí"), ("GP", "Sí"), ("GVOX", "Sí"), ("GS", "No"), ("GS", "No"),
        ("GSUMAR", "No"), ("GR", "No"), ("GJxCAT", "No"), ("GEH Bildu", "No"),
        ("GV (EAJ-PNV)", "No"), ("GMx", "No"), ("GMx", "No"),
    ]
    registros = [
        _registro(1, 1, "1/1/2026", "Sesión de prueba.", "Votación de prueba uno", v1),
        _registro(2, 1, "1/1/2026", "Sesión de prueba.", "Votación de prueba dos", v1),
        _registro(3, 1, "2/1/2026", "Sesión de prueba.", "Votación de prueba tres", v3),
        # suplicatorio: sin voto individual, pero con totales reales
        _registro(4, 1, "2/1/2026", "Sesión de prueba.", "Suplicatorio de prueba", [],
                  totales_sin_nominal={"presentes": 8, "afavor": 5, "enContra": 3}),
        # el arco de la regularización (mismas sesiones que la XV)
        _registro(34, 1, "9/4/2024", "Toma en consideración de Proposiciones de Ley.",
                  "Proposición de Ley para la regulariza de prueba (expediente 120/000026/0000 de la XIV)", v34),
        _registro(46, 21, "13/6/2024", "Debates de totalidad de iniciativas legislativas.",
                  "Enmienda a la totalidad de texto alternativo sobre la regulariza de prueba", v46),
        _registro(85, 6, "12/12/2024", "Mociones consecuencia de interpelaciones urgentes.",
                  "Moción sobre la política de regulariza de 900.000 inmigrantes", v85),
        _registro(95, 7, "26/2/2025", "Proposiciones no de Ley.",
                  "Proposición no de Ley de la Sra. Belarra Urteaga relativa a la regulariza de personas migrantes", v95),
        _registro(131, 1, "16/9/2025", "Toma en consideración de Proposiciones de Ley.",
                  "Proposición de Ley Orgánica para restringir la regulariza por arraigo", v131),
    ]
    raw = tmp_path / "raw"
    raw.mkdir()
    for i, reg in enumerate(registros, start=1):
        (raw / f"VOT_{i:02d}.json").write_text(json.dumps(reg), encoding="utf-8")
    destino = tmp_path / "congreso.sqlite"
    exportar(sorted(raw.rglob("VOT_*.json")), destino, "XV")
    return destino


def _pct(ac, a: str, b: str) -> dict:
    return next(x for x in ac if {x["a"], x["b"]} == {a, b})


def test_resumen_y_fechas(tmp_path):
    bd = _base(tmp_path)
    r = resumen(bd, "XV")
    assert r == {
        "votaciones": 9, "votos": 96, "nominales": 8, "no_nominales": 1,
        "mas_si": 4, "mas_no": 4, "empates": 1, "filas_grupo_vacio": 0,
    }
    assert extremos_fecha(bd, "XV") == ("9/4/2024", "2/1/2026")
    orden = grupos_ordenados(bd, "XV")
    assert set(orden) == {g for g, _ in GRUPOS_PRUEBA}
    assert set(orden[:2]) == {"GS", "GP"}  # los dos grandes, por tamaño
    assert orden[-1] == "GMx"  # el Mixto, aparte y al final


def test_posturas_mayoria_empates_y_silencios(tmp_path):
    bd = _base(tmp_path)
    p = posturas(bd, "XV")
    assert p["Leg1-001"] == {
        "GS": "Sí", "GP": "No", "GVOX": "No", "GSUMAR": "Sí", "GR": "Sí",
        "GJxCAT": "Sí", "GEH Bildu": "Sí", "GV (EAJ-PNV)": "Sí",
        "GMx": "Abstención",
    }
    assert p["Leg85-006"]["GP"] == "Abstención"  # el PP se abstiene en bloque
    assert p["Leg95-007"]["GS"] == "Abstención"  # el PSOE se abstiene
    # el empate interno del Mixto en Leg3 lo deja SIN postura: fuera del dict
    assert "GMx" not in p["Leg3-001"]
    assert "Leg4-001" not in p  # suplicatorio: fuera del análisis por grupos


def test_acuerdos_por_par(tmp_path):
    bd = _base(tmp_path)
    ac = acuerdos(bd, "XV")
    bildu_erc = _pct(ac, "GEH Bildu", "GR")
    assert bildu_erc == {"a": "GEH Bildu", "b": "GR", "coinciden": 8, "n": 8, "pct": 100.0}
    gs_gp = _pct(ac, "GS", "GP")
    assert gs_gp == {"a": "GP", "b": "GS", "coinciden": 2, "n": 8, "pct": 25.0}
    gp_vox = _pct(ac, "GP", "GVOX")
    assert gp_vox == {"a": "GP", "b": "GVOX", "coinciden": 5, "n": 8, "pct": 62.5}
    gs_vox = _pct(ac, "GS", "GVOX")
    assert gs_vox == {"a": "GS", "b": "GVOX", "coinciden": 0, "n": 8, "pct": 0.0}
    gs_gsumar = _pct(ac, "GS", "GSUMAR")
    assert gs_gsumar["pct"] == 87.5 and gs_gsumar["coinciden"] == 7
    # el Mixto pierde el denominador donde empata (Leg3): n=7 en sus pares
    gs_gmx = _pct(ac, "GS", "GMx")
    assert gs_gmx == {"a": "GMx", "b": "GS", "coinciden": 4, "n": 7, "pct": 57.1}


def test_cohesion(tmp_path):
    bd = _base(tmp_path)
    coh = {c["grupo"]: c for c in cohesion(bd, "XV")}
    assert coh["GS"]["media"] == 1.0 and coh["GS"]["unanimes"] == 100.0
    assert coh["GS"]["n"] == 8
    assert coh["GMx"]["media"] == 0.938  # el empate interno de Leg3 baja la media
    assert coh["GMx"]["unanimes"] == 87.5
    assert cohesion(bd, "XV")[-1]["grupo"] == "GMx"  # al final, siempre


def test_extremos(tmp_path):
    bd = _base(tmp_path)
    e = extremos(bd, "XV", min_expresados=10, cuantos=3)
    assert e["consensuadas"][0]["id"] == "Leg34-001"  # 11–1: la cuota de Sí más alta
    assert e["consensuadas"][0]["si"] == 11 and e["consensuadas"][0]["no"] == 1
    assert e["divididas"][0]["id"] == "Leg95-007"  # 5–5: empate literal
    assert e["empates"] == 1
    # con la participación mínima de producción (300), esta mini-base no llega
    assert extremos(bd, "XV")["consensuadas"] == []


def test_traza_de_la_regularizacion(tmp_path):
    bd = _base(tmp_path)
    t = traza(bd, "XV", "regulariza")
    assert [v["id"] for v in t] == [
        "Leg34-001", "Leg46-021", "Leg85-006", "Leg95-007", "Leg131-001",
    ]
    assert t[0]["grupos"]["GP"]["postura"] == "Sí"  # el PP vota Sí en la toma
    assert t[1]["grupos"]["GP"]["postura"] == "No"
    assert t[2]["grupos"]["GP"]["postura"] == "Abstención"
    assert t[3]["grupos"]["GS"]["postura"] == "Abstención"
    assert t[4]["grupos"]["GP"]["postura"] == "Sí" and t[4]["grupos"]["GVOX"]["postura"] == "Sí"
    assert t[4]["si"] == 3 and t[4]["no"] == 9
    assert t[0]["fuente"]  # cada votación lleva su registro oficial


def test_voto_individual(tmp_path):
    bd = _base(tmp_path)
    assert voto_individual(bd, "Leg34-001", "GS", "Sí") == ["GS 1", "GS 2"]
    assert voto_individual(bd, "Leg95-007", "GP", "Sí") == []


def test_acuerdos_por_tema_filtrado(tmp_path):
    """Sin temas cargados no hay desglose; con menos de 30, tampoco (regla n≥30)."""
    from congreso.exportar_sqlite import exportar_temas

    bd = _base(tmp_path)
    assert acuerdos_por_tema(bd, "XV") == {}
    exportar_temas([("Leg1-001", "prueba")], bd)
    assert acuerdos_por_tema(bd, "XV") == {}  # 8 votaciones < 30: se filtra
