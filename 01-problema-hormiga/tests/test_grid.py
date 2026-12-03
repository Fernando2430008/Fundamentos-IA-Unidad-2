"""Pruebas para el modelo de cuadrícula y mapas ASCII."""

import pytest

from ant_solver.grid import (
    Terrain,
    create_preset_maps,
    generate_random_map,
    parse_ascii_map,
)


def test_parse_ascii_map_and_terrain_costs():
    grid = parse_ascii_map(
        """
        S . , : ~
        # . F . G
        """
    )
    assert grid.rows == 2
    assert grid.cols == 5
    assert grid.start == (0, 0)
    assert grid.goal == (1, 4)
    assert grid.foods == [(1, 2)]
    assert grid.cell_cost((0, 1)) == Terrain.PLAIN.cost == 1.0
    assert grid.cell_cost((0, 2)) == Terrain.GRASS.cost == 2.0
    assert grid.cell_cost((0, 3)) == Terrain.SAND.cost == 3.0
    assert grid.cell_cost((0, 4)) == Terrain.MUD.cost == 5.0
    assert not grid.is_walkable((1, 0))


def test_parse_ascii_map_rejects_invalid_inputs():
    with pytest.raises(ValueError, match="vacío"):
        parse_ascii_map("   ")

    with pytest.raises(ValueError, match="inicio"):
        parse_ascii_map(". . G")

    with pytest.raises(ValueError, match="meta"):
        parse_ascii_map("S . .")

    with pytest.raises(ValueError, match="misma longitud"):
        parse_ascii_map("S . G\n. .")

    with pytest.raises(ValueError, match="desconocido"):
        parse_ascii_map("S ? G")


def test_presets_and_random_map_are_valid():
    presets = create_preset_maps()
    assert {"terrenos_variables", "laberinto_alimentos", "jardin_abierto"} <= set(presets.keys())
    for gmap in presets.values():
        assert len(gmap.foods) >= 2
        assert gmap.is_walkable(gmap.start)
        assert gmap.is_walkable(gmap.goal)

    rnd = generate_random_map(rows=8, cols=10, num_foods=4, seed=123)
    assert rnd.rows == 8 and rnd.cols == 10
    assert len(rnd.foods) == 4
    assert rnd.is_walkable(rnd.start)
    assert rnd.is_walkable(rnd.goal)
    assert all(rnd.is_walkable(f) for f in rnd.foods)
