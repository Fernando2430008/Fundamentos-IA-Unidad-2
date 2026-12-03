"""Interfaz de línea de comandos (CLI) para el problema de la hormiga."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from ant_solver.algorithms import (
    SearchResult,
    astar,
    bfs,
    compare_algorithms,
    dijkstra,
)
from ant_solver.grid import (
    GridMap,
    create_preset_maps,
    generate_random_map,
    parse_ascii_map,
)


def format_comparison_table(results: dict[str, SearchResult]) -> str:
    """Genera una tabla comparativa alineada entre algoritmos."""
    headers = (
        f"{'Algoritmo':<10} | {'Ruta':<6} | {'Costo':>8} | {'Pasos':>6} | "
        f"{'Expandidos':>10} | {'Generados':>9} | {'Tiempo (ms)':>11}"
    )
    sep = "-" * len(headers)
    lines = [headers, sep]
    for name, res in results.items():
        found_str = "Sí" if res.found else "No"
        cost_str = f"{res.total_cost:.1f}" if res.found else "∞"
        steps_str = str(res.steps_count) if res.found else "-"
        lines.append(
            f"{name:<10} | {found_str:<6} | {cost_str:>8} | {steps_str:>6} | "
            f"{res.expanded_nodes:>10} | {res.generated_nodes:>9} | {res.elapsed_ms:>11.3f}"
        )
    return "\n".join(lines)


def format_result_detail(res: SearchResult, grid: GridMap, show_steps: bool = False) -> str:
    """Devuelve el detalle de un resultado y su visualización ASCII."""
    lines = [f"=== {res.algorithm} ==="]
    if not res.found:
        lines.append(res.notes)
        return "\n".join(lines)

    explored = res.trace[-1].explored_cells if res.trace else set()
    lines.append(
        f"Costo total: {res.total_cost:.1f} | Pasos: {res.steps_count} | "
        f"Nodos expandidos: {res.expanded_nodes} | Nodos generados: {res.generated_nodes} | "
        f"Tiempo: {res.elapsed_ms:.3f} ms"
    )
    if res.food_order:
        lines.append(f"Orden de recolección: {' -> '.join(str(c) for c in res.food_order)}")
    lines.append(f"Ruta ({len(res.path)} celdas): {' -> '.join(str(c) for c in res.path)}")
    lines.append("")
    lines.append("Leyenda: S=Inicio, G=Meta, F=Alimento, *=Ruta, o=Explorado, #=Pared, .=1, ,=2, :=3, ~=5")
    lines.append(grid.to_ascii(path=res.path, explored=set(explored)))

    if show_steps and res.trace:
        lines.append("")
        lines.append(f"--- Traza paso a paso ({len(res.trace)} expansiones) ---")
        limit = min(len(res.trace), 40)
        for step in res.trace[:limit]:
            lines.append(
                f"  Paso {step.step_index + 1:>3}: celda={step.current} "
                f"alimentos={step.collected_count}/{step.total_foods} "
                f"g={step.g_cost:.1f} h={step.h_cost:.1f} f={step.f_cost:.1f} "
                f"frontera={len(step.frontier_cells)}"
            )
        if len(res.trace) > limit:
            lines.append(f"  ... ({len(res.trace) - limit} pasos adicionales omitidos)")

    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Solucionador CLI del problema de la hormiga (BFS, Dijkstra y A*)."
    )
    parser.add_argument(
        "--preset",
        choices=list(create_preset_maps().keys()),
        default="terrenos_variables",
        help="Escenario predefinido a resolver.",
    )
    parser.add_argument(
        "--map",
        type=Path,
        help="Ruta a un archivo de texto con un mapa ASCII personalizado.",
    )
    parser.add_argument(
        "--random",
        action="store_true",
        help="Genera un mapa aleatorio en lugar de usar un preset.",
    )
    parser.add_argument("--rows", type=int, default=9, help="Filas del mapa aleatorio.")
    parser.add_argument("--cols", type=int, default=11, help="Columnas del mapa aleatorio.")
    parser.add_argument("--foods", type=int, default=3, help="Alimentos del mapa aleatorio.")
    parser.add_argument("--seed", type=int, default=42, help="Semilla para mapa aleatorio.")
    parser.add_argument(
        "--algo",
        choices=["bfs", "dijkstra", "astar", "all"],
        default="all",
        help="Algoritmo a ejecutar (por defecto: all para comparar los tres).",
    )
    parser.add_argument(
        "--steps",
        action="store_true",
        help="Muestra la traza paso a paso de los nodos expandidos.",
    )
    return parser


def load_grid_from_args(args: argparse.Namespace) -> GridMap:
    if args.map is not None:
        text = args.map.read_text(encoding="utf-8")
        return parse_ascii_map(text, name=args.map.name)
    if args.random:
        return generate_random_map(
            rows=args.rows,
            cols=args.cols,
            num_foods=args.foods,
            seed=args.seed,
        )
    return create_preset_maps()[args.preset]


def run_cli(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    grid = load_grid_from_args(args)

    print(f"Mapa: {grid.name} ({grid.rows}x{grid.cols}, alimentos={len(grid.foods)})")
    if grid.description:
        print(grid.description)
    print()

    if args.algo == "all":
        results = compare_algorithms(grid, record_trace=True)
        print(format_comparison_table(results))
        print()
        for res in results.values():
            print(format_result_detail(res, grid, show_steps=args.steps))
            print()
    else:
        dispatch = {"bfs": bfs, "dijkstra": dijkstra, "astar": astar}
        res = dispatch[args.algo](grid, record_trace=True)
        print(format_result_detail(res, grid, show_steps=args.steps))

    return 0


if __name__ == "__main__":
    raise SystemExit(run_cli())
