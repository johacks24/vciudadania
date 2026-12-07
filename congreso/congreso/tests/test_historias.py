"""Tests sin red de las historias (B y C): trazabilidad y elementos completos.

La base sintética (misma que test_analisis) reproduce en miniatura el arco de la
regularización, así que la historia 2 se puede asertar completa: sus cinco pasos,
sus enlaces a ficha y a registro oficial, y sus frases clave. Lección 4x4 nº 6:
se asertan elementos COMPLETOS, no subcadenas sueltas.
"""

import re
from pathlib import Path

from congreso.exportar_historias import generar_historias
from congreso.exportar_sqlite import exportar_diputados
from congreso.modelo import Diputado
from congreso.tests.test_analisis import GRUPOS_PRUEBA, _base


def _plano(html: str) -> str:
    """El texto con blancos normalizados: el HTML envuelve líneas, el navegador colapsa."""
    return re.sub(r"\s+", " ", html)

NOMBRES_OFICIALES = {
    "GS": "Grupo Parlamentario Socialista",
    "GP": "Grupo Parlamentario Popular en el Congreso",
    "GVOX": "Grupo Parlamentario VOX",
    "GSUMAR": "Grupo Parlamentario Plurinacional SUMAR",
    "GR": "Grupo Parlamentario Republicano",
    "GJxCAT": "Grupo Parlamentario Junts per Catalunya",
    "GEH Bildu": "Grupo Parlamentario Euskal Herria Bildu",
    "GV (EAJ-PNV)": "Grupo Parlamentario Vasco (EAJ-PNV)",
    "GMx": "Grupo Parlamentario Mixto",
}


def _base_completa(tmp_path: Path) -> Path:
    """La base del análisis + la tabla de diputados (la historia la consulta)."""
    bd = _base(tmp_path)
    diputados = []
    for grupo, n in GRUPOS_PRUEBA:
        for i in range(1, n + 1):
            diputados.append(
                Diputado(
                    legislatura="XV", nombre=f"{grupo} {i}", circunscripcion="Prueba",
                    formacion=f"FORMACION {grupo}" if grupo != "GMx" else f"PRUEBA-{i}",
                    grupo=NOMBRES_OFICIALES[grupo], fecha_alta="01/09/2023",
                    fecha_condicion_plena="", fecha_alta_grupo="01/09/2023",
                    fecha_baja="", fecha_baja_grupo="", biografia="",
                )
            )
    exportar_diputados(diputados, bd, "XV")
    return bd


def test_las_historias_se_generan_y_son_deterministas(tmp_path):
    bd = _base_completa(tmp_path)
    destino = tmp_path / "historias"
    rutas = generar_historias(bd, destino, "XV")
    assert [p.name for p in rutas] == [
        "geografia-del-acuerdo.html", "regularizacion.html",
    ]
    primera = [p.read_bytes() for p in rutas]
    generar_historias(bd, destino, "XV")
    assert primera == [p.read_bytes() for p in rutas]  # regenerar: bytes idénticos


def test_historia_1_elementos_completos(tmp_path):
    bd = _base_completa(tmp_path)
    destino = tmp_path / "historias"
    generar_historias(bd, destino, "XV")
    h = (destino / "geografia-del-acuerdo.html").read_text(encoding="utf-8")

    assert "<title>La geografía del acuerdo — vCiudadania</title>" in h
    # trazabilidad: enlace a la fuente de datos; sin extremos medidos en la
    # mini-XV (exige 300 expresados), la historia aún no enlaza fichas
    assert 'href="https://www.congreso.es/es/opendata"' in h
    assert 'href="../votacion/' not in h
    # el relato redactado solo sale si los datos lo confirman: aquí Bildu–ERC
    # coincide al 100 % y es la pareja máxima → variante de la XV
    assert "no es la coalición de gobierno" in h
    assert "es EH Bildu y ERC, con 100,0&nbsp;%" in h
    # cifras calculadas, no hardcodeadas (8 grupos cohesionados en la mini-XV:
    # el Mixto baja a 0,938 por su empate interno)
    assert "8 de 9" in h and "8 votaciones nominales" in h
    # con menos de 30 votaciones por tema, el paso por tema cae al texto honesto
    assert "no hay retrato que contar" in h
    assert "La de menos margen" not in h  # sin votaciones con 300 expresados
    # sistema visual y neutralidad
    assert "Referencias de diseño" in h and "pudding.cool" in h
    assert "no se valora ni se recomienda votar a nadie" in _plano(h)
    assert 'aria-label="Matriz de coincidencia entre los grupos de la XV"' in h
    # el color de grupo (ADR-0007) no aparece en las historias
    assert "#e30613" not in h and "#1d84ce" not in h


def test_historia_2_la_traza_completa(tmp_path):
    bd = _base_completa(tmp_path)
    destino = tmp_path / "historias"
    generar_historias(bd, destino, "XV")
    h = (destino / "regularizacion.html").read_text(encoding="utf-8")

    assert "<title>El expediente de la regularización — vCiudadania</title>" in h
    # la ILP citada con su fuente oficial (BOCG de la XIV)
    assert "https://www.congreso.es/public_oficiales/L14/CONG/BOCG/B/BOCG-14-B-330-1.PDF" in h
    # los cinco pasos, cada uno con su ficha y su registro oficial
    for vid in ("Leg34-001", "Leg46-021", "Leg85-006", "Leg95-007", "Leg131-001"):
        assert f'href="../votacion/{vid}.html"' in h
    assert "Admitir a trámite no es aprobar" in h
    assert "Belarra Urteaga" in h
    # el margen del final se calcula de los datos (9 No − 3 Sí = 6)
    assert "El final, a 6 votos" in h
    # el expediente se queda en comisión: sin dictamen final en el registro
    assert "nunca llegó a votarse" in h
    # la retícula de posturas: grupos × votaciones
    assert 'aria-label="Postura de cada grupo en cada votación de la traza"' in h
    # y las fuentes de cada votación al pie del método
    assert "Referencias de diseño" in h
    assert "no se valora ni se recomienda votar a nadie" in _plano(h)


def test_historia_2_exige_la_traza_de_la_xv(tmp_path):
    """La historia 2 es la crónica de UNA traza: si cambian los datos, falla alto."""
    bd = _base_completa(tmp_path)
    destino = tmp_path / "historias"
    generar_historias(bd, destino, "XV")  # la mini-XV tiene exactamente 5: ok
    (destino / "regularizacion.html").unlink()
    import sqlite3

    con = sqlite3.connect(bd)
    con.execute("UPDATE votaciones SET texto_expediente = 'sin la palabra'")
    con.commit()
    con.close()
    try:
        generar_historias(bd, destino, "XV")
    except ValueError as e:
        assert "5 votaciones" in str(e)
    else:
        raise AssertionError("debía fallar: la traza ya no son 5 votaciones")
