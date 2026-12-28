"""La línea de comandos de punta a punta, en la ciudad chica (``--rapido``)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from geomodelo.cli import main
from geomodelo.decision import decidir
from geomodelo.pipeline import Resultado
from geomodelo.reporte import BLOQUES, actualizar_readme, marcas
from geomodelo.vias import Via


def test_build_escribe_las_salidas(tmp_path: Path, ruta_vias: Path) -> None:
    assert main(["build", "--rapido", "--vias", str(ruta_vias), "--salidas", str(tmp_path)]) == 0
    nombres = (
        "hexagonos.geojson",
        "mejores_sitios.csv",
        "validacion.csv",
        "tiendas.csv",
        "comparacion.csv",
        "linea_base.csv",
        "sensibilidad.csv",
        "quiebres.csv",
        "decision.json",
        "resumen.json",
    )
    for nombre in nombres:
        assert (tmp_path / nombre).stat().st_size > 0
        # También en Windows: si no, el CI ve cambios en salidas que no cambiaron.
        assert b"\r" not in (tmp_path / nombre).read_bytes(), nombre
    geo = json.loads((tmp_path / "hexagonos.geojson").read_text(encoding="utf-8"))
    assert geo["type"] == "FeatureCollection"
    assert all(f["geometry"]["type"] == "Polygon" for f in geo["features"])
    resumen = json.loads((tmp_path / "resumen.json").read_text(encoding="utf-8"))
    with (tmp_path / "validacion.csv").open(encoding="utf-8") as archivo:
        assert len(list(csv.DictReader(archivo))) == resumen["red_propia"]["tiendas"]
    assert resumen["candidatos"]["canibalizacion_negativa"] == 0
    with (tmp_path / "mejores_sitios.csv").open(encoding="utf-8") as archivo:
        mejores = list(csv.DictReader(archivo))
    margenes = [int(fila["margen_bs"]) for fila in mejores]
    assert margenes == sorted(margenes, reverse=True)  # el ranking principal es por margen
    assert {"venta_neta_bs", "puesto_venta_neta", "alquiler_bs_m2"} <= set(mejores[0])
    decision = json.loads((tmp_path / "decision.json").read_text(encoding="utf-8"))
    assert decision["unidades"]["horizonte"] == "mensual"
    assert decision["comparacion"]["sitios"][0]["h3"] == mejores[0]["h3"]


def test_report_escribe_figuras_y_no_toca_el_readme(tmp_path: Path, ruta_vias: Path) -> None:
    readme = tmp_path / "README.md"
    readme.write_text("<!-- cifras:inicio -->\n<!-- cifras:fin -->\n", encoding="utf-8")
    argumentos = ["report", "--rapido", "--vias", str(ruta_vias), "--figuras", str(tmp_path / "img")]
    assert main([*argumentos, "--salidas", str(tmp_path), "--readme", str(readme)]) == 0
    for nombre in ("demanda.png", "venta_neta.png", "validacion.png", "comparacion.png", "sensibilidad.png"):
        assert (tmp_path / "img" / nombre).read_bytes()[:4] == b"\x89PNG"
    assert b"\r" not in (tmp_path / "reporte.md").read_bytes()
    reporte = (tmp_path / "reporte.md").read_text(encoding="utf-8")
    assert "MAPE" in reporte
    assert "Qué dato de campo cambiaría la decisión" in reporte
    assert "Quiebres" in reporte
    assert readme.read_text(encoding="utf-8") == "<!-- cifras:inicio -->\n<!-- cifras:fin -->\n"


def test_export_web_compara_claves(tmp_path: Path, ruta_vias: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["export-web", "--rapido", "--vias", str(ruta_vias), "--destino", str(tmp_path)]) == 0
    salida = capsys.readouterr().out
    assert "Mismas claves" in salida
    assert "agrega comparacion, sensibilidad, linea_base" in salida
    # Una referencia con una clave que falta hace fallar el comando.
    referencia = tmp_path / "ref"
    referencia.mkdir()
    datos = json.loads((tmp_path / "geomodelo.json").read_text(encoding="utf-8"))
    datos["resumen"]["clave_nueva"] = 1
    (referencia / "geomodelo.json").write_text(json.dumps(datos), encoding="utf-8")
    (referencia / "vias.json").write_text((tmp_path / "vias.json").read_text(encoding="utf-8"), encoding="utf-8")
    argumentos = ["export-web", "--rapido", "--vias", str(ruta_vias), "--destino", str(tmp_path / "otra")]
    assert main([*argumentos, "--referencia", str(referencia)]) == 1
    assert "clave_nueva" in capsys.readouterr().err


def test_readme_con_todos_los_bloques(tmp_path: Path, vias: list[Via], resultado_chico: Resultado) -> None:
    """``actualizar_readme`` reemplaza cada bloque entre sus marcas y deja el resto igual."""
    dec = decidir(resultado_chico)
    partes = ["# Título", ""]
    for nombre in BLOQUES:
        inicio, fin = marcas(nombre)
        partes += [f"## {nombre or 'principal'}", inicio, "viejo", fin, "texto a mano", ""]
    readme = tmp_path / "README.md"
    readme.write_text("\n".join(partes), encoding="utf-8")
    assert actualizar_readme(readme, resultado_chico, dec)
    texto = readme.read_text(encoding="utf-8")
    assert "viejo" not in texto
    assert texto.count("texto a mano") == len(BLOQUES)
    assert "El sitio que elige el modelo: sitio 1" in texto
    assert "**Recomendación: " in texto  # el bloque titular
    assert "La regla simple:" in texto
    assert "La regla de gasto por tienda:" in texto
    assert b"\r" not in readme.read_bytes()
    # Sin el bloque principal no se toca nada.
    otro = tmp_path / "OTRO.md"
    otro.write_text("<!-- cifras-datos:inicio -->\nviejo\n<!-- cifras-datos:fin -->\n", encoding="utf-8")
    assert not actualizar_readme(otro, resultado_chico, dec)
    assert "viejo" in otro.read_text(encoding="utf-8")
