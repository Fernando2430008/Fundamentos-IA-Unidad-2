"""Pruebas unitarias para BFS, Dijkstra, A* y admisibilidad de la heurística."""

from ant_solver.algorithms import (
    admissible_heuristic,
    astar,
    bfs,
    compare_algorithms,
    dijkstra,
)
from ant_solver.grid import GridMap, Terrain, create_preset_maps, parse_ascii_map


def test_bfs_vs_dijkstra_and_astar_on_weighted_terrain():
    # Ruta directa corta atraviesa lodo (costo 5); rodeo por pasto/llanura es más barato.
    grid = parse_ascii_map(
        """
        . . . . .
        S ~ ~ F G
        . . . . .
        """
    )
    res_bfs = bfs(grid)
    res_dijkstra = dijkstra(grid)
    res_astar = astar(grid)

    assert res_bfs.found and res_dijkstra.found and res_astar.found
    # BFS cruza directamente en 4 pasos: costo 5 + 5 + 1 + 1 = 12
    assert res_bfs.steps_count == 4
    assert res_bfs.total_cost == 12.0

    # Dijkstra y A* rodean el lodo: costo óptimo = 6.0
    assert res_dijkstra.total_cost == 6.0
    assert res_astar.total_cost == 6.0
    assert res_astar.expanded_nodes <= res_dijkstra.expanded_nodes


def test_multiple_foods_collected_in_optimal_order():
    # Alimento 1 está lejos a la derecha; Alimento 2 está junto al inicio.
    grid = parse_ascii_map(
        """
        S . F . . . F . G
        """
    )
    for fn in (bfs, dijkstra, astar):
        res = fn(grid)
        assert res.found
        assert set(res.food_order) == set(grid.foods)
        assert res.path[0] == grid.start
        assert res.path[-1] == grid.goal
        assert res.total_cost == 8.0


def test_any_order_collection_avoids_suboptimal_backtracking():
    # F1 está en (0, 6) y F2 en (0, 2); si recogiera en orden inverso sería mucho más largo.
    grid = parse_ascii_map(
        """
        . . F . . . F . .
        . . . . . . . . .
        S . . . . . . . G
        """
    )
    res_dijk = dijkstra(grid)
    res_astar = astar(grid)
    assert res_dijk.found and res_astar.found
    assert res_dijk.total_cost == res_astar.total_cost == 12.0
    # Primero debe recoger el alimento de la izquierda (0, 2) y luego (0, 6).
    assert res_astar.food_order == [(0, 2), (0, 6)]


def test_heuristic_is_admissible_against_exact_dijkstra_from_start():
    presets = create_preset_maps()
    for gmap in presets.values():
        res_dijk = dijkstra(gmap, record_trace=True)
        res_astar = astar(gmap, record_trace=True)
        assert res_dijk.found and res_astar.found
        assert res_astar.total_cost == res_dijk.total_cost

        # Desde el estado inicial, h(s0) debe ser <= costo real óptimo h*(s0)
        h0 = admissible_heuristic(gmap, gmap.start, 0)
        assert h0 <= res_dijk.total_cost + 1e-9

        # En todo paso de A*, f(s) = g(s) + h(s) <= costo óptimo total
        for step in res_astar.trace:
            assert step.f_cost <= res_dijk.total_cost + 1e-9


def test_zero_foods_and_food_on_start():
    grid_no_food = parse_ascii_map(
        """
        S . .
        # # .
        . . G
        """
    )
    res = astar(grid_no_food)
    assert res.found
    assert res.food_order == []
    assert res.total_cost == 4.0

    # Alimento en la misma celda de inicio
    grid_start_food = GridMap(
        rows=2,
        cols=3,
        terrains=[[Terrain.PLAIN] * 3, [Terrain.PLAIN] * 3],
        start=(0, 0),
        goal=(1, 2),
        foods=[(0, 0), (0, 2)],
    )
    res2 = astar(grid_start_food)
    assert res2.found
    assert set(res2.food_order) == {(0, 0), (0, 2)}
    assert res2.total_cost == 3.0


def test_unreachable_goal_or_food_returns_not_found():
    grid_blocked_food = parse_ascii_map(
        """
        S . # F
        . . # #
        . . . G
        """
    )
    results = compare_algorithms(grid_blocked_food)
    for res in results.values():
        assert not res.found
        assert res.path == []
        assert res.total_cost == float("inf")


def test_presets_comparison_astar_never_worse_cost_and_fewer_or_equal_expansions():
    presets = create_preset_maps()
    for name, gmap in presets.items():
        results = compare_algorithms(gmap, record_trace=True)
        assert all(r.found for r in results.values()), f"Preset {name} sin solución"
        assert results["A*"].total_cost == results["Dijkstra"].total_cost
        assert results["A*"].total_cost <= results["BFS"].total_cost
        assert results["A*"].expanded_nodes <= results["Dijkstra"].expanded_nodes
