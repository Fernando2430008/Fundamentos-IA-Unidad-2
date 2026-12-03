"""Implementación desde cero de BFS, Dijkstra y A* para el problema de la hormiga."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import heapq
import time
from typing import Callable

from ant_solver.grid import Coord, GridMap

State = tuple[int, int, int]  # (fila, columna, bitmask_alimentos)


@dataclass(frozen=True)
class SearchStep:
    """Instantánea de un paso de expansión para visualización paso a paso."""

    step_index: int
    current: Coord
    collected_mask: int
    collected_count: int
    total_foods: int
    g_cost: float
    h_cost: float
    f_cost: float
    explored_cells: frozenset[Coord]
    frontier_cells: frozenset[Coord]


@dataclass
class SearchResult:
    """Resultado completo de la ejecución de un algoritmo de búsqueda."""

    algorithm: str
    found: bool
    path: list[Coord] = field(default_factory=list)
    state_path: list[State] = field(default_factory=list)
    total_cost: float = float("inf")
    steps_count: int = 0
    expanded_nodes: int = 0
    generated_nodes: int = 0
    elapsed_ms: float = 0.0
    trace: list[SearchStep] = field(default_factory=list)
    food_order: list[Coord] = field(default_factory=list)
    notes: str = ""


def manhattan(a: Coord, b: Coord) -> int:
    """Distancia Manhattan entre dos celdas de la cuadrícula."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _mst_manhattan_weight(points: list[Coord]) -> int:
    """Peso del Árbol de Expansión Mínima (Prim) usando distancia Manhattan."""
    n = len(points)
    if n <= 1:
        return 0
    in_tree = [False] * n
    min_dist = [10**9] * n
    min_dist[0] = 0
    total = 0

    for _ in range(n):
        u = -1
        best = 10**9
        for i in range(n):
            if not in_tree[i] and min_dist[i] < best:
                best = min_dist[i]
                u = i
        in_tree[u] = True
        total += best
        pu = points[u]
        for v in range(n):
            if not in_tree[v]:
                d = manhattan(pu, points[v])
                if d < min_dist[v]:
                    min_dist[v] = d
    return total


def admissible_heuristic(grid: GridMap, pos: Coord, collected_mask: int) -> float:
    """Heurística admisible para múltiples alimentos sin orden fijo + celda meta.

    Combina dos cotas inferiores estrictas multiplicadas por el menor costo de celda
    transitable ``c_min``:
      1. Cota por alimento pendiente más lejano: ``max_{f in R}(d(pos, f) + d(f, goal))``.
      2. Árbol de Expansión Mínima (MST) sobre ``{pos} U R U {goal}``.
    Al tomar el máximo de ambas cotas inferiores y multiplicarlo por ``c_min``,
    se garantiza que ``h(s) <= h*(s)`` para cualquier mapa con costos positivos.
    """
    c_min = grid.min_step_cost()
    remaining = [
        food for idx, food in enumerate(grid.foods) if not (collected_mask & (1 << idx))
    ]
    if not remaining:
        return c_min * manhattan(pos, grid.goal)

    via_food_bound = max(
        manhattan(pos, food) + manhattan(food, grid.goal) for food in remaining
    )
    mst_bound = _mst_manhattan_weight([pos, *remaining, grid.goal])
    return c_min * max(via_food_bound, mst_bound)


def _initial_state(grid: GridMap, food_map: dict[Coord, int]) -> State:
    mask = 0
    if grid.start in food_map:
        mask |= 1 << food_map[grid.start]
    return (grid.start[0], grid.start[1], mask)


def _reconstruct_path(
    parents: dict[State, State | None],
    goal_state: State,
    grid: GridMap,
) -> tuple[list[Coord], list[State], float, list[Coord]]:
    state_path: list[State] = []
    cur: State | None = goal_state
    while cur is not None:
        state_path.append(cur)
        cur = parents[cur]
    state_path.reverse()

    coord_path = [(s[0], s[1]) for s in state_path]
    # El costo real del recorrido suma el costo de entrar a cada celda desde el paso 1.
    total_terrain_cost = sum(grid.cell_cost(pos) for pos in coord_path[1:])

    food_order: list[Coord] = []
    seen_mask = 0
    food_map = grid.food_index_map()
    for s in state_path:
        pos = (s[0], s[1])
        if pos in food_map:
            bit = 1 << food_map[pos]
            if not (seen_mask & bit):
                seen_mask |= bit
                food_order.append(pos)

    return coord_path, state_path, total_terrain_cost, food_order


def bfs(grid: GridMap, record_trace: bool = True) -> SearchResult:
    """Búsqueda en Anchura (BFS): minimiza el número de pasos ignorando pesos del terreno."""
    t0 = time.perf_counter()
    food_map = grid.food_index_map()
    total_foods = len(grid.foods)
    all_mask = (1 << total_foods) - 1
    start_state = _initial_state(grid, food_map)

    queue: deque[tuple[State, int]] = deque([(start_state, 0)])
    visited: set[State] = {start_state}
    parents: dict[State, State | None] = {start_state: None}

    expanded = 0
    generated = 1
    explored_cells: set[Coord] = set()
    frontier_coords: dict[Coord, int] = {grid.start: 1}
    trace: list[SearchStep] = []

    while queue:
        state, depth = queue.popleft()
        r, c, mask = state
        pos = (r, c)
        frontier_coords[pos] -= 1
        if frontier_coords[pos] <= 0:
            frontier_coords.pop(pos, None)

        expanded += 1
        explored_cells.add(pos)

        if record_trace:
            trace.append(
                SearchStep(
                    step_index=expanded - 1,
                    current=pos,
                    collected_mask=mask,
                    collected_count=mask.bit_count(),
                    total_foods=total_foods,
                    g_cost=float(depth),
                    h_cost=0.0,
                    f_cost=float(depth),
                    explored_cells=frozenset(explored_cells),
                    frontier_cells=frozenset(frontier_coords.keys()),
                )
            )

        if pos == grid.goal and mask == all_mask:
            coord_path, state_path, terrain_cost, food_order = _reconstruct_path(
                parents, state, grid
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return SearchResult(
                algorithm="BFS",
                found=True,
                path=coord_path,
                state_path=state_path,
                total_cost=terrain_cost,
                steps_count=len(coord_path) - 1,
                expanded_nodes=expanded,
                generated_nodes=generated,
                elapsed_ms=elapsed_ms,
                trace=trace,
                food_order=food_order,
                notes="BFS minimiza la cantidad de pasos sin ponderar el costo del terreno.",
            )

        for nr, nc in grid.neighbors(pos):
            nmask = mask
            if (nr, nc) in food_map:
                nmask |= 1 << food_map[(nr, nc)]
            nxt_state: State = (nr, nc, nmask)
            if nxt_state not in visited:
                visited.add(nxt_state)
                parents[nxt_state] = state
                queue.append((nxt_state, depth + 1))
                generated += 1
                frontier_coords[(nr, nc)] = frontier_coords.get((nr, nc), 0) + 1

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return SearchResult(
        algorithm="BFS",
        found=False,
        expanded_nodes=expanded,
        generated_nodes=generated,
        elapsed_ms=elapsed_ms,
        trace=trace,
        notes="No existe una ruta válida que recoja todos los alimentos y alcance la meta.",
    )


def _best_first_search(
    grid: GridMap,
    algorithm_name: str,
    heuristic_fn: Callable[[GridMap, Coord, int], float],
    record_trace: bool = True,
) -> SearchResult:
    """Motor común para Dijkstra (h = 0) y A* (h admisible) sobre estados (r, c, mask)."""
    t0 = time.perf_counter()
    food_map = grid.food_index_map()
    total_foods = len(grid.foods)
    all_mask = (1 << total_foods) - 1
    start_state = _initial_state(grid, food_map)

    h0 = heuristic_fn(grid, grid.start, start_state[2])
    counter = 0
    heap: list[tuple[float, float, int, float, State]] = [
        (h0, h0, counter, 0.0, start_state)
    ]
    best_g: dict[State, float] = {start_state: 0.0}
    parents: dict[State, State | None] = {start_state: None}
    closed: set[State] = set()

    expanded = 0
    generated = 1
    explored_cells: set[Coord] = set()
    frontier_coords: dict[Coord, int] = {grid.start: 1}
    trace: list[SearchStep] = []

    while heap:
        f_val, h_val, _, g_val, state = heapq.heappop(heap)
        r, c, mask = state
        pos = (r, c)

        frontier_coords[pos] -= 1
        if frontier_coords[pos] <= 0:
            frontier_coords.pop(pos, None)

        if state in closed or g_val > best_g.get(state, float("inf")):
            continue

        closed.add(state)
        expanded += 1
        explored_cells.add(pos)

        if record_trace:
            trace.append(
                SearchStep(
                    step_index=expanded - 1,
                    current=pos,
                    collected_mask=mask,
                    collected_count=mask.bit_count(),
                    total_foods=total_foods,
                    g_cost=g_val,
                    h_cost=h_val,
                    f_cost=f_val,
                    explored_cells=frozenset(explored_cells),
                    frontier_cells=frozenset(frontier_coords.keys()),
                )
            )

        if pos == grid.goal and mask == all_mask:
            coord_path, state_path, terrain_cost, food_order = _reconstruct_path(
                parents, state, grid
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return SearchResult(
                algorithm=algorithm_name,
                found=True,
                path=coord_path,
                state_path=state_path,
                total_cost=terrain_cost,
                steps_count=len(coord_path) - 1,
                expanded_nodes=expanded,
                generated_nodes=generated,
                elapsed_ms=elapsed_ms,
                trace=trace,
                food_order=food_order,
                notes=(
                    "Costo óptimo garantizado considerando pesos de terreno."
                    if algorithm_name == "Dijkstra"
                    else "Costo óptimo garantizado mediante heurística admisible (MST + vía alimento)."
                ),
            )

        for nr, nc in grid.neighbors(pos):
            nmask = mask
            if (nr, nc) in food_map:
                nmask |= 1 << food_map[(nr, nc)]
            nxt_state: State = (nr, nc, nmask)
            if nxt_state in closed:
                continue

            new_g = g_val + grid.cell_cost((nr, nc))
            if new_g < best_g.get(nxt_state, float("inf")):
                best_g[nxt_state] = new_g
                parents[nxt_state] = state
                nh = heuristic_fn(grid, (nr, nc), nmask)
                nf = new_g + nh
                counter += 1
                heapq.heappush(heap, (nf, nh, counter, new_g, nxt_state))
                generated += 1
                frontier_coords[(nr, nc)] = frontier_coords.get((nr, nc), 0) + 1

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return SearchResult(
        algorithm=algorithm_name,
        found=False,
        expanded_nodes=expanded,
        generated_nodes=generated,
        elapsed_ms=elapsed_ms,
        trace=trace,
        notes="No existe una ruta válida que recoja todos los alimentos y alcance la meta.",
    )


def dijkstra(grid: GridMap, record_trace: bool = True) -> SearchResult:
    """Algoritmo de Dijkstra: encuentra la ruta de menor costo acumulado de terreno."""
    return _best_first_search(
        grid=grid,
        algorithm_name="Dijkstra",
        heuristic_fn=lambda _g, _pos, _mask: 0.0,
        record_trace=record_trace,
    )


def astar(grid: GridMap, record_trace: bool = True) -> SearchResult:
    """Algoritmo A*: búsqueda informada con heurística admisible sobre terrenos y alimentos."""
    return _best_first_search(
        grid=grid,
        algorithm_name="A*",
        heuristic_fn=admissible_heuristic,
        record_trace=record_trace,
    )


def compare_algorithms(grid: GridMap, record_trace: bool = True) -> dict[str, SearchResult]:
    """Ejecuta BFS, Dijkstra y A* sobre el mismo mapa para comparar desempeño y optimalidad."""
    return {
        "BFS": bfs(grid, record_trace=record_trace),
        "Dijkstra": dijkstra(grid, record_trace=record_trace),
        "A*": astar(grid, record_trace=record_trace),
    }
